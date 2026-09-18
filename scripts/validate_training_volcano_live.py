"""Opt-in, CPU-only acceptance of two rank Jobs sharing a Volcano PodGroup.

Uses the previously approved temporary namespace/Queue CPU test scope. This is
a scheduler probe, not the GPU product executor or a physical-release proof.
Operator credentials stay in Scope memory; no RBAC is installed. All creates
are journaled before submission; uncertain identities require operator review.
"""

import argparse
import copy
import hashlib
import json
import platform
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from gateway_live_scope import CLUSTER_UID, Scope, save
from gpu_platform_agent.training_volcano import GROUP, QUEUE
from gpu_platform_agent.volcano_jobs import VolcanoConfig
from gpu_platform_agent.volcano_rbac import render
from validate_lws_live import RANKS


def require(condition, message):
    if not condition:
        raise ValueError(message)


def wait(fn, predicate, seconds=90):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        result = fn()
        if predicate(result):
            return result
        time.sleep(1)
    raise TimeoutError("training CPU probe stage deadline")


def probe(namespace, queue, name, seconds=15):
    """Separate CPU fixture: never mutate or relabel a product GPU plan."""
    require(type(seconds) is int and 1 <= seconds <= 60, "invalid probe duration")
    group = {
        "apiVersion": "scheduling.volcano.sh/v1beta1",
        "kind": "PodGroup",
        "metadata": {"namespace": namespace, "name": name},
        "spec": {
            "minMember": 2,
            "queue": queue,
            "minResources": {"cpu": "500m", "memory": "512Mi"},
        },
    }
    jobs = []
    for rank, node in enumerate(RANKS):
        jobs.append(
            {
                "apiVersion": "batch/v1",
                "kind": "Job",
                "metadata": {"namespace": namespace, "name": name + f"-r{rank}"},
                "spec": {
                    "parallelism": 1,
                    "completions": 1,
                    "backoffLimit": 0,
                    "activeDeadlineSeconds": 90,
                    "template": {
                        "metadata": {
                            "labels": {"gpu-platform.dev/cpu-trial": name},
                            "annotations": {GROUP: name, QUEUE: queue},
                        },
                        "spec": {
                            "schedulerName": "volcano",
                            "nodeSelector": {
                                "kubernetes.io/hostname": node["node_name"],
                                "kubernetes.io/arch": node["architecture"],
                            },
                            "automountServiceAccountToken": False,
                            "restartPolicy": "Never",
                            "terminationGracePeriodSeconds": 1,
                            "securityContext": {
                                "runAsNonRoot": True,
                                "runAsUser": 65532,
                                "runAsGroup": 65532,
                                "seccompProfile": {"type": "RuntimeDefault"},
                            },
                            "containers": [
                                {
                                    "name": "probe",
                                    "image": node["probe_image"],
                                    "imagePullPolicy": "Never",
                                    "command": [
                                        "python",
                                        "-c",
                                        f"import time; time.sleep({seconds})",
                                    ],
                                    "env": [{"name": "NVIDIA_VISIBLE_DEVICES", "value": "void"}],
                                    "securityContext": {
                                        "allowPrivilegeEscalation": False,
                                        "readOnlyRootFilesystem": True,
                                        "capabilities": {"drop": ["ALL"]},
                                    },
                                    "resources": {
                                        "requests": {"cpu": "250m", "memory": "256Mi"},
                                        "limits": {"cpu": "250m", "memory": "256Mi"},
                                    },
                                }
                            ],
                        },
                    },
                },
            }
        )
    return group, jobs


def bind_jobs(jobs, group):
    jobs = copy.deepcopy(jobs)
    for job in jobs:
        job["metadata"]["ownerReferences"] = [
            {
                "apiVersion": group["apiVersion"],
                "kind": "PodGroup",
                "name": group["metadata"]["name"],
                "uid": group["metadata"]["uid"],
                "controller": False,
                "blockOwnerDeletion": False,
            }
        ]
    return jobs


def delete_options(uid):
    return {
        "apiVersion": "v1",
        "kind": "DeleteOptions",
        "preconditions": {"uid": uid},
        "propagationPolicy": "Foreground",
    }


