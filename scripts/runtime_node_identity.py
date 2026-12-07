"""Read completed node identity Jobs for one published placement via the Kubernetes API."""

import argparse
import hashlib
import json
import re
import subprocess
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import UUID

from scripts.runtime_gpu_inventory import inventory
from scripts.runtime_s1_publication import start_pod_name


def require(condition, message):
    if not condition:
        raise ValueError(message)


@dataclass(frozen=True)
class NodeReauthentication:
    report: dict
    finished_at: datetime
    approved_original: dict | None = None


def reauthenticated(receipt, witness, finished, now):
    """Match a historical receipt to a newly authenticated report for the same node and attempt."""
    current, observed = witness.report, witness.finished_at
    if not (finished <= observed <= now and now - observed <= timedelta(minutes=10)):
        return False
    if receipt.get("reporter_pod_uid") == current["reporter_pod_uid"]:
        return False
    expected = dict(current, reporter_pod_uid=receipt["reporter_pod_uid"])
    if "request" in receipt:
        if receipt != witness.approved_original:
            return False
        approved = expected.pop("start_input")
        expected["request"] = {
            "action": "StartOriginalSession",
            "request_uid": approved["request_uid"],
        }
    return receipt == expected


def read_reports(
    get,
    placement,
    namespace,
    release,
    image,
    *,
    now=None,
    preparation=False,
    attempts=None,
    preparation_accounts=None,
    start_accounts=None,
    request_uid=None,
    input_valid_until=None,
    review_uid=None,
    refresh_pods=None,
    witnesses=None,
):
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
    if preparation_accounts is not None:
        require(
            preparation
            and start_accounts is None
            and set(preparation_accounts) == {n["name"] for n in runtime["nodes"]}
            and len({v["uid"] for v in preparation_accounts.values()}) == len(runtime["nodes"]),
            "invalid retained node accounts",
        )
    pinned_accounts = start_accounts if start_accounts is not None else preparation_accounts
    label = "identity-deployment"
    if start_accounts is not None:
        require(
            preparation and attempts and str(UUID(request_uid)) == request_uid,
            "invalid start request",
        )
        require(
            set(start_accounts) == {n["name"] for n in runtime["nodes"]}
            and set(attempts) == {n["uid"] for n in runtime["nodes"]}
            and len(set(attempts.values()))
            == len({a["uid"] for a in start_accounts.values()})
            == 2,
            "expected two distinct node accounts and attempts",
        )
        label = "original-start"
    if input_valid_until is not None:
        require(
            start_accounts is not None
            and str(UUID(review_uid)) == review_uid
            and now < input_valid_until <= datetime.fromisoformat(runtime["expires_at"]),
            "approved start input expired or does not match placement",
        )
        label = "start-input"
    if refresh_pods is not None:
        require(label == "start-input" and witnesses is None, "invalid identity refresh mode")
        label = "start-input-refresh"
    query = "?labelSelector=gpu-platform.dev%2F" + label + "%3D" + deployment
    jobs = get("/apis/batch/v1/namespaces/" + namespace + "/jobs" + query)["items"]
    pods = get(prefix + "/pods" + query)["items"]
    nodes = {n["name"]: n for n in runtime["nodes"]}
    if label == "original-start":
        # The bounded starter creates one standalone sandbox per node with this label.
        # Its Pod is never a preparation Job's child or a source of preparation evidence.
        sandbox_names = {
            f"gp-start-{deployment}-{hashlib.sha256(node.encode()).hexdigest()[:8]}"
            for node in nodes
        }
        pods = [
            pod
            for pod in pods
            if pod["metadata"].get("ownerReferences")
            or (
                pod["metadata"].get("name") not in sandbox_names
                and not re.fullmatch(
                    r"gp-start-[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}",
                    pod["metadata"].get("name", ""),
                )
            )
        ]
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
        require(node in nodes, "unexpected report node")
        account_name = meta["name"] if pinned_accounts is None else pinned_accounts[node]["name"]
        require(
            node in nodes
            and node not in reports
            and not pod["metadata"].get("deletionTimestamp")
            and job["spec"]["template"]["spec"]["nodeSelector"]["kubernetes.io/hostname"] == node
            and spec["serviceAccountName"] == account_name
            and spec["containers"][0]["image"] == image
            and pod["status"]["phase"] == "Succeeded",
            "unexpected report Pod",
        )
        (status,) = pod["status"]["containerStatuses"]
        end = status["state"]["terminated"]
        receipt = json.loads(end["message"])
        finished = datetime.fromisoformat(end["finishedAt"])
        if refresh_pods is not None:
            require(
                refresh_pods[node] == {"job_uid": meta["uid"], "pod_uid": pod["metadata"]["uid"]},
                "identity refresh owner changed",
            )
        require(
            status["name"] == "report"
            and end["exitCode"] == 0
            and status["restartCount"] == 0
            and (
                timedelta(0) <= now - finished <= timedelta(minutes=10)
                if witnesses is None
                else reauthenticated(receipt, witnesses[node], finished, now)
            ),
            "report expired or unsuccessful",
        )
        account = get(prefix + "/serviceaccounts/" + account_name)["metadata"]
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
            "service_account": "system:serviceaccount:" + namespace + ":" + account_name,
        }
        if pinned_accounts is not None:
            require(account["uid"] == pinned_accounts[node]["uid"], "node account replaced")
        if input_valid_until is not None:
            expected["start_input"] = {
                "state": "StartInputVerified",
                "review_uid": review_uid,
                "request_uid": request_uid,
                "attempt_id": attempts[expected["node_uid"]],
                "valid_until": input_valid_until.isoformat(),
                "session_opened": False,
            }
        elif start_accounts is not None:
            expected["request"] = {"action": "StartOriginalSession", "request_uid": request_uid}
        if preparation:
            dra = bool((runtime.get("scope_resource_budget") or {}).get("claim_template"))
            pin = receipt.get("preparation", {}).get("dra_inventory")
            gpu = inventory(get, live, dra, pin)
            expected["preparation"] = {
                "runtime_class_uid": selected["object"]["uid"],
                "handler": selected["handler"],
                **gpu,
                "issued_at": runtime["issued_at"],
                "expires_at": runtime["expires_at"],
                "system_pod_create": False,
            }
            for field in ("issued_at", "expires_at"):
                stamp = receipt.get("preparation", {}).get(field)
                require(
                    isinstance(stamp, str)
                    and datetime.fromisoformat(stamp) == datetime.fromisoformat(runtime[field]),
                    "report preparation interval changed",
                )
                expected["preparation"][field] = stamp
            if attempts is not None:
                expected["preparation"]["attempt_id"] = attempts[expected["node_uid"]]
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
        reports[node] = (
            NodeReauthentication(receipt, finished) if refresh_pods is not None else receipt
        )
    return reports


