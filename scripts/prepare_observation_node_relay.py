"""Prepare a bounded node outbox relay; no observer, key export, or cluster write."""

import argparse
import base64
import copy
import hashlib
import inspect
import json
import os
import re
import sys
from pathlib import Path
from uuid import UUID

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gpu_platform_agent.observation_outbox import (  # noqa: E402
    read_private_token,
    read_registration,
)
from gpu_platform_evidence import canonical, digest  # noqa: E402
from gpu_platform_evidence.observation import registration  # noqa: E402

from scripts.exact_artifact_files import read_private  # noqa: E402
from scripts.run_release_pilot_scope_operator import (  # noqa: E402
    _new_directory,
    _unique_json,
    _write_new,
)

CONTRACT = "gpu-platform-node-observation-relay-plan/v1"
SPLIT_CONTRACT = "gpu-platform-node-observation-relay-plan/v2"
PLAN = "relay.private.json"
IMAGE = "gpu-platform-pilot-runtime:local-v0259"
IMAGE_ID = "sha256:a0f36585264bdceabf6be37ae3d7d140831980a301882de601d54511e2bc8340"
SHA = re.compile(r"[a-f0-9]{64}\Z")
NAME = re.compile(r"[a-z0-9](?:[-a-z0-9]{0,61}[a-z0-9])?\Z")
LABEL = re.compile(r"[A-Za-z0-9](?:[-_.A-Za-z0-9]{0,61}[A-Za-z0-9])?\Z")
TARGET_KEYS = {
    "cluster_uid",
    "namespace",
    "namespace_uid",
    "node",
    "node_uid",
    "boot_id",
    "expected_subject",
    "api_selector",
    "outbox_sha256",
    "retained_batches",
    "session_id",
    "head_hash",
}
RELAY_KEYS = {"relay_namespace", "relay_namespace_uid"}


def check(condition):
    if not condition:
        raise ValueError("NodeRelayPlanInvalid")


def validate_target(target, registered):
    registration(registered)
    check(type(target) is dict and set(target) in (TARGET_KEYS, TARGET_KEYS | RELAY_KEYS))
    for field in ("cluster_uid", "namespace_uid", "node_uid", "boot_id", "session_id"):
        check(type(target[field]) is str and str(UUID(target[field])) == target[field])
    for field in ("namespace", "node"):
        check(type(target[field]) is str and NAME.fullmatch(target[field]))
    if "relay_namespace" in target:
        check(
            type(target["relay_namespace"]) is str
            and NAME.fullmatch(target["relay_namespace"])
            and target["relay_namespace"] != target["namespace"]
            and type(target["relay_namespace_uid"]) is str
            and str(UUID(target["relay_namespace_uid"])) == target["relay_namespace_uid"]
            and target["relay_namespace_uid"]
            not in (target["namespace_uid"], target["cluster_uid"])
        )
    check(
        type(target["expected_subject"]) is str
        and 0 < len(target["expected_subject"]) <= 256
        and target["expected_subject"].strip() == target["expected_subject"]
        and all(32 < ord(c) < 127 for c in target["expected_subject"])
        and type(target["outbox_sha256"]) is str
        and SHA.fullmatch(target["outbox_sha256"])
        and type(target["head_hash"]) is str
        and SHA.fullmatch(target["head_hash"])
        and type(target["retained_batches"]) is int
        and 0 < target["retained_batches"] <= 10000
    )
    selector = target["api_selector"]
    check(
        type(selector) is dict
        and 0 < len(selector) <= 8
        and selector.get("app.kubernetes.io/component") == "api"
        and all(
            type(k) is str
            and 0 < len(k) <= 253
            and k.count("/") <= 1
            and ("/" not in k or all(NAME.fullmatch(p) for p in k.split("/")[0].split(".")))
            and LABEL.fullmatch(k.rsplit("/", 1)[-1])
            and type(v) is str
            and LABEL.fullmatch(v)
            for k, v in selector.items()
        )
    )
    scope = registered["registration"]["scope"]
    check(all(scope[field] == target[field] for field in ("cluster_uid", "node_uid", "boot_id")))
    check(registered["registration"]["capabilities"] == ["runtime_events"])
    check(registered["registration"]["revoked"] is False)


