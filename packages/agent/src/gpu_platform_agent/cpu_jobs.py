"""Bounded experimental CPU Job backend. All effects are reconciled by immutable identity."""

import copy
from urllib.parse import urlencode

from gpu_platform_agent.journal import ProtocolError, digest, iso, milliseconds
from gpu_platform_agent.kubernetes_http import CpuConfig, KubernetesAPI, KubernetesError
from gpu_platform_agent.quantities import quantity, same_resources

LABEL = "gpu-platform.dev/attempt"
HASH = "gpu-platform.dev/spec-hash"
FINALIZER = "gpu-platform.dev/terminal-evidence"


def subset(expected, actual, path=()):
    if path[-2:] == ("emptyDir", "sizeLimit"):
        try:
            return quantity(expected) == quantity(actual)
        except (ValueError, TypeError):
            return False
    if len(path) >= 2 and path[-2] == "resources" and path[-1] in {"requests", "limits"}:
        return same_resources(expected, actual)
    if isinstance(expected, dict):
        return isinstance(actual, dict) and all(
            (k in actual and subset(v, actual[k], (*path, k)))
            or (k not in actual and k in {"hostNetwork", "hostPID", "hostIPC"} and v is False)
            or (k not in actual and k == "env" and v == [])
            or (
                k not in actual
                and k == "readOnly"
                and v is False
                and ("volumeMounts" in path or path[-1:] == ("persistentVolumeClaim",))
            )
            or (
                k not in actual
                and k == "value"
                and v == ""
                and "env" in path
                and "valueFrom" not in actual
            )
            for k, v in expected.items()
        )
    if isinstance(expected, list):
        return (
            isinstance(actual, list)
            and len(expected) == len(actual)
            and all(subset(e, a, (*path, "[]")) for e, a in zip(expected, actual, strict=True))
        )
    return expected == actual


