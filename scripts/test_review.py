import unittest
from copy import deepcopy

from candidates import ROOT, read
from review import validate


class BlockedInputs(unittest.TestCase):
    def test_gitea_disables_every_database_and_cache_dependency(self):
        app = next(row for row in read(ROOT / "screening.json")["applications"]
                   if row["id"] == "gitea")
        for child in ("postgresql", "postgresql-ha", "valkey", "valkey-cluster"):
            for value in (None, True, "false"):
                item = read(ROOT / "review/gitea.json")
                item["charts"][0]["values"][child]["enabled"] = value
                with self.subTest(child=child, value=value), self.assertRaises(ValueError):
                    validate(app, item)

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

    def test_privileged_containers_and_host_capabilities_require_review(self):
        from review import inventory
        for field in ("containers", "initContainers", "ephemeralContainers"):
            for context in ({"privileged": True}, {"capabilities": {"add": ["SYS_ADMIN"]}},
                            {"capabilities": {"add": ["ALL"]}}):
                spec = {field: [{"image": "app", "securityContext": context}]}
                obj = {"kind": "Pod", "metadata": {}, "spec": spec}
                with self.subTest(field=field, context=context):
                    self.assertEqual(inventory([obj], {"app"})["hostAccess"], 1)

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


class RuntimeBindings(unittest.TestCase):
    def test_external_inputs_differ_from_chart_owned_resources(self):
        from review import inventory
        pod = {"serviceAccountName": "worker", "volumes": [
            {"name": "media", "persistentVolumeClaim": {"claimName": "library"}},
            {"name": "files", "secret": {"secretName": "credentials"}},
            {"name": "cache", "persistentVolumeClaim": {"claimName": "cache"}},
            {"name": "settings", "configMap": {"name": "config"}}],
            "containers": [{"image": "worker:1", "envFrom": [{"secretRef": {"name": "inline"}}]}],
            "initContainers": [{"image": "worker:1", "env": [
                {"name": "key", "valueFrom": {"secretKeyRef": {"name": "setup", "key": "private"}}}]}]}
        work = {"kind": "StatefulSet", "metadata": {}, "spec": {"template": {"spec": pod},
                "volumeClaimTemplates": [{"metadata": {"name": "db"}}]}}
        docs = [work, {"kind": "Secret", "metadata": {"name": "inline"}, "data": {"token": "sensitive"}},
                {"kind": "PersistentVolumeClaim", "metadata": {"name": "cache"}},
                {"kind": "Service", "metadata": {"name": "private"},
                 "spec": {"ports": [{"port": 53, "protocol": "UDP"}, {"port": 8080}]}}]
        facts = inventory(docs, {"worker:1"})
        self.assertEqual(facts["externalInputs"], ["ConfigMap/config", "PersistentVolumeClaim/library",
                                                   "Secret/credentials", "Secret/setup", "ServiceAccount/worker"])
        self.assertEqual(facts["createdClaims"], 2)
        self.assertEqual(facts["createdSecrets"], 1)
        self.assertEqual(facts["servicePorts"], ["TCP/8080", "UDP/53"])
        self.assertNotIn("sensitive", str(facts))
        self.assertNotIn("token", str(facts))


class ProfileRequirements(unittest.TestCase):
    def test_review_refresh_cannot_waive_the_data_boundary(self):
        from review import profile_check
        lock = read(ROOT / "review.lock")
        for app in ("gitea", "seaweedfs"):
            chart = next(iter(lock[app]["charts"]))
            facts = lock[app]["charts"][chart]
            profile_check(chart, facts)
            for field, value in (("activeSchedules", 1), ("externalServices", 1),
                                 ("mutableImages", 1), ("hostAccess", 1),
                                 ("createdClaims", 4), ("createdSecrets", 5)):
                with self.subTest(app=app, field=field), self.assertRaises(ValueError):
                    profile_check(chart, {**facts, field: value})
            if app != "seaweedfs":
                with self.assertRaises(ValueError):
                    profile_check(chart, {**facts, "externalInputs": []})
        with self.assertRaises(ValueError):
            profile_check("valkey", {"blocked": "schema-not-self-contained"})

    def test_schema_references_classified_before_helm(self):
        from review import schema_report
        self.assertEqual(schema_report(b'{"$ref":"#/definitions/x"}'), set())
        self.assertEqual(schema_report(b'{"$ref":"https://example.org/schema#/a","a":{"$ref":"https://example.org/schema#/b"}}'),
                         {"https://example.org/schema#/a", "https://example.org/schema#/b"})
        for raw in [b'{"$ref":true}', b'{"$ref":"foo","$ref":"#"}']:
            with self.assertRaises(ValueError):
                schema_report(raw)


