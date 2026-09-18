"""Dedicated reader TLS/preflight acceptance. No Jobs or agent process.

The default journey has no platform DB; an optional consumer can add a bounded
platform integration while the dedicated identity is alive.

Bootstrap uses the operator kubeconfig only in memory. The provider receives a
new namespace-scoped ServiceAccount token, never the operator credential.
All cleanup uses recorded UIDs. Incomplete cleanup remains explicit evidence.
"""

import argparse
import base64
import hashlib
import json
import os
import ssl
import subprocess
import time
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import httpx
from gpu_platform.adapters.object_provider import KubernetesObjectProvider, ProviderConfig

CLUSTER_UID = "6ed4093c-ef08-4bab-947c-d60283ac91d1"
DIRECT_SERVER = "https://10.1.92.12:6443"
DIRECT_CA = "9ec55674a2fd95cd13d891b6d19679e6f9dcc80c136076fbc8ab192297b44a86"


def manifests(namespace, role_name):
    ns = "/api/v1/namespaces/" + namespace
    rbac = "/apis/rbac.authorization.k8s.io/v1"

    def obj(version, kind, name, **kw):
        return {"apiVersion": version, "kind": kind, "metadata": {"name": name}, **kw}

    subject = {"kind": "ServiceAccount", "name": "access-reader", "namespace": namespace}
    return [
        ("/api/v1/namespaces", obj("v1", "Namespace", namespace)),
        (
            ns + "/serviceaccounts",
            obj("v1", "ServiceAccount", "access-reader", automountServiceAccountToken=False),
        ),
        (
            rbac + "/namespaces/" + namespace + "/roles",
            obj(
                "rbac.authorization.k8s.io/v1",
                "Role",
                "access-reader",
                rules=[
                    {"apiGroups": [""], "resources": ["pods"], "verbs": ["get", "list"]},
                    {"apiGroups": ["batch"], "resources": ["jobs"], "verbs": ["get", "list"]},
                ],
            ),
        ),
        (
            rbac + "/namespaces/" + namespace + "/rolebindings",
            obj(
                "rbac.authorization.k8s.io/v1",
                "RoleBinding",
                "access-reader",
                subjects=[subject],
                roleRef={
                    "apiGroup": "rbac.authorization.k8s.io",
                    "kind": "Role",
                    "name": "access-reader",
                },
            ),
        ),
        (
            rbac + "/clusterroles",
            obj(
                "rbac.authorization.k8s.io/v1",
                "ClusterRole",
                role_name,
                rules=[
                    {
                        "apiGroups": [""],
                        "resources": ["namespaces"],
                        "resourceNames": ["kube-system", namespace],
                        "verbs": ["get"],
                    }
                ],
            ),
        ),
        (
            rbac + "/clusterrolebindings",
            obj(
                "rbac.authorization.k8s.io/v1",
                "ClusterRoleBinding",
                role_name,
                subjects=[subject],
                roleRef={
                    "apiGroup": "rbac.authorization.k8s.io",
                    "kind": "ClusterRole",
                    "name": role_name,
                },
            ),
        ),
    ]


