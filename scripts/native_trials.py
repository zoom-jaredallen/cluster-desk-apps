"""Validate lab observations separately from signed release evidence. Never contact a cluster."""

import argparse
import os
import re
import subprocess
import tempfile
from datetime import datetime
from pathlib import Path

from candidates import HEX, ROOT, digest, encode, read, require
from helm_intake import catalog, url
from helm_intake import render as screen
from lab_intake import PLATFORMS, STAGES

from review import inventory, schema_block

FOLDER = ROOT / "intake/native"
STATELESS = {"olivetin", "cloudprober", "openfga", "jaeger", "mockserver"}


def validate(source, evidence):
    name = source["id"]
    require(
        set(evidence)
        == {
            "id",
            "stage",
            "sourceDigest",
            "previousChart",
            "values",
            "portableRenderDigest",
            "runs",
        }
        and evidence["id"] == name
        and evidence["stage"] == "native-trial"
        and source["category"] != "components"
        and evidence["sourceDigest"] == digest(encode(source))
        and HEX.fullmatch(evidence["portableRenderDigest"])
        and isinstance(evidence["values"], dict),
        "trial source or profile mismatch",
    )
    original = source["chart"]
    prior = evidence["previousChart"]
    oci = original["archive"].startswith("oci://")
    url(prior["archive"], "oci" if oci else "https")
    require(
        set(prior) == {"archive", "archiveDigest", "version"} | ({"manifestDigest"} if oci else set()),
        "invalid chart fields",
    )
    if oci:
        require(
            HEX.fullmatch(prior["manifestDigest"])
            and prior["archive"] == original["repository"] + ":" + prior["version"],
            "prior OCI identity",
        )
    require(
        HEX.fullmatch(prior["archiveDigest"])
        and prior["archiveDigest"] != original["archiveDigest"]
        and re.fullmatch(r"\d+\.\d+\.\d+", prior["version"])
        and list(map(int, prior["version"].split("."))) < list(map(int, original["version"].split("."))),
        "expected an earlier chart",
    )
    runs = evidence["runs"]
    require(
        set(runs) == PLATFORMS and len(source["images"]) == 1,
        "expected both platforms and a single runtime image",
    )
    image = source["images"][0]
    seen = set()
    require(
        runs["amd64"]["initialValuesDigest"] != runs["arm64"]["initialValuesDigest"],
        "missing architecture-specific placement",
    )
    for arch, run in runs.items():
        require(
            set(run)
            == {
                "start",
                "initialValuesDigest",
                "volumes",
                "observations",
                "restore",
                "previous",
                "current",
                "audit",
                "cleanup",
            }
            and HEX.fullmatch(run["initialValuesDigest"])
            and type(run["volumes"]) is int
            and (run["volumes"] == 0 if name in STATELESS else run["volumes"] > 0),
            "invalid storage evidence",
        )
        require(
            set(run["observations"]) == set(STAGES)
            and run["previous"]["version"] == prior["version"]
            and run["current"]["version"] == original["version"]
            and run["current"]["revision"] == run["previous"]["revision"] + 1
            and run["previous"]["revision"] > 1,
            "incomplete chart transition",
        )
        times = [run["start"]]
        for stage in (*STAGES, "previous", "current"):
            if stage == "previous":
                times.append(run["restore"])
            record = run["observations"][stage] if stage in STAGES else run[stage]
            expected = {"at", "podDigest", "observedImage"}
            if stage not in STAGES:
                expected.update(("revision", "version"))
            require(set(record) == expected, "invalid observation")
            pod = record["podDigest"]
            require(
                HEX.fullmatch(pod)
                and pod not in seen
                and record["observedImage"] in {image["ref"].split("@")[-1], image["platforms"][arch]},
                "replayed pod or image drift",
            )
            seen.add(pod)
            times.append(record["at"])
        stamps = [datetime.fromisoformat(t) for t in [*times, run["audit"], run["cleanup"]]]
        require(
            all(d.tzinfo for d in stamps) and stamps == sorted(stamps),
            "out of order observations",
        )


