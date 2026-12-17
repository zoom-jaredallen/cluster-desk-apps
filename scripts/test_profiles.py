import unittest
from candidates import ROOT, read
from compare import values
from watch import result


class Profiles(unittest.TestCase):
    def test_all_reviewed_paths(self):
        for app in read(ROOT / "packages.lock"):
            spec = read(ROOT / "applications" / app / "template.yaml")
            d = dict(version="1.0.0")
            self.assertEqual(
                result(app, d, "1.1.0"), "review" if app == "plex" else "candidate", app
            )

    def test_secret_references(self):
        import json

        for name in ["emqx", "renovate", "rustfs", "valkey"]:
            root = ROOT / "applications" / name
            template = read(root / "template.yaml")
            scenario = read(root / "scenario.json")
            inputs = json.loads(values(template, scenario))
            for ref in template["spec"]["deployment"]["profiles"][0]["credentials"]:
                obj = inputs
                for key in ref["secretNamePath"]:
                    obj = obj[int(key) if isinstance(obj, list) else key]
                self.assertEqual(obj, scenario["intent"]["answers"][ref["id"]])
