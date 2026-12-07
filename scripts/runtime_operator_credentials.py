"""Issue one Kubernetes executor token for the currently approved account."""

import copy
import hashlib
import json
import ssl
import urllib.request
from datetime import UTC, datetime, timedelta
from urllib.parse import urlsplit

from gpu_platform_agent.kubernetes_http import NoRedirect
from gpu_platform_agent.pinned_https import PinnedHTTPSHandler
from gpu_platform_agent.strict_json import decode_json
from gpu_platform_evidence import canonical

from scripts.runtime_operator_native_session import BootstrapCredentials, check

TOKEN_REQUEST = "authentication.k8s.io/v1"
TOKEN_SECONDS = 1800


class NodeOwnedBootstrapRequired(ValueError):
    """The node service has no original-session credential provider."""


class BootstrapIssuer:
    def __init__(self, read_object, token_request, current, bootstrap, operator, native_ca):
        self.read_object = read_object
        self.token_request = token_request
        self.current = current
        self.bootstrap = bootstrap
        self.operator = operator
        self.native_ca = native_ca
        self.attempted = False

    def require_source(self):
        if self.bootstrap is None:
            raise NodeOwnedBootstrapRequired("NodeOwnedBootstrapRequired")

    def __call__(self, placement, executor):
        check(not self.attempted)
        self.require_source()
        namespace = placement.runtime.namespace.name
        namespace_path = "/api/v1/namespaces/" + namespace
        account_path = namespace_path + "/serviceaccounts/" + executor.name
        check(self.current(placement, executor) is True)
        native_ca = self.native_ca()
        root_ca = self.read_object(namespace_path + "/configmaps/kube-root-ca.crt")
        check(
            root_ca["kind"] == "ConfigMap"
            and root_ca["metadata"]["name"] == "kube-root-ca.crt"
            and root_ca["metadata"]["namespace"] == namespace
            and not root_ca["metadata"].get("deletionTimestamp")
            and root_ca["data"]["ca.crt"].encode() == native_ca
        )
        bootstrap_ca, bootstrap_token, bootstrap_expiry = self.bootstrap()
        operator_token, operator_expiry = self.operator()
        now = datetime.now(UTC)
        check(min(operator_expiry, placement.runtime.expires_at) > now)
        check(bootstrap_expiry > now)
        check(self.current(placement, executor) is True)
        self.attempted = True
        body = dict(
            apiVersion=TOKEN_REQUEST,
            kind="TokenRequest",
            spec=dict(expirationSeconds=TOKEN_SECONDS),
        )
        response = self.token_request(account_path + "/token", copy.deepcopy(body))
        check(response["apiVersion"] == TOKEN_REQUEST and response["kind"] == "TokenRequest")
        metadata = response.get("metadata", {})
        check(metadata.get("name", executor.name) == executor.name)
        check(metadata.get("namespace", namespace) == namespace)
        expiry = datetime.fromisoformat(response["status"]["expirationTimestamp"])
        check(datetime.now(UTC) < expiry <= now + timedelta(seconds=TOKEN_SECONDS + 30))
        check(self.current(placement, executor) is True)
        native_token = response["status"]["token"]
        check(bootstrap_token != native_token)
        return BootstrapCredentials(
            bootstrap_ca,
            bootstrap_token,
            operator_token,
            native_ca,
            native_token,
            min(bootstrap_expiry, operator_expiry, expiry),
        )


def request_token(kube, path, body):
    """Use the existing kubeconfig FD and its authenticated kubectl runner."""
    raw = kube._run(["create", "--raw", path, "-f", "-"], body=canonical(body))
    return decode_json(raw, "native TokenRequest")


def check_ca(raw, expected):
    check(hashlib.sha256(raw).hexdigest() == expected)
    return raw


class ExecutorBootstrapAccessDenied(ValueError):
    """A shared executor cannot satisfy both bootstrap and native access checks."""

    def __init__(self, namespace, *, can_create):
        super().__init__(namespace)
        self.can_create = can_create

    def diagnostic(self):
        return {
            "state": "BootstrapIdentityConflict",
            "namespace": str(self),
            "resource": "pods",
            "verb": "create",
            "executor_allowed": self.can_create,
            "bootstrap_requires": True,
            "native_executor_requires": False,
        }


