"""Publication evidence, trial results and static metadata are different levels of assurance."""

import unittest
from copy import deepcopy

from app_status import RECEIPT, REPORT, inventory, markdown, preview_rows, read
from helm_intake import catalog, trial


class AppStatusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.receipt = read(RECEIPT)
        cls.rows = inventory(cls.receipt)
        cls.apps = {row["id"]: row for row in cls.rows}

    def test_directory(self):
        self.assertEqual(markdown(self.rows, self.receipt), read(REPORT))
        self.assertEqual(len(self.rows), len(self.apps))
        self.assertIn("nextcloud", self.apps)
        self.assertNotIn("nextcloud-aio", self.apps)
        for record in catalog():
            self.assertEqual(record["id"] in self.apps, record["category"] != "components")
        for row in self.rows:
            self.assertTrue((REPORT.parent / row["source"]).is_file())

    def test_queue_matches_untried_charts(self):
        queue = read(REPORT.parent / "native/QUEUE.md")
        for row in catalog():
            link = f"](../helm/{row['id']}.json)"
            pending = row["category"] != "components" and not trial(row)
            self.assertEqual(queue.count(link), int(pending), row["id"])

    def test_levels(self):
        for arch in ("arm64", "amd64"):
            self.assertEqual(self.apps["plex"][arch], "Partial")
            self.assertEqual(self.apps["forgejo"][arch], "Lab")
            self.assertEqual(self.apps["grafana"][arch], "Preview")
            for row in self.rows:
                if row["state"] == "Screened":
                    self.assertEqual(row[arch], "Pending")
        self.assertEqual(self.apps["plex"]["state"], "Pending")

    def test_no_proof_no_credit(self):
        copy = deepcopy(self.receipt)
        del copy["entries"]["grafana"]["proof"]
        row = next(r for r in preview_rows(copy) if r["id"] == "grafana")
        self.assertEqual((row["amd64"], row["arm64"]), ("Pending", "Pending"))

    def test_blocked_profile_never_qualifies(self):
        copy = deepcopy(self.receipt)
        copy["entries"]["plex"]["proof"] = copy["entries"]["grafana"]["proof"]
        with self.assertRaises(ValueError):
            list(preview_rows(copy))

    def test_invalid_proof(self):
        copy = deepcopy(self.receipt)
        copy["entries"]["grafana"]["proof"] = "passed"
        with self.assertRaises(ValueError):
            list(preview_rows(copy))
