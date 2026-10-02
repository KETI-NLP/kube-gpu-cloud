"""Offline relay contract and original-outbox guards; no cluster or host mutation."""

# ruff: noqa: F811
import base64
import copy
import fcntl
import hashlib
import json
import os
import sqlite3
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from conftest import query
from gpu_platform_agent.observation_outbox import ObservationOutbox, inspect_retained_outbox
from gpu_platform_evidence import canonical, digest
from test_observation_archive import archived, verify  # noqa: F401
from test_observation_archive_outbox import ArchiveRemote, box_for
from test_observation_ingest import batches, obs, registration  # noqa: F401
from test_observation_outbox import put

from scripts import prepare_observation_node_relay as relay


def target(reg, report):
    return {
        **reg["registration"]["scope"],
        "namespace": "gpu-platform-pilot-release-v0235",
        "namespace_uid": str(uuid4()),
        "node": "workstation1",
        "expected_subject": "operator",
        "api_selector": {"app.kubernetes.io/component": "api"},
        "outbox_sha256": report["database_sha256"],
        "retained_batches": report["retained"],
        "session_id": report["sessions"][0]["session_id"],
        "head_hash": report["sessions"][0]["head_hash"],
    }


def private_file(path, raw):
    path.write_bytes(raw)
    path.chmod(0o600)
    return path


@pytest.fixture
def local(tmp_path):
    key, reg = registration()
    directory = tmp_path / "outbox"
    box = ObservationOutbox(directory, reg, key)
    try:
        for body in batches(reg):
            put(box, body)
    finally:
        box.close()
    report = inspect_retained_outbox(directory, reg, expected_uid=os.geteuid())
    return directory, reg, target(reg, report)


def plan(local):
    _, reg, pins = local
    ca = b"local fixture CA, NOT an actual TLS or cluster proof"
    return relay.render(
        pins, reg, "fixture-sensitive-token", ca, hashlib.sha256(ca).hexdigest(), str(uuid4())
    )


def test_bounded_plan_no_new_observer_signing_key_socket_rbac_gpu_or_outbox_creation(local):
    value = plan(local)
    assert relay.validate(value, value["plan_sha256"]) == value
    secret, egress, ingress, first, second = value["objects"]
    assert [x["kind"] for x in value["objects"]] == [
        "Secret",
        "NetworkPolicy",
        "NetworkPolicy",
        "Pod",
        "Pod",
    ]
    assert secret["immutable"] is True
    assert set(secret["data"]) == {"registration.json", "source.token", "api-ca.pem"}
    assert value["source_private_key_read"] is False
    assert not any(
        value[x]
        for x in (
            "accounting_eligible",
            "execution_enabled",
            "new_observer_or_rbac",
            "socket_access",
            "original_raw_purge",
        )
    )
    assert egress["spec"]["ingress"] == []
    assert egress["spec"]["egress"][1]["ports"] == [{"protocol": "TCP", "port": 8443}]
    assert ingress["spec"]["ingress"][0]["from"][0]["podSelector"] == egress["spec"]["podSelector"]
    for pod in (first, second):
        spec = pod["spec"]
        assert spec["nodeName"] == "workstation1" and spec["restartPolicy"] == "Never"
        assert not spec["automountServiceAccountToken"]
        assert not any(spec[k] for k in ("hostNetwork", "hostPID", "hostIPC"))
        assert spec["volumes"][-1]["hostPath"] == {
            "path": value["host_outbox_path"],
            "type": "Directory",
        }
        assert spec["volumes"][-1]["hostPath"]["path"].endswith("/outbox")
        assert len(spec["volumes"]) == 3
        for container in spec["containers"] + spec["initContainers"]:
            assert container["imagePullPolicy"] == "Never" and container["image"] == relay.IMAGE
            assert container["securityContext"]["runAsUser"] == 10001
            assert container["securityContext"]["capabilities"] == {"drop": ["ALL"]}
            assert container["securityContext"]["readOnlyRootFilesystem"]
            assert "nvidia.com/gpu" not in container["resources"]["limits"]
        assert spec["containers"][0]["command"][:4] == ["python", "-I", "-B", "-c"]
        compile(spec["containers"][0]["command"][4], "relay-pod", "exec")
        compile(spec["initContainers"][0]["command"][4], "input-pod", "exec")
    assert "fixture-sensitive-token" not in canonical(first).decode()
    assert "DirectoryOrCreate" not in canonical(value).decode()


