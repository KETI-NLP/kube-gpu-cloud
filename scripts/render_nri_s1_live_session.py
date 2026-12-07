"""Render one fresh-LWS-bound source stage and one-shot NRI session plan.

The output is owner-private review material.  Rendering never contacts or mutates
Kubernetes, the host socket, a GPU, a database, or central accounting.
"""

import argparse
import base64
import copy
import ipaddress
import json
import os
import re
import stat
import sys
from pathlib import Path
from urllib.parse import urlsplit
from uuid import UUID

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gpu_platform_agent.nri_live_registration import validate_live_source_bundle  # noqa: E402
from gpu_platform_evidence import canonical, digest  # noqa: E402
from gpu_platform_evidence.observation import check  # noqa: E402

from scripts.exact_artifact_files import read_private  # noqa: E402
from scripts.probe_nri_s1_host_impact import (  # noqa: E402
    JOURNAL_ROOT,
    SOCKET_PATH,
    verify_host_impact_receipt,
)
from scripts.render_nri_s1_secure_import import load_target  # noqa: E402

CONTRACT = "gpu-platform-nri-s1-live-session-plan/v1"
RECEIPT_CONTRACT = "gpu-platform-nri-s1-live-session-plan-receipt/v1"
NODE_SCOPED_RECEIPT_CONTRACT = "gpu-platform-nri-s1-live-session-plan-receipt/v2"
LEGACY_IDENTITY = "shared-observer-v1"
NODE_SCOPED_IDENTITY = "node-observer-v2"
OBSERVER_UID = 10001
READY_TIMEOUT_SECONDS = 20
GATE_TIMEOUT_SECONDS = 5
DURATION_SECONDS = 30
NODE_SCOPED_DURATION_SECONDS = 100
NODE_SCOPED_POD_DEADLINE_SECONDS = 150
MAX_CAPTURE_BUDGET_SECONDS = 600
TOKEN_AUDIENCE = "https://kubernetes.default.svc.cluster.local"
LEGACY_TOKEN_AUDIENCE = "https://kubernetes.default.svc"
TOKEN_EXPIRATION_SECONDS = 600
IMAGE_REF = re.compile(r"[a-z0-9./_-]+:[A-Za-z0-9._-]+\Z")
IMAGE_ID = re.compile(r"sha256:[a-f0-9]{64}\Z")
SHA256 = re.compile(r"[a-f0-9]{64}\Z")
UUID_TEXT = re.compile(r"[a-f0-9]{8}-[a-f0-9]{4}-[1-5][a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}\Z")
PLAN_FILES = (
    "01-service-account.json",
    "02-source-secret.json",
    "03-cluster-role.json",
    "04-cluster-role-binding.json",
    "05-network-policy.json",
    "06-source-stage-job.json",
    "07-session-pod.json",
)


def _uuid(value, reason):
    check(type(value) is str and UUID_TEXT.fullmatch(value), reason)
    try:
        check(str(UUID(value)) == value, reason)
    except ValueError as error:
        raise ValueError(reason) from error
    return value


def _source_directory(path):
    path = Path(path)
    try:
        info = os.lstat(path)
    except OSError as error:
        raise ValueError("LiveSessionSourceDirectoryInvalid") from error
    check(
        path.is_absolute()
        and ".." not in path.parts
        and stat.S_ISDIR(info.st_mode)
        and info.st_uid == os.geteuid()
        and stat.S_IMODE(info.st_mode) == 0o700,
        "LiveSessionSourceDirectoryInvalid",
    )
    try:
        binding_raw = read_private(path / "binding.json", maximum=65536)
        registration_raw = read_private(path / "registration.json", maximum=65536)
        private_key_raw = read_private(path / "private.key", maximum=128)
    except ValueError as error:
        raise ValueError("LiveSessionSourceDirectoryInvalid") from error
    binding, registered, _private_key = validate_live_source_bundle(
        binding_raw, registration_raw, private_key_raw
    )
    return path, binding_raw, registration_raw, private_key_raw, binding, registered


