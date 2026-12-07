"""Rotate the bounded pilot OIDC public JWKS without exporting cluster secrets."""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID, uuid4

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gpu_platform_evidence import canonical, digest  # noqa: E402

from scripts.exact_artifact_files import private_fd, read_private  # noqa: E402
from scripts.run_release_pilot_scope_operator import (  # noqa: E402
    CLUSTER_PATH,
    _existing_directory,
    _fd_identity,
    _new_directory,
    _unique_json,
    _whoami,
    _write_new,
)

CONTRACT = "gpu-platform-release-pilot-oidc-rotation-plan/v1"
RECEIPT_CONTRACT = "gpu-platform-release-pilot-oidc-rotation-receipt/v1"
SECRET_NAME = "pilot-oidc-material"
DEPLOYMENT_NAME = "pilot-oidc"
PLAN_FILE = "plan.json"
JWKS_FILE = "jwks.json"
OPERATOR_TOKEN_FILE = "operator.token"
USER_TOKEN_FILE = "user.token"
REVIEWER_TOKEN_FILE = "incident-reviewer.token"
REVIEWER_SUBJECT = "pilot-incident-reviewer-20261105-subject"
REVIEWER_NAMESPACE = "gpu-platform-pilot-release-v0829-r2"
METER_SUBJECTS = {
    "usage": "pilot-usage-publisher-subject",
    "release": "pilot-release-publisher-subject",
}
RECEIPT_FILE = "receipt.json"
MAX_RESPONSE = 4 * 1024 * 1024
MAX_PRIVATE = 1024 * 1024
PRIVATE_JWK = {"d", "p", "q", "dp", "dq", "qi", "oth", "k"}
NAMESPACE = re.compile(r"^[a-z0-9](?:[-a-z0-9]{0,61}[a-z0-9])?$")

PLAN_KEYS = {
    "contract",
    "namespace",
    "namespace_uid",
    "cluster_uid",
    "expected_subject",
    "secret_uid",
    "secret_resource_version",
    "secret_data_sha256",
    "tls_certificate_sha256",
    "tls_key_sha256",
    "current_jwks_sha256",
    "desired_jwks_sha256",
    "deployment_uid",
    "deployment_spec_sha256",
    "replicaset_name",
    "replicaset_uid",
    "replicaset_spec_sha256",
    "old_pod_name",
    "old_pod_uid",
    "issuer",
    "audience",
    "kid",
    "issued_at",
    "expires_at",
    "operator_token_sha256",
    "user_token_sha256",
    "prepared_at",
    "descriptor_sha256",
}


def _check(condition, code):
    if not condition:
        raise ValueError(code)


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _write_raw_new(path, raw):
    descriptor = os.open(
        path,
        os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
        0o600,
    )
    try:
        offset = 0
        while offset < len(raw):
            written = os.write(descriptor, raw[offset:])
            _check(written > 0, "PilotOidcWriteFailed")
            offset += written
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _decode(data, name):
    try:
        return base64.b64decode(data[name], validate=True)
    except (KeyError, TypeError, ValueError):
        raise ValueError("PilotOidcSecretInvalid") from None


def _public_jwks(raw):
    value = _unique_json(raw, "PilotOidcJwksInvalid")
    keys = value.get("keys")
    _check(isinstance(keys, list) and len(keys) == 1, "PilotOidcJwksInvalid")
    key = keys[0]
    _check(
        isinstance(key, dict)
        and key.get("kty") == "RSA"
        and key.get("alg") == "RS256"
        and key.get("use") == "sig"
        and key.get("key_ops") == ["verify"]
        and isinstance(key.get("kid"), str)
        and key.get("kid")
        and not PRIVATE_JWK.intersection(key),
        "PilotOidcJwksInvalid",
    )
    return value


