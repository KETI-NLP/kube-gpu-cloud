import copy
import json
import os
import stat
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import psycopg
import pytest
from cryptography.hazmat.primitives import serialization
from gpu_platform.entrypoints.restore_database_audit import _table_state
from gpu_platform_evidence import canonical
from psycopg import sql
from psycopg.conninfo import make_conninfo
from test_prepare_release_pilot_credentials import (
    PASSWORDS,
    make_plan,
    pem_key,
)
from test_prepare_release_pilot_credentials import database as _database
from test_prepare_release_pilot_credentials import database_server as _database_server
from test_prepare_release_pilot_credentials import tls as _tls

from scripts import prepare_release_pilot_credentials as credentials
from scripts import run_release_pilot_credential_operator as operator
from scripts.release_pilot_kubernetes_bundle import _certificate

database, database_server, tls = _database, _database_server, _tls


def private(path, raw):
    path.write_bytes(raw)
    path.chmod(0o600)
    return path


def setup_plan(tls, tmp_path, *, snapshot=None, compromised=False):
    secret, rotation = make_plan(tls, database=snapshot)
    if compromised:
        key, ca = _certificate("fixture-operator-replacement-ca", ["fixture.invalid"], ca=True)
        rotation = credentials.prepare(
            secret,
            rotation._payload["original_database"],
            pem_key(key),
            namespace="pilot",
            secret_uid=secret["metadata"]["uid"],
            database_pod_uid=rotation._payload["database_pod_uid"],
            replacement_api_ca=ca.public_bytes(serialization.Encoding.PEM),
        )
    target = {
        "cluster_uid": str(uuid4()),
        "namespace": "pilot",
        "namespace_uid": str(uuid4()),
        "node": "workstation1",
        "node_uid": str(uuid4()),
        "node_boot_id": str(uuid4()),
        "secret_uid": secret["metadata"]["uid"],
        "database_pod_name": "postgres-0",
        "database_pod_uid": rotation._payload["database_pod_uid"],
        "expected_subject": "operator",
        "context": "reviewed",
        "runtime_image_id": "sha256:" + "b" * 64,
    }
    deployments = []
    for name, component in operator.runtime.DEPLOYMENTS.items():
        deployments.append(
            {
                "apiVersion": "apps/v1",
                "kind": "Deployment",
                "metadata": {
                    "name": name,
                    "namespace": "pilot",
                    "uid": str(uuid4()),
                    "resourceVersion": "42",
                    "generation": 1,
                    "ownerReferences": [{"kind": "ConfigMap", "uid": str(uuid4())}],
                    "finalizers": ["fixture.invalid/preserve"],
                },
                "spec": {
                    "replicas": 1,
                    "strategy": {"type": "Recreate"},
                    "selector": {"matchLabels": {"app.kubernetes.io/component": component}},
                    "template": {
                        "metadata": {
                            "labels": {
                                "app.kubernetes.io/component": component,
                                "gpu-platform.example/release": "v0.244",
                            },
                            "annotations": {"gpu-platform.dev/release-manifest-sha256": "a" * 64},
                        },
                        "spec": {
                            "nodeSelector": {"kubernetes.io/hostname": "workstation1"},
                            "initContainers": [{"name": "check", "image": "runtime:old"}],
                            "containers": [{"name": component, "image": "runtime:old"}],
                            "volumes": [
                                {"name": "runtime", "secret": {"secretName": operator.SECRET}}
                            ],
                        },
                    },
                },
            }
        )
    value = operator.prepare_plan(rotation, target, deployments)
    directory = tmp_path / "operator"
    operator.write_plan(directory, value)
    kubeconfig = private(directory / "kubeconfig", b"fixture-private-kubeconfig")
    api = FakeKubernetes(value, deployments, secret)
    return value, rotation, directory, kubeconfig, api


