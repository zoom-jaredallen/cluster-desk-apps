"""Count screening evidence separately from candidates and qualified releases."""
import argparse
import collections
import datetime
import re
from urllib.parse import urlsplit

from candidates import HEX, ROOT, build, read, require


def check(data, packages):
    require(set(data) == {"format", "observed", "applications"} and data["format"] == 1, "unknown format")
    snapshot = datetime.date.fromisoformat(data["observed"])
    ids = set()
    sources = set()
    waves = collections.Counter()
    charts = images = indexed = 0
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
            for link in [app["source"], *(i["source"] for i in chart["images"])]:
                url = urlsplit(link)
                require(url.scheme == "https" and url.hostname and not url.username and
                        not url.password and not url.query and not url.fragment, "unsafe reference")
    require(waves["Pilot"] == 3 and len(ids) >= 20, "recruit a reserve")
    require(set(packages).intersection(ids) >= {a["id"] for a in data["applications"] if a["wave"] == "Pilot"},
            "missing pilot")
    return dict(screened=len(ids), charts=charts, indexed=indexed, imageObservations=images,
                candidateBundles=len(packages), screenedCandidates=len(set(packages).intersection(ids)),
                infrastructureIncluded=0, qualified=0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-qualified", action="store_true")
    args = parser.parse_args()
    # build rejects non-empty stable and all self-asserted qualification.
    # Until independent release evidence exists, fail closed on promotion.
    counts = check(read(ROOT / "screening.json"), build())
    print(counts)
    if args.require_qualified and counts["qualified"] < 20:
        raise SystemExit("Promotion blocked. Need 20 independently qualified applications.")
