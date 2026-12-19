"""Probe chart defaults offline. Output only mapping names, hazards and evidence hashes."""
import argparse
import copy
import json
import os
import re
import subprocess
import tarfile
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from candidates import digest, encode, require
from helm_intake import catalog, check_labels
from review import inventory, schema_block
from chart_review import review

MARK = "clusterdesk-probe"
PROBES = {
    "nodeSelector": {"kubernetes.io/arch": "amd64", "clusterdesk.test/fixture": MARK},
    "tolerations": [{"key": "clusterdesk.test/fixture", "operator": "Exists", "effect": "NoSchedule"}],
    "storageClass": MARK, "storageClassName": MARK, "existingClaim": MARK,
    "existingConfigMap": MARK, "existingSecret": MARK, "type": "NodePort", "automountServiceAccountToken": False,
}
BAD = {"__proto__", "constructor", "prototype"}


def paths(defaults, prefix=()):
    if not isinstance(defaults, dict) or len(prefix) >= 10:
        return
    for key, value in sorted(defaults.items(), key=lambda kv: str(kv[0])):
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", key) or key in BAD:
            continue
        path = prefix + (key,)
        if key in PROBES and (key != "type" or prefix and prefix[-1] == "service"):
            yield path
        elif key not in ("annotations", "labels", "env", "config", "extraEnv"):
            yield from paths(value, path)


def schema_defaults(schema, depth=0):
    """Only suggest explicitly named properties. Never resolve external references."""
    if not isinstance(schema, dict) or depth >= 10:
        return {}
    props = schema.get("properties") or {}
    return {k: schema_defaults(v, depth+1) for k, v in props.items()}


def override(values, path, value):
    require(0 < len(path) <= 10 and path[-1] in PROBES and all(
        re.fullmatch(r"[A-Za-z0-9_-]+", key) and key not in BAD for key in path), "invalid probe path")
    result = copy.deepcopy(values)
    node = result
    for key in path[:-1]:
        node = node.setdefault(key, {})
        require(isinstance(node, dict), "override crosses a scalar")
    node[path[-1]] = value
    return result


def targets(key, objects):
    for obj in objects:
        kind, spec = obj["kind"], obj.get("spec") or {}
        name = kind + "/" + obj["metadata"].get("name", "")
        if kind == "Service" and key == "type":
            yield name, spec.get("type", "ClusterIP")
        if kind == "ServiceAccount" and key == "automountServiceAccountToken":
            yield name, obj.get(key)
        if key in ("storageClassName", "storageClass"):
            for claim in ([obj] if kind == "PersistentVolumeClaim" else spec.get("volumeClaimTemplates") or []):
                yield name + "/" + claim["metadata"]["name"], claim["spec"].get("storageClassName")
        if kind == "CronJob":
            spec = spec["jobTemplate"]["spec"]
        if kind not in ("Deployment", "StatefulSet", "Job", "DaemonSet", "CronJob"):
            continue
        pod = spec["template"]["spec"]
        if key in ("tolerations", "nodeSelector", "automountServiceAccountToken"):
            yield name, pod.get(key)
        for v in pod.get("volumes") or []:
            if key == "existingClaim":
                yield name + "/" + v["name"], (v.get("persistentVolumeClaim") or {}).get("claimName")
            if key == "existingConfigMap":
                yield name + "/" + v["name"], (v.get("configMap") or {}).get("name")
            if key == "existingSecret":
                yield name + "/" + v["name"], (v.get("secret") or {}).get("secretName")
        if key == "existingSecret":
            for c in (pod.get("initContainers") or []) + (pod.get("containers") or []):
                for e in c.get("env") or []:
                    ref = (e.get("valueFrom") or {}).get("secretKeyRef") or {}
                    yield name + "/" + c["name"] + "/" + e["name"], ref.get("name")


def effect(key, before, after, value):
    old = dict(targets(key, before))
    return any(v == value and old.get(k) != v for k, v in targets(key, after))


def probe(item, directory, version):
    import yaml
    name = item["id"]
    file = directory / (name + ".tgz")
    require(not file.is_symlink() and file.is_file() and file.stat().st_size <= 32 << 20, "invalid archive")
    raw = file.read_bytes()
    require(digest(raw) == item["chart"]["archiveDigest"], "wrong archive")
    with tempfile.TemporaryDirectory() as root:
        chart = Path(root) / "chart.tgz"
        chart.write_bytes(raw)
        require(not schema_block(chart), "external schema")
        with tarfile.open(chart) as tar:
            defaults = yaml.safe_load(tar.extractfile(name + "/values.yaml").read()) or {}
            metadata = yaml.safe_load(tar.extractfile(name + "/Chart.yaml").read())
            schema = name + "/values.schema.json" in tar.getnames()
            suggestions = set(paths(defaults))
            if schema:
                shape = json.load(tar.extractfile(name + "/values.schema.json"))
                suggestions.update(paths(schema_defaults(shape)))
        def render(values):
            data = subprocess.check_output(
                ["helm", "template", name, str(chart), "--namespace", name, "--skip-tests",
                 "--include-crds", "--kube-version", version, "-f", "-"],
                env={"HOME": root, "PATH": os.environ["PATH"], "GOMAXPROCS": "2"},
                input=encode(values), stderr=subprocess.PIPE, timeout=45)
            return [doc for doc in check_labels(yaml.load_all(data, Loader=yaml.CSafeLoader)) if doc]
        values = item["values"]
        before = render(values)
        expected = {i["rendered"] for i in item["images"]}
        require(inventory(before, expected) == item["inventory"], "intake changed")
        results = {}
        # One change per render. A changed field is a suggestion, never an authorization.
        candidates = sorted(suggestions, key=lambda path: (len(path), path))
        for path in candidates[:192]:
            key, value = path[-1], PROBES[path[-1]]
            try:
                after = render(override(values, path, value))
                inventory(after, expected)
                status = "observed" if effect(key, before, after, value) else "unproven"
            except (subprocess.CalledProcessError, ValueError):
                status = "rejected"
            results[".".join(path)] = status
        return {"source": digest(encode(item)), "kubernetes": version, "paths": results,
                "notProbed": max(0, len(candidates)-192), "schema": schema,
                "dependencies": sorted(d["name"] for d in metadata.get("dependencies") or []),
                "review": review(before, metadata, defaults)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archives", type=Path)
    parser.add_argument("--app")
    parser.add_argument("--kubernetes", default="1.36.3")
    args = parser.parse_args()
    require(re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", args.kubernetes), "invalid server version")
    require(subprocess.check_output(["helm", "version", "--template", "{{.Version}}"]) == b"v3.19.0", "Helm 3.19 required")
    charts = [c for c in catalog() if c["category"] != "components" and (not args.app or args.app == c["id"])]
    require(charts, "no matching applications")
    with ThreadPoolExecutor(3) as pool:
        records = pool.map(lambda row: probe(row, args.archives, args.kubernetes), charts)
        print(json.dumps({c["id"]: r for c, r in zip(charts, records)}, indent=2, sort_keys=True))