def test_plan_roundtrip_and_target_nested_insertion_order_do_not_change_embedded_commands(local):
    _, reg, pins = local
    pins["api_selector"]["app.kubernetes.io/name"] = "gpu-platform"
    ca, attempt = b"fixture-ca", str(uuid4())
    checksum = hashlib.sha256(ca).hexdigest()
    value = relay.render(pins, reg, "fixture-token", ca, checksum, attempt)
    reloaded = json.loads(canonical(value))
    assert relay.validate(reloaded, value["plan_sha256"]) == value
    reverse = dict(reversed(list(pins.items())))
    reverse["api_selector"] = dict(reversed(list(pins["api_selector"].items())))
    assert relay.render(reverse, reg, "fixture-token", ca, checksum, attempt) == value


@pytest.mark.parametrize(
    "fault",
    [
        "scope-cluster",
        "scope-node",
        "scope-boot",
        "revoked",
        "capability",
        "batch-bool",
        "batch-zero",
        "batch-over",
        "hash",
        "head",
        "session",
        "subject",
        "selector",
        "selector-prefix",
        "unknown",
        "namespace",
        "node",
    ],
)
def test_invalid_target_rejected_before_writes(local, fault):
    _, reg, pins = copy.deepcopy(local)
    if fault.startswith("scope-"):
        field = {"scope-cluster": "cluster_uid", "scope-node": "node_uid", "scope-boot": "boot_id"}[
            fault
        ]
        pins[field] = str(uuid4())
    elif fault == "revoked":
        reg["registration"]["revoked"] = True
    elif fault == "capability":
        reg["registration"]["capabilities"] = ["runtime_events", "allocation"]
    elif fault.startswith("batch-"):
        pins["retained_batches"] = {"batch-bool": True, "batch-zero": 0, "batch-over": 10001}[fault]
    elif fault == "hash":
        pins["outbox_sha256"] = "g" * 64
    elif fault == "head":
        pins["head_hash"] = "A" * 64
    elif fault == "session":
        pins["session_id"] = "../other"
    elif fault == "subject":
        pins["expected_subject"] = " "
    elif fault == "selector":
        pins["api_selector"] = {}
    elif fault == "selector-prefix":
        pins["api_selector"]["bad\nprefix/key"] = "value"
    elif fault == "unknown":
        pins["extra"] = True
    else:
        pins[fault] = "../foreign"
    with pytest.raises(ValueError):
        relay.render(pins, reg, "token", b"ca", hashlib.sha256(b"ca").hexdigest(), str(uuid4()))


@pytest.mark.parametrize(
    "field",
    [
        "privileged",
        "host-root",
        "image",
        "token-mount",
        "gpu",
        "command",
        "api-egress",
        "api-ingress",
        "extra-secret",
        "authority",
        "unknown-plan",
    ],
)
def test_rehashed_unsafe_plan_cannot_authorize_changes(local, field):
    value = plan(local)
    spec = value["objects"][3]["spec"]
    if field == "privileged":
        spec["containers"][0]["securityContext"]["privileged"] = True
    elif field == "host-root":
        spec["volumes"][-1]["hostPath"]["path"] = "/"
    elif field == "image":
        spec["containers"][0]["image"] = "foreign:latest"
    elif field == "token-mount":
        spec["automountServiceAccountToken"] = True
    elif field == "gpu":
        spec["containers"][0]["resources"]["limits"]["nvidia.com/gpu"] = 1
    elif field == "command":
        spec["containers"][0]["command"] = ["sh"]
    elif field == "api-egress":
        value["objects"][1]["spec"]["egress"] = [{}]
    elif field == "api-ingress":
        value["objects"][2]["spec"]["ingress"] = [{}]
    elif field == "extra-secret":
        value["objects"][0]["data"]["private.key"] = base64.b64encode(b"not-a-key").decode()
    elif field == "authority":
        value["execution_enabled"] = True
    else:
        value["arbitrary"] = True
    value["plan_sha256"] = digest({k: v for k, v in value.items() if k != "plan_sha256"})
    with pytest.raises(ValueError):
        relay.validate(value, value["plan_sha256"])


@pytest.mark.parametrize("token", ["", "x\ny", "x y", "汉", "x" * 16385])
def test_unsafe_credential_never_rendered(local, token):
    _, reg, pins = local
    with pytest.raises(ValueError):
        relay.render(pins, reg, token, b"ca", hashlib.sha256(b"ca").hexdigest(), str(uuid4()))


