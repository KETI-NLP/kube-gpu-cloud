"""T-VOL-01: offline, explicit two-rank Job + PodGroup compiler and UID graph.

No Kubernetes I/O, admission, reservation, execution, or legacy adapter switching.
"""

import json
import re
from copy import deepcopy
from dataclasses import dataclass

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import uuid

from gpu_platform_agent.cpu_jobs import HASH, LABEL, subset
from gpu_platform_agent.ddp_jobs import RANK, DdpConfig, DdpJobs
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.quantities import same_resources

PROFILE = "ddp-volcano-plan-v1"
PROBE_PLAN = "ddp-volcano-fault-probe-plan-v1"
PROBE = "gpu-ready-delay-v1"
CHECKPOINT_PLAN = "ddp-volcano-checkpoint-plan-v1"
GROUP = "scheduling.k8s.io/group-name"
QUEUE = "scheduling.volcano.sh/queue-name"


def check(condition, message):
    if not condition:
        raise ProtocolError(message)


def name(value):
    check(
        isinstance(value, str) and re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", value),
        "invalid name",
    )


def seal(obj):
    obj["metadata"].pop("annotations", None)
    obj["metadata"]["annotations"] = {HASH: digest(obj)}
    return obj


@dataclass(frozen=True)
class QueueBinding:
    cluster_uid: str
    namespace_uid: str
    name: str
    uid: str

    def __post_init__(self):
        for value in (self.cluster_uid, self.namespace_uid, self.uid):
            uuid(value)
        name(self.name)


@dataclass(frozen=True)
class TrainingPlan:
    """Owned immutable bytes; callers receive independent decoded copies."""

    raw: bytes

    @property
    def body(self):
        return json.loads(self.raw)

    @property
    def fingerprint(self):
        return digest(self.body)


class OfflineOnly:
    def request(self, *args, **kwargs):
        raise ProtocolError("training plan compiler must not access Kubernetes")


def compile_plan(
    config: DdpConfig,
    attempt_id: str,
    queue: QueueBinding,
    *,
    deadline_seconds: int = 60,
    fault_probe_profile: str | None = None,
    checkpoint: dict | None = None,
) -> TrainingPlan:
    check(fault_probe_profile in {None, PROBE}, "invalid fault probe profile")
    # Embedded checkpoint source contains repr(dict); normalize before generating bytes.
    # JSON/journal roundtrips must not reorder a restore manifest into a new Job command.
    if checkpoint is not None:
        checkpoint = json.loads(json.dumps(checkpoint, sort_keys=True))
    uuid(attempt_id)
    check(type(deadline_seconds) is int and 1 <= deadline_seconds <= 60, "invalid deadline")
    check(
        config["cluster_uid"] == queue.cluster_uid
        and config["namespace_uid"] == queue.namespace_uid,
        "queue scope mismatch",
    )
    check(
        not config.values.get("hold_seconds") and not (checkpoint and fault_probe_profile),
        "unsupported Volcano hold/probe/checkpoint combination",
    )
    resources = {
        "nodes": 2,
        "gpu_per_node": 1,
        "cpu_millicores_per_node": 2000,
        "memory_bytes_per_node": 4294967296,
    }
    old = DdpJobs(OfflineOnly(), config).manifest(attempt_id, resources, deadline_seconds)
    if checkpoint:
        from gpu_platform_agent.volcano_checkpoint import configure_manifest

        configure_manifest(config, attempt_id, old, checkpoint)
    group_name = "gp-" + attempt_id
    group = seal(
        {
            "apiVersion": "scheduling.volcano.sh/v1beta1",
            "kind": "PodGroup",
            "metadata": {
                "name": group_name,
                "namespace": config["namespace"],
                "labels": {LABEL: attempt_id},
            },
            "spec": {
                "minMember": 2,
                "queue": queue.name,
                "minResources": {"cpu": "4000m", "memory": "8192Mi", "nvidia.com/gpu": "2"},
            },
        }
    )
    for rank, job in enumerate(old["ranks"]):
        template = job["spec"]["template"]
        template["metadata"]["annotations"] = {GROUP: group_name, QUEUE: queue.name}
        template["spec"]["schedulerName"] = "volcano"
        template["spec"]["nodeSelector"]["kubernetes.io/arch"] = config["ranks"][rank][
            "architecture"
        ]
        if fault_probe_profile:
            from gpu_platform_agent.volcano_probe import command

            container = template["spec"]["containers"][0]
            container["command"][-1] = command(
                rank, attempt_id, f"tcp://gp-{attempt_id}-rdzv.{config['namespace']}.svc:29500"
            )
            container["env"] = [
                {
                    "name": "GPU_PLATFORM_POD_UID",
                    "valueFrom": {"fieldRef": {"apiVersion": "v1", "fieldPath": "metadata.uid"}},
                }
            ]
        seal(job)
    service = seal(old["service"])
    return TrainingPlan(
        canonical(
            {
                "profile": CHECKPOINT_PLAN
                if checkpoint
                else PROBE_PLAN
                if fault_probe_profile
                else PROFILE,
                **({"checkpoint": checkpoint} if checkpoint else {}),
                **({"fault_probe_profile": fault_probe_profile} if fault_probe_profile else {}),
                "volcano_version": "1.15.2",
                "state": "PlannedNotAdmitted",
                "execution_enabled": False,
                "reservation_created": False,
                "attempt_id": attempt_id,
                "cluster_uid": queue.cluster_uid,
                "namespace_uid": queue.namespace_uid,
                "queue": {"name": queue.name, "uid": queue.uid},
                "nodes": [
                    {k: r[k] for k in ("node_name", "node_uid", "architecture")}
                    for r in config["ranks"]
                ],
                "podgroup": group,
                "service": service,
                "jobs": old["ranks"],
            }
        )
    )


