"""Regression checks on the offline evidence. No cluster or signing access."""
from copy import deepcopy
import unittest

from lab_intake import BATCH, read, validate


class LabIntakeTests(unittest.TestCase):
    def test_complete_batch(self):
        apps = sorted(BATCH.glob("*.json"))
        self.assertEqual(len(apps), 10)
        for path in apps:
            with self.subTest(app=path.stem):
                item = read(path)
                self.assertEqual(path.stem, item["id"])
                validate(item)

    def test_no_promotion_from_partial_or_replayed_runs(self):
        record = read(BATCH / "grafana.json")
        for problem in ("absent", "wrong-image", "same-pod", "early", "promote"):
            item = deepcopy(record)
            arm = item["runs"]["arm64"]
            checks = arm["observations"]
            if problem == "absent":
                del item["runs"]["amd64"]
            elif problem == "wrong-image":
                checks["change"]["observedImage"] = item["image"]["platforms"]["amd64"]
            elif problem == "same-pod":
                checks["restart"]["podDigest"] = checks["install"]["podDigest"]
            elif problem == "early":
                arm["cleanup"] = arm["started"]
            else:
                item["status"] = "preview"
            with self.subTest(problem=problem), self.assertRaises(ValueError):
                validate(item)

    def test_shared_database_and_identity_regressions(self):
        values = read(BATCH / "gitea.json")["values"]
        self.assertEqual(values["strategy"]["type"], "Recreate")
        self.assertEqual(values["gitea"]["config"]["database"]["DB_TYPE"], "sqlite3")
        self.assertTrue(values["gitea"]["config"]["server"]["DISABLE_SSH"])
        tasks = read(BATCH / "vikunja.json")["values"]["vikunja"]
        self.assertFalse(tasks["automountServiceAccountToken"])
        self.assertEqual(tasks["env"]["VIKUNJA_DATABASE_PATH"], "/db/vikunja.db")
        self.assertNotEqual(tasks["persistence"]["data"]["existingClaim"],
                            tasks["persistence"]["database"]["existingClaim"])