class FakeKubernetes:
    def __init__(self, plan, deployments, secret):
        self.plan = plan
        self.target = copy.deepcopy(plan["target"])
        self.deployments = {item["metadata"]["name"]: copy.deepcopy(item) for item in deployments}
        self.secret = copy.deepcopy(secret)
        self.subject = "operator"
        self.allowed = True
        self.calls = 0
        self.effects = []
        self.extra_pods = []
        self.list_continue = ""
        self.after_effect = None
        self.lose_effect = None
        self.fail_before = None

    def rs(self, name):
        row = self.plan["deployments"][name]
        return {
            "apiVersion": "apps/v1",
            "kind": "ReplicaSet",
            "metadata": {
                "name": name + "-rs",
                "namespace": "pilot",
                "uid": row["uid"] + "-rs",
                "ownerReferences": [
                    {
                        "apiVersion": "apps/v1",
                        "kind": "Deployment",
                        "controller": True,
                        "name": name,
                        "uid": row["uid"],
                    }
                ],
            },
            "spec": {"template": copy.deepcopy(self.deployments[name]["spec"]["template"])},
        }

    def pod(self, name):
        deployment = self.deployments[name]
        component = operator.runtime.DEPLOYMENTS[name]
        spec = copy.deepcopy(deployment["spec"]["template"]["spec"])
        spec["nodeName"] = "workstation1"
        return {
            "apiVersion": "v1",
            "kind": "Pod",
            "metadata": {
                "uid": deployment["metadata"]["uid"] + "-pod",
                "name": name + "-pod",
                "namespace": "pilot",
                "labels": {"app.kubernetes.io/component": component},
                "annotations": copy.deepcopy(
                    deployment["spec"]["template"]["metadata"]["annotations"]
                ),
                "ownerReferences": [
                    {
                        "apiVersion": "apps/v1",
                        "kind": "ReplicaSet",
                        "controller": True,
                        "name": name + "-rs",
                        "uid": self.rs(name)["metadata"]["uid"],
                    }
                ],
            },
            "spec": spec,
            "status": {
                "phase": "Running",
                "containerStatuses": [
                    {
                        "name": component,
                        "ready": True,
                        "restartCount": 0,
                        "imageID": self.target["runtime_image_id"],
                    }
                ],
                "initContainerStatuses": [
                    {
                        "name": "check",
                        "restartCount": 0,
                        "imageID": self.target["runtime_image_id"],
                        "state": {"terminated": {"exitCode": 0}},
                    }
                ],
            },
        }

    def get(self, path):
        if path == "/api/v1/namespaces/kube-system":
            return {"metadata": {"uid": self.target["cluster_uid"]}}
        if path == "/api/v1/namespaces/pilot":
            return {"metadata": {"uid": self.target["namespace_uid"]}}
        if path == "/api/v1/nodes/workstation1":
            return {
                "metadata": {"uid": self.target["node_uid"]},
                "status": {
                    "nodeInfo": {"bootID": self.target["node_boot_id"]},
                    "conditions": [{"type": "Ready", "status": "True"}],
                },
            }
        if path == "/api/v1/namespaces/pilot/pods/postgres-0":
            return {"metadata": {"uid": self.target["database_pod_uid"], "namespace": "pilot"}}
        if path == f"/api/v1/namespaces/pilot/secrets/{operator.SECRET}":
            return self.secret
        if path.startswith("/apis/apps/v1/namespaces/pilot/deployments/"):
            current = copy.deepcopy(self.deployments[path.rsplit("/", 1)[1]])
            if current["spec"]["replicas"] == 1:
                current["status"] = {
                    "observedGeneration": current["metadata"]["generation"],
                    "updatedReplicas": 1,
                    "readyReplicas": 1,
                    "availableReplicas": 1,
                }
            return current
        if path == "/apis/apps/v1/namespaces/pilot/replicasets":
            return {
                "apiVersion": "apps/v1",
                "kind": "ReplicaSetList",
                "metadata": {
                    "resourceVersion": "123",
                    "continue": self.list_continue,
                },
                "items": [self.rs(name) for name in self.deployments],
            }
        if path.startswith("/apis/apps/v1/namespaces/pilot/replicasets/"):
            return self.rs(path.rsplit("/", 1)[1].removesuffix("-rs"))
        if path.startswith("/api/v1/namespaces/pilot/pods"):
            pods = [
                self.pod(name)
                for name, item in self.deployments.items()
                if item["spec"]["replicas"] == 1
            ]
            if "labelSelector=" in path:
                from urllib.parse import unquote

                component = unquote(path.split("=", 1)[1]).split("=", 1)[1]
                pods = [
                    pod
                    for pod in pods
                    if pod["metadata"]["labels"]["app.kubernetes.io/component"] == component
                ]
            else:
                pods += self.extra_pods
            return {
                "apiVersion": "v1",
                "kind": "PodList",
                "metadata": {
                    "resourceVersion": "123",
                    "continue": self.list_continue,
                },
                "items": pods,
            }
        raise AssertionError("unreviewed fixture path")

    def __call__(self, args, **kwargs):
        self.calls += 1
        assert kwargs["pass_fds"] and args[args.index("--context") + 1] == "reviewed"
        if "whoami" in args:
            output = json.dumps({"status": {"userInfo": {"username": self.subject}}}).encode()
        elif "can-i" in args:
            output = b"yes\n" if self.allowed else b"no\n"
        elif "--raw" in args:
            output = json.dumps(self.get(args[-1])).encode()
        elif "replace" in args:
            if self.fail_before is not None and len(self.effects) == self.fail_before:
                raise subprocess.TimeoutExpired("fixture kubectl", 1)
            request = json.loads(kwargs["input"])
            name = request["metadata"]["name"]
            before = self.secret if request["kind"] == "Secret" else self.deployments[name]
            assert request["metadata"]["uid"] == before["metadata"]["uid"]
            if request["metadata"]["resourceVersion"] != before["metadata"]["resourceVersion"]:
                return subprocess.CompletedProcess(args, 1, b"", b"fixture CAS conflict")
            request["metadata"]["resourceVersion"] = str(
                int(before["metadata"]["resourceVersion"]) + 1
            )
            if request["kind"] == "Secret":
                self.secret = request
                output = f"secret/{operator.SECRET}\n".encode()
            else:
                request["metadata"]["generation"] += 1
                self.deployments[name] = request
                output = f"deployment.apps/{name}\n".encode()
            self.effects.append(name)
            if self.after_effect is not None:
                self.after_effect(self)
            if len(self.effects) == self.lose_effect:
                raise subprocess.TimeoutExpired("fixture kubectl", 1)
        else:
            raise AssertionError("unreviewed fixture command")
        return subprocess.CompletedProcess(args, 0, output, b"")


