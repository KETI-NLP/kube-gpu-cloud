"""Read a fixed set of Kubernetes identities with the Job's projected token."""

import json
import os
import platform
import socket
import ssl
import time
from datetime import UTC, datetime
from pathlib import Path
from urllib.request import HTTPRedirectHandler, HTTPSHandler, ProxyHandler, Request, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise ValueError("unexpected API redirect")


def read_start_input(plan, report, request, clock):
    """Read the controller's original decisions using this node's own projected identity."""

    def check(value):
        if not value:
            raise ValueError("start input identity mismatch")

    system = plan["systemNamespace"]
    base = "/api/v1/namespaces/" + system
    delivery = plan["startDelivery"]
    start = plan["originalStart"]
    node = report["node_uid"]
    check(
        start["accounts"][report["node"]]
        == {"name": report["service_account"].split(":")[-1], "uid": report["service_account_uid"]}
    )
    expected = {
        "deployment_id": plan["deploymentID"],
        "scope_id": plan["scopeID"],
        "cluster_uid": plan["clusterUID"],
        "namespace_uid": plan["workloadNamespaceUID"],
        "nodes": {item["uid"]: item["bootID"] for item in plan["nodes"].values()},
        "attempts": plan["s1Attempts"],
    }
    cm = request(base + "/configmaps/gp-s1-" + plan["deploymentID"])
    if cm["metadata"]["uid"] != start["requestUID"]:
        check(cm.get("immutable") is True and "result.json" in cm["data"])
        cm = request(base + "/configmaps/gp-s1-" + plan["deploymentID"] + "." + plan["scopeID"])
    check(
        cm["metadata"]["uid"] == start["requestUID"] and not cm["metadata"].get("deletionTimestamp")
    )
    check(not cm.get("immutable") and set(cm["data"]) == {"request.json"})
    check(json.loads(cm["data"]["request.json"]) == expected)
    pin = delivery["plan"]
    record = request(base + "/configmaps/" + pin["name"])
    check(record.get("immutable") is True and record["metadata"]["uid"] == pin["uid"])
    check(not record["metadata"].get("deletionTimestamp"))
    approval = json.loads(record["data"]["plan.json"])
    check(approval["request"] == expected and approval["request_uid"] == start["requestUID"])
    check(
        approval["system_namespace"] == system
        and approval["system_namespace_uid"] == plan["systemNamespaceUID"]
    )
    check(approval["starter"]["uid"] != approval["executor_uid"])
    check(approval["starter"]["subject"] != approval["executor_subject"])
    check(
        {r["node_uid"] for r in approval["receipts"]} == set(expected["nodes"])
        and len(approval["receipts"]) == len(expected["nodes"]) == 2
    )
    check(set(delivery["reviewers"]) == {"starter", "executor"})
    work_record = request(
        "/api/v1/namespaces/" + plan["workloadNamespace"] + "/configmaps/" + pin["name"]
    )
    check(
        work_record.get("immutable") is True
        and not work_record["metadata"].get("deletionTimestamp")
    )
    check(work_record["data"]["plan.json"] == record["data"]["plan.json"])
    for role, namespace in (("starter", system), ("executor", plan["workloadNamespace"])):
        ref = delivery["reviewers"][role]
        pod = request("/api/v1/namespaces/" + namespace + "/pods/" + ref["name"])
        meta = pod["metadata"]
        check(meta["uid"] == ref["uid"] and not meta.get("deletionTimestamp"))
        check(meta["namespace"] == namespace and pod["status"]["phase"] == "Succeeded")
        check(
            any(
                v.get("configMap", {}).get("name") == pin["name"] and v["name"] == "plan"
                for v in pod["spec"]["volumes"]
            )
        )
        (status,) = pod["status"]["containerStatuses"]
        end = status["state"]["terminated"]
        check(status["name"] == "review" and status["restartCount"] == 0 and end["exitCode"] == 0)
        msg = json.loads(end["message"])
        check(msg["role"] == role and msg["access_verified"] is True and msg["dispatched"] is False)
        check(msg["request_uid"] == start["requestUID"] and msg["attempts"] == expected["attempts"])
        check(msg["deployment_id"] == expected["deployment_id"])
        decision = msg["decision"]
        subject = "system:serviceaccount:" + namespace + ":" + pod["spec"]["serviceAccountName"]
        actor = (
            approval["starter"]
            if role == "starter"
            else {"subject": approval["executor_subject"], "uid": approval["executor_uid"]}
        )
        check(
            decision["subject"] == actor["subject"] == subject and decision["uid"] == actor["uid"]
        )
        check(decision["system_pod_create"] is (role == "starter"))
        if role == "starter":
            check(decision["node_targets_verified"] is True)
        check(
            datetime.fromisoformat(approval["issued_at"])
            <= datetime.fromisoformat(end["finishedAt"])
            < datetime.fromisoformat(approval["expires_at"])
        )
    (mine,) = [r for r in approval["receipts"] if r["node_uid"] == node]
    check(
        mine["boot_id"] == report["boot_id"]
        and mine["service_account_uid"] == report["service_account_uid"]
    )
    check(mine["preparation"]["attempt_id"] == expected["attempts"][node])
    check(mine["request"] == {"action": "StartOriginalSession", "request_uid": start["requestUID"]})
    check(mine["preparation"]["expires_at"] == plan["preparation"]["expiresAt"])
    end = min(
        datetime.fromisoformat(approval["expires_at"]),
        datetime.fromisoformat(plan["preparation"]["expiresAt"]),
    )
    now = clock()
    check(now >= datetime.fromisoformat(approval["issued_at"]))
    return {
        "state": "StartInputVerified" if now < end else "StartInputExpired",
        "review_uid": record["metadata"]["uid"],
        "request_uid": start["requestUID"],
        "attempt_id": expected["attempts"][node],
        "valid_until": end.isoformat(),
        "session_opened": False,
    }


