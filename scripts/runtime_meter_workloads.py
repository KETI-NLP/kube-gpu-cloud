"""Submit only stage Jobs and observer Pods reviewed for a sealed S1 request."""

import json
from datetime import UTC, datetime
from time import sleep

from gpu_platform_agent.kubernetes_http import KubernetesError
from gpu_platform_agent.nri_prospective_registration import compact_install_ids

from scripts.runtime_observer_group_binding import read_slot, require, uid


def workloads(ticket, node):
    source = compact_install_ids(ticket, node)["source"]
    suffix = source.replace("-", "")
    for phase in ("stage", "session"):
        yield source, f"gp-approved-{suffix}-{phase}", f"nri-s1-{suffix}-{phase}", phase


def _read(get, path):
    try:
        return get(path)
    except KubernetesError as error:
        if error.status != 404:
            raise
        return None


def submit_reviewed(approval, api, *, clock=lambda: datetime.now(UTC), pause=sleep):
    slot = approval["binding_slot"]
    ns = slot["namespace"]
    base = f"/api/v1/namespaces/{ns}"
    deadline = datetime.fromisoformat(approval["expires_at"])

    def get(path):
        return api.request("GET", path)

    receipts = {}
    while len(receipts) < 4:
        require(clock() < deadline, "CompactInstallWindowExpired")
        decision, group = read_slot(get, approval)
        require(group == approval["submitted_group"], "SubmittedObserverGroupChanged")
        for node in approval["nodes"]:
            for source, template, name, phase in workloads(slot["s1_uid"], node):
                if name in receipts:
                    continue
                review_path = f"{base}/podtemplates/{template}"
                review = _read(get, review_path)
                if review is None:
                    break
                meta = review["metadata"]
                annotations = meta["annotations"]
                require(
                    review["kind"] == "PodTemplate"
                    and meta["namespace"] == ns
                    and meta["name"] == template
                    and not meta.get("deletionTimestamp")
                    and annotations["gpu-platform.dev/s1-uid"] == slot["s1_uid"]
                    and annotations["gpu-platform.dev/group-slot-uid"]
                    == decision["metadata"]["uid"]
                    and annotations["gpu-platform.dev/lws-uid"] == group["lws_uid"]
                    and annotations["gpu-platform.dev/node-uid"] == node,
                    "MeteringApprovalChanged",
                )
                spec = review["template"]
                labels = spec["metadata"]["labels"]
                payload_meta = dict(labels=labels, annotations=spec["metadata"]["annotations"])
                require(
                    labels["gpu-platform.dev/source"] == source.replace("-", "")
                    and payload_meta["annotations"]["gpu-platform.dev/source-id"] == source,
                    "MeteringSourceChanged",
                )
                metadata = dict(
                    name=name,
                    namespace=ns,
                    labels={**labels, "gpu-platform.dev/meter-request": slot["s1_uid"]},
                    annotations={
                        **payload_meta["annotations"],
                        "gpu-platform.dev/meter-approval": uid(meta["uid"]),
                    },
                )
                if phase == "stage":
                    obj = dict(
                        apiVersion="batch/v1",
                        kind="Job",
                        metadata=metadata,
                        spec=dict(
                            activeDeadlineSeconds=60,
                            backoffLimit=0,
                            template=dict(metadata=payload_meta, spec=spec["spec"]),
                        ),
                    )
                    path = f"/apis/batch/v1/namespaces/{ns}/jobs"
                else:
                    obj = dict(apiVersion="v1", kind="Pod", metadata=metadata, spec=spec["spec"])
                    path = base + "/pods"
                # No adoption on conflict. A lost create reply requires reconciliation.
                require(_read(get, f"{path}/{name}") is None, "MeteringWorkloadAlreadyExists")
                # GET and admission use different caches. Probe the exact object
                # as the installer while a newly published parameter propagates.
                for attempt in range(4):
                    require(clock() < deadline, "CompactInstallWindowExpired")
                    try:
                        api.request("POST", path + "?dryRun=All", obj)
                        break
                    except KubernetesError as error:
                        if error.status != 422 or attempt == 3:
                            raise
                        pause(min(2**attempt, max(0, (deadline - clock()).total_seconds())))

                _, current_group = read_slot(get, approval)
                require(current_group == group, "SubmittedObserverGroupChanged")
                require(get(review_path) == review, "MeteringApprovalChanged")
                require(clock() < deadline, "CompactInstallWindowExpired")
                result = api.request("POST", path, obj)
                # Publish the original API reply from this restricted identity. The
                # management lifecycle consumes it by installer Pod UID and workload name.
                print(
                    json.dumps(
                        {"metering_create": name, "approval_uid": meta["uid"], "response": result},
                        separators=(",", ":"),
                    ),
                    flush=True,
                )
                actual = get(f"{path}/{name}")
                resource_uid = uid(result["metadata"]["uid"])
                require(
                    actual["metadata"]["uid"] == resource_uid
                    and not actual["metadata"].get("deletionTimestamp"),
                    "MeteringWorkloadChanged",
                )
                receipts[name] = {"uid": resource_uid, "approval_uid": uid(meta["uid"])}
        if len(receipts) < 4:
            pause(1)
    return receipts
