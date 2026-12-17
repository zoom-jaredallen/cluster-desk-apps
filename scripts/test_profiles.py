import unittest
from candidates import ROOT, read
from compare import values
from watch import result


class Profiles(unittest.TestCase):
    def test_all_reviewed_paths(self):
        for app in read(ROOT / "packages.lock"):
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

    def test_valkey_config_rollout_checksums(self):
        from candidates import digest
        from compare import verified_checksums

        def fixture(version, setting):
            raw = b""
            annotations = b""
            for key, filename in (
                ("initconfig", "init_config"),
                ("config", "configmap"),
            ):
                doc = f"chart: valkey-{version}\ndata: {setting}".encode()
                sha = digest(b"\n" + doc + b"\n")[7:39]
                raw += (
                    f"---\n# Source: valkey/templates/{filename}.yaml\n".encode()
                    + doc
                    + b"\n"
                )
                annotations += f'        checksum/{key}: "{sha}"\n'.encode()
            return raw + b"---\n" + annotations

        base = fixture(1, "yes")
        self.assertEqual(
            verified_checksums(base).replace(b"valkey-1", b"valkey-2"),
            verified_checksums(fixture(2, "yes")),
        )
        self.assertNotEqual(
            verified_checksums(base), verified_checksums(fixture(1, "no"))
        )
        with self.assertRaisesRegex(ValueError, "unverified Valkey checksum"):
            verified_checksums(base.replace(b"yes", b"no"))

    def test_pinned_profile_and_newer_release_use_separate_paths(self):
        from unittest.mock import patch
        from candidates import digest
        from watch import evidence

        dist = dict(
            name="seerr-chart",
            version="3.11.1",
            archiveDigest=digest(b"old"),
            manifestDigest=digest(b"oci"),
        )
        with (
            patch(
                "watch.feed",
                return_value=("3.11.1", b"old", b"old", dist["manifestDigest"]),
            ) as feed,
            patch("watch.unpack", return_value=({}, {})),
        ):
            report, *_ = evidence("seerr", dist, baseline=True)
            feed.assert_called_once_with(dist, True)
            self.assertEqual(report["manifest"], report["previousManifest"])
        with (
            patch(
                "watch.feed",
                return_value=("3.11.2", b"old", b"new", digest(b"new oci")),
            ) as feed,
            patch("watch.unpack", return_value=({}, {})),
        ):
            report, *_ = evidence("seerr", dist)
            feed.assert_called_once_with(dist, False)
            self.assertEqual(report["state"], "candidate")
            self.assertNotEqual(report["manifest"], report["previousManifest"])

    def test_vendored_dependencies_must_be_present_and_unchanged(self):
        from unittest.mock import patch
        from candidates import digest
        from watch import evidence

        dist = dict(name="renovate", version="1.0.0", archiveDigest=digest(b"old"))
        meta = {"dependencies": [{"name": "lib"}]}
        chart = (meta, {"renovate/charts/lib/Chart.yaml": b"original"})
        with (
            patch("watch.feed", return_value=("1.0.1", b"old", b"new")),
            patch("watch.unpack") as unpack,
        ):
            unpack.side_effect = [chart, chart]
            self.assertEqual(evidence("renovate", dist)[0]["state"], "candidate")
            unpack.side_effect = [
                chart,
                (meta, {"renovate/charts/lib/Chart.yaml": b"changed"}),
            ]
            with self.assertRaisesRegex(ValueError, "chart contents"):
                evidence("renovate", dist)
            unpack.side_effect = [(meta, {}), (meta, {})]
            with self.assertRaisesRegex(ValueError, "missing vendored"):
                evidence("renovate", dist)

    def test_held_release_reports_both_versions_without_creating_proof(self):
        from unittest.mock import patch
        from candidates import digest
        from watch import evidence, ChangedChart

        dist = dict(name="renovate", version="1.0.0", archiveDigest=digest(b"old"))
        with (
            patch("watch.feed", return_value=("1.0.1", b"old", b"new")),
            patch(
                "watch.unpack",
                side_effect=[({"appVersion": "a"}, {}), ({"appVersion": "b"}, {})],
            ),
        ):
            with self.assertRaises(ChangedChart) as held:
                evidence("renovate", dist)
        row = held.exception.report
        self.assertEqual(
            (row["state"], row["base"], row["version"]), ("held", "1.0.0", "1.0.1")
        )
        self.assertNotIn("proof", row)

    def test_native_controller_comes_from_the_reviewed_recipe(self):
        from copy import deepcopy

        from compare import native_controller

        template = read(ROOT / "applications/seerr/template.yaml")
        scenario = read(ROOT / "applications/seerr/scenario.json")
        self.assertEqual(native_controller(template, scenario), "k3s")
        for controllers in (["flux"], []):
            other = deepcopy(template)
            other["spec"]["compatibility"]["reconcilers"] = controllers
            with self.assertRaises(ValueError):
                native_controller(other, scenario)
        scenario["snapshot"]["reconciler"] = "flux"
        with self.assertRaises(ValueError):
            native_controller(template, scenario)

    def test_scoped_enrollment_rejects_unknown_profiles(self):
        import os
        from unittest.mock import patch

        from watch import enrollment, scan

        for app in ["plex", "unknown", "../seerr"]:
            with (
                patch.dict(os.environ, {"PROFILE": app}),
                self.assertRaisesRegex(ValueError, "unknown profile"),
            ):
                enrollment()
        with patch.dict(os.environ, {"PROFILE": "seerr", "ENROLL": "false"}):
            self.assertEqual(enrollment(), ("seerr",))
            with self.assertRaisesRegex(ValueError, "rehearsal or enrollment"):
                scan(False, ROOT)
