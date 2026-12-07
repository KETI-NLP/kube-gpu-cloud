import json
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from scripts.runtime_node_identity import read_reports


@pytest.fixture
def identity_case():
    now = datetime.now(UTC)
    deployment, scope = str(uuid4()), str(uuid4())
    ns, release, node, job_name = "runtime", "acceptance", "spark", "identity-job"
    image = "test/image@sha256:" + "a" * 64
    receipt = dict(
        profile="gpu-platform-node-identity/v1",
        deployment_id=deployment,
        scope_id=scope,
        cluster_uid="cluster",
        workload_namespace_uid="scope-ns",
        node=node,
        node_uid="node",
        boot_id="boot",
        architecture="arm64",
        reporter_pod_uid="pod",
        service_account="system:serviceaccount:runtime:identity-job",
        service_account_uid="account",
    )
    placement = dict(
        deployment_id=deployment,
        runtime=dict(
            scope_id=scope,
            cluster_uid="cluster",
            namespace={"name": "work", "uid": "scope-ns"},
            issued_at=(now - timedelta(minutes=2)).isoformat(),
            expires_at=(now + timedelta(minutes=30)).isoformat(),
            nodes=[{"uid": "node", "name": node, "architecture": "arm64"}],
        ),
    )
    query = "?labelSelector=gpu-platform.dev%2Fidentity-deployment%3D" + deployment
    job = {
        "metadata": {
            "name": job_name,
            "uid": "job",
            "annotations": {
                "meta.helm.sh/release-name": release,
                "meta.helm.sh/release-namespace": ns,
            },
        },
        "spec": {"template": {"spec": {"nodeSelector": {"kubernetes.io/hostname": node}}}},
        "status": {"conditions": [{"type": "Complete", "status": "True"}]},
    }
    end = {"exitCode": 0, "finishedAt": now.isoformat(), "message": json.dumps(receipt)}
    owner = {"controller": True, "kind": "Job", "uid": "job", "name": job_name}
    pod = {
        "metadata": {"uid": "pod", "ownerReferences": [owner]},
        "spec": {
            "nodeName": node,
            "serviceAccountName": job_name,
            "containers": [{"image": image}],
        },
        "status": {
            "phase": "Succeeded",
            "containerStatuses": [
                {"name": "report", "restartCount": 0, "state": {"terminated": end}}
            ],
        },
    }
    objects = {
        "/apis/batch/v1/namespaces/runtime/jobs" + query: {"items": [job]},
        "/api/v1/namespaces/runtime/pods" + query: {"items": [pod]},
        "/api/v1/namespaces/kube-system": {"metadata": {"uid": "cluster"}},
        "/api/v1/namespaces/work": {
            "metadata": {
                "uid": "scope-ns",
                "annotations": {"gpu-platform.dev/serving-scope": scope},
            }
        },
        "/api/v1/namespaces/runtime/serviceaccounts/identity-job": {"metadata": {"uid": "account"}},
        "/api/v1/nodes/spark": {
            "metadata": {"uid": "node"},
            "spec": {},
            "status": {
                "nodeInfo": {"bootID": "boot", "architecture": "arm64"},
                "conditions": [{"type": "Ready", "status": "True"}],
            },
        },
    }
    return (
        (lambda: read_reports(objects.__getitem__, placement, ns, release, image, now=now)),
        receipt,
        end,
        owner,
        objects,
    )


@pytest.mark.parametrize(
    "fault", ["none", "boot", "pod", "account", "owner", "scope", "expired", "missing", "failed"]
)
def test_read_identity_reports(identity_case, fault):
    verify, receipt, end, owner, objects = identity_case
    if fault == "none":
        assert verify() == {"spark": receipt}
        return
    if fault in {"boot", "pod", "account", "scope"}:
        receipt[
            {
                "boot": "boot_id",
                "pod": "reporter_pod_uid",
                "account": "service_account_uid",
                "scope": "scope_id",
            }[fault]
        ] = "replaced"
        end["message"] = json.dumps(receipt)
    if fault == "owner":
        owner["uid"] = "replaced"
    if fault == "expired":
        end["finishedAt"] = (datetime.now(UTC) - timedelta(minutes=11)).isoformat()
    if fault == "missing":
        next(value for key, value in objects.items() if "/pods?" in key)["items"].clear()
    if fault == "failed":
        end["exitCode"] = 1
    with pytest.raises(ValueError):
        verify()