def _api_endpoint(value):
    check(type(value) is str, "LiveSessionAPIServerInvalid")
    parsed = urlsplit(value)
    try:
        address = ipaddress.ip_address(parsed.hostname or "")
    except ValueError:
        raise ValueError("LiveSessionAPIServerInvalid") from None
    check(
        parsed.scheme == "https"
        and address.version == 4
        and address.is_private
        and parsed.port is not None
        and 0 < parsed.port <= 65535
        and parsed.path in ("", "/")
        and not any((parsed.username, parsed.password, parsed.query, parsed.fragment)),
        "LiveSessionAPIServerInvalid",
    )
    return str(address), parsed.port, f"https://{address}:{parsed.port}"


def _inputs(
    *,
    source_directory,
    target_file,
    host_impact_file,
    host_inputs_sha=None,
    attempt_id,
    image_ref,
    image_id,
    api_server,
    api_ca_sha256,
    identity_profile=LEGACY_IDENTITY,
    capture_budget_seconds=None,
    stage_termination_receipt=False,
):
    check(type(stage_termination_receipt) is bool, "InvalidStageReceiptMode")
    observation_duration(identity_profile, capture_budget_seconds)
    source = _source_directory(source_directory)
    _uuid(attempt_id, "LiveSessionAttemptInvalid")
    check(
        type(image_ref) is str
        and IMAGE_REF.fullmatch(image_ref)
        and type(image_id) is str
        and IMAGE_ID.fullmatch(image_id),
        "LiveSessionImageInvalid",
    )
    check(
        type(api_ca_sha256) is str and SHA256.fullmatch(api_ca_sha256),
        "LiveSessionCAInvalid",
    )
    address, port, api_server = _api_endpoint(api_server)
    target = load_target(target_file)
    impact = verify_host_impact_receipt(
        host_impact_file,
        target_file=target_file,
        **({"host_inputs_sha": host_inputs_sha} if host_inputs_sha is not None else {}),
    )
    binding, registered = source[4], source[5]
    registration = registered["registration"]
    scope = registration["scope"]
    check(
        scope
        == {
            "cluster_uid": target["cluster_uid"],
            "node_uid": target["node_uid"],
            "boot_id": target["boot_id"],
        }
        and binding["node"]["name"] == target["node"]
        and registration["principal"]
        == f"system:serviceaccount:{target['system_namespace']}:{observer_service_account(target, identity_profile)}"
        and registration["build_digest"] == image_id.removeprefix("sha256:"),
        "LiveSessionCurrentBindingMismatch",
    )
    check(
        impact["socket"]["path"] == SOCKET_PATH
        and impact["journal_root"]["path"] == JOURNAL_ROOT
        and impact["socket_lease_authorized"] is False
        and impact["host_mutation_performed"] is False,
        "LiveSessionHostImpactInvalid",
    )
    return {
        "source": source,
        "binding": binding,
        "registered": registered,
        "target": target,
        "impact": impact,
        "attempt_id": attempt_id,
        "image_ref": image_ref,
        "image_id": image_id,
        "api_address": address,
        "api_port": port,
        "api_server": api_server,
        "api_ca_sha256": api_ca_sha256,
        "identity_profile": identity_profile,
        "capture_budget_seconds": capture_budget_seconds,
        "stage_termination_receipt": stage_termination_receipt,
    }


def _identity_profile(identity_profile):
    check(
        type(identity_profile) is str
        and identity_profile in {LEGACY_IDENTITY, NODE_SCOPED_IDENTITY},
        "LiveSessionIdentityProfileInvalid",
    )


def observer_service_account(target, identity_profile=LEGACY_IDENTITY):
    """Closed node identity, not an arbitrary account or existing-SA adoption."""
    _identity_profile(identity_profile)
    if identity_profile == LEGACY_IDENTITY:
        return "boundary-observer1"
    _uuid(target["node_uid"], "LiveSessionCurrentBindingMismatch")
    return "boundary-observer-" + target["node_uid"].replace("-", "")