def _secret(value, plan=None):
    metadata = value.get("metadata", {})
    data = value.get("data")
    _check(
        value.get("apiVersion") == "v1"
        and value.get("kind") == "Secret"
        and value.get("type") == "Opaque"
        and metadata.get("name") == SECRET_NAME
        and isinstance(metadata.get("resourceVersion"), str)
        and not metadata.get("deletionTimestamp")
        and isinstance(data, dict)
        and set(data) == {"jwks.json", "tls.crt", "tls.key"},
        "PilotOidcSecretInvalid",
    )
    jwks = _decode(data, "jwks.json")
    _public_jwks(jwks)
    result = {
        "uid": metadata.get("uid"),
        "resource_version": metadata["resourceVersion"],
        "data_sha256": digest(data),
        "tls_certificate_sha256": _sha(_decode(data, "tls.crt")),
        "tls_key_sha256": _sha(_decode(data, "tls.key")),
        "jwks_sha256": _sha(jwks),
    }
    if plan is not None:
        _check(
            result["uid"] == plan["secret_uid"]
            and result["tls_certificate_sha256"] == plan["tls_certificate_sha256"]
            and result["tls_key_sha256"] == plan["tls_key_sha256"],
            "PilotOidcSecretChanged",
        )
    return result


def _deployment(value, plan=None):
    metadata = value.get("metadata", {})
    _check(
        value.get("apiVersion") == "apps/v1"
        and value.get("kind") == "Deployment"
        and metadata.get("name") == DEPLOYMENT_NAME
        and not metadata.get("deletionTimestamp")
        and isinstance(value.get("spec"), dict),
        "PilotOidcDeploymentInvalid",
    )
    result = {"uid": metadata.get("uid"), "spec_sha256": digest(value["spec"])}
    if plan is not None:
        _check(
            result["uid"] == plan["deployment_uid"]
            and result["spec_sha256"] == plan["deployment_spec_sha256"],
            "PilotOidcDeploymentChanged",
        )
    return result


def _ready_pod(value, *, existing=False):
    metadata = value.get("metadata", {})
    statuses = value.get("status", {}).get("containerStatuses", [])
    return (
        not metadata.get("deletionTimestamp")
        and isinstance(metadata.get("name"), str)
        and isinstance(metadata.get("uid"), str)
        and value.get("status", {}).get("phase") == "Running"
        and statuses
        and all(
            item.get("ready") is True
            and type(item.get("restartCount")) is int
            and (
                item["restartCount"] == 0
                or (existing and item["restartCount"] > 0 and "running" in item.get("state", {}))
            )
            for item in statuses
        )
    )


def _controller(value, kind, code):
    references = value.get("metadata", {}).get("ownerReferences", [])
    owners = [
        item
        for item in references
        if item.get("controller") is True
        and item.get("apiVersion") == "apps/v1"
        and item.get("kind") == kind
    ]
    _check(len(owners) == 1, code)
    owner = owners[0]
    UUID(owner.get("uid", ""))
    _check(isinstance(owner.get("name"), str) and owner["name"], code)
    return owner


def _replicaset(value, deployment_uid, plan=None):
    metadata = value.get("metadata", {})
    owner = _controller(value, "Deployment", "PilotOidcReplicaSetInvalid")
    _check(
        value.get("apiVersion") == "apps/v1"
        and value.get("kind") == "ReplicaSet"
        and isinstance(metadata.get("name"), str)
        and isinstance(metadata.get("uid"), str)
        and not metadata.get("deletionTimestamp")
        and owner.get("name") == DEPLOYMENT_NAME
        and owner.get("uid") == str(deployment_uid),
        "PilotOidcReplicaSetInvalid",
    )
    result = {
        "name": metadata["name"],
        "uid": metadata["uid"],
        "spec_sha256": digest(value.get("spec")),
    }
    if plan is not None:
        _check(
            result["name"] == plan["replicaset_name"]
            and result["uid"] == plan["replicaset_uid"]
            and result["spec_sha256"] == plan["replicaset_spec_sha256"],
            "PilotOidcReplicaSetChanged",
        )
    return result


def _pod_owned(value, replicaset_uid):
    try:
        return _controller(value, "ReplicaSet", "PilotOidcPodOwnerInvalid")["uid"] == str(
            replicaset_uid
        )
    except (KeyError, TypeError, ValueError):
        return False


def _pods(value):
    _check(
        value.get("apiVersion") == "v1"
        and value.get("kind") == "PodList"
        and isinstance(value.get("items"), list),
        "PilotOidcPodsInvalid",
    )
    return value["items"]