def files(tmp_path, local):
    _, reg, pins = local
    return {
        "target_file": private_file(tmp_path / "target.json", canonical(pins)),
        "registration_file": private_file(tmp_path / "registration.json", canonical(reg)),
        "token_file": private_file(tmp_path / "source.token", b"fixture-sensitive-token"),
        "ca_file": private_file(tmp_path / "api-ca.pem", b"fixture-ca"),
        "ca_sha256": hashlib.sha256(b"fixture-ca").hexdigest(),
        "directory": tmp_path / "plan",
        "attempt_id": str(uuid4()),
    }


def test_prepare_private_durable_one_winner_no_network_and_no_overwrite(
    tmp_path, local, monkeypatch
):
    import socket

    monkeypatch.setattr(
        socket, "socket", lambda *a, **k: pytest.fail("offline rendering must not connect")
    )
    kwargs = files(tmp_path, local)
    calls = []
    original = os.fsync

    def fsync(fd):
        calls.append(os.fstat(fd).st_mode)
        return original(fd)

    monkeypatch.setattr(relay.os, "fsync", fsync)

    def create(_):
        try:
            return relay.prepare(**kwargs)
        except ValueError:
            return None

    with ThreadPoolExecutor(max_workers=8) as pool:
        outcomes = list(pool.map(create, range(16)))
    assert len([x for x in outcomes if x]) == 1
    result = next(x for x in outcomes if x)
    assert not result["cluster_mutated"] and not result["source_private_key_read"]
    directory = kwargs["directory"]
    path = directory / relay.PLAN
    assert directory.stat().st_mode & 0o777 == 0o700
    assert path.stat().st_mode & 0o777 == 0o600 and len(calls) == 3
    raw = path.read_bytes()
    value = relay.validate(json.loads(raw), result["plan_sha256"])
    assert len(value["objects"]) == 5
    with pytest.raises(ValueError):
        relay.prepare(**kwargs)
    assert path.read_bytes() == raw
    assert "fixture-sensitive-token" not in json.dumps(result)


@pytest.mark.parametrize(
    "fault", ["public", "symlink", "hardlink", "duplicate", "ca-hash", "existing"]
)
def test_private_inputs_or_destination_reject_without_leak(tmp_path, local, fault):
    kwargs = files(tmp_path, local)
    if fault == "public":
        kwargs["token_file"].chmod(0o644)
    elif fault == "symlink":
        alias = tmp_path / "alias"
        alias.symlink_to(kwargs["token_file"])
        kwargs["token_file"] = alias
    elif fault == "hardlink":
        os.link(kwargs["token_file"], tmp_path / "alias")
    elif fault == "duplicate":
        private_file(kwargs["target_file"], b'{"namespace":"first","namespace":"second"}')
    elif fault == "ca-hash":
        kwargs["ca_sha256"] = "0" * 64
    else:
        kwargs["directory"].mkdir()
    with pytest.raises((ValueError, OSError)):
        relay.prepare(**kwargs)
    assert not (kwargs["directory"] / relay.PLAN).exists()


def test_native_cli_redacts_errors_and_success_does_not_emit_secret(tmp_path, local):
    kwargs = files(tmp_path, local)
    command = [sys.executable, "-B", "-m", "scripts.prepare_observation_node_relay"]
    for key, value in kwargs.items():
        command += ["--" + key.replace("_", "-"), str(value)]
    success = subprocess.run(command, capture_output=True, text=True, timeout=30)
    assert success.returncode == 0, success.stderr
    assert json.loads(success.stdout)["cluster_mutated"] is False
    failed = subprocess.run(command, capture_output=True, text=True, timeout=30)
    assert failed.returncode == 1 and failed.stdout == ""
    assert json.loads(failed.stderr) == {"error": "NodeRelayPreparationFailed"}
    assert "fixture-sensitive-token" not in success.stdout + failed.stderr
    assert str(tmp_path) not in failed.stderr


def test_embedded_pod_code_native_failure_is_fixed_and_cannot_create_outbox(tmp_path, local):
    value = plan(local)
    private = tmp_path / "private"
    private.mkdir(mode=0o700)
    private_file(private / "registration.json", canonical(local[1]))
    absent = tmp_path / "absent-outbox"
    code = value["objects"][3]["spec"]["containers"][0]["command"][4]
    code = code.replace("'/outbox'", repr(str(absent))).replace("'/private'", repr(str(private)))
    result = subprocess.run(
        [sys.executable, "-I", "-B", "-c", code], capture_output=True, text=True, timeout=30
    )
    assert result.returncode == 1 and result.stdout == ""
    assert result.stderr.strip() == "NodeRelayRejected"
    assert not absent.exists()
    assert "fixture-sensitive-token" not in result.stderr and str(tmp_path) not in result.stderr