def verify_node_preparation(
    get,
    placement,
    namespace,
    release,
    image,
    request_uid,
    executor_uid,
    executor_access,
    *,
    attempts=None,
    preparation_accounts=None,
    start_accounts=None,
    allow_s1_replay=False,
    witnesses=None,
):
    from scripts.runtime_s1_publication import read_request, request, status

    prepared = read_reports(
        get,
        placement,
        namespace,
        release,
        image,
        preparation=True,
        attempts=attempts,
        preparation_accounts=preparation_accounts,
        start_accounts=start_accounts,
        request_uid=request_uid,
        witnesses=witnesses,
    )
    require(len(prepared) == 2, "two node reports required")
    accounts = {r["service_account_uid"] for r in prepared.values()}
    require(len(accounts) == 2 and executor_uid not in accounts, "preparation account reused")
    publication = status(
        get,
        namespace,
        request_uid,
        placement,
        {r["node_uid"]: r["boot_id"] for r in prepared.values()},
        attempts,
    )
    require(
        publication["state"] == "PendingOriginal"
        or (allow_s1_replay and publication["state"] == "OriginalPairPublished"),
        "request already sealed",
    )
    expected = request(
        placement, {r["node_uid"]: r["boot_id"] for r in prepared.values()}, attempts
    )
    record = read_request(get, namespace, request_uid, expected)
    access = executor_access(s1_name=record["metadata"]["name"])
    require(
        set(access) == {namespace} and access[namespace]["uid"] == executor_uid,
        "executor identity changed",
    )
    require(
        datetime.now(UTC) < datetime.fromisoformat(placement["runtime"]["expires_at"]),
        "placement expired",
    )
    return {
        "state": "OriginalStartRequestsVerified"
        if start_accounts is not None
        else "NodePreparationVerified",
        "nodes": prepared,
        "executor": access,
        "request_uid": request_uid,
    }


