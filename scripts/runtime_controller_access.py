"""Verify both controller credentials against the current API before any host action."""

import base64
import hashlib
import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path


def require(value):
    if not value:
        raise ValueError("RuntimeControllerAccessRejected")


def verify(directory, secret_uid, expected_request, ca_sha256, *, kubectl, query=subprocess.run):
    directory = Path(directory)
    pins = json.loads((directory / "access.json").read_bytes())
    require(pins["secret_uid"] == secret_uid and pins["request"] == expected_request)
    deadline = datetime.fromisoformat(pins["expires_at"])
    require(datetime.now(UTC) < deadline)
    management = json.loads((directory / "management.kubeconfig").read_bytes())
    # Rebuild a minimal config so no exec plugin, proxy or alternate TLS identity
    # can enter a kubectl call through a mounted credential.
    (cluster,) = management["clusters"]
    server = cluster["cluster"]["server"]
    ca = cluster["cluster"]["certificate-authority-data"]
    require(server == "https://kubernetes.default.svc:443")
    require(hashlib.sha256(base64.b64decode(ca, validate=True)).hexdigest() == ca_sha256)
    (user,) = management["users"]
    tokens = {
        "management": user["user"]["token"],
        "observer": (directory / "observer.token").read_text().strip(),
    }
    accounts = pins["accounts"]
    require(set(accounts) == set(tokens) and len(set(tokens.values())) == 2)
    require(len({a["uid"] for a in accounts.values()}) == 2)
    namespace = pins["namespace"]
    name = "gp-s1-" + expected_request["deployment_id"]
    if "request_name" in pins:
        require(pins["request_name"] == name + "." + expected_request["scope_id"])
        name = pins["request_name"]
    for role, token in tokens.items():
        config = {
            "kind": "Config",
            "apiVersion": "v1",
            "current-context": "check",
            "contexts": [
                {
                    "name": "check",
                    "context": {"cluster": "local", "user": "current", "namespace": namespace},
                }
            ],
            "clusters": [
                {"name": "local", "cluster": {"server": server, "certificate-authority-data": ca}}
            ],
            "users": [{"name": "current", "user": {"token": token}}],
        }

        def call(argv, config=config):
            result = query(
                [kubectl, "--kubeconfig=/dev/stdin", "--request-timeout=8s", *argv],
                input=json.dumps(config).encode(),
                capture_output=True,
                timeout=12,
            )
            require(result.returncode == 0)
            return json.loads(result.stdout)

        who = call(["auth", "whoami", "-o", "json"])["status"]["userInfo"]
        require(who["username"] == f"system:serviceaccount:{namespace}:" + accounts[role]["name"])
        require(who["uid"] == accounts[role]["uid"])
        resource = call(["get", "configmap", name, "-n", namespace, "-o", "json"])
        require(
            resource["metadata"]["uid"] == pins["request_uid"]
            and not resource["metadata"].get("deletionTimestamp")
        )
        require(json.loads(resource["data"]["request.json"]) == expected_request)
    require(datetime.now(UTC) < deadline)
    return accounts