def validate_plan(
    plan: TrainingPlan,
    config: DdpConfig,
    attempt_id: str,
    queue: QueueBinding,
    *,
    deadline_seconds: int = 60,
    fault_probe_profile: str | None = None,
    checkpoint: dict | None = None,
) -> None:
    expected = compile_plan(
        config,
        attempt_id,
        queue,
        deadline_seconds=deadline_seconds,
        fault_probe_profile=fault_probe_profile,
        checkpoint=checkpoint,
    )
    check(plan.raw == expected.raw, "plan differs from pinned compiler output")


def validate_queue(binding: QueueBinding, current: dict) -> None:
    check(
        current.get("apiVersion") == "scheduling.volcano.sh/v1beta1"
        and current.get("kind") == "Queue",
        "invalid Queue kind",
    )
    meta = current.get("metadata", {})
    check(
        meta.get("name") == binding.name
        and meta.get("uid") == binding.uid
        and not meta.get("namespace")
        and not meta.get("deletionTimestamp"),
        "Queue identity changed",
    )
    check(current.get("status", {}).get("state") == "Open", "Queue not Open")


def validate_object(expected: dict, current: dict, uid_pin: str) -> None:
    uuid(uid_pin)
    if expected.get("kind") == "PodGroup":
        # The API canonicalizes resource quantities (4000m -> 4, 8192Mi -> 8Gi).
        current = deepcopy(current)
        resources = expected["spec"]["minResources"]
        check(
            same_resources(resources, current.get("spec", {}).get("minResources")),
            "PodGroup resource envelope changed",
        )
        current["spec"]["minResources"] = resources
    meta = current.get("metadata", {})
    check(
        meta.get("uid") == uid_pin
        and not meta.get("deletionTimestamp")
        and subset(expected, current),
        "object identity or manifest changed",
    )
    check(
        meta.get("ownerReferences", []) == expected["metadata"].get("ownerReferences", []),
        "unexpected owner graph",
    )


def bind_group(
    plan: TrainingPlan, current_group: dict, uid_pin: str, *, config: DdpConfig, queue: QueueBinding
) -> TrainingPlan:
    """Bind to the UID from a separately authorized create/read. No synthetic UID generation."""
    body = plan.body
    check(
        body.get("profile") in {PROFILE, PROBE_PLAN, CHECKPOINT_PLAN} and "group_uid" not in body,
        "invalid unbound plan",
    )
    validate_plan(
        plan,
        config,
        body["attempt_id"],
        queue,
        deadline_seconds=body["jobs"][0]["spec"]["activeDeadlineSeconds"],
        fault_probe_profile=body.get("fault_probe_profile"),
        checkpoint=body.get("checkpoint"),
    )
    validate_object(body["podgroup"], current_group, uid_pin)
    body["group_uid"] = uid_pin
    owner = {
        "apiVersion": "scheduling.volcano.sh/v1beta1",
        "kind": "PodGroup",
        "name": body["podgroup"]["metadata"]["name"],
        "uid": uid_pin,
        "controller": False,
        "blockOwnerDeletion": False,
    }
    for obj in [body["service"], *body["jobs"]]:
        obj["metadata"]["ownerReferences"] = [owner]
        seal(obj)
    return TrainingPlan(canonical(body))


