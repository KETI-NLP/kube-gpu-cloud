"""Dispatch the two approved Kubernetes runtime sandboxes under the starter identity."""

import hashlib
import json
import re
import time
from datetime import datetime
from http.client import HTTPException
from urllib.error import HTTPError

from scripts.runtime_original_start_review import decide, verify_pod_templates, verify_start_targets
from scripts.runtime_s1_publication import check, read_request, start_pod_name


def preparation_configured(spec, deployment, node):
    """Check the approved template has both image references and its node-specific state."""
    containers = spec.get("containers", [])
    if len(containers) not in (1, 2) or spec.get("nodeName") != node:
        return False
    container = containers[0]
    if len(containers) == 2 and (
        [c.get("name") for c in containers] != ["report", "receipt"]
        or {"name": "GP_RETAIN_PREPARATION", "value": "1"} not in container["env"]
        or containers[1].get("env") != [{"name": "GP_READ_NODE_RECEIPT", "value": "1"}]
    ):
        return False
    settings = [e for e in container.get("env", []) if e["name"] == "GP_PREPARATION_IMAGES"]
    if len(settings) != 1 or not isinstance(settings[0].get("value"), str):
        return False
    try:
        refs = json.loads(settings[0]["value"])
    except ValueError:
        return False
    digest_ref = r"[^\s@]+@sha256:[0-9a-f]{64}"
    if not isinstance(refs, dict) or refs.keys() != {"application", "sandbox"}:
        return False
    if not all(
        isinstance(v, str) and re.fullmatch(digest_ref, v)
        for v in [container.get("image"), *refs.values()]
    ):
        return False
    suffix = hashlib.sha256(node.encode()).hexdigest()[:8]
    claim = f"gp-node-prep-{deployment}-{suffix}"
    volumes = [v for v in spec.get("volumes", []) if v["name"] == "node-preparation"]
    mounts = [m for m in container.get("volumeMounts", []) if m["name"] == "node-preparation"]
    return volumes == [
        {"name": "node-preparation", "persistentVolumeClaim": {"claimName": claim}}
    ] and mounts == [{"name": "node-preparation", "mountPath": "/var/lib/node-preparation"}]


def creation_rejection(error):
    """Return only a verified Kubernetes admission failure. Keep response bodies private."""
    if not isinstance(error, HTTPError) or error.code not in (403, 422):
        return None
    try:
        raw = error.read(65537)
        if len(raw) > 65536:
            return None
        body = json.loads(raw)
    except (OSError, HTTPException, ValueError):
        return None
    finally:
        error.close()
    if not isinstance(body, dict) or not (
        body.get("kind") == "Status"
        and body.get("apiVersion") == "v1"
        and body.get("status") == "Failure"
        and body.get("code") == error.code
        and body.get("reason") == {403: "Forbidden", 422: "Invalid"}[error.code]
    ):
        return None
    if error.code == 403 and "exceeded quota:" in str(body.get("message", "")):
        return "ResourceQuotaExceeded"
    return body["reason"]