def collect(plan, node, pod_uid, account, local_boot, architecture, request):
    def require(condition, field):
        if not condition:
            raise ValueError(field)

    expected = plan["nodes"][node]
    subject = "system:serviceaccount:" + plan["systemNamespace"] + ":" + account
    review = request(
        "/apis/authentication.k8s.io/v1/selfsubjectreviews",
        {"apiVersion": "authentication.k8s.io/v1", "kind": "SelfSubjectReview"},
    )
    user = review["status"]["userInfo"]
    require(user["username"] == subject, "ServiceAccount identity")
    require(
        user.get("extra", {}).get("authentication.kubernetes.io/pod-uid") == [pod_uid],
        "Pod-bound authentication",
    )
    for namespace, uid in (
        ("kube-system", plan["clusterUID"]),
        (plan["systemNamespace"], plan["systemNamespaceUID"]),
        (plan["workloadNamespace"], plan["workloadNamespaceUID"]),
    ):
        metadata = request("/api/v1/namespaces/" + namespace)["metadata"]
        require(
            metadata["name"] == namespace
            and metadata["uid"] == uid
            and not metadata.get("deletionTimestamp"),
            "namespace identity",
        )
        if namespace == plan["workloadNamespace"]:
            require(
                metadata.get("annotations", {}).get("gpu-platform.dev/serving-scope")
                == plan["scopeID"],
                "scope ownership",
            )

    value = request("/api/v1/nodes/" + node)
    metadata = value["metadata"]
    require(
        metadata["name"] == node
        and metadata["uid"] == expected["uid"]
        and not metadata.get("deletionTimestamp"),
        "node identity",
    )
    info = value["status"]["nodeInfo"]
    require(info["bootID"] == expected["bootID"] == local_boot, "node boot identity")
    require(info["architecture"] == expected["architecture"] == architecture, "architecture")
    ready = [r["status"] for r in value["status"]["conditions"] if r["type"] == "Ready"]
    require(ready == ["True"] and not value["spec"].get("unschedulable"), "node readiness")
    report = {
        "profile": "gpu-platform-node-identity/v1",
        "deployment_id": plan["deploymentID"],
        "scope_id": plan["scopeID"],
        "node": node,
        "node_uid": metadata["uid"],
        "boot_id": local_boot,
        "architecture": architecture,
        "reporter_pod_uid": pod_uid,
        "service_account": subject,
        "service_account_uid": user["uid"],
        "cluster_uid": plan["clusterUID"],
        "workload_namespace_uid": plan["workloadNamespaceUID"],
    }
    if "preparation" in plan:
        spec = plan["preparation"]

        def current():
            require(
                datetime.fromisoformat(spec["issuedAt"])
                <= datetime.now(UTC)
                < datetime.fromisoformat(spec["expiresAt"]),
                "placement expired",
            )

        current()
        runtime = request("/apis/node.k8s.io/v1/runtimeclasses/" + spec["runtimeClass"])
        require(
            runtime["metadata"]["name"] == spec["runtimeClass"]
            and runtime["metadata"]["uid"] == spec["runtimeClassUID"]
            and runtime["handler"] == spec["handler"]
            and not runtime["metadata"].get("deletionTimestamp"),
            "runtime class",
        )
        from runpy import run_path

        inventory = run_path(str(Path(__file__).with_name("gpu_inventory.py")))["inventory"]
        gpu = inventory(request, value, "draInventory" in plan, plan.get("draInventory", {}).get(node))
        attrs = {"namespace": plan["systemNamespace"], "resource": "pods", "verb": "create"}
        auth = request(
            "/apis/authorization.k8s.io/v1/selfsubjectaccessreviews",
            {
                "apiVersion": "authorization.k8s.io/v1",
                "kind": "SelfSubjectAccessReview",
                "spec": {"resourceAttributes": attrs},
            },
        )
        require(
            auth["spec"]["resourceAttributes"] == attrs
            and auth["status"].get("allowed") is False
            and not auth["status"].get("evaluationError"),
            "preparer must have restricted access",
        )
        current()
        report["preparation"] = {
            "runtime_class_uid": spec["runtimeClassUID"],
            "handler": spec["handler"],
            **gpu,
            "issued_at": spec["issuedAt"],
            "expires_at": spec["expiresAt"],
            "system_pod_create": False,
        }
        if "s1Attempts" in plan:
            report["preparation"]["attempt_id"] = plan["s1Attempts"][report["node_uid"]]
        if "originalStart" in plan:
            start = plan["originalStart"]
            require(
                start["accounts"][node] == {"name": account, "uid": user["uid"]},
                "start account changed",
            )
            report["request"] = {
                "action": "StartOriginalSession",
                "request_uid": start["requestUID"],
            }
    if "startDelivery" in plan:
        report["start_input"] = read_start_input(plan, report, request, lambda: datetime.now(UTC))
        del report["request"]
    return report


