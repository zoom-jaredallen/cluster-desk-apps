"""Pi5 lab-only policy. Do not modify production chart defaults or the K3s data directory."""
from copy import deepcopy

from candidates import require, digest, encode

# Explicit upstream settings proved in the private qualification renders.
PI5_PATHS = {
    "alertmanager": ("persistence", "storageClass"),
    "influxdb3-core": ("objectStorage", "file", "persistence", "storageClass"),
    "loki": ("singleBinary", "persistence", "storageClass"),
    "qdrant": ("persistence", "storageClassName"),
    "tempo": ("persistence", "storageClassName"),
}


def lab_values(name, values):
    result = deepcopy(values)
    if name in PI5_PATHS:
        path = PI5_PATHS[name]
        section = result
        for key in path[:-1]:
            section = section[key]
        require(section.get(path[-1]) in ("local-path", "longhorn"), "review storage mapping")
        section[path[-1]] = "longhorn"
    return result


def check_class(storage, nodes, mounted_device):
    require(storage["metadata"]["name"] == "longhorn" and storage["provisioner"] == "driver.longhorn.io"
            and storage["reclaimPolicy"] == "Delete" and storage["parameters"]["numberOfReplicas"] == "1",
            "review the disposable Longhorn class")
    disks = set()
    for node in nodes:
        for key, disk in node["spec"]["disks"].items():
            if not disk.get("allowScheduling"):
                continue
            status = node["status"]["diskStatus"][key]
            conditions = {c["type"] for c in status["conditions"] if c["status"] == "True"}
            require({"Ready", "Schedulable"} <= conditions and status["storageAvailable"] > 20 * 1024**3,
                    "SSD not ready for trial")
            require(mounted_device(disk["path"]) == "/dev/nvme0n1", "expected NVMe backing")
            disks.add((status["diskUUID"], disk["path"]))
    require(len(disks) == 1, "review disk placement")
    return disks


def evidence(namespace, claim, volume, replicas, disks):
    meta, spec = claim["metadata"], claim["spec"]
    pv, ref = volume["spec"], volume["spec"]["claimRef"]
    require(meta["namespace"] == namespace == ref["namespace"] and meta["uid"] == ref["uid"]
            and ref["name"] == meta["name"] and meta["uid"] and volume["metadata"]["uid"]
            and not meta.get("deletionTimestamp") and not volume["metadata"].get("deletionTimestamp")
            and spec["volumeName"] == volume["metadata"]["name"] and claim["status"]["phase"] == "Bound"
            and spec["storageClassName"] == pv["storageClassName"] == "longhorn"
            and pv["persistentVolumeReclaimPolicy"] == "Delete" and pv["csi"]["driver"] == "driver.longhorn.io",
            "unverified test claim or volume")
    handle = pv["csi"]["volumeHandle"]
    live = [r for r in replicas if r["spec"].get("active") and not r["spec"].get("failedAt")
            and r["spec"]["volumeName"] == handle]
    require(handle and len(live) == 1 and live[0]["status"]["currentState"] == "running"
            and (live[0]["spec"]["diskID"], live[0]["spec"]["diskPath"]) in disks,
            "no unique running SSD replica")
    return digest(encode([meta["uid"], volume["metadata"]["uid"], handle]))


def healthy(workloads, pods, previous=None):
    require(workloads and pods, "missing health observations")
    for workload in workloads:
        require(workload["spec"].get("replicas", 1) == workload["status"].get("readyReplicas", 0),
                "pause on unready workload")
    counts = {}
    for pod in pods:
        states = pod["status"].get("containerStatuses", [])
        require(states and all(c["ready"] for c in states) and not pod["metadata"].get("deletionTimestamp"),
                "pause on unhealthy controller")
        counts[pod["metadata"]["uid"]] = sum(c["restartCount"] for c in states)
    require(len(counts) == len(pods) and (previous is None or counts == previous),
            "pause on changed controller or restart")
    return counts
