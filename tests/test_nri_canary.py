"""Offline canary startup, fail-closed source material, and a bounded fake peer."""

import json
import os
import time
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from uuid import uuid4

import pytest
from gpu_platform_agent import nri_canary
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.kubernetes_http import KubernetesHTTPS
from gpu_platform_agent.nri_canary import observe, open_source
from gpu_platform_agent.nri_identity import SourceIdentity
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
    scope = registered["registration"]["scope"]
    principal = "system:serviceaccount:gpu-platform-source-system1:boundary-observer1"

    class API:
        def __init__(self):
            self.calls = []
            self.responses = {
                "/apis/authentication.k8s.io/v1/selfsubjectreviews": {
                    "status": {"userInfo": {"username": principal}}
                },
                "/api/v1/namespaces/kube-system": {"metadata": {"uid": scope["cluster_uid"]}},
                "/api/v1/nodes/workstation1": {
                    "metadata": {"uid": scope["node_uid"], "name": "workstation1"},
                    "spec": {"unschedulable": False},
                    "status": {
                        "nodeInfo": {
                            "bootID": boot_id,
                            "containerRuntimeVersion": "containerd://test-build",
                        },
                        "conditions": [{"type": "Ready", "status": "True"}],
                    },
                },
            }

        def request(self, method, path, body=None):
            self.calls.append((method, path, body))
            return self.responses[path]

    api = API()
    identity = SourceIdentity(api, "workstation1", principal, boot_reader=lambda: boot_id)
    return source, secret, tmp_path / "outbox", registered, pod_uid, identity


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
    source, secret, path, registered, _, identity = material
    wrong = json.loads(source.read_text())
    wrong["registration"]["scope"]["boot_id"] = str(uuid4())
    source.write_text(json.dumps(wrong))
    with pytest.raises(ValueError, match="SourceBootChanged"):
        open_source(source, secret, path, identity=identity)
    assert not path.exists()
    source.write_text(json.dumps(registered))

    secret.write_text("0" * 64)
    with pytest.raises(ValueError, match="SourceKeyMismatch"):
        open_source(source, secret, path, identity=identity)
    assert not path.exists()

    secret.chmod(0o644)
    with pytest.raises(ValueError, match="PrivateSourceFileRequired"):
        open_source(source, secret, path, identity=identity)
    assert not path.exists()


def test_source_files_reject_symlink_and_duplicate_json(material, tmp_path):
    source, secret, path, registered, _, identity = material
    alias = tmp_path / "alias.key"
    alias.symlink_to(secret)
    with pytest.raises(OSError):
        open_source(source, alias, path, identity=identity)
    assert not path.exists()
    source.write_text('{"pod_uids":[],"pod_uids":[]}')
    with pytest.raises(ValueError, match="DuplicateSourceField"):
        open_source(source, secret, path, identity=identity)
    assert not path.exists()


@pytest.mark.parametrize(
    "change,reason",
    [
        ("principal", "SourcePrincipalChanged"),
        ("cluster", "SourceClusterChanged"),
        ("node_uid", "SourceNodeChanged"),
        ("node_name", "SourceNodeChanged"),
        ("boot", "SourceBootChanged"),
        ("not_ready", "SourceNodeNotReady"),
        ("runtime", "SourceRuntimeChanged"),
    ],
)
def test_authenticated_scope_mismatch_blocks_outbox_before_register(material, change, reason):
    source, secret, path, registered, _, identity = material
    values = identity.api.responses
    who = values["/apis/authentication.k8s.io/v1/selfsubjectreviews"]
    cluster = values["/api/v1/namespaces/kube-system"]
    node = values["/api/v1/nodes/workstation1"]
    if change == "principal":
        who["status"]["userInfo"]["username"] = "system:serviceaccount:other:observer"
    elif change == "cluster":
        cluster["metadata"]["uid"] = str(uuid4())
    elif change == "node_uid":
        node["metadata"]["uid"] = str(uuid4())
    elif change == "node_name":
        node["metadata"]["name"] = "workstation2"
    elif change == "boot":
        node["status"]["nodeInfo"]["bootID"] = str(uuid4())
    elif change == "not_ready":
        node["status"]["conditions"][0]["status"] = "False"
    else:
        node["status"]["nodeInfo"]["containerRuntimeVersion"] = "cri-o://test"
    with pytest.raises(ValueError, match=reason):
        open_source(source, secret, path, identity=identity)
    assert not path.exists()
    assert [(method, name) for method, name, _ in identity.api.calls] == [
        ("POST", "/apis/authentication.k8s.io/v1/selfsubjectreviews"),
        ("GET", "/api/v1/namespaces/kube-system"),
        ("GET", "/api/v1/nodes/workstation1"),
    ]