def observation_duration(identity_profile=LEGACY_IDENTITY, capture_budget_seconds=None):
    _identity_profile(identity_profile)
    if capture_budget_seconds is not None:
        check(
            identity_profile == NODE_SCOPED_IDENTITY
            and type(capture_budget_seconds) is int
            and 1 <= capture_budget_seconds <= MAX_CAPTURE_BUDGET_SECONDS,
            "LiveSessionCaptureBudgetInvalid",
        )
        return capture_budget_seconds
    return (
        NODE_SCOPED_DURATION_SECONDS
        if identity_profile == NODE_SCOPED_IDENTITY
        else DURATION_SECONDS
    )


def _metadata(name, namespace, labels, annotations):
    value = {"name": name, "labels": labels, "annotations": annotations}
    if namespace is not None:
        value["namespace"] = namespace
    return value


def _affinity(node):
    return {
        "nodeAffinity": {
            "requiredDuringSchedulingIgnoredDuringExecution": {
                "nodeSelectorTerms": [
                    {"matchFields": [{"key": "metadata.name", "operator": "In", "values": [node]}]}
                ]
            }
        }
    }


def _resources():
    return {
        "requests": {"cpu": "50m", "memory": "64Mi"},
        "limits": {"cpu": "500m", "memory": "256Mi"},
    }


def capacity_specs():
    """Exact resource projections checked against every real rendered plan."""
    from scripts.runtime_support_capacity import projection

    return dict(
        stage=projection(dict(containers=[dict(name="source-stage", resources=_resources())])),
        session=projection(
            dict(
                initContainers=[
                    dict(name="identity-stage", resources=_resources()),
                    dict(name="socket-coordinator", restartPolicy="Always", resources=_resources()),
                ],
                containers=[dict(name="observer", resources=_resources())],
            )
        ),
    )


def _root_security():
    return {
        "privileged": False,
        "allowPrivilegeEscalation": False,
        "readOnlyRootFilesystem": True,
        "runAsUser": 0,
        "runAsNonRoot": False,
        "capabilities": {
            "drop": ["ALL"],
            "add": ["CHOWN", "DAC_OVERRIDE", "FOWNER"],
        },
    }


def _observer_security():
    return {
        "privileged": False,
        "allowPrivilegeEscalation": False,
        "readOnlyRootFilesystem": True,
        "runAsUser": OBSERVER_UID,
        "runAsGroup": OBSERVER_UID,
        "runAsNonRoot": True,
        "capabilities": {"drop": ["ALL"]},
    }