def review_identity(post, subject, uid):
    identity = post(
        "/apis/authentication.k8s.io/v1/selfsubjectreviews",
        {"apiVersion": "authentication.k8s.io/v1", "kind": "SelfSubjectReview"},
    )
    user = identity["status"]["userInfo"]
    check(user["username"] == subject and user["uid"] == uid)
    return user


def review_access(post, namespace, verb, resource, name=None):
    attributes = {"namespace": namespace, "verb": verb, "resource": resource}
    if name is not None:
        attributes["name"] = name
    review = post(
        "/apis/authorization.k8s.io/v1/selfsubjectaccessreviews",
        {
            "apiVersion": "authorization.k8s.io/v1",
            "kind": "SelfSubjectAccessReview",
            "spec": {"resourceAttributes": attributes},
        },
    )
    check(review["spec"]["resourceAttributes"] == attributes)
    status = review["status"]
    check(not status.get("evaluationError") and type(status.get("allowed")) is bool)
    check(not (status["allowed"] and status.get("denied")))
    return status["allowed"]


def starter_access(post, starter, executor, namespace):
    check(starter["subject"].startswith("system:serviceaccount:" + namespace + ":"))
    check(starter["subject"] != executor["subject"] and starter["uid"] != executor["uid"])
    review_identity(post, starter["subject"], starter["uid"])
    return review_access(post, namespace, "create", "pods")


def review_executor(post, subject, uid, namespace, *, s1_name=None):
    review_identity(post, subject, uid)
    can_create = review_access(post, namespace, "create", "pods")
    if s1_name is None:
        # The legacy host-session protocol still uses one subject for both roles.
        raise ExecutorBootstrapAccessDenied(namespace, can_create=can_create)
    check(
        not can_create
        and review_access(post, namespace, "get", "configmaps", s1_name)
        and not review_access(post, namespace, "patch", "configmaps", s1_name)
        and not review_access(post, namespace, "update", "configmaps", s1_name)
    )
    return {"subject": subject, "uid": uid, "s1_name": s1_name, "system_pod_create": False}


def preflight_executor(kube, account, namespace, native, ca, system_namespaces, *, s1_name=None):
    origin = urlsplit(native["server"])
    check(
        origin.scheme == "https"
        and origin.hostname
        and origin.username is None
        and origin.password is None
        and origin.path in {"", "/"}
        and not origin.query
        and not origin.fragment
    )
    path = "/api/v1/namespaces/" + namespace + "/serviceaccounts/" + account["name"]
    before = kube.get(path)["metadata"]
    check(before["uid"] == account["uid"] and not before.get("deletionTimestamp"))
    reply = request_token(
        kube,
        path + "/token",
        {"apiVersion": TOKEN_REQUEST, "kind": "TokenRequest", "spec": {"expirationSeconds": 600}},
    )
    check(reply["kind"] == "TokenRequest" and reply["apiVersion"] == TOKEN_REQUEST)
    now = datetime.now(UTC)
    check(
        now
        < datetime.fromisoformat(reply["status"]["expirationTimestamp"])
        <= now + timedelta(seconds=630)
    )
    after = kube.get(path)["metadata"]
    check(after["uid"] == before["uid"] and not after.get("deletionTimestamp"))
    context = ssl.create_default_context(cadata=check_ca(ca, native["ca_sha256"]).decode("ascii"))
    client = urllib.request.build_opener(
        urllib.request.ProxyHandler({}),
        NoRedirect(),
        PinnedHTTPSHandler(context, native["connect_address"]),
    )

    def post(path, body):
        req = urllib.request.Request(
            native["server"].rstrip("/") + path,
            data=json.dumps(body).encode(),
            headers={
                "Content-Type": "application/json",
                "Authorization": "Bearer " + reply["status"]["token"],
            },
        )
        with client.open(req, timeout=5) as response:
            data = response.read(65537)
            check(len(data) <= 65536)
            return decode_json(data, "executor self review")

    check(bool(system_namespaces))
    reviewed = {}
    for system_namespace in sorted(system_namespaces):
        reviewed[system_namespace] = review_executor(
            post,
            "system:serviceaccount:" + namespace + ":" + account["name"],
            before["uid"],
            system_namespace,
            s1_name=s1_name,
        )
    return reviewed
