"""Explicit experimental Volcano training backend, using the durable DDP rank lifecycle."""

import copy
import urllib.error

from gpu_platform_agent.cpu_jobs import FINALIZER, subset
from gpu_platform_agent.ddp_jobs import DdpConfig, DdpJobs, DdpRank
from gpu_platform_agent.journal import ProtocolError, digest
from gpu_platform_agent.kubernetes_http import KubernetesError
from gpu_platform_agent.training_volcano import (
    QueueBinding,
    bind_group,
    check,
    compile_plan,
    validate_object,
    validate_queue,
)

RUNTIME = "kubernetes-ddp-volcano-experimental"
PROFILE = "ddp-volcano-smoke-v1"
ERRORS = (ProtocolError, OSError, urllib.error.URLError, KubernetesError)


class CleanupPending(ProtocolError):
    """Verified objects are still being deleted; retry without discarding evidence."""


class VolcanoConfig(DdpConfig):
    def __init__(self, values):
        values = copy.deepcopy(values)
        queue = values.pop("volcano_queue", None)
        check(isinstance(queue, dict) and set(queue) == {"name", "uid"}, "Queue binding required")
        super().__init__(values)
        check(
            not values.get("hold_seconds"),
            "Volcano profiles do not support hold",
        )
        self.ddp = DdpConfig(copy.deepcopy(values))
        self.queue = QueueBinding(values["cluster_uid"], values["namespace_uid"], **queue)
        self.values["volcano_queue"] = queue


class RankAPI:
    """Check the group ownership on each read/create response before the rank can persist it."""

    def __init__(self, delegate, rank):
        self.delegate, self.rank = delegate, rank
        self.manifest = None
        self.job_uid = None
        self.cleaning = False

    def request(self, method, path, body=None, *, patch=False):
        obj = self.delegate.request(method, path, body, patch=patch)
        expected = self.manifest
        if expected is None:
            return obj
        if "/jobs" in path and method in {"GET", "POST"}:
            wanted = copy.deepcopy(expected)
            if obj.get("spec", {}).get("activeDeadlineSeconds") == 1:
                wanted["spec"]["activeDeadlineSeconds"] = 1
            pin = self.job_uid or obj.get("metadata", {}).get("uid")
            validation = copy.deepcopy(obj)
            if self.cleaning and self.job_uid:
                validation["metadata"].pop("deletionTimestamp", None)
            validate_object(wanted, validation, pin)
            check(
                self.rank.valid_pod_spec(
                    wanted["spec"]["template"]["spec"], obj["spec"]["template"]["spec"]
                ),
                "Job template changed",
            )
            self.job_uid = pin
        if "/pods?" in path:
            for pod in obj["items"]:
                meta = pod.get("metadata", {})
                owners = meta.get("ownerReferences", [])
                if not any(o.get("uid") == self.job_uid for o in owners):
                    continue
                metadata = copy.deepcopy(expected["spec"]["template"]["metadata"])
                required_finalizers = set(metadata.pop("finalizers", []))
                finalizers = meta.get("finalizers", [])
                # The native Job controller adds/removes its tracking finalizer.
                # Finalizers are an unordered set, separate from immutable identity.
                check(
                    isinstance(finalizers, list)
                    and all(isinstance(f, str) for f in finalizers)
                    and len(set(finalizers)) == len(finalizers)
                    and set(finalizers)
                    <= required_finalizers | {"batch.kubernetes.io/job-tracking"}
                    and (self.cleaning or required_finalizers <= set(finalizers)),
                    "Pod evidence finalizers changed",
                )
                check(
                    len(owners) == 1
                    and owners[0].get("apiVersion") == "batch/v1"
                    and owners[0].get("kind") == "Job"
                    and owners[0].get("name") == expected["metadata"]["name"]
                    and owners[0].get("controller") is True
                    and meta.get("namespace") == expected["metadata"]["namespace"]
                    and subset(metadata, meta),
                    "Pod group/rank owner changed",
                )
        return obj


