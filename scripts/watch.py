"""Read-only Helm feed monitor. No cluster credentials or signing material."""

import argparse
import gzip
import io
import json
import os
import re
import subprocess
import tarfile
from pathlib import Path, PurePosixPath
from urllib.parse import urljoin, urlsplit

from candidates import ROOT, HEX, digest, encode, read, require, unique

ADDITIONS = (
    "emqx",
    "open-webui",
    "renovate",
    "rustfs",
    "seerr",
    "valkey",
    "victoria-metrics-single",
)
INTAKE = ("grafana", "victoria-logs-single")
PILOTS = ("headlamp", "jellyfin", "stirling-pdf") + ADDITIONS + INTAKE
OWNERS = {
    "headlamp": "kubernetes-sigs/headlamp",
    "grafana": "grafana-community/helm-charts",
    "victoria-logs-single": "victoriametrics/helm-charts",
    "jellyfin": "jellyfin/jellyfin-helm",
    "stirling-pdf-chart": "stirling-tools/stirling-pdf-chart",
    "plex-media-server": "plexinc/pms-docker",
    "valkey": "valkey-io/valkey-helm",
    "renovate": "renovatebot/helm-charts",
    "victoria-metrics-single": "victoriametrics/helm-charts",
}
VERSION = re.compile(r"(?:0|[1-9][0-9]{0,8})(?:\.(?:0|[1-9][0-9]{0,8})){2}")


def stable(value):
    return isinstance(value, str) and VERSION.fullmatch(value)


def number(v):
    require(stable(v), "not a stable release")
    return tuple(map(int, v.split(".")))


def choose(dist, versions):
    valid = [v for v in versions if stable(v)]
    require(dist["version"] in valid, "approved release withdrawn")
    require(len(valid) == len(set(valid)), "ambiguous stable releases")
    return max(valid, key=number)


def github_url(dist, path):
    url = urljoin(dist["repository"].rstrip("/") + "/", path)
    dest = urlsplit(url)
    owner = OWNERS.get(dist["name"])
    require(
        dest.scheme == "https"
        and not dest.fragment
        and not dest.query
        and re.fullmatch(r"/[A-Za-z0-9./_+-]+", dest.path)
        and ".." not in dest.path
        and (
            dest.netloc == urlsplit(dist["repository"]).netloc
            or (
                owner
                and dest.netloc == "github.com"
                and dest.path.lower().startswith("/" + owner + "/releases/download/")
            )
        ),
        "unapproved chart origin",
    )
    return url


def get(url, limit=8 << 20, headers=None):
    # No netrc, cookies, ambient registry login or cross-host bearer redirects.
    for _ in range(5):
        args = [
            "curl",
            "-q",
            "-fs",
            "--proto",
            "=https",
            "--max-time",
            "40",
            "--retry",
            "2",
            "--max-filesize",
            str(limit),
            "-w",
            "\\n%{http_code} %{redirect_url}",
        ]
        for header in headers or []:
            args.extend(["-H", header])
        p = subprocess.run([*args, url], stdout=subprocess.PIPE, timeout=135)
        require(p.returncode == 0, f"download failed (curl {p.returncode})")
        data, status = p.stdout.rsplit(b"\n", 1)
        code, target = status.decode().split(" ", 1)
        if code == "200":
            require(0 < len(data) <= limit, "invalid response size")
            return data
        if (url, target) == (
            "https://stirling-tools.github.io/Stirling-PDF-chart/index.yaml",
            "http://docs.stirlingpdf.com/Stirling-PDF-chart/index.yaml",
        ):
            url = "https://docs.stirlingpdf.com/Stirling-PDF-chart/index.yaml"
            continue
        dest = urlsplit(target)
        require(
            code in ("301", "302", "303", "307", "308")
            and dest.scheme == "https"
            and dest.netloc
            in (
                "release-assets.githubusercontent.com",
                "objects.githubusercontent.com",
                "pkg-containers.githubusercontent.com",
                urlsplit(url).netloc,
            ),
            "unapproved redirect or HTTP " + code,
        )
        headers, url = [], target
    raise ValueError("redirect loop")


def load_yaml(raw):
    import yaml

    return yaml.load(raw, Loader=yaml.CSafeLoader)