def step(parts, action, *, connection=None, apply=True):
    value, rotation, directory, kubeconfig, runner = parts
    with operator._lock(directory), operator.KubectlGuard(kubeconfig, value, runner=runner) as api:
        return operator.execute_step(
            api, directory, value, rotation, action, apply=apply, connection=connection
        )


def test_offline_plan_reopen_scope_and_metadata_preserved(tls, tmp_path):
    parts = setup_plan(tls, tmp_path)
    value, rotation, directory, _, runner = parts
    assert (
        operator.validate_plan(
            json.loads((directory / "operator.private.json").read_bytes()),
            rotation,
            value["plan_sha256"],
        )
        == value
    )
    before = copy.deepcopy(runner.deployments)
    result = step(parts, "quiesce")
    assert result["runtime_pod_zero_observed"] is True
    assert result["physical_or_gpu_return_proven"] is False
    for name, item in runner.deployments.items():
        assert item["metadata"]["ownerReferences"] == before[name]["metadata"]["ownerReferences"]
        assert item["metadata"]["finalizers"] == before[name]["metadata"]["finalizers"]
        expected = copy.deepcopy(before[name]["spec"])
        expected["replicas"] = 0
        assert item["spec"] == expected
    assert step(parts, "quiesce")["runtime_pod_zero_observed"] is True
    assert len(runner.effects) == 4


@pytest.mark.parametrize(
    "fault", ["fourth_uid", "fourth_spec", "subject", "namespace", "node_boot", "db_pod", "access"]
)
def test_current_target_or_fourth_deployment_refuses_before_any_mutation(tls, tmp_path, fault):
    parts = setup_plan(tls, tmp_path)
    runner = parts[-1]
    name = list(runner.deployments)[-1]
    if fault == "fourth_uid":
        runner.deployments[name]["metadata"]["uid"] = str(uuid4())
    elif fault == "fourth_spec":
        runner.deployments[name]["spec"]["template"]["spec"]["containers"][0]["image"] = "foreign"
    elif fault == "subject":
        runner.subject = "foreign"
    elif fault == "access":
        runner.allowed = False
    else:
        key = {
            "namespace": "namespace_uid",
            "node_boot": "node_boot_id",
            "db_pod": "database_pod_uid",
        }[fault]
        runner.target[key] = str(uuid4())
    with pytest.raises(ValueError):
        step(parts, "quiesce")
    assert runner.effects == []


