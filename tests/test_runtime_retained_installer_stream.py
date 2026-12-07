"""Real CPU child/pipe/storage. No SSH, kubelet, GPU or cluster authority."""

import errno
import inspect
import io
import json
import os
import select
import subprocess
import sys
import threading

import pytest

from scripts import runtime_retained_installer_stream as module

PEER = """import json,sys
for line in sys.stdin.buffer:
 value=json.loads(line)
 print(json.dumps({'answer':value['sequence']}),flush=True)
"""


@pytest.fixture
def owned(tmp_path):
    children, stores = [], []

    def make(code=PEER):
        store = module.ReplyStore(tmp_path / ("session-" + str(len(stores))))
        stores.append(store)
        child = subprocess.Popen(
            [sys.executable, "-I", "-B", "-u", "-c", code],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            bufsize=0,
        )
        children.append(child)
        return child, store

    yield make
    for child in children:
        if not child.stdin.closed:
            child.stdin.close()
        if child.poll() is None:
            child.terminate()  # Disposable TEST child only, never product recovery.
        child.wait(timeout=5)
        child.stdout.close()
        child.stderr.close()
    for store in stores:
        store.close()


class CheckedOutput(io.BytesIO):
    def __init__(self, store):
        super().__init__()
        self.store = store

    def write(self, raw):
        # Every delivered byte already exists in the original fsynced reply.
        kept = (self.store.directory / f"reply-{self.store.index:05d}.json").read_bytes()
        assert bytes(raw) == kept
        return super().write(raw)


def test_original_replies_are_stored_before_delivery_and_child_exit_is_distinct(owned):
    child, store = owned()
    output = CheckedOutput(store)
    assert module.relay(child, io.BytesIO(b'{"sequence":1}\n{"sequence":2}\n'), output, store) == 0
    assert output.getvalue() == b'{"answer": 1}\n{"answer": 2}\n'
    terminal = json.loads((store.directory / "terminal.json").read_bytes())
    assert terminal["original_child_exit_code"] == 0 and terminal["replies"] == 2
    assert not terminal["physical_return_or_settlement_authority"]
    assert not terminal["delivery_lost"] and not terminal["input_uncertain"]
    assert all(p.stat().st_mode & 0o777 == 0o600 for p in store.directory.iterdir())


def test_child_terminal_nonzero_is_not_rewritten_as_success(owned):
    child, store = owned("import sys;sys.stdin.buffer.read();print('{}',flush=True);sys.exit(7)")
    assert module.relay(child, io.BytesIO(), io.BytesIO(), store) == 7
    assert (
        json.loads((store.directory / "terminal.json").read_bytes())["original_child_exit_code"]
        == 7
    )


def test_delivery_loss_keeps_same_child_replies_and_terminal_without_resend(owned):
    child, store = owned(
        "import sys;sys.stdin.buffer.read();print('{\"end\":1}',flush=True);print('{\"end\":2}',flush=True)"
    )

    class Lost(io.BytesIO):
        def write(self, raw):
            raise BrokenPipeError("TEST lost original delivery")

    assert module.relay(child, io.BytesIO(), Lost(), store) == 0
    assert store.index == 2
    assert (store.directory / "reply-00002.json").read_bytes() == b'{"end":2}\n'
    assert json.loads((store.directory / "terminal.json").read_bytes())["delivery_lost"]


@pytest.mark.parametrize("fault", ["disk-full", "fsync", "replaced"])
def test_failed_store_never_delivers_reply_or_retries_or_terminates_child(
    owned, monkeypatch, fault
):
    child, store = owned(
        "import sys,time;print('{}',flush=True);sys.stdin.buffer.read();time.sleep(60)"
    )
    reader, writer = os.pipe()
    incoming = os.fdopen(reader, "rb", buffering=0)
    output = io.BytesIO()
    if fault == "disk-full":
        original = module.os.write

        def write(fd, raw):
            if fd != child.stdin.fileno():
                raise OSError(errno.ENOSPC, "TEST full")
            return original(fd, raw)

        monkeypatch.setattr(module.os, "write", write)
    elif fault == "fsync":
        monkeypatch.setattr(
            module.os, "fsync", lambda fd: (_ for _ in ()).throw(OSError(errno.EIO, "TEST fsync"))
        )
    else:
        store.directory.rename(store.directory.with_name("old-session"))
        store.directory.mkdir(mode=0o700)
    try:
        with pytest.raises((OSError, ValueError)):
            module.relay(child, incoming, output, store)
        assert not output.getvalue() and child.poll() is None
    finally:
        os.close(writer)
        # Allow only this original TEST feeder to finish after EOF.
        for thread in threading.enumerate():
            if thread.name == "original-installer-input":
                thread.join(timeout=2)
        incoming.close()