def test_duplicate_kubernetes_identity_field_blocks_source_before_outbox(material, tmp_path):
    source, secret, path, registered, _, identity = material
    token = tmp_path / "token"
    token.write_text("scoped-token")
    token.chmod(0o600)
    principal = identity.principal
    cluster_uid = registered["registration"]["scope"]["cluster_uid"]
    responses = iter(
        [
            json.dumps({"status": {"userInfo": {"username": principal}}}).encode(),
            ('{"metadata":{"uid":"' + cluster_uid + '","uid":"' + cluster_uid + '"}}').encode(),
        ]
    )

    class Opener:
        def open(self, _request, timeout):
            assert timeout == 5
            return BytesIO(next(responses))

    transport = KubernetesHTTPS.__new__(KubernetesHTTPS)
    transport.config = {"server": "https://kubernetes.default.svc", "token_file": str(token)}
    transport.http = Opener()
    identity.api = transport
    with pytest.raises(ProtocolError, match="duplicate field"):
        open_source(source, secret, path, identity=identity)
    assert not path.exists()


def test_identity_required_and_boot_swap_during_three_requests_fails(material):
    source, secret, path, registered, _, identity = material
    with pytest.raises(ValueError, match="SourceIdentityRequired"):
        open_source(source, secret, path, identity=None)
    current = registered["registration"]["scope"]["boot_id"]
    identity.boot_reader = iter([current, str(uuid4())]).__next__
    with pytest.raises(ValueError, match="SourceBootChanged"):
        open_source(source, secret, path, identity=identity)
    assert not path.exists()


@pytest.mark.parametrize(
    "server",
    [
        "http://kubernetes.default.svc",
        "https://user@kubernetes.default.svc",
        "https://kubernetes.default.svc/other",
    ],
)
def test_identity_transport_requires_fixed_https_origin_before_io(tmp_path, server):
    config = {
        "server": server,
        "ca_file": str(tmp_path / "ca.crt"),
        "ca_sha256": "0" * 64,
        "token_file": str(tmp_path / "token"),
        "node_name": "workstation1",
        "principal": "system:serviceaccount:gpu-platform-source-system1:boundary-observer1",
    }
    with pytest.raises(ValueError, match="InvalidSourceIdentityConfig"):
        SourceIdentity.connect(config)
    assert not (tmp_path / "ca.crt").exists()


@pytest.mark.parametrize(
    "node,principal",
    [
        ("Spark-6bd6", "system:serviceaccount:gpu-platform-source-system1:boundary-observer1"),
        ("workstation1", "system:serviceaccount:other:observer"),
        ("workstation1", "system:serviceaccount:Other:boundary-observer1"),
    ],
)
def test_s1_identity_rejects_unscoped_node_or_principal(node, principal):
    with pytest.raises(ValueError, match="InvalidSourceIdentityConfig"):
        SourceIdentity(object(), node, principal)


def test_s1_identity_accepts_a_target_pinned_node_and_namespace():
    principal = "system:serviceaccount:gpu-platform-pilot-system-v0201:boundary-observer1"
    identity = SourceIdentity(object(), "spark-6bd6", principal)
    assert identity.node_name == "spark-6bd6"
    assert identity.principal == principal