@pytest.mark.parametrize("failure", ["subject", "access", "node_boot"])
def test_authority_rechecked_between_effects_leaves_exact_partial_state(tls, tmp_path, failure):
    parts = setup_plan(tls, tmp_path)
    runner = parts[-1]

    def drift(api):
        if failure == "subject":
            api.subject = "foreign"
        elif failure == "access":
            api.allowed = False
        else:
            api.target["node_boot_id"] = str(uuid4())

    runner.after_effect = drift
    with pytest.raises(ValueError):
        step(parts, "quiesce")
    assert len(runner.effects) == 1
    assert sum(item["spec"]["replicas"] == 0 for item in runner.deployments.values()) == 1
    with pytest.raises(ValueError):
        step(parts, "quiesce")
    assert len(runner.effects) == 1


def test_quiesce_lost_response_reopens_and_does_not_repeat_applied_cas(tls, tmp_path):
    parts = setup_plan(tls, tmp_path)
    runner = parts[-1]
    runner.lose_effect = 1
    with pytest.raises(ValueError, match="OutcomeUnknown"):
        step(parts, "quiesce")
    assert len(runner.effects) == 1
    assert step(parts, "quiesce")["runtime_pod_zero_observed"] is True
    assert len(runner.effects) == 4 and len(set(runner.effects)) == 4


@pytest.mark.parametrize(
    "kind", ["terminating", "terminal", "owner_only", "projected", "env", "env_from"]
)
def test_runtime_pod_barrier_includes_remaining_secret_consumers(tls, tmp_path, kind):
    parts = setup_plan(tls, tmp_path)
    runner = parts[-1]
    pod = runner.pod(next(iter(runner.deployments)))
    if kind == "terminating":
        pod["metadata"]["deletionTimestamp"] = "now"
    elif kind == "terminal":
        pod["status"]["phase"] = "Succeeded"
    else:
        pod["metadata"]["labels"] = {}
        pod["spec"]["volumes"] = []
        if kind != "owner_only":
            pod["metadata"]["ownerReferences"] = []
        if kind == "projected":
            pod["spec"]["volumes"] = [
                {"projected": {"sources": [{"secret": {"name": operator.SECRET}}]}}
            ]
        elif kind == "env":
            pod["spec"]["containers"][0]["env"] = [
                {"valueFrom": {"secretKeyRef": {"name": operator.SECRET}}}
            ]
        elif kind == "env_from":
            pod["spec"]["initContainers"][0]["envFrom"] = [{"secretRef": {"name": operator.SECRET}}]
    runner.extra_pods.append(pod)
    result = step(parts, "quiesce")
    assert result["runtime_credential_pods"] == 1 and result["runtime_pod_zero_observed"] is False
    with pytest.raises(ValueError, match="RuntimePodsRemain"):
        step(parts, "database")
    assert operator.SECRET not in runner.effects


def test_paginated_list_cannot_prove_pod_zero(tls, tmp_path):
    parts = setup_plan(tls, tmp_path)
    parts[-1].list_continue = "more"
    with pytest.raises(ValueError, match="ListIncomplete"):
        step(parts, "quiesce")


@pytest.mark.parametrize("missing", [("apiVersion",), ("kind",), ("apiVersion", "kind")])
@pytest.mark.parametrize("consumer", [False, True])
def test_typed_pod_list_items_may_omit_typemeta_without_losing_consumers(
    tls, tmp_path, missing, consumer
):
    parts = setup_plan(tls, tmp_path)
    runner = parts[-1]
    pod = runner.pod(next(iter(runner.deployments)))
    for key in missing:
        pod.pop(key)
    if not consumer:
        pod["metadata"]["labels"] = {}
        pod["metadata"]["ownerReferences"] = []
        pod["spec"]["volumes"] = []
    runner.extra_pods.append(pod)
    result = step(parts, "quiesce")
    assert result["runtime_credential_pods"] == int(consumer)
    assert result["runtime_pod_zero_observed"] is not consumer
    assert result["physical_or_gpu_return_proven"] is False
    effects = list(runner.effects)
    assert step(parts, "quiesce") == result
    assert runner.effects == effects
    if consumer:
        with pytest.raises(ValueError, match="RuntimePodsRemain"):
            step(parts, "database")
        assert runner.effects == effects