def delivery_reports(get, placement, namespace, release, values, *, witnesses_only=False):
    """Verify the observed node responses against the same immutable controller review."""
    require(values["deploymentID"] == placement["deployment_id"], "deployment changed")
    ref = values["startDelivery"]["plan"]
    require(re.fullmatch(r"gp-start-review-[0-9a-f]{16}", ref["name"]), "invalid review name")
    record = get(f"/api/v1/namespaces/{namespace}/configmaps/{ref['name']}")
    meta = record["metadata"]
    require(
        record.get("immutable") is True
        and meta["uid"] == ref["uid"]
        and meta["namespace"] == namespace
        and not meta.get("deletionTimestamp")
        and meta["annotations"].get("meta.helm.sh/release-name") == "gp-runtime-controller"
        and meta["annotations"].get("meta.helm.sh/release-namespace") == namespace,
        "controller review changed",
    )
    plan = json.loads(record["data"]["plan.json"])
    runtime = placement["runtime"]
    start = values["originalStart"]
    require(
        plan["request_uid"] == start["requestUID"]
        and plan["request"]["deployment_id"] == placement["deployment_id"]
        and plan["request"]["scope_id"] == runtime["scope_id"]
        and plan["request"]["namespace_uid"] == runtime["namespace"]["uid"]
        and plan["request"]["attempts"] == values["s1Attempts"],
        "controller review does not match placement",
    )
    deadline = min(
        datetime.fromisoformat(plan["expires_at"]), datetime.fromisoformat(runtime["expires_at"])
    )
    options = dict(
        preparation=True,
        attempts=values["s1Attempts"],
        start_accounts=start["accounts"],
        request_uid=start["requestUID"],
        input_valid_until=deadline,
        review_uid=ref["uid"],
    )
    witnesses = None
    if "identityRefresh" in values:
        refresh = values["identityRefresh"]
        require(
            set(refresh) == {"release", "pods"}
            and refresh["release"] != release
            and set(refresh["pods"]) == set(start["accounts"])
            and all(set(pin) == {"job_uid", "pod_uid"} for pin in refresh["pods"].values())
            and len({pin["job_uid"] for pin in refresh["pods"].values()}) == 2
            and len({pin["pod_uid"] for pin in refresh["pods"].values()}) == 2,
            "identity refresh binding changed",
        )
        witnesses = read_reports(
            get,
            placement,
            namespace,
            refresh["release"],
            values["image"],
            **options,
            refresh_pods=refresh["pods"],
        )
    if witnesses_only:
        require(
            witnesses is not None and datetime.now(UTC) < deadline, "fresh node reports required"
        )
        originals = {row["node"]: row for row in plan["receipts"]}
        require(
            len(plan["receipts"]) == len(originals) == 2 and originals.keys() == witnesses.keys(),
            "reviewed originals changed",
        )
        return {
            node: replace(witness, approved_original=originals[node])
            for node, witness in witnesses.items()
        }
    reports = read_reports(
        get,
        placement,
        namespace,
        release,
        values["image"],
        **options,
        witnesses=witnesses,
    )
    require(datetime.now(UTC) < deadline, "approved input expired during node reads")
    return reports


class NodePreparationDeadlineExceeded(ValueError):
    """The Kubernetes deadline ended the resident preparation process."""


