"""Local CPU/pipe/intent tests; no cluster, sudo, real kubelet or GPU action."""

import hashlib
import inspect
import io
import json
import signal
import subprocess
import sys
import threading
from types import SimpleNamespace

import pytest
from gpu_platform_evidence import canonical
from test_runtime_ssh_installer_transport import plan as ssh_plan

from scripts import check_kubelet_ssh_survival as cli
from scripts import runtime_kubelet_control_peer as peer
from scripts import runtime_kubelet_control_session as session
from scripts import runtime_retained_installer_stream as retained
from scripts import runtime_ssh_installer_transport as ssh


@pytest.fixture
def plan(tmp_path):
    return ssh_plan.__wrapped__(tmp_path)


def target():
    return dict(
        boot_id="TEST-boot",
        agent=dict(pid=21, start_ticks=100),
        containerd=dict(pid=22, start_ticks=110),
        kubelet=dict(pid=23, start_ticks=120),
    )


def held_reply():
    value = target()
    identities = [
        dict(value[name], parent_pid=1 if name == "agent" else 21, comm=comm, cgroup=peer.CGROUP)
        for name, comm in (("agent", "rke2"), ("containerd", "containerd"), ("kubelet", "kubelet"))
    ]
    record = dict(boot_id=value["boot_id"], identities=identities)
    return dict(
        profile=peer.PROFILE,
        state="Held",
        peer_pid=234,
        held_sha256=hashlib.sha256(canonical(record)).hexdigest(),
        **record,
        **peer.AUTHORITY,
    )


@pytest.fixture
def cpu(tmp_path):
    children = []

    def start(code):
        child = subprocess.Popen(
            [sys.executable, "-I", "-B", "-u", "-c", code],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            bufsize=0,
        )
        children.append(child)
        return child

    yield start
    for child in children:
        if not child.stdin.closed:
            child.stdin.close()
        child.wait(timeout=5)
        child.stdout.close()
        child.stderr.close()


def echo_code(*, delay=0, fault=None):
    reply = held_reply()
    if fault == "target":
        reply["identities"][2]["pid"] += 1
    if fault == "authority":
        reply["physical_return_verified"] = True
    return (
        "import json,sys,time;json.loads(sys.stdin.buffer.readline());time.sleep("
        + str(delay)
        + ");print("
        + repr(json.dumps(reply))
        + ",flush=True);r=json.loads(sys.stdin.buffer.readline());print(json.dumps(dict(profile="
        + repr(peer.PROFILE)
        + ",state='ClosedWithoutRestart',peer_pid=234,held_sha256=r['held_sha256'],GPU_invoked=False,physical_return_verified=False,settlement_authorized=False)),flush=True)"
    )


def test_cpu_same_pending_reply_no_resend_and_single_close(cpu):
    child = cpu(echo_code(delay=0.15))
    calls = []
    value = session.KubeletControlSession(child, lambda: calls.append(1), timeout=0.03)
    value.send(target())
    with pytest.raises(TimeoutError):
        value.receive()
    with pytest.raises(ValueError):
        value.send(target())
    value.port.timeout = 2
    held = value.receive()
    value.send(dict(operation="close", held_sha256=held["held_sha256"]))
    assert value.receive()["state"] == "ClosedWithoutRestart"
    with pytest.raises(ValueError):
        value.send(target())
    assert child.wait(timeout=5) == 0 and calls


@pytest.mark.parametrize("fault", ["target", "authority"])
def test_bad_reply_poisoned_no_signal_or_resynchronization(cpu, fault):
    child = cpu(echo_code(fault=fault))
    value = session.KubeletControlSession(child, lambda: None)
    value.send(target())
    with pytest.raises(ValueError):
        value.receive()
    assert value.poisoned
    with pytest.raises(ValueError):
        value.send(target())


def test_short_write_is_consumed_without_retry(cpu, monkeypatch):
    child = cpu("import sys;sys.stdin.buffer.read()")
    value = session.KubeletControlSession(child, lambda: None)
    monkeypatch.setattr(session.os, "write", lambda *_: 1)
    with pytest.raises(ValueError):
        value.send(target())
    assert value.poisoned and value.pending == "Held"
    with pytest.raises(ValueError):
        value.send(target())


