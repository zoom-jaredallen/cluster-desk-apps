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
