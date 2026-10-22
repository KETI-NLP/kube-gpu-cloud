"""Drive pinned pilot credential recovery without treating receipts as authority.

prepare is offline. execute rechecks the current subject, target and Kubernetes
access before each effect. Explicit steps retain partial completion; they never
undo committed passwords or release Unknown accounting. Runtime readiness is
not acceptance of client TLS trust, GPU return, or the first release.
"""

from __future__ import annotations

import argparse
import copy
import fcntl
import json
import os
import re
import stat
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID

import psycopg
from psycopg.conninfo import conninfo_to_dict
from psycopg.pq import TransactionStatus

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gpu_platform_evidence import canonical, digest  # noqa: E402

from scripts import prepare_release_pilot_credentials as credentials  # noqa: E402
from scripts import update_release_pilot_runtime as runtime  # noqa: E402
from scripts.exact_artifact_files import private_fd, read_private  # noqa: E402
from scripts.release_pilot_kubernetes_bundle import (  # noqa: E402
    _private_output_directory,
    _write_new,
)
from scripts.run_release_pilot_scope_operator import _fd_identity, _unique_json  # noqa: E402
from scripts.update_release_pilot_secret import (  # noqa: E402
    SECRET,
    check,
    command,
    decoded,
    object_get,
)

CONTRACT = "gpu-platform-pilot-credential-operator-plan/v1"
MARKER = "gpu-platform.dev/credential-plan-sha256"
MAX_PRIVATE = 4 * 1024 * 1024
TARGET_KEYS = {
    "cluster_uid",
    "namespace",
    "namespace_uid",
    "node",
    "node_uid",
    "node_boot_id",
    "secret_uid",
    "database_pod_name",
    "database_pod_uid",
    "expected_subject",
    "context",
    "runtime_image_id",
}
STEPS = {
    "inspect",
    "quiesce",
    "database",
    "secret",
    "trust",
    "resume",
    "verify",
    "verify-credentials",
}


def _name(value):
    return (
        isinstance(value, str)
        and re.fullmatch(r"[a-z0-9](?:[-a-z0-9]{0,61}[a-z0-9])?", value) is not None
    )


def _target(value, rotation):
    check(isinstance(value, dict) and set(value) == TARGET_KEYS, "CredentialOperatorTargetInvalid")
    for key in (
        "cluster_uid",
        "namespace_uid",
        "node_uid",
        "node_boot_id",
        "secret_uid",
        "database_pod_uid",
    ):
        check(str(UUID(value[key])) == value[key], "CredentialOperatorTargetInvalid")
    check(
        _name(value["namespace"])
        and _name(value["node"])
        and value["database_pod_name"] == "postgres-0"
        and value["namespace"] == rotation["namespace"]
        and value["secret_uid"] == rotation["secret_uid"]
        and value["database_pod_uid"] == rotation["database_pod_uid"]
        and all(
            isinstance(value[key], str)
            and 0 < len(value[key]) <= 256
            and all(32 < ord(char) < 127 for char in value[key])
            for key in ("context", "expected_subject")
        )
        and re.fullmatch(r"sha256:[0-9a-f]{64}", value["runtime_image_id"]) is not None,
        "CredentialOperatorTargetInvalid",
    )


def _deployment(current, name, namespace, uid=None):
    metadata = current.get("metadata", {})
    check(
        current.get("apiVersion") == "apps/v1"
        and current.get("kind") == "Deployment"
        and metadata.get("name") == name
        and metadata.get("namespace") == namespace
        and _name(name)
        and name in runtime.DEPLOYMENTS
        and str(UUID(metadata["uid"])) == metadata["uid"]
        and (uid is None or metadata["uid"] == uid)
        and type(metadata.get("resourceVersion")) is str
        and metadata["resourceVersion"]
        and not metadata.get("deletionTimestamp")
        and isinstance(current.get("spec"), dict),
        "CredentialOperatorDeploymentChanged",
    )
    return metadata


