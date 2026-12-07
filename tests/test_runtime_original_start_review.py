import copy
import json
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from scripts.runtime_original_start_review import decide
from scripts.runtime_s1_publication import name


def uid():
    return str(uuid4())


@pytest.mark.parametrize(
    "fault",
    [
        None,
        "expired",
        "attempt",
        "request-uid",
        "duplicate",
        "action",
        "executor",
        "sealed",
        "starter-allowed",
        "starter-denied",
        "starter-substitution",
        "shared-account",
        "split-executor",
    ],
)
def test_start_requests_only_reach_existing_identity_checks(fault):
    now = datetime.now(UTC)
    nodes = {uid(): uid() for _ in range(2)}
    attempts = {node: uid() for node in nodes}
    request = dict(
        deployment_id=uid(),
        scope_id=uid(),
        cluster_uid=uid(),
        namespace_uid=uid(),
        nodes=nodes,
        attempts=attempts,
    )
    pin = uid()
    receipts = [
        dict(
            node_uid=node,
            boot_id=boot,
            preparation={"attempt_id": attempts[node]},
            service_account_uid=uid(),
            reporter_pod_uid=uid(),
            request={"action": "StartOriginalSession", "request_uid": pin},
            deployment_id=request["deployment_id"],
            scope_id=request["scope_id"],
            cluster_uid=request["cluster_uid"],
            workload_namespace_uid=request["namespace_uid"],
        )
        for node, boot in nodes.items()
    ]
    plan = dict(
        issued_at=(now - timedelta(minutes=1)).isoformat(),
        expires_at=(now + timedelta(minutes=1)).isoformat(),
        request_uid=pin,
        receipts=receipts,
        request=request,
        system_namespace="runtime",
        executor_subject="system:serviceaccount:work:executor",
        executor_uid=uid(),
    )
    role = "executor"
    if fault in {
        "starter-allowed",
        "starter-denied",
        "starter-substitution",
        "shared-account",
        "split-executor",
    }:
        plan["starter"] = {"subject": "system:serviceaccount:runtime:starter", "uid": uid()}
        if fault != "split-executor":
            role = "starter"
        if fault == "shared-account":
            plan["starter"]["uid"] = plan["executor_uid"]
    if fault == "expired":
        plan["expires_at"] = now.isoformat()
    if fault == "attempt":
        receipts[0]["preparation"]["attempt_id"] = attempts[receipts[1]["node_uid"]]
    if fault == "request-uid":
        receipts[0]["request"]["request_uid"] = uid()
    if fault == "duplicate":
        receipts[1] = copy.deepcopy(receipts[0])
    if fault == "action":
        receipts[0]["request"]["action"] = "Admit"

    def api(path, body=None):
        resource = name(request["deployment_id"])
        if body is None:
            assert path == "/api/v1/namespaces/runtime/configmaps/" + resource
            return {
                "kind": "ConfigMap",
                "metadata": {"uid": pin, "name": resource, "namespace": "runtime"},
                "immutable": fault == "sealed",
                "data": {"request.json": json.dumps(request)},
            }
        if path.endswith("/selfsubjectreviews"):
            if role == "starter" and fault != "starter-substitution":
                return {
                    "status": {
                        "userInfo": {
                            "uid": plan["starter"]["uid"],
                            "username": plan["starter"]["subject"],
                        }
                    }
                }
            return {
                "status": {
                    "userInfo": {
                        "uid": uid() if fault == "executor" else plan["executor_uid"],
                        "username": plan["executor_subject"],
                    }
                }
            }
        assert path.endswith("/selfsubjectaccessreviews")
        attrs = body["spec"]["resourceAttributes"]
        if role == "starter":
            assert attrs == {"namespace": "runtime", "verb": "create", "resource": "pods"}
            return {"spec": body["spec"], "status": {"allowed": fault == "starter-allowed"}}
        return {
            "spec": body["spec"],
            "status": {
                "allowed": attrs
                == {
                    "namespace": "runtime",
                    "resource": "configmaps",
                    "verb": "get",
                    "name": resource,
                }
            },
        }

    if fault in {"starter-allowed", "starter-denied", "split-executor"}:
        decision = decide(plan, api, now, role)
        assert decision["dispatched"] is False
        assert decision["access_verified"] is (fault != "starter-denied")
        assert decision["decision"]["system_pod_create"] is (fault == "starter-allowed")
    elif fault:
        with pytest.raises(ValueError):
            decide(plan, api, now, role)
    else:
        decision = decide(plan, api, now)
        assert decision["dispatched"] is False
        assert decision["decision"]["state"] == "BootstrapIdentityConflict"
        assert decision["attempts"] == attempts


@pytest.mark.parametrize("fault", ["", "wrong-account", "outside-admitted", "irrelevant-denial"])
def test_starter_uses_exact_node_templates_and_proves_denial(fault):
    from io import BytesIO
    from urllib.error import HTTPError

    from scripts.runtime_original_start_review import verify_pod_templates

    deployment = uid()
    receipts = [
        {"node": node, "service_account": "system:serviceaccount:system:" + node}
        for node in ("node-a", "node-b")
    ]

    def api(path, body=None):
        if body is None:
            target = path.split("/")[-1]
            node = receipts[len(checked)]["node"]
            return {
                "metadata": {"namespace": "system", "name": target},
                "template": {
                    "metadata": {"labels": {"gpu-platform.dev/original-start": deployment}},
                    "spec": {
                        "nodeName": node,
                        "serviceAccountName": "elsewhere" if fault == "wrong-account" else node,
                    },
                },
            }
        assert path == "/api/v1/namespaces/system/pods?dryRun=All"
        if body["metadata"]["name"].endswith("-other"):
            if fault != "outside-admitted":
                message = "Session request outside approved Pod template"
                if fault == "irrelevant-denial":
                    message = "another reason"
                checked.append(body["spec"]["nodeName"])
                raw = json.dumps({"message": message}).encode()
                raise HTTPError(path, 403, "Forbidden", {}, BytesIO(raw))
        return body

    checked = []
    if fault:
        with pytest.raises(ValueError):
            verify_pod_templates(api, "system", deployment, receipts)
    else:
        assert len(set(verify_pod_templates(api, "system", deployment, receipts))) == 2
        assert checked == ["node-a", "node-b"]