class VolcanoRank(DdpRank):
    api: RankAPI

    def __init__(self, api, *args):
        super().__init__(api, *args)
        self.api = RankAPI(api, self)

    def valid_pod_spec(self, expected, spec):
        return bool(
            super().valid_pod_spec(expected, spec)
            and spec.get("securityContext") == expected.get("securityContext")
            and len(spec.get("containers", [])) == 1
            and spec["containers"][0].get("securityContext")
            == expected["containers"][0].get("securityContext")
        )

    def nonexecution_proof(self, pod):
        # Kubernetes rejects binding a deleting Pod; nodeName cannot be cleared.
        # Job Failed/count completeness remains a separate CpuJobs release gate.
        meta, spec, status = pod.get("metadata", {}), pod.get("spec", {}), pod.get("status", {})
        if (
            not meta.get("uid")
            or not meta.get("resourceVersion")
            or not meta.get("deletionTimestamp")
            or FINALIZER not in meta.get("finalizers", [])
            or spec.get("nodeName")
            or status.get("phase") != "Failed"
            or any(
                status.get(k)
                for k in (
                    "containerStatuses",
                    "initContainerStatuses",
                    "ephemeralContainerStatuses",
                    "startTime",
                    "hostIP",
                    "hostIPs",
                    "podIP",
                    "podIPs",
                )
            )
            or any(
                c.get("type") == "PodScheduled" and c.get("status") == "True"
                for c in status.get("conditions", [])
            )
        ):
            return None
        return {
            "kind": "DeletingUnboundPod/v1",
            "pod_uid": meta["uid"],
            "name": meta["name"],
            "deletion_timestamp": meta["deletionTimestamp"],
            "job_uid": self.api.job_uid,
        }

    def reconcile(self, saved, now, persist=lambda state: None):
        self.api.cleaning = False
        self.api.manifest = saved["manifest"]
        self.api.job_uid = saved.get("job_uid")
        return super().reconcile(saved, now, persist)

    def cleanup(self, saved):
        self.api.cleaning = True
        self.api.manifest = saved["manifest"]
        self.api.job_uid = saved.get("job_uid")
        return super().cleanup(saved)


