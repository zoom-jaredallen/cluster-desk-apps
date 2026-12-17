import unittest
from copy import deepcopy

from candidates import ROOT, read
from review import validate


class BlockedInputs(unittest.TestCase):
    def test_component_and_platform_drift(self):
        app = next(row for row in read(ROOT / "screening.json")["applications"]
                   if row["id"] == "beszel")
        original = read(ROOT / "review/beszel.json")
        validate(app, original)
        for case in ("promote", "plan", "component", "manifest", "alias", "account", "image"):
            item = deepcopy(original)
            c = item["charts"][0]
            if case == "promote":
                item["state"] = "eligible"
            if case == "plan":
                item["task"] = "health only"
            if case == "component":
                item["charts"].pop()
            if case == "manifest":
                c["source"] = c["source"].split("@")[0]
            if case == "alias":
                pins = c["images"][0]["platforms"]
                pins["amd64"] = pins["arm64"]
            if case == "account":
                item["namespace"] = "default"
            if case == "image":
                c["images"].clear()
            with self.subTest(case=case), self.assertRaises(ValueError):
                validate(app, item)


class RenderInventory(unittest.TestCase):
    def test_active_images_and_disabled_hooks_are_distinct(self):
        from review import inventory
        ref = "demo:1@sha256:" + "1"*64
        spec = {"containers": [{"image": ref}], "automountServiceAccountToken": False,
                "serviceAccountName": "demo"}
        work = {"kind": "Deployment", "metadata": {}, "spec": {"template": {"spec": spec}}}
        hook = {"kind": "Pod", "metadata": {"annotations": {"helm.sh/hook": "test"}},
                "spec": {"containers": [{"image": "test:latest"}]}}
        facts = inventory([work, hook], {ref})
        self.assertEqual(facts["mutableImages"], 0)
        self.assertEqual(facts["testImagesOutsideLock"], 1)
        self.assertEqual(facts["unverifiedAccounts"], 0)
        for key in ["containers", "initContainers", "ephemeralContainers"]:
            changed = deepcopy(work)
            changed["spec"]["template"]["spec"][key] = [{"image": ref[:-1]+"2"}]
            with self.assertRaises(ValueError):
                inventory([changed], {ref})
        with self.assertRaises(ValueError):
            inventory([hook], {ref})
        hook["metadata"]["annotations"]["helm.sh/hook"] = "test,post-install"
        with self.assertRaises(ValueError):
            inventory([work, hook], {ref})

    def test_host_access_and_cron_are_reported(self):
        from review import inventory
        spec = {"containers": [{"image": "job:v1"}], "hostNetwork": True,
                "volumes": [{"hostPath": {"path": "/data"}}]}
        cron = {"kind": "CronJob", "metadata": {}, "spec": {"suspend": True, "jobTemplate":
                {"spec": {"template": {"spec": spec}}}}}
        facts = inventory([cron], {"job:v1"})
        self.assertEqual(facts["hostAccess"], 1)
        self.assertEqual(facts["unverifiedAccounts"], 1)
        self.assertEqual(facts["mutableImages"], 1)
        self.assertEqual(facts["activeSchedules"], 0)


class ScreenedPackages(unittest.TestCase):
    def test_pinned_candidate_matches_screened_chart_and_images(self):
        from candidates import build
        from screening import check
        data, packages = read(ROOT / "screening.json"), build()
        check(data, packages)
        for key, value in (("indexDigest", "sha256:" + "1"*64), ("ref", "changed:v1")):
            copy = deepcopy(data)
            app = next(a for a in copy["applications"] if a["id"] == "open-webui")
            app["charts"][0]["images"][0][key] = value
            with self.assertRaises(ValueError):
                check(copy, packages)


class SchemaAccess(unittest.TestCase):
    def test_schema_must_be_local(self):
        from review import local_schema
        self.assertTrue(local_schema(b'{"properties":{"x":{"$ref":"#/definitions/x"}}}'))
        for raw in [b'{"oneOf":[{"$ref":"https://example.org/defs.json"}]}',
                    b'{"$ref":"local.json"}', b'{"$ref":"file:///fixture"}',
                    b'{"$ref":"https://example.org","$ref":"#/local"}', b'{"$ref":true}']:
            self.assertFalse(local_schema(raw))
