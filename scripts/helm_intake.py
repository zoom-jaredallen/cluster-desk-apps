"""Browse and verify unqualified Helm sources offline. No publishing or installation."""

import argparse
import json
import os
import re
import subprocess
import tarfile
import tempfile
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

from candidates import HEX, ROOT, digest, encode, read, require
from images import verify_image

from review import inventory, schema_block

FOLDER = ROOT / "intake/helm"
SLUG = re.compile(r"[a-z][a-z0-9-]{0,52}")
CATEGORIES = {
    "ai",
    "analytics",
    "automation",
    "databases",
    "developer",
    "messaging",
    "monitoring",
    "networking",
    "observability",
    "productivity",
    "security",
    "storage",
    "components",
}


def url(value, scheme="https"):
    parsed = urlsplit(value)
    require(
        parsed.scheme == scheme
        and parsed.netloc.lower() == parsed.hostname
        and "." in parsed.hostname
        and not parsed.query
        and not parsed.fragment
        and ".." not in parsed.path.split("/")
        and re.fullmatch(r"[a-zA-Z0-9_./:+-]+", value),
        "invalid source link",
    )


def validate(item, observed):
    name = item["id"]
    require(
        set(item)
        == {
            "id",
            "name",
            "category",
            "tags",
            "website",
            "description",
            "state",
            "task",
            "chart",
            "values",
            "images",
            "inventory",
        }
        and item["state"] == "awaiting-tests"
        and SLUG.fullmatch(name),
        "invalid intake record",
    )
    tags = item["tags"]
    require(
        item["category"] in CATEGORIES
        and isinstance(tags, list)
        and 0 < len(tags) == len(set(tags))
        and all(SLUG.fullmatch(tag) for tag in tags),
        "invalid classification",
    )
    require(
        all(item[k] and item[k].isprintable() for k in ("name", "description", "task"))
        and len(item["description"]) <= 180
        and isinstance(item["values"], dict),
        "invalid listing",
    )
    url(item["website"])
    chart = item["chart"]
    fields = {"repository", "evidence", "version", "appVersion", "published", "archive", "archiveDigest"}
    oci = chart["repository"].startswith("oci://")
    version = chart["version"]
    require(
        set(chart) == (fields | {"manifestDigest"} if oci else fields)
        and HEX.fullmatch(chart["archiveDigest"])
        and re.fullmatch(r"\d+\.\d+\.\d+", version)
        and 0 <= (observed - date.fromisoformat(chart["published"])).days <= 180,
        "invalid chart snapshot",
    )
    for field in ("repository", "archive"):
        url(chart[field], "oci" if oci else "https")
    if oci:
        require(
            chart["archive"] == chart["repository"] + ":" + version
            and HEX.fullmatch(chart["manifestDigest"]),
            "unbound OCI chart",
        )
    else:
        require(chart["archive"].endswith(".tgz"), "expected a chart archive")
    source = chart["evidence"]
    url(source)
    require(
        (not oci and source == chart["repository"] + "/index.yaml")
        or (
            source.startswith("https://artifacthub.io/packages/helm/")
            and source.endswith("/" + name + "/" + version)
        ),
        "missing chart provenance",
    )
    seen = set()
    for image in item["images"]:
        ref, pin = image["ref"].rsplit("@", 1)
        rendered = image["rendered"]
        # Some charts omit the tag when their native digest setting is used.
        repository = ref.rsplit(":", 1)[0] if ":" in ref.rsplit("/", 1)[-1] else ref
        platforms = image["platforms"]
        require(
            set(image) == {"ref", "rendered", "platforms"}
            and HEX.fullmatch(pin)
            and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._:/-]+", ref)
            and rendered in (ref, image["ref"], repository + "@" + pin)
            and rendered not in seen
            and set(platforms) == {"amd64", "arm64"}
            and len(set(platforms.values())) == 2
            and all(HEX.fullmatch(p) for p in platforms.values()),
            "invalid image lock",
        )
        seen.add(rendered)
    require(seen and item["inventory"]["kinds"], "empty workload")