def test_current_revocation_and_foreign_thread_reject_before_write(cpu):
    child = cpu("import sys;sys.stdin.buffer.read()")

    def deny():
        raise ValueError("TEST revoked")

    value = session.KubeletControlSession(child, deny)
    with pytest.raises(ValueError):
        value.send(target())
    assert value.pending is None
    errors = []

    def other():
        try:
            value.send(target())
        except ValueError:
            errors.append(1)

    thread = threading.Thread(target=other)
    thread.start()
    thread.join()
    assert errors == [1] and value.pending is None


@pytest.mark.parametrize("public", [True, False])
def test_exclusive_durable_signal_intent_no_replay(tmp_path, public):
    directory = tmp_path / "intent"
    directory.mkdir(mode=0o700)
    if public:
        directory.chmod(0o755)
        with pytest.raises(ValueError):
            peer.persist_intent(directory, {"TEST": True})
        return
    peer.persist_intent(directory, {"TEST": True})
    with pytest.raises(FileExistsError):
        peer.persist_intent(directory, {"TEST": True})
    assert (directory / "kubelet-control-intent.json").stat().st_mode & 0o777 == 0o600


@pytest.mark.parametrize("fault", [None, "agent", "containerd", "kubelet", "intent", "timeout"])
def test_one_signal_only_after_current_and_synced_intent(tmp_path, monkeypatch, fault):
    events = []

    class Handle:
        def __init__(self, name):
            self.name, self.fd = name, 123
            self.value = dict(pid=21 if name == "agent" else 23)

        def current(self):
            events.append(self.name)
            if self.name == fault:
                raise ValueError("TEST stale")

        def exited(self):
            return True

    def intent(*_):
        events.append("fsync")
        if fault == "intent":
            raise OSError("TEST fsync")

    def send(fd, sig):
        assert fd == 123 and sig == signal.SIGTERM
        events.append("signal")

    monkeypatch.setattr(peer, "persist_intent", intent)
    monkeypatch.setattr(peer.signal, "pidfd_send_signal", send)
    monkeypatch.setattr(peer, "replacement", lambda *_: None)
    handles = [Handle(n) for n in ("agent", "containerd", "kubelet")]
    if fault in {"agent", "containerd", "kubelet", "intent"}:
        with pytest.raises((ValueError, OSError)):
            peer.restart_once(tmp_path, "TEST", *handles, seconds=0)
        assert "signal" not in events
    else:
        result = peer.restart_once(tmp_path, "TEST", *handles, seconds=0)
        assert result["state"] == "RestartUncertain" and events.count("signal") == 1
        assert events.index("fsync") < events.index("signal")


@pytest.mark.parametrize("raw", [b"", b"{}", b'{"a":1,"a":2}\n', b'{"a":NaN}\n', b"x" * 16385])
def test_unbounded_partial_duplicate_nonfinite_input_rejected(monkeypatch, raw):
    monkeypatch.setattr(peer.sys, "stdin", SimpleNamespace(buffer=io.BytesIO(raw)))
    with pytest.raises((ValueError, TypeError)):
        peer.receive()


def test_closed_transport_purpose_no_native_packet(plan, tmp_path, monkeypatch):
    original = subprocess.Popen
    children = []

    def spawn(argv, **kwargs):
        assert "kubelet-control-probe/v1" in argv[-1]
        child = original(
            [sys.executable, "-I", "-B", "-c", "import sys;sys.stdin.buffer.read()"], **kwargs
        )
        children.append(child)
        return child

    monkeypatch.setattr(ssh, "_spawn", spawn)
    owner = ssh.OriginalSSHInstallerTransport(
        plan, lambda: True, tmp_path / "owner", purpose="kubelet-control"
    )
    from uuid import uuid4

    expected = dict(
        cluster_uid=str(uuid4()),
        node_uid=str(uuid4()),
        boot_id=plan["boot_id"],
        attempt_id=plan["attempt_id"],
        namespace="test-users",
        namespace_uid=str(uuid4()),
        executor_subject="TEST",
    )
    value = owner.launch_once(lambda: None, expected)
    try:
        assert type(value) is session.KubeletControlSession
        owner.purpose = "native"
        with pytest.raises(ValueError):
            owner.current()
    finally:
        owner.child.stdin.close()
        owner.child.wait(timeout=5)
        owner.child.stdout.close()
    with pytest.raises(ValueError):
        ssh.command(plan, purpose="arbitrary command")