def verify_existing(directory, registered, target, phase, expected_uid):
    """Read-only signed-tail validation before ANY constructor or remote call.

    This function is also embedded verbatim in the pinned v0.259 Pod, so it
    imports only modules already present there. It supplies no fence authority.
    """
    from gpu_platform_agent.observation_outbox import inspect_retained_outbox

    if type(phase) is not int or phase not in (1, 2):
        raise ValueError("NodeRelayPhaseInvalid")
    if any(
        registered["registration"]["scope"][field] != target[field]
        for field in ("cluster_uid", "node_uid", "boot_id")
    ):
        raise ValueError("NodeRelaySourceScopeChanged")
    report = inspect_retained_outbox(directory, registered, expected_uid=expected_uid)
    count = target["retained_batches"]
    sessions = report["sessions"]
    if not (
        report["quarantined"] is False
        and report["lookup_before_retry_state_retained"] is True
        and report["retained"] == count
        and len(sessions) == 1
        and sessions[0]["session_id"] == target["session_id"]
        and sessions[0]["head_sequence"] == count
        and sessions[0]["head_hash"] == target["head_hash"]
    ):
        raise ValueError("NodeRelayRetainedTailChanged")
    session = sessions[0]
    if phase == 1:
        # ACK/witness writes legitimately change SQLite bytes after a failed
        # flush. Keep the same signed tail/head; do not demand the pristine
        # file hash again or delete committed receipts to make it match.
        acknowledged = report["acknowledged"]
        witnesses = report["archive_witnesses"]
        valid = (
            acknowledged == session["acknowledged_prefix"] == session["receipt_count"]
            and 0 <= acknowledged <= count
            and acknowledged <= witnesses <= min(acknowledged + 1, count)
            and session["fully_acknowledged"] == (acknowledged == count)
            and (acknowledged or witnesses or report["database_sha256"] == target["outbox_sha256"])
        )
    else:
        valid = (
            report["acknowledged"] == report["archive_witnesses"] == count
            and session["acknowledged_prefix"] == session["receipt_count"] == count
            and session["acknowledged_head_hash"] == target["head_hash"]
            and session["fully_acknowledged"] is True
        )
    if not valid:
        raise ValueError("NodeRelayAcknowledgementStateChanged")
    return report


def relay_existing(
    directory, private, target, phase, ca_sha256, *, expected_uid=10001, remote_factory=None
):
    """Serialize these relays without adding lock files; never create an outbox.

    The lock is advisory, not a fence for an observer that does not take it.
    Native creation needs a current UID/boot and closed-writer scope check.
    """
    import fcntl
    import os
    from pathlib import Path

    from gpu_platform_agent.observation_outbox import (
        ObservationOutbox,
        read_private_token,
        read_registration,
    )
    from gpu_platform_agent.observation_remote import ObservationRemote

    registered = read_registration(Path(private) / "registration.json")
    descriptor = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        before = verify_existing(directory, registered, target, phase, expected_uid)
        token = read_private_token(Path(private) / "source.token")
        origin = "https://gpu-platform-api." + target["namespace"] + ".svc.cluster.local:8443"
        remote = (remote_factory or ObservationRemote)(
            origin,
            token,
            ca_file=Path(private) / "api-ca.pem",
            ca_sha256=ca_sha256,
        )

        # This bounded acceptance joins already-central raw, not a new upload.
        # A missing receipt must stop BEFORE a POST, not merely be counted later.
        class ReadbackOnly:
            def archive_protocol(self):
                return remote.archive_protocol()

            def list_sessions(self):
                return remote.list_sessions()

            def get_session(self, sid):
                return remote.get_session(sid)

            def get_receipt(self, sid, seq):
                return remote.get_receipt(sid, seq)

            def get_archive(self, sid, seq):
                return remote.get_archive(sid, seq)

            def append_batch(self, envelope):
                raise ValueError("NodeRelayCentralReceiptMissing")

        box = ObservationOutbox(directory, registered)
        try:
            result = box.flush(ReadbackOnly(), verify_archives=True)
        finally:
            box.close()
        after = verify_existing(directory, registered, target, 2, expected_uid)
        if result["delivered"] != target["retained_batches"] - before["acknowledged"]:
            raise ValueError("NodeRelayAcknowledgementCountChanged")
        return {
            "delivered": result["delivered"],
            "submitted": 0,
            "retained": after["retained"],
            "acknowledged": after["acknowledged"],
            "archive_witnesses": after["archive_witnesses"],
            "before_database_sha256": before["database_sha256"],
            "after_database_sha256": after["database_sha256"],
            "head_hash": target["head_hash"],
            "source_private_key_read": False,
            "accounting_eligible": False,
            "execution_enabled": False,
        }
    finally:
        os.close(descriptor)