class CpuJobs:
    clock = None

    def check_create(self):
        """Bound by the journal to its durable namespace quarantine gate."""

    def current_time(self, now):
        return max(now, self.clock()) if self.clock is not None else now

    runtime = "kubernetes-cpu-experimental"
    gpu_units = 0
    cpu_millicores = 250
    memory_bytes = 268435456
    container_name = "cpu"
    command = "import time; print('cpu-smoke', flush=True); time.sleep(20)"

    def __init__(self, api: KubernetesAPI, config: CpuConfig):
        if self.runtime != "kubernetes-gpu-experimental" and config.values.get(
            "gpu_smoke_hold_seconds", 0
        ):
            raise ProtocolError("GPU smoke hold is not a CPU profile option")
        self.api, self.config = api, config
        self.jobs = f"/apis/batch/v1/namespaces/{config['namespace']}/jobs"
        self.pods = f"/api/v1/namespaces/{config['namespace']}/pods"

    def preflight(self):
        cfg = self.config
        who = self.api.request(
            "POST",
            "/apis/authentication.k8s.io/v1/selfsubjectreviews",
            {"apiVersion": "authentication.k8s.io/v1", "kind": "SelfSubjectReview"},
        )
        if (
            who["status"]["userInfo"]["username"]
            != f"system:serviceaccount:{cfg['namespace']}:agent-execution"
        ):
            raise ProtocolError("dedicated agent service account required")
        for name, uid in [
            ("kube-system", cfg["cluster_uid"]),
            (cfg["namespace"], cfg["namespace_uid"]),
        ]:
            ns = self.api.request("GET", "/api/v1/namespaces/" + name)
            if ns["metadata"]["uid"] != uid or ns["metadata"].get("deletionTimestamp"):
                raise ProtocolError("cluster/namespace identity mismatch")
        node = self.api.request("GET", "/api/v1/nodes/" + cfg["node_name"])
        if node["metadata"]["uid"] != cfg["node_uid"]:
            raise ProtocolError("node identity mismatch")
        if node.get("spec", {}).get("unschedulable") or not any(
            c["type"] == "Ready" and c["status"] == "True"
            for c in node.get("status", {}).get("conditions", [])
        ):
            raise ProtocolError("selected node not Ready/schedulable; release unknown")

    def manifest(self, attempt, resources, deadline_seconds):
        if (
            resources.get("nodes") != 1
            or resources.get("gpu_per_node") != self.gpu_units
            or resources.get("cpu_millicores_per_node") != self.cpu_millicores
            or resources.get("memory_bytes_per_node") != self.memory_bytes
        ):
            raise ProtocolError("unsupported CPU resource envelope")
        limits = {"cpu": f"{self.cpu_millicores}m", "memory": f"{self.memory_bytes // 1048576}Mi"}
        if self.gpu_units:
            limits["nvidia.com/gpu"] = str(self.gpu_units)
        body: dict = {
            "apiVersion": "batch/v1",
            "kind": "Job",
            "metadata": {
                "name": "gp-" + attempt,
                "namespace": self.config["namespace"],
                "labels": {LABEL: attempt},
            },
            "spec": {
                "parallelism": 1,
                "completions": 1,
                "backoffLimit": 0,
                "podReplacementPolicy": "Failed",
                "activeDeadlineSeconds": deadline_seconds,
                "template": {
                    "metadata": {"labels": {LABEL: attempt}, "finalizers": [FINALIZER]},
                    "spec": {
                        "restartPolicy": "Never",
                        "serviceAccountName": "workload",
                        "automountServiceAccountToken": False,
                        "terminationGracePeriodSeconds": 5,
                        "nodeSelector": {"kubernetes.io/hostname": self.config["node_name"]},
                        "securityContext": {
                            "runAsNonRoot": True,
                            "runAsUser": 65532,
                            "seccompProfile": {"type": "RuntimeDefault"},
                        },
                        "containers": [
                            {
                                "name": self.container_name,
                                "image": self.config["image"],
                                "command": [
                                    "python3",
                                    "-c",
                                    self.command,
                                ],
                                "resources": {"requests": limits, "limits": limits},
                                "securityContext": {
                                    "allowPrivilegeEscalation": False,
                                    "readOnlyRootFilesystem": True,
                                    "capabilities": {"drop": ["ALL"]},
                                },
                            }
                        ],
                    },
                },
            },
        }
        body["metadata"]["annotations"] = {HASH: digest(body)}
        return body

    def get(self, path):
        try:
            return self.api.request("GET", path)
        except KubernetesError as error:
            if error.status == 404:
                return None
            raise

    def list_pods(self):
        items, continuation = [], ""
        for _ in range(10):
            page = self.api.request(
                "GET", self.pods + "?" + urlencode({"limit": 100, "continue": continuation})
            )
            items.extend(page["items"])
            continuation = page.get("metadata", {}).get("continue", "")
            if not continuation:
                return items
        raise ProtocolError("pod relist exceeds bounded namespace limit")

    def nonexecution_proof(self, pod):
        """Profiles must opt in to a separately reviewed never-executed predicate."""
        return None

    def reconcile(self, saved, now, persist=lambda state: None):
        state = copy.deepcopy(saved)
        state["observed_ms"] = max(now, state["observed_ms"])
        now = state["observed_ms"]
        state["release_verified"] = False
        if not state.get("create_intent"):
            state["release_verified"] = state["desired"] == "Cancel"
            return state
        self.preflight()
        manifest = state["manifest"]
        path = self.jobs + "/" + manifest["metadata"]["name"]
        job = self.get(path)
        now = self.current_time(now)
        stop = state["desired"] == "Cancel" or now >= state["deadline_ms"]
        if job is None:
            if not state.get("create_attempted") and (stop or now >= state["start_before_ms"]):
                state["release_verified"] = True
                state["stop_reason"] = state["stop_reason"] or "StartWindowExpired"
                return state
            if state.get("job_uid") or state.get("create_attempted") or stop:
                # Missing is not proof: a timed-out create may still arrive, or pods may survive.
                raise ProtocolError("Job absent after create intent; release remains unknown")
            self.check_create()
            state["create_attempted"] = True
            persist(
                state
            )  # A crash/timeout after this point permits GET recovery only, never a new POST.
            try:
                job = self.api.request("POST", self.jobs, manifest)
            except KubernetesError as error:
                if error.status != 409:
                    raise
                job = self.get(path)
                if job is None:
                    raise ProtocolError("create conflict without observable Job") from None
        now = self.current_time(now)
        # Lost or late responses never grant a fresh start window/deadline.
        if not state.get("job_uid") and now >= state["start_before_ms"]:
            state["late_create"] = True
            state["stop_reason"] = state["stop_reason"] or "StartWindowExpired"
        stop = stop or now >= state["deadline_ms"] or state.get("late_create", False)
        meta = job["metadata"]
        if (
            state.get("job_uid")
            and meta["uid"] != state["job_uid"]
            or meta.get("annotations", {}).get(HASH) != manifest["metadata"]["annotations"][HASH]
            or not subset(manifest["spec"]["template"], job["spec"]["template"])
            or any(
                job["spec"].get(k) != manifest["spec"][k]
                for k in ("parallelism", "completions", "backoffLimit", "podReplacementPolicy")
            )
            or job["spec"].get("suspend", False)
            or job["spec"].get("managedBy", "kubernetes.io/job-controller")
            != "kubernetes.io/job-controller"
            or job["spec"].get("activeDeadlineSeconds")
            not in (1, manifest["spec"]["activeDeadlineSeconds"])
        ):
            raise ProtocolError("Job ownership/spec conflict")
        state["job_uid"] = meta["uid"]
        persist(state)
        pods = [
            p
            for p in self.list_pods()
            if any(
                o.get("uid") == meta["uid"] and o.get("controller") is True
                for o in p["metadata"].get("ownerReferences", [])
            )
        ]
        known = state.setdefault("pod_uids", [])
        by_id = {a["id"]: a for a in state["allocations"]}
        all_terminal = bool(pods)
        for pod in pods:
            uid = pod["metadata"]["uid"]
            if FINALIZER in manifest["spec"]["template"]["metadata"].get("finalizers", []):
                if FINALIZER not in pod["metadata"].get("finalizers", []):
                    raise ProtocolError("Pod evidence finalizer missing")
            if uid not in known:
                known.append(uid)
                persist(state)
            spec = pod["spec"]
            if not self.valid_pod_spec(manifest["spec"]["template"]["spec"], spec):
                raise ProtocolError("Pod resource/security envelope conflict")
            proof = self.nonexecution_proof(pod)
            if proof is not None:
                if uid in by_id:
                    raise ProtocolError("nonexecution contradicts recorded allocation")
                proofs = state.setdefault("nonexecution_proofs", {})
                if uid in proofs and proofs[uid] != proof:
                    raise ProtocolError("recorded nonexecution identity changed")
                proofs[uid] = proof
                continue
            if uid in state.get("nonexecution_proofs", {}):
                raise ProtocolError("recorded nonexecution evidence changed")
            statuses = pod.get("status", {}).get("containerStatuses", [])
            if not statuses:
                all_terminal = False
                continue
            if (
                len(statuses) != 1
                or statuses[0]["name"] != self.container_name
                or statuses[0].get("restartCount", 0) != 0
            ):
                raise ProtocolError("unexpected container/restart")
            status = statuses[0]["state"]
            term = status.get("terminated")
            start = next(
                (
                    c.get("lastTransitionTime")
                    for c in pod.get("status", {}).get("conditions", [])
                    if c["type"] == "PodScheduled" and c["status"] == "True"
                ),
                None,
            )
            end = term.get("finishedAt") if term else None
            all_terminal &= bool(
                term and end and pod.get("status", {}).get("phase") in {"Succeeded", "Failed"}
            )
            if start:
                allocation = {
                    "id": uid,
                    "gpu": self.gpu_units,
                    "cpu": self.cpu_millicores,
                    "memory": self.memory_bytes,
                    "started_at": iso(milliseconds(start)),
                    "ended_at": iso(milliseconds(end)) if end else None,
                }
                old = by_id.get(uid)
                if old and (
                    old["started_at"] != allocation["started_at"]
                    or old["ended_at"]
                    and allocation["ended_at"] != old["ended_at"]
                ):
                    raise ProtocolError("Pod allocation evidence changed")
                by_id[uid] = allocation
            else:
                all_terminal = False
        state["allocations"] = list(by_id.values())
        observed_uids = {p["metadata"]["uid"] for p in pods}
        if not set(known).issubset(observed_uids):
            raise ProtocolError("known Pod missing; release remains unknown")
        now = self.current_time(now)
        stop = stop or now >= state["deadline_ms"]
        conditions = job.get("status", {}).get("conditions", [])
        terminal = next(
            (
                c["type"]
                for c in conditions
                if c["type"] in {"Complete", "Failed"} and c["status"] == "True"
            ),
            None,
        )
        if any(
            c.get("reason") == "DeadlineExceeded" and c.get("status") == "True" for c in conditions
        ):
            state["stop_reason"] = state["stop_reason"] or "TimedOut"
        counts = job.get("status", {}).get("succeeded", 0) + job.get("status", {}).get("failed", 0)
        complete = (
            terminal
            and all_terminal
            and set(known) == observed_uids
            and len(known) == counts
            and not job.get("status", {}).get("active", 0)
            and not job.get("status", {}).get("terminating", 0)
            and all(a["ended_at"] is not None for a in by_id.values())
            and (
                not state.get("nonexecution_proofs")
                or (
                    terminal == "Failed"
                    and not any(job.get("status", {}).get("uncountedTerminatedPods", {}).values())
                )
            )
        )
        if (
            now >= state["deadline_ms"]
            and not state["stop_reason"]
            and (
                not complete
                or any(milliseconds(a["ended_at"]) > state["deadline_ms"] for a in by_id.values())
            )
        ):
            state["stop_reason"] = "TimedOut"
        persist(state)
        if complete:
            state["release_verified"] = True
            if state.get("nonexecution_proofs"):
                state["nonexecution_job_evidence"] = {
                    "job_uid": meta["uid"],
                    "resource_version": meta["resourceVersion"],
                    "status": copy.deepcopy(job["status"]),
                    "pod_uids": sorted(observed_uids),
                }
            if not state["stop_reason"]:
                state["outcome"] = "Succeeded" if terminal == "Complete" else "Failed"
        elif stop and job["spec"].get("activeDeadlineSeconds") != 1:
            # Preserve Pod evidence before the controller terminates it. No suspend/startTime reset.
            self.api.request(
                "PATCH",
                path,
                [
                    {"op": "test", "path": "/metadata/uid", "value": meta["uid"]},
                    {
                        "op": "test",
                        "path": "/metadata/resourceVersion",
                        "value": meta["resourceVersion"],
                    },
                    {"op": "replace", "path": "/spec/activeDeadlineSeconds", "value": 1},
                ],
                patch=True,
            )
        return state

    def valid_pod_spec(self, expected, spec):
        return not (
            spec.get("nodeName") not in (None, self.config["node_name"])
            or any(
                spec.get(k)
                for k in (
                    "initContainers",
                    "ephemeralContainers",
                    "volumes",
                    "hostNetwork",
                    "hostPID",
                    "hostIPC",
                )
            )
            or any(
                c.get(k)
                for c in spec.get("containers", [])
                for k in ("env", "envFrom", "volumeMounts", "volumeDevices")
            )
            or not subset(expected, spec)
        )

    def cleanup(self, saved):
        if not saved.get("release_verified") or not saved.get("job_uid"):
            raise ProtocolError("cleanup requires recorded full terminal evidence")
        self.preflight()
        path = self.jobs + "/" + saved["manifest"]["metadata"]["name"]
        job = self.get(path)
        if job is not None and job["metadata"]["uid"] != saved["job_uid"]:
            raise ProtocolError("refuse cleanup of replacement Job")
        for pod in self.list_pods():
            meta = pod["metadata"]
            if not any(
                owner.get("uid") == saved["job_uid"] and owner.get("controller") is True
                for owner in meta.get("ownerReferences", [])
            ):
                continue
            if meta["uid"] not in saved["pod_uids"]:
                raise ProtocolError("refuse cleanup of unobserved Pod")
            finalizers = meta.get("finalizers", [])
            if FINALIZER not in finalizers:
                continue
            statuses = pod.get("status", {}).get("containerStatuses", [])
            proof = self.nonexecution_proof(pod)
            never_executed = (
                proof is not None
                and saved.get("nonexecution_proofs", {}).get(meta["uid"]) == proof
                and not any(a["id"] == meta["uid"] for a in saved["allocations"])
                and self.valid_pod_spec(saved["manifest"]["spec"]["template"]["spec"], pod["spec"])
            )
            if meta["uid"] in saved.get("nonexecution_proofs", {}) and not never_executed:
                raise ProtocolError("refuse cleanup: recorded nonexecution proof changed")
            if not never_executed and (
                pod.get("status", {}).get("phase") not in {"Succeeded", "Failed"}
                or len(statuses) != 1
                or not statuses[0].get("state", {}).get("terminated", {}).get("finishedAt")
            ):
                raise ProtocolError("refuse evidence finalizer removal before termination")
            index = finalizers.index(FINALIZER)
            self.api.request(
                "PATCH",
                self.pods + "/" + meta["name"],
                [
                    {"op": "test", "path": "/metadata/uid", "value": meta["uid"]},
                    {
                        "op": "test",
                        "path": "/metadata/resourceVersion",
                        "value": meta["resourceVersion"],
                    },
                    {"op": "test", "path": f"/metadata/finalizers/{index}", "value": FINALIZER},
                    {"op": "remove", "path": f"/metadata/finalizers/{index}"},
                ],
                patch=True,
            )
        if job is None:
            return
        self.api.request(
            "DELETE",
            path,
            {
                "apiVersion": "v1",
                "kind": "DeleteOptions",
                "preconditions": {"uid": saved["job_uid"]},
                "propagationPolicy": "Foreground",
            },
        )
