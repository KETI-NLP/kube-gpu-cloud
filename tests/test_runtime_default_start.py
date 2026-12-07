import hashlib
import json
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from scripts.runtime_default_start_template import build
from scripts.runtime_node_identity import read_node_start_requests


@pytest.mark.parametrize("attempt_scoped,resident", [(False, False), (True, False), (True, True)])
@pytest.mark.parametrize(
    "fault",
    [None, "expired", "different-pod", "changed-attempt", "scoped-runtime", "old-namespace"],
)
def test_read_starts_from_the_original_approved_default_runtime_pods(
    fault, attempt_scoped, resident
):
    now = datetime.now(UTC)
    deployment = str(uuid4())
    refs, reports, objects = {}, {}, {}
    expected = {}
    for node in ["spark", "workstation"]:
        name = "gp-start-" + deployment + "-" + hashlib.sha256(node.encode()).hexdigest()[:8]
        spec = dict(
            nodeName=node,
            serviceAccountName=node,
            restartPolicy="Never",
            automountServiceAccountToken=False,
            containers=[
                dict(
                    name="report",
                    command=["python3", "-I", "-B", "/app/report.py"],
                    env=[],
                    volumeMounts=[dict(name="app", mountPath="/app", readOnly=True)],
                )
            ],
            volumes=[],
        )
        attempt = str(uuid4())
        images = None
        if resident:
            ref = "registry.test/img@sha256:" + "2" * 64
            images = dict(
                image=ref,
                sandbox=ref,
                application=ref,
                stateClaim=name.replace("gp-start-", "gp-node-prep-"),
            )
        template = build(
            spec,
            deployment,
            attempt=attempt if attempt_scoped else None,
            image_preparation=images,
            retain_preparation=resident,
        )
        assert template is not spec and not spec["volumes"] and "runtimeClassName" not in template
        receiver = deepcopy(template)
        if fault == "scoped-runtime":
            receiver["runtimeClassName"] = "scoped"
        node_uid, pod_uid = str(uuid4()), str(uuid4())
        refs[node_uid] = pod_uid
        grant = dict(
            attempt_id=attempt,
            review_uid="review",
            request_uid="request",
            valid_until=(now if fault == "expired" else now + timedelta(minutes=1)).isoformat(),
        )
        report = dict(
            node_uid=node_uid,
            boot_id="boot",
            deployment_id=deployment,
            reporter_pod_uid="input",
            cluster_uid="cluster",
            scope_id="scope",
            workload_namespace_uid="new-namespace",
            service_account="system:serviceaccount:system:" + node,
            start_input=dict(grant, session_opened=False, state="StartInputVerified"),
        )
        reports[node] = report
        start = dict(
            action="StartOriginalSession",
            deployment_id=deployment,
            cluster_uid=report["cluster_uid"],
            scope_id=report["scope_id"],
            namespace_uid=report["workload_namespace_uid"],
            boot_id="boot",
            node_uid=node_uid,
            sender_pod_uid=pod_uid,
            **grant,
        )
        if resident:
            start["prepared_images_sha256"] = "3" * 64
        expected[node_uid] = start
        msg = dict(report, reporter_pod_uid=pod_uid, original_start_request=dict(start))
        if fault == "changed-attempt":
            msg["original_start_request"]["attempt_id"] = str(uuid4())
        if fault == "old-namespace":
            msg["original_start_request"]["namespace_uid"] = "retired-namespace"
        base = "/api/v1/namespaces/system"
        objects[base + "/podtemplates/" + name] = dict(metadata={}, template={"spec": template})
        if attempt_scoped:
            name = "gp-start-" + attempt
        objects[base + "/pods/" + name] = dict(
            metadata=dict(
                name=name,
                namespace="system",
                uid="replacement" if fault == "different-pod" else pod_uid,
                labels={"gpu-platform.dev/original-start": deployment},
            ),
            spec=receiver,
            status=dict(
                phase="Running" if resident else "Succeeded",
                containerStatuses=[
                    dict(
                        name="receipt" if resident else "report",
                        restartCount=0,
                        state={
                            "terminated": dict(
                                exitCode=0, finishedAt=now.isoformat(), message=json.dumps(msg)
                            )
                        },
                    )
                ],
            ),
        )
        if resident:
            assert {m["name"] for m in receiver["containers"][1]["volumeMounts"]} == {
                "app",
                "node-receipt",
            }
            objects[base + "/pods/" + name]["status"]["containerStatuses"].append(
                dict(name="report", restartCount=0, state={"running": {}})
            )
    if fault:
        with pytest.raises(ValueError):
            read_node_start_requests(objects.__getitem__, "system", reports, refs, lambda: now)
    else:
        assert (
            read_node_start_requests(objects.__getitem__, "system", reports, refs, lambda: now)
            == expected
        )


