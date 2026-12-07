import json
import runpy
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

read_input = runpy.run_path(
    str(Path(__file__).resolve().parents[1] / "deploy/runtime-node-identity/files/report.py")
)["read_start_input"]


@pytest.mark.parametrize(
    "fault",
    [
        None,
        "expired",
        "replaced",
        "inconsistent-plans",
        "wrong-account",
        "other-attempt",
        "dispatched",
    ],
)
def test_node_reads_exact_start_input_without_opening_a_session(fault):
    now = datetime.now(UTC)
    start = (now - timedelta(minutes=2)).isoformat()
    finish = (now - timedelta(minutes=1)).isoformat()
    expiry = (now + timedelta(minutes=2)).isoformat()
    actors = {
        r: {"subject": f"system:serviceaccount:{ns}:{r}", "uid": r}
        for r, ns in [("starter", "system"), ("executor", "work")]
    }
    attempts = {"node-a": "attempt-a", "node-b": "attempt-b"}
    reviews = {r: {"name": r, "uid": r + "-pod"} for r in actors}
    plan = dict(
        systemNamespace="system",
        workloadNamespace="work",
        systemNamespaceUID="sys",
        deploymentID="deploy",
        scopeID="scope",
        clusterUID="cluster",
        workloadNamespaceUID="work",
        nodes={n: {"uid": n, "bootID": "boot-" + n} for n in attempts},
        s1Attempts=attempts,
        preparation={"expiresAt": expiry},
        originalStart={
            "requestUID": "request",
            "accounts": {"a": {"name": "node-sa", "uid": "sa"}},
        },
        startDelivery={"plan": {"name": "record", "uid": "record-uid"}, "reviewers": reviews},
    )
    req = dict(
        deployment_id="deploy",
        scope_id="scope",
        cluster_uid="cluster",
        namespace_uid="work",
        nodes={n: "boot-" + n for n in attempts},
        attempts=attempts,
    )
    decision_request = {"action": "StartOriginalSession", "request_uid": "request"}
    receipt = {
        "boot_id": "boot-node-a",
        "node_uid": "node-a",
        "service_account_uid": "sa",
        "request": decision_request,
        "preparation": {"attempt_id": "attempt-a", "expires_at": expiry},
    }
    approval = dict(
        request=req,
        request_uid="request",
        system_namespace="system",
        system_namespace_uid="sys",
        issued_at=start,
        expires_at=expiry,
        starter=actors["starter"],
        executor_uid="executor",
        executor_subject=actors["executor"]["subject"],
        receipts=[receipt, {"node_uid": "node-b"}],
    )

    def crm(data, uid, sealed):
        return {"immutable": sealed, "metadata": {"uid": uid}, "data": data}

    objects = {
        "/api/v1/namespaces/system/configmaps/gp-s1-deploy": crm(
            {"request.json": json.dumps(req)}, "request", False
        ),
    }
    for role, ns in [("starter", "system"), ("executor", "work")]:
        root = "/api/v1/namespaces/" + ns
        record = json.dumps(approval)
        objects[root + "/configmaps/record"] = crm(
            {"plan.json": "{}" if ns == "work" and fault == "inconsistent-plans" else record},
            "record-uid",
            True,
        )
        msg = dict(
            role=role,
            access_verified=True,
            dispatched=fault == "dispatched",
            request_uid="request",
            deployment_id="deploy",
            attempts={} if fault == "other-attempt" else attempts,
            decision={
                **actors[role],
                "system_pod_create": role == "starter",
                "node_targets_verified": True,
            },
        )
        objects[root + "/pods/" + role] = {
            "metadata": {"uid": "other" if fault == "replaced" else role + "-pod", "namespace": ns},
            "spec": {
                "serviceAccountName": "other" if fault == "wrong-account" else role,
                "volumes": [{"name": "plan", "configMap": {"name": "record"}}],
            },
            "status": {
                "phase": "Succeeded",
                "containerStatuses": [
                    {
                        "name": "review",
                        "restartCount": 0,
                        "state": {
                            "terminated": {
                                "exitCode": 0,
                                "finishedAt": finish,
                                "message": json.dumps(msg),
                            }
                        },
                    }
                ],
            },
        }
    node = {
        "node": "a",
        "node_uid": "node-a",
        "boot_id": "boot-node-a",
        "service_account": "system:serviceaccount:system:node-sa",
        "service_account_uid": "sa",
    }
    if fault and fault != "expired":
        with pytest.raises(ValueError):
            read_input(plan, node, objects.__getitem__, lambda: now)
    else:
        result = read_input(
            plan,
            node,
            objects.__getitem__,
            lambda: datetime.fromisoformat(expiry) if fault else now,
        )
        assert result["state"] == ("StartInputExpired" if fault else "StartInputVerified")
        assert result["review_uid"] == "record-uid"
        assert result["session_opened"] is False and result["attempt_id"] == "attempt-a"


@pytest.mark.parametrize("issue", ["uid", "scope", "deleting", "expired"])
def test_input_preparation_checks_live_workload_before_reading_reviews(issue):
    from scripts.prepare_runtime_node_start_input import prepare

    now = datetime.now(UTC)
    values = {
        "workloadNamespace": "work",
        "workloadNamespaceUID": "work-uid",
        "scopeID": "scope",
        "preparation": {
            "issuedAt": (now - timedelta(minutes=2)).isoformat(),
            "expiresAt": (now if issue == "expired" else now + timedelta(minutes=2)).isoformat(),
        },
    }

    def get(namespace, kind, name):
        assert (namespace, kind, name) == (None, "namespace", "work")
        return {
            "metadata": {
                "uid": "replacement" if issue == "uid" else "work-uid",
                "deletionTimestamp": now.isoformat() if issue == "deleting" else None,
                "annotations": {
                    "gpu-platform.dev/serving-scope": "another" if issue == "scope" else "scope"
                },
            }
        }

    with pytest.raises(ValueError, match="placement expired|namespace identity changed"):
        prepare(values, "system", get, lambda: now)
