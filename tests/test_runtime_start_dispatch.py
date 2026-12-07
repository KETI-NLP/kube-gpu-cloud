import hashlib
import io
import json
from datetime import UTC, datetime, timedelta
from urllib.error import HTTPError

import pytest

from scripts import runtime_node_identity
from scripts import runtime_start_dispatch as start


@pytest.mark.parametrize("valid_seconds,success", [(500, True), (100, False)])
def test_observe_slow_preparation_at_original_uids(monkeypatch, valid_seconds, success):
    issued = datetime.now(UTC)
    elapsed = 0
    refs = {"a": "original-a", "b": "original-b"}
    reports = {node: {"node_uid": node} for node in refs}
    names = {node: "start-" + node for node in refs}
    plan = {"system_namespace": "system", "request": {"nodes": refs}}

    def sleep(seconds):
        nonlocal elapsed
        elapsed += seconds

    def get(path):
        node = path.rsplit("start-", 1)[1]
        ready = elapsed >= {"a": 213, "b": 374}[node]
        return {
            "metadata": {"uid": refs[node]},
            "status": {"phase": "Succeeded" if ready else "Running"},
        }

    verified = []

    def read(api, namespace, actual_reports, actual_refs, clock):
        assert actual_refs == refs and actual_reports == reports and namespace == "system"
        verified.append(elapsed)
        return {"a": "first", "b": "second"}

    monkeypatch.setattr(start.time, "monotonic", lambda: elapsed)
    monkeypatch.setattr(start.time, "sleep", sleep)
    monkeypatch.setattr(runtime_node_identity, "read_node_start_requests", read)
    result = start.observe_created(
        plan,
        refs,
        reports,
        get,
        lambda: issued + timedelta(seconds=elapsed),
        issued + timedelta(seconds=valid_seconds),
        names,
        510,
    )
    assert result["service_pods"] == refs
    assert result["state"] == (
        "NodeStartRequestsReceived" if success else "NodeStartObservationPending"
    )
    assert verified == ([374] if success else [])