class VolcanoJobs(DdpJobs):
    config: VolcanoConfig
    creation_group: tuple[dict, str] | None
    creation_window: tuple[int, int] | None

    runtime = RUNTIME

    def __init__(self, api, config: VolcanoConfig):
        super().__init__(api, config)
        self.ranks = [
            VolcanoRank(api, c, i, config["ranks"][i]["architecture"], 0)
            for i, c in enumerate(config.rank_configs)
        ]
        self.groups = (
            f"/apis/scheduling.volcano.sh/v1beta1/namespaces/{config['namespace']}/podgroups"
        )
        self.creation_group = None
        self.creation_window = None
        self.creation_checkpoint = False
        self.queue_path = "/apis/scheduling.volcano.sh/v1beta1/queues/" + config.queue.name

    def preflight(self):
        super().preflight()
        validate_queue(self.config.queue, self.api.request("GET", self.queue_path))

    def manifest(
        self,
        attempt,
        resources,
        deadline_seconds,
        *,
        fault_probe_profile=None,
        volcano_checkpoint_profile=None,
        checkpoint=None,
        reporting=False,
        rendezvous_profile=None,
        **extras,
    ):
        check(not any(extras.values()), "unsupported Volcano profile")
        if volcano_checkpoint_profile:
            check(
                volcano_checkpoint_profile == "rank-pvc-report-v1"
                and bool(checkpoint)
                and reporting == "pod-log-v2"
                and rendezvous_profile == "cluster-ip-v1"
                and not fault_probe_profile,
                "complete Volcano checkpoint profile required",
            )
            from gpu_platform_agent.volcano_checkpoint import verify_storage

            verify_storage(self.api, self.config.ddp)
        else:
            check(
                not checkpoint and not reporting and not rendezvous_profile,
                "checkpoint opt-in required",
            )
        for key, value in {
            "nodes": 2,
            "gpu_per_node": 1,
            "cpu_millicores_per_node": 2000,
            "memory_bytes_per_node": 4294967296,
        }.items():
            check(type(resources.get(key)) is int and resources[key] == value, "invalid grant")
        plan = compile_plan(
            self.config.ddp,
            attempt,
            self.config.queue,
            deadline_seconds=deadline_seconds,
            fault_probe_profile=fault_probe_profile,
            checkpoint=checkpoint,
        )
        body = plan.body
        return {
            "plan": body,
            "ranks": body["jobs"],
            "service": body["service"],
            **(
                {
                    "checkpoint": checkpoint,
                    "report_profile": "pod-log-v2",
                    "rendezvous_profile": "cluster-ip-v1",
                }
                if checkpoint
                else {}
            ),
        }

    @staticmethod
    def valid_service(manifest, obj):
        return bool(
            DdpJobs.valid_service(manifest, obj)
            and not obj["metadata"].get("deletionTimestamp")
            and obj["metadata"].get("ownerReferences", [])
            == manifest["metadata"].get("ownerReferences", [])
        )

    def reference(self, state):
        result = super().reference(state)
        if result is not None:
            result["scope"]["volcano"] = {
                "profile": "ddp-volcano-checkpoint-report-v1"
                if state["manifest"]["plan"].get("checkpoint")
                else "ddp-volcano-fault-probe-v1"
                if state["manifest"]["plan"].get("fault_probe_profile")
                else PROFILE,
                "queue_name": self.config.queue.name,
                "queue_uid": self.config.queue.uid,
            }
            result["podgroup_uid"] = state.get("podgroup_uid")
        return result

    def group(self, state, persist):
        body = state["manifest"]["plan"]
        plan = compile_plan(
            self.config.ddp,
            body["attempt_id"],
            self.config.queue,
            deadline_seconds=body["jobs"][0]["spec"]["activeDeadlineSeconds"],
            fault_probe_profile=body.get("fault_probe_profile"),
            checkpoint=body.get("checkpoint"),
        )
        check(body == plan.body, "journal plan changed")
        manifest = body["podgroup"]
        path = self.groups + "/" + manifest["metadata"]["name"]
        obj = self.get(path)
        if obj is None:
            check(not state.get("podgroup_attempted"), "PodGroup create outcome unknown")
            self.preflight()
            # Preflight network latency never renews a grant.
            check(
                state["desired"] != "Cancel"
                and self.current_time(state["observed_ms"])
                < min(state["start_before_ms"], state["deadline_ms"]),
                "start window elapsed before PodGroup dispatch",
            )
            self.check_create()
            state["podgroup_attempted"] = True
            persist(state)
            try:
                obj = self.api.request("POST", self.groups, manifest)
            except KubernetesError as error:
                if error.status != 409:
                    raise
                obj = self.get(path)
        else:
            check(state.get("podgroup_attempted"), "unjournaled PodGroup cannot be adopted")
        check(obj is not None, "PodGroup outcome unobserved")
        uid = state.get("podgroup_uid") or obj.get("metadata", {}).get("uid")
        bound = bind_group(plan, obj, uid, config=self.config.ddp, queue=self.config.queue).body
        if state.get("podgroup_uid"):
            check(
                state["manifest"]["ranks"] == bound["jobs"]
                and state["manifest"]["service"] == bound["service"],
                "bound manifests changed",
            )
        self.creation_group = (manifest, uid)
        state["podgroup_uid"] = uid
        state["manifest"]["ranks"] = bound["jobs"]
        state["manifest"]["service"] = bound["service"]
        persist(state)

    def reconcile(self, saved, now, persist=lambda state: None):
        self.creation_group = None
        self.creation_checkpoint = bool(saved.get("manifest", {}).get("checkpoint"))
        self.creation_window = (
            (min(saved["start_before_ms"], saved["deadline_ms"]), max(now, saved["observed_ms"]))
            if saved.get("create_intent")
            else None
        )
        state = copy.deepcopy(saved)
        state["release_verified"] = False
        state["observed_ms"] = max(now, state["observed_ms"])
        if not state.get("create_intent"):
            return super().reconcile(state, now, persist)
        if not state.get("podgroup_attempted") and (
            state["desired"] == "Cancel"
            or self.current_time(now) >= min(state["start_before_ms"], state["deadline_ms"])
        ):
            state["release_verified"] = True
            state["stop_reason"] = state["stop_reason"] or "StartWindowExpired"
            persist(state)
            return state
        error = None
        try:
            self.group(state, persist)
        except ERRORS as failure:
            error = failure
            state["group_failed"] = True
            persist(state)
        if not state.get("podgroup_uid"):
            if error:
                raise error
            raise ProtocolError("PodGroup UID not pinned")
        # Queue validation gates new effects, but a closed queue must not block stopping ranks.
        if "ranks" not in state:
            state["ranks"] = [
                {**copy.deepcopy(state), "manifest": m} for m in state["manifest"]["ranks"]
            ]
            persist(state)
        desired = state["desired"]
        if state.get("group_failed"):
            state["desired"] = "Cancel"

        def save(updated):
            updated["desired"] = desired
            if error:
                updated["release_verified"] = False
            persist(updated)

        try:
            result = super().reconcile(state, now, save)
        except ERRORS:
            raise
        result["desired"] = desired
        if error:
            result["release_verified"] = False
            persist(result)
            raise error
        return result

    def creation_guard(self):
        # Called for each new group/service/rank effect through CpuJournal.check_create.
        validate_queue(self.config.queue, self.api.request("GET", self.queue_path))
        if self.creation_group:
            manifest, uid = self.creation_group
            obj = self.get(self.groups + "/" + manifest["metadata"]["name"])
            check(obj is not None, "PodGroup disappeared before child dispatch")
            validate_object(manifest, obj, uid)
        if self.creation_checkpoint:
            from gpu_platform_agent.volcano_checkpoint import verify_storage

            verify_storage(self.api, self.config.ddp)
        # Queue/root/storage reads can block. Recheck after them, before the attempted commit/POST.
        if self.creation_window:
            end, now = self.creation_window
            check(self.current_time(now) < end, "grant expired during creation checks")

    def check_create(self):
        self.creation_guard()

    def extend_inventory(self, states, report):
        from gpu_platform_agent.inventory import list_objects

        groups = list_objects(self.api, self.groups)
        expected = {
            s["manifest"]["plan"]["podgroup"]["metadata"]["name"]: s
            for s in states
            if s.get("create_intent")
        }
        seen = set()
        for group in groups:
            meta = group["metadata"]
            seen.add(meta["name"])
            state = expected.get(meta["name"])
            reason = None
            if not state or not state.get("podgroup_attempted"):
                reason = "UnjournaledObject"
            elif state.get("podgroup_uid") and state["podgroup_uid"] != meta["uid"]:
                reason = "UIDConflict"
            else:
                try:
                    validate_object(state["manifest"]["plan"]["podgroup"], group, meta["uid"])
                except (ProtocolError, ValueError):
                    reason = "SpecConflict"
            if reason:
                report["issues"].append(
                    {"kind": "PodGroup", "name": meta["name"], "uid": meta["uid"], "reason": reason}
                )
        for name, state in expected.items():
            if (
                name not in seen
                and state.get("podgroup_attempted")
                and not state.get("release_verified")
            ):
                report["issues"].append(
                    {
                        "kind": "PodGroup",
                        "name": name,
                        "uid": state.get("podgroup_uid"),
                        "reason": "MissingEvidence",
                    }
                )
        report["issues"].sort(
            key=lambda i: (i["kind"], i["name"] or "", i["uid"] or "", i["reason"])
        )
        report["counts"]["podgroups"] = len(groups)
        report["objects_digest"] = digest(
            {
                "base": report["objects_digest"],
                "podgroups": [
                    (g["metadata"]["uid"], g["metadata"].get("resourceVersion")) for g in groups
                ],
            }
        )

    def cleanup(self, saved):
        check(saved.get("release_verified"), "all-rank terminal evidence required")
        # DdpJobs removes retained rank evidence/Jobs then rendezvous, using UID preconditions.
        if saved.get("ranks"):
            super().cleanup(saved)
        if not saved.get("podgroup_uid"):
            check(not saved.get("podgroup_attempted"), "unknown PodGroup cannot be cleaned")
            return
        manifest = saved["manifest"]["plan"]["podgroup"]
        path = self.groups + "/" + manifest["metadata"]["name"]
        obj = self.get(path)
        if obj is None:
            return
        validation = copy.deepcopy(obj)
        validation["metadata"].pop("deletionTimestamp", None)
        validate_object(manifest, validation, saved["podgroup_uid"])
        # Never delete a root while a retained/recreated rank or Service is still visible.
        for rank, part in zip(self.ranks, saved.get("ranks", []), strict=True):
            if rank.get(rank.jobs + "/" + part["manifest"]["metadata"]["name"]) is not None:
                raise CleanupPending("rank cleanup still pending")
            if any(
                any(
                    o.get("uid") == part.get("job_uid")
                    for o in p["metadata"].get("ownerReferences", [])
                )
                for p in rank.list_pods()
            ):
                raise CleanupPending("Pod cleanup still pending")
        if (
            self.get(self.services + "/" + saved["manifest"]["service"]["metadata"]["name"])
            is not None
        ):
            raise CleanupPending("rendezvous cleanup still pending")
        self.api.request(
            "DELETE",
            path,
            {
                "apiVersion": "v1",
                "kind": "DeleteOptions",
                "preconditions": {"uid": saved["podgroup_uid"]},
                "propagationPolicy": "Foreground",
            },
        )
