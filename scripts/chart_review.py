"""Read-only review of chart dependencies and effective privileges.

Inventory signals never authorize a role, bind credentials or change values.
"""
import re

DATABASES = {"postgresql", "postgres", "mariadb", "mysql", "mongodb", "cockroachdb",
             "postgresql-ha", "percona", "cnpg", "timescaledb"}
READ = {"get", "list", "watch"}


def dependency_review(metadata, defaults):
    flags = set()
    for dep in metadata.get("dependencies") or []:
        if dep["name"].lower() in DATABASES:
            flags.add("bundled-db-option")
        if dep["name"] in ("redis", "valkey", "memcached"):
            flags.add("cache-option")
    def visit(node, depth):
        if not isinstance(node, dict) or depth > 8:
            return
        for key, child in node.items():
            if not isinstance(key, str):
                continue
            key = key.lower()
            if key in ("sqlite", "sqlite3") or (key in ("driver", "database", "type", "engine")
                                                and str(child).lower() in ("sqlite", "sqlite3")):
                flags.add("sqlite-option")
            if key in ("externaldatabase", "externaldb", "externalpostgresql", "externalmysql"):
                flags.add("external-db-option")
            if isinstance(child, dict):
                visit(child, depth + 1)
    visit(defaults, 0)
    return flags


def review(objects, metadata, defaults):
    flags = dependency_review(metadata, defaults)
    for obj in objects:
        kind, spec = obj["kind"], obj.get("spec") or {}
        annotations = obj.get("metadata", {}).get("annotations") or {}
        if "helm.sh/hook" in annotations:
            flags.add("hook-review")
            events = {e.strip() for e in annotations["helm.sh/hook"].split(",")}
            if not events <= {"pre-install", "post-install", "pre-upgrade", "post-upgrade"}:
                flags.add("unsupported-hook")
        if kind == "Job":
            if (not 0 < (spec.get("activeDeadlineSeconds") or 0) <= 900
                    or not 0 <= spec.get("backoffLimit", 6) <= 2
                    or spec.get("parallelism", 1) != 1 or spec.get("completions", 1) != 1):
                flags.add("unbounded-job")
            cleanup = set((annotations.get("helm.sh/hook-delete-policy") or "").split(","))
            ttl = spec.get("ttlSecondsAfterFinished")
            if not (type(ttl) is int and 1 <= ttl <= 86400) and not {"hook-succeeded", "hook-failed"} <= cleanup:
                flags.add("job-cleanup")
        if kind == "Secret":
            flags.add("retained-secret" if annotations.get("helm.sh/resource-policy") == "keep" else "release-secret")
        if kind == "PersistentVolumeClaim":
            flags.add("retained-pvc" if annotations.get("helm.sh/resource-policy") == "keep" else "release-pvc")
        if kind == "StatefulSet" and spec.get("volumeClaimTemplates"):
            policy = spec.get("persistentVolumeClaimRetentionPolicy") or {}
            flags.add("delete-template" if "Delete" in policy.values() else "retained-template")
        if kind == "CronJob":
            spec = spec["jobTemplate"]["spec"]
        if kind in ("Deployment", "StatefulSet", "DaemonSet", "Job", "CronJob"):
            pod = spec.get("template", {}).get("spec", {})
            if pod.get("initContainers"):
                flags.add("init-review")
            if any(v.get("projected", {}).get("sources") for v in pod.get("volumes") or []):
                flags.add("projected-inputs")
        if kind in ("ClusterRole", "ClusterRoleBinding") or obj.get("roleRef", {}).get("kind") == "ClusterRole":
            flags.add("cluster-access")
        if kind in ("RoleBinding", "ClusterRoleBinding"):
            if any(s.get("kind") != "ServiceAccount" or s.get("name") in (None, "default")
                   for s in obj.get("subjects") or []):
                flags.add("subject-review")
        if kind in ("Role", "ClusterRole"):
            if obj.get("aggregationRule"):
                flags.add("broad-grant")
            for rule in obj.get("rules") or []:
                if any("*" in v for k in ("verbs", "resources", "apiGroups", "nonResourceURLs")
                       for v in rule.get(k) or []):
                    flags.add("broad-grant")
                verbs = set(rule.get("verbs") or [])
                flags.add("write-review" if not verbs or verbs - READ else "read-review")
                if verbs & {"escalate", "bind", "impersonate"} or any(
                        re.match(r"^(secrets|pods/exec|nodes/proxy|serviceaccounts/token)(/|$)", r)
                        for r in rule.get("resources") or []):
                    flags.add("sensitive-grant")
    return sorted(flags)
