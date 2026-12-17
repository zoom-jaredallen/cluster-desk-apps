"""Conservative profile comparison for chart-only updates on the same image."""

import copy
import io
import subprocess
import tarfile

from candidates import ROOT, HEX, digest, encode, read, require
from watch import unpack


def fixture(chart):
    # Force a different revision in rehearsal without fabricating a released version.
    target = io.BytesIO()
    with (
        tarfile.open(fileobj=io.BytesIO(chart)) as src,
        tarfile.open(fileobj=target, mode="w") as out,
    ):
        for member in src:
            data = src.extractfile(member).read()
            if member.name.count("/") == 1 and member.name.endswith("/Chart.yaml"):
                data += b"\n# disposable rehearsal\n"
            row = tarfile.TarInfo(member.name)
            row.size = len(data)
            out.addfile(row, io.BytesIO(data))
    import gzip

    return gzip.compress(target.getvalue(), mtime=0)


def values(template, scenario):
    (profile,) = template["spec"]["deployment"]["profiles"]
    require(profile["id"] == scenario["intent"]["profile"], "wrong profile")
    config = profile["configuration"]
    settings = copy.deepcopy(config["fixedValues"])
    for field in config["inputs"]:
        require(field["type"] == "existingFilesystemClaim", "unreviewed input")
        node = settings
        *parent, key = field["valuesPath"]
        for segment in parent:
            node = node.setdefault(segment, {})
        node[key] = scenario["intent"]["answers"][field["id"]]
    for ref in profile.get("credentials", []):
        require(ref["sources"] == ["existingSecret"], "unsupported credential source")
        node = settings
        *parents, leaf = ref["secretNamePath"]
        for part in parents:
            node = (
                node[int(part)] if isinstance(node, list) else node.setdefault(part, {})
            )
        require(leaf not in node, "secret path collision")
        node[leaf] = scenario["intent"]["answers"][ref["id"]]
    return encode(settings)


def verified_checksums(raw):
    # Valkey hashes each entire ConfigMap, including the chart version label.
    # Recompute these two annotations before comparing the full ConfigMaps.
    for key, filename in (("initconfig", "init_config"), ("config", "configmap")):
        header = f"---\n# Source: valkey/templates/{filename}.yaml\n".encode()
        require(raw.count(header) == 1, "missing Valkey config")
        document = raw.split(header)[1].split(b"\n---\n", 1)[0]
        checksum = digest(b"\n" + document + b"\n")[7:39]
        line = f'\n        checksum/{key}: "{checksum}"\n'.encode()
        require(raw.count(line) == 1, "unverified Valkey checksum")
        raw = raw.replace(line, f"\n        checksum/{key}: <verified>\n".encode())
    return raw


def render(app, path, chart, lock, version):
    import yaml

    cmd = [
        "helm",
        "template",
        app,
        str(path / chart),
        "-n",
        app,
        "--include-crds",
        "--kube-version",
        lock["kubernetes"],
        "-f",
        str(path / "values.json"),
    ]
    raw = subprocess.check_output(cmd, timeout=45)
    require(raw == subprocess.check_output(cmd, timeout=45), "nondeterministic chart")
    if chart == "new.tgz":
        (path / "render.yaml").write_bytes(raw)
    docs = [doc for doc in yaml.safe_load_all(raw) if doc]
    # The separately pinned baseline defines the complete inventory. Test-only
    # hooks stay in the render comparison but are never executed by a controller.
    approved = read(ROOT / "preview/packages" / (app + ".json"))
    require(
        digest((ROOT / "preview/packages" / (app + ".json")).read_bytes())
        == read(ROOT / "packages.lock")[app],
        "unreviewed inventory",
    )
    expected = sorted(obj.split("/")[0] for obj in approved["report"]["objects"])
    actual = []
    pods = []
    for doc in docs:
        hook = doc["metadata"].get("annotations", {}).get("helm.sh/hook")
        if hook:
            require(
                doc["kind"] == "Pod"
                and hook == "test"
                and app in ("valkey", "rustfs", "seerr"),
                "unexpected hook",
            )
            continue
        actual.append(doc["kind"])
        if doc["kind"] in ("StatefulSet", "Deployment"):
            pods.append(doc["spec"]["template"]["spec"])
        elif doc["kind"] == "CronJob":
            require(
                app == "renovate" and doc["spec"]["suspend"] is True, "unsafe schedule"
            )
            pods.append(doc["spec"]["jobTemplate"]["spec"]["template"]["spec"])
    require(sorted(actual) == expected and len(pods) == 1, "resource inventory changed")
    pod = pods[0]
    images = {c["image"] for c in pod["containers"] + pod.get("initContainers", [])}
    require(
        images == {img["ref"] for img in lock["images"]}, "unexpected runtime image"
    )
    for image in lock["images"]:
        require(
            HEX.fullmatch(image["ref"].split("@")[-1])
            and set(image["platforms"]) == {"amd64", "arm64"}
            and all(HEX.fullmatch(pin) for pin in image["platforms"].values()),
            "unverified images",
        )
    chart_name = approved["template"]["spec"]["distribution"]["name"]
    if app == "valkey":
        raw = verified_checksums(raw)
    return raw.replace(
        ("helm.sh/chart: " + chart_name + "-" + version).encode(),
        b"helm.sh/chart: <verified>",
    )


def native_controller(template, scenario):
    controller = scenario["snapshot"]["reconciler"]
    require(
        controller == "k3s"
        and controller in template["spec"]["compatibility"]["reconcilers"],
        "native qualification requires a reviewed K3s scenario",
    )
    return controller


def compare(app, path, template, old, new, report):
    root = ROOT / "applications" / app
    lock = read(root / "chart.lock.json")
    require(lock["archiveDigest"] == digest(old), "unreviewed baseline")
    require(
        subprocess.check_output(
            ["helm", "version", "--template", "{{.Version}}"], text=True
        )
        == lock["helm"],
        "wrong Helm version",
    )
    if report["state"] == "rehearsal":
        new = fixture(old)
        name = template["spec"]["distribution"]["name"]
        require(
            unpack(old, name, report["base"]) == unpack(new, name, report["version"]),
            "fixture changed",
        )
    scenario = read(root / "scenario.json")
    controller = native_controller(template, scenario)
    require(
        template == read(ROOT / "preview/packages" / (app + ".json"))["template"],
        "unreviewed recipe",
    )
    settings = values(template, scenario)
    (path / "old.tgz").write_bytes(old)
    (path / "new.tgz").write_bytes(new)
    (path / "values.json").write_bytes(settings)
    before = render(app, path, "old.tgz", lock, report["base"])
    after = render(app, path, "new.tgz", lock, report["version"])
    require(before == after, "rendered scope changed")
    # The git revision pins the workflow, controller image and task definitions.
    return digest(
        encode(
            [
                report,
                digest(new) if report["state"] != "rehearsal" else "rehearsal",
                lock,
                template,
                digest(settings),
                read(ROOT / "packages.lock")[app],
                digest(after),
                controller,
                digest((ROOT / "scripts/native.sh").read_bytes()),
                digest((ROOT / "scripts/tasks.py").read_bytes()),
            ]
        )
    )