def _build(
    values,
    *,
    ready_timeout_seconds=READY_TIMEOUT_SECONDS,
    gate_timeout_seconds=GATE_TIMEOUT_SECONDS,
    token_audience=TOKEN_AUDIENCE,
):
    target = values["target"]
    registered = values["registered"]
    source_id = registered["registration"]["source_id"]
    suffix = source_id.replace("-", "")
    name = "nri-s1-" + suffix
    service_account_name = observer_service_account(target, values["identity_profile"])
    stage_name = name + "-stage"
    session_name = name + "-session"
    namespace = target["system_namespace"]
    journal = JOURNAL_ROOT + "/" + source_id
    labels = {"app.kubernetes.io/name": "gpu-platform-nri-s1", "gpu-platform.dev/source": suffix}
    annotations = {
        "gpu-platform.dev/attempt-id": values["attempt_id"],
        "gpu-platform.dev/boot-id": target["boot_id"],
        "gpu-platform.dev/cluster-uid": target["cluster_uid"],
        "gpu-platform.dev/host-impact-sha256": values["impact"]["receipt_sha256"],
        "gpu-platform.dev/image-id": values["image_id"],
        "gpu-platform.dev/node-uid": target["node_uid"],
        "gpu-platform.dev/registration-sha256": digest(registered),
        "gpu-platform.dev/source-id": source_id,
        "gpu-platform.dev/system-namespace-uid": target["system_namespace_uid"],
    }
    binding_raw, registration_raw, private_key_raw = values["source"][1:4]
    service_account = {
        "apiVersion": "v1",
        "kind": "ServiceAccount",
        "metadata": _metadata(service_account_name, namespace, labels, annotations),
        "automountServiceAccountToken": False,
    }
    secret = {
        "apiVersion": "v1",
        "kind": "Secret",
        "metadata": _metadata(name, namespace, labels, annotations),
        "immutable": True,
        "type": "Opaque",
        "data": {
            "binding.json": base64.b64encode(binding_raw).decode(),
            "registration.json": base64.b64encode(registration_raw).decode(),
            "private.key": base64.b64encode(private_key_raw).decode(),
        },
    }
    role = {
        "apiVersion": "rbac.authorization.k8s.io/v1",
        "kind": "ClusterRole",
        "metadata": _metadata(name, None, labels, annotations),
        "rules": [
            {
                "apiGroups": [""],
                "resources": ["nodes"],
                "resourceNames": [target["node"]],
                "verbs": ["get"],
            },
            {
                "apiGroups": [""],
                "resources": ["namespaces"],
                "resourceNames": ["kube-system"],
                "verbs": ["get"],
            },
            {
                "apiGroups": ["authentication.k8s.io"],
                "resources": ["selfsubjectreviews"],
                "verbs": ["create"],
            },
        ],
    }
    binding = {
        "apiVersion": "rbac.authorization.k8s.io/v1",
        "kind": "ClusterRoleBinding",
        "metadata": _metadata(name, None, labels, annotations),
        "subjects": [
            {"kind": "ServiceAccount", "name": service_account_name, "namespace": namespace}
        ],
        "roleRef": {
            "apiGroup": "rbac.authorization.k8s.io",
            "kind": "ClusterRole",
            "name": name,
        },
    }
    policy = {
        "apiVersion": "networking.k8s.io/v1",
        "kind": "NetworkPolicy",
        "metadata": _metadata(name, namespace, labels, annotations),
        "spec": {
            "podSelector": {"matchLabels": {**labels, "gpu-platform.dev/role": "session"}},
            "policyTypes": ["Ingress", "Egress"],
            "ingress": [],
            "egress": [
                {
                    "to": [{"ipBlock": {"cidr": values["api_address"] + "/32"}}],
                    "ports": [{"protocol": "TCP", "port": values["api_port"]}],
                }
            ],
        },
    }
    stage_labels = {**labels, "gpu-platform.dev/role": "source-stage"}
    stage = {
        "apiVersion": "batch/v1",
        "kind": "Job",
        "metadata": _metadata(stage_name, namespace, stage_labels, annotations),
        "spec": {
            "backoffLimit": 0,
            "activeDeadlineSeconds": 60,
            "template": {
                "metadata": {"labels": stage_labels, "annotations": annotations},
                "spec": {
                    "restartPolicy": "Never",
                    "automountServiceAccountToken": False,
                    "affinity": _affinity(target["node"]),
                    "securityContext": {"seccompProfile": {"type": "RuntimeDefault"}},
                    "volumes": [
                        {"name": "source-input", "secret": {"secretName": name, "optional": False}},
                        {
                            "name": "journal",
                            "hostPath": {"path": journal, "type": "DirectoryOrCreate"},
                        },
                    ],
                    "containers": [
                        {
                            "name": "source-stage",
                            "image": values["image_ref"],
                            "imagePullPolicy": "Never",
                            "command": ["/usr/local/bin/gpu-platform-nri-s1-live-stage"],
                            "args": [
                                "source",
                                "--binding-file",
                                "/var/run/secrets/gpu-platform-source/binding.json",
                                "--registration-file",
                                "/var/run/secrets/gpu-platform-source/registration.json",
                                "--private-key-file",
                                "/var/run/secrets/gpu-platform-source/private.key",
                                "--journal-directory",
                                journal,
                                "--expected-source-id",
                                source_id,
                            ],
                            "securityContext": _root_security(),
                            "resources": _resources(),
                            "volumeMounts": [
                                {
                                    "name": "source-input",
                                    "mountPath": "/var/run/secrets/gpu-platform-source",
                                    "readOnly": True,
                                },
                                {"name": "journal", "mountPath": journal, "readOnly": False},
                            ],
                        }
                    ],
                },
            },
        },
    }
    if values.get("stage_termination_receipt"):
        # The stage executable already emits one public JSON receipt on success.
        # Keep its exit code and expose the receipt through PodStatus on success.
        writer = stage["spec"]["template"]["spec"]["containers"][0]
        (executable,) = writer["command"]
        writer["command"] = [
            "/bin/sh",
            "-ec",
            'exec "$@" > /dev/termination-log',
            "source-stage",
            executable,
        ]
        writer["terminationMessagePath"] = "/dev/termination-log"
        writer["terminationMessagePolicy"] = "File"
    session_labels = {**labels, "gpu-platform.dev/role": "session"}
    registration_file = journal + "/registration.json"
    session = {
        "apiVersion": "v1",
        "kind": "Pod",
        "metadata": _metadata(session_name, namespace, session_labels, annotations),
        "spec": {
            "restartPolicy": "Never",
            "activeDeadlineSeconds": (
                observation_duration(values["identity_profile"], values["capture_budget_seconds"])
                + (NODE_SCOPED_POD_DEADLINE_SECONDS - NODE_SCOPED_DURATION_SECONDS)
                if values["identity_profile"] == NODE_SCOPED_IDENTITY
                else 60
            ),
            "terminationGracePeriodSeconds": 10,
            "serviceAccountName": service_account_name,
            "automountServiceAccountToken": False,
            "affinity": _affinity(target["node"]),
            "securityContext": {"seccompProfile": {"type": "RuntimeDefault"}},
            "volumes": [
                {"name": "journal", "hostPath": {"path": journal, "type": "Directory"}},
                {"name": "socket", "hostPath": {"path": SOCKET_PATH, "type": "Socket"}},
                {
                    "name": "projected-identity",
                    "projected": {
                        "defaultMode": 0o400,
                        "sources": [
                            {
                                "serviceAccountToken": {
                                    "audience": token_audience,
                                    "expirationSeconds": TOKEN_EXPIRATION_SECONDS,
                                    "path": "token",
                                }
                            },
                            {
                                "configMap": {
                                    "name": "kube-root-ca.crt",
                                    "items": [{"key": "ca.crt", "path": "ca.crt"}],
                                }
                            },
                        ],
                    },
                },
                {
                    "name": "private-identity",
                    "emptyDir": {"medium": "Memory", "sizeLimit": "1Mi"},
                },
            ],
            "initContainers": [
                {
                    "name": "identity-stage",
                    "image": values["image_ref"],
                    "imagePullPolicy": "Never",
                    "command": ["/usr/local/bin/gpu-platform-nri-s1-live-stage"],
                    "args": [
                        "identity",
                        "--token-file",
                        "/var/run/secrets/projected/token",
                        "--ca-file",
                        "/var/run/secrets/projected/ca.crt",
                        "--output-directory",
                        "/var/run/gpu-platform/identity",
                        "--expected-ca-sha256",
                        values["api_ca_sha256"],
                    ],
                    "securityContext": _root_security(),
                    "resources": _resources(),
                    "volumeMounts": [
                        {
                            "name": "projected-identity",
                            "mountPath": "/var/run/secrets/projected",
                            "readOnly": True,
                        },
                        {
                            "name": "private-identity",
                            "mountPath": "/var/run/gpu-platform",
                            "readOnly": False,
                        },
                    ],
                },
                {
                    "name": "socket-coordinator",
                    "image": values["image_ref"],
                    "imagePullPolicy": "Never",
                    "restartPolicy": "Always",
                    "command": ["/usr/local/bin/gpu-platform-nri-s1-live-stage"],
                    "args": [
                        "coordinate",
                        "--registration-file",
                        registration_file,
                        "--journal-directory",
                        journal,
                        "--attempt-id",
                        values["attempt_id"],
                        "--ready-timeout-seconds",
                        str(ready_timeout_seconds),
                    ],
                    "startupProbe": {
                        "exec": {
                            "command": [
                                "/usr/local/bin/gpu-platform-nri-s1-live-stage",
                                "gate",
                                "--registration-file",
                                registration_file,
                                "--journal-directory",
                                journal,
                            ]
                        },
                        "periodSeconds": 1,
                        "timeoutSeconds": gate_timeout_seconds,
                        "failureThreshold": ready_timeout_seconds // gate_timeout_seconds,
                    },
                    "securityContext": _root_security(),
                    "resources": _resources(),
                    "volumeMounts": [
                        {"name": "journal", "mountPath": journal, "readOnly": False},
                        {"name": "socket", "mountPath": SOCKET_PATH, "readOnly": False},
                    ],
                },
            ],
            "containers": [
                {
                    "name": "observer",
                    "image": values["image_ref"],
                    "imagePullPolicy": "Never",
                    "command": ["/usr/local/bin/gpu-platform-nri-canary"],
                    "args": [
                        "--registration-file",
                        registration_file,
                        "--key-file",
                        journal + "/private.key",
                        "--outbox-directory",
                        journal + "/outbox",
                        "--api-server",
                        values["api_server"],
                        "--ca-file",
                        "/var/run/gpu-platform/identity/ca.crt",
                        "--ca-sha256",
                        values["api_ca_sha256"],
                        "--token-file",
                        "/var/run/gpu-platform/identity/token",
                        "--node-name",
                        target["node"],
                        "--principal",
                        f"system:serviceaccount:{namespace}:{service_account_name}",
                        "--duration-seconds",
                        str(
                            observation_duration(
                                values["identity_profile"], values["capture_budget_seconds"]
                            )
                        ),
                        "--ready-receipt-file",
                        journal + "/nri-runtime-ready.json",
                    ],
                    "securityContext": _observer_security(),
                    "resources": _resources(),
                    "volumeMounts": [
                        {"name": "journal", "mountPath": journal, "readOnly": False},
                        {"name": "socket", "mountPath": SOCKET_PATH, "readOnly": True},
                        {
                            "name": "private-identity",
                            "mountPath": "/var/run/gpu-platform",
                            "readOnly": True,
                        },
                    ],
                }
            ],
        },
    }
    if values["identity_profile"] == NODE_SCOPED_IDENTITY:
        session["spec"]["containers"][0]["args"].extend(
            ["--identity-profile", NODE_SCOPED_IDENTITY]
        )
    from scripts.runtime_support_capacity import projection

    expected_capacity = capacity_specs()
    check(
        projection(stage["spec"]["template"]["spec"]) == expected_capacity["stage"]
        and projection(session["spec"]) == expected_capacity["session"],
        "LiveSessionCapacityProjectionChanged",
    )
    return [service_account, secret, role, binding, policy, stage, session]