@pytest.mark.parametrize(
    "raw", [b"{}", b"x" * (module.MAX_REPLY + 1) + b"\n"], ids=["partial", "oversized"]
)
def test_invalid_partial_or_oversized_reply_never_reaches_controller(owned, raw):
    code = (
        "import sys;sys.stdin.buffer.read();sys.stdout.buffer.write("
        + repr(raw)
        + ");sys.stdout.buffer.flush()"
    )
    # Avoid an argv size limit; use a short generator for the large reply.
    if len(raw) > module.MAX_REPLY:
        code = "import sys;sys.stdin.buffer.read();sys.stdout.buffer.write(b'x'*2097153+b'\\n');sys.stdout.buffer.flush()"
    child, store = owned(code)
    output = io.BytesIO()
    with pytest.raises(ValueError):
        module.relay(child, io.BytesIO(), output, store)
    assert not output.getvalue() and not list(store.directory.glob("reply-*"))


def test_exclusive_session_and_reply_never_repair_or_adopt(owned):
    _, store = owned()
    with pytest.raises(FileExistsError):
        module.ReplyStore(store.directory)
    store.put("kept.json", b"first")
    with pytest.raises(FileExistsError):
        store.put("kept.json", b"second")
    assert store.poisoned and (store.directory / "kept.json").read_bytes() == b"first"
    with pytest.raises(ValueError):
        store.put("new.json", b"no")


def test_stream_claim_is_durable_before_forwarding_any_private_input(owned):
    child, store = owned()

    class Input(io.BytesIO):
        def readline(self, maximum=-1):
            claim = json.loads((store.directory / "stream-intent.json").read_bytes())
            assert claim["original_child_pid"] == child.pid
            assert claim["automatic_retry"] is False
            return super().readline(maximum)

    assert module.relay(child, Input(b'{"sequence":1}\n'), io.BytesIO(), store) == 0
    assert store.claimed and store.stream_intent_sha256


def test_consumed_store_cannot_attach_a_different_live_child_after_stream_failure(
    owned, monkeypatch
):
    child, store = owned(
        "import sys;sys.stdin.buffer.read();sys.stdout.buffer.write(b'partial');sys.stdout.buffer.flush()"
    )
    with pytest.raises(ValueError):
        module.relay(child, io.BytesIO(), io.BytesIO(), store)
    assert store.claimed and store.poisoned
    other, _ = owned()
    with pytest.raises(ValueError):
        module.relay(other, io.BytesIO(b'{"sequence":9}\n'), io.BytesIO(), store)
    assert other.poll() is None and not other.stdin.closed


def test_successful_store_cannot_be_reused_for_another_original_child(owned):
    first, store = owned()
    assert module.relay(first, io.BytesIO(), io.BytesIO(), store) == 0
    second, _ = owned()
    with pytest.raises(ValueError):
        module.relay(second, io.BytesIO(), io.BytesIO(), store)
    assert second.poll() is None


@pytest.mark.parametrize("fault", ["unlink", "hardlink"])
def test_response_name_loss_or_link_race_after_fsync_cannot_be_delivered(owned, monkeypatch, fault):
    import stat

    child, store = owned("import sys;sys.stdin.buffer.read();print('{}',flush=True)")
    fsync = os.fsync
    changed = []

    def sync(fd):
        fsync(fd)
        if (
            stat.S_ISREG(os.fstat(fd).st_mode)
            and not changed
            and (store.directory / "reply-00001.json").exists()
        ):
            changed.append(True)
            path = store.directory / "reply-00001.json"
            if fault == "unlink":
                path.unlink()
            else:
                os.link(path, store.directory / "unexpected-alias")

    monkeypatch.setattr(module.os, "fsync", sync)
    output = io.BytesIO()
    with pytest.raises((ValueError, FileNotFoundError)):
        module.relay(child, io.BytesIO(), output, store)
    assert changed and store.poisoned and not output.getvalue()


