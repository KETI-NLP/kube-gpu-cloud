"""Recheck a verified pair of start requests with independent, Pod-bound controller and executor identities."""

import hashlib
import ipaddress
import json
import os
import ssl
from datetime import UTC, datetime
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import HTTPSHandler, ProxyHandler, Request, build_opener

from gpu_platform_agent.kubernetes_http import NoRedirect
from gpu_platform_agent.strict_json import decode_json

from scripts.runtime_operator_credentials import (
    ExecutorBootstrapAccessDenied,
    review_executor,
    starter_access,
)
from scripts.runtime_s1_publication import check, read_request, start_pod_name


def verify_start_targets(api, plan):
    request = plan["request"]
    system = plan["system_namespace"]
    workload = plan["executor_subject"].split(":")[2]
    namespaces = {
        "kube-system": request["cluster_uid"],
        system: plan["system_namespace_uid"],
        workload: request["namespace_uid"],
    }
    check(len(namespaces) == 3)
    for namespace, uid in namespaces.items():
        row = api("/api/v1/namespaces/" + namespace)
        meta = row["metadata"]
        check(row["kind"] == "Namespace" and meta["name"] == namespace and meta["uid"] == uid)
        check(not meta.get("deletionTimestamp"))
        if namespace == workload:
            check(meta["annotations"]["gpu-platform.dev/serving-scope"] == request["scope_id"])
    for receipt in plan["receipts"]:
        node = receipt["node"]
        row = api("/api/v1/nodes/" + node)
        meta = row["metadata"]
        check(row["kind"] == "Node" and meta["name"] == node and meta["uid"] == receipt["node_uid"])
        check(not meta.get("deletionTimestamp") and not row["spec"].get("unschedulable"))
        check(row["status"]["nodeInfo"]["bootID"] == receipt["boot_id"])
        ready = [c["status"] for c in row["status"]["conditions"] if c["type"] == "Ready"]
        check(ready == ["True"])


def verify_pod_templates(api, system, deployment, receipts, *, return_pods=False):
    base = "/api/v1/namespaces/" + system
    verified = []
    for receipt in receipts:
        node = receipt["node"]
        target = "gp-start-" + deployment + "-" + hashlib.sha256(node.encode()).hexdigest()[:8]
        record = api(base + "/podtemplates/" + target)
        check(record["metadata"]["name"] == target and record["metadata"]["namespace"] == system)
        template = record["template"]
        target = start_pod_name(
            target, template["spec"], receipt.get("preparation", {}).get("attempt_id")
        )
        check(template["spec"]["nodeName"] == node)
        sa = template["spec"]["serviceAccountName"]
        check(receipt["service_account"] == f"system:serviceaccount:{system}:{sa}")
        labels = {"gpu-platform.dev/original-start": deployment}
        check(template["metadata"]["labels"] == labels)
        pod = {
            "apiVersion": "v1",
            "kind": "Pod",
            "metadata": {"name": target, "namespace": system, "labels": labels},
            "spec": template["spec"],
        }
        path = base + "/pods?dryRun=All"
        admitted = api(path, pod)
        check(admitted["metadata"]["name"] == target and admitted["spec"] == pod["spec"])
        outside = {**pod, "metadata": {**pod["metadata"], "name": target + "-other"}}
        try:
            api(path, outside)
        except HTTPError as exc:
            with exc:
                check(exc.code in {403, 422})
                status = decode_json(exc.read(65536), "admission denial")
            check("Session request outside approved Pod template" in status["message"])
        else:
            raise ValueError("unexpected admission outside approved template")
        verified.append(pod if return_pods else target)
    return verified


