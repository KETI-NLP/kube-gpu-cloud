"""Fail-closed checks for the fixed two-rank inference acceptance trial, not admission."""

import re
from datetime import UTC, datetime

from gpu_platform.adapters.lws import observe
from gpu_platform.domain.serving import IMAGES, MODEL, REVISION

OWNER = "gpu-platform.dev/trial-owner"
PARALLEL = re.compile(
    r"rank (\d+) in world size (\d+) is assigned as DP rank (\d+), PP rank (\d+), "
    r"PCP rank (\d+), TP rank (\d+), EP rank (?:N/A|\d+), EPLB rank (?:N/A|\d+)"
)


def timestamp(value):
    value = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if value.tzinfo is None:
        raise ValueError("aware timestamp required")
    return value


def preflight(snapshot, ranks, cluster_uid, stack_lock, trial_lock, now=None):
    """Snapshot format is normalized by the live reader; stale/missing values block execution."""
    now = now or datetime.now(UTC)
    reasons = []
    if snapshot.get("cluster_uid") != cluster_uid:
        reasons.append("ClusterIdentityChanged")
    if not 0 <= (now - timestamp(snapshot["at"])).total_seconds() <= 60:
        reasons.append("ObservationStale")
    if trial_lock["model"] != MODEL or trial_lock["revision"] != REVISION:
        reasons.append("ModelLockMismatch")
    if (
        trial_lock["disk_policy"] != {"compressed_multiplier": 3, "reserve_bytes": 10 * 2**30}
        or trial_lock["trial_max_seconds"] != 900
    ):
        reasons.append("TrialPolicyMismatch")
    if stack_lock["vllm"]["version"] != "0.29.0-cu129":
        reasons.append("RuntimeLockMismatch")
    controllers = snapshot.get("controllers", [])
    if (
        len(controllers) != 4
        or len({x["path"] for x in controllers}) != 4
        or any(
            x["uid"] != x["expected_uid"]
            or x["status"].get("availableReplicas") != 1
            or x["status"].get("updatedReplicas") != 1
            or x["status"].get("observedGeneration") != x["generation"]
            for x in controllers
        )
    ):
        reasons.append("ControllerUnavailable")
    if snapshot.get("active_gpu_pods") != []:
        reasons.append("GpuAllocationPresentOrUnknown")
    nodes = snapshot.get("nodes", [])
    if len(nodes) != 2 or len({n["name"] for n in nodes}) != 2:
        reasons.append("NodeSetMismatch")
    storage = []
    for rank in ranks:
        node = next((n for n in nodes if n["name"] == rank["node_name"]), None)
        if node is None:
            reasons.append("NodeMissing")
            continue
        if node["uid"] != rank["node_uid"] or node["architecture"] != rank["architecture"]:
            reasons.append("NodeIdentityChanged")
        conditions = {c["type"]: c["status"] for c in node.get("conditions", [])}
        if (
            conditions.get("Ready") != "True"
            or any(
                conditions.get(c) != "False"
                for c in ["DiskPressure", "MemoryPressure", "PIDPressure"]
            )
            or node.get("unschedulable")
            or node.get("taints")
        ):
            reasons.append("NodeUnavailable")
        if node.get("allocatable", {}).get("nvidia.com/gpu") != "1":
            reasons.append("GpuShapeChanged")
        # Keep the conservative threshold even for cached images; do not guess layer sharing.
        needed = stack_lock["vllm"]["compressed_bytes"][rank["architecture"]] * 3 + 10 * 2**30
        filesystems = [node.get("fs"), node.get("runtime", {}).get("imageFs")]
        available = []
        for fs in filesystems:
            if (
                not fs
                or type(fs.get("availableBytes")) is not int
                or not 0 <= (now - timestamp(fs["time"])).total_seconds() <= 120
            ):
                reasons.append("FilesystemObservationUnavailable")
            else:
                available.append(fs["availableBytes"])
        fits = len(available) == 2 and min(available) >= needed
        if not fits:
            reasons.append("StoragePreparationRequired")
        storage.append(
            {
                "node": rank["node_name"],
                "required_bytes": needed,
                "available_bytes": min(available) if available else None,
                "fits": fits,
            }
        )
    return {
        "ready_for_trial": not reasons,
        "reasons": sorted(set(reasons)),
        "storage": storage,
        "as_of": now.isoformat(),
        "execution_authorization": False,
        "uncompressed_image_size_measured": False,
    }