def dispatch(plan, delivery, api, clock):
    system = plan["system_namespace"]
    request = plan["request"]
    base = f"/api/v1/namespaces/{system}"
    deadline = datetime.fromisoformat(plan["expires_at"])
    observing = "observeCreated" in delivery
    if not observing:
        decision = decide(plan, api, clock(), "starter")
        check(decision["access_verified"] and decision["decision"].get("node_targets_verified"))
    else:
        check(datetime.fromisoformat(plan["issued_at"]) <= clock() < deadline)
        verify_start_targets(api, plan)
        intent = read_request(api, system, plan["request_uid"], request)
        check(set(intent["data"]) == {"request.json"} and not intent.get("immutable"))
    review = delivery["review"]
    record = api(base + "/configmaps/" + review["name"])
    meta = record["metadata"]
    check(
        record.get("immutable")
        and meta["uid"] == review["uid"]
        and not meta.get("deletionTimestamp")
    )
    check(json.loads(record["data"]["plan.json"]) == plan)
    runtime = delivery["runtimeClass"]
    obj = api("/apis/node.k8s.io/v1/runtimeclasses/" + runtime["name"])
    check(obj["metadata"]["uid"] == runtime["uid"] and obj["handler"] == runtime["handler"])
    check(not obj["metadata"].get("deletionTimestamp"))
    check(set(delivery["pods"]) == set(request["nodes"]))
    if observing:
        pods = [
            api(
                base
                + "/podtemplates/gp-start-"
                + request["deployment_id"]
                + "-"
                + hashlib.sha256(r["node"].encode()).hexdigest()[:8]
            )["template"]
            for r in plan["receipts"]
        ]
    else:
        pods = verify_pod_templates(
            api, system, request["deployment_id"], plan["receipts"], return_pods=True
        )
    mode = delivery.get("bootstrapRuntime", "scoped")
    check(mode in {"default", "node-preparation", "scoped"})
    if mode == "node-preparation":
        unavailable = [
            receipt["node"]
            for receipt, pod in zip(plan["receipts"], pods, strict=True)
            if not preparation_configured(pod["spec"], request["deployment_id"], receipt["node"])
        ]
        if unavailable:
            return {"state": "NodePreparationNotConfigured", "nodes": unavailable}
    reports = {}
    names = {}
    missing = []
    for receipt, pod in zip(plan["receipts"], pods, strict=True):
        node = receipt["node"]
        uid = receipt["node_uid"]
        template_name = (
            "gp-start-"
            + request["deployment_id"]
            + "-"
            + hashlib.sha256(node.encode()).hexdigest()[:8]
        )
        names[node] = start_pod_name(template_name, pod["spec"], request["attempts"][uid])
        if mode in {"default", "node-preparation"}:
            check("runtimeClassName" not in pod["spec"])
            check(
                any(
                    vol.get("configMap", {}).get("name")
                    == "gp-start-input-" + request["deployment_id"]
                    for vol in pod["spec"]["volumes"]
                )
            )
        else:
            check(pod["spec"].get("runtimeClassName") == runtime["name"])
        duration = pod["spec"]["activeDeadlineSeconds"]
        check(type(duration) is int and duration > 0)
        if mode != "node-preparation":
            check(duration <= 90)
        check(receipt["preparation"]["runtime_class_uid"] == runtime["uid"])
        check(receipt["preparation"]["handler"] == runtime["handler"])
        ref = delivery["pods"][uid]
        original = api(base + "/pods/" + ref["name"])
        check(
            original["metadata"]["uid"] == ref["uid"]
            and not original["metadata"].get("deletionTimestamp")
        )
        check(original["spec"]["nodeName"] == node and original["status"]["phase"] == "Succeeded")
        check(original["spec"]["serviceAccountName"] == pod["spec"]["serviceAccountName"])
        (container,) = original["status"]["containerStatuses"]
        end = container["state"]["terminated"]
        check(
            container["name"] == "report"
            and container["restartCount"] == 0
            and end["exitCode"] == 0
        )
        result = json.loads(end["message"])
        for key in (
            "cluster_uid",
            "scope_id",
            "deployment_id",
            "node_uid",
            "boot_id",
            "service_account_uid",
        ):
            check(result[key] == receipt[key])
        check(result["reporter_pod_uid"] == ref["uid"])
        reports[node] = result
        approved = result["start_input"]
        check(approved["state"] == "StartInputVerified" and approved["session_opened"] is False)
        check(
            approved["review_uid"] == review["uid"]
            and approved["request_uid"] == plan["request_uid"]
        )
        check(approved["attempt_id"] == request["attempts"][uid])
        deadline = min(deadline, datetime.fromisoformat(approved["valid_until"]))
        handlers = api("/api/v1/nodes/" + node)["status"].get("runtimeHandlers")
        if handlers and runtime["handler"] not in {h["name"] for h in handlers}:
            missing.append(node)
    check(clock() < deadline)
    wait_seconds = (
        max(pod["spec"]["activeDeadlineSeconds"] for pod in pods) + 45
        if mode == "node-preparation"
        else 45
    )
    if "observeCreated" in delivery:
        check(mode in {"default", "node-preparation"})
        return observe_created(
            plan, delivery["observeCreated"], reports, api, clock, deadline, names, wait_seconds
        )
    created = []
    if mode == "node-preparation":
        remaining = (deadline - clock()).total_seconds()
        required = max(pod["spec"]["activeDeadlineSeconds"] for pod in pods)
        if required > remaining:
            return {
                "state": "DispatchStopped",
                "reason": "PreparationWindowTooShort",
                "required_seconds": required,
                "remaining_seconds": max(0, int(remaining)),
                "created": created,
            }
    for pod in pods:
        for retry in range(3):
            try:
                verify_start_targets(api, plan)
                intent = read_request(api, system, plan["request_uid"], request)
                check(set(intent["data"]) == {"request.json"} and not intent.get("immutable"))
                now = clock()
                check(now < deadline)
                if mode == "node-preparation":
                    check(pod["spec"]["activeDeadlineSeconds"] <= (deadline - now).total_seconds())
            except Exception:
                return {"state": "DispatchStopped", "created": created}
            # The names and admission policy are fixed. A lost reply must never start another pair.
            try:
                observed = api(base + "/pods", pod)
                check(
                    observed["metadata"]["name"] == pod["metadata"]["name"]
                    and observed["spec"] == pod["spec"]
                )
                created.append(
                    {"name": pod["metadata"]["name"], "uid": observed["metadata"]["uid"]}
                )
                break
            except Exception as error:
                reason = creation_rejection(error)
                if reason == "ResourceQuotaExceeded" and retry < 2:
                    time.sleep(2)
                    continue
                if reason:
                    return {
                        "state": "DispatchRejected",
                        "rejected": pod["metadata"]["name"],
                        "reason": reason,
                        "created": created,
                    }
                return {
                    "state": "DispatchUncertain",
                    "created": created,
                    "uncertain": pod["metadata"]["name"],
                }
    if mode in {"default", "node-preparation"}:
        refs = {
            receipt["node_uid"]: pod["uid"]
            for receipt, pod in zip(plan["receipts"], created, strict=True)
        }
        return observe_created(plan, refs, reports, api, clock, deadline, names, wait_seconds)
    return {"state": "SandboxPodsCreated", "created": created, "handler_not_advertised": missing}


