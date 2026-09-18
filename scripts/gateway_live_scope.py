"""Fresh bounded CPU/reader scope. Operator credential stays in bootstrap memory."""

import base64
import copy
import hashlib
import json
import os
import ssl
import subprocess
import time
from pathlib import Path
from uuid import uuid4

import httpx
from gpu_platform_agent.quantities import quantity
from validate_reader_provider_live import CLUSTER_UID, DIRECT_CA, DIRECT_SERVER, manifests

ROOT = Path(__file__).resolve().parents[1]
NODE_UID = "cc37d04e-4cc6-4613-b278-7b1f5ee6bea2"
IMAGE = (
    "nvcr.io/nvidia/pytorch@sha256:4bf906c628d572681a977681765a44a3c1d7e34b39633b7160a84de707608139"
)


def save(path, value):
    path.write_text(json.dumps(value, indent=2, default=str) + "\n")


def private(path, value):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w") as stream:
        stream.write(value)


def scope_manifests(namespace, tag):
    original = json.loads((ROOT / "deploy/cpu-smoke-bootstrap.json").read_text())["items"]
    items = json.loads(
        json.dumps(original)
        .replace("gpu-platform-dev-p-cpu", namespace)
        .replace("gpu-platform-dev-cpu-identity", "gp-access-execution-" + tag)
    )
    items[0]["metadata"]["annotations"] = {"gpu-platform.dev/test-run": tag}
    plural = {
        "Namespace": "namespaces",
        "ServiceAccount": "serviceaccounts",
        "Role": "roles",
        "RoleBinding": "rolebindings",
        "ClusterRole": "clusterroles",
        "ClusterRoleBinding": "clusterrolebindings",
        "ResourceQuota": "resourcequotas",
        "LimitRange": "limitranges",
        "NetworkPolicy": "networkpolicies",
    }
    result = []
    for body in items:
        group = body["apiVersion"]
        prefix = "/api/v1" if group == "v1" else "/apis/" + group
        if "namespace" in body["metadata"]:
            prefix += "/namespaces/" + namespace
        result.append((prefix + "/" + plural[body["kind"]], body))
    result.extend(manifests(namespace, "gp-access-reader-" + tag)[1:])
    return result


