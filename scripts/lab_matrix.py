"""Check lab observations and generate a report. Never authorizes a deployment."""

import argparse
import re
from collections import Counter
from datetime import datetime, timezone

from app_status import INDEX, RECEIPT, inventory
from candidates import HEX, ROOT, digest, encode, read, require

FOLDER = INDEX / "labs"
RESULTS = FOLDER / "results.json"
REPORT = FOLDER / "README.md"
TARGETS = {"pi5": "arm64", "arm": "arm64", "amd": "amd64"}
LABELS = {"pi5": "Pi5 ARM64", "arm": "Kubelab ARM64", "amd": "Kubelab AMD64"}
CHECKS = {"accepted": "Dry run", "schema": "Schema", "scope": "Scope", "none": "No workload",
          "render": "Render", "rejected": "Rejected"}
BLOCKERS = {"api": "Missing API", "tags": "Mutable tag", "schema": "Schema", "inventory": "Inventory",
            "render": "Render", "images": "Image", "archive": "Archive"}
GATES = {"profile", "setup", "controller", "install readiness", "install task", "replace",
         "restart readiness", "restart task", "cleanup", "capacity", "image pull"}


def source(row, receipt):
    """Bind each observation to one profile, without depending on other apps' updates."""
    name = row["id"]
    if row["state"] in ("Pending", "Preview"):
        return receipt["entries"][name]
    if row["state"] == "Recipe":
        return read(ROOT / "applications" / name / "template.yaml")
    return read(INDEX / row["source"])


def pins(row):
    name = row["id"]
    if row["state"] == "Preview":
        lock = read(ROOT / "applications" / name / "chart.lock.json")
        return lock["archiveDigest"], lock["images"], "preview"
    if row["source"].startswith("next-ten/"):
        lock = read(INDEX / row["source"])
        return lock["chart"]["archiveDigest"], [lock["image"]], "initial"
    require(row["state"] in ("Lab", "Screened"), "ineligible live profile")
    lock = read(INDEX / "helm" / (name + ".json"))
    return lock["chart"]["archiveDigest"], lock["images"], "native" if row["state"] == "Lab" else "experiment"


def timestamp(text):
    value = datetime.fromisoformat(text)
    require(value.tzinfo == timezone.utc and text == value.isoformat(timespec="seconds"), "expected UTC time")
    return value


def live(row, site, run, seen):
    name = row["id"]
    required = {"app", "site", "arch", "started", "ended", "stage", "archive",
                "values", "steps", "state", "cleanup"}
    if "nvme" in run:
        snapshots = run["nvme"]
        require(site == "pi5" and name != "renovate" and run["state"] == "pass"
                and isinstance(snapshots, dict) and set(snapshots) == {"install", "restart"}
                and isinstance(snapshots["install"], list) and 0 < len(snapshots["install"]) <= 16
                and all(HEX.fullmatch(pin) for pin in snapshots["install"])
                and sorted(set(snapshots["install"])) == snapshots["install"] == snapshots["restart"],
                "invalid SSD evidence")
        required.add("nvme")
    require(run["state"] in ("pass", "hold"), "invalid outcome")
    passed = run["state"] == "pass"
    require(set(run) == (required if passed else required | {"gate"}), "unexpected lab fields")
    require((run["app"], run["site"], run["arch"]) == (name, site, TARGETS[site]), "wrong lab target")
    archive, images, mode = pins(row)
    if name in ("memos", "meilisearch") or (name == "pgadmin4" and site != "pi5"):
        mode = "overlay"
    require(run["stage"] == mode and run["archive"] == archive and HEX.fullmatch(run["values"]),
            "chart or mode mismatch")
    allowed = {pin for image in images for pin in (image["ref"].split("@")[-1], image["platforms"][TARGETS[site]])}
    phases = ["dry-run", "repeat"] if name == "renovate" else ["install", "restart"]
    steps = run["steps"]
    require([step["phase"] for step in steps] == phases[:len(steps)], "incorrect lifecycle")
    at = timestamp(run["started"])
    for step in steps:
        require(set(step) == {"phase", "pod", "image", "at"}, "unexpected step fields")
        require(HEX.fullmatch(step["pod"]) and step["pod"] not in seen, "pod evidence reused")
        seen.add(step["pod"])
        require(step["image"] in allowed and step["image"] == steps[0]["image"], "unreviewed or changed image")
        require(at <= timestamp(step["at"]), "steps out of order")
        at = timestamp(step["at"])
    require(at <= timestamp(run["ended"]), "invalid end time")
    require(run["cleanup"] is True, "unresolved cleanup")
    if not passed:
        require(run["gate"] in GATES, "unknown failure gate")
        return "Held (" + run["gate"] + ")"
    require(len(steps) == 2, "missing second observation")
    return "Fixture" if mode == "overlay" else "Helm"


