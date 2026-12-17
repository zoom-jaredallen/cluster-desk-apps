"""Synthetic OCI descriptor chains. No registry access."""
import tempfile
from pathlib import Path
import unittest

from candidates import digest, encode
from images import verify_image


class ImageProof(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name)

    def blob(self, kind, value):
        raw = encode(value)
        pin = digest(raw)
        (self.path / (pin[7:] + ".json")).write_bytes(raw)
        return {"size": len(raw), "digest": pin,
                "mediaType": f"application/vnd.oci.image.{kind}.v1+json"}

    def fixture(self, bad=""):
        rows, pair = [], {}
        for arch in ("arm64", "amd64"):
            platform = {"os": "linux", "architecture": arch}
            config = self.blob("config", dict(platform, os="windows") if bad == "os" else platform)
            if bad == "size":
                config["size"] += 1
            if bad == "changed":
                (self.path / (config["digest"][7:] + ".json")).write_bytes(b"{}")
            child = self.blob("manifest", {"schemaVersion": 2, "config": config})
            child["platform"] = dict(platform)
            if bad == "variant":
                child["platform"]["variant"] = "v9"
            rows.append(child)
            pair[arch] = child["digest"]
        if bad == "ambiguous":
            rows.append(rows[0])
        if bad == "missing":
            rows.pop()
        if bad == "swapped":
            pair["arm64"], pair["amd64"] = pair["amd64"], pair["arm64"]
        root = self.blob("index", {"schemaVersion": 2, "manifests": rows,
                         "mediaType": "application/vnd.oci.image.index.v1+json"})
        return {"ref": "sample:1@" + root["digest"], "platforms": pair}

    def test_native_pair(self):
        verify_image(self.path, self.fixture())

    def test_incomplete_or_inconsistent_chain(self):
        for bad in ("os", "size", "changed", "variant", "ambiguous", "missing", "swapped"):
            with self.subTest(case=bad), self.assertRaises(ValueError):
                verify_image(self.path, self.fixture(bad))