class Scope:
    reader_account = "access-reader"

    def manifests(self):
        return scope_manifests(self.namespace, self.tag)

    def __init__(self, kubeconfig, here):
        self.here = here
        self.tag = uuid4().hex[:10]
        self.namespace = "gpu-platform-dev-p-access-v033-" + self.tag
        self.record = {
            "namespace": self.namespace,
            "created": [],
            "cleanup": [],
            "remaining": [],
            "uncertain_create": None,
            "gpu_jobs": 0,
        }
        raw = subprocess.run(
            [
                "kubectl",
                "--kubeconfig",
                str(kubeconfig),
                "--context",
                "local",
                "config",
                "view",
                "--raw",
                "--minify",
                "-o",
                "json",
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=10,
        )
        config = json.loads(raw.stdout)
        cluster, user = config["clusters"][0]["cluster"], config["users"][0]["user"]
        if set(user) != {"token"} or not cluster["server"].startswith("https://"):
            raise ValueError("explicit operator bearer required")
        ca = base64.b64decode(cluster["certificate-authority-data"])
        self.record.update(
            bootstrap_server=cluster["server"], bootstrap_ca_sha256=hashlib.sha256(ca).hexdigest()
        )
        context = ssl.create_default_context(cadata=ca.decode())
        self.admin = httpx.Client(
            base_url=cluster["server"] + "/",
            verify=context,
            trust_env=False,
            follow_redirects=False,
            timeout=10,
            headers={"Authorization": "Bearer " + user["token"]},
        )
        self.tokens = {}

    def save(self):
        save(self.here / "scope.json", self.record)

    def call(self, method, path, body=None, allowed=(200, 201, 202)):
        response = self.admin.request(method, path.lstrip("/"), json=body)
        if response.status_code not in allowed:
            raise RuntimeError(f"bootstrap {method} status {response.status_code}")
        return response.json() if response.content else {}

    def inspect(self):
        uid = self.call("GET", "/api/v1/namespaces/kube-system")["metadata"]["uid"]
        if uid != CLUSTER_UID:
            raise ValueError("cluster UID mismatch")
        self.ca = self.call("GET", "/api/v1/namespaces/kube-system/configmaps/kube-root-ca.crt")[
            "data"
        ]["ca.crt"]
        if hashlib.sha256(self.ca.encode()).hexdigest() != DIRECT_CA:
            raise ValueError("direct CA mismatch")
        node = self.call("GET", "/api/v1/nodes/workstation1")
        ready = any(
            c.get("type") == "Ready" and c.get("status") == "True"
            for c in node["status"]["conditions"]
        )
        cached = any(IMAGE in i["names"] for i in node["status"].get("images", []))
        if (
            node["metadata"]["uid"] != NODE_UID
            or not ready
            or node.get("spec", {}).get("unschedulable")
            or not cached
        ):
            raise ValueError("node identity/readiness/image cache gate failed")
        pods = self.call("GET", "/api/v1/pods?fieldSelector=spec.nodeName%3Dworkstation1")["items"]
        requested = {"cpu": quantity("0"), "memory": quantity("0")}
        active = [
            p for p in pods if p.get("status", {}).get("phase") not in {"Succeeded", "Failed"}
        ]
        for pod in active:
            spec = pod["spec"]
            for meter in requested:
                # Conservative sum includes init containers and overhead, avoiding undercount.
                containers = spec.get("containers", []) + spec.get("initContainers", [])
                total = sum(
                    quantity(str(c.get("resources", {}).get("requests", {}).get(meter, "0")))
                    for c in containers
                )
                total = max(
                    total,
                    quantity(str(spec.get("resources", {}).get("requests", {}).get(meter, "0"))),
                )
                requested[meter] += total + quantity(str(spec.get("overhead", {}).get(meter, "0")))
        for meter, needed in (("cpu", "500m"), ("memory", "512Mi")):
            if quantity(node["status"]["allocatable"][meter]) - requested[meter] < quantity(needed):
                raise ValueError("insufficient free CPU/RAM request capacity")
        if len(active) + 2 > int(node["status"]["allocatable"]["pods"]):
            raise ValueError("insufficient Pod capacity")
        self.record["existing_requests_conservative"] = {k: str(v) for k, v in requested.items()}
        self.record["preflight"] = {
            "cluster_uid": uid,
            "direct_ca_sha256": DIRECT_CA,
            "node_uid": NODE_UID,
            "ready": ready,
            "image_cached": cached,
            "image": IMAGE,
            "allocatable": node["status"]["allocatable"],
        }
        self.save()
        return self.record["preflight"]

    def prepare(self):
        self.inspect()
        for path, body in self.manifests():
            self.record["uncertain_create"] = {"path": path, "name": body["metadata"]["name"]}
            self.save()
            made = self.call("POST", path, body)
            self.record["created"].append(
                {
                    "kind": body["kind"],
                    "path": path + "/" + made["metadata"]["name"],
                    "uid": made["metadata"]["uid"],
                }
            )
            self.record["uncertain_create"] = None
            self.save()
        self.ns_uid = self.record["created"][0]["uid"]
        (self.here / "cluster-ca.pem").write_text(self.ca)
        for name in ("agent-execution", self.reader_account):
            response = self.call(
                "POST",
                f"/api/v1/namespaces/{self.namespace}/serviceaccounts/{name}/token",
                {
                    "apiVersion": "authentication.k8s.io/v1",
                    "kind": "TokenRequest",
                    "spec": {"audiences": [], "expirationSeconds": 900},
                },
            )
            self.tokens[name] = response["status"]["token"]
            private(self.here / (name + ".token"), self.tokens[name])
        self.save()

    def execution(self):
        return {
            "server": DIRECT_SERVER,
            "ca_file": str(self.here / "cluster-ca.pem"),
            "ca_sha256": DIRECT_CA,
            "token_file": str(self.here / "agent-execution.token"),
            "cluster_uid": CLUSTER_UID,
            "namespace": self.namespace,
            "namespace_uid": self.ns_uid,
            "node_name": "workstation1",
            "node_uid": NODE_UID,
            "image": IMAGE,
        }

    def reader(self, identity):
        sa = next(
            r
            for r in self.record["created"]
            if r["path"].endswith("/serviceaccounts/" + self.reader_account)
        )
        return {
            "id": str(uuid4()),
            "epoch": str(uuid4()),
            **identity,
            "server": DIRECT_SERVER,
            "ca_file": str(self.here / "cluster-ca.pem"),
            "ca_sha256": DIRECT_CA,
            "token_file": str(self.here / (self.reader_account + ".token")),
            "service_account_uid": sa["uid"],
            "cluster_uid": CLUSTER_UID,
            "namespace": self.namespace,
            "namespace_uid": self.ns_uid,
        }

    def replace_job(self, job):
        """Suspended same-name replacement: never schedules an additional Pod."""
        body = {"apiVersion": "batch/v1", "kind": "Job", "spec": copy.deepcopy(job["spec"])}
        body["metadata"] = {"name": job["metadata"]["name"], "namespace": self.namespace}
        body["spec"].pop("selector", None)
        body["spec"].pop("manualSelector", None)
        body["spec"]["template"]["metadata"] = {}
        body["spec"]["suspend"] = True
        path = f"/apis/batch/v1/namespaces/{self.namespace}/jobs"
        made = self.call("POST", path, body)
        self.record["replacement"] = {
            "path": path + "/" + made["metadata"]["name"],
            "uid": made["metadata"]["uid"],
        }
        self.save()
        return made

    def release_finalizer(self, path, uid):
        # GC can change resourceVersion between GET and PATCH. Retry only this
        # run's observed UID, and remove only our own terminal-evidence finalizer.
        for _ in range(12):
            response = self.admin.get(path.lstrip("/"))
            if response.status_code == 404:
                return
            response.raise_for_status()
            meta = response.json()["metadata"]
            if meta["uid"] != uid:
                raise ValueError("cleanup UID changed")
            finalizers = meta.get("finalizers", [])
            owned = "gpu-platform.dev/terminal-evidence"
            if owned not in finalizers:
                return
            response = self.admin.patch(
                path.lstrip("/"),
                headers={"Content-Type": "application/json-patch+json"},
                json=[
                    {"op": "test", "path": "/metadata/uid", "value": uid},
                    {
                        "op": "test",
                        "path": "/metadata/resourceVersion",
                        "value": meta["resourceVersion"],
                    },
                    {
                        "op": "replace",
                        "path": "/metadata/finalizers",
                        "value": [f for f in finalizers if f != owned],
                    },
                ],
            )
            if response.status_code in {200, 404}:
                return
            if response.status_code not in {409, 422}:
                response.raise_for_status()
            time.sleep(0.1)
        raise RuntimeError("cleanup finalizer conflict retries exhausted")

    def cleanup(self):
        # A test-created namespace is isolated, but never erase unobserved object identities.
        if self.record["created"]:
            for resource, prefix in (("jobs", "/apis/batch/v1"), ("pods", "/api/v1")):
                path = f"{prefix}/namespaces/{self.namespace}/{resource}"
                try:
                    objects = self.call("GET", path)["items"]
                    for obj in objects:
                        meta = obj["metadata"]
                        if resource == "pods":
                            self.release_finalizer(path + "/" + meta["name"], meta["uid"])
                        self.call(
                            "DELETE",
                            path + "/" + meta["name"],
                            {
                                "apiVersion": "v1",
                                "kind": "DeleteOptions",
                                "preconditions": {"uid": meta["uid"]},
                            },
                            allowed=(200, 202, 404),
                        )
                        self.record["cleanup"].append(
                            {"path": path + "/" + meta["name"], "uid": meta["uid"]}
                        )
                except Exception as error:
                    self.record.setdefault("cleanup_errors", []).append(type(error).__name__)
            for row in reversed(self.record["created"]):
                try:
                    self.call(
                        "DELETE",
                        row["path"],
                        {
                            "apiVersion": "v1",
                            "kind": "DeleteOptions",
                            "preconditions": {"uid": row["uid"]},
                        },
                        allowed=(200, 202, 404),
                    )
                    self.record["cleanup"].append(row)
                except Exception as error:
                    self.record.setdefault("cleanup_errors", []).append(type(error).__name__)
            until = time.monotonic() + 55
            context = ssl.create_default_context(cadata=self.ca)
            with httpx.Client(
                base_url=DIRECT_SERVER, verify=context, trust_env=False, timeout=5
            ) as probe:
                while True:
                    remaining = [
                        row
                        for row in self.record["created"]
                        if self.admin.get(row["path"].lstrip("/")).status_code != 404
                    ]
                    statuses = {
                        name: probe.get(
                            "/api/v1/namespaces/kube-system",
                            headers={"Authorization": "Bearer " + token},
                        ).status_code
                        for name, token in self.tokens.items()
                    }
                    self.record.update(remaining=remaining, revoked_sa_statuses=statuses)
                    if (
                        not remaining and all(v == 401 for v in statuses.values())
                    ) or time.monotonic() >= until:
                        break
                    time.sleep(0.5)
        for name in self.tokens:
            (self.here / (name + ".token")).unlink(missing_ok=True)
        self.admin.close()
        self.save()
