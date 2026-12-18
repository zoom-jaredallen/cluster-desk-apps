"""Build a read-only inventory. A status report never grants installation or promotion."""

import argparse
import json
from collections import Counter
from pathlib import Path

import lab_intake
import native_trials
from candidates import HEX, ROOT, digest, read, require
from helm_intake import catalog

from preview import ROOT_PATH, load, raw

INDEX = ROOT / "intake"
RECEIPT = INDEX / "preview-receipt.json"
REPORT = INDEX / "STATUS.md"
PLATFORMS = ("amd64", "arm64")
# The AIO and standard charts describe one product. Never transfer trial results between them.
ALIASES = {"nextcloud-aio": "nextcloud"}
TITLES = {
    "code-server": "code-server",
    "memos": "Memos",
    "meilisearch": "Meilisearch",
    "pgadmin4": "pgAdmin 4",
    "qdrant": "Qdrant",
    "vikunja": "Vikunja",
    "zot": "zot",
}


def snapshot_receipt(path):
    # Verify the signed envelope locally. Retain public metadata and hashes, never rendered values.
    snapshot = load(path)
    cards = json.loads(raw(snapshot["files"][ROOT_PATH + "cards.json"]))
    entries = {}
    for card in cards["cards"]:
        name, pin = card["id"], card["digest"]
        require(name not in entries and HEX.fullmatch(pin), "duplicate or invalid card")
        blob = raw(snapshot["files"]["blobs/sha256/" + pin[7:]])
        require(digest(blob) == pin, "package mismatch")
        package = json.loads(blob)["template"]
        require(package["metadata"]["id"] == name, "card identity mismatch")
        entry = {
            "package": pin,
            "title": package["metadata"]["title"],
            "chart": package["spec"]["distribution"]["version"],
        }
        profile = snapshot["profiles"].get(pin)
        if profile:
            require(
                not card.get("blocked")
                and HEX.fullmatch(profile["proof"])
                and profile["archive"] == package["spec"]["distribution"]["archiveDigest"],
                "invalid Preview proof",
            )
            entry["proof"] = profile["proof"]
        if card.get("blocked"):
            entry["blocked"] = True
        entries[name] = entry
    return {"revision": snapshot["revision"], "snapshot": digest(path.read_bytes()), "entries": entries}


def preview_rows(receipt):
    require(
        HEX.fullmatch(receipt["snapshot"]) and type(receipt["revision"]) is int and receipt["revision"] > 0,
        "invalid Preview snapshot",
    )
    # Report the published version even when a new recipe is under review in Git.
    for name, entry in receipt["entries"].items():
        fields = {"package", "chart", "title"}
        require(
            fields <= set(entry) <= fields | {"blocked", "proof"} and HEX.fullmatch(entry["package"]),
            "invalid package evidence",
        )
        if "proof" in entry:
            require("blocked" not in entry and HEX.fullmatch(entry["proof"]), "unexpected Preview proof")
            state = "Preview"
        else:
            state = "Pending" if entry.get("blocked") else "Local"
        partial = name == "plex" and entry["chart"] == "1.9.0"
        result = "Preview" if state == "Preview" else "Partial" if partial else "Pending"
        yield item(
            name,
            entry["title"],
            entry["chart"],
            state,
            "preview-receipt.json",
            dict.fromkeys(PLATFORMS, result),
        )


def item(name, title, version, state, link, results=None):
    require(
        all(
            isinstance(text, str) and text and text.isprintable() and "|" not in text
            for text in (name, title, version)
        ),
        "invalid tracker entry",
    )
    row = {"id": name, "title": title, "chart": version, "state": state, "source": link}
    for arch in PLATFORMS:
        row[arch] = (results or {}).get(arch, "Pending")
    return row