def oci(dist, pinned=False):
    path = dist["repository"].removeprefix("oci://ghcr.io/") + "/" + dist["name"]
    require(
        re.fullmatch(r"[a-z0-9.-]+/[a-z0-9.-]+/[a-z0-9.-]+", path),
        "unknown OCI registry",
    )
    token = json.loads(
        get(
            "https://ghcr.io/token?service=ghcr.io&scope=repository:" + path + ":pull",
            65536,
        )
    )["token"]
    require(re.fullmatch(r"[a-zA-Z0-9._=+/-]+", token), "invalid token")
    auth = ["Authorization: Bearer " + token]
    base = "https://ghcr.io/v2/" + path
    versions = json.loads(get(base + "/tags/list?n=10000", headers=auth))["tags"]
    require(len(versions) < 10000, "incomplete tag list")
    version = choose(dist, versions)
    if pinned:
        version = dist["version"]

    def fetch(v):
        raw = get(
            base + "/manifests/" + v,
            headers=auth + ["Accept: application/vnd.oci.image.manifest.v1+json"],
        )
        if v == dist["version"]:
            require(digest(raw) == dist["manifestDigest"], "republished OCI manifest")
        doc = json.loads(raw, object_pairs_hook=unique)
        (layer,) = [
            x
            for x in doc["layers"]
            if x["mediaType"] == "application/vnd.cncf.helm.chart.content.v1.tar+gzip"
        ]
        require(HEX.fullmatch(layer["digest"]), "invalid chart layer")
        data = get(base + "/blobs/" + layer["digest"], headers=auth)
        require(
            digest(data) == layer["digest"] and len(data) == layer["size"],
            "OCI chart changed",
        )
        return data, digest(raw)

    old, base = fetch(dist["version"])
    new, manifest = (old, base) if version == dist["version"] else fetch(version)
    return version, old, new, manifest


def feed(dist, pinned=False):
    if dist["repository"].startswith("oci://"):
        return oci(dist, pinned)
    index = get(github_url(dist, "index.yaml"), 24 << 20)
    rows = load_yaml(index)["entries"][dist["name"]]
    versions = [r["version"] for r in rows if not r.get("deprecated")]
    latest = choose(dist, versions)
    if pinned:
        latest = dist["version"]

    def fetch(v):
        (row,) = [r for r in rows if r["version"] == v]
        data = get(github_url(dist, row["urls"][0]))
        require(
            digest(data) == "sha256:" + row["digest"].removeprefix("sha256:"),
            "chart hash mismatch",
        )
        return data

    old = fetch(dist["version"])
    return latest, old, old if latest == dist["version"] else fetch(latest)


def unpack(raw, name, version):
    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as f:
        buf = f.read((32 << 20) + 1)
    require(len(buf) <= 32 << 20, "expanded chart too large")
    files = {}
    with tarfile.open(fileobj=io.BytesIO(buf), mode="r:") as archive:
        for row in archive:
            path = PurePosixPath(row.name)
            require(
                row.isfile()
                and len(path.parts) > 1
                and path.parts[0] == name
                and ".." not in path.parts
                and str(path) == row.name
                and row.name not in files
                and len(files) < 4096,
                "unsafe chart member",
            )
            files[row.name] = archive.extractfile(row).read()
    meta = load_yaml(files.pop(name + "/Chart.yaml"))
    require(
        meta["version"] == version
        and meta["name"] == name
        and not meta.get("deprecated"),
        "wrong chart identity",
    )
    del meta["version"]
    return meta, files


def name_has_vendored_dependencies(name, chart):
    meta, files = chart
    return all(
        name + "/charts/" + d.get("alias", d["name"]) + "/Chart.yaml" in files
        for d in meta["dependencies"]
    )


def result(app, dist, version):
    if version == dist["version"]:
        return "current"
    if app not in PILOTS or number(version)[0] != number(dist["version"])[0]:
        return "review"
    return "candidate"


class ChangedChart(ValueError):
    def __init__(self, report, message):
        super().__init__(message)
        self.report = {**report, "state": "held", "reason": message}