def run(kubeconfig, here, consume=None):
    here.mkdir(mode=0o700, parents=True, exist_ok=False)
    record = {
        "started_at": datetime.now(UTC).isoformat(),
        "cluster_requests": 0,
        "reader_requests": 0,
        "cpu_jobs": 0,
        "gpu_jobs": 0,
        "platform_databases": 0,
        "created": [],
        "cleanup": [],
        "public_gateway_tested": False,
        "provider_activation_database_tested": False,
    }

    def save():
        (here / "result.json").write_text(json.dumps(record, indent=2) + "\n")

    save()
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
    cluster = config["clusters"][0]["cluster"]
    user = config["users"][0]["user"]
    if set(user) != {"token"} or not cluster["server"].startswith("https://"):
        raise ValueError("explicit bearer operator context required")
    ca = base64.b64decode(cluster["certificate-authority-data"])
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.load_verify_locations(cadata=ca.decode())
    record["bootstrap_server"] = cluster["server"]
    record["bootstrap_ca_sha256"] = hashlib.sha256(ca).hexdigest()
    admin = httpx.Client(
        base_url=cluster["server"] + "/",
        verify=context,
        trust_env=False,
        follow_redirects=False,
        headers={"Authorization": "Bearer " + user["token"]},
        timeout=5,
    )

    def call(method, path, body=None, allowed=(200, 201, 202)):
        record["cluster_requests"] += 1
        r = admin.request(method, path.lstrip("/"), json=body)
        if r.status_code not in allowed:
            raise RuntimeError("bootstrap status " + str(r.status_code))
        return r.json() if r.content else {}

    token_file = here / "reader.token"
    probe = None
    try:
        uid = call("GET", "/api/v1/namespaces/kube-system")["metadata"]["uid"]
        if uid != CLUSTER_UID:
            raise ValueError("cluster UID mismatch")
        record["cluster_uid"] = uid
        roots = call("GET", "/api/v1/namespaces/kube-system/configmaps/kube-root-ca.crt")["data"][
            "ca.crt"
        ]
        if hashlib.sha256(roots.encode()).hexdigest() != DIRECT_CA:
            raise ValueError("direct CA mismatch")
        nodes = call("GET", "/api/v1/nodes")["items"]
        record["nodes"] = [
            {
                "name": n["metadata"]["name"],
                "uid": n["metadata"]["uid"],
                "ready": any(
                    c.get("type") == "Ready" and c.get("status") == "True"
                    for c in n.get("status", {}).get("conditions", [])
                ),
            }
            for n in nodes
        ]
        tag = uuid4().hex[:10]
        namespace = "gpu-platform-dev-p-reader-v030-" + tag
        role_name = "gp-reader-v030-" + tag
        record["namespace"] = namespace
        record["uncertain_create"] = None
        for path, body in manifests(namespace, role_name):
            record["uncertain_create"] = {"path": path, "name": body["metadata"]["name"]}
            save()
            made = call("POST", path, body)
            record["created"].append(
                {"path": path + "/" + made["metadata"]["name"], "uid": made["metadata"]["uid"]}
            )
            record["uncertain_create"] = None
            save()
        ns_uid = record["created"][0]["uid"]
        sa_uid = record["created"][1]["uid"]
        token = call(
            "POST",
            f"/api/v1/namespaces/{namespace}/serviceaccounts/access-reader/token",
            {
                "apiVersion": "authentication.k8s.io/v1",
                "kind": "TokenRequest",
                "spec": {"audiences": [], "expirationSeconds": 600},
            },
        )
        credential = token["status"]["token"]
        fd = os.open(token_file, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(fd, "w") as out:
            out.write(credential)
        ca_file = here / "cluster-ca.pem"
        ca_file.write_text(roots)
        values = {
            "id": str(uuid4()),
            "epoch": str(uuid4()),
            "agent_id": str(uuid4()),
            "source_id": str(uuid4()),
            "cluster_uid": CLUSTER_UID,
            "namespace": namespace,
            "namespace_uid": ns_uid,
            "service_account_uid": sa_uid,
            "server": DIRECT_SERVER,
            "ca_file": str(ca_file.resolve()),
            "ca_sha256": DIRECT_CA,
            "token_file": str(token_file.resolve()),
        }

        class CountingProvider(KubernetesObjectProvider):
            async def exchange(self, *args, **kwargs):
                record["reader_requests"] += 1
                return await super().exchange(*args, **kwargs)

        provider = CountingProvider(ProviderConfig.load(values))
        record["verification"] = provider.verify()
        for path in (
            f"/api/v1/namespaces/{namespace}/pods?limit=1000",
            f"/apis/batch/v1/namespaces/{namespace}/jobs?limit=1000",
        ):
            if provider.get(path).get("items") != []:
                raise ValueError("nonempty dedicated scope")
        tls = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        tls.load_verify_locations(cadata=roots)
        probe = httpx.Client(
            base_url=DIRECT_SERVER,
            verify=tls,
            trust_env=False,
            follow_redirects=False,
            headers={"Authorization": "Bearer " + credential},
            timeout=5,
        )
        record["negative_reads"] = {}
        for resource in ("secrets", "configmaps"):
            record["reader_requests"] += 1
            status = probe.get(f"/api/v1/namespaces/{namespace}/{resource}?limit=1").status_code
            record["negative_reads"][resource] = status
            if status != 403:
                raise ValueError("reader has excess read permissions")
        record["verification_passed"] = True
        if consume is not None:
            record["platform_integration"] = consume(provider, values)
            record["provider_activation_database_tested"] = True
            record["platform_databases"] = 1
            record["persistent_platform_databases"] = 0
    except BaseException as error:
        record["error_type"] = type(error).__name__
        raise
    finally:
        # Namespace deletion is last. Never delete an object without its observed UID.
        for created in reversed(record["created"]):
            try:
                call(
                    "DELETE",
                    created["path"],
                    {
                        "apiVersion": "v1",
                        "kind": "DeleteOptions",
                        "preconditions": {"uid": created["uid"]},
                    },
                )
                record["cleanup"].append({**created, "delete_accepted": True})
            except Exception as error:
                record["cleanup"].append(
                    {**created, "delete_accepted": False, "error_type": type(error).__name__}
                )
        if probe:
            try:
                deadline = time.monotonic() + 55
                while True:
                    record["reader_requests"] += 1
                    response = probe.get("/api/v1/namespaces/kube-system")
                    if response.status_code == 401 or time.monotonic() >= deadline:
                        break
                    time.sleep(0.5)
                record["revoked_token_status"] = response.status_code
            except Exception:
                record["revoked_token_status"] = "Unavailable"
            finally:
                probe.close()
        token_file.unlink(missing_ok=True)
        record["token_file_removed"] = not token_file.exists()
        deadline = time.monotonic() + 10
        while True:
            record["remaining_objects"] = []
            for created in record["created"]:
                record["cluster_requests"] += 1
                try:
                    response = admin.get(created["path"].lstrip("/"))
                    if response.status_code != 404:
                        record["remaining_objects"].append(
                            {**created, "status": response.status_code}
                        )
                except Exception:
                    record["remaining_objects"].append({**created, "status": "Unavailable"})
            if not record["remaining_objects"] or time.monotonic() >= deadline:
                break
            time.sleep(0.5)
        record["finished_at"] = datetime.now(UTC).isoformat()
        admin.close()
        save()
    assert record.get("verification_passed") and record["revoked_token_status"] == 401
    assert not record["remaining_objects"] and all(r["delete_accepted"] for r in record["cleanup"])
    return record


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--kubeconfig", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    args = parser.parse_args()
    result = run(args.kubeconfig, args.directory.resolve())
    print(
        json.dumps(
            {
                k: result[k]
                for k in (
                    "cluster_uid",
                    "namespace",
                    "verification_passed",
                    "negative_reads",
                    "revoked_token_status",
                    "remaining_objects",
                    "cpu_jobs",
                    "gpu_jobs",
                )
            }
        )
    )