# This socket is in a Pod-local emptyDir. Only the preparation request is public
# to the receipt container. Native S1 and device evidence use the original stream.
RECEIPT_SOCKET = "/var/run/node-receipt/prepared.sock"
MAX_RECEIPT = 4096  # Kubernetes termination message limit per container.


def serve_receipt(result, read, deadline, *, path=RECEIPT_SOCKET):
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as listener:
        listener.bind(path)
        listener.listen(1)
        while (remaining := (deadline - datetime.now(UTC)).total_seconds()) > 0:
            listener.settimeout(min(remaining, 20))
            try:
                connection, _ = listener.accept()
            except TimeoutError:
                continue
            with connection:
                request = read()
                wire = json.dumps(
                    {**result, "original_start_request": request}, separators=(",", ":")
                ).encode()
                if len(wire) > MAX_RECEIPT or datetime.now(UTC) >= deadline:
                    raise ValueError("invalid node preparation receipt")
                connection.settimeout(2)
                try:
                    connection.sendall(wire)
                except (BrokenPipeError, ConnectionResetError, TimeoutError):
                    continue


def receive_receipt(*, path=RECEIPT_SOCKET):
    # Pod activeDeadlineSeconds also bounds the wait while large archives are verified.
    while True:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as connection:
            try:
                connection.connect(path)
            except FileNotFoundError:
                time.sleep(0.25)
                continue
            except ConnectionRefusedError:
                # bind precedes listen. The Pod deadline covers a lost preparer.
                time.sleep(0.25)
                continue
            connection.settimeout(60)
            with connection.makefile("rb") as stream:
                wire = stream.read(MAX_RECEIPT + 1)
            if len(wire) > MAX_RECEIPT or not json.loads(wire).get("original_start_request"):
                raise ValueError("missing node preparation receipt")
            return wire


