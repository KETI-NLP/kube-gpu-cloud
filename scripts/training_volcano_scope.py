"""Reproducible temporary Volcano training scope and real SA permission checks.

No existing object is adopted or patched. Kubernetes credentials are kept only
in private local files and memory. Cleanup refuses to discard live Job evidence.
"""

import copy
import hashlib
import json
import re
import ssl
from typing import Any

import httpx
from gateway_live_scope import CLUSTER_UID, DIRECT_CA, DIRECT_SERVER, ROOT, Scope, private, save
from gpu_platform_agent.quantities import quantity
from gpu_platform_agent.volcano_jobs import VolcanoConfig
from gpu_platform_agent.volcano_rbac import render_scope
from install_serving_stack import collection as stack_collection
from validate_lws_live import RANKS
from validate_training_volcano_live import Trial, delete_options, require, wait


def collection(body):
    if body["kind"] == "Queue":
        return "/apis/scheduling.volcano.sh/v1beta1/queues"
    namespaced = {
        "ResourceQuota": "resourcequotas",
        "LimitRange": "limitranges",
        "NetworkPolicy": "networkpolicies",
    }
    if body["kind"] in namespaced:
        prefix = "/api/v1" if body["apiVersion"] == "v1" else "/apis/" + body["apiVersion"]
        return (
            prefix + "/namespaces/" + body["metadata"]["namespace"] + "/" + namespaced[body["kind"]]
        )
    return stack_collection(body)


def manifests(tag):
    require(bool(re.fullmatch(r"[a-f0-9]{10}", tag)), "ten hex digits required")
    ns, queue = "gpu-platform-dev-p-voltrain-" + tag, "gp-voltrain-" + tag
    bodies = json.loads((ROOT / "deploy/ddp-smoke-bootstrap.json").read_text())["items"]
    bodies = json.loads(
        json.dumps(bodies)
        .replace("gpu-platform-dev-p-ddp", ns)
        .replace("gpu-platform-dev-ddp-identity", "gp-voltrain-id-" + tag)
    )
    bodies[0]["metadata"].setdefault("labels", {})["gpu-platform.dev/serving-test"] = "true"
    bodies[0]["metadata"]["annotations"] = {"gpu-platform.dev/test-run": tag}
    bodies.append(
        {
            "apiVersion": "scheduling.volcano.sh/v1beta1",
            "kind": "Queue",
            "metadata": {"name": queue},
            "spec": {
                "weight": 1,
                "reclaimable": False,
                "capability": {"cpu": "4", "memory": "8Gi", "nvidia.com/gpu": "2"},
            },
        }
    )
    bodies.extend(render_scope(ns, queue)["items"])
    # Establish resource/security boundaries before any credential is issued.
    order = {"Namespace": 0, "ResourceQuota": 1, "LimitRange": 2, "NetworkPolicy": 3}
    return sorted(bodies, key=lambda b: order.get(b["kind"], 4))


def permission_cases(namespace, queue):
    """Positive/negative SSARs are evaluated using the actual issued SA token."""
    cases = []

    def add(group, resource, verb, allowed, ns=namespace, name=None, subresource=None):
        attr = {"group": group, "resource": resource, "verb": verb}
        if ns is not None:
            attr["namespace"] = ns
        if name:
            attr["name"] = name
        if subresource:
            attr["subresource"] = subresource
        cases.append({"attributes": attr, "expected_allowed": allowed})

    for verb in ("get", "list", "create", "delete"):
        add("scheduling.volcano.sh", "podgroups", verb, True)
    for verb in ("patch", "update"):
        add("scheduling.volcano.sh", "podgroups", verb, False)
    for verb in ("get", "list", "create", "patch", "delete"):
        add("batch", "jobs", verb, True)
    add("", "services", "list", True)
    add("scheduling.volcano.sh", "queues", "get", True, ns=None, name=queue)
    for verb in ("get", "patch", "delete"):
        add("scheduling.volcano.sh", "queues", verb, False, ns=None, name="default")
    for verb in ("list", "create", "patch", "delete"):
        add("scheduling.volcano.sh", "queues", verb, False, ns=None, name=queue)
    add("scheduling.volcano.sh", "podgroups", "create", False, ns="default")
    add("batch", "jobs", "create", False, ns="default")
    add("", "secrets", "list", False)
    add("", "serviceaccounts", "create", False, name="agent-execution", subresource="token")
    add("", "pods", "create", False, name="probe", subresource="exec")
    add("rbac.authorization.k8s.io", "rolebindings", "create", False)
    add("", "nodes", "get", False, ns=None, name="workstation2")
    return cases


