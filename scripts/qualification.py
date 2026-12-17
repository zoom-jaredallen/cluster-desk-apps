"""Verify detached review evidence offline. This command never publishes."""
import datetime as dt
import json
from pathlib import Path
import re
import subprocess
import tempfile

from candidates import HEX, digest, package_pins, require, unique

CHECKS = {"signed-install", "positive-plan", "negative-plan", "admission", "controller-inputs",
          "ownership", "access", "application-task", "restart", "update", "recovery",
          "retention", "removal", "cleanup"}
REVIEW = {"official-maintained-chart", "licenses", "locked-images", "dependencies",
          "permissions", "scan", "upstream-provenance", "support", "rollback"}


def matrix(template):
    spec = template["spec"]
    profiles = spec["deployment"]["profiles"]
    controllers = spec["compatibility"]["reconcilers"]
    require(controllers and set(controllers) <= {"k3s", "flux"}, "unknown delivery")
    result = set()
    for profile in profiles:
        endpoints = profile["networking"]["endpoints"]
        routes = [(e["id"], o["id"]) for e in endpoints for o in e["options"]]
        require(not endpoints or all(e["options"] for e in endpoints), "missing endpoint option")
        for endpoint, option in routes or [("", "")]:
            for arch in ("amd64", "arm64"):
                for controller in controllers:
                    row = (profile["id"], endpoint, option, arch, controller)
                    require(row not in result, "ambiguous deployment scope")
                    result.add(row)
    require(result, "no profile")
    return result


def load(path, limit=1048576):
    require(path.is_file() and not path.is_symlink() and 0 < path.stat().st_size <= limit,
            "missing or unsafe qualification file")
    return path.read_bytes()


def signed_review(folder, public):
    require(re.fullmatch("[0-9a-f]{64}", public), "expected trusted Ed25519 public key")
    data = load(folder / "review.json")
    signature = load(folder / "review.sig", 64)
    require(len(signature) == 64, "invalid signature size")
    # Verify the bytes that are parsed, even if the input directory changes.
    with tempfile.TemporaryDirectory() as directory:
        tmp = Path(directory)
        key = tmp / "public.der"
        key.write_bytes(bytes.fromhex("302a300506032b6570032100" + public))
        (tmp / "review").write_bytes(data)
        (tmp / "sig").write_bytes(signature)
        result = subprocess.run(["openssl", "pkeyutl", "-verify", "-pubin", "-keyform", "DER",
                                 "-inkey", key, "-rawin", "-in", tmp / "review",
                                 "-sigfile", tmp / "sig"], capture_output=True, timeout=10)
        require(result.returncode == 0, "invalid qualification signature")
    return json.loads(data, object_pairs_hook=unique)


def verify(folder, public, host, catalog, policy, screening, bundles, today):
    review = signed_review(folder, public)
    require(all(re.fullmatch("[0-9a-f]{40}", sha) for sha in [host, catalog])
            and HEX.fullmatch(policy), "missing frozen inputs")
    require(set(review) == {"format", "host", "catalog", "policy", "applications"}
            and review["format"] == "clusterdesk-qualification-v1"
            and (review["host"], review["catalog"], review["policy"]) == (host, catalog, policy),
            "wrong release scope")
    projects = {item["id"]: item for item in screening["applications"]}
    pins = package_pins()
    verified = set()
    for name, item in review["applications"].items():
        require(name in bundles and name in projects and item["source"] == digest(bundles[name]),
                "unknown or changed source")
        require(set(item) == {"source", "package", "task", "reviewed", "checks", "runs"}
                and item["task"] == projects[name]["task"] and item["checks"] == sorted(REVIEW),
                "incomplete release review")
        reviewed = dt.date.fromisoformat(item["reviewed"])
        require(0 <= (today - reviewed).days <= 90, "expired or future review")
        raw = load(folder / (name + ".package.json"), 4194304)
        require(item["package"] == digest(raw), "package digest mismatch")
        require(item["package"] == pins.get(name), "evidence differs from the reviewed package")
        pkg = json.loads(raw, object_pairs_hook=unique)
        source = json.loads(bundles[name], object_pairs_hook=unique)["files"]
        require(pkg["template"] == source["template.yaml"] and pkg["lock"] == source["chart.lock.json"]
                and pkg["simulation"]["status"] == "eligible", "package mismatches source or is blocked")
        remaining = matrix(pkg["template"])
        for h in item["runs"]:
            require(HEX.fullmatch(h), "invalid evidence reference")
            report = load(folder / (h[7:] + ".json"))
            require(digest(report) == h, "changed native evidence")
            run = json.loads(report, object_pairs_hook=unique)
            require(set(run) == {"id", "package", "task", "scope", "checks", "native", "observed"}
                    and run["id"] == name and run["package"] == item["package"]
                    and run["native"] is True and run["task"] == item["task"]
                    and run["checks"] == sorted(CHECKS), "incomplete native task")
            observed = dt.date.fromisoformat(run["observed"])
            require(observed <= reviewed and (today - observed).days <= 90, "invalid observation date")
            row = tuple(run["scope"])
            require(row in remaining, "foreign or repeated native scope")
            remaining.remove(row)
        require(not remaining, "incomplete native coverage")
        verified.add(name)
    return verified