def validate_plan(items, values):
    expected = _build(values)
    legacy = _build(
        values,
        ready_timeout_seconds=20,
        gate_timeout_seconds=1,
        token_audience=LEGACY_TOKEN_AUDIENCE,
    )
    rejected_pilot = _build(
        values,
        ready_timeout_seconds=45,
        gate_timeout_seconds=5,
        token_audience=LEGACY_TOKEN_AUDIENCE,
    )
    rejected_audience = _build(values, token_audience=LEGACY_TOKEN_AUDIENCE)
    check(
        items == expected
        if values["identity_profile"] == NODE_SCOPED_IDENTITY
        else items in (expected, legacy, rejected_pilot, rejected_audience),
        "LiveSessionPlanInvalid",
    )
    session = items[-1]
    stage = items[-2]
    journal = JOURNAL_ROOT + "/" + values["registered"]["registration"]["source_id"]
    check(
        [item["kind"] for item in items]
        == [
            "ServiceAccount",
            "Secret",
            "ClusterRole",
            "ClusterRoleBinding",
            "NetworkPolicy",
            "Job",
            "Pod",
        ]
        and stage["spec"]["template"]["spec"]["volumes"][-1]["hostPath"]
        == {"path": journal, "type": "DirectoryOrCreate"}
        and session["spec"]["volumes"][0]["hostPath"] == {"path": journal, "type": "Directory"}
        and session["spec"]["volumes"][1]["hostPath"] == {"path": SOCKET_PATH, "type": "Socket"},
        "LiveSessionPlanInvalid",
    )
    return items


