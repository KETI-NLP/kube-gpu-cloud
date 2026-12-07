"""Issue a scoped credential bundle using Kubernetes Secret-bound TokenRequests."""

import argparse
import base64
import hashlib
import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def encode(value):
    return base64.b64encode(value).decode("ascii")


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def issue(args, run, clock=lambda: datetime.now(UTC)):
    namespace = args.namespace
    request_name = "gp-s1-" + str(args.deployment)
    name = "gp-controller-access-" + args.generation.hex
    prefix = hashlib.sha256(f"{namespace}/{args.release}".encode()).hexdigest()[:16]
    accounts = {}
    for role in ("management", "observer"):
        account = "gp-runtime-" + prefix + "-" + role
        meta = run(["get", "serviceaccount", account])["metadata"]
        require(
            meta["namespace"] == namespace
            and not meta.get("deletionTimestamp")
            and meta["annotations"]["meta.helm.sh/release-name"] == args.release,
            "controller access release changed",
        )
        accounts[role] = {"name": account, "uid": meta["uid"]}
    require(accounts["management"]["uid"] != accounts["observer"]["uid"], "accounts overlap")

    def current():
        nonlocal request_name
        obj = run(["get", "configmap", request_name])
        if obj["metadata"]["uid"] != str(args.request_uid) and request_name == "gp-s1-" + str(
            args.deployment
        ):
            require(
                obj.get("immutable") is True and "result.json" in obj["data"],
                "unsealed predecessor",
            )
            request_name += "." + str(args.scope)
            obj = run(["get", "configmap", request_name])
        info = obj["metadata"]
        require(
            info["uid"] == str(args.request_uid)
            and not info.get("deletionTimestamp")
            and not obj.get("immutable")
            and set(obj["data"]) == {"request.json"},
            "S1 request is no longer pending",
        )
        target = json.loads(obj["data"]["request.json"])
        require(
            target["deployment_id"] == str(args.deployment)
            and target["scope_id"] == str(args.scope),
            "S1 request targets another deployment or workspace",
        )
        for ns, uid in (
            ("kube-system", target["cluster_uid"]),
            (args.workload_namespace, target["namespace_uid"]),
        ):
            meta = run(["get", "namespace", ns])["metadata"]
            require(
                meta["uid"] == uid and not meta.get("deletionTimestamp"),
                "workspace or cluster changed",
            )
        return target

    target = current()
    ca = run(["get", "configmap", "kube-root-ca.crt"])["data"]["ca.crt"].encode()
    binding = hashlib.sha256(
        wire(
            [
                target,
                accounts,
                str(args.request_uid),
                args.expires_at.isoformat(),
                hashlib.sha256(ca).hexdigest(),
            ]
        )
    ).hexdigest()
    obj = run(["get", "secret", name, "--ignore-not-found"])
    if obj is None:
        obj = run(
            ["create", "-f", "-"],
            {
                "apiVersion": "v1",
                "kind": "Secret",
                "type": "Opaque",
                "metadata": {
                    "name": name,
                    "namespace": namespace,
                    "annotations": {"gpu-platform.dev/access-input": binding},
                },
            },
        )
    meta = obj["metadata"]
    require(
        meta["annotations"]["gpu-platform.dev/access-input"] == binding
        and meta["namespace"] == namespace
        and not meta.get("deletionTimestamp")
        and obj["type"] == "Opaque",
        "credential bundle identity changed",
    )
    ref = {"apiVersion": "v1", "kind": "Secret", "name": name, "uid": meta["uid"]}

    def summary(sealed):
        require(
            sealed["metadata"]["uid"] == ref["uid"] and sealed.get("immutable") is True,
            "credential bundle not sealed",
        )
        require(
            set(sealed["data"]) == {"management.kubeconfig", "observer.token", "access.json"},
            "credential bundle incomplete",
        )
        pins = json.loads(base64.b64decode(sealed["data"]["access.json"], validate=True))
        require(
            pins["accounts"] == accounts
            and pins["binding"] == binding
            and pins["request_uid"] == str(args.request_uid)
            and pins["request"] == target
            and pins["namespace"] == namespace
            and pins["secret_uid"] == ref["uid"]
            and clock() < datetime.fromisoformat(pins["expires_at"]),
            "credential bundle is stale; issue a new generation",
        )
        return {
            "name": name,
            "uid": ref["uid"],
            "expires_at": pins["expires_at"],
            "accounts": accounts,
        }

    if obj.get("immutable"):
        return summary(obj)
    require(not obj.get("data"), "unsealed credential bundle already contains data")
    lifetime = min(1800, int((args.expires_at - clock()).total_seconds()) - 30)
    require(lifetime >= 600, "insufficient workspace lifetime for TokenRequest")
    tokens = {}
    deadlines = []
    for role, account in accounts.items():
        path = "/api/v1/namespaces/" + namespace + "/serviceaccounts/" + account["name"] + "/token"
        reply = run(
            ["create", "--raw", path, "-f", "-"],
            {
                "apiVersion": "authentication.k8s.io/v1",
                "kind": "TokenRequest",
                "spec": {"boundObjectRef": ref, "expirationSeconds": lifetime},
            },
        )
        require(
            reply["kind"] == "TokenRequest" and reply["spec"]["boundObjectRef"] == ref,
            "token binding changed",
        )
        expiry = datetime.fromisoformat(reply["status"]["expirationTimestamp"])
        require(
            clock() < expiry <= args.expires_at
            and (expiry - clock()).total_seconds() <= lifetime + 30,
            "token lifetime changed",
        )
        deadlines.append(expiry)
        tokens[role] = reply["status"]["token"]
        after = run(["get", "serviceaccount", account["name"]])["metadata"]
        require(
            after["uid"] == account["uid"] and not after.get("deletionTimestamp"),
            "account replaced",
        )
    require(target == current(), "S1 request changed during issue")
    context = "runtime-management"
    kubeconfig = {
        "apiVersion": "v1",
        "kind": "Config",
        "current-context": context,
        "clusters": [
            {
                "name": "local",
                "cluster": {
                    "server": "https://kubernetes.default.svc:443",
                    "certificate-authority-data": encode(ca),
                },
            }
        ],
        "contexts": [
            {
                "name": context,
                "context": {"cluster": "local", "user": "management", "namespace": namespace},
            }
        ],
        "users": [{"name": "management", "user": {"token": tokens["management"]}}],
    }
    pins = {
        "binding": binding,
        "namespace": namespace,
        "accounts": accounts,
        "request_uid": str(args.request_uid),
        "request": target,
        "expires_at": min(deadlines).isoformat(),
        "secret_uid": ref["uid"],
    }
    if request_name != "gp-s1-" + str(args.deployment):
        pins["request_name"] = request_name
    data = {
        "management.kubeconfig": encode(wire(kubeconfig)),
        "observer.token": encode(tokens["observer"].encode()),
        "access.json": encode(wire(pins)),
    }
    patch = [
        {"op": "test", "path": "/metadata/uid", "value": ref["uid"]},
        {"op": "test", "path": "/metadata/resourceVersion", "value": meta["resourceVersion"]},
        {"op": "add", "path": "/data", "value": data},
        {"op": "add", "path": "/immutable", "value": True},
    ]
    return summary(run(["patch", "secret", name, "--type=json", "--patch-file=/dev/stdin"], patch))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kubeconfig", required=True, type=Path)
    for flag in ("namespace", "release", "workload-namespace"):
        parser.add_argument("--" + flag, required=True)
    for flag in ("generation", "request-uid", "scope", "deployment"):
        parser.add_argument("--" + flag, type=UUID, required=True)
    parser.add_argument("--expires-at", type=datetime.fromisoformat, required=True)
    args = parser.parse_args()

    def run(cmd, body=None):
        argv = [
            "kubectl",
            "--request-timeout=12s",
            "--kubeconfig",
            str(args.kubeconfig),
            "-n",
            args.namespace,
            *cmd,
        ]
        if "--raw" not in cmd:
            argv += ["-o", "json"]
        response = subprocess.run(
            argv, input=wire(body) if body is not None else None, capture_output=True, timeout=20
        )
        require(response.returncode == 0, "Kubernetes request failed: " + " ".join(cmd[:2]))
        return json.loads(response.stdout) if response.stdout.strip() else None

    print(json.dumps(issue(args, run)))


if __name__ == "__main__":
    main()
