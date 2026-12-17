"""Verify blocked chart inputs offline. Never install or issue a release."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import tarfile
from urllib.parse import urlsplit

from candidates import ROOT, HEX, build, digest, encode, read, require, unique
from screening import check


def validate(app, item):
    name = app["id"]
    require(set(item) == {"format", "id", "state", "namespace", "requires", "review", "task", "charts"}
            and item["format"] == "chart-review-v1" and item["id"] == item["namespace"] == name
            and item["state"] == "blocked" and item["requires"] and item["review"]
            and item["task"] == app["task"], "invalid review scope")
    require(len(item["charts"]) == len(app["charts"]), "missing component")
    for c, src in zip(item["charts"], app["charts"]):
        require(set(c) == {"name", "source", "archiveDigest", "version", "values", "images"}
                and all(c[k] == src[k] for k in ("name", "archiveDigest", "version"))
                and re.fullmatch("[a-z0-9-]+", c["name"]) and isinstance(c["values"], dict),
                "review chart mismatch")
        if name == "gitea":
            require(all(c["values"].get(child, {}).get("enabled") is False
                        for child in ("postgresql", "postgresql-ha", "valkey", "valkey-cluster")),
                    "SQLite review requires four explicitly disabled dependencies")
        if "oci" in src:
            oci = src["oci"]
            require(c["source"] == oci["repository"] + "@" + oci["manifest"], "OCI drift")
        else:
            url = urlsplit(c["source"])
            require(url.scheme == "https" and url.hostname and not url.username and not url.query
                    and not url.fragment and not url.port, "invalid chart source")
        require(len(c["images"]) == len(src["images"]), "image count mismatch")
        for image, pin in zip(c["images"], src["images"]):
            pair = image["platforms"]
            require(image["ref"] == pin["ref"] + "@" + pin["indexDigest"]
                    and sorted(pair) == ["amd64", "arm64"] and len(set(pair.values())) == 2
                    and all(HEX.fullmatch(v) for v in pair.values()), "image platform mismatch")


def pod_inputs(pod):
    """Collect input names only. Never copy literal values, data or Secret keys."""
    def refs(source):
        for field, kind in (("secretRef", "Secret"), ("secretKeyRef", "Secret"),
                            ("configMapRef", "ConfigMap"), ("configMapKeyRef", "ConfigMap")):
            if source.get(field):
                yield kind + "/" + source[field]["name"]

    if pod.get("serviceAccountName"):
        yield "ServiceAccount/" + pod["serviceAccountName"]
    for ref in pod.get("imagePullSecrets") or []:
        yield "Secret/" + ref["name"]
    for volume in pod.get("volumes") or []:
        for field, key, kind in (("secret", "secretName", "Secret"), ("configMap", "name", "ConfigMap"),
                                 ("persistentVolumeClaim", "claimName", "PersistentVolumeClaim")):
            if volume.get(field):
                yield kind + "/" + volume[field][key]
        for entry in (volume.get("projected") or {}).get("sources") or []:
            for field, kind in (("secret", "Secret"), ("configMap", "ConfigMap")):
                if entry.get(field):
                    yield kind + "/" + entry[field]["name"]
    for key in ("containers", "initContainers", "ephemeralContainers"):
        for container in pod.get(key) or []:
            for entry in container.get("env") or []:
                yield from refs(entry.get("valueFrom") or {})
            for entry in container.get("envFrom") or []:
                yield from refs(entry)


def elevated_container(container):
    security = container.get("securityContext") or {}
    added = (security.get("capabilities") or {}).get("add") or []
    return bool(security.get("privileged")) or any(
        cap.upper().removeprefix("CAP_") in {"ALL", "SYS_ADMIN"} for cap in added)


def inventory(objects, expected):
    """Compare exact active images. Report standalone Helm test Pods separately."""
    kinds, images, tests = set(), set(), set()
    external = hooks = hosts = accounts = schedules = 0
    disabled, owned, inputs, ports = set(), set(), set(), set()
    claims = secrets = 0
    pods = []
    for obj in objects:
        if not obj:
            continue
        kind = obj["kind"]
        kinds.add(kind)
        meta = obj["metadata"]
        annotations = meta.get("annotations") or {}
        hooks += int("helm.sh/hook" in annotations)
        if kind == "ServiceAccount" and obj.get("automountServiceAccountToken") is False:
            disabled.add((meta.get("namespace") or "fixture", meta["name"]))
        spec = obj.get("spec") or {}
        # Helm uses the release namespace when metadata.namespace is omitted.
        namespace = meta.get("namespace") or "fixture"
        if meta.get("name") and not annotations.get("helm.sh/hook"):
            owned.add((namespace, kind + "/" + meta["name"]))
        claims += int(kind == "PersistentVolumeClaim") + len(spec.get("volumeClaimTemplates") or [])
        secrets += int(kind == "Secret")
        if kind == "Service":
            for port in spec.get("ports") or []:
                ports.add(f"{port.get('protocol', 'TCP')}/{port['port']}")
        external += int(kind == "Service" and (spec.get("type", "ClusterIP") != "ClusterIP"
                        or bool(spec.get("externalIPs")) or bool(spec.get("externalName"))))
        if kind == "CronJob":
            schedules += int(spec.get("suspend") is not True)
            spec = spec["jobTemplate"]["spec"]
        pod = spec if kind == "Pod" else (spec.get("template") or {}).get("spec", {})
        if not pod:
            continue
        test = kind == "Pod" and annotations.get("helm.sh/hook") in ("test", "test-success")
        if not test:
            inputs.update((namespace, ref) for ref in pod_inputs(pod))
            pods.append((namespace, pod))
            elevated = any(elevated_container(c)
                           for key in ("containers", "initContainers", "ephemeralContainers")
                           for c in pod.get(key) or [])
            hosts += int(elevated or any(pod.get(k) for k in ("hostNetwork", "hostPID", "hostIPC"))
                         or any("hostPath" in v for v in pod.get("volumes") or []))
        for key in ("containers", "initContainers", "ephemeralContainers"):
            for container in pod.get(key) or []:
                (tests if test else images).add(container["image"])
    for ns, pod in pods:
        name = pod.get("serviceAccountName")
        if not name or name == "default" or pod.get("automountServiceAccountToken",
                                                      (ns, name) not in disabled) is not False:
            accounts += 1
    require(images and images == expected, "active images differ from reviewed references")
    return dict(kinds=sorted(kinds), hooks=hooks, externalServices=external,
                externalInputs=sorted({ref for _, ref in inputs - owned}),
                createdClaims=claims, createdSecrets=secrets, servicePorts=sorted(ports),
                activeSchedules=schedules, hostAccess=hosts, unverifiedAccounts=accounts,
                testImagesOutsideLock=len(tests - expected),
                mutableImages=sum(not re.search("@sha256:[0-9a-f]{64}$", i) for i in images))


def broker_config(objects):
    """Prevent a dashboard password from reverting to the public chart default."""
    maps = [o for o in objects if o and o["kind"] == "ConfigMap"]
    apps = [o for o in objects if o and o["kind"] == "StatefulSet"]
    require(len(maps) == len(apps) == 1, "unexpected broker configuration")
    password = "EMQX_DASHBOARD__DEFAULT_PASSWORD"
    require(password not in maps[0].get("data", {}) and not maps[0].get("binaryData"),
            "dashboard password in ConfigMap")
    containers = apps[0]["spec"]["template"]["spec"]["containers"]
    require(len(containers) == 1 and containers[0]["name"] == "emqx", "unexpected broker process")
    broker = containers[0]
    require(all(e["name"] != password for e in broker.get("env", []))
            and broker.get("envFrom") == [
                {"configMapRef": {"name": maps[0]["metadata"]["name"]}},
                {"secretRef": {"name": "emqx-dashboard"}}],
            "broker requires an unprefixed dashboard Secret without overrides")


def inspect(raw, chart):
    import yaml
    refs = {i["ref"] for i in chart["images"]}
    # AIO currently hardcodes mutable image tags and a public-facing Service.
    # Record exactly those unresolved references. This fixture cannot install.
    if chart["name"] == "nextcloud-aio-helm-chart":
        refs = {ref.split("@")[0] for ref in refs}
    objects = yaml.safe_load_all(raw)
    if chart["name"] == "emqx-enterprise":
        objects = list(objects)
        broker_config(objects)
    return inventory(objects, refs)


def schema_report(raw):
    """Inspect schema references locally. Do not resolve a chart-provided URL."""
    external = set()

    def visit(value):
        if isinstance(value, list):
            for child in value:
                visit(child)
        elif isinstance(value, dict):
            for key, child in value.items():
                if key in ("$ref", "$dynamicRef", "$recursiveRef"):
                    require(isinstance(child, str) and child, "invalid schema reference")
                    if not child.startswith("#"):
                        external.add(child)
                visit(child)

    doc = json.loads(raw, object_pairs_hook=unique)
    require(isinstance(doc, dict), "invalid schema")
    visit(doc)
    return external


def local_schema(raw):
    try:
        return not schema_report(raw)
    except (ValueError, RecursionError):
        return False


def schema_block(archive):
    total = 0
    refs = set()
    with tarfile.open(archive, "r|gz") as chart:
        for n, member in enumerate(chart):
            total += member.size
            require(n < 4096 and total <= 32 << 20 and member.isfile(), "unsupported chart member")
            if member.name.split("/")[-1] == "values.schema.json":
                require(member.size <= 1048576, "oversized chart schema")
                refs.update(schema_report(chart.extractfile(member).read()))
    if refs:
        # Retain counts and a digest, never publish arbitrary URL text from a chart.
        return {"blocked": "schema-not-self-contained", "references": len(refs),
                "documents": len({r.partition("#")[0] for r in refs}),
                "referenceDigest": digest(encode(sorted(refs)))}


# Minimum observable bindings. A lock refresh cannot make an ignored Helm
# value count as a mounted credential or silently turn an existing PVC into
# storage owned by the release.
REQUIRED_INPUTS = {
    "authentik": {"ServiceAccount/authentik-private"},
    "beszel-agent": {"Secret/beszel-agent"},
    "beszel-hub": {"PersistentVolumeClaim/settings"},
    "emqx-enterprise": {"PersistentVolumeClaim/settings", "ServiceAccount/emqx-private", "Secret/emqx-dashboard"},
    "gitea": {"PersistentVolumeClaim/settings", "Secret/admin", "Secret/gitea-tls"},
    "renovate": {"Secret/renovate-config"},
    "rustfs": {"PersistentVolumeClaim/logs", "PersistentVolumeClaim/settings", "Secret/rustfs"},
    "valkey": {"PersistentVolumeClaim/settings", "Secret/credentials"},
}


def profile_check(chart, facts):
    if "blocked" in facts:
        require(chart in {"immich", "authelia"} and facts["blocked"] == "schema-not-self-contained"
                and facts.get("references", 0) >= facts.get("documents", 0) > 0
                and HEX.fullmatch(facts.get("referenceDigest", "")), "unexpected unresolved schema")
        return
    require(REQUIRED_INPUTS.get(chart, set()) <= set(facts["externalInputs"]),
            f"{chart} omitted a reviewed runtime input")
    # The exceptions document existing blockers. They never authorize installation.
    aio = chart == "nextcloud-aio-helm-chart"
    limits = {"externalServices": int(aio), "mutableImages": 6 if aio else 0, "activeSchedules": 0,
              "hostAccess": 2 if chart == "netdata" else 0,
              "createdSecrets": {"authentik": 1, "gitea": 3}.get(chart, 0),
              "createdClaims": {"netdata": 2, "seaweedfs": 3, "zigbee2mqtt": 1,
                                "nextcloud-aio-helm-chart": 7}.get(chart, 0)}
    for field, ceiling in limits.items():
        require(0 <= facts[field] <= ceiling, f"{chart} exceeds the reviewed {field} limit")
    if chart in {"seaweedfs", "zigbee2mqtt"}:
        require(facts["createdClaims"] == limits["createdClaims"], "missing persistent storage")
    if chart == "seaweedfs":
        require(not {"ClusterRole", "ClusterRoleBinding"}.intersection(facts["kinds"]),
                "unexpected cluster access")


def inspect_chart(c, folder, check_objects=None):
    archive = folder / (c["name"] + ".tgz")
    require(not archive.is_symlink() and archive.is_file() and archive.stat().st_size <= 8 << 20
            and digest(archive.read_bytes()) == c["archiveDigest"], "review archive mismatch")
    block = schema_block(archive)
    if block:
        return block
    with tempfile.TemporaryDirectory() as tmp:
        env = {"PATH": os.environ["PATH"], "HOME": tmp, "KUBECONFIG": os.devnull,
               "HELM_PLUGINS": tmp + "/empty"}
        require(subprocess.check_output(["helm", "version", "--template", "{{.Version}}"],
                                        env=env, timeout=10) == b"v3.19.0", "unexpected Helm version")
        cmd = ["helm", "template", "test", str(archive.resolve()), "--namespace", "fixture",
               "--kube-version", "1.34.0", "--include-crds", "--values", "-"]
        results = []
        for _ in range(2):
            with tempfile.TemporaryFile() as output:
                result = subprocess.run(cmd, env=env, input=encode(c["values"]), stdout=output,
                                        stderr=subprocess.DEVNULL, timeout=30)
                require(result.returncode == 0 and 0 < output.tell() <= 8 << 20, "render failed")
                output.seek(0)
                results.append(output.read())
        report = inspect(results[0], c)
        require(report == inspect(results[1], c), "render inventory changed")
        report["repeatable"] = results[0] == results[1]
        require(report["repeatable"], "variable render, check generated data")
        if check_objects:
            import yaml
            check_objects(list(yaml.safe_load_all(results[0])))
        return report


def review(folder=None, refresh=False):
    inventory = read(ROOT / "screening.json")
    packages = build()
    check(inventory, packages)
    expected = {a["id"]: a for a in inventory["applications"] if a["id"] not in packages}
    directory = ROOT / "review"
    require(not directory.is_symlink() and {p.name for p in directory.iterdir()} ==
            {name + ".json" for name in expected}, "uncovered or promoted review")
    lock = ROOT / "review.lock"
    require(not lock.is_symlink(), "linked lock")
    previous = {} if refresh else read(lock)
    current = {}
    for name, app in expected.items():
        item = read(directory / (name + ".json"))
        validate(app, item)
        row = dict(digest=digest(encode(item)), charts={})
        for c in item["charts"]:
            key = c["name"]
            row["charts"][key] = (inspect_chart(c, folder) if folder else previous[name]["charts"][key])
            profile_check(key, row["charts"][key])
        current[name] = row
    if refresh:
        require(folder is not None, "refresh needs local archives")
        lock.write_text(json.dumps(current, indent=2, sort_keys=True) + "\n")
    else:
        require(current == previous, "review inputs or observations changed")
    charts = [c for r in current.values() for c in r["charts"].values()]
    blocked = sum("blocked" in c for c in charts)
    print(len(current), "blocked projects,", len(charts), "components,", blocked, "schema blocks,",
          f"{len(charts) - blocked} double renders verified" if folder else "input hashes verified")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archives", type=Path)
    parser.add_argument("--refresh", action="store_true")
    args = parser.parse_args()
    review(args.archives, args.refresh)