class Kubernetes:
    def __init__(self, kubeconfig, subject, cluster_uid, *, runner=subprocess.run):
        self.runner = runner
        self.fd, _ = private_fd(kubeconfig, maximum=MAX_PRIVATE)
        self.identity = _fd_identity(self.fd)
        try:
            self.subject = _whoami(self.fd, subject, runner=runner)
            self._current()
            cluster = self.get(CLUSTER_PATH)
            _check(
                cluster.get("metadata", {}).get("uid") == str(cluster_uid)
                and not cluster.get("metadata", {}).get("deletionTimestamp"),
                "PilotOidcClusterChanged",
            )
        except BaseException:
            self.close()
            raise

    def _current(self):
        _check(_fd_identity(self.fd) == self.identity, "PilotOidcCredentialChanged")

    def _run(self, args, *, body=None, expected=None):
        self._current()
        try:
            result = self.runner(
                [
                    "kubectl",
                    "--kubeconfig",
                    f"/proc/self/fd/{self.fd}",
                    "--request-timeout=10s",
                    *args,
                ],
                input=body,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=20,
                check=False,
                pass_fds=(self.fd,),
            )
        except (OSError, subprocess.TimeoutExpired):
            raise ValueError("PilotOidcKubernetesUnavailable") from None
        self._current()
        _check(
            result.returncode == 0 and len(result.stdout) <= MAX_RESPONSE,
            "PilotOidcKubernetesUnavailable",
        )
        if expected is not None:
            _check(result.stdout == expected, "PilotOidcKubernetesResponseInvalid")
        return result.stdout

    def get(self, path):
        return _unique_json(self._run(["get", "--raw", path]), "PilotOidcKubernetesResponseInvalid")

    def replace_secret(self, value, *, dry_run):
        args = ["replace", "--validate=strict", "-o", "name"]
        if dry_run:
            args.append("--dry-run=server")
        args.extend(["-f", "-"])
        self._run(args, body=canonical(value), expected=f"secret/{SECRET_NAME}\n".encode())

    def delete_pod(self, namespace, name, uid):
        path = f"/api/v1/namespaces/{namespace}/pods/{name}"
        body = canonical(
            {
                "apiVersion": "v1",
                "kind": "DeleteOptions",
                "preconditions": {"uid": uid},
                "propagationPolicy": "Background",
            }
        )
        self._run(["delete", "--raw", path, "-f", "-", "--wait=false"], body=body)

    def close(self):
        if hasattr(self, "fd"):
            os.close(self.fd)
            del self.fd


def _paths(namespace):
    return {
        "namespace": f"/api/v1/namespaces/{namespace}",
        "secret": f"/api/v1/namespaces/{namespace}/secrets/{SECRET_NAME}",
        "deployment": (f"/apis/apps/v1/namespaces/{namespace}/deployments/{DEPLOYMENT_NAME}"),
        "pods": (
            f"/api/v1/namespaces/{namespace}/pods?"
            "labelSelector=app.kubernetes.io%2Fcomponent%3Didentity"
        ),
    }


def _plan(directory):
    value = _unique_json(
        read_private(directory / PLAN_FILE, maximum=MAX_PRIVATE), "PilotOidcPlanInvalid"
    )
    _check(
        PLAN_KEYS <= set(value) <= PLAN_KEYS | {"reviewer_token_sha256", "meter_token_sha256"}
        and value.get("contract") == CONTRACT
        and value.get("descriptor_sha256")
        == digest({key: item for key, item in value.items() if key != "descriptor_sha256"}),
        "PilotOidcPlanInvalid",
    )
    for key in (
        "namespace_uid",
        "cluster_uid",
        "secret_uid",
        "deployment_uid",
        "replicaset_uid",
        "old_pod_uid",
    ):
        UUID(value[key])
    jwks = read_private(directory / JWKS_FILE, maximum=MAX_PRIVATE)
    _public_jwks(jwks)
    operator = read_private(directory / OPERATOR_TOKEN_FILE, maximum=MAX_PRIVATE)
    user = read_private(directory / USER_TOKEN_FILE, maximum=MAX_PRIVATE)
    _check(
        _sha(jwks) == value["desired_jwks_sha256"]
        and _sha(operator) == value["operator_token_sha256"]
        and _sha(user) == value["user_token_sha256"],
        "PilotOidcPlanInvalid",
    )
    if "reviewer_token_sha256" in value:
        reviewer = read_private(directory / REVIEWER_TOKEN_FILE, maximum=MAX_PRIVATE)
        _check(
            value["namespace"] == REVIEWER_NAMESPACE
            and _sha(reviewer) == value["reviewer_token_sha256"],
            "PilotOidcReviewerPlanInvalid",
        )
    if "meter_token_sha256" in value:
        hashes = value["meter_token_sha256"]
        _check(
            value["namespace"] == REVIEWER_NAMESPACE
            and isinstance(hashes, dict)
            and set(hashes) == set(METER_SUBJECTS),
            "PilotOidcMeterPlanInvalid",
        )
        for role in METER_SUBJECTS:
            raw = read_private(directory / (role + "-publisher.token"), maximum=MAX_PRIVATE)
            _check(_sha(raw) == hashes[role], "PilotOidcMeterPlanInvalid")
    return value, jwks