def prepare_plan(rotation_plan, target, deployments):
    rotation = credentials._value(rotation_plan)
    _target(target, rotation)
    check(
        isinstance(deployments, list) and len(deployments) == 4,
        "CredentialOperatorDeploymentsInvalid",
    )
    rows = {}
    for current in deployments:
        name = current.get("metadata", {}).get("name")
        metadata = _deployment(current, name, target["namespace"])
        check(name not in rows, "CredentialOperatorDeploymentsInvalid")
        original = copy.deepcopy(current["spec"])
        check(original.get("replicas") == 1, "CredentialOperatorPrepareRequiresRunningSpec")
        containers = original["template"]["spec"]
        check(
            original.get("strategy", {}).get("type") == "Recreate"
            and original["template"]
            .get("metadata", {})
            .get("labels", {})
            .get("app.kubernetes.io/component")
            == runtime.DEPLOYMENTS[name]
            and any(
                v.get("secret", {}).get("secretName") == SECRET
                for v in containers.get("volumes", [])
            )
            and MARKER not in original["template"].get("metadata", {}).get("annotations", {})
            and len({row[2] for row in runtime._image_rows(original)}) == 1,
            "CredentialOperatorRuntimeScopeInvalid",
        )
        paused = copy.deepcopy(original)
        paused["replicas"] = 0
        resumed = copy.deepcopy(original)
        resumed["template"].setdefault("metadata", {}).setdefault("annotations", {})[MARKER] = (
            rotation["plan_sha256"]
        )
        rows[name] = {
            "uid": metadata["uid"],
            "original": original,
            "paused": paused,
            "resumed": resumed,
        }
    check(set(rows) == set(runtime.DEPLOYMENTS), "CredentialOperatorDeploymentsInvalid")
    value = {
        "contract": CONTRACT,
        "credential_plan_sha256": rotation["plan_sha256"],
        "target": copy.deepcopy(target),
        "deployments": rows,
    }
    value["plan_sha256"] = digest(value)
    return value


def validate_plan(value, rotation_plan, expected_sha256):
    rotation = credentials._value(rotation_plan)
    check(
        isinstance(value, dict)
        and set(value)
        == {"contract", "credential_plan_sha256", "target", "deployments", "plan_sha256"}
        and value["contract"] == CONTRACT
        and value["credential_plan_sha256"] == rotation["plan_sha256"]
        and value["plan_sha256"]
        == expected_sha256
        == digest({k: v for k, v in value.items() if k != "plan_sha256"}),
        "CredentialOperatorPlanChanged",
    )
    snapshots = []
    for name, row in value["deployments"].items():
        check(set(row) == {"uid", "original", "paused", "resumed"}, "CredentialOperatorPlanChanged")
        snapshots.append(
            {
                "apiVersion": "apps/v1",
                "kind": "Deployment",
                "metadata": {
                    "name": name,
                    "namespace": value["target"]["namespace"],
                    "uid": row["uid"],
                    "resourceVersion": "prepared",
                },
                "spec": row["original"],
            }
        )
    check(
        prepare_plan(rotation_plan, value["target"], snapshots) == value,
        "CredentialOperatorPlanChanged",
    )
    return value


def _directory(path):
    path = Path(path)
    info = path.lstat()
    check(
        path.is_absolute()
        and path.resolve() == path
        and ".." not in path.parts
        and path.is_relative_to(Path("/tmp"))
        and stat.S_ISDIR(info.st_mode)
        and info.st_uid == os.geteuid()
        and stat.S_IMODE(info.st_mode) == 0o700,
        "CredentialOperatorDirectoryInvalid",
    )
    return path


def _fsync_directory(directory):
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def write_plan(directory, value):
    path = Path(directory)
    check(
        path.is_absolute() and path.resolve() == path and ".." not in path.parts,
        "CredentialOperatorDirectoryInvalid",
    )
    directory = _private_output_directory(path)
    _write_new(directory / "operator.private.json", canonical(value), 0o600)
    _fsync_directory(directory)
    return {
        "contract": CONTRACT,
        "operator_plan_sha256": value["plan_sha256"],
        "credential_plan_sha256": value["credential_plan_sha256"],
        "mutation_performed": False,
    }