def preflight(check):
    require(set(check) == {"screen", "status", "count"}, "unexpected preflight fields")
    state, count = check["status"], check["count"]
    require(state in CHECKS and type(count) is int and count >= 0, "bad admission result")
    require((count > 0) == (state in ("accepted", "rejected")), "missing workload count")
    require(check["screen"] in {"checked", "review"} | BLOCKERS.keys(), "unknown screen")
    label = CHECKS[state]
    if check["screen"] in BLOCKERS and BLOCKERS[check["screen"]] != label:
        label += " · " + BLOCKERS[check["screen"]]
    return label


def validate(data, rows, receipt):
    require(set(data) == {"apps", "clusters"} and set(data["clusters"]) == {"pi5", "kubelab"}, "bad metadata")
    for cluster in data["clusters"].values():
        require(set(cluster) == {"version", "at"} and re.fullmatch(r"\d+\.\d+\.\d+", cluster["version"]),
                "invalid server version")
        timestamp(cluster["at"])
    require(set(data["apps"]) == {row["id"] for row in rows}, "incomplete inventory")
    seen, results = set(), {}
    for row in rows:
        name = row["id"]
        app = data["apps"][name]
        expected = source(row, receipt)
        previous = app.get("previousProfile")
        if previous is not None:
            # Keep the old run immutable. A reviewed transition may explain
            # why it is historical, but cannot transfer a pass to a new digest.
            transition = read(ROOT / "preview/transitions.json").get(name)
            require(row["state"] == "Preview" and isinstance(previous, dict)
                    and set(previous) == set(expected) and "runs" in app
                    and previous["chart"] == expected["chart"]
                    and previous["package"] != expected["package"]
                    and transition == {"from": previous["package"], "to": expected["package"]},
                    "unverified previous profile")
            expected = previous
        require(app["source"] == digest(encode(expected)), "stale lab record for " + name)
        if name == "plex":
            require(set(app) == {"source"}, "Plex must stay pending")
            results[name] = ["Pending"] * len(TARGETS)
        elif "checks" in app:
            require(set(app) == {"source", "checks"} and set(app["checks"]) == set(data["clusters"]),
                    "incomplete cluster checks")
            labels = {target: preflight(check) for target, check in app["checks"].items()}
            results[name] = [labels["pi5"], labels["kubelab"], labels["kubelab"]]
        else:
            fields = {"source", "runs"}
            if previous is not None:
                fields.add("previousProfile")
            require(set(app) == fields and set(app["runs"]) == TARGETS.keys(), "missing target")
            results[name] = []
            for site in TARGETS:
                run = app["runs"][site]
                label = live(row, site, run, seen)
                cluster = data["clusters"]["pi5" if site == "pi5" else "kubelab"]
                if timestamp(run["started"]) < timestamp(cluster["at"]) or previous is not None:
                    label = "Earlier " + label
                results[name].append(label)
    return results


def follow_up(rows, results):
    """Group exceptions by outcome and target without turning a dry run into a failure."""
    groups = {}
    for row in rows:
        labels = results[row["id"]]
        for label in dict.fromkeys(labels):
            if label in ("Helm", "Dry run", "Pending"):
                continue
            affected = tuple(LABELS[key] for key, outcome in zip(TARGETS, labels) if outcome == label)
            groups.setdefault((label, affected), []).append(row["title"])
    return [
        f"- **{label}** ({'all targets' if len(affected) == len(TARGETS) else ', '.join(affected)}) — {', '.join(names)}"
        for (label, affected), names in sorted(groups.items())
    ]


