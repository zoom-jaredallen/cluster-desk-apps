"""Recheck native lab records and optional offline renders. Never grant installation."""
import argparse
import json
import re
import subprocess
import tarfile
import tempfile
from datetime import datetime
from pathlib import Path

from candidates import HEX, ROOT, digest, read, require
from review import schema_block

BATCH = ROOT / "intake/next-ten"
STAGES = ("install", "restart", "change", "revert")
PLATFORMS = {"arm64", "amd64"}


def validate(item):
    require(item["status"] == "lab-only", "lab observations cannot authorize promotion")
    for field in ("id", "release"):
        require(re.fullmatch(r"[a-z0-9-]+", item[field]), "bad identity")
    require(HEX.fullmatch(item["chart"]["archiveDigest"])
            and HEX.fullmatch(item["portableRenderDigest"]), "missing chart evidence")
    platforms = item["image"]["platforms"]
    index = item["image"]["ref"].split("@")[-1]
    require(set(platforms) == set(item["runs"]) == PLATFORMS
            and HEX.fullmatch(index) and len(set(platforms.values())) == 2
            and all(HEX.fullmatch(pin) for pin in platforms.values()), "platform evidence")
    seen = set()
    for arch, run in item["runs"].items():
        checks = run["observations"]
        require(set(checks) == set(STAGES) and run["volumes"] > 0, "incomplete lifecycle")
        times = [run["started"]]
        for stage in STAGES:
            record = checks[stage]
            require(record["observedImage"] in (index, platforms[arch]), "unexpected image")
            pod = record["podDigest"]
            require(HEX.fullmatch(pod) and pod not in seen, "duplicate workload")
            seen.add(pod)
            times.append(record["time"])
        times.extend(run[key] for key in ("restored", "audit", "cleanup"))
        stamps = [datetime.fromisoformat(t) for t in times]
        require(stamps == sorted(stamps), "out of order run")


def render(item, folder):
    """Only render verified bytes. Local source charts can have different gzip dates."""
    import yaml
    chart = item["chart"]
    path = folder / (item["id"] + ".tgz")
    require(path.is_file() and not path.is_symlink() and path.stat().st_size <= 8 << 20,
            "missing or oversized chart")
    data = path.read_bytes()
    with tempfile.TemporaryDirectory() as tmp:
        archive = Path(tmp) / "input.tgz"
        archive.write_bytes(data)
        if digest(data) != chart["archiveDigest"]:
            require("contentDigest" in chart, "archive mismatch")
            with tarfile.open(archive, "r|gz") as tar:
                files = {}
                size = 0
                for entry in tar:
                    size += entry.size
                    require(entry.isfile() and entry.name not in files
                            and len(files) < 4096 and size <= 32 << 20, "invalid source archive")
                    files[entry.name] = digest(tar.extractfile(entry).read())
            require(digest(json.dumps(files, sort_keys=True).encode()) == chart["contentDigest"],
                    "source chart content mismatch")
        require(not schema_block(archive), "external chart schema")
        args = ["helm", "template", item["release"], str(archive), "--namespace", "trial",
                "--kube-version", "1.36.3", "--include-crds", "-f", "-"]
        for _ in range(2):
            raw = subprocess.check_output(args, input=json.dumps(item["values"], sort_keys=True).encode(),
                                          timeout=60)
            require(digest(raw) == item["portableRenderDigest"], "render changed")
    objects = [doc for doc in yaml.safe_load_all(raw) if doc]
    workloads = [doc for doc in objects if doc["kind"] in {"Deployment", "StatefulSet"}]
    require(len(workloads) == 1 and workloads[0]["spec"]["replicas"] == 1, "workload changed")
    pod = workloads[0]["spec"]["template"]["spec"]
    require(pod.get("serviceAccountName") not in (None, "", "default")
            and not pod.get("hostNetwork")
            and not any("hostPath" in v for v in pod.get("volumes", [])), "host access")
    expected = item["image"]["ref"]
    images = {c["image"] for k in ("initContainers", "containers") for c in pod.get(k) or []}
    require(images in ({expected}, {expected.split("@")[0]}), "runtime image changed")
    require(all(doc["spec"].get("type", "ClusterIP") == "ClusterIP"
                for doc in objects if doc["kind"] == "Service"), "unexpected service")
    return "digest" if images == {expected} else "tag only"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archives", type=Path, help="offline directory with <app-id>.tgz files")
    args = parser.parse_args()
    for path in sorted(BATCH.glob("*.json")):
        item = read(path)
        require(path.stem == item["id"], "filename mismatch")
        validate(item)
        status = render(item, args.archives) if args.archives else "records only"
        print(item["id"], "ARM64 + AMD64", status)


if __name__ == "__main__":
    main()