def test_parent_and_name_replacement_rejected_before_writing_foreign_directory(owned):
    _, store = owned()
    store.directory.rename(store.directory.with_name("original"))
    store.directory.mkdir(mode=0o700)
    with pytest.raises(ValueError):
        store.put("foreign.json", b"never")
    assert not list(store.directory.iterdir())


def test_secret_bootstrap_input_not_written_to_response_journal(owned):
    child, store = owned("import sys;sys.stdin.buffer.read();print('{}',flush=True)")
    assert (
        module.relay(
            child, io.BytesIO(b'{"private":"TEST-bearer-never-journal"}\n'), io.BytesIO(), store
        )
        == 0
    )
    assert all(
        b"TEST-bearer-never-journal" not in p.read_bytes() for p in store.directory.iterdir()
    )


@pytest.mark.parametrize("field", ["MAX_RECORDS", "MAX_TOTAL"])
def test_bounded_store_does_not_forward_overflow(owned, monkeypatch, field):
    child, store = owned(
        "import sys;sys.stdin.buffer.read();print('{}',flush=True);print('{}',flush=True)"
    )
    monkeypatch.setattr(module, field, 1 if field == "MAX_RECORDS" else 3)
    output = io.BytesIO()
    with pytest.raises(ValueError):
        module.relay(child, io.BytesIO(), output, store)
    assert output.getvalue() == b"{}\n"
    assert not (store.directory / "terminal.json").exists()


def test_partial_input_is_never_completed_or_retried(owned):
    child, store = owned(
        "import sys;raw=sys.stdin.buffer.read();print('{\"empty\":'+str(not raw).lower()+'}',flush=True)"
    )
    output = io.BytesIO()
    assert module.relay(child, io.BytesIO(b'{"private":"unfinished'), output, store) == 0
    assert json.loads(output.getvalue())["empty"]
    assert json.loads((store.directory / "terminal.json").read_bytes())["input_uncertain"]


def test_short_output_writes_do_not_duplicate_original_response(owned):
    child, store = owned("import sys;sys.stdin.buffer.read();print('{\"end\":true}',flush=True)")

    class Short(io.BytesIO):
        def write(self, raw):
            return super().write(raw[:1])

    output = Short()
    assert module.relay(child, io.BytesIO(), output, store) == 0
    assert output.getvalue() == (store.directory / "reply-00001.json").read_bytes()


def test_duplicate_reply_writers_cannot_overwrite_each_other(owned):
    _, store = owned()
    barrier = threading.Barrier(2)
    results = []

    def write(raw):
        barrier.wait()
        try:
            store.put("one.json", raw)
            results.append("stored")
        except (ValueError, FileExistsError):
            results.append("denied")

    threads = [threading.Thread(target=write, args=(value,)) for value in (b"first", b"other")]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=3)
    assert sorted(results) == ["denied", "stored"]
    assert (store.directory / "one.json").read_bytes() in {b"first", b"other"}


def test_a_separate_cpu_agent_restart_does_not_break_original_child_stream(owned):
    # TEST analogy only; not an actual kubelet/SSH survival acceptance.
    agent = subprocess.Popen([sys.executable, "-I", "-c", "import time;time.sleep(60)"])
    child, store = owned(
        "import sys,time;sys.stdin.buffer.read();time.sleep(.2);print('{}',flush=True)"
    )
    original_pid = child.pid
    agent.terminate()
    agent.wait(timeout=5)
    replacement = subprocess.Popen([sys.executable, "-I", "-c", "pass"])
    replacement.wait(timeout=5)
    assert module.relay(child, io.BytesIO(), CheckedOutput(store), store) == 0
    assert child.pid == original_pid and child.returncode == 0