def observe_created(plan, refs, reports, api, clock, deadline, names, wait_seconds=45):
    """Observe only the originally created Pod UIDs. A delayed result never reissues a start."""
    from scripts.runtime_node_identity import preparation_result, read_node_start_requests

    system = plan["system_namespace"]
    check(set(refs) == set(plan["request"]["nodes"]) and len(set(refs.values())) == 2)
    until = time.monotonic() + wait_seconds
    while clock() < deadline:
        completed = True
        for node, report in reports.items():
            name = names[node]
            pod = api(f"/api/v1/namespaces/{system}/pods/{name}")
            check(pod["metadata"]["uid"] == refs[report["node_uid"]])
            check(not pod["metadata"].get("deletionTimestamp"))
            phase = pod["status"]["phase"]
            if phase in {"Failed", "Unknown"}:
                return {"state": "NodeStartUnavailable", "node": node, "service_pods": refs}
            if len(pod.get("spec", {}).get("containers", [])) == 2:
                try:
                    available = preparation_result(pod) is not None
                except ValueError:
                    return {"state": "NodeStartUnavailable", "node": node, "service_pods": refs}
            else:
                available = phase == "Succeeded"
            completed = completed and available
        if completed:
            requests = read_node_start_requests(api, system, reports, refs, clock)
            return {
                "state": "NodeStartRequestsReceived",
                "requests": requests,
                "service_pods": refs,
            }
        if time.monotonic() >= until:
            break
        time.sleep(1)
    return {"state": "NodeStartObservationPending", "service_pods": refs}
