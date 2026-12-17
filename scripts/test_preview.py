import unittest
from preview import check_matrix,advance
from candidates import digest


class PreviewTests(unittest.TestCase):
    def test_both_platforms_and_proof(self):
        token=digest(b"input")
        jobs=[{"app":"headlamp","arch":a,"proof":token[7:]} for a in ("amd64","arm64")]
        check_matrix("headlamp",token,jobs)
        for broken in [[],jobs[:1],jobs*2,[jobs[0]]*2,[jobs[0],dict(jobs[1],proof="")]]:
            with self.assertRaises(ValueError):
                check_matrix("headlamp",token,broken)

    def test_version_immutability(self):
        self.assertFalse(advance("1.0.1","a","1.0.1","a"))
        self.assertTrue(advance("1.0.1","a","1.1.0","b"))
        for version in ("2.0.0","1.0.0","1.0.1","1.0.2-rc.1"):
            with self.assertRaises(ValueError):
                advance("1.0.1","a",version,"b")
