"""Offline canary startup, fail-closed source material, and a bounded fake peer."""

import json
import os
import time
from uuid import uuid4

import pytest
from gpu_platform_agent import nri_canary
from gpu_platform_agent.nri_canary import observe, open_source
from gpu_platform_agent.observation_outbox import ObservationOutbox
from gpu_platform_evidence import digest
from gpu_platform_evidence.nri_wire import PLUGIN, RUNTIME, Decoder, Frame, decode, message, pack
from test_observation_ingest import batches, registration


@pytest.fixture
def material(tmp_path, monkeypatch):
    key, registered = registration()
    pod_uid = str(uuid4())
    registered["pod_uids"] = [pod_uid]
    source = tmp_path / "registration.json"
    secret = tmp_path / "private.key"
    source.write_text(json.dumps(registered))
    secret.write_text(key + "\n")
    source.chmod(0o600)
    secret.chmod(0o600)
    boot_id = registered["registration"]["scope"]["boot_id"]
    monkeypatch.setattr(nri_canary, "current_boot_id", lambda: boot_id)
    return source, secret, tmp_path / "outbox", registered, pod_uid


def callback_frame(stream, method, body):
    request = message("ttrpc.Request")(
        service="nri.pkg.api.v1alpha1.Plugin",
        method=method,
        payload=body.SerializeToString(),
    )
    return pack(Frame(PLUGIN, stream, 1, request.SerializeToString()))


class ScriptedConnection:
    def __init__(self, frames):
        self.frames = iter(frames)
        self.writes = []
        self.timeout = 0
        self.closed = False

    def settimeout(self, value):
        self.timeout = value

    def sendall(self, raw):
        self.writes.append(raw)

    def recv(self, _limit):
        try:
            return next(self.frames)
        except StopIteration:
            time.sleep(min(self.timeout, 0.01))
            raise TimeoutError from None

    def close(self):
        self.closed = True


def test_invalid_source_fails_before_creating_outbox(material):
    source, secret, path, registered, _ = material
    wrong = json.loads(source.read_text())
    wrong["registration"]["scope"]["boot_id"] = str(uuid4())
    source.write_text(json.dumps(wrong))
    with pytest.raises(ValueError, match="SourceBootChanged"):
        open_source(source, secret, path)
    assert not path.exists()
    source.write_text(json.dumps(registered))

    secret.write_text("0" * 64)
    with pytest.raises(ValueError, match="SourceKeyMismatch"):
        open_source(source, secret, path)
    assert not path.exists()

    secret.chmod(0o644)
    with pytest.raises(ValueError, match="PrivateSourceFileRequired"):
        open_source(source, secret, path)
    assert not path.exists()


def test_source_files_reject_symlink_and_duplicate_json(material, tmp_path):
    source, secret, path, registered, _ = material
    alias = tmp_path / "alias.key"
    alias.symlink_to(secret)
    with pytest.raises(OSError):
        open_source(source, alias, path)
    assert not path.exists()
    source.write_text('{"pod_uids":[],"pod_uids":[]}')
    with pytest.raises(ValueError, match="DuplicateSourceField"):
        open_source(source, secret, path)
    assert not path.exists()


def test_existing_outbox_registration_conflict_blocks_start(material):
    source, secret, path, registered, _ = material
    _, box = open_source(source, secret, path)
    box.close()
    registered["registration"]["revision"] += 1
    source.write_text(json.dumps(registered))
    with pytest.raises(ValueError, match="OutboxRegistrationChanged"):
        open_source(source, secret, path)


@pytest.mark.parametrize("mode", ["registration", "duration"])
def test_canary_preflight_failure_closes_connection_without_register(material, mode):
    source, secret, path, registered, _ = material
    _, box = open_source(source, secret, path)
    connection = ScriptedConnection([])
    try:
        changed = json.loads(json.dumps(registered))
        changed["registration"]["revision"] += 1
        with pytest.raises(ValueError, match="InvalidCanaryScope"):
            observe(
                connection,
                box,
                changed if mode == "registration" else registered,
                duration_seconds=300 if mode == "registration" else 301,
            )
        assert connection.closed and connection.writes == []
        assert box.status()["retained"] == 0
    finally:
        box.close()