@pytest.mark.parametrize(
    "fault",
    [
        None,
        "expired",
        "wrong-review",
        "lost-second-reply",
        "budget",
        "temporary-quota",
        "persistent-quota",
        "forbidden",
    ],
)
@pytest.mark.parametrize(
    "mode",
    [
        "scoped",
        "default",
        "default-with-runtime",
        "node-preparation-missing",
        "node-preparation",
        "second-unprepared",
    ],
)
def test_dispatch_only_creates_the_approved_pair(monkeypatch, fault, mode):
    now = datetime.now(UTC)
    end = (now + timedelta(minutes=5)).isoformat()
    request = {"deployment_id": "deployment", "nodes": {}, "attempts": {}}
    plan = dict(
        system_namespace="system",
        request=request,
        request_uid="request",
        receipts=[],
        expires_at=end,
    )
    delivery = {
        "review": {"name": "review", "uid": "review-uid"},
        "runtimeClass": {"name": "scoped", "uid": "class", "handler": "scoped"},
        "pods": {},
    }
    if mode.startswith("default"):
        delivery["bootstrapRuntime"] = "default"
    if mode in {"node-preparation-missing", "node-preparation", "second-unprepared"}:
        delivery["bootstrapRuntime"] = "node-preparation"
    templates, objects, writes = [], {}, []
    for node in ("a", "b"):
        req = dict(
            cluster_uid="cluster",
            scope_id="scope",
            deployment_id="deployment",
            node_uid=node,
            boot_id="boot" + node,
            service_account_uid="sa" + node,
        )
        receipt = dict(
            req, node=node, preparation={"handler": "scoped", "runtime_class_uid": "class"}
        )
        plan["receipts"].append(receipt)
        request["nodes"][node] = req["boot_id"]
        request["attempts"][node] = "attempt" + node
        delivery["pods"][node] = {"uid": "pod" + node, "name": node}
        templates.append(
            {
                "metadata": {"name": "run-" + node},
                "spec": {
                    "runtimeClassName": "scoped",
                    "activeDeadlineSeconds": 90,
                    "serviceAccountName": node,
                },
            }
        )
        if mode in {"default", "node-preparation", "second-unprepared"}:
            templates[-1]["spec"].pop("runtimeClassName")
            templates[-1]["spec"]["volumes"] = [
                {"name": "approved-start", "configMap": {"name": "gp-start-input-deployment"}}
            ]
        if mode == "node-preparation" or (mode == "second-unprepared" and node == "a"):
            spec = templates[-1]["spec"]
            spec["activeDeadlineSeconds"] = 240
            ref = "registry.test/installed@sha256:" + "1" * 64
            claim = "gp-node-prep-deployment-" + hashlib.sha256(node.encode()).hexdigest()[:8]
            spec["nodeName"] = node
            spec["volumes"].append(
                {"name": "node-preparation", "persistentVolumeClaim": {"claimName": claim}}
            )
            spec["containers"] = [
                {
                    "image": ref,
                    "env": [
                        {
                            "name": "GP_PREPARATION_IMAGES",
                            "value": json.dumps({"application": ref, "sandbox": ref}),
                        }
                    ],
                    "volumeMounts": [
                        {"name": "node-preparation", "mountPath": "/var/lib/node-preparation"}
                    ],
                }
            ]
        approved = {
            "state": "StartInputVerified",
            "session_opened": False,
            "review_uid": "review-uid",
            "request_uid": "request",
            "attempt_id": "attempt" + node,
            "valid_until": end,
        }
        if node == "b" and fault == "wrong-review":
            approved["review_uid"] = "previous"
        if node == "b" and fault == "expired":
            approved["valid_until"] = now.isoformat()
        if node == "b" and fault == "budget":
            templates[-1]["spec"]["activeDeadlineSeconds"] = 301
        report = dict(req, reporter_pod_uid="pod" + node, start_input=approved)
        container = {
            "name": "report",
            "restartCount": 0,
            "state": {"terminated": {"exitCode": 0, "message": json.dumps(report)}},
        }
        objects["/api/v1/namespaces/system/pods/" + node] = {
            "metadata": {"uid": "pod" + node},
            "spec": {"nodeName": node, "serviceAccountName": node},
            "status": {"phase": "Succeeded", "containerStatuses": [container]},
        }
        objects["/api/v1/nodes/" + node] = {"status": {"runtimeHandlers": [{"name": "other"}]}}
    objects["/api/v1/namespaces/system/configmaps/review"] = {
        "metadata": {"uid": "review-uid"},
        "immutable": True,
        "data": {"plan.json": json.dumps(plan)},
    }
    objects["/apis/node.k8s.io/v1/runtimeclasses/scoped"] = {
        "metadata": {"uid": "class"},
        "handler": "scoped",
    }
    monkeypatch.setattr(
        start,
        "decide",
        lambda *a: {"access_verified": True, "decision": {"node_targets_verified": True}},
    )
    monkeypatch.setattr(start, "verify_pod_templates", lambda *a, **kw: templates)
    monkeypatch.setattr(start, "verify_start_targets", lambda *a: None)
    monkeypatch.setattr(start, "read_request", lambda *a: {"data": {"request.json": "{}"}})

    for node in ("a", "b"):
        name = "gp-start-deployment-" + hashlib.sha256(node.encode()).hexdigest()[:8]
        objects["/api/v1/namespaces/system/pods/" + name] = {
            "metadata": {"uid": "uid-run-" + node},
            "status": {"phase": "Failed"},
        }

    delays = []
    monkeypatch.setattr(start.time, "sleep", delays.append)

    def api(path, body=None):
        if body is None:
            return objects[path]
        assert path == "/api/v1/namespaces/system/pods"
        writes.append(body["metadata"]["name"])
        if len(writes) == 2 and fault == "lost-second-reply":
            raise TimeoutError
        if writes[-1] == "run-b" and (
            fault in {"persistent-quota", "forbidden"}
            or (fault == "temporary-quota" and len(writes) == 2)
        ):
            status = dict(
                kind="Status",
                apiVersion="v1",
                status="Failure",
                code=403,
                reason="Forbidden",
                message="forbidden" if fault == "forbidden" else "exceeded quota: bounded",
            )
            raise HTTPError(path, 403, "Forbidden", {}, io.BytesIO(json.dumps(status).encode()))
        return {"metadata": {"name": writes[-1], "uid": "uid-" + writes[-1]}, "spec": body["spec"]}

    if mode in {"node-preparation-missing", "second-unprepared"}:
        assert start.dispatch(plan, delivery, api, lambda: now) == {
            "state": "NodePreparationNotConfigured",
            "nodes": ["b"] if mode == "second-unprepared" else ["a", "b"],
        }
        assert not writes
    elif fault == "budget" and mode == "node-preparation":
        assert start.dispatch(plan, delivery, api, lambda: now) == {
            "state": "DispatchStopped",
            "reason": "PreparationWindowTooShort",
            "required_seconds": 301,
            "remaining_seconds": 300,
            "created": [],
        }
        assert not writes
    elif fault in {"expired", "wrong-review", "budget"} or mode == "default-with-runtime":
        with pytest.raises(ValueError):
            start.dispatch(plan, delivery, api, lambda: now)
        assert not writes
    else:
        result = start.dispatch(plan, delivery, api, lambda: now)
        if fault in {"persistent-quota", "forbidden"}:
            assert writes == ["run-a"] + ["run-b"] * (3 if fault == "persistent-quota" else 1)
            assert delays == ([2, 2] if fault == "persistent-quota" else [])
            assert result == {
                "state": "DispatchRejected",
                "created": [{"name": "run-a", "uid": "uid-run-a"}],
                "rejected": "run-b",
                "reason": "ResourceQuotaExceeded" if fault == "persistent-quota" else "Forbidden",
            }
            return
        assert writes == (
            ["run-a", "run-b", "run-b"] if fault == "temporary-quota" else ["run-a", "run-b"]
        )
        assert delays == ([2] if fault == "temporary-quota" else [])
        if fault == "lost-second-reply":
            assert result["state"] == "DispatchUncertain" and result["uncertain"] == "run-b"
            assert len(result["created"]) == 1
        elif mode in {"default", "node-preparation"}:
            assert result == {
                "state": "NodeStartUnavailable",
                "node": "a",
                "service_pods": {"a": "uid-run-a", "b": "uid-run-b"},
            }
        else:
            assert result["state"] == "SandboxPodsCreated" and len(result["created"]) == 2
            assert result["handler_not_advertised"] == ["a", "b"]