@pytest.mark.parametrize(
    "key,value",
    [
        ("apiVersion", "apps/v1"),
        ("apiVersion", ""),
        ("apiVersion", None),
        ("kind", "Secret"),
        ("kind", ""),
        ("kind", None),
    ],
)
def test_typed_pod_list_explicit_foreign_or_invalid_typemeta_is_rejected(tls, tmp_path, key, value):
    parts = setup_plan(tls, tmp_path)
    runner = parts[-1]
    pod = runner.pod(next(iter(runner.deployments)))
    pod[key] = value
    runner.extra_pods.append(pod)
    with pytest.raises(ValueError, match="ListIncomplete"):
        step(parts, "quiesce")


def test_intent_directory_fsync_failure_precedes_external_effect_and_can_reopen(
    tls, tmp_path, monkeypatch
):
    parts = setup_plan(tls, tmp_path)
    original = operator.os.fsync

    def fail(fd):
        if stat.S_ISDIR(os.fstat(fd).st_mode):
            raise OSError("fixture fsync failure")
        original(fd)

    monkeypatch.setattr(operator.os, "fsync", fail)
    with pytest.raises(OSError):
        step(parts, "quiesce")
    assert parts[-1].effects == []
    monkeypatch.undo()
    assert step(parts, "quiesce")["runtime_pod_zero_observed"] is True


def test_ambiguous_unapplied_cas_with_changed_resource_version_is_not_overwritten(tls, tmp_path):
    parts = setup_plan(tls, tmp_path)
    runner = parts[-1]
    runner.fail_before = 0
    with pytest.raises(ValueError, match="OutcomeUnknown"):
        step(parts, "quiesce")
    runner.fail_before = None
    name = next(iter(runner.deployments))
    runner.deployments[name]["metadata"]["resourceVersion"] = "43"
    with pytest.raises(ValueError, match="IntentDrift"):
        step(parts, "quiesce")
    assert runner.effects == []


def test_same_operator_directory_excludes_competing_writer(tls, tmp_path):
    parts = setup_plan(tls, tmp_path)
    with operator._lock(parts[2]):
        with pytest.raises(ValueError, match="AlreadyRunning"):
            step(parts, "quiesce")
    assert parts[-1].effects == []


@pytest.mark.parametrize("compromised", [False, True])
def test_native_database_to_secret_trust_resume_and_readiness_preserves_graph(
    tls, tmp_path, database, compromised
):
    connection, _dsn = database
    parts = setup_plan(
        tls,
        tmp_path,
        snapshot=credentials._private_database_snapshot(connection),
        compromised=compromised,
    )
    value, rotation, directory, _, runner = parts
    old_ca = runner.secret["data"]["api-ca.pem"]
    before = _table_state(connection)
    assert step(parts, "quiesce")["runtime_pod_zero_observed"] is True
    result = step(parts, "database", connection=connection)
    assert result["roles_altered"] == 5 and result["credential_recovery_accepted"] is False
    assert step(parts, "database", connection=connection)["roles_altered"] == 0
    assert step(parts, "secret", connection=connection)["secret_state"] == "desired"
    assert step(parts, "secret", connection=connection)["secret_state"] == "desired"
    assert step(parts, "trust")["client_trust_handoff_verified"] is False
    assert step(parts, "resume", connection=connection)["deployments_resumed"] == 4
    assert step(parts, "resume", connection=connection)["deployments_resumed"] == 4
    result = step(parts, "verify", connection=connection)
    assert result["runtime_ready"] is True and len(result["deployments"]) == 4
    assert result["credential_recovery_accepted"] is False and result["api_tls_verified"] is False
    assert _table_state(connection) == before
    assert runner.effects.count(operator.SECRET) == 1 and len(runner.effects) == 9
    assert (runner.secret["data"]["api-ca.pem"] != old_ca) is compromised
    for name, item in runner.deployments.items():
        assert item["spec"] == value["deployments"][name]["resumed"]
        assert (
            item["spec"]["template"]["metadata"]["annotations"][operator.MARKER]
            == rotation.summary()["plan_sha256"]
        )
    assert all(path.stat().st_mode & 0o777 == 0o600 for path in directory.iterdir())