@pytest.mark.parametrize(
    "fault", [None, "no-gpu", "class-changed", "report-for-other-handler", "expired-plan"]
)
def test_verify_preparation(identity_case, fault):
    _, receipt, end, _, objects = identity_case
    now = datetime.now(UTC)
    started = (now - timedelta(minutes=2)).isoformat()
    expires = (now + timedelta(minutes=4)).isoformat()
    if fault == "expired-plan":
        expires = now.isoformat()
    runtime = {
        "issued_at": started,
        "expires_at": expires,
        "scope_id": receipt["scope_id"],
        "cluster_uid": "cluster",
        "namespace": {"name": "work", "uid": "scope-ns"},
        "gpu_resource": "nvidia.com/gpu",
        "runtime_class": {"object": {"name": "gpu", "uid": "rc"}, "handler": "gpu-h"},
        "nodes": [{"name": "spark", "uid": "node", "architecture": "arm64"}],
    }
    receipt["preparation"] = {
        "issued_at": started,
        "expires_at": expires,
        "runtime_class_uid": "rc",
        "handler": "gpu-h",
        "system_pod_create": False,
        "allocatable_gpus": 1,
    }
    if fault == "report-for-other-handler":
        receipt["preparation"]["handler"] = "other"
    end["message"] = json.dumps(receipt)
    objects["/api/v1/nodes/spark"]["status"]["allocatable"] = {
        "nvidia.com/gpu": "0" if fault == "no-gpu" else "1"
    }
    objects["/apis/node.k8s.io/v1/runtimeclasses/gpu"] = {
        "metadata": {"name": "gpu", "uid": "other" if fault == "class-changed" else "rc"},
        "handler": "gpu-h",
    }
    args = (
        objects.__getitem__,
        {"deployment_id": receipt["deployment_id"], "runtime": runtime},
        "runtime",
        "acceptance",
        "test/image@sha256:" + "a" * 64,
    )
    if fault:
        with pytest.raises(ValueError):
            read_reports(*args, preparation=True, now=now)
    else:
        assert read_reports(*args, preparation=True, now=now) == {"spark": receipt}
        runtime["issued_at"] = started.replace("+00:00", "Z")
        runtime["expires_at"] = expires.replace("+00:00", "Z")
        pins = {"spark": {"name": "identity-job", "uid": "account"}}
        assert read_reports(*args, preparation=True, preparation_accounts=pins, now=now) == {
            "spark": receipt
        }
        pins["spark"]["uid"] = "replaced"
        with pytest.raises(ValueError, match="node account replaced"):
            read_reports(*args, preparation=True, preparation_accounts=pins, now=now)


@pytest.mark.parametrize(
    "fault", [None, "old", "future", "before-original", "same-pod", "scope", "source"]
)
@pytest.mark.parametrize("original_request", [True, False])
def test_identity_refresh_requires_current_matching_node_and_original(fault, original_request):
    from scripts.runtime_node_identity import NodeReauthentication, reauthenticated

    now = datetime.now(UTC)
    original_end = now - timedelta(minutes=14)
    fresh_end = now - timedelta(minutes=1)
    receipt = {
        "reporter_pod_uid": "first",
        "scope_id": "approved",
        "start_input": {"request_uid": "request"},
    }
    fresh = {**receipt, "reporter_pod_uid": "second"}
    if original_request:
        receipt.pop("start_input")
        receipt["request"] = {"action": "StartOriginalSession", "request_uid": "request"}
    reviewed = dict(receipt)
    if fault == "old":
        fresh_end = now - timedelta(minutes=10, microseconds=1)
    elif fault == "future":
        fresh_end = now + timedelta(seconds=1)
    elif fault == "before-original":
        original_end = now
    elif fault == "same-pod":
        fresh["reporter_pod_uid"] = "first"
    elif fault == "scope":
        fresh["scope_id"] = "different"
    elif fault == "source":
        if original_request:
            reviewed["reporter_pod_uid"] = "other"
        else:
            fresh["start_input"] = {"request_uid": "other"}
    witness = NodeReauthentication(fresh, fresh_end, reviewed)
    assert reauthenticated(receipt, witness, original_end, now) is (fault is None)