class TrainingScope(Scope):
    def __init__(self, kubeconfig, here, tag):
        super().__init__(kubeconfig, here)
        self.bodies = manifests(tag)
        self.namespace = self.bodies[0]["metadata"]["name"]
        self.queue = "gp-voltrain-" + tag
        self.tag = tag
        self.record: dict[str, Any] = {
            "namespace": self.namespace,
            "queue": self.queue,
            "tag": tag,
            "created": [],
            "intents": [],
            "cleanup": [],
            "remaining": [],
            "gpu_jobs": 0,
        }
        self.tokens = {}

    def preflight(self, stack, *, gpu):
        check = Trial(self, self.here)
        check.preflight(stack)
        self.record["controller_node_preflight"] = copy.deepcopy(check.record["stages"][0])
        self.inspect()  # checks current cluster/direct CA plus cached amd64 image
        if gpu:
            for rank in RANKS:
                node = self.call("GET", "/api/v1/nodes/" + rank["node_name"])
                pods = self.call(
                    "GET", "/api/v1/pods?fieldSelector=spec.nodeName%3D" + rank["node_name"]
                )["items"]
                sums = {k: quantity("0") for k in ("cpu", "memory", "nvidia.com/gpu")}
                for pod in pods:
                    if pod.get("status", {}).get("phase") in {"Failed", "Succeeded"}:
                        continue
                    spec = pod["spec"]
                    for meter in sums:
                        containers = spec.get("containers", []) + spec.get("initContainers", [])
                        request = sum(
                            quantity(
                                str(c.get("resources", {}).get("requests", {}).get(meter, "0"))
                            )
                            for c in containers
                        )
                        sums[meter] += max(
                            request,
                            quantity(
                                str(spec.get("resources", {}).get("requests", {}).get(meter, "0"))
                            ),
                        ) + quantity(str(spec.get("overhead", {}).get(meter, "0")))
                required = {"cpu": "2", "memory": "4Gi", "nvidia.com/gpu": "1"}
                for meter, amount in required.items():
                    require(
                        quantity(node["status"]["allocatable"].get(meter, "0")) - sums[meter]
                        >= quantity(amount),
                        "insufficient unrequested node resource: " + meter,
                    )
                self.record.setdefault("gpu_capacity", []).append(
                    {
                        "node": rank["node_name"],
                        "existing_requests": {k: str(v) for k, v in sums.items()},
                    }
                )
        self.save()

    def prepare(self):
        save(
            self.here / "bootstrap.json", {"apiVersion": "v1", "kind": "List", "items": self.bodies}
        )
        # Check every prospective name before creating anything.
        for body in self.bodies:
            path = collection(body) + "/" + body["metadata"]["name"]
            require(
                self.admin.get(path.lstrip("/")).status_code == 404,
                "existing or unreadable bootstrap name",
            )
        for body in self.bodies:
            path = collection(body)
            self.call("POST", path + "?dryRun=All", body)
            intent = {"path": path + "/" + body["metadata"]["name"], "state": "Uncertain"}
            self.record["intents"].append(intent)
            self.save()
            obj = self.call("POST", path, body)
            row = {
                "kind": body["kind"],
                "name": body["metadata"]["name"],
                "path": intent["path"],
                "uid": obj["metadata"]["uid"],
                "run_id": self.tag,
            }
            self.record["created"].append(row)
            intent.update(state="Confirmed", uid=row["uid"])
            self.save()
        self.ns_uid = self.record["created"][0]["uid"]
        wait(
            lambda: self.call("GET", "/apis/scheduling.volcano.sh/v1beta1/queues/" + self.queue),
            lambda q: q.get("status", {}).get("state") == "Open",
        )
        private(self.here / "cluster-ca.pem", self.ca)
        response = self.call(
            "POST",
            f"/api/v1/namespaces/{self.namespace}/serviceaccounts/agent-execution/token",
            {
                "apiVersion": "authentication.k8s.io/v1",
                "kind": "TokenRequest",
                "spec": {"audiences": [], "expirationSeconds": 900},
            },
        )
        self.tokens["agent-execution"] = response["status"]["token"]
        private(self.here / "agent-execution.token", self.tokens["agent-execution"])
        self.record["token_expires_at"] = response["status"]["expirationTimestamp"]
        self.save()
        save(self.here / "created.json", self.record["created"])
        save(self.here / "execution-config.json", self.execution())

    def execution(self):
        queue = next(r for r in self.record["created"] if r["kind"] == "Queue")
        values = {
            "server": DIRECT_SERVER,
            "ca_file": str((self.here / "cluster-ca.pem").resolve()),
            "ca_sha256": DIRECT_CA,
            "token_file": str((self.here / "agent-execution.token").resolve()),
            "cluster_uid": CLUSTER_UID,
            "namespace": self.namespace,
            "namespace_uid": self.ns_uid,
            "volcano_queue": {"name": self.queue, "uid": queue["uid"]},
            "ranks": [
                {
                    "node_name": r["node_name"],
                    "node_uid": r["node_uid"],
                    "architecture": r["architecture"],
                    "image": r["probe_image"],
                }
                for r in RANKS
            ],
        }
        return VolcanoConfig(values).values

    def restore(self):
        """Reopen only this plan's retained identities; never adopt by name."""
        record = json.loads((self.here / "scope.json").read_text())
        require(
            record["namespace"] == self.namespace
            and record["queue"] == self.queue
            and record["tag"] == self.tag
            and not record.get("cleanup_complete"),
            "retained scope mismatch",
        )
        expected = {collection(b) + "/" + b["metadata"]["name"] for b in self.bodies}
        require(
            {r["path"] for r in record["created"]} == expected
            and all(i["state"] == "Confirmed" for i in record["intents"]),
            "incomplete retained identities",
        )
        for row in record["created"]:
            current = self.call("GET", row["path"])
            require(
                current["metadata"]["uid"] == row["uid"]
                and not current["metadata"].get("deletionTimestamp"),
                "retained identity changed",
            )
        self.record = record
        self.ns_uid = next(r["uid"] for r in record["created"] if r["kind"] == "Namespace")
        self.ca = (self.here / "cluster-ca.pem").read_text()
        require(hashlib.sha256(self.ca.encode()).hexdigest() == DIRECT_CA, "retained CA changed")
        self.tokens["agent-execution"] = (self.here / "agent-execution.token").read_text().strip()

    def permission_check(self):
        context = ssl.create_default_context(cadata=self.ca)
        with httpx.Client(
            base_url=DIRECT_SERVER,
            verify=context,
            trust_env=False,
            timeout=10,
            headers={"Authorization": "Bearer " + self.tokens["agent-execution"]},
        ) as client:
            results = []
            for case in permission_cases(self.namespace, self.queue):
                response = client.post(
                    "/apis/authorization.k8s.io/v1/selfsubjectaccessreviews",
                    json={
                        "apiVersion": "authorization.k8s.io/v1",
                        "kind": "SelfSubjectAccessReview",
                        "spec": {"resourceAttributes": case["attributes"]},
                    },
                )
                require(response.status_code == 201, "SSAR request failed")
                status = response.json()["status"]
                require(
                    not status.get("evaluationError")
                    and status["allowed"] is case["expected_allowed"],
                    "unexpected effective SA permission",
                )
                results.append({**case, "allowed": status["allowed"]})
            # Verify actual requests as well as policy introspection. Dry-run
            # on a forbidden TokenRequest prevents issuing a token on drift.
            checks = [
                ("GET", "/apis/scheduling.volcano.sh/v1beta1/queues/" + self.queue, None, 200),
                ("GET", "/apis/scheduling.volcano.sh/v1beta1/queues/default", None, 403),
                ("GET", "/api/v1/namespaces/" + self.namespace + "/secrets", None, 403),
                (
                    "POST",
                    "/api/v1/namespaces/"
                    + self.namespace
                    + "/serviceaccounts/agent-execution/token?dryRun=All",
                    {
                        "apiVersion": "authentication.k8s.io/v1",
                        "kind": "TokenRequest",
                        "spec": {"audiences": [], "expirationSeconds": 600},
                    },
                    403,
                ),
            ]
            actual = []
            for method, path, body, expected in checks:
                response = client.request(method, path, json=body)
                require(response.status_code == expected, "effective API permission mismatch")
                actual.append({"method": method, "path": path, "status": expected})
            self.record["permissions"] = {"matrix": results, "requests": actual, "passed": True}
        self.save()

    def cleanup(self):
        # Do not remove terminal-evidence finalizers or erase Unknown attempts.
        ns = next((r for r in self.record["created"] if r["kind"] == "Namespace"), None)
        if ns:
            for prefix, resource in (("/apis/batch/v1", "jobs"), ("/api/v1", "pods")):
                response = self.admin.get(f"{prefix}/namespaces/{self.namespace}/{resource}")
                require(response.status_code in {200, 404}, "cleanup list failed")
                require(
                    response.status_code == 404 or not response.json()["items"],
                    "retain scope: Job/Pod evidence remains",
                )
        # Namespace first; preserve permissions/Queue if descendants cannot be removed.
        targets = ([ns] if ns else []) + [
            r
            for r in reversed(self.record["created"])
            if r["kind"] in {"ClusterRole", "ClusterRoleBinding", "Queue"}
        ]
        for row in targets:
            self.call("DELETE", row["path"], delete_options(row["uid"]), allowed=(200, 202, 404))
            wait(
                lambda row=row: self.admin.get(row["path"].lstrip("/")).status_code,
                lambda v: v == 404,
            )
            self.record["cleanup"].append(row)
            self.save()
        remaining = [
            r
            for r in self.record["created"]
            if self.admin.get(r["path"].lstrip("/")).status_code != 404
        ]
        require(not remaining, "bootstrap objects remain")
        if self.tokens:
            with httpx.Client(
                base_url=DIRECT_SERVER,
                verify=ssl.create_default_context(cadata=self.ca),
                trust_env=False,
                timeout=10,
            ) as c:
                status = wait(
                    lambda: (
                        c.get(
                            "/api/v1/namespaces/kube-system",
                            headers={"Authorization": "Bearer " + self.tokens["agent-execution"]},
                        ).status_code
                    ),
                    lambda v: v == 401,
                )
                self.record["revoked_sa_status"] = status
            (self.here / "agent-execution.token").unlink(missing_ok=True)
        self.record["remaining"] = remaining
        self.record["cleanup_complete"] = not any(
            i["state"] == "Uncertain" for i in self.record["intents"]
        )
        self.save()


def manifest_hash(bodies):
    return hashlib.sha256(
        json.dumps(bodies, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