def test_commit_reply_loss_keeps_runtime_paused_then_reopens_native_desired_state(
    tls, tmp_path, database, monkeypatch
):
    connection, dsn = database
    parts = setup_plan(tls, tmp_path, snapshot=credentials._private_database_snapshot(connection))
    step(parts, "quiesce")
    real = credentials.rotate_database

    def lose(*args):
        real(*args)
        raise ValueError("PilotCredentialDatabaseStepFailedOrOutcomeUnknown")

    monkeypatch.setattr(credentials, "rotate_database", lose)
    with pytest.raises(ValueError, match="OutcomeUnknown"):
        step(parts, "database", connection=connection)
    assert all(item["spec"]["replicas"] == 0 for item in parts[-1].deployments.values())
    assert parts[-1].secret["data"] != parts[1]._payload["desired_data"]
    monkeypatch.undo()
    with psycopg.connect(dsn, autocommit=True) as reopened:
        assert step(parts, "database", connection=reopened)["roles_altered"] == 0
        assert step(parts, "secret", connection=reopened)["secret_state"] == "desired"


def test_secret_cas_response_loss_is_reconciled_without_second_replace(tls, tmp_path, database):
    connection, _dsn = database
    parts = setup_plan(tls, tmp_path, snapshot=credentials._private_database_snapshot(connection))
    step(parts, "quiesce")
    step(parts, "database", connection=connection)
    parts[-1].lose_effect = 5
    with pytest.raises(ValueError, match="OutcomeUnknown"):
        step(parts, "secret", connection=connection)
    assert step(parts, "secret", connection=connection)["secret_state"] == "desired"
    assert parts[-1].effects.count(operator.SECRET) == 1


def test_partial_resume_response_loss_reopens_same_marker_and_remaining_three(
    tls, tmp_path, database
):
    connection, _dsn = database
    parts = setup_plan(tls, tmp_path, snapshot=credentials._private_database_snapshot(connection))
    step(parts, "quiesce")
    step(parts, "database", connection=connection)
    step(parts, "secret", connection=connection)
    step(parts, "trust")
    parts[-1].lose_effect = 6
    with pytest.raises(ValueError, match="OutcomeUnknown"):
        step(parts, "resume", connection=connection)
    assert sum(item["spec"]["replicas"] == 1 for item in parts[-1].deployments.values()) == 1
    assert step(parts, "resume", connection=connection)["deployments_resumed"] == 4
    assert len(parts[-1].effects) == 9


def test_old_live_database_session_blocks_secret_until_native_revocation_readback(
    tls, tmp_path, database
):
    connection, dsn = database
    parts = setup_plan(tls, tmp_path, snapshot=credentials._private_database_snapshot(connection))
    step(parts, "quiesce")
    with psycopg.connect(make_conninfo(dsn, user="gp_api", password=PASSWORDS["api"])) as old:
        credentials.rotate_database(connection, parts[1])
        with pytest.raises(ValueError, match="DatabaseSessionsRemain"):
            step(parts, "secret", connection=connection)
        assert old.execute("SELECT current_user").fetchone()[0] == "gp_api"
    step(parts, "database", connection=connection)
    assert step(parts, "secret", connection=connection)["secret_state"] == "desired"


def test_role_drift_blocks_resume_without_reverting_passwords_or_secret(tls, tmp_path, database):
    connection, _dsn = database
    parts = setup_plan(tls, tmp_path, snapshot=credentials._private_database_snapshot(connection))
    step(parts, "quiesce")
    step(parts, "database", connection=connection)
    step(parts, "secret", connection=connection)
    step(parts, "trust")
    connection.execute(
        sql.SQL("ALTER ROLE gp_api PASSWORD {}").format(sql.Literal("fixture-drift"))
    )
    with pytest.raises(ValueError, match="DatabaseDrift"):
        step(parts, "resume", connection=connection)
    assert len(parts[-1].effects) == 5


@pytest.mark.parametrize(
    "fault", ["host", "user", "sslmode", "hostaddr", "ca", "service", "parser"]
)
def test_admin_dsn_refuses_foreign_tls_route_or_private_error_output(tls, tmp_path, fault):
    parts = setup_plan(tls, tmp_path)
    directory = parts[2]
    ca = private(
        directory / "db-ca.pem", credentials.decoded(parts[1]._payload["desired_data"], "db-ca.pem")
    )
    kwargs = {
        "user": "postgres",
        "dbname": "gpu_platform_pilot",
        "host": "postgres.pilot.svc.cluster.local",
        "hostaddr": "127.0.0.1",
        "port": "15432",
        "sslmode": "verify-full",
        "sslrootcert": str(ca),
    }
    marker = "fixture-private-parser-marker"
    if fault == "ca":
        ca.write_bytes(b"wrong")
    elif fault != "parser":
        kwargs[fault] = {
            "host": "foreign.invalid",
            "user": "gp_api",
            "sslmode": "disable",
            "hostaddr": "10.0.0.1",
            "service": "foreign",
        }[fault]
    raw = make_conninfo(**kwargs).encode() if fault != "parser" else f"{marker}=secret".encode()
    dsn = private(directory / "admin.dsn", raw)
    with pytest.raises(ValueError, match="AdministratorDsnInvalid") as caught:
        operator.administrator_dsn(dsn, parts[1])
    assert marker not in str(caught.value)