def preparation_result(pod):
    """Read the witness only while its original preparer is alive, or the legacy result on exit."""
    containers = pod["spec"]["containers"]
    status = pod["status"]
    if len(containers) == 1:
        if status["phase"] == "Succeeded":
            (container,) = status["containerStatuses"]
            require(container["name"] == "report", "node preparation reporter changed")
            return container
        return None
    require(
        [c["name"] for c in containers] == ["report", "receipt"],
        "unexpected preparation containers",
    )
    require(
        {"name": "GP_RETAIN_PREPARATION", "value": "1"} in containers[0]["env"],
        "missing preparation owner",
    )
    require(
        containers[1]["env"] == [{"name": "GP_READ_NODE_RECEIPT", "value": "1"}],
        "invalid receipt mode",
    )
    if status["phase"] == "Failed" and status.get("reason") == "DeadlineExceeded":
        raise NodePreparationDeadlineExceeded("original preparation Pod reached its deadline")
    states = {c["name"]: c for c in status.get("containerStatuses", [])}
    for c in states.values():
        require(c["restartCount"] == 0, "original preparation container restarted")
    if "report" in states:
        require(
            "terminated" not in states["report"]["state"], "original preparation process exited"
        )
    receipt = states.get("receipt", {})
    end = receipt.get("state", {}).get("terminated")
    if end is not None:
        require(end["exitCode"] == 0, "preparation receipt failed")
        if status["phase"] == "Running" and "running" in states.get("report", {}).get("state", {}):
            return receipt
    return None