def _redacted_digest(items):
    redacted = copy.deepcopy(items)
    redacted[1]["data"] = {name: "<owner-private-source-material>" for name in redacted[1]["data"]}
    return digest(redacted)


def _new_directory(path):
    path = Path(path)
    check(path.is_absolute() and ".." not in path.parts, "LiveSessionOutputInvalid")
    try:
        os.mkdir(path, 0o700)
    except FileExistsError:
        raise ValueError("LiveSessionOutputExists") from None
    info = os.lstat(path)
    check(
        stat.S_ISDIR(info.st_mode)
        and info.st_uid == os.geteuid()
        and stat.S_IMODE(info.st_mode) == 0o700,
        "LiveSessionOutputInvalid",
    )
    return path


def _write_new(path, value):
    raw = canonical(value) + b"\n"
    descriptor = os.open(
        path,
        os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
        0o600,
    )
    try:
        offset = 0
        while offset < len(raw):
            written = os.write(descriptor, raw[offset:])
            check(written > 0, "LiveSessionWriteFailed")
            offset += written
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _receipt(values, items):
    receipt = {
        "contract": RECEIPT_CONTRACT,
        "source_id": values["registered"]["registration"]["source_id"],
        "attempt_id": values["attempt_id"],
        "target_digest": digest(values["target"]),
        "host_impact_receipt_sha256": values["impact"]["receipt_sha256"],
        "registration_digest": digest(values["registered"]),
        "image_ref": values["image_ref"],
        "image_id": values["image_id"],
        "api_server": values["api_server"],
        "api_ca_sha256": values["api_ca_sha256"],
        "redacted_plan_sha256": _redacted_digest(items),
        "files": list(PLAN_FILES),
        "secret_value_or_hash_recorded": False,
        "host_mutation_performed": False,
        "socket_lease_authorized": False,
        "allocation_or_fence_authority": False,
        "accounting_or_credit_authority": False,
    }
    if values["identity_profile"] == NODE_SCOPED_IDENTITY:
        receipt.update(
            contract=NODE_SCOPED_RECEIPT_CONTRACT,
            identity_profile=NODE_SCOPED_IDENTITY,
            observer_service_account=observer_service_account(
                values["target"], NODE_SCOPED_IDENTITY
            ),
            observation_duration_seconds=observation_duration(
                values["identity_profile"], values["capture_budget_seconds"]
            ),
            pod_deadline_seconds=items[-1]["spec"]["activeDeadlineSeconds"],
        )
    return receipt


