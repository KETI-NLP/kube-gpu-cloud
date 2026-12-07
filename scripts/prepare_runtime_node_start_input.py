"""Pin the two completed controller review Pods for a runtime-node-identity delivery release."""

import argparse
import json
import re
import subprocess
from datetime import UTC, datetime
from pathlib import Path


def require(ok, message):
    if not ok:
        raise ValueError(message)


def prepare(values, system, get, clock, *, review_job=None):
    work = values["workloadNamespace"]
    scope = get(None, "namespace", work)["metadata"]
    require(
        scope["uid"] == values["workloadNamespaceUID"]
        and not scope.get("deletionTimestamp")
        and scope.get("annotations", {}).get("gpu-platform.dev/serving-scope") == values["scopeID"],
        "workload namespace identity changed",
    )
    require(
        datetime.fromisoformat(values["preparation"]["issuedAt"])
        <= clock()
        < datetime.fromisoformat(values["preparation"]["expiresAt"]),
        "placement expired",
    )
    request = get(system, "configmap", "gp-s1-" + values["deploymentID"])
    if request["metadata"]["uid"] != values["originalStart"]["requestUID"]:
        require(
            request.get("immutable") is True and "result.json" in request["data"],
            "unsealed predecessor",
        )
        request = get(
            system, "configmap", "gp-s1-" + values["deploymentID"] + "." + values["scopeID"]
        )
    require(
        request["metadata"]["uid"] == values["originalStart"]["requestUID"]
        and not request["metadata"].get("deletionTimestamp")
        and set(request["data"]) == {"request.json"}
        and not request.get("immutable"),
        "original S1 request is no longer pending",
    )
    expected = json.loads(request["data"]["request.json"])
    require(
        expected
        == {
            "deployment_id": values["deploymentID"],
            "scope_id": values["scopeID"],
            "namespace_uid": scope["uid"],
            "cluster_uid": values["clusterUID"],
            "attempts": values["s1Attempts"],
            "nodes": {v["uid"]: v["bootID"] for v in values["nodes"].values()},
        },
        "original placement changed",
    )
    pins = {}
    plan_ref = None
    plan_raw = None
    selector = "gpu-platform.dev/start-review"
    if review_job is not None:
        require(re.fullmatch(r"gp-start-review-[0-9a-f]{16}", review_job), "invalid review Job")
        selector += "=" + review_job
    for role, ns in (("starter", system), ("executor", work)):
        pods = get(ns, "pods", "-l", selector)["items"]
        matches = []
        for pod in pods:
            for status in pod.get("status", {}).get("containerStatuses", []):
                end = status.get("state", {}).get("terminated", {})
                if status["name"] != "review" or end.get("exitCode") != 0:
                    continue
                try:
                    report = json.loads(end.get("message", ""))
                except ValueError:
                    continue
                if (
                    isinstance(report, dict)
                    and report.get("request_uid") == request["metadata"]["uid"]
                    and report.get("role") == role
                ):
                    matches.append((pod, report))
        require(len(matches) == 1, "expected one completed " + role + " review for this request")
        pod, report = matches[0]
        require(
            pod["status"]["phase"] == "Succeeded"
            and not pod["metadata"].get("deletionTimestamp")
            and report["access_verified"] is True
            and report["dispatched"] is False
            and report["attempts"] == expected["attempts"]
            and report["deployment_id"] == expected["deployment_id"],
            "incomplete controller review",
        )
        (owner,) = [item for item in pod["metadata"]["ownerReferences"] if item.get("controller")]
        require(owner["kind"] == "Job", "unexpected review owner")
        require(review_job is None or owner["name"] == review_job, "unexpected review Job")
        job = get(ns, "job", owner["name"])
        require(
            job["metadata"]["uid"] == owner["uid"] and not job["metadata"].get("deletionTimestamp"),
            "review Job replaced",
        )
        (volume,) = [v for v in pod["spec"]["volumes"] if v["name"] == "plan"]
        require(
            review_job is None or volume["configMap"]["name"] == review_job,
            "unexpected review plan",
        )
        record = get(ns, "configmap", volume["configMap"]["name"])
        for obj in (job, record):
            annotations = obj["metadata"]["annotations"]
            require(
                annotations["meta.helm.sh/release-name"] == "gp-runtime-controller"
                and annotations["meta.helm.sh/release-namespace"] == system,
                "unexpected Helm owner",
            )
        raw = record["data"]["plan.json"]
        plan = json.loads(raw)
        require(
            record.get("immutable") is True
            and not record["metadata"].get("deletionTimestamp")
            and plan["request"] == expected
            and plan["request_uid"] == request["metadata"]["uid"],
            "review input changed",
        )
        require(
            datetime.fromisoformat(plan["issued_at"])
            <= clock()
            < datetime.fromisoformat(plan["expires_at"]),
            "controller review expired",
        )
        if role == "starter":
            plan_raw = raw
            plan_ref = {key: record["metadata"][key] for key in ("name", "uid")}
        else:
            require(
                plan_ref["name"] == record["metadata"]["name"] and raw == plan_raw,
                "reviews used different inputs",
            )
        pins[role] = {key: pod["metadata"][key] for key in ("name", "uid")}
    return dict(values, startDelivery={"plan": plan_ref, "reviewers": pins})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kubeconfig", type=Path, required=True)
    parser.add_argument("--namespace", required=True)
    parser.add_argument("--values", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--review-job", help="Wait for this Helm review generation in both namespaces"
    )
    args = parser.parse_args()

    def get(ns, kind, *target):
        cmd = ["kubectl", "--kubeconfig", str(args.kubeconfig), "--request-timeout=10s"]
        if ns:
            cmd.extend(["-n", ns])
        result = subprocess.run(
            [*cmd, "get", kind, *target, "-o", "json"], check=True, capture_output=True
        )
        return json.loads(result.stdout)

    try:
        source = json.loads(args.values.read_bytes())
        if args.review_job is not None:
            require(
                re.fullmatch(r"gp-start-review-[0-9a-f]{16}", args.review_job), "invalid review Job"
            )
            for ns in (args.namespace, source["workloadNamespace"]):
                subprocess.run(
                    [
                        "kubectl",
                        "--kubeconfig",
                        str(args.kubeconfig),
                        "-n",
                        ns,
                        "wait",
                        "--for=condition=complete",
                        "--timeout=90s",
                        "job/" + args.review_job,
                    ],
                    check=True,
                    capture_output=True,
                    timeout=100,
                )
        values = prepare(
            source, args.namespace, get, lambda: datetime.now(UTC), review_job=args.review_job
        )
    except subprocess.CalledProcessError as exc:
        parser.exit(1, exc.stderr.decode(errors="replace"))
    except ValueError as exc:
        parser.exit(1, str(exc) + "\n")
    with args.output.open("x") as output:
        json.dump(values, output)


if __name__ == "__main__":
    main()
