"""Bounded public-JWKS rotation with exact Secret and Pod identities."""

import base64
import json
import subprocess
from copy import deepcopy
from types import SimpleNamespace
from uuid import uuid4

import pytest

from scripts import rotate_release_pilot_oidc as rotate


def encoded(value):
    return base64.b64encode(value).decode()


class FakeKubernetes:
    def __init__(self, namespace="gpu-platform-pilot-release-v0235"):
        self.cluster_uid = str(uuid4())
        self.namespace_uid = str(uuid4())
        self.secret_uid = str(uuid4())
        self.deployment_uid = str(uuid4())
        self.replicaset_uid = str(uuid4())
        self.replicaset_name = "pilot-oidc-fixture"
        self.old_pod_uid = str(uuid4())
        self.new_pod_uid = str(uuid4())
        self.namespace = namespace
        self.secret = {
            "apiVersion": "v1",
            "kind": "Secret",
            "metadata": {
                "name": rotate.SECRET_NAME,
                "namespace": self.namespace,
                "uid": self.secret_uid,
                "resourceVersion": "41",
                "labels": {"app": "identity"},
            },
            "type": "Opaque",
            "data": {
                "jwks.json": encoded(
                    b'{"keys":[{"alg":"RS256","e":"AQAB","key_ops":["verify"],'
                    b'"kid":"old","kty":"RSA","n":"old","use":"sig"}]}'
                ),
                "tls.crt": encoded(b"certificate"),
                "tls.key": encoded(b"private tls key"),
            },
        }
        self.deployment = {
            "apiVersion": "apps/v1",
            "kind": "Deployment",
            "metadata": {
                "name": rotate.DEPLOYMENT_NAME,
                "namespace": self.namespace,
                "uid": self.deployment_uid,
                "resourceVersion": "72",
            },
            "spec": {
                "replicas": 1,
                "selector": {"matchLabels": {"app.kubernetes.io/component": "identity"}},
                "template": {
                    "metadata": {"labels": {"app.kubernetes.io/component": "identity"}},
                    "spec": {"containers": [{"name": "issuer", "image": "pilot:fixed"}]},
                },
            },
        }
        self.replicaset = {
            "apiVersion": "apps/v1",
            "kind": "ReplicaSet",
            "metadata": {
                "name": self.replicaset_name,
                "namespace": self.namespace,
                "uid": self.replicaset_uid,
                "ownerReferences": [
                    {
                        "apiVersion": "apps/v1",
                        "kind": "Deployment",
                        "name": rotate.DEPLOYMENT_NAME,
                        "uid": self.deployment_uid,
                        "controller": True,
                    }
                ],
            },
            "spec": {"replicas": 1, "selector": {"matchLabels": {"app": "identity"}}},
        }
        self.pods = [self.pod("pilot-oidc-old", self.old_pod_uid)]
        self.replace_calls = 0
        self.delete_calls = 0
        self.fail_after_replace = False
        self.fail_after_delete = False

    def pod(self, name, uid):
        return {
            "metadata": {
                "name": name,
                "uid": uid,
                "labels": {"app.kubernetes.io/component": "identity"},
                "ownerReferences": [
                    {
                        "apiVersion": "apps/v1",
                        "kind": "ReplicaSet",
                        "name": self.replicaset_name,
                        "uid": self.replicaset_uid,
                        "controller": True,
                    }
                ],
            },
            "status": {
                "phase": "Running",
                "containerStatuses": [{"name": "issuer", "ready": True, "restartCount": 0}],
            },
        }

    @staticmethod
    def completed(stdout=b"", *, text=False):
        if text:
            stdout = stdout.decode() if isinstance(stdout, bytes) else stdout
            return SimpleNamespace(returncode=0, stdout=stdout, stderr="")
        return SimpleNamespace(returncode=0, stdout=stdout, stderr=b"")

    def __call__(self, command, **kwargs):
        text = kwargs.get("text", False)
        if "auth" in command and "whoami" in command:
            return self.completed(
                json.dumps(
                    {
                        "apiVersion": "authentication.k8s.io/v1",
                        "kind": "SelfSubjectReview",
                        "status": {"userInfo": {"username": "cluster-owner"}},
                    }
                ).encode(),
                text=text,
            )
        if "get" in command and "--raw" in command:
            path = command[command.index("--raw") + 1]
            if path == rotate.CLUSTER_PATH:
                value = {
                    "apiVersion": "v1",
                    "kind": "Namespace",
                    "metadata": {"name": "kube-system", "uid": self.cluster_uid},
                }
            elif path.endswith("/secrets/" + rotate.SECRET_NAME):
                value = self.secret
            elif path.endswith("/deployments/" + rotate.DEPLOYMENT_NAME):
                value = self.deployment
            elif "/replicasets/" in path:
                value = self.replicaset
            elif "pods?labelSelector=" in path:
                value = {"apiVersion": "v1", "kind": "PodList", "items": self.pods}
            else:
                value = {
                    "apiVersion": "v1",
                    "kind": "Namespace",
                    "metadata": {"name": self.namespace, "uid": self.namespace_uid},
                }
            return self.completed(json.dumps(value).encode(), text=text)
        if "replace" in command:
            value = json.loads(kwargs["input"])
            assert value["metadata"]["uid"] == self.secret_uid
            assert (
                value["metadata"]["resourceVersion"] == self.secret["metadata"]["resourceVersion"]
            )
            if "--dry-run=server" not in command:
                self.replace_calls += 1
                value["metadata"]["resourceVersion"] = str(
                    int(self.secret["metadata"]["resourceVersion"]) + 1
                )
                self.secret = value
                if self.fail_after_replace:
                    self.fail_after_replace = False
                    raise subprocess.TimeoutExpired(command, 20)
            return self.completed(b"secret/pilot-oidc-material\n", text=text)
        if "delete" in command and "--raw" in command:
            request = json.loads(kwargs["input"])
            assert request["preconditions"]["uid"] == self.old_pod_uid
            self.delete_calls += 1
            self.pods = [self.pod("pilot-oidc-new", self.new_pod_uid)]
            if self.fail_after_delete:
                self.fail_after_delete = False
                raise subprocess.TimeoutExpired(command, 20)
            return self.completed(b'{"kind":"Pod"}', text=text)
        raise AssertionError(command)


