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
        self.assertEqual(results["headlamp"][1:], ["Helm"] * 2)

    def test_cli_never_certifies_a_browser_installation(self):
        report = markdown(self.data, self.rows, self.receipt)
        rows = report.split("## Application results")[1].splitlines()
        entries = [r for r in rows if r.startswith("| [")]
        self.assertEqual(len(entries), len(self.rows))
        for entry in entries:
            expected = "Pending" if entry.startswith("| [Plex Media Server]") else "Unverified"
            self.assertTrue(entry.endswith(f"| {expected} |"), entry)

    def test_earlier_results_do_not_count_as_new(self):
        self.data["clusters"]["pi5"]["at"] = "2099-01-01T00:00:00+00:00"
        self.assertEqual(validate(self.data, self.rows, self.receipt)["headlamp"][0], "Earlier Helm")
        self.assertIn("**0 passed native K3s", markdown(self.data, self.rows, self.receipt))

    def test_follow_up_by_target(self):
        results = validate(self.data, self.rows, self.receipt)
        items = follow_up(self.rows, results)
        example = [{"id": "jellyfin", "title": "Jellyfin"}]
        earlier = {"jellyfin": ["Held (install task)", "Helm", "Helm"]}
        self.assertEqual(follow_up(example, earlier), ["- **Held (install task)** (Pi5 ARM64) — Jellyfin"])
        self.assertEqual(follow_up(example, {"jellyfin": ["Helm"] * 3}), [])
        group = next(s for s in items if s.startswith("- **Fixture** (Kubelab ARM64, Kubelab AMD64) — "))
        self.assertIn("pgAdmin 4", group.split(" — ")[1].split(", "))
        self.assertIn("- **Dry run · Missing API** (Pi5 ARM64) — Graylog, Zammad", items)
        self.assertIn("Memos", " ".join(items))
        self.assertFalse(any("Plex" in item for item in items))

    def test_follow_up_clears_on_retest(self):
        rows = [{"id": "demo", "title": "Demo"}]
        self.assertEqual(follow_up(rows, {"demo": ["Helm", "Dry run", "Dry run"]}), [])

    def test_previous_profile_cannot_certify_replacement(self):
        result = validate(self.data, self.rows, self.receipt)
        self.assertEqual(result["jellyfin"], ["Earlier Helm"] * 3)
        del self.apps["jellyfin"]["previousProfile"]
        self.reject("stale lab record")

    def test_changed_history_rejected(self):
        old = self.apps["jellyfin"]["previousProfile"]
        old["proof"] = "sha256:" + "f" * 64
        self.reject("stale lab record")
        old["package"] = self.receipt["entries"]["jellyfin"]["package"]
        self.reject("unverified previous profile")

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

    def test_nvme_receipts_require_matching_claims(self):
        runs = self.apps["seerr"]["runs"]
        pins = ["sha256:" + "a" * 64]
        proof = dict(install=pins, restart=pins)
        runs["pi5"]["nvme"] = proof
        validate(self.data, self.rows, self.receipt)
        for change in (dict(install=[]), dict(restart=[]), dict(restart=["sha256:" + "b" * 64]),
                       dict(install=["raw"], restart=["raw"])):
            runs["pi5"]["nvme"] = proof | change
            self.reject("invalid SSD")
        del runs["pi5"]["nvme"]
        runs["amd"]["nvme"] = proof
        self.reject("invalid SSD")

    def test_plex_excluded(self):
        self.apps["plex"]["runs"] = self.apps["headlamp"]["runs"]
        self.reject("Plex")