def render_plan(output_directory, **options):
    values = _inputs(**options)
    items = validate_plan(_build(values), values)
    output = _new_directory(output_directory)
    for name, item in zip(PLAN_FILES, items, strict=True):
        _write_new(output / name, item)
    receipt = _receipt(values, items)
    _write_new(output / "receipt.json", receipt)
    descriptor = os.open(output, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)
    return {**receipt, "receipt_sha256": digest(receipt)}


def verify_directory(directory, **options):
    values = _inputs(**options)
    directory = Path(directory)
    try:
        info = os.lstat(directory)
        names = sorted(row.name for row in directory.iterdir())
    except OSError as error:
        raise ValueError("LiveSessionPlanDirectoryInvalid") from error
    check(
        directory.is_absolute()
        and ".." not in directory.parts
        and stat.S_ISDIR(info.st_mode)
        and info.st_uid == os.geteuid()
        and stat.S_IMODE(info.st_mode) == 0o700
        and names == sorted((*PLAN_FILES, "receipt.json")),
        "LiveSessionPlanDirectoryInvalid",
    )
    try:
        items = [
            json.loads(read_private(directory / name, maximum=1024 * 1024)) for name in PLAN_FILES
        ]
        receipt = json.loads(read_private(directory / "receipt.json", maximum=65536))
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise ValueError("LiveSessionPlanInvalid") from error
    validate_plan(items, values)
    expected = _receipt(values, items)
    check(receipt == expected, "LiveSessionReceiptInvalid")
    return {**receipt, "receipt_sha256": digest(receipt)}