def test_native_preparation_uses_reviewed_node_image_and_private_volume():
    from scripts.runtime_start_dispatch import preparation_configured

    node, deployment = "node-a", str(uuid4())
    reporter = dict(
        nodeName=node,
        restartPolicy="Never",
        automountServiceAccountToken=False,
        containers=[
            dict(command=["python3", "-I", "-B", "/app/report.py"], env=[], volumeMounts=[])
        ],
        volumes=[],
    )
    ref = "registry.test/preparer@sha256:" + "1" * 64
    claim = "gp-node-prep-" + deployment + "-" + hashlib.sha256(node.encode()).hexdigest()[:8]
    images = dict(image=ref, application=ref, sandbox=ref, stateClaim=claim)
    assert not preparation_configured(build(reporter, deployment), deployment, node)
    spec = build(reporter, deployment, image_preparation=images)
    assert spec["containers"][0]["image"] == ref
    assert preparation_configured(spec, deployment, node)
    archive_claim = claim.replace("gp-node-prep-", "gp-node-archives-")
    external = build(
        reporter, deployment, image_preparation=images | {"archiveClaim": archive_claim}
    )
    assert {
        "name": "node-archives",
        "persistentVolumeClaim": {"claimName": archive_claim, "readOnly": True},
    } in external["volumes"]
    assert {
        "name": "node-archives",
        "mountPath": "/opt/gpu-platform/images",
        "readOnly": True,
    } in external["containers"][0]["volumeMounts"]
    with pytest.raises(ValueError):
        build(reporter, deployment, image_preparation=images | {"archiveClaim": "another-claim"})
    assert not preparation_configured(spec, deployment, "node-b")
    prepared = build(
        reporter,
        deployment,
        image_preparation=images | {"archiveClaim": archive_claim, "archiveSubPath": "verified"},
        preparation_budget={"seconds": 240, "millicpu": 500, "memoryMi": 384},
    )
    assert prepared["activeDeadlineSeconds"] == 240
    container = prepared["containers"][0]
    assert container["resources"]["limits"] == {"cpu": "500m", "memory": "384Mi"}
    assert next(m for m in container["volumeMounts"] if m["name"] == "node-archives") == {
        "name": "node-archives",
        "mountPath": "/opt/gpu-platform/images",
        "readOnly": True,
        "subPath": "verified",
    }
    with pytest.raises(ValueError):
        build(reporter, deployment, image_preparation=images | {"image": "registry.test:latest"})
    spec["volumes"][-1]["persistentVolumeClaim"]["claimName"] = "unrelated"
    assert not preparation_configured(spec, deployment, node)


@pytest.mark.parametrize("owner_state,restarts", [("terminated", 0), ("running", 1)])
def test_lost_preparation_owner_cannot_reuse_completed_witness(owner_state, restarts):
    from scripts.runtime_node_identity import preparation_result

    pod = {
        "spec": {
            "containers": [
                {"name": "report", "env": [{"name": "GP_RETAIN_PREPARATION", "value": "1"}]},
                {"name": "receipt", "env": [{"name": "GP_READ_NODE_RECEIPT", "value": "1"}]},
            ]
        },
        "status": {
            "phase": "Running",
            "containerStatuses": [
                {"name": "receipt", "restartCount": 0, "state": {"terminated": {"exitCode": 0}}},
                {"name": "report", "restartCount": restarts, "state": {owner_state: {}}},
            ],
        },
    }
    with pytest.raises(ValueError):
        preparation_result(pod)


def test_deadline_expired_resident_pod_cannot_return_a_successful_receipt():
    from scripts.runtime_node_identity import NodePreparationDeadlineExceeded, preparation_result

    pod = {
        "spec": {
            "containers": [
                {"name": "report", "env": [{"name": "GP_RETAIN_PREPARATION", "value": "1"}]},
                {"name": "receipt", "env": [{"name": "GP_READ_NODE_RECEIPT", "value": "1"}]},
            ]
        },
        "status": {
            "phase": "Failed",
            "reason": "DeadlineExceeded",
            "containerStatuses": [
                {"name": "report", "restartCount": 0, "state": {"terminated": {"exitCode": 137}}},
                {"name": "receipt", "restartCount": 0, "state": {"terminated": {"exitCode": 0}}},
            ],
        },
    }
    with pytest.raises(NodePreparationDeadlineExceeded):
        preparation_result(pod)