def test_corrupt_retained_tail_blocks_registration(material):
    source, secret, path, registered, _ = material
    _, box = open_source(source, secret, path)
    body = batches(registered)[0]
    box.append({"body": body, "head": digest(body)})
    with box.c:
        box.c.execute("DROP TRIGGER batch_update")
        box.c.execute("UPDATE batches SET raw='{}'")
    connection = ScriptedConnection([])
    try:
        with pytest.raises(ValueError, match="LocalTailCorrupt"):
            observe(connection, box, registered, duration_seconds=1)
        assert connection.closed and connection.writes == []
    finally:
        box.close()


def test_transport_eof_keeps_gap_without_reconnect(material):
    source, secret, path, registered, _ = material
    connection = ScriptedConnection(
        [
            pack(Frame(RUNTIME, 1, 2, message("ttrpc.Response")().SerializeToString())),
            callback_frame(
                1,
                "Configure",
                message("ConfigureRequest")(
                    runtime_name=registered["runtime_name"],
                    runtime_version=registered["runtime_version"],
                ),
            ),
            callback_frame(3, "Synchronize", message("SynchronizeRequest")()),
            b"",
        ]
    )
    _, box = open_source(source, secret, path)
    try:
        with pytest.raises(EOFError):
            observe(connection, box, registered, duration_seconds=1)
        assert connection.closed
        assert len(connection.writes) == 3  # Register, Configure ACK, Sync ACK.
        assert box.status()["retained"] == 3 and box.status()["acknowledged"] == 0
        tail = json.loads(
            box.c.execute("SELECT raw FROM batches ORDER BY seq DESC LIMIT 1").fetchone()[0]
        )
        assert tail["kind"] == "Gap" and tail["projection"] == [{"reason": "TransportEOF"}]
    finally:
        box.close()


def test_fake_peer_callback_is_durable_before_ack_and_canary_stops(material):
    source, secret, path, registered, pod_uid = material
    pod = message("PodSandbox")(
        id="a" * 64,
        uid=pod_uid,
        name="rank-0",
        namespace="fixture",
        runtime_handler="nvidia",
        annotations={"secret": "never-store"},
    )
    container = message("Container")(
        id="b" * 64,
        pod_sandbox_id=pod.id,
        name="worker",
        state=1,
        env=["TOKEN=never-store"],
    )
    connection = ScriptedConnection(
        [
            pack(Frame(RUNTIME, 1, 2, message("ttrpc.Response")().SerializeToString())),
            callback_frame(
                1,
                "Configure",
                message("ConfigureRequest")(
                    runtime_name=registered["runtime_name"],
                    runtime_version=registered["runtime_version"],
                ),
            ),
            callback_frame(3, "Synchronize", message("SynchronizeRequest")()),
            callback_frame(
                5,
                "StateChange",
                message("StateChangeEvent")(event=6, pod=pod, container=container),
            ),
        ]
    )
    _, box = open_source(source, secret, path)
    try:
        result = observe(connection, box, registered, duration_seconds=0.08)
        writes = [Decoder().feed(raw)[0] for raw in connection.writes]
        assert writes[0].channel == RUNTIME
        assert decode("ttrpc.Request", writes[0].payload).method == "RegisterPlugin"
        assert [frame.channel for frame in writes[1:]] == [PLUGIN] * 3
        assert all(decode("ttrpc.Response", frame.payload).status.code == 0 for frame in writes[1:])
        assert result["state"] == "Gap" and result["gap_reason"] == "LocalClose"
        assert result["sequence"] == 4
        assert not any(
            result[key] for key in ("accounting_eligible", "release_verified", "execution_enabled")
        )
    finally:
        box.close()
    assert connection.closed
    reopened = ObservationOutbox(path, registered)
    try:
        assert reopened.lookup(result["session_id"], 4, result["head"])
        assert reopened.status()["retained"] == 4 and reopened.status()["acknowledged"] == 0
        raws = "".join(row[0] for row in reopened.c.execute("SELECT raw FROM batches"))
        assert "never-store" not in raws
        assert os.stat(path / "observation.sqlite").st_mode & 0o077 == 0
    finally:
        reopened.close()
