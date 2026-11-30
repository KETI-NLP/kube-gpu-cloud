"""Read completed node identity Jobs for one published placement via the Kubernetes API."""

import argparse
import json
import re
import subprocess
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import UUID


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_reports(get, placement, namespace, release, image, *, now=None, preparation=False):
    now = now or datetime.now(UTC)
    deployment = str(UUID(placement["deployment_id"]))
    runtime = placement["runtime"]
    require(
        datetime.fromisoformat(runtime["issued_at"])
        <= now
        < datetime.fromisoformat(runtime["expires_at"]),
        "placement expired",
    )
    for name in (namespace, release, runtime["namespace"]["name"]):
        require(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", name), "invalid object name")
    require(re.fullmatch(r"[^\s@]+@sha256:[a-f0-9]{64}", image), "image digest required")
    prefix = "/api/v1/namespaces/" + namespace
    query = "?labelSelector=gpu-platform.dev%2Fidentity-deployment%3D" + deployment
    jobs = get("/apis/batch/v1/namespaces/" + namespace + "/jobs" + query)["items"]
    pods = get(prefix + "/pods" + query)["items"]
    nodes = {n["name"]: n for n in runtime["nodes"]}
    require(
        len(jobs) == len(pods) == len(nodes) == len(runtime["nodes"]) > 0,
        "incomplete node identity set",
    )
    cluster = get("/api/v1/namespaces/kube-system")["metadata"]
    workload = get("/api/v1/namespaces/" + runtime["namespace"]["name"])["metadata"]
    require(
        cluster["uid"] == runtime["cluster_uid"]
        and workload["uid"] == runtime["namespace"]["uid"]
        and workload["annotations"]["gpu-platform.dev/serving-scope"] == runtime["scope_id"]
        and not workload.get("deletionTimestamp"),
        "scope changed",
    )
    if preparation:
        selected = runtime["runtime_class"]
        ref = selected["object"]
        require(
            runtime["gpu_resource"] == "nvidia.com/gpu"
            and re.fullmatch(r"[a-z0-9]([-a-z0-9.]*[a-z0-9])?", ref["name"]),
            "runtime selection",
        )
        row = get("/apis/node.k8s.io/v1/runtimeclasses/" + ref["name"])
        require(
            row["metadata"]["name"] == ref["name"]
            and row["metadata"]["uid"] == ref["uid"]
            and not row["metadata"].get("deletionTimestamp")
            and row["handler"] == selected["handler"],
            "runtime class changed",
        )
    reports = {}
    for job in jobs:
        meta = job["metadata"]
        require(
            meta["annotations"].get("meta.helm.sh/release-name") == release
            and meta["annotations"].get("meta.helm.sh/release-namespace") == namespace
            and not meta.get("deletionTimestamp")
            and any(
                c["type"] == "Complete" and c["status"] == "True"
                for c in job["status"].get("conditions", [])
            ),
            "report Job incomplete or from another release",
        )
        children = [
            p
            for p in pods
            if any(
                owner.get("controller") is True
                and owner["kind"] == "Job"
                and owner["uid"] == meta["uid"]
                and owner["name"] == meta["name"]
                for owner in p["metadata"].get("ownerReferences", [])
            )
        ]
        require(len(children) == 1, "expected one Pod for Job")
        pod = children[0]
        spec = pod["spec"]
        node = spec["nodeName"]
        require(
            node in nodes
            and node not in reports
            and not pod["metadata"].get("deletionTimestamp")
            and job["spec"]["template"]["spec"]["nodeSelector"]["kubernetes.io/hostname"] == node
            and spec["serviceAccountName"] == meta["name"]
            and spec["containers"][0]["image"] == image
            and pod["status"]["phase"] == "Succeeded",
            "unexpected report Pod",
        )
        (status,) = pod["status"]["containerStatuses"]
        end = status["state"]["terminated"]
        require(
            status["name"] == "report"
            and end["exitCode"] == 0
            and status["restartCount"] == 0
            and timedelta(0)
            <= now - datetime.fromisoformat(end["finishedAt"])
            <= timedelta(minutes=10),
            "report expired or unsuccessful",
        )
        receipt = json.loads(end["message"])
        account = get(prefix + "/serviceaccounts/" + meta["name"])["metadata"]
        live = get("/api/v1/nodes/" + node)
        expected = {
            "profile": "gpu-platform-node-identity/v1",
            "deployment_id": deployment,
            "scope_id": runtime["scope_id"],
            "cluster_uid": cluster["uid"],
            "workload_namespace_uid": workload["uid"],
            "node": node,
            "node_uid": nodes[node]["uid"],
            "architecture": nodes[node]["architecture"],
            "boot_id": live["status"]["nodeInfo"]["bootID"],
            "reporter_pod_uid": pod["metadata"]["uid"],
            "service_account_uid": account["uid"],
            "service_account": "system:serviceaccount:" + namespace + ":" + meta["name"],
        }
        if preparation:
            capacity = int(live["status"]["allocatable"].get("nvidia.com/gpu", "0"))
            require(capacity > 0, "GPU allocatable")
            expected["preparation"] = {
                "runtime_class_uid": selected["object"]["uid"],
                "handler": selected["handler"],
                "allocatable_gpus": capacity,
                "issued_at": runtime["issued_at"],
                "expires_at": runtime["expires_at"],
                "system_pod_create": False,
            }
        require(
            receipt == expected
            and not account.get("deletionTimestamp")
            and not live["metadata"].get("deletionTimestamp")
            and live["metadata"]["uid"] == receipt["node_uid"]
            and live["status"]["nodeInfo"]["architecture"] == receipt["architecture"]
            and not live["spec"].get("unschedulable")
            and [c["status"] for c in live["status"]["conditions"] if c["type"] == "Ready"]
            == ["True"],
            "identity changed since report",
        )
        reports[node] = receipt
    return reports


def verify_node_preparation(
    get, placement, namespace, release, image, request_uid, executor_uid, executor_access
):
    from scripts.runtime_s1_publication import name, read_request, request

    prepared = read_reports(get, placement, namespace, release, image, preparation=True)
    require(len(prepared) == 2, "two node reports required")
    accounts = {r["service_account_uid"] for r in prepared.values()}
    require(len(accounts) == 2 and executor_uid not in accounts, "preparation account reused")
    expected = request(placement, {r["node_uid"]: r["boot_id"] for r in prepared.values()})
    obj = read_request(get, namespace, request_uid, expected)
    require(
        set(obj["data"]) == {"request.json"} and not obj.get("immutable"), "request already sealed"
    )
    access = executor_access(s1_name=name(placement["deployment_id"]))
    require(
        set(access) == {namespace} and access[namespace]["uid"] == executor_uid,
        "executor identity changed",
    )
    require(
        datetime.now(UTC) < datetime.fromisoformat(placement["runtime"]["expires_at"]),
        "placement expired",
    )
    return {
        "state": "NodePreparationVerified",
        "nodes": prepared,
        "executor": access,
        "request_uid": request_uid,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("kubeconfig", "placement", "namespace", "release", "image"):
        parser.add_argument("--" + key, required=True)
    parser.add_argument("--preparation", action="store_true")
    args = parser.parse_args()

    def get(path):
        return json.loads(
            subprocess.check_output(
                [
                    "kubectl",
                    "--kubeconfig",
                    args.kubeconfig,
                    "--request-timeout=10s",
                    "get",
                    "--raw",
                    path,
                ],
                timeout=15,
            )
        )

    placement = json.loads(Path(args.placement).read_bytes())["profile"]
    print(
        json.dumps(
            read_reports(
                get,
                placement,
                args.namespace,
                args.release,
                args.image,
                preparation=args.preparation,
            ),
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