@pytest.mark.parametrize(
    "fault", ["missing", "public", "hash", "head", "session", "scope", "phase", "journal"]
)
def test_original_guard_rejects_before_constructor_remote_or_creating_outbox(
    tmp_path, local, fault, monkeypatch
):
    directory, reg, pins = local
    private = tmp_path / "private"
    private.mkdir(mode=0o700)
    private_file(private / "registration.json", canonical(reg))
    phase = 1
    if fault == "missing":
        directory = tmp_path / "absent"
    elif fault == "public":
        directory.chmod(0o755)
    elif fault == "hash":
        pins["outbox_sha256"] = "0" * 64
    elif fault == "head":
        pins["head_hash"] = "0" * 64
    elif fault == "session":
        pins["session_id"] = str(uuid4())
    elif fault == "scope":
        pins["boot_id"] = str(uuid4())
    elif fault == "phase":
        phase = True
    else:
        private_file(directory / "observation.sqlite-journal", b"pending")
    import gpu_platform_agent.observation_outbox as module

    monkeypatch.setattr(
        module, "ObservationOutbox", lambda *a, **k: pytest.fail("must not create or open writer")
    )
    with pytest.raises((ValueError, OSError)):
        relay.relay_existing(
            directory,
            private,
            pins,
            phase,
            "0" * 64,
            expected_uid=os.geteuid(),
            remote_factory=lambda *a, **k: pytest.fail("must not contact remote"),
        )
    assert not (tmp_path / "absent").exists()


@pytest.fixture
def ready(h, archived, tmp_path):
    for sequence in range(1, 4):
        verify(h, archived, sequence)
    box = box_for(tmp_path, archived)
    box.close()
    directory = tmp_path / "outbox"
    reg = archived[0][1]
    pins = target(reg, inspect_retained_outbox(directory, reg, expected_uid=os.geteuid()))
    private = tmp_path / "private"
    private.mkdir(mode=0o700)
    private_file(private / "registration.json", canonical(reg))
    private_file(private / "source.token", archived[0][2].encode())
    private_file(private / "api-ca.pem", b"fixture-ca")
    remote = ArchiveRemote(h, archived[0])
    remote.append_batch = lambda _: pytest.fail("readback-only relay must never submit")
    return directory, private, pins, reg, remote


def run(ready, phase=1):
    directory, private, pins, _, remote = ready
    return relay.relay_existing(
        directory,
        private,
        pins,
        phase,
        "0" * 64,
        expected_uid=os.geteuid(),
        remote_factory=lambda *a, **k: remote,
    )


def retained(directory):
    with sqlite3.connect(directory / "observation.sqlite") as c:
        return c.execute(
            "SELECT session,seq,raw,envelope FROM batches ORDER BY session,seq"
        ).fetchall()


def test_existing_original_ack_witness_then_restart_keeps_raw_and_central_accounting(h, ready):
    directory, _, pins, reg, _ = ready
    raw = retained(directory)
    tables = ("ledger", "usage_intervals", "credit_holds", "reservations", "quota_buckets")
    before = {t: query(h, f"SELECT * FROM control.{t}") for t in tables}
    first = run(ready)
    assert first["delivered"] == first["acknowledged"] == first["archive_witnesses"] == 3
    assert first["submitted"] == 0 and not first["execution_enabled"]
    assert relay.verify_existing(directory, reg, pins, 2, os.geteuid())["acknowledged"] == 3
    second = run(ready, 2)
    assert second["delivered"] == second["submitted"] == 0
    assert (
        second["before_database_sha256"]
        == second["after_database_sha256"]
        == first["after_database_sha256"]
    )
    assert raw == retained(directory)
    assert before == {t: query(h, f"SELECT * FROM control.{t}") for t in tables}
    assert run(ready, 1)["delivered"] == 0  # ambiguous successful phase1 response can resume


def test_missing_central_receipt_is_stopped_before_post_or_ack(ready):
    directory, _, _, _, remote = ready
    remote.get_receipt = lambda sid, seq: None
    before = hashlib.sha256((directory / "observation.sqlite").read_bytes()).hexdigest()
    with pytest.raises(ValueError, match="CentralReceiptMissing"):
        run(ready)
    assert hashlib.sha256((directory / "observation.sqlite").read_bytes()).hexdigest() == before


