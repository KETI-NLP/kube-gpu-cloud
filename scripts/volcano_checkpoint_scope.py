"""Owned RWO storage and four bounded CPU probes for Volcano checkpoint acceptance."""

import hashlib
import json
import ssl
from datetime import UTC, datetime

import httpx
from gateway_live_scope import DIRECT_SERVER, save
from gpu_platform_agent.checkpoint_jobs import validate_storage
from gpu_platform_agent.kubernetes_http import KubernetesHTTPS
from gpu_platform_agent.volcano_checkpoint import verify_storage
from gpu_platform_agent.volcano_jobs import VolcanoConfig
from plan_volcano_checkpoint import build
from training_volcano_scope import TrainingScope, collection
from validate_lws_live import RANKS
from validate_training_volcano_live import delete_options, require, wait


def storage_collection(body):
    if body["kind"] == "StorageClass":
        return "/apis/storage.k8s.io/v1/storageclasses"
    if body["kind"] == "PersistentVolumeClaim":
        return f"/api/v1/namespaces/{body['metadata']['namespace']}/persistentvolumeclaims"
    if body["kind"] == "Job":
        return f"/apis/batch/v1/namespaces/{body['metadata']['namespace']}/jobs"
    return collection(body)


def probe_manifest(namespace, tag, rank, mode):
    require(rank in (0, 1) and mode in {"write", "read"}, "bounded CPU probe required")
    # Validate run tag and derive only the reviewed scope names.
    require(build(tag)["items"][0]["metadata"]["name"] == namespace, "probe scope changed")
    payload = json.dumps({"tag": tag, "rank": rank}, sort_keys=True) + "\n"
    sha = hashlib.sha256(payload.encode()).hexdigest()
    code = f"""import hashlib,json,os
from pathlib import Path
p=Path('/checkpoint/cpu-probe-{tag}-r{rank}')
expected={payload!r}.encode()
if {mode!r} == 'write':
    temp=p.with_suffix('.tmp')
    with temp.open('xb') as f:
        f.write(expected); f.flush(); os.fsync(f.fileno())
    os.replace(temp,p)
    fd=os.open(str(p.parent),os.O_RDONLY); os.fsync(fd); os.close(fd)
actual=p.read_bytes()
assert actual == expected
print(json.dumps({{'tag':{tag!r},'rank':{rank},'mode':{mode!r},'sha256':hashlib.sha256(actual).hexdigest(),'bytes':len(actual)}}),flush=True)
"""
    pod = {
        "serviceAccountName": "workload",
        "automountServiceAccountToken": False,
        "restartPolicy": "Never",
        "nodeSelector": {"kubernetes.io/hostname": RANKS[rank]["node_name"]},
        "terminationGracePeriodSeconds": 5,
        "securityContext": {
            "runAsNonRoot": True,
            "runAsUser": 65532,
            "runAsGroup": 65532,
            "fsGroup": 65532,
            "seccompProfile": {"type": "RuntimeDefault"},
        },
        "containers": [
            {
                "name": "storage-probe",
                "image": RANKS[rank]["probe_image"],
                "imagePullPolicy": "Never",
                "command": ["python", "-u", "-c", code],
                "resources": {
                    "requests": {"cpu": "100m", "memory": "128Mi"},
                    "limits": {"cpu": "100m", "memory": "128Mi"},
                },
                "securityContext": {
                    "allowPrivilegeEscalation": False,
                    "readOnlyRootFilesystem": True,
                    "capabilities": {"drop": ["ALL"]},
                },
                "volumeMounts": [
                    {"name": "checkpoint", "mountPath": "/checkpoint", "readOnly": mode == "read"}
                ],
            }
        ],
        "volumes": [
            {
                "name": "checkpoint",
                "persistentVolumeClaim": {
                    "claimName": f"checkpoint-r{rank}",
                    "readOnly": mode == "read",
                },
            }
        ],
    }
    return {
        "apiVersion": "batch/v1",
        "kind": "Job",
        "metadata": {
            "name": f"cp-probe-r{rank}-{mode}",
            "namespace": namespace,
            "annotations": {"gpu-platform.dev/test-run": tag},
        },
        "spec": {
            "backoffLimit": 0,
            "activeDeadlineSeconds": 120,
            "parallelism": 1,
            "completions": 1,
            "template": {
                "metadata": {"annotations": {"gpu-platform.dev/test-run": tag}},
                "spec": pod,
            },
        },
    }, {"tag": tag, "rank": rank, "mode": mode, "sha256": sha, "bytes": len(payload.encode())}


