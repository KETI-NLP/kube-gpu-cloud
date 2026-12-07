from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from gpu_platform_evidence import digest

from scripts.runtime_executor_evidence import PROFILE
from scripts.runtime_host_input_records import verified_prepared_access
from scripts.runtime_s1_publication import name


@pytest.mark.parametrize(
    "fault",
    [
        None,
        "wrong-input",
        "wrong-request",
        "early-review",
        "expires-during-review",
        "old-self-review",
    ],
)
def test_only_current_post_preparation_self_review_can_be_consumed(fault):
    import json

    now = datetime(2026, 1, 1, tzinfo=UTC)
    request = {"deployment_id": str(uuid4())}
    request_uid, account_uid, job_uid, pod_uid = (str(uuid4()) for _ in range(4))
    resource = name(request["deployment_id"])
    job = "gp-executor-check-" + "0" * 24
    pod = job + "-abcde"
    subject = "system:serviceaccount:work:executor"
    sha = "a" * 64
    decision = dict(subject=subject, uid=account_uid, system_pod_create=False, s1_name=resource)
    identity = dict(
        username=subject,
        uid=account_uid,
        groups=["system:authenticated", "system:serviceaccounts", "system:serviceaccounts:work"],
        extra={
            "authentication.kubernetes.io/pod-name": [pod],
            "authentication.kubernetes.io/pod-uid": [pod_uid],
        },
    )
    evidence = dict(
        profile=PROFILE,
        request_uid=request_uid,
        request_sha256=digest(request),
        identity=identity,
        decision=decision,
    )
    annotations = {
        "gpu-platform.dev/request-uid": str(uuid4()) if fault == "wrong-request" else request_uid,
        "gpu-platform.dev/host-inputs-sha256": "b" * 64 if fault == "wrong-input" else sha,
        "gpu-platform.dev/approved-until": (now + timedelta(minutes=3)).isoformat(),
    }
    finish = now - timedelta(minutes=11 if fault == "old-self-review" else 1)
    objects = {
        f"/api/v1/namespaces/sys/configmaps/{resource}": dict(
            kind="ConfigMap",
            metadata=dict(uid=request_uid, namespace="sys", name=resource),
            data={"request.json": json.dumps(request)},
        ),
        "/api/v1/namespaces/work/serviceaccounts/executor": dict(metadata=dict(uid=account_uid)),
        f"/apis/batch/v1/namespaces/work/jobs/{job}": dict(
            metadata=dict(
                uid=job_uid,
                annotations={
                    "meta.helm.sh/release-name": "gp-runtime-controller",
                    "meta.helm.sh/release-namespace": "sys",
                },
            ),
            spec=dict(
                template=dict(
                    metadata=dict(annotations={} if fault == "early-review" else annotations)
                )
            ),
            status=dict(succeeded=1),
        ),
        f"/api/v1/namespaces/work/pods/{pod}": dict(
            metadata=dict(
                uid=pod_uid,
                name=pod,
                namespace="work",
                ownerReferences=[dict(kind="Job", name=job, uid=job_uid, controller=True)],
            ),
            spec=dict(
                serviceAccountName="executor",
                containers=[
                    dict(
                        name="review",
                        command=["python", "-B", "-m", "scripts.runtime_executor_evidence"],
                    )
                ],
            ),
            status=dict(
                phase="Succeeded",
                containerStatuses=[
                    dict(
                        name="review",
                        restartCount=0,
                        state=dict(
                            terminated=dict(
                                exitCode=0,
                                finishedAt=finish.isoformat(),
                                message=json.dumps(evidence),
                            )
                        ),
                    )
                ],
            ),
        ),
    }
    reviews = []

    def post(path, body):
        attrs = body["spec"]["resourceAttributes"]
        reviews.append(attrs["verb"])
        return dict(spec=body["spec"], status=dict(allowed=attrs["verb"] == "get"))

    def verify():
        return verified_prepared_access(
            objects.__getitem__,
            post,
            dict(name=pod, uid=pod_uid, job_uid=job_uid),
            request,
            request_uid,
            "sys",
            dict(name="executor", uid=account_uid),
            "work",
            prepared_sha=sha,
            clock=lambda: (
                now + timedelta(minutes=4 if fault == "expires-during-review" and reviews else 0)
            ),
        )

    if fault:
        with pytest.raises(ValueError):
            verify()
    else:
        assert verify() == {"sys": decision}
        assert reviews == ["create", "get", "patch", "update"]
