"""Read-only compatibility summary. Never supplies installer inputs or promotion decisions."""
import argparse
import re
from collections import Counter

from app_status import INDEX, RECEIPT, inventory
from candidates import read, require, digest, encode
from helm_intake import catalog
from lab_matrix import RESULTS, validate
from chart_paths import BAD, PROBES

REPORT = INDEX / "labs" / "CHARTS.md"


def constraints(facts):
    kinds = set(facts["kinds"])
    flags = {
        "identity": facts.get("unverifiedAccounts"),
        "claims": facts.get("createdClaims"),
        "secrets": facts.get("createdSecrets"),
        "jobs": "Job" in kinds,
        "hooks": facts.get("hooks"),
        "namespace RBAC": kinds & {"Role", "RoleBinding"},
        "cluster RBAC": kinds & {"ClusterRole", "ClusterRoleBinding"},
        "extensions": kinds & {"CustomResourceDefinition", "MutatingWebhookConfiguration",
                               "ValidatingWebhookConfiguration"},
        "host": facts.get("hostAccess"),
        "public access review": facts.get("externalServices") or kinds & {"Ingress", "IngressRoute"},
        "images": facts.get("mutableImages"),
    }
    return [key for key, value in flags.items() if value]


def classify(state, tests, flags):
    if "Pending" in tests:
        return "Pending"
    if any(t.startswith("Held") or t in ("Schema", "Rejected") for t in tests):
        return "Held"
    if any(t.startswith("Earlier ") for t in tests):
        return "Retest"
    if all(t == "Helm" for t in tests):
        return "Published" if state == "Preview" else "Lab"
    if "Fixture" in tests or any("Missing API" in t for t in tests):
        return "Conditional"
    return "Review" if flags or state != "Screened" else "Preflight"


def mappings(charts, version, data):
    require(set(charts) == set(data), "missing or extra chart probe")
    counts = Counter()
    for name, item in data.items():
        require(set(item) == {"source", "kubernetes", "paths", "notProbed", "dependencies", "review", "schema"}
                and item["source"] == digest(encode(charts[name])) and item["kubernetes"] == version,
                "stale chart probe for " + name)
        require(type(item["schema"]) is bool and type(item["notProbed"]) is int and item["notProbed"] >= 0
                and isinstance(item["paths"], dict) and len(item["paths"]) <= 192
                and all(re.fullmatch(r"[A-Za-z0-9_-]+(?:[.][A-Za-z0-9_-]+){0,9}", path)
                        and not BAD.intersection(path.split(".")) and path.split(".")[-1] in PROBES
                        and state in ("observed", "unproven", "rejected") for path, state in item["paths"].items()),
                "invalid chart path evidence")
        require(all(isinstance(item[k], list) and all(re.fullmatch(r"[a-zA-Z0-9_.-]+", v) for v in item[k])
                    for k in ("dependencies", "review")), "invalid chart review evidence")
        counts.update(item["paths"].values())
        counts["untested"] += item["notProbed"]
    return (f"- [Kubernetes {version}](paths-{version}.json) · {counts['observed']} observed · "
            f"{counts['unproven']} unproven · {counts['rejected']} rejected · {counts['untested']} skipped")


def generate():
    receipt = read(RECEIPT)
    rows = inventory(receipt)
    tests = validate(read(RESULTS), rows, receipt)
    charts = {x["id"]: x for x in catalog() if x["category"] != "components"}
    scans = {v: read(REPORT.parent / ("paths-" + v + ".json")) for v in ("1.36.3", "1.37.3")}
    summaries = [mappings(charts, v, scan) for v, scan in scans.items()]
    counts, lines = Counter(), []
    for row in rows:
        name = row["id"]
        chart = charts.get(name)
        flags = []
        if chart and chart["chart"]["version"] == row["chart"]:
            flags = constraints(chart["inventory"])
            if any(set(image["platforms"]) != {"arm64", "amd64"} for image in chart["images"]):
                flags.append("platforms")
            reviews = sorted(set.union(*(set(x[name]["review"]) for x in scans.values())))
            flags.extend(reviews)
            detail = ", ".join(flags) or "No flags"
        else:
            detail = "Separate profile"
        result = classify(row["state"], tests[name], flags)
        counts[result] += 1
        lines.append(f"| [{row['title']}](../{row['source']}) | {row['chart']} | {row['state']} | "
                     f"{result} | {detail} |")
    summary = " · ".join(f"{key} {counts[key]}" for key in sorted(counts))
    return "\n".join([
        "# Helm chart compatibility", "", summary, "",
        "Use the [lab matrix](README.md) for target results and the [issue log](COMPATIBILITY.md) for fixes. "
        "This report cannot approve an installation, upgrade or promotion.", "",
        "Held covers a failed live check, admission rejection or schema block. Conditional means a workload "
        "needed changes or a cluster lacked an API. Lab and Published require native Helm checks on all three "
        "targets. Published also requires Preview evidence. Review and Preflight still need live checks. "
        "Retest has older results on at least one target. Pending is excluded from testing.", "",
        "## Values paths", "",
        *summaries, "",
        "Each offline Helm 3.19.0 probe changes one candidate from chart defaults or a local schema. "
        "Observed means the marker reached at least one target field. Unproven includes disabled dependencies "
        "and settings already at the tested value. Rejected means a render, label check or image check failed. "
        "Check every workload and the full diff before adopting a path. A declared dependency can be disabled.", "",
        "Rebuild with `python3 scripts/chart_paths.py ARCHIVES --kubernetes VERSION` using the pinned local archives "
        "and PyYAML with LibYAML. Save the JSON for each version and run `python3 scripts/compatibility.py --update`. "
        "CI checks inventory coverage and source hashes. It does not regenerate or attest the probes.", "",
        "## Application review", "",
        "Flags describe the original [intake renders](../helm/README.md), including subcharts. "
        "Overrides used during trials may resolve them. Identity means a workload lacked a verified dedicated "
        "tokenless account. Claims include StatefulSet templates. Images means mutable references. "
        "Separate profile means there is no matching intake render. No flags does not establish compatibility.", "",
        "Database options come from declared dependencies and defaults, including disabled options. "
        "Test upstream SQLite first when appropriate, then an upstream bundled database. A separate database "
        "requires a reviewed connection, backup and recovery plan. Release-owned Secrets and claims require "
        "a retention decision. Retained templates still require testing the actual StorageClass.", "",
        "Read and write flags describe role rules, not effective access. Review bindings, identity, token use, "
        "sensitive resources and cross-namespace denial. A job requires bounded duration, retries, cleanup "
        "and an idempotence check. Unsupported hooks remain blocked.", "",
        "| Application | Chart | Tracker | Result | Intake review |", "| --- | --- | --- | --- | --- |",
        *lines, "",
    ])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--update", action="store_true")
    args = parser.parse_args()
    output = generate()
    if args.update:
        require(not REPORT.is_symlink(), "unsafe report path")
        REPORT.write_text(output, encoding="utf-8")
    require(read(REPORT) == output, "regenerate chart report with scripts/compatibility.py --update")
