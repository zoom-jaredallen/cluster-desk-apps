"""Preflight or stale evidence must never count as a successful installation."""

import unittest
from copy import deepcopy

from lab_matrix import RECEIPT, REPORT, RESULTS, follow_up, inventory, markdown, read, validate


class MatrixTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.receipt = read(RECEIPT)
        cls.rows = inventory(cls.receipt)
        cls.original = read(RESULTS)

    def setUp(self):
        self.data = deepcopy(self.original)
        self.apps = self.data["apps"]

    def reject(self, message):
        with self.assertRaisesRegex(ValueError, message):
            validate(self.data, self.rows, self.receipt)

    def test_report(self):
        self.assertEqual(read(REPORT), markdown(self.data, self.rows, self.receipt))
        results = validate(self.data, self.rows, self.receipt)
        self.assertEqual(results["plex"], ["Pending"] * 3)
        self.assertEqual(results["rocketadmin"], ["Rejected"] * 3)
        self.assertEqual(results["memos"][1:], ["Fixture", "Fixture"])
        self.assertEqual(results["headlamp"], ["Helm"] * 3)

    def test_follow_up_by_target(self):
        results = validate(self.data, self.rows, self.receipt)
        items = follow_up(self.rows, results)
        self.assertIn("- **Held (install task)** (Pi5 ARM64) — Jellyfin", items)
        self.assertIn("- **Fixture** (Kubelab ARM64, Kubelab AMD64) — pgAdmin 4", items)
        self.assertIn("- **Dry run · Missing API** (Pi5 ARM64) — Graylog, Zammad", items)
        self.assertEqual(sum("Memos" in item for item in items), 1)
        self.assertFalse(any("Plex" in item for item in items))

    def test_follow_up_clears_on_retest(self):
        rows = [{"id": "demo", "title": "Demo"}]
        self.assertEqual(follow_up(rows, {"demo": ["Helm", "Dry run", "Dry run"]}), [])

    def test_missing_target(self):
        del self.apps["headlamp"]["runs"]["pi5"]
        self.reject("missing target")

    def test_cross_cluster(self):
        runs = self.apps["headlamp"]["runs"]
        runs["pi5"] = runs["arm"]
        self.reject("wrong lab target")

    def test_image_mismatch(self):
        self.apps["headlamp"]["runs"]["amd"]["steps"][0]["image"] = "sha256:" + "a" * 64
        self.reject("image")

    def test_reused_pod(self):
        steps = self.apps["headlamp"]["runs"]["pi5"]["steps"]
        steps[1]["pod"] = steps[0]["pod"]
        self.reject("pod evidence reused")

    def test_missing_cleanup(self):
        self.apps["headlamp"]["runs"]["pi5"]["cleanup"] = False
        self.reject("cleanup")

    def test_no_second_observation(self):
        self.apps["headlamp"]["runs"]["pi5"]["steps"].pop()
        self.reject("missing second observation")

    def test_extra_fields(self):
        self.apps["headlamp"]["runs"]["pi5"]["output"] = "private"
        self.reject("unexpected lab fields")

    def test_no_fixtures_as_helm(self):
        self.apps["memos"]["runs"]["amd"]["stage"] = "initial"
        self.reject("mode mismatch")

    def test_no_empty_admission(self):
        self.apps["graylog"]["checks"]["pi5"].update(status="accepted", count=0)
        self.reject("workload count")

    def test_changed_profile(self):
        self.apps["headlamp"]["source"] = self.apps["memos"]["source"]
        self.reject("stale lab record")

    def test_plex_excluded(self):
        self.apps["plex"]["runs"] = self.apps["headlamp"]["runs"]
        self.reject("Plex")