def _options(args):
    return {
        "source_directory": args.source_directory,
        "target_file": args.target,
        "host_impact_file": args.host_impact,
        "attempt_id": args.attempt_id,
        "image_ref": args.image_ref,
        "image_id": args.image_id,
        "api_server": args.api_server,
        "api_ca_sha256": args.api_ca_sha256,
        "identity_profile": args.identity_profile,
        **(
            {"capture_budget_seconds": args.capture_budget_seconds}
            if args.capture_budget_seconds is not None
            else {}
        ),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-directory", required=True)
    parser.add_argument("--target", required=True)
    parser.add_argument("--host-impact", required=True)
    parser.add_argument("--attempt-id", required=True)
    parser.add_argument("--image-ref", required=True)
    parser.add_argument("--image-id", required=True)
    parser.add_argument("--api-server", required=True)
    parser.add_argument("--api-ca-sha256", required=True)
    parser.add_argument(
        "--identity-profile",
        choices=(LEGACY_IDENTITY, NODE_SCOPED_IDENTITY),
        default=LEGACY_IDENTITY,
    )
    parser.add_argument("--output", required=True)
    parser.add_argument("--capture-budget-seconds", type=int)
    parser.add_argument(
        "--publisher-config",
        type=Path,
        help="Render a shared observer/publisher Pod from a private source-only destination",
    )
    parser.add_argument(
        "--accepted-stage",
        nargs=3,
        metavar=("PLAN", "JOURNAL", "SUBJECT"),
        help="Export Helm values after verifying the retained stage journal",
    )
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args(argv)
    if args.accepted_stage and not args.publisher_config:
        parser.error("--accepted-stage requires --publisher-config")
    if args.publisher_config is not None:
        from scripts.runtime_compact_observer import compact_plan

        destination = json.loads(read_private(args.publisher_config, maximum=65536))
        items = compact_plan(_options(args), destination)
        directory = Path(args.output)
        if not args.verify:
            _new_directory(directory)
        manifests = {"stage.json": dict(apiVersion="v1", kind="List", items=items[:-1])}
        if args.accepted_stage:
            from scripts.nri_s1_live_session_lifecycle import LiveSessionLifecycleJournal
            from scripts.runtime_compact_observer import helm_session_values

            plan, retained, subject = args.accepted_stage
            journal = LiveSessionLifecycleJournal(
                retained, plan, _options(args), subject, read_only=True
            )
            try:
                manifests["session-values.json"] = helm_session_values(journal, items)
            finally:
                journal.close()
        for name, manifest in manifests.items():
            if args.verify:
                check(
                    read_private(directory / name, maximum=2 * 1024**2)
                    == canonical(manifest) + b"\n",
                    "CompactObserverPlanChanged",
                )
            else:
                _write_new(directory / name, manifest)
        print(
            json.dumps(
                dict(
                    source_id=items[-1]["metadata"]["annotations"]["gpu-platform.dev/source-id"],
                    objects=len(items),
                )
            )
        )
        return
    result = (
        verify_directory(args.output, **_options(args))
        if args.verify
        else render_plan(args.output, **_options(args))
    )
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