def test_canary_cli_passes_explicit_target_identity(monkeypatch, capsys):
    captured = {}

    def run(registration_file, key_file, outbox_directory, identity_config, **options):
        captured.update(
            registration_file=registration_file,
            key_file=key_file,
            outbox_directory=outbox_directory,
            identity_config=identity_config,
            options=options,
        )
        return {"state": "Gap"}

    monkeypatch.setattr(nri_canary, "run_s1", run)
    nri_canary.main(
        [
            "--registration-file",
            "/private/registration.json",
            "--key-file",
            "/private/private.key",
            "--outbox-directory",
            "/private/outbox",
            "--api-server",
            "https://kubernetes.default.svc",
            "--ca-file",
            "/private/ca.crt",
            "--ca-sha256",
            "a" * 64,
            "--token-file",
            "/private/token",
            "--node-name",
            "workstation1",
            "--principal",
            "system:serviceaccount:gpu-platform-pilot-system-v0201:boundary-observer1",
            "--duration-seconds",
            "17",
        ]
    )
    assert json.loads(capsys.readouterr().out) == {"state": "Gap"}
    assert captured == {
        "registration_file": "/private/registration.json",
        "key_file": "/private/private.key",
        "outbox_directory": "/private/outbox",
        "identity_config": {
            "server": "https://kubernetes.default.svc",
            "ca_file": "/private/ca.crt",
            "ca_sha256": "a" * 64,
            "token_file": "/private/token",
            "node_name": "workstation1",
            "principal": (
                "system:serviceaccount:gpu-platform-pilot-system-v0201:boundary-observer1"
            ),
        },
        "options": {"duration_seconds": 17},
    }


def test_canary_cli_passes_explicit_runtime_ready_receipt(monkeypatch, capsys):
    captured = {}

    def run(_registration, _key, _outbox, _identity, **options):
        captured.update(options)
        return {"state": "Gap"}

    monkeypatch.setattr(nri_canary, "run_s1", run)
    nri_canary.main(
        [
            "--registration-file",
            "/private/registration.json",
            "--key-file",
            "/private/private.key",
            "--outbox-directory",
            "/private/outbox",
            "--api-server",
            "https://kubernetes.default.svc",
            "--ca-file",
            "/private/ca.crt",
            "--ca-sha256",
            "a" * 64,
            "--token-file",
            "/private/token",
            "--node-name",
            "workstation1",
            "--principal",
            "system:serviceaccount:gpu-platform-pilot-system-v0201:boundary-observer1",
            "--duration-seconds",
            "17",
            "--ready-receipt-file",
            "/private/nri-runtime-ready.json",
        ]
    )
    assert json.loads(capsys.readouterr().out) == {"state": "Gap"}
    assert captured == {
        "duration_seconds": 17,
        "ready_receipt_path": "/private/nri-runtime-ready.json",
    }


def test_existing_outbox_registration_conflict_blocks_start(material):
    source, secret, path, registered, _, identity = material
    _, box = open_source(source, secret, path, identity=identity)
    box.close()
    registered["registration"]["revision"] += 1
    source.write_text(json.dumps(registered))
    with pytest.raises(ValueError, match="OutboxRegistrationChanged"):
        open_source(source, secret, path, identity=identity)


@pytest.mark.parametrize("mode", ["registration", "duration"])
def test_canary_preflight_failure_closes_connection_without_register(material, mode):
    source, secret, path, registered, _, identity = material
    _, box = open_source(source, secret, path, identity=identity)
    connection = ScriptedConnection([])
    try:
        changed = json.loads(json.dumps(registered))
        changed["registration"]["revision"] += 1
        with pytest.raises(ValueError, match="InvalidCanaryScope"):
            observe(
                connection,
                box,
                changed if mode == "registration" else registered,
                duration_seconds=600 if mode == "registration" else 601,
            )
        assert connection.closed and connection.writes == []
        assert box.status()["retained"] == 0
    finally:
        box.close()