def test_apply_required_before_kubernetes_or_database_contact(tls, tmp_path):
    parts = setup_plan(tls, tmp_path)
    args = SimpleNamespace(
        action="execute",
        credential_plan=str(tmp_path / "credentials/rotation.private.json"),
        credential_plan_sha256=parts[1].summary()["plan_sha256"],
        operation_plan=str(parts[2] / "operator.private.json"),
        operation_plan_sha256=parts[0]["plan_sha256"],
        kubeconfig=str(parts[3]),
        step="database",
        apply=False,
    )
    credentials.write_plan(tmp_path / "credentials", parts[-1].secret, parts[1])
    with pytest.raises(ValueError, match="ApplyRequired"):
        operator.run(
            args, runner=parts[-1], connector=lambda **kwargs: pytest.fail("unexpected DB contact")
        )
    assert parts[-1].calls == 0


@pytest.mark.parametrize("export", ["private", "List", "DeploymentList"])
def test_cli_offline_prepare_does_not_output_credentials_or_mutate_cluster(tls, tmp_path, export):
    parts = setup_plan(tls, tmp_path)
    value, rotation, directory, _, runner = parts
    credentials.write_plan(tmp_path / "credentials", runner.secret, rotation)
    target = private(directory / "target.json", canonical(value["target"]))
    deployments = list(runner.deployments.values())
    snapshot = (
        {"deployments": deployments}
        if export == "private"
        else {
            "apiVersion": "v1" if export == "List" else "apps/v1",
            "kind": export,
            "metadata": {},
            "items": deployments,
        }
    )
    snapshots = private(directory / "deployments.json", canonical(snapshot))
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "scripts.run_release_pilot_credential_operator",
            "prepare",
            "--credential-plan",
            str(tmp_path / "credentials/rotation.private.json"),
            "--credential-plan-sha256",
            rotation.summary()["plan_sha256"],
            "--target-file",
            str(target),
            "--deployments-file",
            str(snapshots),
            "--directory",
            str(tmp_path / "cli-operator"),
        ],
        capture_output=True,
    )
    assert result.returncode == 0, result.stderr
    summary = json.loads(result.stdout)
    assert (
        summary["mutation_performed"] is False
        and summary["operator_plan_sha256"] == value["plan_sha256"]
    )
    assert all(
        material.encode() not in result.stdout + result.stderr
        for material in runner.secret["data"].values()
    )
    assert runner.calls == 0


@pytest.mark.parametrize("fault", ["continue", "kind"])
def test_partial_or_foreign_deployment_export_is_not_a_prepared_snapshot(fault):
    snapshot = {"apiVersion": "apps/v1", "kind": "DeploymentList", "items": []}
    if fault == "continue":
        snapshot["metadata"] = {"continue": "remaining-page"}
    else:
        snapshot["kind"] = "SecretList"
    with pytest.raises(ValueError, match="DeploymentsInvalid"):
        operator._deployment_snapshots(snapshot)


@pytest.mark.parametrize("old", ["pod", "replicaset"])
def test_ready_status_cannot_certify_old_credential_pod_or_replicaset(tls, tmp_path, database, old):
    connection, _dsn = database
    parts = setup_plan(tls, tmp_path, snapshot=credentials._private_database_snapshot(connection))
    for action in ("quiesce", "database", "secret", "trust", "resume"):
        step(parts, action, connection=connection)
    runner = parts[-1]
    original = runner.get

    def stale(path):
        result = original(path)
        if old == "pod" and path.startswith("/api/v1/namespaces/pilot/pods"):
            for pod in result.get("items", []):
                pod["metadata"]["annotations"].pop(operator.MARKER, None)
        elif old == "replicaset" and path.startswith("/apis/apps/v1/namespaces/pilot/replicasets/"):
            result["spec"]["template"]["metadata"]["annotations"].pop(operator.MARKER, None)
        return result

    runner.get = stale
    with pytest.raises(ValueError, match="OldCredential"):
        step(parts, "verify", connection=connection)