@pytest.mark.parametrize("mode", ["normal", "delay"])
def test_existing_original_port_over_retained_stream_preserves_pending_and_terminal(tmp_path, mode):
    from test_runtime_original_installer_port import PEER

    from scripts.runtime_original_installer_port import OriginalInstallerPort

    directory = tmp_path / "remote-original"
    code = (
        inspect.getsource(module)
        + "\nstore=ReplyStore(sys.argv[1]);child=subprocess.Popen([sys.executable,'-I','-B','-u','-c',sys.argv[2],sys.argv[3]],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=sys.stderr,bufsize=0);raise SystemExit(relay(child,sys.stdin.buffer,sys.stdout.buffer,store))"
    )
    wrapper = subprocess.Popen(
        [sys.executable, "-I", "-B", "-u", "-c", code, str(directory), PEER, mode],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        bufsize=0,
    )
    try:
        assert select.select([wrapper.stdout], [], [], 5)[0]
        assert wrapper.stdout.readline() == b"TEST-PipeReady\n"
        port = OriginalInstallerPort(wrapper, lambda: None, timeout=0.03 if mode == "delay" else 2)
        if mode == "delay":
            with pytest.raises(TimeoutError):
                port.current()
            assert port.pending == "poll" and not port.transport_rejected
            assert select.select([wrapper.stdout], [], [], 5)[0]
            assert not port.receive_pending()["activation_attempted"]
        else:
            assert not port.current()["activation_attempted"]
        # The original pipes and original parent remain; no new request for poll.
        assert port.child is wrapper
        port.timeout = 2
        port.close()
        assert select.select([wrapper.stdout], [], [], 5)[0]
        terminal = port.observe_closed()
        assert terminal["record"]["private_credentials_removed"]
        assert wrapper.wait(timeout=5) == 0
        assert port.observe_closed()["terminal_exit_code"] == 0
        saved = list(directory.glob("reply-*.json"))
        assert len(saved) == 4  # TEST greeting, one poll, close, original closure.
        assert (
            json.loads((directory / "terminal.json").read_bytes())["original_child_exit_code"] == 0
        )
        assert sum(b'"operation": "poll"' in p.read_bytes() for p in saved) == 1
    finally:
        wrapper.stdin.close()
        if wrapper.poll() is None:
            wrapper.terminate()  # Explicit disposable TEST cleanup only.
        wrapper.wait(timeout=5)
        wrapper.stdout.close()
        wrapper.stderr.close()


@pytest.mark.parametrize("kind", ["symlink", "public"])
def test_untrusted_parent_rejected(tmp_path, kind):
    root = tmp_path / "parent"
    root.mkdir(mode=0o700)
    if kind == "symlink":
        selected = tmp_path / "link"
        selected.symlink_to(root, target_is_directory=True)
    else:
        root.chmod(0o755)
        selected = root
    with pytest.raises(ValueError):
        module.ReplyStore(selected / "session")


@pytest.mark.parametrize("size", [11866, 262148])
def test_preparation_body_is_delivered_before_next_command(owned, size):
    import hashlib
    import socket

    peer = """import hashlib, sys
source = sys.stdin.buffer
assert source.readline() == b'offer\\n'
assert source.readline() == b'read-preparation\\n'
length = int(source.readline().split()[1])
body = source.read(length)
assert len(body) == length
print(hashlib.sha256(body).hexdigest(), flush=True)
assert source.readline() == b'read-template\\n'
print('replay', flush=True)
"""
    child, store = owned(peer)
    body = b"x" * size
    controller, host = socket.socketpair()
    controller.settimeout(5)
    with (
        controller,
        host,
        host.makefile("rb", buffering=0) as incoming,
        host.makefile("wb", buffering=0) as outgoing,
        controller.makefile("rb") as responses,
    ):
        results = []
        worker = threading.Thread(
            target=lambda: results.append(
                module.relay(child, incoming, outgoing, store, preparation_body_limit=size)
            )
        )
        worker.start()
        try:
            controller.sendall(
                b"offer\nread-preparation\nbind-template " + str(size).encode() + b"\n"
            )
            controller.sendall(body)
            expected = hashlib.sha256(body).hexdigest().encode() + b"\n"
            assert responses.readline() == expected
            controller.sendall(b"read-template\n")
            assert responses.readline() == b"replay\n"
        finally:
            controller.shutdown(socket.SHUT_WR)
            worker.join(timeout=5)
    assert results == [0]
    assert (store.directory / "reply-00001.json").read_bytes() == expected
    assert not json.loads((store.directory / "terminal.json").read_bytes())["input_uncertain"]


@pytest.mark.parametrize(
    "packet", [b"bind-template 0\n", b"bind-template 5\n", b"bind-template 3\n{}"]
)
def test_malformed_or_truncated_preparation_body_marks_stream_uncertain(owned, packet):
    child, store = owned("import sys; sys.stdin.buffer.read()")
    assert (
        module.relay(child, io.BytesIO(packet), io.BytesIO(), store, preparation_body_limit=4) == 0
    )
    assert json.loads((store.directory / "terminal.json").read_bytes())["input_uncertain"]