def markdown(data, rows, receipt):
    results = validate(data, rows, receipt)
    counters = [Counter(col) for col in zip(*results.values())]
    clusters = data["clusters"]
    both = sum(all(label == "Helm" for label in labels) for labels in results.values())
    observed = sum(all(label in ("Helm", "Fixture") for label in labels) for labels in results.values())
    lines = [
        "# Marketplace lab results", "",
        "**Chart compatibility only.** These trials use command-line automation. "
        "They do not certify installation through Cluster Desk. "
        "See [browser workflow evidence and missing checks](WORKFLOWS.md).", "",
        f"In this refresh of {len(rows)} projects, **{both} passed native K3s Helm on all three targets**. "
        f"Including isolated workload fixtures, {observed} passed live application checks on every target.",
        "",
        f"Pi5 ran K3s {clusters['pi5']['version']}. Kubelab ran K3s {clusters['kubelab']['version']}. "
        "The [observations](results.json) include UTC times, archive and values digests, image identities "
        "and hashed pod IDs. The [test notes](METHOD.md) describe the checks and limitations.",
        "",
        "| Target | Helm | Fixture | Held | Earlier only | Preflight only | Pending |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for target, counts in zip(TARGETS, counters):
        held = sum(num for label, num in counts.items() if label.startswith("Held"))
        earlier = sum(num for label, num in counts.items() if label.startswith("Earlier "))
        pre = len(rows) - earlier - held - sum(counts[key] for key in ("Helm", "Fixture", "Pending"))
        lines.append(f"| {LABELS[target]} | {counts['Helm']} | {counts['Fixture']} | {held} | {earlier} | {pre} | {counts['Pending']} |")
    lines += [
        "",
        "Earlier results predate the cluster refresh or use a superseded package. They remain visible and do not count as new passes. "
        "See [storage and stability](METHOD.md#storage-and-stability) for the Pi5 media used. "
        "The earlier Jellyfin runs used package 1.0.1. The [Jellyfin SSD comparison](METHOD.md#jellyfin-on-pi5) is separate. "
        "See [rerun notes](METHOD.md#rerun-notes) for earlier cache and startup issues.",
        "", "## Compatibility follow-up", "",
        "The [issue log](COMPATIBILITY.md) tracks proposed fixes, workarounds and retest criteria. "
        "These exceptions reflect the latest recorded attempt on each target.",
        "",
        *(follow_up(rows, results) or ["No exceptions recorded."]),
        "", "## Reading the table", "",
        "- **Helm** means the native controller installed the chart, the app check passed twice on "
        "different pods and cleanup completed. Renovate ran two local dry runs with scheduling suspended.",
        "- **Fixture** means the workload passed with a change after rendering. **Held** identifies "
        "an incomplete live check. Neither counts toward the Helm total.",
        "- **Dry run** means Kubernetes accepted the rendered workload objects without creating them. "
        "Kubelab shares one API server across both architectures. Its dry-run result appears in both columns.",
        "- **Mutable tag** and **Missing API** flag additional blockers even when workload admission succeeded. "
        "**Rejected** means strict admission failed. **Schema** means the chart failed the offline schema policy.",
        "- **SSD** means the mounted claim, PV and Longhorn volume identities matched at install and restart "
        "and their running replicas were verified on the Pi5 NVMe disk. The K3s image store remains on microSD.",
        "- **Pending** means deliberately skipped. Plex remains blocked.",
        "",
        "These results do not grant installation or automatic upgrades. See [qualification status](../STATUS.md) "
        "for signed Preview availability and the [review queue](../native/QUEUE.md) for individual prerequisites.",
        "", "## Application results", "",
        "| Application | Chart | Pi5 ARM64 | Kubelab ARM64 | Kubelab AMD64 | Deployed Marketplace UI |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for row in rows:
        title = f"[{row['title']}](../{row['source']})"
        cells = results[row["id"]].copy()
        pi = data["apps"][row["id"]].get("runs", {}).get("pi5", {})
        if "nvme" in pi:
            cells[0] += " · SSD"
        # CLI receipts can never grant a deployed browser pass.
        workflow = "Pending" if row["id"] == "plex" else "Unverified"
        lines.append("| " + " | ".join([title, row["chart"], *cells, workflow]) + " |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--update", action="store_true", help="regenerate the report from validated evidence")
    args = parser.parse_args()
    receipt = read(RECEIPT)
    report = markdown(read(RESULTS), inventory(receipt), receipt)
    if args.update:
        require(not REPORT.is_symlink(), "unsafe report path")
        REPORT.write_text(report, encoding="utf-8")
    require(read(REPORT) == report, "refresh intake/labs/README.md with --update")