def main():
    if os.environ.get("GP_READ_NODE_RECEIPT") == "1":
        Path("/dev/termination-log").write_bytes(receive_receipt())
        return
    auth = Path("/var/run/identity")
    context = ssl.create_default_context(cafile=str(auth / "ca.crt"))
    client = build_opener(ProxyHandler({}), NoRedirect(), HTTPSHandler(context=context))
    # The Kubernetes Service is selected by the kubelet. Literal IP avoids DNS egress.
    host = os.environ["KUBERNETES_SERVICE_HOST"]
    if ":" in host:
        host = "[" + host + "]"
    origin = "https://" + host + ":" + os.environ["KUBERNETES_SERVICE_PORT_HTTPS"]

    def request(path, body=None):
        req = Request(
            origin + path,
            data=None if body is None else json.dumps(body).encode(),
            headers={
                "Authorization": "Bearer " + (auth / "token").read_text().strip(),
                "Content-Type": "application/json",
            },
        )
        with client.open(req, timeout=8) as response:
            return json.load(response)

    plan = json.loads(Path("/app/plan.json").read_bytes())
    delivery_path = Path("/var/run/original-start/approval.json")
    node_start = os.environ.get("GP_NODE_ORIGINAL_START") == "1"
    if node_start:
        plan["startDelivery"] = json.loads(delivery_path.read_bytes())

    def current_report():
        return collect(
            plan,
            os.environ["NODE_NAME"],
            os.environ["POD_UID"],
            os.environ["SERVICE_ACCOUNT"],
            Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
            {"aarch64": "arm64", "x86_64": "amd64"}[platform.machine()],
            request,
        )

    result = current_report()
    if node_start:
        approved = result["start_input"]
        if approved["state"] != "StartInputVerified":
            raise ValueError("original session start input expired")
        if (
            "GP_START_ATTEMPT" in os.environ
            and os.environ["GP_START_ATTEMPT"] != approved["attempt_id"]
        ):
            raise ValueError("start Pod belongs to another attempt")
        if "GP_PREPARATION_IMAGES" in os.environ:
            from gpu_platform_agent.runtime_node_image_session import prepare_reviewed_start

            references = json.loads(os.environ["GP_PREPARATION_IMAGES"])
            selection = {
                role: {
                    "archive": "/opt/gpu-platform/images/" + role + ".tar",
                    "reference": references[role],
                    "architecture": result["architecture"],
                }
                for role in ("sandbox", "application")
            }
            options = {}
            if os.environ.get("GP_RETAIN_PREPARATION") == "1":
                deadline = datetime.fromisoformat(approved["valid_until"])
                options["serve"] = lambda read: serve_receipt(result, read, deadline)
            result["original_start_request"] = prepare_reviewed_start(
                "/var/lib/node-preparation/attempts.sqlite3",
                selection,
                result,
                lambda: datetime.now(UTC),
                current_report,
                **options,
            )
        else:
            result["original_start_request"] = {
                "action": "StartOriginalSession",
                "deployment_id": result["deployment_id"],
                "cluster_uid": result["cluster_uid"],
                "scope_id": result["scope_id"],
                "namespace_uid": result["workload_namespace_uid"],
                "node_uid": result["node_uid"],
                "boot_id": result["boot_id"],
                "sender_pod_uid": result["reporter_pod_uid"],
                "attempt_id": approved["attempt_id"],
                "review_uid": approved["review_uid"],
                "request_uid": approved["request_uid"],
                "valid_until": approved["valid_until"],
            }
    Path("/dev/termination-log").write_text(json.dumps(result))


if __name__ == "__main__":
    main()
