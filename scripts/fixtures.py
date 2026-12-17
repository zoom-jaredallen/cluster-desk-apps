"""Exercise the pinned developer kit with local synthetic inputs only."""
import argparse
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from candidates import ROOT, build, digest, encode, package_pins, read, require


def check_negative(kit, base, original):
    cases = [("placement", "incompatible", "blocked"),
             ("authorization", "denied", "unverified"),
             ("images", "unknown", "unverified")]
    if "binding/service-account/emqx-private" in original["snapshot"]["facts"]:
        cases.extend([("binding/service-account/emqx-private", "denied", "unverified"),
                      ("combined-exposure", "incompatible", "blocked"),
                      ("binding/users/emqx-users", "missing", "blocked"),
                      ("binding/dashboard/emqx-dashboard", "denied", "unverified")])
    for fact, state, status in cases:
        scenario = json.loads(encode(original))
        scenario["snapshot"]["facts"][fact] = {"state": state}
        (base / "scenario.json").write_bytes(encode(scenario))
        plan = json.loads(subprocess.check_output([kit, "application", "plan", base], timeout=15))
        require(plan["simulation"] and plan["status"] == status and not plan.get("reviewToken")
                and any(r["check"] == fact and r["state"] == state for r in plan["reasons"]),
                "negative decision did not preserve its cause")
    (base / "scenario.json").write_bytes(encode(original))
    return len(cases)


def render(kit, base, archive, template):
    dist = template["spec"]["distribution"]
    path = archive / (dist["name"] + ".tgz")
    require(not path.is_symlink() and path.is_file() and path.stat().st_size <= 8 << 20,
            "missing or unsafe archive")
    chart = path.read_bytes()
    require(digest(chart) == dist["archiveDigest"], "chart digest mismatch")
    (base / "chart.tgz").write_bytes(chart)
    results = []
    for index in range(2):
        target = base.parent / f"simulation-{index}.json"
        subprocess.run([kit, "application", "pack", base, target], check=True, timeout=60,
                       stdout=subprocess.DEVNULL)
        results.append(target.read_bytes())
    require(results[0] == results[1], "package changed on repeat")
    return digest(results[0])


def run(kit, archives):
    sources = build(str(kit))
    pins = package_pins()
    require(read(ROOT / "candidates.lock") == {k: digest(v) for k, v in sources.items()},
            "unreviewed input change")
    for row in read(ROOT / "catalog.yaml")["applications"]:
        name = row["id"]
        docs = json.loads(sources[name])["files"]
        template = docs["template.yaml"]
        profiles = template["spec"]["deployment"]["profiles"]
        require([p["id"] for p in profiles] == [docs["scenario.json"]["intent"]["profile"]],
                "supply cases for each profile")
        with TemporaryDirectory() as directory:
            base = Path(directory) / "candidate"
            base.mkdir()
            for file in ("template.yaml", "chart.lock.json", "README.md"):
                (base / file).write_bytes((ROOT / "applications" / name / file).read_bytes())
            checks = check_negative(kit, base, docs["scenario.json"])
            result = row["expectedSimulation"]
            if archives and result == "eligible":
                result = render(kit, base, archives, template)
                require(result == pins[name], f"{name} differs from the reviewed package")
            print(name, checks, "negative decisions verified", result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", type=Path, required=True)
    parser.add_argument("--archives", type=Path)
    args = parser.parse_args()
    run(args.kit.resolve(strict=True), args.archives)