def test_corrupt_retained_tail_blocks_registration(material):
    source, secret, path, registered, _, identity = material
    _, box = open_source(source, secret, path, identity=identity)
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
    source, secret, path, registered, _, identity = material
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
    _, box = open_source(source, secret, path, identity=identity)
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
    source, secret, path, registered, pod_uid, identity = material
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
    _, box = open_source(source, secret, path, identity=identity)
    try:
        result = observe(connection, box, registered, duration_seconds=0.08)
        writes = [Decoder().feed(raw)[0] for raw in connection.writes]
        assert writes[0].channel == RUNTIME
        assert decode("ttrpc.Request", writes[0].payload).method == "RegisterPlugin"
        assert [frame.channel for frame in writes[1:]] == [PLUGIN] * 3
        assert all(decode("ttrpc.Response", frame.payload).status.code == 0 for frame in writes[1:])
        assert result["state"] == "Gap" and result["gap_reason"] == "LocalClose"
        assert result["observation_end"] == "DurationElapsed"
        assert result["duration_seconds"] == 0.08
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


def test_synchronized_runtime_writes_one_durable_ready_receipt(material):
    source, secret, path, registered, _, identity = material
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
        ]
    )
    ready_path = path.parent / "nri-runtime-ready.json"
    _, box = open_source(source, secret, path, identity=identity)
    try:
        result = observe(
            connection,
            box,
            registered,
            duration_seconds=0.05,
            ready_receipt_path=ready_path,
        )
        receipt = json.loads(ready_path.read_text())
        assert result["runtime_synchronized"] is True
        assert result["observation_end"] == "DurationElapsed"
        assert result["ready_receipt_sha256"] == digest(receipt)
        assert receipt["runtime_synchronized"] is True
        assert receipt["sequence"] == 2
        assert receipt["head"] != "0" * 64
        assert receipt["accounting_eligible"] is False
        assert os.stat(ready_path).st_mode & 0o077 == 0
    finally:
        box.close()


@pytest.mark.parametrize("failure", ["terminal-sink", "interrupt", "shutdown", "partial-frame"])
def test_bounded_capture_never_completes_after_unplanned_or_nondurable_end(
    material, failure, monkeypatch
):
    source, secret, path, registered, _, identity = material
    frames = [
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
    ]
    if failure == "shutdown":
        frames.append(callback_frame(5, "Shutdown", message("Empty")()))
    if failure == "partial-frame":
        frames.append(callback_frame(5, "Shutdown", message("Empty")())[:3])
    connection = ScriptedConnection(frames)
    # Do not let host signing/fsync latency consume the 50ms fixture deadline
    # before the failure frame is delivered. Expire only after the scripted input.
    clock = [0.0]
    remaining_frames = iter(frames)

    def scripted_recv(_limit):
        try:
            return next(remaining_frames)
        except StopIteration:
            clock[0] = 1.0
            raise TimeoutError from None

    connection.recv = scripted_recv
    monkeypatch.setattr(nri_canary.time, "monotonic", lambda: clock[0])
    _, box = open_source(source, secret, path, identity=identity)
    original_append = box.append

    def fail_terminal(record):
        if record["body"]["kind"] == "Gap":
            raise OSError("synthetic terminal persistence failure")
        original_append(record)

    if failure == "terminal-sink":
        box.append = fail_terminal
    if failure == "interrupt":
        original_recv = connection.recv

        def interrupt(limit):
            if len(connection.writes) >= 3:
                raise KeyboardInterrupt
            return original_recv(limit)

        connection.recv = interrupt
    try:
        if failure == "shutdown":
            result = observe(connection, box, registered, duration_seconds=0.05)
            assert result["observation_end"] == "Unplanned"
            assert result["state"] == "Closed"
        else:
            exception = {
                "terminal-sink": ValueError,
                "interrupt": KeyboardInterrupt,
                "partial-frame": TimeoutError,
            }[failure]
            with pytest.raises(exception):
                observe(connection, box, registered, duration_seconds=0.05)
        assert box.status()["acknowledged"] == 0
    finally:
        box.close()
    assert connection.closed
    reopened = ObservationOutbox(path, registered)
    try:
        reopened.validate()
        assert reopened.status()["acknowledged"] == 0
        if failure == "terminal-sink":
            assert reopened.status()["retained"] == 2
        else:
            tail = json.loads(
                reopened.c.execute("SELECT raw FROM batches ORDER BY seq DESC LIMIT 1").fetchone()[
                    0
                ]
            )
            assert tail["kind"] == "Gap"
    finally:
        reopened.close()