def render(target, registered, token, ca, ca_sha256, attempt_id):
    target = copy.deepcopy(target)
    validate_target(target, registered)
    # Embedded Python must not depend on dict insertion order across a
    # canonical JSON save/reload. Preserve one stable nested representation.
    target = _unique_json(canonical(target), "NodeRelayTargetInvalid")
    check(type(attempt_id) is str and str(UUID(attempt_id)) == attempt_id)
    check(
        type(token) is str
        and 0 < len(token) <= 16384
        and all(0x21 <= ord(c) <= 0x7E for c in token)
    )
    check(
        type(ca) is bytes
        and 0 < len(ca) <= 32768
        and type(ca_sha256) is str
        and SHA.fullmatch(ca_sha256)
    )
    check(hashlib.sha256(ca).hexdigest() == ca_sha256)
    ns = target["namespace"]  # API namespace and TLS origin remain unchanged.
    relay_ns = target.get("relay_namespace", ns)
    prefix = "observation-relay-" + UUID(attempt_id).hex[:16]
    labels = {"gpu-platform.dev/observation-relay": UUID(attempt_id).hex}
    sid = registered["registration"]["source_id"]
    path = "/var/lib/gpu-platform/boundary-observer/" + sid + "/outbox"
    inputs = {
        "registration.json": canonical(registered),
        "source.token": token.encode(),
        "api-ca.pem": ca,
    }
    hashes = {name: hashlib.sha256(raw).hexdigest() for name, raw in inputs.items()}

    def obj(kind, suffix, *, namespace=relay_ns, **fields):
        return {
            "apiVersion": "networking.k8s.io/v1" if kind == "NetworkPolicy" else "v1",
            "kind": kind,
            "metadata": {"namespace": namespace, "name": prefix + suffix, "labels": labels.copy()},
            **fields,
        }

    secret = obj(
        "Secret",
        "-input",
        type="Opaque",
        immutable=True,
        data={name: base64.b64encode(raw).decode() for name, raw in inputs.items()},
    )
    egress = obj(
        "NetworkPolicy",
        "-egress",
        spec={
            "podSelector": {"matchLabels": labels},
            "policyTypes": ["Ingress", "Egress"],
            "ingress": [],
            "egress": [
                {
                    "to": [
                        {
                            "namespaceSelector": {
                                "matchLabels": {"kubernetes.io/metadata.name": "kube-system"}
                            },
                            "podSelector": {"matchLabels": {"k8s-app": "kube-dns"}},
                        }
                    ],
                    "ports": [{"protocol": p, "port": 53} for p in ("UDP", "TCP")],
                },
                {
                    "to": [
                        {
                            "namespaceSelector": {
                                "matchLabels": {"kubernetes.io/metadata.name": ns}
                            },
                            "podSelector": {"matchLabels": target["api_selector"]},
                        }
                    ],
                    "ports": [{"protocol": "TCP", "port": 8443}],
                },
            ],
        },
    )
    ingress = obj(
        "NetworkPolicy",
        "-api",
        namespace=ns,
        spec={
            "podSelector": {"matchLabels": target["api_selector"]},
            "policyTypes": ["Ingress"],
            "ingress": [
                {
                    "from": [
                        {
                            "namespaceSelector": {
                                "matchLabels": {"kubernetes.io/metadata.name": relay_ns}
                            },
                            "podSelector": {"matchLabels": labels},
                        }
                    ],
                    "ports": [{"protocol": "TCP", "port": 8443}],
                }
            ],
        },
    )
    # Projected Secret symlinks are intentional here; only these pinned input
    # hashes are copied to regular owner-private files consumed by the agent.
    bootstrap = """import hashlib, os
from pathlib import Path
expected = EXPECTED
try:
    for name, checksum in expected.items():
        with open('/input/' + name, 'rb') as stream:
            raw = stream.read(32769)
        if not raw or len(raw) > 32768 or hashlib.sha256(raw).hexdigest() != checksum:
            raise ValueError()
        fd = os.open('/private/' + name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        try:
            offset = 0
            while offset < len(raw):
                written = os.write(fd, raw[offset:])
                if written <= 0:
                    raise OSError()
                offset += written
            os.fsync(fd)
        finally:
            os.close(fd)
except Exception:
    raise SystemExit('NodeRelayPrivateInputRejected') from None
""".replace("EXPECTED", repr(hashes))
    security = {
        "privileged": False,
        "allowPrivilegeEscalation": False,
        "readOnlyRootFilesystem": True,
        "capabilities": {"drop": ["ALL"]},
        "runAsNonRoot": True,
        "runAsUser": 10001,
    }
    resources = {
        "requests": {"cpu": "100m", "memory": "128Mi"},
        "limits": {"cpu": "500m", "memory": "256Mi"},
    }
    base = {
        "image": IMAGE,
        "imagePullPolicy": "Never",
        "securityContext": security,
        "resources": resources,
    }
    private = {"name": "private", "mountPath": "/private"}
    pods = []
    for number in (1, 2):
        relay = (
            inspect.getsource(verify_existing)
            + "\n"
            + inspect.getsource(relay_existing)
            + "\nimport json\ntry:\n    result = relay_existing('/outbox', '/private', "
            + repr(target)
            + ", "
            + str(number)
            + ", "
            + repr(ca_sha256)
            + ")\n"
            + "except Exception:\n    raise SystemExit('NodeRelayRejected') from None\n"
            + "print(json.dumps(result, sort_keys=True))\n"
        )
        pods.append(
            obj(
                "Pod",
                "-" + str(number),
                spec={
                    "nodeName": target["node"],
                    "restartPolicy": "Never",
                    "activeDeadlineSeconds": 180,
                    "automountServiceAccountToken": False,
                    "hostNetwork": False,
                    "hostPID": False,
                    "hostIPC": False,
                    "securityContext": {
                        "runAsUser": 10001,
                        "runAsNonRoot": True,
                        "fsGroup": 10001,
                        "seccompProfile": {"type": "RuntimeDefault"},
                    },
                    "initContainers": [
                        {
                            **copy.deepcopy(base),
                            "name": "private-input",
                            "command": ["python", "-I", "-B", "-c", bootstrap],
                            "volumeMounts": [
                                private,
                                {"name": "input", "mountPath": "/input", "readOnly": True},
                            ],
                        }
                    ],
                    "containers": [
                        {
                            **copy.deepcopy(base),
                            "name": "relay",
                            "command": ["python", "-I", "-B", "-c", relay],
                            "volumeMounts": [
                                private,
                                {"name": "outbox", "mountPath": "/outbox", "readOnly": False},
                            ],
                        }
                    ],
                    "volumes": [
                        {"name": "private", "emptyDir": {"medium": "Memory", "sizeLimit": "1Mi"}},
                        {
                            "name": "input",
                            "secret": {
                                "secretName": secret["metadata"]["name"],
                                "defaultMode": 0o440,
                            },
                        },
                        {"name": "outbox", "hostPath": {"path": path, "type": "Directory"}},
                    ],
                },
            )
        )
    value = {
        "contract": SPLIT_CONTRACT if "relay_namespace" in target else CONTRACT,
        "attempt_id": attempt_id,
        "target": copy.deepcopy(target),
        "registration_digest": digest(registered),
        "input_sha256": hashes,
        "image": IMAGE,
        "image_id": IMAGE_ID,
        "host_outbox_path": path,
        "objects": [secret, egress, ingress, *pods],
        "accounting_eligible": False,
        "execution_enabled": False,
        "new_observer_or_rbac": False,
        "socket_access": False,
        "original_raw_purge": False,
        "source_private_key_read": False,
    }
    value["plan_sha256"] = digest(value)
    return value