def test_same_directory_concurrent_writer_rejected_before_remote(ready):
    directory, private, pins, _, _ = ready
    descriptor = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with pytest.raises(BlockingIOError):
            relay.relay_existing(
                directory,
                private,
                pins,
                1,
                "0" * 64,
                expected_uid=os.geteuid(),
                remote_factory=lambda *a, **k: pytest.fail("no network on contention"),
            )
    finally:
        os.close(descriptor)
    assert run(ready)["acknowledged"] == 3


def test_post_commit_response_loss_reconciles_only_fully_acked_restart(ready, monkeypatch):
    import gpu_platform_agent.observation_outbox as module

    original = module.ObservationOutbox.flush

    def lost_response(self, remote, **kwargs):
        original(self, remote, **kwargs)
        raise OSError("fixture response dropped after durable ACKs")

    monkeypatch.setattr(module.ObservationOutbox, "flush", lost_response)
    with pytest.raises(OSError):
        run(ready)
    monkeypatch.setattr(module.ObservationOutbox, "flush", original)
    assert run(ready, 2)["delivered"] == 0


def test_partial_ack_failure_preserves_history_and_resumes_same_signed_tail(ready):
    directory, _, pins, reg, remote = ready
    original = remote.get_receipt

    def failed(sid, seq):
        if seq == 2:
            raise OSError("fixture transport interrupted")
        return original(sid, seq)

    remote.get_receipt = failed
    with pytest.raises(OSError):
        run(ready)
    report = inspect_retained_outbox(directory, reg, expected_uid=os.geteuid())
    assert report["acknowledged"] == report["archive_witnesses"] == 1
    assert report["retained"] == pins["retained_batches"] == 3 and not report["quarantined"]
    with pytest.raises(ValueError, match="AcknowledgementStateChanged"):
        run(ready, 2)  # a restart acceptance cannot pretend that partial ACKs are complete
    raw = retained(directory)
    with sqlite3.connect(directory / "observation.sqlite") as c:
        old_receipt = c.execute("SELECT receipt FROM acks WHERE seq=1").fetchone()[0]
    remote.get_receipt = original
    result = run(ready, 1)
    assert result["delivered"] == 2 and result["acknowledged"] == result["archive_witnesses"] == 3
    assert retained(directory) == raw
    with sqlite3.connect(directory / "observation.sqlite") as c:
        assert c.execute("SELECT receipt FROM acks WHERE seq=1").fetchone()[0] == old_receipt
    assert run(ready, 2)["delivered"] == 0


def test_archive_witness_commit_before_ack_failure_resumes_without_deleting_witness(
    ready, monkeypatch
):
    directory, _, pins, reg, _ = ready
    original = ObservationOutbox._acknowledge

    def interrupted(self, sid, seq, receipt):
        raise OSError("fixture stopped between witness commit and ACK")

    monkeypatch.setattr(ObservationOutbox, "_acknowledge", interrupted)
    with pytest.raises(OSError):
        run(ready)
    report = relay.verify_existing(directory, reg, pins, 1, os.geteuid())
    assert report["acknowledged"] == 0 and report["archive_witnesses"] == 1
    with sqlite3.connect(directory / "observation.sqlite") as c:
        witness = c.execute("SELECT body FROM archive_witnesses").fetchone()[0]
    monkeypatch.setattr(ObservationOutbox, "_acknowledge", original)
    assert run(ready)["acknowledged"] == 3
    with sqlite3.connect(directory / "observation.sqlite") as c:
        assert witness in [row[0] for row in c.execute("SELECT body FROM archive_witnesses")]


@pytest.mark.parametrize("fault", ["currentness", "epoch", "head", "receipt", "archive"])
def test_remote_currentness_or_raw_archive_drift_never_grants_authority(ready, fault):
    directory, _, _, _, remote = ready
    raw = retained(directory)
    if fault in {"currentness", "epoch", "head"}:
        original = remote.get_session

        def changed(sid):
            result = copy.deepcopy(original(sid))
            result[
                {"currentness": "current_registration", "epoch": "epoch", "head": "head_hash"}[
                    fault
                ]
            ] = {
                "currentness": False,
                "epoch": str(uuid4()),
                "head": "0" * 64,
            }[fault]
            return result

        remote.get_session = changed
    elif fault == "receipt":
        original = remote.get_receipt

        def changed(sid, seq):
            result = copy.deepcopy(original(sid, seq))
            result["execution_enabled"] = True
            return result

        remote.get_receipt = changed
    else:
        original = remote.get_archive

        def changed(sid, seq):
            result = copy.deepcopy(original(sid, seq))
            result["descriptor"]["execution_enabled"] = True
            return result

        remote.get_archive = changed
    with pytest.raises(ValueError):
        run(ready)
    assert raw == retained(directory)