def test_same_cpu_peer_retained_replies_and_terminal_across_unrelated_child_exit(tmp_path):
    tmp_path.chmod(0o700)
    code = (
        inspect.getsource(retained)
        + "\ns=ReplyStore(sys.argv[1]);c=subprocess.Popen([sys.executable,'-I','-B','-u','-c',sys.argv[2]],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=sys.stderr,bufsize=0);status=relay(c,sys.stdin.buffer,sys.stdout.buffer,s)\nif status: raise SystemExit(status)\n"
        + ssh.control_terminal_footer(str(tmp_path / "store"))
    )
    wrapper = subprocess.Popen(
        [sys.executable, "-I", "-B", "-u", "-c", code, str(tmp_path / "store"), echo_code()],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        bufsize=0,
    )
    try:
        value = session.KubeletControlSession(wrapper, lambda: None)
        value.send(target())
        held = value.receive()
        # Deliberately not a kubelet; real CPU child termination is fixture only.
        other = subprocess.Popen([sys.executable, "-I", "-B", "-c", "pass"])
        assert other.wait(timeout=5) == 0
        value.send(dict(operation="close", held_sha256=held["held_sha256"]))
        assert value.receive()["peer_pid"] == held["peer_pid"]
        terminal = value.receive_terminal()
        assert terminal["state"] == "TerminalRecorded" and terminal["reply_count"] == 2
        with pytest.raises(ValueError):
            value.receive_terminal()
        wrapper.stdin.close()
        assert wrapper.wait(timeout=5) == 0
        assert len(list((tmp_path / "store").glob("reply-*.json"))) == 2
        assert (
            json.loads((tmp_path / "store/terminal.json").read_bytes())["original_child_exit_code"]
            == 0
        )
    finally:
        if not wrapper.stdin.closed:
            wrapper.stdin.close()
        wrapper.wait(timeout=5)
        wrapper.stdout.close()
        wrapper.stderr.close()


@pytest.mark.parametrize("fault", [None, "hash", "duplicate", "boot", "bool", "extra"])
def test_target_file_closed_schema_hash_and_identity(tmp_path, fault):
    path = tmp_path / "targets.json"
    value = {"test": target()}
    if fault == "boot":
        value["test"]["boot_id"] = "wrong"
    if fault == "duplicate":
        value["test"]["kubelet"]["pid"] = 21
    if fault == "bool":
        value["test"]["agent"]["pid"] = True
    if fault == "extra":
        value["test"]["command"] = "TEST"
    raw = canonical(value)
    path.write_bytes(raw)
    path.chmod(0o600)
    digest = "a" * 64 if fault == "hash" else hashlib.sha256(raw).hexdigest()
    rows = [dict(name="test", expected=dict(boot_id="TEST-boot"))]
    if fault:
        with pytest.raises(ValueError):
            cli.read_targets(path, digest, rows)
    else:
        assert cli.read_targets(path, digest, rows) == value


def test_intent_competing_writers_exactly_one(tmp_path):
    tmp_path.chmod(0o700)
    outcomes = []

    def write():
        try:
            peer.persist_intent(tmp_path, {"TEST": True})
            outcomes.append("written")
        except FileExistsError:
            outcomes.append("consumed")

    workers = [threading.Thread(target=write) for _ in range(2)]
    for worker in workers:
        worker.start()
    for worker in workers:
        worker.join()
    assert sorted(outcomes) == ["consumed", "written"]


