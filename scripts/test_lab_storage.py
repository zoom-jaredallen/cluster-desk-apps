import unittest

from lab_storage import check_class, evidence, healthy, lab_values


class Pi5Storage(unittest.TestCase):
    def test_native_values(self):
        original = {"singleBinary": {"persistence": {"storageClass": "local-path"}}}
        obs = lab_values("loki", original)
        self.assertEqual(obs["singleBinary"]["persistence"]["storageClass"], "longhorn")
        self.assertEqual(original["singleBinary"]["persistence"]["storageClass"], "local-path")
        self.assertEqual(lab_values("unrelated", original), original)

    def test_controller_recovery(self):
        workloads = [{"spec": {}, "status": {"readyReplicas": 1}}]
        states = [dict(ready=True, restartCount=1)]
        pods = [dict(metadata=dict(uid="id"), status=dict(containerStatuses=states))]
        checkpoint = healthy(workloads, pods)
        self.assertEqual(healthy(workloads, pods, checkpoint), checkpoint)
        states[0]["restartCount"] += 1
        with self.assertRaises(ValueError):
            healthy(workloads, pods, checkpoint)
        states[0]["ready"] = False
        with self.assertRaises(ValueError):
            healthy(workloads, pods)

    def test_check_replica_and_binding(self):
        storage = dict(metadata=dict(name="longhorn"), provisioner="driver.longhorn.io",
                       reclaimPolicy="Delete", parameters={"numberOfReplicas": "1"})
        status = dict(diskUUID="disk", conditions=[dict(type=k, status="True") for k in ("Schedulable", "Ready")],
                      storageAvailable=100 * 1024**3)
        nodes = [dict(spec=dict(disks={"d": dict(allowScheduling=True, path="/ssd")}),
                      status=dict(diskStatus={"d": status}))]
        disks = check_class(storage, nodes, lambda path: "/dev/nvme0n1")
        with self.assertRaises(ValueError):
            check_class(storage, nodes, lambda path: "/dev/mmcblk0p2")
        ref = dict(uid="claim", namespace="test", name="data")
        claim = dict(metadata=ref.copy(), status=dict(phase="Bound"),
                     spec=dict(volumeName="vol", storageClassName="longhorn"))
        pv = dict(metadata=dict(name="vol", uid="pv"), spec=dict(claimRef=ref, storageClassName="longhorn",
                  persistentVolumeReclaimPolicy="Delete", csi=dict(volumeHandle="disk1", driver="driver.longhorn.io")))
        replica = dict(spec=dict(active=True, volumeName="disk1", diskID="disk", diskPath="/ssd"),
                       status=dict(currentState="running"))
        self.assertTrue(evidence("test", claim, pv, [replica], disks).startswith("sha256:"))
        for bad in ([], [replica, replica], [dict(replica, status=dict(currentState="stopped"))]):
            with self.assertRaises(ValueError):
                evidence("test", claim, pv, bad, disks)
        ref["uid"] = "adopted"
        with self.assertRaises(ValueError):
            evidence("test", claim, pv, [replica], disks)
