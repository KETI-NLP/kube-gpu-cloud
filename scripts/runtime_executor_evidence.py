"""Verify the executor's Pod-bound self-review, without transferring its credential."""

import json
import re
from datetime import datetime, timedelta
from pathlib import Path
from uuid import UUID

from gpu_platform_evidence import digest

from scripts.runtime_operator_credentials import review_executor, review_identity
from scripts.runtime_original_start_review import projected_api
from scripts.runtime_s1_publication import check, read_request

PROFILE = "gpu-platform-executor-access/v1"
MAX_AGE = timedelta(minutes=10)


def record(api, request, request_uid, system, subject, uid):
    resource = read_request(api, system, request_uid, request)["metadata"]["name"]
    identity = review_identity(api, subject, uid)
    decision = review_executor(api, subject, uid, system, s1_name=resource)
    read_request(api, system, request_uid, request)
    return dict(
        profile=PROFILE,
        request_uid=request_uid,
        request_sha256=digest(request),
        identity=identity,
        decision=decision,
    )


def verified_access(api, post, ref, request, request_uid, system, account, workload, *, clock):
    pod_name, pod_uid = ref["name"], ref["uid"]
    check(re.fullmatch(r"gp-executor-check-[0-9a-f]{24}-[a-z0-9]{5}", pod_name))
    check(str(UUID(pod_uid)) == pod_uid)
    subject = f"system:serviceaccount:{workload}:{account['name']}"
    pod_path = f"/api/v1/namespaces/{workload}/pods/{pod_name}"
    account_path = f"/api/v1/namespaces/{workload}/serviceaccounts/{account['name']}"

    def current(obj, uid):
        check(obj["metadata"]["uid"] == uid and not obj["metadata"].get("deletionTimestamp"))

    resource = read_request(api, system, request_uid, request)["metadata"]["name"]
    current(api(account_path), account["uid"])
    pod = api(pod_path)
    current(pod, pod_uid)
    check(pod["metadata"]["name"] == pod_name and pod["metadata"]["namespace"] == workload)
    check(
        pod["spec"]["serviceAccountName"] == account["name"]
        and pod["status"]["phase"] == "Succeeded"
    )
    (owner,) = [r for r in pod["metadata"]["ownerReferences"] if r.get("controller")]
    job_name = pod_name.rsplit("-", 1)[0]
    check(owner["kind"] == "Job" and owner["name"] == job_name and owner["uid"] == ref["job_uid"])
    job = api(f"/apis/batch/v1/namespaces/{workload}/jobs/{job_name}")
    current(job, ref["job_uid"])
    check(job["metadata"]["annotations"]["meta.helm.sh/release-name"] == "gp-runtime-controller")
    check(job["metadata"]["annotations"]["meta.helm.sh/release-namespace"] == system)
    check(job["status"].get("succeeded") == 1 and not job["status"].get("failed"))
    (container,) = pod["spec"]["containers"]
    (status,) = pod["status"]["containerStatuses"]
    check(container["name"] == status["name"] == "review" and status["restartCount"] == 0)
    check(container["command"] == ["python", "-B", "-m", "scripts.runtime_executor_evidence"])
    end = status["state"]["terminated"]
    finished = datetime.fromisoformat(end["finishedAt"])
    check(end["exitCode"] == 0 and finished <= clock() < finished + MAX_AGE)
    evidence = json.loads(end["message"])
    check(
        evidence["profile"] == PROFILE
        and evidence["request_uid"] == request_uid
        and evidence["request_sha256"] == digest(request)
    )
    expected = dict(subject=subject, uid=account["uid"], s1_name=resource, system_pod_create=False)
    check(evidence["decision"] == expected)
    user = evidence["identity"]
    check(user["username"] == subject and user["uid"] == account["uid"])
    check(
        set(user["groups"])
        == {"system:authenticated", "system:serviceaccounts", "system:serviceaccounts:" + workload}
    )
    check(user["extra"]["authentication.kubernetes.io/pod-uid"] == [pod_uid])
    check(user["extra"]["authentication.kubernetes.io/pod-name"] == [pod_name])

    # Evaluate the recorded principal again. A grant or revocation after Pod exit
    # must take effect before this result is used by the controller.
    for verb, kind, expected_allow in (
        ("create", "pods", False),
        ("get", "configmaps", True),
        ("patch", "configmaps", False),
        ("update", "configmaps", False),
    ):
        attrs = dict(namespace=system, verb=verb, resource=kind)
        if kind == "configmaps":
            attrs["name"] = resource
        spec = dict(
            user=subject,
            uid=account["uid"],
            groups=user["groups"],
            extra=user["extra"],
            resourceAttributes=attrs,
        )
        decision = post(
            f"/apis/authorization.k8s.io/v1/namespaces/{system}/localsubjectaccessreviews",
            dict(
                apiVersion="authorization.k8s.io/v1",
                kind="LocalSubjectAccessReview",
                metadata=dict(namespace=system),
                spec=spec,
            ),
        )
        check(decision["spec"] == spec and not decision["status"].get("evaluationError"))
        check(
            decision["status"]["allowed"] is expected_allow
            and not (expected_allow and decision["status"].get("denied"))
        )
    current(api(account_path), account["uid"])
    current(api(pod_path), pod_uid)
    read_request(api, system, request_uid, request)
    check(finished <= clock() < finished + MAX_AGE)
    return {system: expected}


def main():
    plan = json.loads(Path("/review/plan.json").read_bytes())
    result = record(
        projected_api(),
        plan["request"],
        plan["request_uid"],
        plan["system_namespace"],
        plan["executor_subject"],
        plan["executor_uid"],
    )
    raw = json.dumps(result, separators=(",", ":")).encode()
    check(len(raw) < 4096)
    Path("/dev/termination-log").write_bytes(raw)


if __name__ == "__main__":
    main()