def inventory(receipt):
    rows = {}
    screening = {r["id"]: r for r in read(ROOT / "screening.json")["applications"]}
    for name, source in screening.items():
        if name in ALIASES:
            continue
        if (ROOT / "review" / (name + ".json")).is_file():
            rows[name] = item(
                name,
                source["name"],
                ", ".join(c["version"] for c in source["charts"]),
                "Review",
                "../review/" + name + ".json",
            )
    for source in read(ROOT / "catalog.yaml")["applications"]:
        name = source["id"]
        metadata = read(ROOT / "applications" / name / "template.yaml")
        rows[name] = item(
            name,
            metadata["metadata"]["title"],
            metadata["spec"]["distribution"]["version"],
            "Recipe",
            "../applications/" + name + "/README.md",
        )
    for path in sorted(lab_intake.BATCH.glob("*.json")):
        trial = read(path)
        lab_intake.validate(trial)
        name = trial["id"]
        require(path.stem == name, "lab identity mismatch")
        title = rows[name]["title"] if name in rows else TITLES.get(name, name)
        rows[name] = item(
            name,
            title,
            trial["chart"]["version"],
            "Lab",
            "next-ten/" + path.name,
            dict.fromkeys(trial["runs"], "Lab"),
        )
    for source in catalog():
        if source["category"] == "components":
            continue
        name = source["id"]
        require(name not in rows, "duplicate product")
        path = native_trials.FOLDER / (name + ".json")
        if path.is_file():
            trial = read(path)
            native_trials.validate(source, trial)
            rows[name] = item(
                name,
                source["name"],
                source["chart"]["version"],
                "Lab",
                "native/" + path.name,
                dict.fromkeys(trial["runs"], "Lab"),
            )
        else:
            rows[name] = item(
                name, source["name"], source["chart"]["version"], "Screened", "helm/" + path.name
            )
    for row in preview_rows(receipt):
        name = row["id"]
        require(name in rows and name not in ALIASES, "untracked Preview product")
        rows[name] = row
    require(set(ALIASES.values()) <= rows.keys() and not set(ALIASES).intersection(rows), "alias mismatch")
    require(set(screening) - set(ALIASES) <= rows.keys(), "untracked screening entry")
    return sorted(rows.values(), key=lambda row: row["title"].casefold())


def markdown(rows, receipt):
    states = Counter(r["state"] for r in rows)
    totals = {arch: sum(r[arch] in {"Lab", "Preview"} for r in rows) for arch in PLATFORMS}
    lines = [
        "# Marketplace application tracker",
        "",
        (
            f"**{len(rows)} distinct projects** · {states['Preview']} qualified for Preview · "
            f"{states['Lab']} with lab trials only · {len(rows) - states['Lab'] - states['Preview']} awaiting complete trials"
        ),
        "",
        "See the [Pi5 and Kubelab test matrix](labs/README.md) for individual Helm, fixture and dry-run results.",
        "",
        "| Evidence | AMD64 | ARM64 |",
        "| --- | ---: | ---: |",
        f"| Lab or Preview | {totals['amd64']} | {totals['arm64']} |",
        f"| Of those, qualified for Preview | {states['Preview']} | {states['Preview']} |",
        "",
        (
            f"The [receipt for signed Preview revision {receipt['revision']}](preview-receipt.json) records the published package "
            "and its native test proof. Preview requires both architectures. Installation still depends on local policy."
        ),
        "",
        (
            "Lab means the [initial](next-ten/README.md) or [expanded](native/README.md) trial passed for that "
            "profile. Partial means limited smoke checks only. Plex still needs account claim and playback. "
            "Pending means no complete test for the listed profile. Image metadata alone never counts as a test."
        ),
        "",
        (
            "Screened entries have [Helm and image checks](helm/README.md). See the [native queue](native/QUEUE.md) "
            "for remaining work. Review and Recipe entries still have packaging or compatibility work. "
            "Supporting charts are excluded. [Nextcloud AIO](../review/nextcloud-aio.json) is tracked with Nextcloud. "
            "An app with several records appears once, with Preview taking precedence over earlier trials."
        ),
        "",
        "| Application | Helm chart | AMD64 | ARM64 | Stage |",
        "| --- | --- | --- | --- | --- |",
    ]
    for r in rows:
        lines.append(
            f"| [{r['title']}]({r['source']}) | {r['chart']} | {r['amd64']} | {r['arm64']} | {r['state']} |"
        )
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, help="verify a downloaded signed Preview envelope")
    parser.add_argument(
        "--update", action="store_true", help="regenerate status after reviewing new evidence"
    )
    parser.add_argument("--json", action="store_true", help="print one record per project as a JSON array")
    args = parser.parse_args()
    receipt = snapshot_receipt(args.snapshot) if args.snapshot else read(RECEIPT)
    if args.snapshot and RECEIPT.exists() and args.update:
        previous = read(RECEIPT)
        require(
            receipt == previous or receipt["revision"] > previous["revision"], "stale or conflicting snapshot"
        )
    rows = inventory(receipt)
    content = markdown(rows, receipt)
    if args.update:
        require(not REPORT.is_symlink() and not RECEIPT.is_symlink(), "unsafe output")
        if args.snapshot:
            RECEIPT.write_text(json.dumps(receipt, sort_keys=True, indent=2) + "\n")
        REPORT.write_text(content, encoding="utf-8")
    require(receipt == read(RECEIPT) and content == read(REPORT), "refresh intake/STATUS.md with --update")
    print(json.dumps(rows, indent=2) if args.json else content.splitlines()[2])


if __name__ == "__main__":
    main()