def pin_volume(claim, volume, namespace, name, claim_uid, class_name):
    cm, vm = claim["metadata"], volume["metadata"]
    ref = volume["spec"].get("claimRef", {})
    require(
        cm["uid"] == claim_uid and cm["name"] == name and cm["namespace"] == namespace,
        "PVC identity changed",
    )
    require(
        not cm.get("deletionTimestamp") and not vm.get("deletionTimestamp"), "storage is deleting"
    )
    require(
        claim.get("status", {}).get("phase") == volume.get("status", {}).get("phase") == "Bound",
        "storage not Bound",
    )
    require(
        claim["spec"]["volumeName"] == vm["name"]
        and ref.get("uid") == claim_uid
        and ref.get("name") == name
        and ref.get("namespace") == namespace,
        "PV claim identity changed",
    )
    require(
        claim["spec"]["storageClassName"] == volume["spec"]["storageClassName"] == class_name,
        "private storage class required",
    )
    require(
        volume["spec"].get("csi", {}).get("driver") == "driver.longhorn.io", "Longhorn required"
    )
    require(
        claim["spec"]["accessModes"] == volume["spec"]["accessModes"] == ["ReadWriteOnce"],
        "RWO required",
    )
    return {
        "claim_name": name,
        "claim_uid": claim_uid,
        "volume_name": vm["name"],
        "volume_uid": vm["uid"],
    }


