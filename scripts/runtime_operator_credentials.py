"""Issue one Kubernetes executor token for the currently approved account."""

import copy
import hashlib
from datetime import UTC, datetime, timedelta

from gpu_platform_agent.strict_json import decode_json
from gpu_platform_evidence import canonical

from scripts.runtime_operator_native_session import BootstrapCredentials, check

TOKEN_REQUEST = "authentication.k8s.io/v1"
TOKEN_SECONDS = 1800


class BootstrapIssuer:
    def __init__(self, read_object, token_request, current, bootstrap, operator, native_ca):
        self.read_object = read_object
        self.token_request = token_request
        self.current = current
        self.bootstrap = bootstrap
        self.operator = operator
        self.native_ca = native_ca
        self.attempted = False

    def __call__(self, placement, executor):
        check(not self.attempted)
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
        check(min(bootstrap_expiry, operator_expiry, placement.runtime.expires_at) > now)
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
        return BootstrapCredentials(
            bootstrap_ca,
            bootstrap_token,
            operator_token,
            native_ca,
            response["status"]["token"],
            min(bootstrap_expiry, operator_expiry, expiry),
        )


def request_token(kube, path, body):
    """Use the existing kubeconfig FD and its authenticated kubectl runner."""
    raw = kube._run(["create", "--raw", path, "-f", "-"], body=canonical(body))
    return decode_json(raw, "native TokenRequest")


def check_ca(raw, expected):
    check(hashlib.sha256(raw).hexdigest() == expected)
    return raw