def evidence(app, dist, rehearsal=False, baseline=False):
    version, old, new, *manifest = feed(dist, (baseline or rehearsal) and app in PILOTS)
    require(digest(old) == dist["archiveDigest"], "approved release republished")
    previous = unpack(old, dist["name"], dist["version"])
    proposed = unpack(new, dist["name"], version)
    state = result(app, dist, version)
    if rehearsal and app in PILOTS:
        version, new, proposed, state = dist["version"], old, previous, "rehearsal"
    report = dict(
        app=app, version=version, base=dist["version"], archive=digest(new), state=state
    )
    if manifest:
        report["manifest"] = manifest[0]
        report["previousManifest"] = dist["manifestDigest"]
    if state in ("candidate", "rehearsal"):
        # Even a dormant template can become active with different cluster capabilities.
        if previous != proposed:
            message = "chart contents or metadata changed beyond version"
            if previous[0].get("appVersion") != proposed[0].get("appVersion"):
                message = "application version changed, review images and chart"
            raise ChangedChart(report, message)
        if proposed[0].get("dependencies"):
            require(
                app in ("renovate", "open-webui", "victoria-metrics-single", "victoria-logs-single"),
                "dependencies need review",
            )
            # Both Chart.lock and every vendored byte were compared above.
            require(
                name_has_vendored_dependencies(dist["name"], proposed),
                "missing vendored dependencies",
            )
    return report, old, new


def enrollment():
    selected = os.getenv("PROFILE")
    require(not selected or selected in PILOTS, "unknown profile")
    return (selected,) if selected else INTAKE


def prepare(app, path, rehearsal=False, bootstrap=False):
    base = ROOT / "applications" / app
    template = read(base / "template.yaml")
    dist = template["spec"]["distribution"]
    baseline = bootstrap or (os.getenv("ENROLL") == "true" and app in enrollment())
    report, old, new = evidence(app, dist, rehearsal, baseline)
    if baseline and app in PILOTS:
        require(
            not rehearsal and report["state"] == "current",
            "bootstrap requires the exact baseline",
        )
        report["state"] = "baseline"
    if report["state"] not in ("candidate", "rehearsal", "baseline"):
        return report
    from compare import compare

    path.mkdir(parents=True, exist_ok=True)
    report["proof"] = compare(app, path, template, old, new, report)
    return report


def scan(rehearsal, directory):
    rows, jobs = [], []
    selected = enrollment()
    enroll = os.getenv("ENROLL") == "true"
    require(
        not os.getenv("PROFILE") or enroll or rehearsal,
        "select a profile only for rehearsal or enrollment",
    )
    for row in read(ROOT / "catalog.yaml")["applications"]:
        app = row["id"]
        if (enroll or os.getenv("PROFILE")) and app not in selected:
            continue
        try:
            report = prepare(
                app, directory / app, rehearsal, os.getenv("BOOTSTRAP") == "true"
            )
            if "proof" in report:
                for arch in ("amd64", "arm64"):
                    jobs.append(
                        dict(
                            app=app,
                            arch=arch,
                            proof=report["proof"][7:],
                            runner="ubuntu-24.04" + ("-arm" if arch == "arm64" else ""),
                        )
                    )
        except ChangedChart as change:
            report = change.report
        except Exception as e:
            # Never echo raw registry errors or untrusted chart text to Actions.
            message = (
                str(e)
                if type(e) is ValueError and re.fullmatch(r"[ \w().-]{1,100}", str(e))
                else type(e).__name__
            )
            report = dict(app=app, state="held", reason=message)
        rows.append(report)
        print(encode(report).decode(), flush=True)
    if enroll or os.getenv("PROFILE"):
        require(
            sorted(j["app"] for j in jobs) == sorted(selected * 2),
            "incomplete baseline matrix",
        )
    if os.getenv("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as out:
            print("jobs=" + encode(jobs).decode(), file=out)
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as out:
            print(
                "### Official chart checks\n\nApp | Pinned | Observed | Decision\n---|---|---|---",
                file=out,
            )
            for r in rows:
                print(
                    r["app"],
                    r.get("base", "—"),
                    r.get("version", "—"),
                    r["state"] + " " + r.get("reason", ""),
                    sep=" | ",
                    file=out,
                )
            print(
                "\nReview requires a new scope assessment or native test profile. Rehearsals never promote.",
                file=out,
            )
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rehearse", action="store_true")
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    scan(args.rehearse, args.directory)