def prepare(args, *, runner=subprocess.run, now=time.time):
    reviewer_enabled = getattr(args, "include_incident_reviewer", False)
    meter_enabled = getattr(args, "include_meter_publishers", False)
    _check(
        type(meter_enabled) is bool and (not meter_enabled or args.namespace == REVIEWER_NAMESPACE),
        "PilotOidcMeterPlanInvalid",
    )
    _check(
        type(reviewer_enabled) is bool
        and (not reviewer_enabled or args.namespace == REVIEWER_NAMESPACE),
        "PilotOidcReviewerScopeInvalid",
    )
    _check(
        isinstance(args.namespace, str)
        and NAMESPACE.fullmatch(args.namespace)
        and args.issuer == f"https://pilot-issuer.{args.namespace}.invalid"
        and args.audience == "gpu-platform-api"
        and isinstance(args.ttl_seconds, int)
        and not isinstance(args.ttl_seconds, bool)
        and 300 <= args.ttl_seconds <= 3600,
        "PilotOidcInputInvalid",
    )
    output = _new_directory(args.directory)
    kube = None
    try:
        kube = Kubernetes(
            args.kubeconfig, args.expected_subject, args.expected_cluster_uid, runner=runner
        )
        paths = _paths(args.namespace)
        namespace = kube.get(paths["namespace"])
        _check(
            namespace.get("metadata", {}).get("uid") == str(args.expected_namespace_uid)
            and not namespace.get("metadata", {}).get("deletionTimestamp"),
            "PilotOidcNamespaceChanged",
        )
        secret_value = kube.get(paths["secret"])
        secret = _secret(secret_value)
        _check(secret["uid"] == str(args.expected_secret_uid), "PilotOidcSecretChanged")
        deployment_value = kube.get(paths["deployment"])
        deployment = _deployment(deployment_value)
        _check(
            deployment["uid"] == str(args.expected_deployment_uid),
            "PilotOidcDeploymentChanged",
        )
        pods = _pods(kube.get(paths["pods"]))
        ready = [item for item in pods if _ready_pod(item, existing=True)]
        _check(len(pods) == 1 and len(ready) == 1, "PilotOidcPodNotReady")
        pod_owner = _controller(ready[0], "ReplicaSet", "PilotOidcPodOwnerInvalid")
        replicaset_value = kube.get(
            f"/apis/apps/v1/namespaces/{args.namespace}/replicasets/{pod_owner['name']}"
        )
        replicaset = _replicaset(replicaset_value, args.expected_deployment_uid)
        _check(replicaset["uid"] == pod_owner["uid"], "PilotOidcPodOwnerInvalid")

        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        kid = "pilot-" + uuid4().hex
        jwk = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key()))
        jwk.update({"kid": kid, "alg": "RS256", "use": "sig", "key_ops": ["verify"]})
        jwks = canonical({"keys": [jwk]})
        issued_at = int(now())
        expires_at = issued_at + args.ttl_seconds

        def token(subject, client_id):
            return jwt.encode(
                {
                    "iss": args.issuer,
                    "sub": subject,
                    "aud": args.audience,
                    "iat": issued_at,
                    "exp": expires_at,
                    "jti": str(uuid4()),
                    "client_id": client_id,
                },
                key,
                algorithm="RS256",
                headers={"kid": kid, "typ": "at+jwt"},
            ).encode()

        operator = token("pilot-operator-subject", "pilot-operator-cli")
        user = token("pilot-user-subject", "pilot-user-cli")
        reviewer = token(REVIEWER_SUBJECT, "pilot-operator-cli") if reviewer_enabled else None
        pod = ready[0]["metadata"]
        plan = {
            "contract": CONTRACT,
            "namespace": args.namespace,
            "namespace_uid": str(args.expected_namespace_uid),
            "cluster_uid": str(args.expected_cluster_uid),
            "expected_subject": kube.subject,
            "secret_uid": str(args.expected_secret_uid),
            "secret_resource_version": secret["resource_version"],
            "secret_data_sha256": secret["data_sha256"],
            "tls_certificate_sha256": secret["tls_certificate_sha256"],
            "tls_key_sha256": secret["tls_key_sha256"],
            "current_jwks_sha256": secret["jwks_sha256"],
            "desired_jwks_sha256": _sha(jwks),
            "deployment_uid": str(args.expected_deployment_uid),
            "deployment_spec_sha256": deployment["spec_sha256"],
            "replicaset_name": replicaset["name"],
            "replicaset_uid": replicaset["uid"],
            "replicaset_spec_sha256": replicaset["spec_sha256"],
            "old_pod_name": pod["name"],
            "old_pod_uid": pod["uid"],
            "issuer": args.issuer,
            "audience": args.audience,
            "kid": kid,
            "issued_at": issued_at,
            "expires_at": expires_at,
            "operator_token_sha256": _sha(operator),
            "user_token_sha256": _sha(user),
            "prepared_at": datetime.now(UTC).isoformat(),
        }
        if reviewer is not None:
            plan["reviewer_token_sha256"] = _sha(reviewer)
            _write_raw_new(output / REVIEWER_TOKEN_FILE, reviewer)
        if meter_enabled:
            plan["meter_token_sha256"] = {}
            for role, subject in METER_SUBJECTS.items():
                raw = token(subject, "pilot-" + role + "-publisher-cli")
                plan["meter_token_sha256"][role] = _sha(raw)
                _write_raw_new(output / (role + "-publisher.token"), raw)
        plan["descriptor_sha256"] = digest(plan)
        _write_raw_new(output / JWKS_FILE, jwks)
        _write_raw_new(output / OPERATOR_TOKEN_FILE, operator)
        _write_raw_new(output / USER_TOKEN_FILE, user)
        _write_new(output / PLAN_FILE, plan)
        directory_fd = os.open(output, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
        return {
            "contract": CONTRACT,
            "descriptor_sha256": plan["descriptor_sha256"],
            "kid": kid,
            "cluster_mutation_performed": False,
        }
    except BaseException:
        if not any(output.iterdir()):
            output.rmdir()
        raise
    finally:
        if kube is not None:
            kube.close()


def _replacement(current, plan, jwks):
    metadata = current["metadata"]
    data = dict(current["data"])
    data["jwks.json"] = base64.b64encode(jwks).decode()
    return {
        "apiVersion": "v1",
        "kind": "Secret",
        "metadata": {
            key: metadata[key]
            for key in ("name", "namespace", "uid", "resourceVersion", "labels", "annotations")
            if key in metadata
        },
        "type": "Opaque",
        "data": data,
    }


def _replacement_ready(pods, plan):
    old = [item for item in pods if item.get("metadata", {}).get("uid") == plan["old_pod_uid"]]
    new = [item for item in pods if item.get("metadata", {}).get("uid") != plan["old_pod_uid"]]
    _check(
        all(
            item.get("metadata", {}).get("deletionTimestamp")
            and _pod_owned(item, plan["replicaset_uid"])
            for item in old
        ),
        "PilotOidcOldPodRetained",
    )
    ready = [item for item in new if _ready_pod(item) and _pod_owned(item, plan["replicaset_uid"])]
    _check(len(new) <= 1 and len(ready) <= 1, "PilotOidcPodsAmbiguous")
    return ready[0] if ready else None


def execute(args, *, runner=subprocess.run, now=time.time, sleeper=time.sleep):
    _check(
        isinstance(args.poll_attempts, int)
        and not isinstance(args.poll_attempts, bool)
        and 1 <= args.poll_attempts <= 120
        and isinstance(args.poll_interval, (int, float))
        and not isinstance(args.poll_interval, bool)
        and 0 <= args.poll_interval <= 5,
        "PilotOidcPollInvalid",
    )
    directory = _existing_directory(args.directory)
    plan, jwks = _plan(directory)
    _check(not (directory / RECEIPT_FILE).exists(), "PilotOidcReceiptExists")
    _check(int(now()) + 120 < plan["expires_at"], "PilotOidcTokensTooCloseToExpiry")
    kube = Kubernetes(args.kubeconfig, plan["expected_subject"], plan["cluster_uid"], runner=runner)
    secret_mutated = False
    pod_delete_issued = False
    try:
        paths = _paths(plan["namespace"])
        namespace = kube.get(paths["namespace"])
        _check(
            namespace.get("metadata", {}).get("uid") == plan["namespace_uid"]
            and not namespace.get("metadata", {}).get("deletionTimestamp"),
            "PilotOidcNamespaceChanged",
        )
        _deployment(kube.get(paths["deployment"]), plan)
        replicaset_path = (
            f"/apis/apps/v1/namespaces/{plan['namespace']}/replicasets/" + plan["replicaset_name"]
        )
        _replicaset(kube.get(replicaset_path), plan["deployment_uid"], plan)
        current_value = kube.get(paths["secret"])
        current = _secret(current_value, plan)
        desired = current["jwks_sha256"] == plan["desired_jwks_sha256"]
        original = (
            current["resource_version"] == plan["secret_resource_version"]
            and current["data_sha256"] == plan["secret_data_sha256"]
            and current["jwks_sha256"] == plan["current_jwks_sha256"]
        )
        _check(original or desired, "PilotOidcSecretChanged")
        pods = _pods(kube.get(paths["pods"]))
        _check(
            pods
            and all(_pod_owned(item, plan["replicaset_uid"]) for item in pods)
            and all(
                item.get("metadata", {}).get("uid") != plan["old_pod_uid"]
                or item.get("metadata", {}).get("name") == plan["old_pod_name"]
                for item in pods
            ),
            "PilotOidcPodChanged",
        )
        if original:
            _check(
                len(pods) == 1
                and pods[0].get("metadata", {}).get("uid") == plan["old_pod_uid"]
                and _ready_pod(pods[0], existing=True),
                "PilotOidcPodChanged",
            )
        if args.dry_run:
            _check(original, "PilotOidcDryRunAlreadyApplied")
            kube.replace_secret(_replacement(current_value, plan, jwks), dry_run=True)
            return {
                "contract": CONTRACT,
                "descriptor_sha256": plan["descriptor_sha256"],
                "secret_mutated": False,
                "pod_delete_issued": False,
                "cluster_mutation_performed": False,
            }
        if original:
            kube.replace_secret(_replacement(current_value, plan, jwks), dry_run=False)
            secret_mutated = True
            current_value = kube.get(paths["secret"])
            current = _secret(current_value, plan)
            _check(
                current["jwks_sha256"] == plan["desired_jwks_sha256"],
                "PilotOidcSecretReplaceUnconfirmed",
            )

        pods = _pods(kube.get(paths["pods"]))
        old = [item for item in pods if item.get("metadata", {}).get("uid") == plan["old_pod_uid"]]
        if old and not old[0].get("metadata", {}).get("deletionTimestamp"):
            _check(
                old[0].get("metadata", {}).get("name") == plan["old_pod_name"]
                and _pod_owned(old[0], plan["replicaset_uid"]),
                "PilotOidcPodChanged",
            )
            kube.delete_pod(plan["namespace"], plan["old_pod_name"], plan["old_pod_uid"])
            pod_delete_issued = True

        replacement = None
        for _ in range(args.poll_attempts):
            _deployment(kube.get(paths["deployment"]), plan)
            _replicaset(kube.get(replicaset_path), plan["deployment_uid"], plan)
            replacement = _replacement_ready(_pods(kube.get(paths["pods"])), plan)
            if replacement is not None:
                break
            sleeper(args.poll_interval)
        _check(replacement is not None, "PilotOidcReplacementPodNotReady")
        assert replacement is not None
        receipt = {
            "contract": RECEIPT_CONTRACT,
            "descriptor_sha256": plan["descriptor_sha256"],
            "namespace_uid": plan["namespace_uid"],
            "cluster_uid": plan["cluster_uid"],
            "secret_uid": plan["secret_uid"],
            "deployment_uid": plan["deployment_uid"],
            "replicaset_uid": plan["replicaset_uid"],
            "old_pod_uid": plan["old_pod_uid"],
            "replacement_pod_uid": replacement["metadata"]["uid"],
            "kid": plan["kid"],
            "secret_mutated_this_run": secret_mutated,
            "pod_delete_issued_this_run": pod_delete_issued,
            "tls_preserved": True,
            "cluster_private_signing_key_stored": False,
            "completed_at": datetime.now(UTC).isoformat(),
        }
        receipt["receipt_sha256"] = digest(receipt)
        _write_new(directory / RECEIPT_FILE, receipt)
        return {
            "contract": RECEIPT_CONTRACT,
            "descriptor_sha256": plan["descriptor_sha256"],
            "receipt_sha256": receipt["receipt_sha256"],
            "replacement_pod_uid": receipt["replacement_pod_uid"],
            "accepted": True,
        }
    finally:
        kube.close()


def verify(args):
    directory = _existing_directory(args.directory)
    plan, _ = _plan(directory)
    receipt_path = directory / RECEIPT_FILE
    if not receipt_path.exists():
        return {
            "contract": CONTRACT,
            "descriptor_sha256": plan["descriptor_sha256"],
            "receipt_present": False,
        }
    receipt = _unique_json(
        read_private(receipt_path, maximum=MAX_PRIVATE), "PilotOidcReceiptInvalid"
    )
    _check(
        set(receipt)
        == {
            "contract",
            "descriptor_sha256",
            "namespace_uid",
            "cluster_uid",
            "secret_uid",
            "deployment_uid",
            "replicaset_uid",
            "old_pod_uid",
            "replacement_pod_uid",
            "kid",
            "secret_mutated_this_run",
            "pod_delete_issued_this_run",
            "tls_preserved",
            "cluster_private_signing_key_stored",
            "completed_at",
            "receipt_sha256",
        }
        and receipt["contract"] == RECEIPT_CONTRACT
        and receipt["descriptor_sha256"] == plan["descriptor_sha256"]
        and receipt["receipt_sha256"]
        == digest({key: item for key, item in receipt.items() if key != "receipt_sha256"})
        and receipt["tls_preserved"] is True
        and receipt["cluster_private_signing_key_stored"] is False,
        "PilotOidcReceiptInvalid",
    )
    return {
        "contract": RECEIPT_CONTRACT,
        "descriptor_sha256": plan["descriptor_sha256"],
        "receipt_sha256": receipt["receipt_sha256"],
        "receipt_present": True,
        "accepted": True,
    }


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="action", required=True)
    prepare_parser = sub.add_parser("prepare")
    prepare_parser.add_argument("--kubeconfig", type=Path, required=True)
    prepare_parser.add_argument("--directory", type=Path, required=True)
    prepare_parser.add_argument("--namespace", required=True)
    prepare_parser.add_argument("--expected-namespace-uid", type=UUID, required=True)
    prepare_parser.add_argument("--expected-cluster-uid", type=UUID, required=True)
    prepare_parser.add_argument("--expected-secret-uid", type=UUID, required=True)
    prepare_parser.add_argument("--expected-deployment-uid", type=UUID, required=True)
    prepare_parser.add_argument("--expected-subject", required=True)
    prepare_parser.add_argument("--issuer", required=True)
    prepare_parser.add_argument("--audience", default="gpu-platform-api")
    prepare_parser.add_argument("--ttl-seconds", type=int, choices=range(300, 3601), default=3600)
    prepare_parser.add_argument("--include-incident-reviewer", action="store_true")
    prepare_parser.add_argument("--include-meter-publishers", action="store_true")
    execute_parser = sub.add_parser("execute")
    execute_parser.add_argument("--kubeconfig", type=Path, required=True)
    execute_parser.add_argument("--directory", type=Path, required=True)
    execute_parser.add_argument("--poll-attempts", type=int, choices=range(1, 121), default=90)
    execute_parser.add_argument("--poll-interval", type=float, default=2.0)
    mode = execute_parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--apply", action="store_true")
    verify_parser = sub.add_parser("verify")
    verify_parser.add_argument("--directory", type=Path, required=True)
    args = parser.parse_args()
    try:
        actions = {"prepare": prepare, "execute": execute, "verify": verify}
        result = actions[args.action](args)
    except Exception as error:
        parser.error(type(error).__name__)
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
