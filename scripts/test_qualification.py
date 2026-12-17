"""All successful evidence here is synthetic and stays in a temp directory."""
import datetime as dt
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from candidates import ROOT, build, digest, encode, read
from qualification import matrix, verify, CHECKS, REVIEW


class Qualification(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.path = Path(temporary.name)
        self.inputs = build()
        self.data = read(ROOT / "screening.json")
        self.now = dt.date(2026, 12, 17)
        self.key = self.path / "key"
        self.run_ssl("genpkey", "-algorithm", "ED25519", "-out", self.key)
        self.public = self.run_ssl("pkey", "-in", self.key, "-pubout", "-outform", "DER")[-32:].hex()
        self.id = "stirling-pdf"
        self.app = next(a for a in self.data["applications"] if a["id"] == self.id)
        files = json.loads(self.inputs[self.id])["files"]
        self.template = files["template.yaml"]
        raw = encode({"template": self.template, "lock": files["chart.lock.json"],
                      "simulation": {"status": "eligible"}})
        (self.path / (self.id + ".package.json")).write_bytes(raw)
        self.package_pin = digest(raw)
        self.item = dict(source=digest(self.inputs[self.id]), package=digest(raw),
                         task=self.app["task"], reviewed="2026-12-16", checks=sorted(REVIEW), runs=[])
        for row in sorted(matrix(self.template)):
            report = dict(id=self.id, package=digest(raw), task=self.app["task"],
                          scope=list(row), checks=sorted(CHECKS), native=True, observed="2026-12-16")
            payload = encode(report)
            h = digest(payload)
            (self.path / (h[7:] + ".json")).write_bytes(payload)
            self.item["runs"].append(h)
        self.record = dict(format="clusterdesk-qualification-v1", host="1"*40, catalog="2"*40,
                           policy=digest(b"test"), applications={self.id: self.item})
        self.sign()

    def run_ssl(self, *args):
        return subprocess.check_output(["openssl", *args], stderr=subprocess.DEVNULL)

    def sign(self):
        path = self.path / "review.json"
        path.write_bytes(encode(self.record))
        self.run_ssl("pkeyutl", "-sign", "-inkey", self.key, "-rawin", "-in", path,
                     "-out", self.path / "review.sig")

    def check(self):
        # Other report tests use the temporary package as their trusted baseline.
        with patch("qualification.package_pins", return_value={self.id: self.package_pin}):
            return verify(self.path, self.public, "1"*40, "2"*40, digest(b"test"),
                          self.data, self.inputs, self.now)

    def test_signed_substitute_package(self):
        # Consistent signatures and runs for a synthetic package must not count.
        with self.assertRaisesRegex(ValueError, "reviewed package"):
            verify(self.path, self.public, "1"*40, "2"*40, digest(b"test"),
                   self.data, self.inputs, self.now)

    def test_matrix(self):
        self.assertEqual(self.check(), {self.id})
        jelly = json.loads(self.inputs["jellyfin"])["files"]["template.yaml"]
        self.assertEqual(len(matrix(jelly)), 8)

    def test_tamper(self):
        (self.path / "review.json").write_bytes(encode(self.record) + b" ")
        with self.assertRaises(ValueError):
            self.check()

    def test_incomplete(self):
        self.item["runs"].pop()
        self.sign()
        with self.assertRaises(ValueError):
            self.check()

    def test_duplicate(self):
        self.item["runs"][1] = self.item["runs"][0]
        self.sign()
        with self.assertRaises(ValueError):
            self.check()

    def test_stale(self):
        self.now += dt.timedelta(days=91)
        with self.assertRaises(ValueError):
            self.check()

    def test_wrong_source(self):
        self.inputs[self.id] += b" "
        with self.assertRaises(ValueError):
            self.check()

    def test_wrong_host(self):
        self.record["host"] = "3"*40
        self.sign()
        with self.assertRaises(ValueError):
            self.check()

    def test_forged_task(self):
        self.item["task"] = "check health only"
        self.sign()
        with self.assertRaises(ValueError):
            self.check()

    def test_missing_report(self):
        (self.path / (self.item["runs"][0][7:] + ".json")).unlink()
        with self.assertRaises(ValueError):
            self.check()

class DistributionTests(unittest.TestCase):
    def test_oci_evidence(self):
        from screening import check
        data = read(ROOT / "screening.json")
        packages = build()
        self.assertEqual(check(data, packages)["oci"], 4)
        chart = next(c for app in data["applications"] for c in app["charts"] if c.get("oci"))
        for key, value in (("repository", "oci://example.invalid/unsupported"),
                           ("manifest", "mutable"), ("checked", "2099-01-01")):
            prior = chart["oci"][key]
            chart["oci"][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                check(data, packages)
            chart["oci"][key] = prior
        del chart["oci"]
        with self.assertRaises(ValueError):
            check(data, packages)