def test_duration_before_synchronize_cannot_claim_planned_completion(material, monkeypatch):
    source, secret, path, registered, _, identity = material
    connection = ScriptedConnection([])
    _, box = open_source(source, secret, path, identity=identity)
    try:
        ticks = iter([0.0, 2.0])
        with monkeypatch.context() as clock:
            clock.setattr(nri_canary.time, "monotonic", lambda: next(ticks))
            with pytest.raises(ValueError, match="CanaryDurationBeforeReady"):
                observe(connection, box, registered, duration_seconds=1)
        assert box.status()["retained"] == 1 and box.status()["acknowledged"] == 0
        tail = json.loads(box.c.execute("SELECT raw FROM batches").fetchone()[0])
        assert tail["kind"] == "Gap" and tail["projection"] == [{"reason": "LocalClose"}]
    finally:
        box.close()
    assert connection.closed


def test_runtime_never_synchronized_never_writes_ready_receipt(material):
    source, secret, path, registered, _, identity = material
    connection = ScriptedConnection(
        [pack(Frame(RUNTIME, 1, 2, message("ttrpc.Response")().SerializeToString())), b""]
    )
    ready_path = path.parent / "nri-runtime-ready.json"
    _, box = open_source(source, secret, path, identity=identity)
    try:
        with pytest.raises(EOFError):
            observe(
                connection,
                box,
                registered,
                duration_seconds=1,
                ready_receipt_path=ready_path,
            )
        assert not ready_path.exists()
    finally:
        box.close()


def test_run_s1_preflights_before_dial_and_closes_outbox(material, monkeypatch):
    source, secret, path, registered, _, identity = material
    calls = []
    connection = ScriptedConnection([])

    def connect(config):
        calls.append("identity")
        assert config == {"test": "config"}
        return identity

    def dial():
        calls.append("dial")
        assert path.exists()
        return connection

    monkeypatch.setattr(SourceIdentity, "connect", connect)
    monkeypatch.setattr(nri_canary, "_dial_s1", dial)
    monkeypatch.setattr(
        nri_canary,
        "observe",
        lambda conn, box, reg, **kw: (
            calls.append("observe"),
            assert_observation_args(conn, box, reg, connection, registered, kw),
            {"state": "Gap"},
        )[-1],
    )
    assert nri_canary.run_s1(source, secret, path, {"test": "config"}, duration_seconds=1) == {
        "state": "Gap"
    }
    assert calls == ["identity", "dial", "observe"]
    assert (path / "canary-attempt").read_text() == "single-attempt\n"
    with pytest.raises(ValueError, match="SourceAttemptUsed"):
        nri_canary.run_s1(source, secret, path, {"test": "config"}, duration_seconds=1)
    assert calls == ["identity", "dial", "observe", "identity"]
    changed = json.loads(source.read_text())
    changed["registration"]["scope"]["boot_id"] = str(uuid4())
    source.write_text(json.dumps(changed))
    with pytest.raises(ValueError, match="SourceBootChanged"):
        nri_canary.run_s1(source, secret, path, {"test": "config"}, duration_seconds=1)
    assert calls == ["identity", "dial", "observe", "identity", "identity"]