@contextmanager
def _lock(directory):
    fd = os.open(
        directory / "writer.lock", os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600
    )
    try:
        info = os.fstat(fd)
        check(
            stat.S_ISREG(info.st_mode)
            and info.st_uid == os.geteuid()
            and info.st_nlink == 1
            and stat.S_IMODE(info.st_mode) == 0o600,
            "CredentialOperatorLockInvalid",
        )
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError("CredentialOperatorAlreadyRunning") from None
        yield
    finally:
        os.close(fd)


def _intent(directory, value, step, body=None, *, contract=CONTRACT):
    path = directory / f"intent-{step}.json"
    record = {
        "contract": contract,
        "operator_plan_sha256": value["plan_sha256"],
        "step": step,
        "body": body,
    }
    if path.exists() or path.is_symlink():
        previous = _unique_json(
            read_private(path, maximum=MAX_PRIVATE), "CredentialOperatorIntentInvalid"
        )
        check(previous == record, "CredentialOperatorIntentDrift")
    else:
        _write_new(path, canonical(record), 0o600)
    # Re-sync even when reopening a file left by a failed directory sync. No
    # external effect may precede a successful durable intent boundary.
    _fsync_directory(directory)
    return record


class KubectlGuard:
    def __init__(self, kubeconfig, value, *, runner=subprocess.run):
        self.fd, _ = private_fd(kubeconfig, maximum=MAX_PRIVATE)
        try:
            self.identity = _fd_identity(self.fd)
            self.value, self.target, self.runner = value, value["target"], runner
            self.base = [
                "kubectl",
                "--kubeconfig",
                f"/proc/self/fd/{self.fd}",
                "--context",
                self.target["context"],
                "--request-timeout=10s",
            ]
        except BaseException:
            os.close(self.fd)
            raise

    def __enter__(self):
        return self

    def __exit__(self, *args):
        os.close(self.fd)

    def _run(self, *args, **kwargs):
        check(_fd_identity(self.fd) == self.identity, "CredentialOperatorCredentialChanged")
        return self.runner(*args, **kwargs, pass_fds=(self.fd,))

    def get(self, path):
        return object_get(self.base, path, runner=self._run)

    def current(self):
        runtime._current_target(self.base, SimpleNamespace(**self.target), runner=self._run)
        ns = self.target["namespace"]
        pod = self.get(f"/api/v1/namespaces/{ns}/pods/{self.target['database_pod_name']}")
        check(
            pod.get("metadata", {}).get("uid") == self.target["database_pod_uid"]
            and pod.get("metadata", {}).get("namespace") == ns
            and not pod.get("metadata", {}).get("deletionTimestamp"),
            "CredentialOperatorDatabasePodChanged",
        )
        permissions = [
            ("get", "pods"),
            ("list", "pods"),
            ("get", "replicasets.apps"),
            ("list", "replicasets.apps"),
            ("get", f"secret/{SECRET}"),
            ("update", f"secret/{SECRET}"),
        ]
        permissions.extend(("update", f"deployments.apps/{name}") for name in runtime.DEPLOYMENTS)
        for verb, resource in permissions:
            check(
                command(
                    [*self.base, "auth", "can-i", verb, resource, "--namespace", ns],
                    runner=self._run,
                )
                == b"yes\n",
                "CredentialOperatorAccessDenied",
            )

    def deployments(self):
        result = {}
        for name, row in self.value["deployments"].items():
            current = self.get(
                f"/apis/apps/v1/namespaces/{self.target['namespace']}/deployments/{name}"
            )
            _deployment(current, name, self.target["namespace"], row["uid"])
            states = [
                state
                for state in ("original", "paused", "resumed")
                if current["spec"] == row[state]
            ]
            check(len(states) == 1, "CredentialOperatorDeploymentSpecDrift")
            result[name] = (current, states[0])
        return result

    def secret(self, rotation_plan):
        current = self.get(f"/api/v1/namespaces/{self.target['namespace']}/secrets/{SECRET}")
        request, summary = credentials.prepare_secret(current, rotation_plan)
        return request, summary

    def _list(self, resource, kind):
        value = self.get(
            f"{'/apis/apps/v1' if resource == 'replicasets' else '/api/v1'}/namespaces/{self.target['namespace']}/{resource}"
        )
        check(
            value.get("apiVersion") == ("apps/v1" if resource == "replicasets" else "v1")
            and value.get("kind") == kind
            and isinstance(value.get("items"), list)
            and isinstance(value.get("metadata"), dict)
            and value["metadata"].get("resourceVersion")
            and not value["metadata"].get("continue"),
            "CredentialOperatorListIncomplete",
        )
        return value["items"]

    def barrier(self):
        deployments = self.deployments()
        check(
            all(state == "paused" for _, state in deployments.values()),
            "CredentialOperatorRuntimeNotPaused",
        )
        uids = {row["uid"] for row in self.value["deployments"].values()}
        owned_rs = set()
        for rs in self._list("replicasets", "ReplicaSetList"):
            check(isinstance(rs, dict), "CredentialOperatorListIncomplete")
            if any(
                owner.get("kind") == "Deployment"
                and owner.get("controller") is True
                and owner.get("uid") in uids
                for owner in rs.get("metadata", {}).get("ownerReferences", [])
            ):
                owned_rs.add(rs["metadata"]["uid"])
        count = 0
        for pod in self._list("pods", "PodList"):
            check(
                isinstance(pod, dict)
                # Native typed PodList items can omit TypeMeta. The enclosing
                # list's exact v1/PodList and completeness were checked above;
                # accept omission only, never explicit foreign/invalid types.
                and pod.get("apiVersion", "v1") == "v1"
                and pod.get("kind", "Pod") == "Pod"
                and pod.get("metadata", {}).get("uid")
                and pod.get("metadata", {}).get("name")
                and isinstance(pod.get("spec"), dict)
                and pod.get("metadata", {}).get("namespace") == self.target["namespace"],
                "CredentialOperatorListIncomplete",
            )
            metadata = pod["metadata"]
            selected = metadata.get("labels", {}).get(
                "app.kubernetes.io/component"
            ) in runtime.DEPLOYMENTS.values() or any(
                owner.get("uid") in owned_rs for owner in metadata.get("ownerReferences", [])
            )
            spec = pod.get("spec", {})
            selected = selected or any(
                volume.get("secret", {}).get("secretName") == SECRET
                for volume in spec.get("volumes", [])
            )
            selected = selected or any(
                source.get("secret", {}).get("name") == SECRET
                for volume in spec.get("volumes", [])
                for source in volume.get("projected", {}).get("sources", [])
            )
            selected = selected or any(
                entry.get("valueFrom", {}).get("secretKeyRef", {}).get("name") == SECRET
                for field in ("containers", "initContainers", "ephemeralContainers")
                for container in spec.get(field, [])
                for entry in container.get("env", [])
            )
            selected = selected or any(
                entry.get("secretRef", {}).get("name") == SECRET
                for field in ("containers", "initContainers", "ephemeralContainers")
                for container in spec.get(field, [])
                for entry in container.get("envFrom", [])
            )
            # Terminating and terminal Pods still count. API observations are not
            # physical process termination or credential/session revocation.
            count += bool(selected)
        return {
            "runtime_credential_pods": count,
            "runtime_pod_zero_observed": count == 0,
            "physical_or_gpu_return_proven": False,
        }

    def replace(self, request, name):
        self.current()
        runtime._replace(self.base, request, name, dry_run=False, runner=self._run)
        self.current()


