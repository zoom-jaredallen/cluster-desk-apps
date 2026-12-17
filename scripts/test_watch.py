import unittest
from watch import choose, stable, github_url, result, evidence, unpack
from candidates import digest
from unittest.mock import patch


class WatchTests(unittest.TestCase):
    pin = digest(b"old")
    dist = dict(version="1.2.0", archiveDigest=pin, repository="https://example.com", name="headlamp")

    def test_numeric_stable_only(self):
        self.assertEqual(choose(self.dist, ["1.2.0","1.9.9","1.10.0","2.0.0-rc.1"]), "1.10.0")
        for v in ("latest","1.02.0","1.3","1.3.1+dirty","2.3.1-rc.1","1.2.0\n"):
            self.assertFalse(stable(v))

    def test_withdrawal_and_duplicates(self):
        for versions in (["1.2.1"], ["1.2.0","1.3.0","1.3.0"]):
            with self.assertRaises(ValueError):
                choose(self.dist, versions)

    def test_archives_cannot_change_owner(self):
        for url in ("http://example.com/x","https://example.com.evil.com/x",
                    "https://github.com/evil/headlamp/releases/download/foo/a.tgz",
                    "https://example.com@localhost/"):
            with self.assertRaises(ValueError):
                github_url(self.dist, url)

    def test_eligibility(self):
        for app,version in (("plex","1.2.1"),("headlamp","2.0.0"),("homarr","1.3.0")):
            self.assertEqual(result(app,self.dist,version),"review")
        self.assertEqual(result("headlamp",self.dist,"1.2.1"),"candidate")
        self.assertEqual(result("headlamp",self.dist,"1.2.0"),"current")

    def test_immutable_source(self):
        with patch("watch.feed",return_value=("1.2.0",b"repacked",b"repacked")):
            with self.assertRaisesRegex(ValueError,"republished"):
                evidence("headlamp", self.dist)

    def test_bad_archive(self):
        with self.assertRaises(Exception):
            unpack(b"not a chart","headlamp","1.0.0")