def catalog(update=False):
    config = read(ROOT / "catalog.yaml")
    index = config["helmIntake"]
    require(
        set(index) == {"format", "observed", "path", "records", "digest"}
        and index["format"] == 1
        and index["path"] == "intake/helm"
        and not FOLDER.is_symlink(),
        "invalid intake index",
    )
    records = sorted(p.stem for p in FOLDER.glob("*.json"))
    require(records and (update or records == index["records"]), "incomplete intake index")
    existing = {a["id"] for a in config["applications"]}
    existing.update(a["id"] for a in read(ROOT / "screening.json")["applications"])
    existing.update(read(ROOT / "preview/offers.json"))
    existing.update(p.stem for p in (ROOT / "intake/next-ten").glob("*.json"))
    require(existing.isdisjoint(records), "duplicate application in intake")
    rows = []
    for name in records:
        item = read(FOLDER / (name + ".json"))
        require(item["id"] == name, "filename does not match chart")
        validate(item, date.fromisoformat(index["observed"]))
        rows.append(item)
    pin = digest(encode({r["id"]: digest(encode(r)) for r in rows}))
    if update:
        index.update(records=records, digest=pin)
        (ROOT / "catalog.yaml").write_text(
            json.dumps(config, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
    require(pin == index["digest"], "intake records changed")
    return rows


def check_labels(documents):
    """Reject chart versions that propagate an image digest into resource or pod labels."""
    for doc in documents:
        if not doc:
            continue
        spec = doc.get("spec") or {}
        if doc.get("kind") == "CronJob":
            spec = spec["jobTemplate"]["spec"]
        for resource in (doc, spec.get("template") or {}):
            labels = (resource.get("metadata") or {}).get("labels") or {}
            require(
                all(
                    isinstance(value, str)
                    and len(value) <= 63
                    and re.fullmatch(r"(?:[A-Za-z0-9](?:[A-Za-z0-9_.-]*[A-Za-z0-9])?)?", value)
                    for value in labels.values()
                ),
                "invalid Kubernetes label value",
            )
        yield doc


def render(item, directory, *, lab=False):
    import yaml

    name = item["id"]
    chart = item["chart"]
    path = directory / (name + ".tgz")
    require(
        path.is_file() and not path.is_symlink() and path.stat().st_size <= 32 << 20, "invalid chart file"
    )
    raw = path.read_bytes()
    require(digest(raw) == chart["archiveDigest"], "unexpected chart bytes")
    with tempfile.TemporaryDirectory() as tmp:
        archive = Path(tmp) / "input.tgz"
        archive.write_bytes(raw)
        require(not schema_block(archive), "external chart schema")
        with tarfile.open(archive) as tar:
            meta = yaml.safe_load(tar.extractfile(name + "/Chart.yaml").read())
            require(
                meta["name"] == name
                and meta["version"] == chart["version"]
                and str(meta.get("appVersion") or "") == chart["appVersion"]
                and not meta.get("deprecated"),
                "wrong chart identity",
            )
        args = [
            "helm",
            "template",
            name,
            str(archive),
            "--namespace",
            name,
            "--kube-version",
            "1.36.3" if lab else "1.34.0",
            "--include-crds",
            "--skip-tests",
            "-f",
            "-",
        ]

        def run(*flags):
            return subprocess.check_output(
                [*args, *flags],
                timeout=60,
                input=encode(item["values"]),
                env={"PATH": os.environ["PATH"], "HOME": tmp},
                stderr=subprocess.PIPE,
            )

        output = run()
        expected = {i["rendered"] for i in item["images"]}
        facts = inventory(check_labels(yaml.safe_load_all(output)), expected)
        require(facts == item["inventory"], "resource inventory changed")
        if not lab:
            return
        repeatable = output == run()
        try:
            upgrade = run("--is-upgrade")
        except subprocess.CalledProcessError as exc:
            gate = {
                "forgejo": b"PASSWORDS ERROR",
                "influxdb3-core": b"Could not verify influxdata.com/upgrade",
            }
            if name not in gate or gate[name] not in exc.stderr:
                raise
            status = "blocked"
        else:
            require(
                inventory(check_labels(yaml.safe_load_all(upgrade)), expected) == facts,
                "upgrade inventory changed",
            )
            status = "same inventory"
        return {
            "sourceDigest": digest(encode(item)),
            "repeatable": repeatable,
            "upgrade": status,
        }


def matches(row, category, query):
    fields = [row["id"], row["name"], row["category"], row["description"], *row["tags"]]
    return (not category or row["category"] == category) and query.casefold() in " ".join(fields).casefold()


def trial(row):
    return (FOLDER.parent / "native" / (row["id"] + ".json")).is_file()


def browse(rows):
    lines = [
        "# Marketplace chart candidates",
        "",
        (
            "These charts remain outside Preview. [Native trial results and limits](../native/README.md) · [Review conditions](README.md). "
            "Select a project to visit its website or a chart version to inspect its source, "
            "images, values and acceptance task."
        ),
        "",
    ]
    groups = sorted({r["category"] for r in rows}, key=lambda k: (k == "components", k))
    titles = {k: {"ai": "AI", "components": "Supporting components"}.get(k, k.title()) for k in groups}
    lines += [" · ".join(f"[{t}](#{t.lower().replace(' ', '-')})" for t in titles.values()), ""]
    for group in groups:
        lines += [
            "## " + titles[group],
            "",
            "| Project | Chart | Function | Tags | Native trial |",
            "| --- | --- | --- | --- | --- |",
        ]
        for row in sorted(rows, key=lambda r: r["name"].casefold()):
            if row["category"] != group:
                continue
            result = "Separate" if group == "components" else "Pending"
            if trial(row):
                result = f"[ARM64 + AMD64](../native/{row['id']}.json)"
            lines.append(
                f"| [{row['name']}]({row['website']}) | [{row['chart']['version']}]({row['id']}.json) "
                f"| {row['description']} | {', '.join(row['tags'])} | {result} |"
            )
        lines.append("")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--category", choices=sorted(CATEGORIES))
    parser.add_argument("--query", default="")
    parser.add_argument("--archives", type=Path, help="local directory of <id>.tgz files")
    parser.add_argument("--blobs", type=Path, help="registry metadata named <digest hex>.json")
    parser.add_argument(
        "--update", action="store_true", help="refresh the review index and Markdown directory"
    )
    args = parser.parse_args()
    records = catalog(args.update)
    page = FOLDER / "CATALOG.md"
    require(not page.is_symlink(), "unsafe directory page")
    content = browse(records)
    if args.update:
        page.write_text(content, encoding="utf-8")
    require(page.read_text(encoding="utf-8") == content, "regenerate CATALOG.md with --update")
    rows = [r for r in records if matches(r, args.category, args.query)]
    require(rows, "no matching records")
    if args.archives:
        require(
            subprocess.check_output(["helm", "version", "--template", "{{.Version}}"], text=True).strip()
            == "v3.19.0",
            "expected Helm 3.19.0",
        )
    for row in rows:
        try:
            if args.archives:
                render(row, args.archives)
            if args.blobs:
                for image in row["images"]:
                    verify_image(args.blobs, image)
        except Exception as exc:
            raise ValueError(row["id"] + " failed verification") from exc
        if args.query or args.category:
            print(row["name"], row["chart"]["version"], row["website"], row["description"])
    components = sum(r["category"] == "components" for r in rows)
    print(
        f"{len(rows) - components} app charts, {components} supporting charts, {sum(map(trial, rows))} dual-architecture trials"
    )


if __name__ == "__main__":
    main()