def private_inputs(tmp_path):
    private = tmp_path / "private"
    private.mkdir(mode=0o700)
    kubeconfig = private / "kubeconfig"
    kubeconfig.write_text("private credential")
    kubeconfig.chmod(0o600)
    return private, kubeconfig


def prepare_args(private, kubeconfig, fake):
    return SimpleNamespace(
        directory=private / "rotation",
        kubeconfig=kubeconfig,
        namespace=fake.namespace,
        expected_namespace_uid=fake.namespace_uid,
        expected_cluster_uid=fake.cluster_uid,
        expected_secret_uid=fake.secret_uid,
        expected_deployment_uid=fake.deployment_uid,
        expected_subject="cluster-owner",
        issuer=f"https://pilot-issuer.{fake.namespace}.invalid",
        audience="gpu-platform-api",
        ttl_seconds=3600,
    )


def execute_args(private, kubeconfig, *, dry_run=False):
    return SimpleNamespace(
        directory=private / "rotation",
        kubeconfig=kubeconfig,
        poll_attempts=3,
        poll_interval=0,
        dry_run=dry_run,
        apply=not dry_run,
    )


def test_prepare_dry_run_apply_preserves_tls_and_private_tokens(tmp_path):
    private, kubeconfig = private_inputs(tmp_path)
    fake = FakeKubernetes()
    before = deepcopy(fake.secret["data"])
    prepared = rotate.prepare(prepare_args(private, kubeconfig, fake), runner=fake)
    assert prepared["cluster_mutation_performed"] is False
    directory = private / "rotation"
    for name in (
        rotate.PLAN_FILE,
        rotate.JWKS_FILE,
        rotate.OPERATOR_TOKEN_FILE,
        rotate.USER_TOKEN_FILE,
    ):
        assert (directory / name).stat().st_mode & 0o777 == 0o600
    plan_raw = (directory / rotate.PLAN_FILE).read_text()
    assert (directory / rotate.OPERATOR_TOKEN_FILE).read_text() not in plan_raw
    assert b"private tls key" not in (directory / rotate.JWKS_FILE).read_bytes()

    dry = rotate.execute(execute_args(private, kubeconfig, dry_run=True), runner=fake)
    assert dry["cluster_mutation_performed"] is False
    assert fake.replace_calls == 0 and fake.delete_calls == 0
    assert rotate.verify(SimpleNamespace(directory=directory))["receipt_present"] is False

    result = rotate.execute(execute_args(private, kubeconfig), runner=fake)
    assert result["accepted"] is True
    assert fake.replace_calls == 1 and fake.delete_calls == 1
    assert fake.secret["data"]["tls.crt"] == before["tls.crt"]
    assert fake.secret["data"]["tls.key"] == before["tls.key"]
    jwks = json.loads(base64.b64decode(fake.secret["data"]["jwks.json"]))
    assert set(jwks["keys"][0]).isdisjoint(rotate.PRIVATE_JWK)
    assert rotate.verify(SimpleNamespace(directory=directory))["accepted"] is True


