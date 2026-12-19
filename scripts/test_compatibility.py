import unittest
from compatibility import constraints, classify, generate, REPORT, read


class CompatibilityTests(unittest.TestCase):
    def test_overlapping_requirements(self):
        facts = dict(kinds=["Job", "Role", "ClusterRoleBinding"], unverifiedAccounts=1,
                     createdClaims=1, createdSecrets=1, hooks=1, mutableImages=1)
        self.assertEqual(constraints(facts), ["identity", "claims", "secrets", "jobs",
                                             "hooks", "namespace RBAC", "cluster RBAC", "images"])

    def test_local_hold_beats_published_state(self):
        self.assertEqual(classify("Preview", ["Helm", "Held (install task)", "Helm"], []), "Held")
        self.assertEqual(classify("Preview", ["Helm"] * 3, []), "Published")
        self.assertEqual(classify("Screened", ["Helm"] * 3, []), "Lab")
        self.assertEqual(classify("Screened", ["Dry run"] * 3, ["claims"]), "Review")
        self.assertEqual(classify("Screened", ["Dry run · Missing API"] * 3, []), "Conditional")
        self.assertEqual(classify("Pending", ["Pending"] * 3, []), "Pending")

    def test_report(self):
        report = generate()
        self.assertEqual(read(REPORT), report)
        self.assertIn("Jellyfin", report)
        self.assertIn("Plex Media Server", report)