def validate_graph(
    plan: TrainingPlan,
    config: DdpConfig,
    current_group: dict,
    current_service: dict,
    current_jobs: list[dict],
    current_pods: list[dict],
    *,
    queue: QueueBinding,
    service_uid: str,
    job_uids: tuple[str, str],
    pod_uids: tuple[str, str],
) -> dict:
    """Identity/spec observation only. Never returns execution, release, or billing authority."""
    body = plan.body
    check(
        body.get("profile") in {PROFILE, PROBE_PLAN, CHECKPOINT_PLAN} and "group_uid" in body,
        "unbound training plan",
    )
    # Recompile from trusted operator configuration to prevent a caller forging a plan/hash.
    expected = compile_plan(
        config,
        body["attempt_id"],
        queue,
        deadline_seconds=body["jobs"][0]["spec"]["activeDeadlineSeconds"],
        fault_probe_profile=body.get("fault_probe_profile"),
        checkpoint=body.get("checkpoint"),
    )
    expected = bind_group(expected, current_group, body["group_uid"], config=config, queue=queue)
    check(expected.raw == plan.raw, "bound plan differs from compiler output")
    validate_object(body["podgroup"], current_group, body["group_uid"])
    validate_object(body["service"], current_service, service_uid)
    check(
        len(current_jobs) == len(current_pods) == len(job_uids) == len(pod_uids) == 2,
        "all ranks required",
    )
    check(
        len(set((body["group_uid"], service_uid, *job_uids, *pod_uids))) == 6,
        "duplicate object UID",
    )
    adapter = DdpJobs(OfflineOnly(), config)
    observations = []
    for rank, (job, pod, job_uid, pod_uid) in enumerate(
        zip(current_jobs, current_pods, job_uids, pod_uids, strict=True)
    ):
        validate_object(body["jobs"][rank], job, job_uid)
        uuid(pod_uid)
        meta = pod.get("metadata", {})
        check(
            meta.get("uid") == pod_uid
            and not meta.get("deletionTimestamp")
            and meta.get("namespace") == config["namespace"],
            "Pod identity changed",
        )
        owners = meta.get("ownerReferences", [])
        check(
            len(owners) == 1
            and owners[0].get("apiVersion") == "batch/v1"
            and owners[0].get("kind") == "Job"
            and owners[0].get("name") == job["metadata"]["name"]
            and owners[0].get("uid") == job_uid
            and owners[0].get("controller") is True,
            "Pod owner changed",
        )
        template = body["jobs"][rank]["spec"]["template"]
        check(subset(template["metadata"], meta), "Pod group/rank metadata changed")
        check(
            adapter.ranks[rank].valid_pod_spec(template["spec"], pod.get("spec", {})),
            "Pod envelope changed",
        )
        observed_spec = pod["spec"]
        check(
            observed_spec.get("securityContext") == template["spec"]["securityContext"],
            "Pod security changed",
        )
        check(len(observed_spec["containers"]) == 1, "extra container")
        for key in ("securityContext", "resources"):
            check(
                observed_spec["containers"][0].get(key) == template["spec"]["containers"][0][key],
                "container security/resources changed",
            )
        check(meta["labels"][RANK] == str(rank), "rank identity changed")
        observations.append(
            {
                "rank": rank,
                "job_uid": job_uid,
                "pod_uid": pod_uid,
                "phase": pod.get("status", {}).get("phase", "Unknown"),
            }
        )
    return {
        "state": "GraphObserved",
        "ranks": observations,
        "execution_enabled": False,
        "release_verified": False,
        "accounting_eligible": False,
    }
