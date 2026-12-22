import tempfile
import unittest
from pathlib import Path
from candidates import ROOT, digest, read
from preview import add_artwork


class ArtworkTests(unittest.TestCase):
    def test_every_offer_has_distinct_website_bound_artwork(self):
        manifest = read(ROOT / "preview/artwork.json")
        seen = set()
        for app in read(ROOT / "preview/offers.json"):
            with self.subTest(app=app):
                metadata = read(ROOT / f"preview/packages/{app}.json")["template"]["metadata"]
                card = dict(id=metadata["id"], website=metadata["website"])
                add_artwork(card, manifest, digest)
                self.assertIn("iconDigest", card)
                self.assertNotIn(card["iconDigest"], seen)
                seen.add(card["iconDigest"])

    def test_reviewed_assets(self):
        manifest = read(ROOT / "preview/artwork.json")
        for app, record in manifest.items():
            with self.subTest(app=app):
                card = dict(id=app, website=record["website"])
                blobs = {}

                def store(raw):
                    blobs[digest(raw)] = raw
                    return digest(raw)

                add_artwork(card, manifest, store)
                self.assertEqual(card["iconDigest"], record["digest"])
                self.assertIn(record["digest"], blobs)
                self.assertTrue(record["source"].startswith("https://"))

    def test_identity_and_invalid_data(self):
        manifest = read(ROOT / "preview/artwork.json")
        card = dict(id="unknown", website="https://example.org")
        add_artwork(card, manifest, self.fail)
        self.assertNotIn("iconDigest", card)
        card["id"] = "memos"
        with self.assertRaises(ValueError):
            add_artwork(card, manifest, self.fail)
        card["website"] = manifest["memos"]["website"]
        with tempfile.TemporaryDirectory() as directory:
            for bad in [b"", b"<svg/>", b"fake" * 17000]:
                Path(directory, "memos.png").write_bytes(bad)
                with self.assertRaises(ValueError):
                    add_artwork(card, manifest, self.fail, Path(directory))
        with self.assertRaises(ValueError):
            add_artwork(card, {"memos": dict(manifest["memos"], digest=digest(b"wrong"))}, self.fail)