class CheckpointScope(TrainingScope):
    def __init__(self, kubeconfig, here, tag):
        super().__init__(kubeconfig, here, tag)
        self.plan = build(tag)
        self.bodies = self.plan["items"][:15]
        self.storage = None
        self.record.update(storage_volumes=[], cpu_probes=[], trial_objects=[])

    def create_owned(self, body, *, trial=False):
        path = storage_collection(body)
        target = path + "/" + body["metadata"]["name"]
        require(
            self.admin.get(target.lstrip("/")).status_code == 404,
            "existing or unreadable owned name",
        )
        self.call("POST", path + "?dryRun=All", body)
        intent = {"path": target, "state": "Uncertain"}
        self.record["intents"].append(intent)
        self.save()
        obj = self.call("POST", path, body)
        row = {
            "kind": body["kind"],
            "name": body["metadata"]["name"],
            "path": target,
            "uid": obj["metadata"]["uid"],
            "run_id": self.tag,
        }
        self.record["trial_objects" if trial else "created"].append(row)
        intent.update(state="Confirmed", uid=row["uid"])
        self.save()
        return row

    def prepare_storage(self):
        # Check new global and namespace names before creating any bootstrap objects.
        for body in self.plan["items"]:
            target = storage_collection(body) + "/" + body["metadata"]["name"]
            require(
                self.admin.get(target.lstrip("/")).status_code == 404, "plan name already exists"
            )
        super().prepare()
        for body in self.plan["items"][15:]:
            self.create_owned(body)
        ranks = []
        for rank in (0, 1):
            row = next(
                r
                for r in self.record["created"]
                if r["kind"] == "PersistentVolumeClaim" and r["name"] == f"checkpoint-r{rank}"
            )
            claim = wait(
                lambda row=row: self.call("GET", row["path"]),
                lambda c: c.get("status", {}).get("phase") == "Bound",
                seconds=180,
            )
            volume = self.call("GET", "/api/v1/persistentvolumes/" + claim["spec"]["volumeName"])
            ranks.append(
                pin_volume(
                    claim,
                    volume,
                    self.namespace,
                    row["name"],
                    row["uid"],
                    "gp-voltrain-cp-" + self.tag,
                )
            )
            handle = volume["spec"]["csi"]["volumeHandle"]
            longhorn_path = "/apis/longhorn.io/v1beta2/namespaces/longhorn-system/volumes/" + handle
            lh = self.call("GET", longhorn_path)
            require(
                lh.get("status", {}).get("kubernetesStatus", {}).get("pvName")
                == volume["metadata"]["name"],
                "Longhorn ownership mismatch",
            )
            self.record["storage_volumes"].append(
                {
                    "claim": claim,
                    "volume": volume,
                    "longhorn": {"path": longhorn_path, "uid": lh["metadata"]["uid"]},
                }
            )
            self.save()
        self.storage = {"profile": "rank-pvc-v1", "ranks": ranks}
        validate_storage(self.storage)
        bound = build(self.tag, self.storage)
        save(self.here / "bound-plan.json", bound)
        for body in bound["items"][18:]:
            self.create_owned(body)
        save(self.here / "created.json", self.record["created"])
        self.configure_storage()
        self.permission_check()
        self.storage_permissions()

    def configure_storage(self):
        cfg = {**self.execution(), "checkpoint_storage": self.storage}
        save(self.here / "execution-config.json", cfg)
        verify_storage(KubernetesHTTPS(VolcanoConfig(cfg)), VolcanoConfig(cfg))

    def storage_permissions(self):
        assert self.storage is not None, "observed bindings required"
        paths = [
            ("/api/v1/persistentvolumes/" + r["volume_name"], 200) for r in self.storage["ranks"]
        ]
        paths += [
            (f"/api/v1/namespaces/{self.namespace}/persistentvolumeclaims/" + r["claim_name"], 200)
            for r in self.storage["ranks"]
        ]
        paths += [
            ("/api/v1/persistentvolumes", 403),
            ("/api/v1/persistentvolumes/unowned", 403),
            (f"/api/v1/namespaces/{self.namespace}/persistentvolumeclaims", 403),
            (f"/api/v1/namespaces/{self.namespace}/persistentvolumeclaims/unowned", 403),
        ]
        with httpx.Client(
            base_url=DIRECT_SERVER,
            verify=ssl.create_default_context(cadata=self.ca),
            trust_env=False,
            timeout=10,
            headers={"Authorization": "Bearer " + self.tokens["agent-execution"]},
        ) as c:
            actual = []
            for path, status in paths:
                response = c.get(path)
                require(response.status_code == status, "storage permission mismatch")
                actual.append({"path": path, "status": status})
        self.record["storage_permissions"] = actual
        self.save()

    def probe(self, rank, mode):
        require(len(self.record["cpu_probes"]) < 4, "CPU probe limit reached")
        body, expected = probe_manifest(self.namespace, self.tag, rank, mode)
        record = {
            "rank": rank,
            "mode": mode,
            "manifest": body,
            "expected": expected,
            "started_at": datetime.now(UTC).isoformat(),
        }
        self.record["cpu_probes"].append(record)
        self.save()
        row = self.create_owned(body, trial=True)
        record["job"] = row
        self.save()

        def poll():
            job = self.call("GET", row["path"])
            require(job["metadata"]["uid"] == row["uid"], "probe Job replaced")
            record["last_job"] = job
            record["last_pods"] = self.call("GET", f"/api/v1/namespaces/{self.namespace}/pods")[
                "items"
            ]
            self.save()
            return job

        job = wait(
            poll,
            lambda j: any(
                c.get("status") == "True" and c["type"] in {"Complete", "Failed"}
                for c in j.get("status", {}).get("conditions", [])
            ),
            seconds=150,
        )
        require(
            job.get("status", {}).get("succeeded") == 1, "CPU storage probe failed; GPU gate closed"
        )
        pods = [
            p
            for p in record["last_pods"]
            if any(o.get("uid") == row["uid"] for o in p["metadata"].get("ownerReferences", []))
        ]
        require(len(pods) == 1, "exactly one probe Pod required")
        pod = pods[0]
        require(
            pod["spec"]["nodeName"] == RANKS[rank]["node_name"]
            and pod["status"]["phase"] == "Succeeded",
            "probe node/outcome changed",
        )
        path = f"/api/v1/namespaces/{self.namespace}/pods/" + pod["metadata"]["name"]
        response = self.admin.get(
            (path + "/log?container=storage-probe&limitBytes=4096").lstrip("/")
        )
        require(response.status_code == 200, "probe logs unavailable")
        actual = json.loads(response.text.strip())
        require(
            actual == expected
            and self.call("GET", path)["metadata"]["uid"] == pod["metadata"]["uid"],
            "probe receipt/UID changed",
        )
        record.update(receipt=actual, pod=pod)
        self.record["trial_objects"].append(
            {
                "kind": "Pod",
                "name": pod["metadata"]["name"],
                "path": path,
                "uid": pod["metadata"]["uid"],
            }
        )
        self.save()
        self.call("DELETE", row["path"], delete_options(row["uid"]), allowed=(200, 202))
        for target in (row["path"], path):
            wait(
                lambda target=target: self.admin.get(target.lstrip("/")).status_code,
                lambda v: v == 404,
            )
        record["cleanup_verified"] = True
        self.save()

    def probe_all(self):
        for rank in (0, 1):
            self.probe(rank, "write")
            self.probe(rank, "read")
            a, b = self.record["cpu_probes"][-2:]
            require(
                a["pod"]["metadata"]["uid"] != b["pod"]["metadata"]["uid"],
                "new Pod remount required",
            )
        self.record["cpu_storage_gate"] = "Passed"
        self.save()

    def cleanup(self):
        require(
            all(r.get("cleanup_verified") for r in self.record["cpu_probes"]),
            "retain failed CPU evidence",
        )
        for kind, group in (("jobs", "/apis/batch/v1"), ("pods", "/api/v1")):
            require(
                not self.call("GET", f"{group}/namespaces/{self.namespace}/{kind}")["items"],
                "retain workload evidence",
            )
        for row in self.record["created"]:
            if row["kind"] == "PersistentVolumeClaim":
                self.call(
                    "DELETE", row["path"], delete_options(row["uid"]), allowed=(200, 202, 404)
                )
                wait(
                    lambda row=row: self.admin.get(row["path"].lstrip("/")).status_code,
                    lambda v: v == 404,
                )
        for item in self.record["storage_volumes"]:
            for path in (
                "/api/v1/persistentvolumes/" + item["volume"]["metadata"]["name"],
                item["longhorn"]["path"],
            ):
                wait(
                    lambda path=path: self.admin.get(path.lstrip("/")).status_code,
                    lambda v: v == 404,
                    seconds=180,
                )
        for row in self.record["created"]:
            if row["kind"] == "StorageClass":
                self.call(
                    "DELETE", row["path"], delete_options(row["uid"]), allowed=(200, 202, 404)
                )
                wait(
                    lambda row=row: self.admin.get(row["path"].lstrip("/")).status_code,
                    lambda v: v == 404,
                )
        super().cleanup()
