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