@pytest.mark.parametrize("fault", ["replace", "delete"])
def test_response_loss_restarts_from_observed_secret_and_pod(tmp_path, fault):
    private, kubeconfig = private_inputs(tmp_path)
    fake = FakeKubernetes()
    rotate.prepare(prepare_args(private, kubeconfig, fake), runner=fake)
    setattr(fake, f"fail_after_{fault}", True)

    with pytest.raises(ValueError, match="PilotOidcKubernetesUnavailable"):
        rotate.execute(execute_args(private, kubeconfig), runner=fake)
    result = rotate.execute(execute_args(private, kubeconfig), runner=fake)
    assert result["accepted"] is True
    assert fake.replace_calls == 1
    assert fake.delete_calls == 1


def test_secret_tls_or_deployment_drift_fails_before_mutation(tmp_path):
    private, kubeconfig = private_inputs(tmp_path)
    fake = FakeKubernetes()
    rotate.prepare(prepare_args(private, kubeconfig, fake), runner=fake)
    fake.secret["data"]["tls.key"] = encoded(b"replacement key")

    with pytest.raises(ValueError, match="PilotOidcSecretChanged"):
        rotate.execute(execute_args(private, kubeconfig), runner=fake)
    assert fake.replace_calls == 0 and fake.delete_calls == 0


def test_foreign_ready_pod_is_rejected_before_secret_mutation(tmp_path):
    private, kubeconfig = private_inputs(tmp_path)
    fake = FakeKubernetes()
    rotate.prepare(prepare_args(private, kubeconfig, fake), runner=fake)
    fake.pods[0]["metadata"]["ownerReferences"][0]["uid"] = str(uuid4())

    with pytest.raises(ValueError, match="PilotOidcPodChanged"):
        rotate.execute(execute_args(private, kubeconfig), runner=fake)
    assert fake.replace_calls == 0 and fake.delete_calls == 0


def test_ready_existing_issuer_can_rotate_after_a_container_reload(tmp_path):
    private, kubeconfig = private_inputs(tmp_path)
    fake = FakeKubernetes()
    (container,) = fake.pods[0]["status"]["containerStatuses"]
    container.update(restartCount=1, state={"running": {}})
    rotate.prepare(prepare_args(private, kubeconfig, fake), runner=fake)
    rotate.execute(execute_args(private, kubeconfig), runner=fake)
    assert not rotate._ready_pod(
        {
            "metadata": {"name": "replacement", "uid": fake.new_pod_uid},
            "status": {"phase": "Running", "containerStatuses": [container]},
        }
    )


def test_meter_publisher_tokens_are_separate_and_cannot_be_exchanged(tmp_path):
    private, kubeconfig = private_inputs(tmp_path)
    fake = FakeKubernetes(namespace=rotate.REVIEWER_NAMESPACE)
    args = prepare_args(private, kubeconfig, fake)
    args.include_meter_publishers = True
    rotate.prepare(args, runner=fake)
    directory = args.directory
    usage = directory / "usage-publisher.token"
    release = directory / "release-publisher.token"
    assert usage.stat().st_mode & 0o777 == release.stat().st_mode & 0o777 == 0o600
    assert usage.read_bytes() != release.read_bytes()
    assert rotate.verify(SimpleNamespace(directory=directory))["receipt_present"] is False
    usage.write_bytes(release.read_bytes())
    with pytest.raises(ValueError, match="PilotOidcMeterPlanInvalid"):
        rotate.verify(SimpleNamespace(directory=directory))


def test_meter_publisher_tokens_restricted_to_pilot_namespace(tmp_path):
    private, kubeconfig = private_inputs(tmp_path)
    fake = FakeKubernetes()
    args = prepare_args(private, kubeconfig, fake)
    args.include_meter_publishers = True
    with pytest.raises(ValueError, match="PilotOidcMeterPlanInvalid"):
        rotate.prepare(args, runner=fake)
    assert not args.directory.exists()