def render(source, trial, archives, previous=False):
    """Use only local pinned archives. Never pass a chart-provided URL to Helm."""
    import yaml

    name = source["id"]
    path = archives / (name + ".tgz")
    desc = trial["previousChart"] if previous else source["chart"]
    require(
        path.is_file() and not path.is_symlink() and path.stat().st_size <= 32 << 20,
        "bad archive",
    )
    content = path.read_bytes()
    require(digest(content) == desc["archiveDigest"], "archive drift")
    with tempfile.TemporaryDirectory() as tmp:
        archive = Path(tmp) / "input.tgz"
        archive.write_bytes(content)
        require(not schema_block(archive), "nonlocal schema")
        cmd = [
            "helm",
            "template",
            name,
            str(archive),
            "--namespace",
            "trial",
            "--kube-version",
            "1.36.3",
            "-f",
            "-",
            "--include-crds",
            "--skip-tests",
        ]

        def run():
            return subprocess.check_output(
                cmd,
                timeout=60,
                input=encode(trial["values"]),
                env={"PATH": os.environ["PATH"], "HOME": tmp},
            )

        raw = run()
        require(
            raw == run() and (previous or digest(raw) == trial["portableRenderDigest"]),
            "render drift",
        )
    docs = [d for d in yaml.safe_load_all(raw) if d]
    facts = inventory(docs, {source["images"][0]["ref"]})
    allowed = {
        "ConfigMap",
        "Secret",
        "Service",
        "ServiceAccount",
        "StatefulSet",
        "Deployment",
    }
    require(
        set(facts["kinds"]) <= allowed
        and not facts["hostAccess"]
        and not facts["externalServices"]
        and not facts["hooks"]
        and not facts["mutableImages"],
        "review permissions, services or images",
    )
    (workload,) = [doc for doc in docs if doc["kind"] in {"Deployment", "StatefulSet"}]
    pod = workload["spec"]["template"]["spec"]
    account = pod.get("serviceAccountName")
    tokenless = {
        doc["metadata"]["name"]
        for doc in docs
        if doc["kind"] == "ServiceAccount" and doc.get("automountServiceAccountToken") is False
    }
    # The fixture creates the private account with automount disabled before installation.
    if not any(d["kind"] == "ServiceAccount" and d["metadata"]["name"] == "private" for d in docs):
        tokenless.add("private")
    require(
        account not in (None, "", "default")
        and pod.get("automountServiceAccountToken", account not in tokenless) is False
        and not any(
            "serviceAccountToken" in s
            for v in (pod.get("volumes") or [])
            for s in v.get("projected", {}).get("sources", [])
        ),
        "service account requires review",
    )
    claims = len(workload["spec"].get("volumeClaimTemplates", [])) + sum(
        "persistentVolumeClaim" in v for v in (pod.get("volumes") or [])
    )
    require(
        all(run["volumes"] == claims for run in trial["runs"].values()),
        "unexpected claims",
    )


def check_screen(sources, results, directory=None):
    apps = {name for name, row in sources.items() if row["category"] != "components"}
    require(set(results) == apps, "incomplete preflight")
    for name, row in results.items():
        source = sources[name]
        require(
            set(row) == {"sourceDigest", "repeatable", "upgrade", "lockedImages"}
            and row["sourceDigest"] == digest(encode(source))
            and type(row["repeatable"]) is bool
            and row["upgrade"] in {"blocked", "same inventory"}
            and type(row["lockedImages"]) is bool,
            name + " preflight mismatch",
        )
        if directory:
            require(screen(source, directory, lab=True) == row, name + " render mismatch")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archives", type=Path)
    parser.add_argument("--previous", type=Path)
    parser.add_argument(
        "--preflight",
        type=Path,
        help="recheck all application archives against Kubernetes 1.36.3",
    )
    args = parser.parse_args()
    if args.archives or args.previous or args.preflight:
        require(
            subprocess.check_output(["helm", "version", "--template", "{{.Version}}"], text=True).strip()
            == "v3.19.0",
            "Helm 3.19.0 required",
        )
    sources = {r["id"]: r for r in catalog()}
    results = read(FOLDER / "preflight.lock")
    check_screen(sources, results, args.preflight)
    lock = read(FOLDER / "trials.lock")
    paths = sorted(FOLDER.glob("*.json"))
    require(paths and set(lock) == {p.stem for p in paths}, "missing native trials")
    for path in paths:
        source = sources[path.stem]
        record = read(path)
        try:
            require(digest(encode(record)) == lock[path.stem], "trial evidence changed")
            require(results[path.stem]["lockedImages"], "unreviewed image substitution")
            validate(source, record)
            if args.archives:
                render(source, record, args.archives)
            if args.previous:
                render(source, record, args.previous, True)
        except Exception as exc:
            raise ValueError(path.stem + " failed trial validation") from exc
    print(f"{len(paths)} native trial records, both architectures. No installation authority.")


if __name__ == "__main__":
    main()