def ranks_ready(lws, uid, sets, pods, ranks, templates):
    observed = observe(lws, uid, sets, pods)
    if observed["state"] != "GroupReady" or len(pods) != 2 or len(observed["pod_uids"]) != 2:
        raise ValueError("complete current group required")
    result = []
    for index, rank in enumerate(ranks):
        pod = next(
            p
            for p in pods
            if p["metadata"]["labels"]["leaderworkerset.sigs.k8s.io/worker-index"] == str(index)
        )
        spec, status = pod["spec"], pod["status"]
        containers = spec.get("containers", [])
        statuses = status.get("containerStatuses", [])
        if (
            pod["metadata"].get("deletionTimestamp")
            or spec.get("nodeName") != rank["node_name"]
            or len(containers) != 1
            or len(statuses) != 1
        ):
            raise ValueError("rank identity or container set mismatch")
        container, running = containers[0], statuses[0]
        expected_spec = templates[index]["spec"]
        if any(
            spec.get(k) != expected_spec[k]
            for k in [
                "schedulerName",
                "nodeSelector",
                "automountServiceAccountToken",
                "securityContext",
            ]
        ):
            raise ValueError("pinned Pod execution policy changed")
        if any(
            spec.get(k)
            for k in ["hostNetwork", "hostPID", "hostIPC", "initContainers", "ephemeralContainers"]
        ):
            raise ValueError("unexpected host access or additional executable containers")
        expected = expected_spec["containers"][0]
        if any(
            container.get(k) != expected[k]
            for k in ["image", "command", "args", "resources", "securityContext"]
        ):
            raise ValueError("pinned engine template changed")
        env = container.get("env", [])
        if len({e["name"] for e in env}) != len(env) or any(e not in env for e in expected["env"]):
            raise ValueError("required engine environment changed")
        image = IMAGES[rank["architecture"]]
        if (
            container["name"] != "engine"
            or container["image"] != image
            or running["name"] != "engine"
            or image.split("@", 1)[1]
            != running.get("imageID", "").removeprefix("docker-pullable://").split("@")[-1]
        ):
            raise ValueError("runtime image identity mismatch")
        if (
            running.get("restartCount") != 0
            or not running.get("ready")
            or not running.get("state", {}).get("running")
            or not running.get("containerID")
        ):
            raise ValueError("current ready container without restarts required")
        if container.get("resources", {}).get("requests", {}).get("nvidia.com/gpu") != "1":
            raise ValueError("one GPU per rank required")
        result.append(
            {
                "rank": index,
                "pod": pod["metadata"]["name"],
                "pod_uid": pod["metadata"]["uid"],
                "node": rank["node_name"],
                "node_uid": rank["node_uid"],
                "container_id": running["containerID"],
                "image_id": running["imageID"],
                "template_revision": pod["metadata"]["labels"][
                    "leaderworkerset.sigs.k8s.io/template-revision-hash"
                ],
            }
        )
    return result


def model_proof(identity, log, files, lock):
    # The pinned vLLM source defines these rank fields. Logs are auxiliary to UID/file/request proof.
    ranks = {tuple(map(int, m)) for m in PARALLEL.findall(log)}
    expected = (identity["rank"], 2, 0, identity["rank"], 0, 0)
    if ranks != {expected}:
        raise ValueError("expected distributed PP rank proof missing or conflicting")
    if (
        files.get("revision") != REVISION
        or files.get("model") != MODEL
        or files.get("files") != lock["files"]
    ):
        raise ValueError("pinned model file hashes required on each rank")
    if str(files.get("vllm_version")).split("+", 1)[0] != "0.29.0":
        raise ValueError("engine version mismatch")
    return {
        **identity,
        "world_size": 2,
        "pp_rank": identity["rank"],
        "tp_rank": 0,
        "model": MODEL,
        "revision": REVISION,
        "files": files["files"],
        "vllm_version": files["vllm_version"],
    }


def completion_proof(models, completion):
    if not any(m.get("id") == "trial-model" for m in models.get("data", [])):
        raise ValueError("served model identity missing")
    choices, usage = completion.get("choices"), completion.get("usage", {})
    if (
        completion.get("model") != "trial-model"
        or not isinstance(choices, list)
        or len(choices) != 1
    ):
        raise ValueError("completion model or choice count mismatch")
    if not isinstance(choices[0].get("text"), str) or not choices[0]["text"].strip():
        raise ValueError("nonempty generated output required")
    count = usage.get("completion_tokens")
    if (
        type(count) is not int
        or not 1 <= count <= 8
        or choices[0].get("finish_reason") not in {"stop", "length"}
    ):
        raise ValueError("bounded completed inference required")
    return {
        "model": "trial-model",
        "completion_tokens": count,
        "finish_reason": choices[0]["finish_reason"],
    }
