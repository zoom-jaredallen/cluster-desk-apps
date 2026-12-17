"""Count screening evidence separately from candidates and qualified releases."""
import argparse
import collections
import datetime
import re
from pathlib import Path
import subprocess
from urllib.parse import urlsplit

from candidates import HEX, ROOT, build, digest, read, require
from qualification import verify


# An OCI manifest pins the distribution identity. The separate archive
# digest covers the chart layer that was pulled and compared to the lock.
OCI_SOURCES = {
    "seerr-chart": "seerr-team/seerr",
    "beszel-hub": "henrygd/beszel-charts",
    "beszel-agent": "henrygd/beszel-charts",
    "immich": "immich-app/immich-charts",
}


def check(data, packages, verified=frozenset()):
    require(set(data) == {"format", "observed", "applications"} and data["format"] == 1, "unknown format")
    snapshot = datetime.date.fromisoformat(data["observed"])
    ids = set()
    sources = set()
    waves = collections.Counter()
    charts = images = indexed = oci = 0
    for app in data["applications"]:
        require(set(app) == {"id", "name", "wave", "source", "task", "charts"}, "unexpected fields")
        name = app["id"]
        require(re.fullmatch("[a-z][a-z0-9-]{0,62}", name) and name not in ids, "duplicate or invalid ID")
        require(app["name"] and app["task"] and app["charts"] and app["wave"] in ("Pilot", "A", "B", "C"), name)
        require(app["source"] not in sources, "count a project once")
        sources.add(app["source"])
        ids.add(name)
        waves[app["wave"]] += 1
        for chart in app["charts"]:
            charts += 1
            require(chart["name"] and chart["images"] and HEX.fullmatch(chart["archiveDigest"]), name)
            require(re.fullmatch(r"v?\d+\.\d+\.\d+", chart["version"]), "expected stable chart")
            require(("indexed" in chart) != ("oci" in chart), "missing or ambiguous archive source")
            if "oci" in chart:
                ref = chart["oci"]
                repo = OCI_SOURCES.get(chart["name"])
                require(repo and set(ref) == {"repository", "manifest", "checked"} and
                        ref["repository"] == f'oci://ghcr.io/{repo}/{chart["name"]}' and
                        HEX.fullmatch(ref["manifest"]) and ref["manifest"] != chart["archiveDigest"],
                        "invalid OCI evidence")
                checked = datetime.date.fromisoformat(ref["checked"])
                require(checked == snapshot, "invalid OCI check date")
                oci += 1
            if "indexed" in chart:
                require(datetime.timedelta(0) <= snapshot - datetime.date.fromisoformat(chart["indexed"]) <=
                        datetime.timedelta(days=180), "check chart maintenance")
                indexed += 1
            for image in chart["images"]:
                require(image["architectures"] == ["amd64", "arm64"], "missing platform")
                require(image["ref"] and HEX.fullmatch(image["indexDigest"]), "missing image digest")
                images += 1
            if name in packages:
                lock = read(ROOT / "applications" / name / "chart.lock.json")
                require(lock["archiveDigest"] == chart["archiveDigest"], "recheck candidate archive")
                require(sorted(image["ref"] for image in lock["images"]) ==
                        sorted(image["ref"] + "@" + image["indexDigest"] for image in chart["images"]),
                        "candidate images differ from screened references")
            for link in [app["source"], *(i["source"] for i in chart["images"])]:
                url = urlsplit(link)
                require(url.scheme == "https" and url.hostname and not url.username and
                        not url.password and not url.query and not url.fragment, "unsafe reference")
    require(waves["Pilot"] == 3 and len(ids) >= 20, "recruit a reserve")
    require(set(packages).intersection(ids) >= {a["id"] for a in data["applications"] if a["wave"] == "Pilot"},
            "missing pilot")
    require(verified <= ids.intersection(packages), "unscreened qualification")
    return dict(screened=len(ids), charts=charts, indexed=indexed, oci=oci, imageObservations=images,
                candidateBundles=len(packages), screenedCandidates=len(set(packages).intersection(ids)),
                infrastructureIncluded=0, qualified=len(verified))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-qualified", action="store_true")
    parser.add_argument("--evidence", type=Path, help="detached qualification directory")
    parser.add_argument("--public-key", help="independent Ed25519 verification key in hex")
    parser.add_argument("--host", help="reviewed host commit")
    parser.add_argument("--policy", help="independently pinned policy SHA-256")
    args = parser.parse_args()
    inputs = [args.evidence, args.public_key, args.host, args.policy]
    if any(value is not None for value in inputs) and not all(inputs):
        parser.error("provide evidence, public key, host and policy together")
    data, packages = read(ROOT / "screening.json"), build()
    require(read(ROOT / "candidates.lock") == {k: digest(v) for k, v in packages.items()},
            "rebuild the candidate inventory")
    verified = set()
    if args.evidence:
        subprocess.run(["git", "diff", "--quiet", "HEAD", "--"], check=True, cwd=ROOT)
        catalog = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
        verified = verify(args.evidence, args.public_key, args.host, catalog, args.policy,
                          data, packages, datetime.datetime.now(datetime.timezone.utc).date())
    counts = check(data, packages, verified)
    print(counts)
    if args.require_qualified and counts["qualified"] < 20:
        raise SystemExit("Promotion blocked. Need 20 independently qualified applications.")
