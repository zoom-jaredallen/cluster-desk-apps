import unittest
from preview import check_matrix, advance
from candidates import digest


class PreviewTests(unittest.TestCase):
    def test_both_platforms_and_proof(self):
        token = digest(b"input")
        jobs = [
            {"app": "headlamp", "arch": a, "proof": token[7:]}
            for a in ("amd64", "arm64")
        ]
        check_matrix("headlamp", token, jobs)
        for broken in [
            [],
            jobs[:1],
            jobs * 2,
            [jobs[0]] * 2,
            [jobs[0], dict(jobs[1], proof="")],
        ]:
            with self.assertRaises(ValueError):
                check_matrix("headlamp", token, broken)

    def test_version_immutability(self):
        self.assertFalse(advance("1.0.1", "a", "1.0.1", "a"))
        self.assertTrue(advance("1.0.1", "a", "1.1.0", "b"))
        for version in ("2.0.0", "1.0.0", "1.0.1", "1.0.2-rc.1"):
            with self.assertRaises(ValueError):
                advance("1.0.1", "a", version, "b")

    def test_reviewed_packages(self):
        from candidates import ROOT, read

        decisions = read(ROOT / "preview/offers.json")
        pins = read(ROOT / "packages.lock")
        self.assertEqual(set(decisions), set(pins))
        self.assertEqual(decisions["plex"]["state"], "pending")
        for app, pin in pins.items():
            path = ROOT / "preview/packages" / (app + ".json")
            self.assertEqual(digest(path.read_bytes()), pin)
            self.assertEqual(read(path)["template"]["metadata"]["id"], app)

    def test_missing_qualification_cannot_publish(self):
        from preview import build, ROOT

        with self.assertRaises(ValueError):
            build(ROOT, [], None, False)
        with self.assertRaises(ValueError):
            build(ROOT, [], None, True)

    def test_jellyfin_transition_is_limited_to_the_reviewed_profile(self):
        from copy import deepcopy
        from preview import ROOT, read, verify_transition

        package = read(ROOT / "preview/packages/jellyfin.json")
        original = deepcopy(package)
        original["template"]["metadata"]["version"] = "1.0.1"
        profile = original["template"]["spec"]["deployment"]["profiles"][0]
        del profile["storage"][0]["minimumCapacity"]
        config = profile["configuration"]
        config["inputs"][0]["help"] = "Choose a dedicated writable volume."
        del config["fixedValues"]["podSecurityContext"]
        del config["fixedValues"]["securityContext"]
        verify_transition(original, package)
        for key, value in (("runAsUser", 0), ("allowPrivilegeEscalation", True)):
            changed = deepcopy(package)
            config = changed["template"]["spec"]["deployment"]["profiles"][0]["configuration"]
            config["fixedValues"]["securityContext"][key] = value
            with self.assertRaises(ValueError):
                verify_transition(original, changed)
        for index, field, value in [(0, "minimumCapacity", "2Gi"), (1, "readOnly", False)]:
            changed = deepcopy(package)
            changed["template"]["spec"]["deployment"]["profiles"][0]["storage"][index][field] = value
            with self.assertRaises(ValueError):
                verify_transition(original, changed)

    def test_controller_transition_cannot_substitute_a_chart(self):
        from copy import deepcopy

        from preview import verify_transition

        current = {
            "template": {
                "metadata": {"version": "1.0.0"},
                "spec": {
                    "compatibility": {"reconcilers": ["flux"]},
                    "distribution": {"version": "3.11.1"},
                    "deployment": {"storage": "settings"},
                },
            },
            "lock": {"archiveDigest": "foo"},
        }
        candidate = deepcopy(current)
        candidate["template"]["metadata"]["version"] = "1.0.1"
        candidate["template"]["spec"]["compatibility"]["reconcilers"] = ["k3s"]
        verify_transition(current, candidate)
        for key, value in [
            ("distribution", {"version": "4.0.0"}),
            ("deployment", {"storage": "other"}),
            ("compatibility", {"reconcilers": ["flux"]}),
        ]:
            changed = deepcopy(candidate)
            changed["template"]["spec"][key] = value
            with self.assertRaises(ValueError):
                verify_transition(current, changed)
        candidate["template"]["metadata"]["version"] = "1.0.0"
        with self.assertRaises(ValueError):
            verify_transition(current, candidate)
