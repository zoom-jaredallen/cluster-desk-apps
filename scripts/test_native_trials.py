"""Native trial data must stay tied to the reviewed chart and both observations."""

import unittest
from copy import deepcopy

from candidates import read
from helm_intake import catalog
from native_trials import FOLDER, check_screen, validate


class NativeTrialTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources = {r["id"]: r for r in catalog()}
        cls.example = read(FOLDER / "forgejo.json")

    def test_positive(self):
        for path in FOLDER.glob("*.json"):
            with self.subTest(app=path.stem):
                validate(self.sources[path.stem], read(path))

    def test_incomplete_or_replayed(self):
        for key in (
            "one",
            "pod",
            "image",
            "volume",
            "time",
            "chart",
            "stage",
            "profile",
            "revision",
        ):
            row = deepcopy(self.example)
            amd = row["runs"]["amd64"]
            arm = row["runs"]["arm64"]
            if key == "one":
                del row["runs"]["amd64"]
            elif key == "pod":
                amd["current"]["podDigest"] = arm["observations"]["install"]["podDigest"]
            elif key == "image":
                amd["current"]["observedImage"] = self.sources["forgejo"]["images"][0]["platforms"]["arm64"]
            elif key == "volume":
                amd["volumes"] = 0
            elif key == "time":
                amd["cleanup"] = amd["start"]
            elif key == "chart":
                row["previousChart"]["archiveDigest"] = self.sources["forgejo"]["chart"]["archiveDigest"]
            elif key == "stage":
                row["stage"] = "preview"
            elif key == "profile":
                amd["initialValuesDigest"] = arm["initialValuesDigest"]
            else:
                amd["current"]["revision"] += 1
            with self.subTest(case=key), self.assertRaises(ValueError):
                validate(self.sources["forgejo"], row)

    def test_different_source(self):
        source = dict(self.sources["forgejo"], values={"public": True})
        with self.assertRaises(ValueError):
            validate(source, self.example)

    def test_screen(self):
        results = read(FOLDER / "preflight.lock")
        check_screen(self.sources, results)
        self.assertNotIn("PrometheusRule", self.sources["thanos"]["inventory"]["kinds"])
        zitadel = self.sources["zitadel"]
        tag = zitadel["values"]["tools"]["kubectl"]["image"]["tag"]
        self.assertIn("@sha256:", tag)
        self.assertIn("docker.io/alpine/k8s:" + tag, {i["ref"] for i in zitadel["images"]})
        self.assertEqual(results["influxdb3-core"]["upgrade"], "blocked")
        self.assertFalse(results["forgejo"]["repeatable"])
        results["loki"]["sourceDigest"] = results["tempo"]["sourceDigest"]
        with self.assertRaises(ValueError):
            check_screen(self.sources, results)
        del results["loki"]
        with self.assertRaises(ValueError):
            check_screen(self.sources, results)


if __name__ == "__main__":
    unittest.main()