def decide(plan, api, now, role="executor"):
    check(
        datetime.fromisoformat(plan["issued_at"])
        <= now
        < datetime.fromisoformat(plan["expires_at"])
    )
    request = plan["request"]
    receipts = plan["receipts"]
    check(len(receipts) == len(request["attempts"]) == len(request["nodes"]) == 2)
    check({r["node_uid"] for r in receipts} == set(request["nodes"]) == set(request["attempts"]))
    check(
        len({r["service_account_uid"] for r in receipts})
        == len({r["reporter_pod_uid"] for r in receipts})
        == 2
    )
    for r in receipts:
        uid = r["node_uid"]
        check(
            r["request"] == {"action": "StartOriginalSession", "request_uid": plan["request_uid"]}
        )
        for field in ("deployment_id", "scope_id", "cluster_uid"):
            check(r[field] == request[field])
        check(r["workload_namespace_uid"] == request["namespace_uid"])
        check(
            r["boot_id"] == request["nodes"][uid]
            and r["preparation"]["attempt_id"] == request["attempts"][uid]
        )
    system = plan["system_namespace"]
    obj = read_request(api, system, plan["request_uid"], request)
    check(set(obj["data"]) == {"request.json"} and not obj.get("immutable"))
    account = (plan["executor_subject"], plan["executor_uid"], system)
    if "starter" in plan:
        starter = plan["starter"]
        executor = {"subject": account[0], "uid": account[1]}
        check(starter["uid"] != executor["uid"] and starter["subject"] != executor["subject"])
        if role == "starter":
            allowed = starter_access(api, starter, executor, system)
            decision = {
                "subject": starter["subject"],
                "uid": starter["uid"],
                "system_pod_create": allowed,
            }
            if allowed and plan.get("verify_pod_templates") is True:
                verify_start_targets(api, plan)
                decision["admitted_dry_run"] = verify_pod_templates(
                    api, system, request["deployment_id"], receipts
                )
                verify_start_targets(api, plan)
                decision["node_targets_verified"] = True
        else:
            check(role == "executor")
            decision = review_executor(api, *account, s1_name=obj["metadata"]["name"])
            allowed = True
        return {
            "deployment_id": request["deployment_id"],
            "request_uid": plan["request_uid"],
            "attempts": request["attempts"],
            "role": role,
            "decision": decision,
            "access_verified": allowed,
            "dispatched": False,
        }
    check(role == "executor")
    review_executor(api, *account, s1_name=obj["metadata"]["name"])
    try:
        review_executor(api, *account)
    except ExecutorBootstrapAccessDenied as exc:
        return {
            "deployment_id": request["deployment_id"],
            "request_uid": plan["request_uid"],
            "attempts": request["attempts"],
            "decision": exc.diagnostic(),
            "dispatched": False,
        }
    raise ValueError("unsupported original start protocol")


def projected_api():
    directory = Path("/var/run/start-review")
    client = build_opener(
        ProxyHandler({}),
        NoRedirect(),
        HTTPSHandler(context=ssl.create_default_context(cafile=str(directory / "ca.crt"))),
    )
    host = ipaddress.ip_address(os.environ["KUBERNETES_SERVICE_HOST"])
    origin = (
        "https://"
        + (f"[{host}]" if host.version == 6 else str(host))
        + ":"
        + os.environ["KUBERNETES_SERVICE_PORT_HTTPS"]
    )

    def api(path, body=None):
        req = Request(
            origin + path,
            data=None if body is None else json.dumps(body).encode(),
            headers={
                "Authorization": "Bearer " + (directory / "token").read_text().strip(),
                "Content-Type": "application/json",
            },
        )
        with client.open(req, timeout=5) as response:
            raw = response.read(65537)
            check(len(raw) <= 65536)
            return decode_json(raw, "original start review")

    return api


def main():
    plan = json.loads(Path("/review/plan.json").read_bytes())
    api = projected_api()
    role = os.environ.get("GP_REVIEW_ROLE", "executor")
    if role == "dispatch":
        from scripts.runtime_start_dispatch import dispatch

        delivery = json.loads(Path("/review/dispatch.json").read_bytes())
        decision = dispatch(plan, delivery, api, lambda: datetime.now(UTC))
    else:
        decision = decide(plan, api, datetime.now(UTC), role)
    Path("/dev/termination-log").write_text(json.dumps(decision))


if __name__ == "__main__":
    main()
