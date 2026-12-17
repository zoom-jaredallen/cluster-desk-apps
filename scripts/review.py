"""Verify blocked chart inputs offline. Never install or issue a release."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import tarfile
from urllib.parse import urlsplit

from candidates import ROOT, HEX, build, digest, encode, read, require, unique
from screening import check


def validate(app, item):
    name = app["id"]
    require(set(item) == {"format", "id", "state", "namespace", "requires", "review", "task", "charts"}
            and item["format"] == "chart-review-v1" and item["id"] == item["namespace"] == name
            and item["state"] == "blocked" and item["requires"] and item["review"]
            and item["task"] == app["task"], "invalid review scope")
    require(len(item["charts"]) == len(app["charts"]), "missing component")
    for c, src in zip(item["charts"], app["charts"]):
        require(set(c) == {"name", "source", "archiveDigest", "version", "values", "images"}
                and all(c[k] == src[k] for k in ("name", "archiveDigest", "version"))
                and re.fullmatch("[a-z0-9-]+", c["name"]) and isinstance(c["values"], dict),
                "review chart mismatch")
        if "oci" in src:
            oci = src["oci"]
            require(c["source"] == oci["repository"] + "@" + oci["manifest"], "OCI drift")
        else:
            url = urlsplit(c["source"])
            require(url.scheme == "https" and url.hostname and not url.username and not url.query
                    and not url.fragment and not url.port, "invalid chart source")
        require(len(c["images"]) == len(src["images"]), "image count mismatch")
        for image, pin in zip(c["images"], src["images"]):
            pair = image["platforms"]
            require(image["ref"] == pin["ref"] + "@" + pin["indexDigest"]
                    and sorted(pair) == ["amd64", "arm64"] and len(set(pair.values())) == 2
                    and all(HEX.fullmatch(v) for v in pair.values()), "image platform mismatch")


def inventory(objects, expected):
    """Compare exact active images. Report standalone Helm test Pods separately."""
    kinds, images, tests = set(), set(), set()
    external = hooks = hosts = accounts = schedules = 0
    disabled = set()
    pods = []
    for obj in objects:
        if not obj:
            continue
        kind = obj["kind"]
        kinds.add(kind)
        meta = obj["metadata"]
        annotations = meta.get("annotations") or {}
        hooks += int("helm.sh/hook" in annotations)
        if kind == "ServiceAccount" and obj.get("automountServiceAccountToken") is False:
            disabled.add((meta.get("namespace", ""), meta["name"]))
        spec = obj.get("spec") or {}
        external += int(kind == "Service" and (spec.get("type", "ClusterIP") != "ClusterIP"
                        or bool(spec.get("externalIPs")) or bool(spec.get("externalName"))))
        if kind == "CronJob":
            schedules += int(spec.get("suspend") is not True)
            spec = spec["jobTemplate"]["spec"]
        pod = spec if kind == "Pod" else (spec.get("template") or {}).get("spec", {})
        if not pod:
            continue
        test = kind == "Pod" and annotations.get("helm.sh/hook") in ("test", "test-success")
        if not test:
            pods.append((meta.get("namespace", ""), pod))
            hosts += int(any(pod.get(k) for k in ("hostNetwork", "hostPID", "hostIPC"))
                         or any("hostPath" in v for v in pod.get("volumes") or []))
        for key in ("containers", "initContainers", "ephemeralContainers"):
            for container in pod.get(key) or []:
                (tests if test else images).add(container["image"])
    for ns, pod in pods:
        name = pod.get("serviceAccountName")
        if not name or name == "default" or pod.get("automountServiceAccountToken",
                                                      (ns, name) not in disabled) is not False:
            accounts += 1
    require(images and images == expected, "active images differ from reviewed references")
    return dict(kinds=sorted(kinds), hooks=hooks, externalServices=external,
                activeSchedules=schedules, hostAccess=hosts, unverifiedAccounts=accounts,
                testImagesOutsideLock=len(tests - expected),
                mutableImages=sum(not re.search("@sha256:[0-9a-f]{64}$", i) for i in images))


def inspect(raw, chart):
    import yaml
    refs = {i["ref"] for i in chart["images"]}
    # AIO currently hardcodes mutable image tags and a public-facing Service.
    # Record exactly those unresolved references. This fixture cannot install.
    if chart["name"] == "nextcloud-aio-helm-chart":
        refs = {ref.split("@")[0] for ref in refs}
    return inventory(yaml.safe_load_all(raw), refs)


def local_schema(raw):
    """Helm may dereference remote URLs even with a local archive."""
    def local(value):
        if isinstance(value, list):
            return all(local(child) for child in value)
        if isinstance(value, dict):
            for key, child in value.items():
                if key in ("$ref", "$dynamicRef", "$recursiveRef"):
                    if not isinstance(child, str) or not child.startswith("#"):
                        return False
                if not local(child):
                    return False
        return True

    try:
        doc = json.loads(raw, object_pairs_hook=unique)
        return isinstance(doc, dict) and local(doc)
    except (ValueError, RecursionError):
        return False


def self_contained(archive):
    total = 0
    with tarfile.open(archive, "r|gz") as chart:
        for n, member in enumerate(chart):
            total += member.size
            require(n < 4096 and total <= 32 << 20 and member.isfile(), "unsupported chart member")
            if member.name.split("/")[-1] == "values.schema.json":
                if member.size > 1048576 or not local_schema(chart.extractfile(member).read()):
                    return False
    return True


def inspect_chart(c, folder):
    archive = folder / (c["name"] + ".tgz")
    require(not archive.is_symlink() and archive.is_file() and archive.stat().st_size <= 8 << 20
            and digest(archive.read_bytes()) == c["archiveDigest"], "review archive mismatch")
    if not self_contained(archive):
        return {"blocked": "schema-not-self-contained"}
    with tempfile.TemporaryDirectory() as tmp:
        env = {"PATH": os.environ["PATH"], "HOME": tmp, "KUBECONFIG": os.devnull,
               "HELM_PLUGINS": tmp + "/empty"}
        require(subprocess.check_output(["helm", "version", "--template", "{{.Version}}"],
                                        env=env, timeout=10) == b"v3.19.0", "unexpected Helm version")
        cmd = ["helm", "template", "test", str(archive.resolve()), "--namespace", "fixture",
               "--kube-version", "1.34.0", "--include-crds", "--values", "-"]
        results = []
        for _ in range(2):
            with tempfile.TemporaryFile() as output:
                result = subprocess.run(cmd, env=env, input=encode(c["values"]), stdout=output,
                                        stderr=subprocess.DEVNULL, timeout=30)
                require(result.returncode == 0 and 0 < output.tell() <= 8 << 20, "render failed")
                output.seek(0)
                results.append(output.read())
        report = inspect(results[0], c)
        require(report == inspect(results[1], c), "render inventory changed")
        report["repeatable"] = results[0] == results[1]
        require(report["repeatable"], "variable render, check generated data")
        return report


def review(folder=None, refresh=False):
    inventory = read(ROOT / "screening.json")
    packages = build()
    check(inventory, packages)
    expected = {a["id"]: a for a in inventory["applications"] if a["id"] not in packages}
    directory = ROOT / "review"
    require(not directory.is_symlink() and {p.name for p in directory.iterdir()} ==
            {name + ".json" for name in expected}, "uncovered or promoted review")
    lock = ROOT / "review.lock"
    require(not lock.is_symlink(), "linked lock")
    previous = {} if refresh else read(lock)
    current = {}
    for name, app in expected.items():
        item = read(directory / (name + ".json"))
        validate(app, item)
        row = dict(digest=digest(encode(item)), charts={})
        for c in item["charts"]:
            key = c["name"]
            row["charts"][key] = (inspect_chart(c, folder) if folder else previous[name]["charts"][key])
        current[name] = row
    if refresh:
        require(folder is not None, "refresh needs local archives")
        lock.write_text(json.dumps(current, indent=2, sort_keys=True) + "\n")
    else:
        require(current == previous, "review inputs or observations changed")
    charts = [c for r in current.values() for c in r["charts"].values()]
    blocked = sum("blocked" in c for c in charts)
    print(len(current), "blocked projects,", len(charts), "components,", blocked, "schema blocks,",
          f"{len(charts) - blocked} double renders verified" if folder else "input hashes verified")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archives", type=Path)
    parser.add_argument("--refresh", action="store_true")
    args = parser.parse_args()
    review(args.archives, args.refresh)