class Trial:
    def __init__(self, scope, directory):
        self.scope, self.directory = scope, directory
        tag = uuid4().hex[:10]
        self.ns = "gpu-platform-dev-p-volcpu-" + tag
        self.queue = "gp-volcpu-" + tag
        self.base = "/api/v1/namespaces/" + self.ns
        self.groups = "/apis/scheduling.volcano.sh/v1beta1/namespaces/" + self.ns + "/podgroups"
        self.jobs = "/apis/batch/v1/namespaces/" + self.ns + "/jobs"
        self.queues = "/apis/scheduling.volcano.sh/v1beta1/queues"
        self.record: dict[str, Any] = {
            "started_at": datetime.now(UTC).isoformat(),
            "development_host": platform.node(),
            "cluster_uid": CLUSTER_UID,
            "namespace": self.ns,
            "queue": self.queue,
            "gpu_requests": 0,
            "rbac_applied": False,
            "created": [],
            "intents": [],
            "stages": [],
            "cleanup": [],
            "accepted": False,
        }

    def save(self):
        save(self.directory / "result.json", self.record)

    def stage(self, name, **values):
        self.record["stages"].append({"name": name, **values})
        self.save()
        print(name, flush=True)

    def create(self, path, body):
        intent = {
            "path": path + "/" + body["metadata"]["name"],
            "manifest": body,
            "state": "Uncertain",
        }
        self.record["intents"].append(intent)
        self.save()
        obj = self.scope.call("POST", path, body)
        require(obj["metadata"]["name"] == body["metadata"]["name"], "create name changed")
        item = {"path": intent["path"], "uid": obj["metadata"]["uid"]}
        self.record["created"].append(item)
        intent.update(state="Confirmed", uid=item["uid"])
        self.save()
        return obj

    def remove(self, item):
        self.scope.call(
            "DELETE", item["path"], delete_options(item["uid"]), allowed=(200, 202, 404)
        )
        wait(lambda: self.scope.admin.get(item["path"].lstrip("/")).status_code, lambda v: v == 404)
        self.record["cleanup"].append(item)
        self.save()

    def preflight(self, stack):
        s = self.scope
        require(
            s.call("GET", "/api/v1/namespaces/kube-system")["metadata"]["uid"] == CLUSTER_UID,
            "cluster identity changed",
        )
        require(stack.get("ready"), "ready installation record required")
        controllers = []
        for item in stack["created"]:
            if item["kind"] != "Deployment":
                continue
            obj = s.call("GET", item["path"])
            require(
                obj["metadata"]["uid"] == item["uid"]
                and obj.get("status", {}).get("availableReplicas", 0) == 1,
                "controller identity/readiness changed",
            )
            controllers.append(
                {
                    **item,
                    "images": [c["image"] for c in obj["spec"]["template"]["spec"]["containers"]],
                }
            )
        require(len(controllers) == 4, "four installed controllers required")
        nodes = []
        for rank in RANKS:
            n = s.call("GET", "/api/v1/nodes/" + rank["node_name"])
            conditions = {c["type"]: c["status"] for c in n["status"]["conditions"]}
            require(
                n["metadata"]["uid"] == rank["node_uid"]
                and n["status"]["nodeInfo"]["architecture"] == rank["architecture"]
                and not n.get("spec", {}).get("unschedulable")
                and not n.get("spec", {}).get("taints")
                and conditions.get("Ready") == "True"
                and all(
                    conditions.get(c) == "False"
                    for c in ("MemoryPressure", "DiskPressure", "PIDPressure")
                ),
                "node gate failed",
            )
            require(
                any(rank["probe_image"] in i["names"] for i in n["status"].get("images", [])),
                "cached image missing; never pull",
            )
            nodes.append(
                {
                    "name": rank["node_name"],
                    "uid": rank["node_uid"],
                    "node_info": n["status"]["nodeInfo"],
                    "conditions": conditions,
                }
            )
        self.stage("preflight", nodes=nodes, controllers=controllers)

    def bootstrap(self):
        ns = self.create(
            "/api/v1/namespaces",
            {
                "apiVersion": "v1",
                "kind": "Namespace",
                "metadata": {
                    "name": self.ns,
                    "labels": {
                        "gpu-platform.dev/serving-test": "true",
                        "pod-security.kubernetes.io/enforce": "restricted",
                    },
                },
            },
        )
        self.create(
            self.base + "/resourcequotas",
            {
                "apiVersion": "v1",
                "kind": "ResourceQuota",
                "metadata": {"name": "trial", "namespace": self.ns},
                "spec": {
                    "hard": {
                        "requests.cpu": "1",
                        "requests.memory": "1Gi",
                        "requests.nvidia.com/gpu": "0",
                        "pods": "2",
                        "count/jobs.batch": "2",
                    }
                },
            },
        )
        self.create(
            "/apis/networking.k8s.io/v1/namespaces/" + self.ns + "/networkpolicies",
            {
                "apiVersion": "networking.k8s.io/v1",
                "kind": "NetworkPolicy",
                "metadata": {"name": "isolate", "namespace": self.ns},
                "spec": {
                    "podSelector": {},
                    "policyTypes": ["Ingress", "Egress"],
                    "ingress": [],
                    "egress": [],
                },
            },
        )
        q = self.create(
            self.queues,
            {
                "apiVersion": "scheduling.volcano.sh/v1beta1",
                "kind": "Queue",
                "metadata": {"name": self.queue},
                "spec": {
                    "weight": 1,
                    "reclaimable": False,
                    "capability": {"cpu": "250m", "memory": "512Mi"},
                },
            },
        )
        wait(
            lambda: self.scope.call("GET", self.queues + "/" + self.queue),
            lambda v: v.get("status", {}).get("state") == "Open",
        )
        return ns, q

    def review_rbac(self, ns, q):
        # Render-only TLS paths are intentionally unusable; no token is issued.
        config = VolcanoConfig(
            {
                "server": "https://render-only.invalid",
                "ca_file": "/not-issued/ca",
                "ca_sha256": "0" * 64,
                "token_file": "/not-issued/token",
                "cluster_uid": CLUSTER_UID,
                "namespace": self.ns,
                "namespace_uid": ns["metadata"]["uid"],
                "ranks": [
                    {
                        "node_name": r["node_name"],
                        "node_uid": r["node_uid"],
                        "architecture": r["architecture"],
                        "image": r["probe_image"],
                    }
                    for r in RANKS
                ],
                "volcano_queue": {"name": self.queue, "uid": q["metadata"]["uid"]},
            }
        )
        manifest = render(config)
        save(self.directory / "rbac.json", manifest)
        results = []
        for obj in manifest["items"]:
            prefix = "/apis/rbac.authorization.k8s.io/v1"
            if obj["metadata"].get("namespace"):
                prefix += "/namespaces/" + self.ns
            path = prefix + "/" + obj["kind"].lower() + "s"
            require(
                self.scope.admin.get((path + "/" + obj["metadata"]["name"]).lstrip("/")).status_code
                == 404,
                "RBAC name collision",
            )
            self.scope.call("POST", path + "?dryRun=All", obj)
            results.append(
                {
                    "kind": obj["kind"],
                    "name": obj["metadata"]["name"],
                    "diff": "Absent -> Proposed",
                    "server_dry_run": "Passed",
                }
            )
        self.stage(
            "rbac-server-dry-run-only",
            results=results,
            sha256=hashlib.sha256((self.directory / "rbac.json").read_bytes()).hexdigest(),
            service_account="NotCreated",
            permission_acceptance=False,
        )

    def capacity(self, cpu):
        path = self.queues + "/" + self.queue
        q = self.scope.call("GET", path)
        owned = next(x for x in self.record["created"] if x["path"] == path)
        require(q["metadata"]["uid"] == owned["uid"], "Queue replaced")
        q["spec"]["capability"]["cpu"] = cpu
        self.scope.call("PUT", path, q)  # carries resourceVersion CAS

    def pods(self):
        return self.scope.call("GET", self.base + "/pods")["items"]

    def cleanup_group(self, group, jobs):
        for job in jobs:
            self.remove(
                {"path": self.jobs + "/" + job["metadata"]["name"], "uid": job["metadata"]["uid"]}
            )
        wait(self.pods, lambda p: not p)
        self.remove(
            {"path": self.groups + "/" + group["metadata"]["name"], "uid": group["metadata"]["uid"]}
        )

    def scenario(self, mode):
        self.capacity("250m")
        group, jobs = probe(self.ns, self.queue, mode, 15 if mode == "complete" else 60)
        group = self.create(self.groups, group)
        jobs = [self.create(self.jobs, j) for j in bind_jobs(jobs, group)]
        wait(self.pods, lambda p: len(p) == 2)
        for _ in range(10):
            pods = self.pods()
            require(
                len(pods) == 2 and all(not p["spec"].get("nodeName") for p in pods),
                "partial start while Queue capacity below gang request",
            )
            time.sleep(1)
        self.stage(
            mode + "-gang-wait", observed_seconds=10, pod_uids=[p["metadata"]["uid"] for p in pods]
        )
        if mode != "pending-cancel":
            self.capacity("1")
            pods = wait(
                self.pods,
                lambda p: len(p) == 2 and all(v["status"].get("phase") == "Running" for v in p),
            )
            require(
                {p["spec"]["nodeName"] for p in pods} == {r["node_name"] for r in RANKS},
                "wrong placement",
            )
            for p in pods:
                owners = p["metadata"].get("ownerReferences", [])
                require(
                    len(owners) == 1
                    and owners[0]["kind"] == "Job"
                    and owners[0]["uid"] in {j["metadata"]["uid"] for j in jobs}
                    and p["spec"]["schedulerName"] == "volcano"
                    and p["metadata"]["annotations"][GROUP] == mode,
                    "rank graph mismatch",
                )
            self.stage(mode + "-two-nodes-running", pod_uids=[p["metadata"]["uid"] for p in pods])
        if mode == "complete":
            for job in jobs:
                wait(
                    lambda job=job: self.scope.call(
                        "GET", self.jobs + "/" + job["metadata"]["name"]
                    ),
                    lambda j: any(
                        c["type"] == "Complete" and c["status"] == "True"
                        for c in j.get("status", {}).get("conditions", [])
                    ),
                )
            self.stage("both-ranks-complete")
        elif mode == "rank-loss":
            lost = next(
                p
                for p in pods
                if p["metadata"]["ownerReferences"][0]["uid"] == jobs[1]["metadata"]["uid"]
            )
            peer = next(p for p in pods if p["metadata"]["uid"] != lost["metadata"]["uid"])
            self.remove(
                {
                    "path": self.base + "/pods/" + lost["metadata"]["name"],
                    "uid": lost["metadata"]["uid"],
                }
            )
            # Observe, do not claim Volcano restarts or stops the other Job.
            current = self.pods()
            self.stage(
                "rank-loss-observed",
                lost_uid=lost["metadata"]["uid"],
                peer_uid=peer["metadata"]["uid"],
                peer_still_present=any(
                    p["metadata"]["uid"] == peer["metadata"]["uid"] for p in current
                ),
                observed_pod_uids=[p["metadata"]["uid"] for p in current],
            )
        self.cleanup_group(group, jobs)
        self.stage(mode + "-cleaned", remaining_pods=0)

    def cleanup(self):
        # Never adopt/delete an uncertain root. Confirmed namespace deletion
        # safely removes all its descendants; Queue only after namespace 404.
        roots = [
            x
            for path in (self.base, self.queues + "/" + self.queue)
            for x in self.record["created"]
            if x["path"] == path
        ]
        for item in roots:
            try:
                self.remove(item)
            except Exception as error:
                self.record.setdefault("cleanup_errors", []).append(
                    {"path": item["path"], "error_type": type(error).__name__}
                )
                break
        self.record["cleanup_complete"] = (
            len(roots) == 2
            and all(x in self.record["cleanup"] for x in roots)
            and not self.record.get("cleanup_errors")
        )
        self.save()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--kubeconfig", type=Path, required=True)
    p.add_argument("--directory", type=Path, required=True)
    p.add_argument("--stack-record", type=Path, required=True)
    a = p.parse_args()
    a.directory.mkdir(mode=0o700, parents=True, exist_ok=False)
    scope = Scope(a.kubeconfig, a.directory)
    trial = Trial(scope, a.directory)
    try:
        trial.preflight(json.loads(a.stack_record.read_text()))
        ns, q = trial.bootstrap()
        trial.review_rbac(ns, q)
        for mode in ("complete", "pending-cancel", "rank-loss"):
            trial.scenario(mode)
        trial.record["accepted"] = True
    except BaseException as error:
        trial.record["error_type"] = type(error).__name__
        raise
    finally:
        trial.cleanup()
        scope.admin.close()
    require(trial.record["cleanup_complete"], "cleanup incomplete")


if __name__ == "__main__":
    main()