def validate(value, expected_sha256):
    check(type(value) is dict and type(expected_sha256) is str and SHA.fullmatch(expected_sha256))
    check(
        value.get("plan_sha256")
        == expected_sha256
        == digest({k: v for k, v in value.items() if k != "plan_sha256"})
    )
    secret = value["objects"][0]
    inputs = {name: base64.b64decode(raw, validate=True) for name, raw in secret["data"].items()}
    check(set(inputs) == {"source.token", "registration.json", "api-ca.pem"})
    registered = _unique_json(inputs["registration.json"], "NodeRelayRegistrationInvalid")
    expected = render(
        value["target"],
        registered,
        inputs["source.token"].decode("ascii"),
        inputs["api-ca.pem"],
        value["input_sha256"]["api-ca.pem"],
        value["attempt_id"],
    )
    check(value == expected)
    return value


def prepare(target_file, registration_file, token_file, ca_file, ca_sha256, directory, attempt_id):
    target = _unique_json(read_private(target_file, maximum=32768), "NodeRelayTargetInvalid")
    value = render(
        target,
        read_registration(registration_file),
        read_private_token(token_file),
        read_private(ca_file, maximum=32768),
        ca_sha256,
        attempt_id,
    )
    output = _new_directory(directory)
    _write_new(output / PLAN, value)
    descriptor = os.open(output, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)
    return {
        "contract": value["contract"],
        "plan_sha256": value["plan_sha256"],
        "cluster_mutated": False,
        "objects": len(value["objects"]),
        "source_private_key_read": False,
    }


def main():
    parser = argparse.ArgumentParser()
    for name in ("target-file", "registration-file", "token-file", "ca-file", "directory"):
        parser.add_argument("--" + name, required=True, type=Path)
    parser.add_argument("--ca-sha256", required=True)
    parser.add_argument("--attempt-id", required=True)
    args = parser.parse_args()
    try:
        result = prepare(
            args.target_file,
            args.registration_file,
            args.token_file,
            args.ca_file,
            args.ca_sha256,
            args.directory,
            args.attempt_id,
        )
    except Exception:
        print(json.dumps({"error": "NodeRelayPreparationFailed"}), file=sys.stderr)
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
