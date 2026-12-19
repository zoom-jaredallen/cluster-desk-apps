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


# These six deployments lost leadership during Pi5 qualification. Discover
# their current replica counts each time and keep the original pod UIDs
# through cleanup, including the interval after the last PVC disappears.
PI5_CONTROLLERS = {
    ("kubevirt", "virt-controller"),
    ("kubevirt", "virt-operator"),
    ("kubevirt", "virt-template-controller"),
    ("cdi", "cdi-operator"),
    ("cdi", "cdi-deployment"),
    ("longhorn-system", "csi-attacher"),
}


def pi5_checkpoint(deployments, pods, previous=None):
    """Check the lab's controller set from two read-only, all-namespace lists."""
    selected, controllers = [], []
    for deployment in deployments:
        meta = deployment["metadata"]
        if (meta["namespace"], meta["name"]) not in PI5_CONTROLLERS:
            continue
        spec = deployment["spec"]
        labels = spec["selector"].get("matchLabels")
        require(labels and not spec["selector"].get("matchExpressions")
                and not meta.get("deletionTimestamp"), "review Pi5 controller selector")
        matching = [p for p in pods if p["metadata"]["namespace"] == meta["namespace"]
                    and labels.items() <= p["metadata"].get("labels", {}).items()]
        require(len(matching) == spec.get("replicas", 1) > 0, "pause on missing or replacing controller")
        selected.extend(matching)
        controllers.append(deployment)
    require({(d["metadata"]["namespace"], d["metadata"]["name"]) for d in controllers} == PI5_CONTROLLERS,
            "pause on missing controller deployment")
    return healthy(controllers, selected, previous)