def read_node_start_requests(get, namespace, reports, pod_uids, clock):
    """Read the two reviewed, standalone default-runtime Pods at their dispatched UIDs."""
    requests = {}
    require(len(reports) == len(pod_uids) == 2, "expected two start Pods")
    for node, report in reports.items():
        uid = report["node_uid"]
        deployment = report["deployment_id"]
        pod_name = (
            "gp-start-"
            + str(UUID(deployment))
            + "-"
            + hashlib.sha256(node.encode()).hexdigest()[:8]
        )
        base = f"/api/v1/namespaces/{namespace}"
        template = get(base + "/podtemplates/" + pod_name)
        pod_name = start_pod_name(
            pod_name, template["template"]["spec"], report["start_input"]["attempt_id"]
        )
        pod = get(base + "/pods/" + pod_name)
        meta = pod["metadata"]
        spec = pod["spec"]
        require(
            not meta.get("deletionTimestamp")
            and not meta.get("ownerReferences")
            and meta["namespace"] == namespace
            and meta["name"] == pod_name
            and meta["uid"] == pod_uids[uid]
            and not template["metadata"].get("deletionTimestamp")
            and spec == template["template"]["spec"]
            and "runtimeClassName" not in spec
            and spec["nodeName"] == node
            and spec["serviceAccountName"] == report["service_account"].split(":")[-1]
            and meta["labels"] == {"gpu-platform.dev/original-start": deployment},
            "dispatched start Pod changed or unfinished",
        )
        container = preparation_result(pod)
        require(container is not None, "node preparation result unavailable")
        end = container["state"]["terminated"]
        approved = report["start_input"]
        deadline = datetime.fromisoformat(approved["valid_until"])
        require(
            container["restartCount"] == 0
            and end["exitCode"] == 0
            and datetime.fromisoformat(end["finishedAt"]) <= clock() < deadline,
            "node start response expired or unsuccessful",
        )
        observed = json.loads(end["message"])
        expected = {
            "action": "StartOriginalSession",
            "deployment_id": deployment,
            "cluster_uid": report["cluster_uid"],
            "scope_id": report["scope_id"],
            "namespace_uid": report["workload_namespace_uid"],
            "node_uid": uid,
            "boot_id": report["boot_id"],
            "sender_pod_uid": meta["uid"],
            **{k: approved[k] for k in ("attempt_id", "review_uid", "request_uid", "valid_until")},
        }
        if any(e["name"] == "GP_PREPARATION_IMAGES" for e in spec["containers"][0]["env"]):
            measurement = observed["original_start_request"].get("prepared_images_sha256")
            require(
                isinstance(measurement, str) and re.fullmatch("[0-9a-f]{64}", measurement),
                "missing original node image preparation",
            )
            expected["prepared_images_sha256"] = measurement
        require(
            observed
            == {**report, "reporter_pod_uid": meta["uid"], "original_start_request": expected},
            "node start response differs from approved input",
        )
        requests[uid] = expected
    require(
        all(clock() < datetime.fromisoformat(r["valid_until"]) for r in requests.values()),
        "node start pair expired",
    )
    return requests


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("kubeconfig", "placement", "namespace", "release", "image"):
        parser.add_argument("--" + key, required=True)
    parser.add_argument("--preparation", action="store_true")
    parser.add_argument("--attempts", type=Path, help="Declared original attempt IDs by node UID")
    parser.add_argument("--delivery-values", type=Path, help="Verify both received start inputs")
    parser.add_argument(
        "--dispatch-values",
        action="store_true",
        help="Emit the Helm startDispatch values for these two delivery Pods",
    )
    parser.add_argument(
        "--native-start",
        action="store_true",
        help="Require the node image preparation inputs before creating the session Pods",
    )
    args = parser.parse_args()
    if args.native_start and not args.dispatch_values:
        parser.error("--native-start requires --dispatch-values")
    if args.delivery_values and (args.preparation or args.attempts):
        parser.error("--delivery-values already includes the preparation and attempt pins")
    if args.dispatch_values and not args.delivery_values:
        parser.error("--dispatch-values requires --delivery-values")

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
    if args.delivery_values:
        values = json.loads(args.delivery_values.read_bytes())
        require(values["image"] == args.image, "delivery image changed")
        if args.native_start and not values.get("defaultRuntimeStart"):
            parser.error("--native-start requires a default-runtime delivery")
        reports = delivery_reports(get, placement, args.namespace, args.release, values)
        if args.dispatch_values:
            observed = get(
                f"/api/v1/namespaces/{args.namespace}/pods?labelSelector=gpu-platform.dev%2Fstart-input%3D"
                + placement["deployment_id"]
            )["items"]
            refs = {pod["metadata"]["uid"]: pod["metadata"]["name"] for pod in observed}
            selected = placement["runtime"]["runtime_class"]
            runtime_options = {}
            if values.get("defaultRuntimeStart"):
                runtime_options["bootstrapRuntime"] = (
                    "node-preparation" if args.native_start else "default"
                )
                scopes = set()
                for node, report in reports.items():
                    suffix = hashlib.sha256(node.encode()).hexdigest()[:8]
                    name = f"gp-start-{placement['deployment_id']}-{suffix}"
                    template = get(f"/api/v1/namespaces/{args.namespace}/podtemplates/{name}")
                    spec = template["template"]["spec"]
                    require(spec["nodeName"] == node, "start template node changed")
                    actual = start_pod_name(name, spec, report["start_input"]["attempt_id"])
                    scopes.add(actual != name)
                require(len(scopes) == 1, "both nodes must use the same start naming mode")
                if scopes == {True}:
                    runtime_options["attemptScopedPods"] = True
            print(
                json.dumps(
                    {
                        "startDispatch": {
                            **runtime_options,
                            "review": values["startDelivery"]["plan"],
                            "runtimeClass": {**selected["object"], "handler": selected["handler"]},
                            "pods": {
                                r["node_uid"]: {
                                    "name": refs[r["reporter_pod_uid"]],
                                    "uid": r["reporter_pod_uid"],
                                }
                                for r in reports.values()
                            },
                        }
                    },
                    sort_keys=True,
                )
            )
        else:
            print(json.dumps(reports, sort_keys=True))
        return
    print(
        json.dumps(
            read_reports(
                get,
                placement,
                args.namespace,
                args.release,
                args.image,
                preparation=args.preparation,
                attempts=json.loads(args.attempts.read_bytes()) if args.attempts else None,
            ),
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