def test_native_read_only_database_check_refuses_outer_transaction(tls, tmp_path, database):
    connection, _dsn = database
    parts = setup_plan(tls, tmp_path, snapshot=credentials._private_database_snapshot(connection))
    with connection.transaction():
        with pytest.raises(ValueError, match="TransactionAlreadyActive"):
            operator._database_state(connection, parts[1])


def execution_args(parts, tmp_path):
    value, rotation, directory, kubeconfig, runner = parts
    credentials.write_plan(tmp_path / "credentials", runner.secret, rotation)
    ca = private(
        directory / "db-ca.pem", credentials.decoded(rotation._payload["desired_data"], "db-ca.pem")
    )
    dsn = private(
        directory / "administrator.dsn",
        make_conninfo(
            user="postgres",
            dbname="gpu_platform_pilot",
            host="postgres.pilot.svc.cluster.local",
            hostaddr="127.0.0.1",
            port="15432",
            sslmode="verify-full",
            sslrootcert=str(ca),
            password="fixture-administrator-password-only",
        ).encode(),
    )
    return SimpleNamespace(
        action="execute",
        credential_plan=str(tmp_path / "credentials/rotation.private.json"),
        credential_plan_sha256=rotation.summary()["plan_sha256"],
        operation_plan=str(directory / "operator.private.json"),
        operation_plan_sha256=value["plan_sha256"],
        kubeconfig=str(kubeconfig),
        step="inspect",
        apply=True,
        admin_dsn_file=str(dsn),
    )


def test_run_bridge_validates_private_plans_and_admin_tls_input_before_fixture_connector(
    tls, tmp_path, database
):
    connection, dsn = database
    parts = setup_plan(tls, tmp_path, snapshot=credentials._private_database_snapshot(connection))
    args = execution_args(parts, tmp_path)
    opened = []

    def fixture_connector(**kwargs):
        assert kwargs["user"] == "postgres" and kwargs["sslmode"] == "verify-full"
        assert (
            kwargs["host"] == "postgres.pilot.svc.cluster.local"
            and kwargs["hostaddr"] == "127.0.0.1"
        )
        assert kwargs["autocommit"] is True and kwargs["connect_timeout"] == 5
        opened.append(kwargs["user"])
        # Explicit synthetic routing only. No real TLS or cluster authority is
        # proven by this Unix-socket fixture substitution.
        return psycopg.connect(dsn, autocommit=True)

    for action in ("inspect", "quiesce", "database", "secret", "trust", "resume", "verify"):
        args.step = action
        result = operator.run(args, runner=parts[-1], connector=fixture_connector)
        assert result["step"] == action
    assert opened == ["postgres"] * 4
    assert result["runtime_ready"] is True and result["credential_recovery_accepted"] is False


@pytest.mark.parametrize(
    "fault", ["operator_pin", "credential_pin", "operator_mode", "lock_symlink"]
)
def test_run_private_integrity_refuses_before_external_contact(tls, tmp_path, fault):
    parts = setup_plan(tls, tmp_path)
    args = execution_args(parts, tmp_path)
    if fault == "operator_pin":
        args.operation_plan_sha256 = "a" * 64
    elif fault == "credential_pin":
        args.credential_plan_sha256 = "a" * 64
    elif fault == "operator_mode":
        Path(args.operation_plan).chmod(0o644)
    else:
        (parts[2] / "writer.lock").symlink_to(parts[2] / "operator.private.json")
    with pytest.raises((ValueError, OSError)):
        operator.run(
            args, runner=parts[-1], connector=lambda **kwargs: pytest.fail("unexpected DB contact")
        )
    assert parts[-1].calls == 0


def test_pinned_kubeconfig_edit_between_effects_refuses_further_changes(tls, tmp_path):
    parts = setup_plan(tls, tmp_path)
    parts[-1].after_effect = lambda api: parts[3].write_bytes(b"replacement-private-credential")
    with pytest.raises(ValueError, match="CredentialChanged"):
        step(parts, "quiesce")
    assert len(parts[-1].effects) == 1
