"""Create unsigned, review-only source bundles. No network by default."""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
FILES = ("template.yaml", "chart.lock.json", "scenario.json", "evidence.json", "README.md")
HEX = re.compile(r"sha256:[0-9a-f]{64}")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return "sha256:" + hashlib.sha256(data).hexdigest()


def encode(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False,
                      ensure_ascii=False).encode()


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate key")
    return obj


def read(path):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size <= 1048576,
            f"missing, linked or oversized file {path.name}")
    if path.suffix == ".md":
        return path.read_text(encoding="utf-8")
    return json.loads(path.read_bytes(), object_pairs_hook=unique)


def bundle(item, schema, kit=None, links=False):
    name = item["id"]
    require(re.fullmatch("[a-z][a-z0-9-]{0,62}", name), "unsafe application ID")
    base = ROOT / "applications" / name
    require(not base.is_symlink() and not base.parent.is_symlink(), "linked application")
    docs = {f: read(base / f) for f in FILES}
    t, lock, s, evidence = [docs[f] for f in FILES[:-1]]
    require(t["apiVersion"] == schema["apiVersion"] and t["kind"] == "ApplicationTemplate",
            "unsupported version")
    require(t["metadata"]["id"] == name and t["metadata"]["version"] == item["version"]
            and item["owner"] and item["qualified"] is False, "invalid candidate identity")
    require(sorted(t["spec"]["compatibility"]["architectures"]) == ["amd64", "arm64"],
            "require both architectures")
    require(HEX.fullmatch(lock["archiveDigest"]) and
            lock["archiveDigest"] == t["spec"]["distribution"]["archiveDigest"],
            "chart lock mismatch")
    require(all(lock[k] == schema[k] for k in ("helm", "kubernetes")), "unsupported renderer")
    require(lock["images"], "empty image inventory")
    for image in lock["images"]:
        platforms = image["platforms"]
        require(HEX.fullmatch(image["ref"].partition("@")[2]) and
                sorted(platforms) == ["amd64", "arm64"] and
                all(HEX.fullmatch(h) for h in platforms.values()) and
                len(set(platforms.values())) == 2, "missing platform digest")
    require(sorted(i["ref"] for i in lock["images"]) == sorted(s["policy"]["requiredImages"]),
            "image set mismatch")
    for port in s["snapshot"]["rendered"]["ports"]:
        endpoint = port["endpoint"]
        method = next(e for e in t["spec"]["deployment"]["profiles"][0]["networking"]["endpoints"]
                      if e["id"] == endpoint)["preferred"][port["audience"]]
        fact = f'network/{endpoint}/{method}/{port["transport"]}/{port["port"]}'
        require(fact in s["snapshot"]["facts"], "missing transport evidence")
    require(evidence["blocker"] and evidence["nativeTests"] == [], "review gate changed")
    for key in ("upstream", "archive", "registry"):
        url = evidence[key]
        parsed = urlsplit(url)
        require(parsed.scheme == "https" and parsed.hostname in
                {"github.com", "ghcr.io", "hub.docker.com", "docs.seerr.dev",
                 "docs.openwebui.com", "helm.openwebui.com", "charts.rustfs.com",
                 "docs.emqx.com", "repos.emqx.io"} and not parsed.username
                and not parsed.query and not parsed.fragment and not parsed.port,
                "unapproved evidence link")
        if links and key != "registry" and parsed.hostname != "ghcr.io":
            subprocess.run(["curl", "-q", "--proto", "=https", "--max-time", "30",
                            "--fail", "--silent", "--show-error", "--head",
                            "--output", "/dev/null", url], check=True)
    if kit:
        subprocess.run([kit, "application", "check", base], check=True)
        decision = json.loads(subprocess.check_output([kit, "application", "plan", base]))
        require(decision["simulation"] and "reviewToken" not in decision and
                decision["status"] == item["expectedSimulation"] and
                [r["check"] for r in decision["reasons"]] == item["expectedChecks"], "unexpected simulation")
    return encode({"format": "candidate-source-v1", "files": docs})


def package_pins():
    rows = read(ROOT / "catalog.yaml")["applications"]
    eligible = {row["id"] for row in rows if row["expectedSimulation"] == "eligible"}
    pins = read(ROOT / "packages.lock")
    require(isinstance(pins, dict) and set(pins) == eligible and
            all(isinstance(h, str) and HEX.fullmatch(h) for h in pins.values()),
            "expected exactly one reviewed package digest per eligible application")
    return pins


def build(kit=None, links=False):
    catalog, schema = read(ROOT / "catalog.yaml"), read(ROOT / "schema.lock")
    require(catalog["format"] == 1 and catalog["channel"] == "candidate" and
            catalog["stable"] == [], "only unsigned candidates supported")
    if kit:
        require(digest(Path(kit).read_bytes()) in schema["kitDigests"].values(),
                "unexpected kit binary, verify the local trust pin separately")
    package_pins()
    packages = {}
    for item in catalog["applications"]:
        name = item["id"]
        require(name not in packages, "duplicate application ID")
        packages[name] = bundle(item, schema, kit, links)
    require(packages and set(packages) == {p.name for p in (ROOT / "applications").iterdir()},
            "catalog does not cover all directories")
    return packages


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", help="trusted path to deskapp")
    parser.add_argument("--links", action="store_true", help="probe approved upstream links")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--update", action="store_true", help="refresh reviewed checksums")
    args = parser.parse_args()
    packages = build(args.kit, args.links)
    hashes = {name: digest(data) for name, data in sorted(packages.items())}
    path = ROOT / "candidates.lock"
    if args.update:
        require(not path.is_symlink(), "linked checksum file")
        path.write_bytes(encode(hashes) + b"\n")
    require(read(path) == hashes, "candidate sources differ from lock")
    if args.output:
        args.output.mkdir(exist_ok=False)
        for name, data in packages.items():
            (args.output / (name + ".json")).write_bytes(data)
    print(json.dumps(hashes, indent=2))