def _database_state(connection, rotation_plan):
    check(
        connection.info.transaction_status == TransactionStatus.IDLE,
        "PilotCredentialDatabaseTransactionAlreadyActive",
    )
    value = credentials._value(rotation_plan)
    with connection.transaction():
        connection.execute("SET TRANSACTION READ ONLY")
        current = credentials._private_database_snapshot(connection)
    state = (
        "desired"
        if current == value["desired_database"]
        else "original"
        if current == value["original_database"]
        else None
    )
    check(state is not None, "PilotCredentialDatabaseDrift")
    return state


def administrator_dsn(path, rotation_plan):
    try:
        value = conninfo_to_dict(read_private(path, maximum=65536).decode().strip())
        rotation = credentials._value(rotation_plan)
        host = f"postgres.{rotation['namespace']}.svc.cluster.local"
        port = value.get("port", "5432")
        if not isinstance(port, str):
            raise ValueError("CredentialOperatorAdministratorDsnInvalid")
        check(
            value.get("user") == "postgres"
            and value.get("dbname") == "gpu_platform_pilot"
            and value.get("host") == host
            and value.get("sslmode") == "verify-full"
            and value.get("hostaddr") in (None, "127.0.0.1", "::1")
            and str(int(port)) == port
            and 1 <= int(port) <= 65535
            and "service" not in value
            and "passfile" not in value,
            "CredentialOperatorAdministratorDsnInvalid",
        )
        ca = read_private(value["sslrootcert"], maximum=16384)
        check(
            ca == decoded(rotation["desired_data"], "db-ca.pem"),
            "CredentialOperatorDatabaseCaChanged",
        )
        return value
    except Exception:
        raise ValueError("CredentialOperatorAdministratorDsnInvalid") from None


