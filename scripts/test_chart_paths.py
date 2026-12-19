import unittest
from chart_paths import paths, effect, override
from chart_review import review


class ChartPathsTests(unittest.TestCase):
    def test_nested_mapping_and_protection(self):
        defaults = {"server":{"nodeSelector":{}, "tolerations":[]}, "service":{"type":"ClusterIP"}}
        self.assertIn(("server","nodeSelector"), paths(defaults))
        self.assertEqual(override(defaults, ("server","nodeSelector"), {"a":"b"})["server"]["nodeSelector"], {"a":"b"})
        self.assertEqual(defaults["server"]["nodeSelector"], {})
        for path in [("__proto__","nodeSelector"), ("other","password"), ("nodeSelector","nodeSelector")]:
            with self.assertRaises(ValueError):
                override({"nodeSelector":"no"}, path, {})

    def test_ignored_setting(self):
        service = {"kind":"Service","metadata":{"name":"app"},"spec":{"type":"ClusterIP"}}
        self.assertFalse(effect("type",[service],[service],"NodePort"))
        other = dict(service, spec={"type":"NodePort"})
        self.assertTrue(effect("type",[service],[other],"NodePort"))
        self.assertFalse(effect("type",[other],[other],"NodePort"))

    def test_hook_and_identity(self):
        job = {"kind":"Job","metadata":{"annotations":{"helm.sh/hook":"pre-install"}},
               "spec":{"template":{"spec":{}}}}
        self.assertIn("unbounded-job",review([job], {}, {}))
        self.assertIn("hook-review",review([job], {}, {}))
        self.assertIn("broad-grant",review([{"kind":"Role","rules":[{"verbs":["*"]}]}], {}, {}))

    def test_retention_and_privileges(self):
        objects = [
            {"kind": "StatefulSet", "spec": {"volumeClaimTemplates": [{}],
             "persistentVolumeClaimRetentionPolicy": {"whenDeleted": "Delete"}}},
            {"kind": "Secret", "metadata": {"annotations": {"helm.sh/resource-policy": "keep"}}},
            {"kind": "Role", "rules": [{"verbs": ["get"], "resources": ["secrets", "pods/*"]}]},
            {"kind": "Job", "spec": {"activeDeadlineSeconds": 50, "backoffLimit": 0,
                                     "ttlSecondsAfterFinished": 600}},
        ]
        self.assertEqual(review(objects, {"dependencies": [{"name": "postgresql"}]},
                                {"db": {"driver": "sqlite"}}),
                         ["broad-grant", "bundled-db-option", "delete-template", "read-review",
                          "retained-secret", "sensitive-grant", "sqlite-option"])

    def test_path_evidence(self):
        from candidates import encode, digest
        from compatibility import mappings
        entry = dict(source=digest(encode({})), kubernetes="1.2.3", notProbed=0, dependencies=[],
                     review=[], schema=False, paths={"web.nodeSelector": "observed"})
        def verify(**update):
            return mappings({"app": {}}, "1.2.3", {"app": entry | update})
        self.assertIn("1.2.3", verify())
        for change in [dict(source="new"), dict(kubernetes="1.2.2"), dict(paths={"password": "observed"}),
                       dict(paths={"__proto__.nodeSelector": "observed"}), dict(notProbed=-1),
                       dict(paths={"nodeSelector": "qualified"}), dict(review=["<script>"])]:
            with self.assertRaises(ValueError):
                verify(**change)
