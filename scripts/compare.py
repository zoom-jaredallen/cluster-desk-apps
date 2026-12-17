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
    with tarfile.open(fileobj=io.BytesIO(chart)) as src, tarfile.open(fileobj=target, mode="w") as out:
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
    profile, = template["spec"]["deployment"]["profiles"]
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
    return encode(settings)


def render(app, path, chart, lock, version):
    import yaml
    cmd = ["helm", "template", app, str(path / chart), "-n", app, "--include-crds",
           "--kube-version", lock["kubernetes"], "-f", str(path / "values.json")]
    raw = subprocess.check_output(cmd, timeout=45)
    require(raw == subprocess.check_output(cmd, timeout=45), "nondeterministic chart")
    if chart=="new.tgz":
        (path/"render.yaml").write_bytes(raw)
    docs = [doc for doc in yaml.safe_load_all(raw) if doc]
    require(sorted(doc["kind"] for doc in docs) == ["Deployment","Service","ServiceAccount"],
            "resource inventory changed")
    deployment, = [doc for doc in docs if doc["kind"] == "Deployment"]
    pod = deployment["spec"]["template"]["spec"]
    image, = lock["images"]
    container, = pod["containers"]
    require(container["image"] == image["ref"] and HEX.fullmatch(image["ref"].split("@")[-1])
            and not pod.get("initContainers") and set(image["platforms"]) == {"amd64","arm64"}
            and all(HEX.fullmatch(pin) for pin in image["platforms"].values()), "unverified images")
    for doc in docs + [deployment["spec"]["template"]]:
        labels = doc["metadata"].get("labels", {})
        tag = labels.get("helm.sh/chart", "")
        if tag.endswith("-" + version):
            labels["helm.sh/chart"] = tag[:-len(version)]
    return encode(docs)


def compare(app, path, template, old, new, report):
    root = ROOT / "applications" / app
    lock = read(root / "chart.lock.json")
    require(lock["archiveDigest"] == digest(old), "unreviewed baseline")
    require(subprocess.check_output(["helm","version","--template","{{.Version}}"], text=True)
            == lock["helm"], "wrong Helm version")
    if report["state"] == "rehearsal":
        new = fixture(old)
        name = template["spec"]["distribution"]["name"]
        require(unpack(old,name,report["base"]) == unpack(new,name,report["version"]), "fixture changed")
    settings = values(template, read(root / "scenario.json"))
    (path / "old.tgz").write_bytes(old)
    (path / "new.tgz").write_bytes(new)
    (path / "values.json").write_bytes(settings)
    before = render(app, path, "old.tgz", lock, report["base"])
    after = render(app, path, "new.tgz", lock, report["version"])
    require(before == after, "rendered scope changed")
    # The git revision pins the workflow, controller image and task definitions.
    return digest(encode([report, digest(new) if report["state"] != "rehearsal" else "rehearsal", lock, template, digest(settings),
                          read(ROOT / "packages.lock")[app], digest(after), "k3s"]))