def _paused(api):
    api.current()
    barrier = api.barrier()
    check(barrier["runtime_pod_zero_observed"], "CredentialOperatorRuntimePodsRemain")
    return barrier


def _require_desired_database(connection, rotation_plan, *, absent):
    check(
        _database_state(connection, rotation_plan) == "desired",
        "CredentialOperatorDatabaseNotRotated",
    )
    if absent:
        result = credentials.verify_database_sessions_absent(connection, rotation_plan)
        check(result["role_sessions_absence_proven"], "CredentialOperatorDatabaseSessionsRemain")


def _transition(api, directory, value, name, current, state, desired):
    request = copy.deepcopy(current)
    request.pop("status", None)
    request["spec"] = copy.deepcopy(value["deployments"][name][desired])
    intent = {
        "uid": current["metadata"]["uid"],
        "resource_version": current["metadata"]["resourceVersion"],
        "request_sha256": digest(request),
    }
    _intent(directory, value, f"{desired}-{name}", intent)
    api.replace(request, f"deployment.apps/{name}")
    after = api.deployments()
    check(after[name][1] == desired, "CredentialOperatorTransitionOutcomeUnknown")


def execute_step(api, directory, value, rotation_plan, step, *, apply=False, connection=None):
    """One explicit step; callers hold the private single-writer lock.

    Kubernetes and native DB state, not historical receipts, determine each
    transition. TLS trust and role-login acceptance remain separate actual gates.
    """
    check(step in STEPS - {"verify-credentials"}, "CredentialOperatorStepInvalid")
    check(
        step not in {"quiesce", "database", "secret", "resume"} or apply,
        "CredentialOperatorApplyRequired",
    )
    api.current()
    rows = api.deployments()
    _request, secret = api.secret(rotation_plan)
    if step == "inspect":
        return {
            "step": step,
            "deployments": {name: state for name, (_, state) in rows.items()},
            "secret_state": secret["state"],
            "mutation_performed": False,
        }
    if step == "quiesce":
        check(
            all(state in {"original", "paused"} for _, state in rows.values()),
            "CredentialOperatorResumeAlreadyStarted",
        )
        for name in rows:
            api.current()
            current_rows = api.deployments()
            check(
                all(state in {"original", "paused"} for _, state in current_rows.values()),
                "CredentialOperatorResumeAlreadyStarted",
            )
            current, state = current_rows[name]
            if state == "original":
                _transition(api, directory, value, name, current, state, "paused")
        api.current()
        return {"step": step, **api.barrier(), "credential_recovery_accepted": False}
    if step == "trust":
        check(secret["state"] == "desired", "CredentialOperatorSecretNotRotated")
        raw = decoded(credentials._value(rotation_plan)["desired_data"], "api-ca.pem")
        path = directory / "client-api-ca.pem"
        if path.exists() or path.is_symlink():
            check(read_private(path, maximum=16384) == raw, "CredentialOperatorTrustFileChanged")
        else:
            _write_new(path, raw, 0o600)
        _fsync_directory(directory)
        return {
            "step": step,
            "api_ca_sha256": credentials._sha(raw),
            "client_trust_handoff_verified": False,
            "credential_recovery_accepted": False,
        }
    if step in {"database", "secret"}:
        _paused(api)
    check(connection is not None, "CredentialOperatorAdministratorConnectionRequired")
    if step == "database":
        _paused(api)
        state = _database_state(connection, rotation_plan)
        check(
            secret["state"] == "original" or state == "desired",
            "CredentialOperatorSecretDatabaseOrderChanged",
        )
        _intent(directory, value, "database")
        _paused(api)
        result = credentials.rotate_database(connection, rotation_plan)
        _paused(api)
        _intent(directory, value, "session-revocation")
        _paused(api)
        revoked = credentials.request_database_session_revocation(connection, rotation_plan)
        api.current()
        absent = credentials.verify_database_sessions_absent(connection, rotation_plan)
        return {"step": step, **result, **revoked, **absent, "credential_recovery_accepted": False}
    if step == "secret":
        _paused(api)
        _require_desired_database(connection, rotation_plan, absent=True)
        request, summary = api.secret(rotation_plan)
        if summary["state"] == "original":
            _intent(
                directory,
                value,
                "secret",
                {
                    "uid": value["target"]["secret_uid"],
                    "resource_version": request["metadata"]["resourceVersion"],
                    "request_sha256": digest(request),
                },
            )
            _paused(api)
            _require_desired_database(connection, rotation_plan, absent=True)
            api.replace(request, f"secret/{SECRET}")
        api.current()
        _paused(api)
        check(
            api.secret(rotation_plan)[1]["state"] == "desired",
            "CredentialOperatorSecretOutcomeUnknown",
        )
        return {"step": step, "secret_state": "desired", "credential_recovery_accepted": False}
    check(secret["state"] == "desired", "CredentialOperatorSecretNotRotated")
    _require_desired_database(connection, rotation_plan, absent=False)
    if step == "resume":
        check(
            all(state in {"paused", "resumed"} for _, state in rows.values()),
            "CredentialOperatorRuntimeNotPaused",
        )
        check(
            read_private(directory / "client-api-ca.pem", maximum=16384)
            == decoded(credentials._value(rotation_plan)["desired_data"], "api-ca.pem"),
            "CredentialOperatorTrustFileChanged",
        )
        if all(state == "paused" for _, state in rows.values()):
            _paused(api)
            _require_desired_database(connection, rotation_plan, absent=True)
            _intent(directory, value, "resume-start")
        else:
            check(
                (directory / "intent-resume-start.json").exists(),
                "CredentialOperatorResumeIntentMissing",
            )
            _intent(directory, value, "resume-start")
        for name in rows:
            api.current()
            check(
                api.secret(rotation_plan)[1]["state"] == "desired",
                "CredentialOperatorSecretNotRotated",
            )
            _require_desired_database(connection, rotation_plan, absent=False)
            current, state = api.deployments()[name]
            if state == "paused":
                _transition(api, directory, value, name, current, state, "resumed")
        api.current()
        check(
            all(state == "resumed" for _, state in api.deployments().values()),
            "CredentialOperatorRuntimeResumeIncomplete",
        )
        return {"step": step, "deployments_resumed": 4, "credential_recovery_accepted": False}
    check(
        all(state == "resumed" for _, state in rows.values()),
        "CredentialOperatorRuntimeResumeIncomplete",
    )
    ready = []
    for name, row in value["deployments"].items():
        template = row["resumed"]["template"]["metadata"]
        images = {entry[2] for entry in runtime._image_rows(row["resumed"])}
        check(len(images) == 1, "CredentialOperatorRuntimeScopeInvalid")
        evidence = runtime._ready_evidence(
            api.base,
            value["target"]["namespace"],
            name,
            row["uid"],
            next(iter(images)),
            value["target"]["runtime_image_id"],
            template.get("labels", {}).get("gpu-platform.example/release"),
            template.get("annotations", {}).get("gpu-platform.dev/release-manifest-sha256"),
            value["target"]["node"],
            runner=api._run,
            expected_spec_sha256=runtime._digest(row["resumed"]),
        )
        check(evidence is not None, "CredentialOperatorRuntimeNotReady")
        current_pods = api._list("pods", "PodList")
        matches = [
            pod for pod in current_pods if pod.get("metadata", {}).get("uid") == evidence["pod_uid"]
        ]
        check(len(matches) == 1, "CredentialOperatorRuntimePodChanged")
        pod = matches[0]
        check(
            pod["metadata"].get("annotations", {}).get(MARKER) == value["credential_plan_sha256"],
            "CredentialOperatorOldCredentialPod",
        )
        owner = runtime._controller(pod, "ReplicaSet")
        rs = api.get(
            f"/apis/apps/v1/namespaces/{value['target']['namespace']}/replicasets/{owner['name']}"
        )
        rs_template = copy.deepcopy(rs.get("spec", {}).get("template", {}))
        rs_template.get("metadata", {}).get("labels", {}).pop("pod-template-hash", None)
        check(
            rs.get("metadata", {}).get("uid") == evidence["replicaset_uid"]
            and rs_template == row["resumed"]["template"],
            "CredentialOperatorOldCredentialReplicaSet",
        )
        ready.append({"name": name, **evidence})
    api.current()
    check(
        all(state == "resumed" for _, state in api.deployments().values()),
        "CredentialOperatorRuntimeResumeIncomplete",
    )
    check(api.secret(rotation_plan)[1]["state"] == "desired", "CredentialOperatorSecretNotRotated")
    _require_desired_database(connection, rotation_plan, absent=False)
    return {
        "step": step,
        "runtime_ready": True,
        "deployments": ready,
        "api_tls_verified": False,
        "runtime_role_logins_verified": False,
        "client_trust_handoff_verified": False,
        "credential_recovery_accepted": False,
        "physical_or_gpu_return_proven": False,
        "accounting_mutated": False,
    }