class RetainedInputs(unittest.TestCase):
    def test_packaged_references_and_retention(self):
        for name, key, source, required in (
                ("valkey", "acl", "credentials", ["default"]),
                ("rustfs", "keys", "rustfs", ["RUSTFS_ACCESS_KEY", "RUSTFS_SECRET_KEY"]),
                ("renovate", "repository", "renovate-config", ["config.json"])):
            base = ROOT / "applications" / name
            profile, = read(base / "template.yaml")["spec"]["deployment"]["profiles"]
            case = read(base / "scenario.json")
            credential, = profile["credentials"]
            self.assertEqual(credential["id"], key)
            self.assertEqual(credential["requiredKeys"], required)
            self.assertEqual(credential["sources"], ["existingSecret"])
            self.assertTrue(credential["retainOnUninstall"])
            self.assertEqual(case["intent"]["answers"][key], source)
            self.assertEqual(case["snapshot"]["facts"][f"binding/{key}/{source}"]["state"],
                             "satisfied")
            self.assertNotIn("secrets", profile["permissions"]["installerResources"])
            self.assertEqual({m["input"] for m in profile["storage"]},
                             set(profile["lifecycle"]["retainExistingClaims"]))
            fixed = profile["configuration"]["fixedValues"]
            if name == "renovate":
                self.assertIs(fixed["cronjob"]["suspend"], True)
                self.assertEqual(fixed["env"]["RENOVATE_DRY_RUN"], "full")
                self.assertEqual(profile["networking"]["endpoints"], [])
            elif name == "rustfs":
                self.assertEqual(fixed["config"]["rustfs"]["console_enable"], "false")
                self.assertEqual(profile["configuration"]["distinctInputs"], [["config", "logs"]])
            else:
                self.assertEqual(fixed["auth"]["aclUsers"]["default"]["permissions"],
                                 "~desk:* +get +set +ping")
                self.assertIn("appendonly yes", fixed["extraConfig"])


class DatabaseDefaults(unittest.TestCase):
    def test_bundled_database_wiring(self):
        from database_lab import check_postgres
        objects = [
            {"kind": "StatefulSet", "spec": {"volumeClaimTemplates": [
                {"spec": {"resources": {"requests": {"storage": "8Gi"}}}}]}},
            {"kind": "Service", "metadata": {"name": "test-postgresql"},
             "spec": {"ports": [{"port": 5432}]}},
            {"kind": "Secret", "metadata": {"name": "test-postgresql"},
             "stringData": {"password": "synthetic"}},
            {"kind": "Secret", "metadata": {"name": "test-authentik"},
             "stringData": {"AUTHENTIK_WEB__BASE_URL": "http://localhost:9000",
                            "AUTHENTIK_POSTGRESQL__HOST": "test-postgresql",
                            "AUTHENTIK_POSTGRESQL__PASSWORD": "synthetic"}}]
        check_postgres(objects)
        for url in ("", "https://other.invalid"):
            altered = deepcopy(objects)
            altered[-1]["stringData"]["AUTHENTIK_WEB__BASE_URL"] = url
            with self.subTest(url=url), self.assertRaises(ValueError):
                check_postgres(altered)
        for field in ("HOST", "PASSWORD"):
            altered = deepcopy(objects)
            altered[-1]["stringData"]["AUTHENTIK_POSTGRESQL__" + field] = "mismatch"
            with self.subTest(field=field), self.assertRaises(ValueError):
                check_postgres(altered)


class BrokerConfiguration(unittest.TestCase):
    def test_retained_broker_inputs(self):
        base = ROOT / "applications/emqx"
        profile, = read(base / "template.yaml")["spec"]["deployment"]["profiles"]
        values = profile["configuration"]["fixedValues"]
        self.assertEqual(profile["permissions"]["existingServiceAccount"], "emqx-private")
        self.assertEqual(values["serviceAccount"], {"name": "emqx-private", "create": False})
        self.assertEqual(values["emqxConfig"]["EMQX_DASHBOARD__DEFAULT_PASSWORD"], "")
        self.assertEqual(values["emqxConfig"]["EMQX_AUTHENTICATION__1__BOOTSTRAP_FILE"],
                         "/etc/broker/users.csv")
        self.assertEqual([e["service"] for e in profile["networking"]["endpoints"]],
                         ["emqx", "emqx-headless"])
        self.assertEqual([c["requiredKeys"] for c in profile["credentials"]],
                         [["EMQX_DASHBOARD__DEFAULT_PASSWORD", "EMQX_NODE__COOKIE"], ["users.csv"]])
        self.assertTrue(all(c["retainOnUninstall"] for c in profile["credentials"]))
        self.assertTrue(values["extraVolumeMounts"][0]["readOnly"])
        self.assertNotIn("envFromSecret", values)
        self.assertNotIn("secretName", values["extraVolumes"][0]["secret"])


    def test_dashboard_password_only_from_required_secret(self):
        from review import broker_config
        password = "EMQX_DASHBOARD__DEFAULT_PASSWORD"
        config = {"kind": "ConfigMap", "metadata": {"name": "mqtt-env"}, "data": {}}
        refs = [{"configMapRef": {"name": "mqtt-env"}}, {"secretRef": {"name": "emqx-dashboard"}}]
        container = {"name": "emqx", "envFrom": refs}
        workload = {"kind": "StatefulSet", "spec": {"template": {"spec": {"containers": [container]}}}}
        broker_config([config, workload])
        for case in ("public", "shadow", "optional", "wrong", "prefix", "missing"):
            cm, app = deepcopy([config, workload])
            target = app["spec"]["template"]["spec"]["containers"][0]
            sources = target["envFrom"]
            if case == "public":
                cm["data"][password] = "fixture"
            if case == "shadow":
                target["env"] = [{"name": password, "value": "fixture"}]
            if case == "optional":
                sources[1]["secretRef"]["optional"] = True
            if case == "wrong":
                sources[1]["secretRef"]["name"] = "other"
            if case == "prefix":
                sources[1]["prefix"] = "OTHER_"
            if case == "missing":
                sources.pop()
            with self.subTest(case=case), self.assertRaises(ValueError):
                broker_config([cm, app])
