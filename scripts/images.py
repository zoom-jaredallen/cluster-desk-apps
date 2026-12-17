"""Verify local registry metadata by digest without fetching or executing images."""
import argparse
import json
from pathlib import Path

from candidates import HEX, ROOT, build, digest, read, require, unique
from review import review

INDEX = {"application/vnd.oci.image.index.v1+json",
         "application/vnd.docker.distribution.manifest.list.v2+json"}
MANIFEST = {"application/vnd.oci.image.manifest.v1+json",
            "application/vnd.docker.distribution.manifest.v2+json"}
CONFIG = {"application/vnd.oci.image.config.v1+json",
          "application/vnd.docker.container.image.v1+json"}


def blob(folder, pin, descriptor=None):
    require(HEX.fullmatch(pin), "invalid image digest")
    path = folder / (pin[7:] + ".json")
    require(not path.is_symlink() and path.is_file() and 0 < path.stat().st_size <= 2 << 20,
            "missing or unsafe metadata for " + pin)
    raw = path.read_bytes()
    require(digest(raw) == pin and (descriptor is None or descriptor["size"] == len(raw)),
            "registry metadata digest or size changed")
    doc = json.loads(raw, object_pairs_hook=unique)
    require(isinstance(doc, dict), "expected a metadata object")
    return doc


def verify_image(folder, image):
    index = blob(folder, image["ref"].rsplit("@", 1)[-1])
    require(index["schemaVersion"] == 2 and index["mediaType"] in INDEX,
            "unsupported image index")
    for arch in ("amd64", "arm64"):
        rows = [m for m in index["manifests"] if (m.get("platform") or {}).get("os") == "linux"
                and m["platform"].get("architecture") == arch]
        require(len(rows) == 1, "missing or ambiguous native platform " + arch)
        row = rows[0]
        allowed = ("", "v8") if arch == "arm64" else ("", "v1")
        require(row["platform"].get("variant", "") in allowed and row["mediaType"] in MANIFEST
                and row["digest"] == image["platforms"][arch], "platform or digest mismatch")
        manifest = blob(folder, row["digest"], row)
        require(manifest["schemaVersion"] == 2 and
                manifest.get("mediaType", row["mediaType"]) == row["mediaType"], "wrong manifest")
        descriptor = manifest["config"]
        require(descriptor["mediaType"] in CONFIG, "unsupported configuration")
        cfg = blob(folder, descriptor["digest"], descriptor)
        require(cfg.get("os") == "linux" and cfg.get("architecture") == arch
                and cfg.get("variant", "") in allowed, "image configuration disagrees with platform")


def verify(folder):
    review()
    bundles = build()
    require(read(ROOT / "candidates.lock") == {name: digest(data) for name, data in bundles.items()},
            "candidate sources differ from lock")
    inventory = read(ROOT / "screening.json")["applications"]
    count = 0
    for project in inventory:
        name = project["id"]
        if name in bundles:
            charts = [json.loads(bundles[name])["files"]["chart.lock.json"]]
        else:
            charts = read(ROOT / "review" / (name + ".json"))["charts"]
        for chart in charts:
            for image in chart["images"]:
                verify_image(folder, image)
                count += 1
    print(f"{len(inventory)} projects, {count} image indexes, {count*2} native manifest and configuration pairs")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metadata", type=Path, required=True)
    verify(parser.parse_args().metadata)
