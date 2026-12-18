"""Keep static evidence outside the signed Preview and installation workflows."""

import unittest
from copy import deepcopy
from datetime import date, timedelta

from candidates import ROOT, read
from helm_intake import FOLDER, browse, catalog, check_labels, matches, validate


class IntakeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = catalog()
        cls.observed = date.fromisoformat(read(ROOT / "catalog.yaml")["helmIntake"]["observed"])

    def test_separation(self):
        ids = {r["id"] for r in self.rows}
        self.assertTrue(ids.isdisjoint(read(ROOT / "packages.lock")))
        self.assertTrue(ids.isdisjoint(read(ROOT / "candidates.lock")))
        self.assertTrue(ids.isdisjoint(read(ROOT / "preview/offers.json")))
        self.assertNotIn("plex", ids)
        self.assertEqual(browse(self.rows), (FOLDER / "CATALOG.md").read_text())

    def test_label_drift(self):
        doc = {"kind": "Deployment", "spec": {"template": {"metadata": {"labels": {"version": "v1.0"}}}}}
        self.assertEqual(list(check_labels([doc])), [doc])
        for value in ("v1@sha256:" + "a" * 64, "a" * 64, "v1:bad", "-start", True):
            doc["spec"]["template"]["metadata"]["labels"]["version"] = value
            with self.subTest(label=value), self.assertRaises(ValueError):
                list(check_labels([doc]))

    def test_digest_only_render(self):
        row = deepcopy(next(r for r in self.rows if r["id"] == "pyroscope"))
        image = next(i for i in row["images"] if "/alloy@" in i["rendered"])
        validate(row, self.observed)
        image["rendered"] = "unrelated.io/alloy@" + image["ref"].split("@")[-1]
        with self.assertRaises(ValueError):
            validate(row, self.observed)

    def test_search(self):
        row = next(r for r in self.rows if r["id"] == "milvus")
        self.assertTrue(matches(row, "databases", "VECTORS"))
        self.assertTrue(matches(row, None, "MiLvUs"))
        self.assertFalse(matches(row, "components", "vectors"))

    def test_invalid_scope(self):
        for change in (
            {"state": "preview"},
            {"qualified": True},
            {"website": "http://example.org"},
            {"category": " "},
            {"tags": ["ai", "ai"]},
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate(dict(self.rows[0], **change), self.observed)

    def test_invalid_distribution(self):
        for change in (
            {"manifestDigest": "bad"},
            {"version": "1.2.0-beta.1"},
            {"published": str(self.observed - timedelta(days=181))},
            {"archive": "oci://example.org/other:1.2.3"},
            {"evidence": "https://example.org/"},
            {"archiveDigest": "unverified"},
        ):
            row = deepcopy(next(r for r in self.rows if "manifestDigest" in r["chart"]))
            row["chart"].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate(row, self.observed)

    def test_missing_or_mismatched_images(self):
        for problem in ("missing", "identical", "wrong-tag", "duplicate"):
            row = deepcopy(self.rows[0])
            image = row["images"][0]
            if problem == "missing":
                del image["platforms"]["arm64"]
            elif problem == "identical":
                image["platforms"]["arm64"] = image["platforms"]["amd64"]
            elif problem == "wrong-tag":
                image["rendered"] += "-other"
            else:
                row["images"].append(image)
            with self.subTest(problem=problem), self.assertRaises(ValueError):
                validate(row, self.observed)