def assert_observation_args(conn, box, reg, connection, registered, kwargs):
    assert conn is connection and reg == registered and box.registered == registered
    assert kwargs == {"duration_seconds": 1}


def test_run_s1_rejects_duration_without_identity_or_socket(material, monkeypatch):
    source, secret, path, _, _, _ = material
    monkeypatch.setattr(SourceIdentity, "connect", lambda _: pytest.fail("identity called"))
    monkeypatch.setattr(nri_canary, "_dial_s1", lambda: pytest.fail("dial called"))
    with pytest.raises(ValueError, match="InvalidCanaryScope"):
        nri_canary.run_s1(source, secret, path, {}, duration_seconds=601)
    assert not path.exists()


@pytest.mark.parametrize("duration", [301, 480, 600])
def test_longer_capture_still_uses_one_original_session_without_reconnect(
    material, monkeypatch, duration
):
    source, secret, path, _, _, identity = material
    connection = ScriptedConnection([])
    calls = []
    monkeypatch.setattr(SourceIdentity, "connect", lambda _: identity)
    monkeypatch.setattr(nri_canary, "_dial_s1", lambda: (calls.append("dial"), connection)[1])

    def capture(conn, box, reg, **kw):
        assert conn is connection and kw == {"duration_seconds": duration}
        calls.append("observe")
        return {"state": "Gap", "accounting_eligible": False}

    monkeypatch.setattr(nri_canary, "observe", capture)
    assert nri_canary.run_s1(source, secret, path, {}, duration_seconds=duration)["state"] == "Gap"
    with pytest.raises(ValueError, match="SourceAttemptUsed"):
        nri_canary.run_s1(source, secret, path, {}, duration_seconds=duration)
    assert calls == ["dial", "observe"]


def test_run_s1_socket_failure_burns_source_without_register(material, monkeypatch):
    source, secret, path, _, _, identity = material
    calls = []
    monkeypatch.setattr(SourceIdentity, "connect", lambda _: identity)

    def unavailable():
        calls.append("dial")
        raise FileNotFoundError("NRI socket absent")

    monkeypatch.setattr(nri_canary, "_dial_s1", unavailable)
    with pytest.raises(FileNotFoundError, match="NRI socket absent"):
        nri_canary.run_s1(source, secret, path, {}, duration_seconds=1)
    assert (path / "canary-attempt").exists()
    with pytest.raises(ValueError, match="SourceAttemptUsed"):
        nri_canary.run_s1(source, secret, path, {}, duration_seconds=1)
    assert calls == ["dial"]


def test_dial_s1_rejects_non_socket_before_connect(tmp_path, monkeypatch):
    path = tmp_path / "socket"
    path.write_text("not a socket")
    monkeypatch.setattr(nri_canary, "S1_SOCKET", str(path))
    monkeypatch.setattr(nri_canary.socket, "socket", lambda *_: pytest.fail("socket called"))
    with pytest.raises(ValueError, match="SourceSocketRequired"):
        nri_canary._dial_s1()
    alias = tmp_path / "alias"
    alias.symlink_to(path)
    monkeypatch.setattr(nri_canary, "S1_SOCKET", str(alias))
    with pytest.raises(ValueError, match="SourceSocketRequired"):
        nri_canary._dial_s1()


def test_single_attempt_claim_is_atomic_under_concurrent_restarts(tmp_path):
    def claim(_):
        try:
            nri_canary._claim_one_attempt(tmp_path)
            return "won"
        except ValueError as error:
            return str(error)

    with ThreadPoolExecutor(max_workers=20) as pool:
        results = list(pool.map(claim, range(20)))
    assert results.count("won") == 1
    assert results.count("SourceAttemptUsed") == 19
    assert (tmp_path / "canary-attempt").stat().st_mode & 0o077 == 0