def _deployment_snapshots(value):
    check(isinstance(value, dict), "CredentialOperatorDeploymentsInvalid")
    if set(value) == {"deployments"}:
        return value["deployments"]
    check(
        {"apiVersion", "kind", "items"} <= set(value)
        and set(value) <= {"apiVersion", "kind", "metadata", "items"}
        and (value["apiVersion"], value["kind"]) in {("v1", "List"), ("apps/v1", "DeploymentList")}
        and isinstance(value.get("metadata", {}), dict)
        and not value.get("metadata", {}).get("continue"),
        "CredentialOperatorDeploymentsInvalid",
    )
    return value["items"]


def run(args, *, runner=subprocess.run, connector=psycopg.connect):
    rotation = credentials.load_plan(
        args.credential_plan, expected_sha256=args.credential_plan_sha256
    )
    if args.action == "prepare":
        target = _unique_json(
            read_private(args.target_file, maximum=MAX_PRIVATE), "CredentialOperatorTargetInvalid"
        )
        snapshots = _unique_json(
            read_private(args.deployments_file, maximum=MAX_PRIVATE),
            "CredentialOperatorDeploymentsInvalid",
        )
        return write_plan(
            args.directory, prepare_plan(rotation, target, _deployment_snapshots(snapshots))
        )
    directory = _directory(Path(args.operation_plan).parent)
    check(
        args.step not in {"quiesce", "database", "secret", "resume"} or args.apply,
        "CredentialOperatorApplyRequired",
    )
    with _lock(directory):
        value = validate_plan(
            _unique_json(
                read_private(args.operation_plan, maximum=MAX_PRIVATE),
                "CredentialOperatorPlanInvalid",
            ),
            rotation,
            args.operation_plan_sha256,
        )
        checks = None
        if args.step == "verify-credentials":
            from scripts import release_pilot_credential_checks

            check(
                args.verification_file and args.verification_sha256,
                "CredentialOperatorVerificationInputRequired",
            )
            checks = release_pilot_credential_checks.load_inputs(
                args.verification_file, args.verification_sha256, value, rotation
            )
        with KubectlGuard(args.kubeconfig, value, runner=runner) as api:
            connection = None
            try:
                # Refuse an unauthorized or non-paused target before opening a
                # DB connection, including for helper error/recovery paths.
                api.current()
                if args.step in {"database", "secret"}:
                    _paused(api)
                if args.step in {"database", "secret", "resume", "verify", "verify-credentials"}:
                    check(args.admin_dsn_file, "CredentialOperatorAdministratorConnectionRequired")
                    kwargs = administrator_dsn(args.admin_dsn_file, rotation)
                    if checks is not None:
                        check(
                            kwargs.get("hostaddr") == checks[0]["database"]["hostaddr"]
                            and int(kwargs.get("port", "5432")) == checks[0]["database"]["port"],
                            "CredentialOperatorVerificationDatabaseRouteChanged",
                        )
                    connection = connector(**kwargs, autocommit=True, connect_timeout=5)
                if args.step == "verify-credentials":
                    assert checks is not None

                    def current_credentials():
                        check(
                            release_pilot_credential_checks.load_inputs(
                                args.verification_file, args.verification_sha256, value, rotation
                            )
                            == checks,
                            "CredentialOperatorVerificationInputChanged",
                        )
                        api.current()
                        check(
                            all(state == "resumed" for _, state in api.deployments().values()),
                            "CredentialOperatorRuntimeResumeIncomplete",
                        )
                        check(
                            api.secret(rotation)[1]["state"] == "desired",
                            "CredentialOperatorSecretNotRotated",
                        )
                        _require_desired_database(connection, rotation, absent=False)

                    def current_runtime():
                        return execute_step(
                            api, directory, value, rotation, "verify", connection=connection
                        )

                    return release_pilot_credential_checks.verify_paths(
                        checks[0],
                        checks[1],
                        rotation,
                        current=current_credentials,
                        runtime_verify=current_runtime,
                    )
                return execute_step(
                    api,
                    directory,
                    value,
                    rotation,
                    args.step,
                    apply=args.apply,
                    connection=connection,
                )
            finally:
                if connection is not None:
                    connection.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for action in ("prepare", "execute"):
        p = sub.add_parser(action)
        p.add_argument("--credential-plan", required=True)
        p.add_argument("--credential-plan-sha256", required=True)
        if action == "prepare":
            p.add_argument("--target-file", required=True)
            p.add_argument("--deployments-file", required=True)
            p.add_argument("--directory", required=True)
        else:
            p.add_argument("--operation-plan", required=True)
            p.add_argument("--operation-plan-sha256", required=True)
            p.add_argument("--kubeconfig", required=True)
            p.add_argument("--step", choices=sorted(STEPS), required=True)
            p.add_argument("--admin-dsn-file")
            p.add_argument("--verification-file")
            p.add_argument("--verification-sha256")
            p.add_argument("--apply", action="store_true")
    try:
        result = run(parser.parse_args())
    except Exception:
        parser.error("CredentialOperatorFailedOrOutcomeUnknown")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