@pytest.mark.parametrize("fault", [None, "post-intent-agent", "post-intent-kubelet"])
def test_positive_replacement_and_post_intent_identity_race(tmp_path, monkeypatch, fault):
    calls = []
    synced = []

    class Handle:
        def __init__(self, name):
            self.name = name
            self.fd = 88
            self.value = dict(pid=21 if name == "agent" else 23)

        def current(self):
            if synced and fault == "post-intent-" + self.name:
                raise ValueError("TEST identity changed after intent")

        def exited(self):
            return True

        def close(self):
            calls.append("closed-new-pidfd")

    monkeypatch.setattr(peer, "persist_intent", lambda *_: synced.append(True))
    monkeypatch.setattr(peer.signal, "pidfd_send_signal", lambda *_: calls.append("signal"))
    monkeypatch.setattr(peer, "replacement", lambda *_: dict(pid=24, start_ticks=130))
    monkeypatch.setattr(peer, "Held", lambda *_: Handle("replacement"))
    handles = [Handle(name) for name in ("agent", "containerd", "kubelet")]
    if fault:
        with pytest.raises(ValueError):
            peer.restart_once(tmp_path, "TEST", *handles)
        assert not calls and synced
    else:
        result = peer.restart_once(tmp_path, "TEST", *handles)
        assert result["state"] == "ReplacementObserved"
        assert result["old_pidfd_exited"] and calls == ["signal", "closed-new-pidfd"]


@pytest.mark.parametrize("fault", [None, "start", "parent", "cgroup", "comm"])
def test_real_cpu_pidfd_bound_to_declared_fixture_only(cpu, monkeypatch, fault):
    child = cpu("import sys;sys.stdin.buffer.read()")
    value = dict(
        pid=child.pid,
        start_ticks=123,
        parent_pid=21,
        comm="kubelet",
        cgroup=peer.CGROUP,
        executable_sha256="a" * 64,
    )
    if fault:
        value[
            {"start": "start_ticks", "parent": "parent_pid", "cgroup": "cgroup", "comm": "comm"}[
                fault
            ]
        ] = "TEST wrong"

    def identity(pid, *, with_digest=True):
        assert pid == child.pid
        return dict(value, executable_sha256=value["executable_sha256"] if with_digest else None)

    monkeypatch.setattr(peer, "identity", identity)  # Synthetic metadata, never host authority.
    if fault:
        with pytest.raises(ValueError):
            peer.Held(child.pid, 123, "kubelet", 21)
    else:
        held = peer.Held(child.pid, 123, "kubelet", 21)
        try:
            held.current()
            child.stdin.close()
            assert child.wait(timeout=5) == 0 and held.exited()
            with pytest.raises(ValueError):
                held.current()
        finally:
            held.close()


def test_caller_mutating_returned_reply_cannot_change_internal_request(cpu):
    child = cpu(echo_code())
    value = session.KubeletControlSession(child, lambda: None)
    value.send(target())
    result = value.receive()
    token = result["held_sha256"]
    result["held_sha256"] = "wrong"
    value.send(dict(operation="close", held_sha256=token))
    assert value.receive()["state"] == "ClosedWithoutRestart"


@pytest.mark.parametrize("fault", ["inventory", "exit", "authority", "lost", "uncertain"])
def test_invalid_retained_terminal_cannot_finish_probe(cpu, monkeypatch, fault):
    child = cpu("import sys;sys.stdin.buffer.read()")
    value = session.KubeletControlSession(child, lambda: None)
    value.finished = True
    value.reply_hashes = ["a" * 64, "b" * 64]
    record = dict(
        profile="gpu-platform-retained-installer-inspection/v1",
        state="TerminalRecorded",
        historical_metadata_only=True,
        original_child_exit_code_recorded=0,
        reply_count=2,
        directory_matches_original_pin=True,
        reply_inventory_sha256=hashlib.sha256(retained.encoded(value.reply_hashes)).hexdigest(),
        execution_enabled=False,
        original_process_live_verified=False,
        original_process_end_verified=False,
        physical_return_verified=False,
        settlement_authorized=False,
        transport_flags_recorded=dict(delivery_lost=False, input_uncertain=False),
    )
    if fault == "inventory":
        record["reply_inventory_sha256"] = "wrong"
    elif fault == "exit":
        record["original_child_exit_code_recorded"] = 1
    elif fault == "authority":
        record["physical_return_verified"] = True
    else:
        record["transport_flags_recorded"][
            "delivery_lost" if fault == "lost" else "input_uncertain"
        ] = True
    monkeypatch.setattr(
        value.port, "_line", lambda: dict(event="RetainedControlTerminal", inspection=record)
    )
    with pytest.raises(ValueError):
        value.receive_terminal()
    assert value.poisoned and value.terminal is None
