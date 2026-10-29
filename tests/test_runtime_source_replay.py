"""Original signed source delivery after producer loss, not GPU authority.

Actual local files/SQLite/HTTP protocol; source/native positives are TEST only.
"""

import hashlib
import io
import json
import os
import signal
import sqlite3
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit
from uuid import uuid4

import pytest
from gpu_platform_agent import runtime_allocation_source as allocation
from gpu_platform_agent import runtime_release_source as release
from gpu_platform_agent.allocation_outbox import AllocationOutbox
from gpu_platform_agent.release_outbox import ReleaseOutbox
from gpu_platform_evidence import canonical, digest
from test_allocation_authority_provider import source_registration
from test_allocation_outbox import Remote, value
from test_observation_remote import tls_origin as tls_origin  # noqa: F401
from test_release_outbox import Remote as ReleaseRemote
from test_release_outbox_existing import declared
from test_runtime_allocation_source import record
from test_user_serving_metering import metered_user as metered_user  # noqa: F401


class HTTP:
    def __init__(self, remote):
        self.remote, self.calls, self.hook = remote, [], lambda _: None

    def open(self, request, timeout):
        path = urlsplit(request.full_url).path
        if path.endswith("-registration"):
            method, args = "get_registration", ()
            registered = self.remote.registered
            result = dict(
                registration=registered,
                registration_digest=digest(registered),
                current_registration=True,
                accounting_eligible=False,
                release_verified=False,
                execution_enabled=False,
            )
        elif request.data is not None:
            method = "append_snapshot" if "allocation-" in path else "append_fact"
            args = (json.loads(request.data),)
            result = getattr(self.remote, method)(*args)
        elif path.endswith("-sessions"):
            method, args = "list_sessions", ()
            result = self.remote.list_sessions()
        else:
            parts = path.split("-sessions/", 1)[1].split("/")
            method, args = (
                ("get_session", (parts[0],))
                if len(parts) == 1
                else ("get_receipt", (parts[0], int(parts[2])))
            )
            result = getattr(self.remote, method)(*args)
        self.calls.append(method)
        self.hook(method)
        if result is None:
            raise HTTPError(request.full_url, 404, "TEST absent", {}, io.BytesIO())
        return io.BytesIO(canonical(result))


@pytest.fixture(params=["allocation", "physical_release", "launch_fence", "independent_deadline"])
def source(request, tmp_path, monkeypatch):
    kind = request.param
    actual = (
        request.getfixturevalue("metered_user") if "metered_user" in request.fixturenames else None
    )
    if kind == "allocation":
        key, registered = source_registration(str(uuid4()), str(uuid4()))
        if actual is None:
            item = value(registered)
        else:
            from test_allocation_authority_provider import snapshot

            item = snapshot(actual, registered)
        cls, box_type, remote_type = allocation.RuntimeAllocationSource, AllocationOutbox, Remote
    else:
        from types import SimpleNamespace

        if actual is None:
            _, key, registered, item = declared.__wrapped__(SimpleNamespace(param=kind))
        else:
            from test_release_authority import allocation as allocation_row
            from test_release_authority import release_fact
            from test_release_authority import source_registration as release_registration

            key, registered = release_registration(actual, kind, 0)
            item = release_fact(actual, registered, allocation_row(actual, registered, 0))
        cls, box_type, remote_type = release.RuntimeReleaseSource, ReleaseOutbox, ReleaseRemote
    directory = tmp_path / "original-source-TEST"
    box = box_type(directory, registered, key)
    box.append(item)
    box.close()
    config = record(directory, registered, key, item["session_id"], tmp_path)
    if kind != "allocation":
        config["profile"] = release.PROFILE
        config.pop("session_id")
        config.pop("max_age_us")
    http = HTTP(remote_type(registered))
    monkeypatch.setattr("urllib.request.build_opener", lambda *_: http)
    opened = cls(config) if kind == "allocation" else cls(config, threadsafe=True)
    try:
        yield opened, config, http, item, cls
    finally:
        opened.close()


@pytest.mark.parametrize("point", ["get_session", "get_receipt", "post"])
def test_original_source_drift_after_each_RPC_denies_later_POST_and_ACK(source, point):
    opened, config, http, _, _ = source

    def changed(method):
        if method == point or point == "post" and method.startswith("append_"):
            Path(config["key_file"]).write_bytes(bytes(32))  # Own TEST key only.

    http.hook = changed
    with pytest.raises(ValueError):
        opened.flush()
    assert opened.box.status()["acknowledged"] == 0
    assert sum(m.startswith("append_") for m in http.calls) == (1 if point == "post" else 0)


def retained_rows(source):
    table = "snapshots" if source.remote.kind == "allocation" else "facts"
    return source.box.c.execute(
        "SELECT session,seq,raw,envelope FROM " + table + " ORDER BY session,seq"
    ).fetchall()


def test_original_only_replay_32_callers_never_appends_new_raw_or_repeats_POST(source):
    opened, _, http, item, _ = source
    before = retained_rows(opened)
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: opened.flush(), range(32)))
    assert sum(r["delivered"] for r in results) == 1
    assert sum(m.startswith("append_") for m in http.calls) == 1
    assert before == retained_rows(opened) and opened.box.status()["acknowledged"] == 1
    assert list(http.remote.values.values()) == [item]
    assert all(
        not r[k]
        for r in results
        for k in ("physical_release_verified", "settlement_authorized", "execution_enabled")
    )


def test_response_loss_reopens_same_original_source_and_looks_up_before_retry(source):
    opened, config, http, _, cls = source
    before = retained_rows(opened)
    http.remote.lose = True
    with pytest.raises(ValueError):
        opened.flush()
    assert opened.box.status()["acknowledged"] == 0
    opened.close()
    again = cls(config)
    try:
        assert again.flush()["delivered"] == 1
        assert again.flush()["delivered"] == 0
        assert retained_rows(again) == before
        assert len(http.remote.values) == 1
    finally:
        again.close()


def test_flush_drains_before_another_thread_closes_original_connection(source):
    opened, _, http, _, _ = source
    started, closed = threading.Event(), threading.Event()
    closer = None

    def close():
        started.set()
        opened.close()
        closed.set()

    def hook(method):
        nonlocal closer
        if method == "get_receipt":
            closer = threading.Thread(target=close)
            closer.start()
            assert started.wait(5) and not closed.is_set()

    http.hook = hook
    result = opened.flush()
    assert result["acknowledged"] == 1
    assert closer is not None
    closer.join(5)
    assert closed.is_set() and not closer.is_alive()


def test_unknown_provider_rejected_before_any_mutex_or_callback():
    from types import SimpleNamespace

    from gpu_platform_agent.runtime_source_replay import flush_retained

    class Bad:
        def __enter__(self):
            pytest.fail("caller callback")

        def __exit__(self, *_):
            pytest.fail("caller callback")

    with pytest.raises(ValueError):
        flush_retained(SimpleNamespace(pid=os.getpid(), _replay_mutex=Bad()))


@pytest.mark.parametrize("foreign", ["unretained-signed-row", "wrong-domain"])
def test_only_exact_retained_envelope_can_be_sent_by_fixed_domain(source, foreign):
    from copy import deepcopy

    from gpu_platform_agent.runtime_source_replay import _RetainedRemote
    from gpu_platform_evidence.allocation_authority import signed as allocation_signed
    from gpu_platform_evidence.release_authority import signed as release_signed

    opened, _, http, item, _ = source
    remote = _RetainedRemote(opened)
    is_allocation = opened.remote.kind == "allocation"
    if foreign == "wrong-domain":
        call = remote.append_fact if is_allocation else remote.append_snapshot
        raw = {}
    else:
        added = deepcopy(item)
        added.update(sequence=2, previous_hash=digest(item))
        sign = allocation_signed if is_allocation else release_signed
        raw = sign(opened.box.private_key, opened.box.registered, added)  # TEST source only.
        call = remote.append_snapshot if is_allocation else remote.append_fact
    before = retained_rows(opened)
    with pytest.raises(ValueError):
        call(raw)
    assert before == retained_rows(opened) and not http.calls


def test_allocation_cli_actions_are_exclusive_before_any_config_IO(capfd):
    with pytest.raises(SystemExit) as error:
        allocation.main(["--source", "/tmp/TEST-unread", "--flush", "--check-registration"])
    assert error.value.code == 2
    capfd.readouterr()


@pytest.mark.parametrize("change", ["token", "policy", "new-raw"])
def test_local_source_or_retained_prefix_drift_after_catalog_denies_POST(source, change):
    opened, config, http, item, _ = source

    def hook(method):
        if method != "list_sessions":
            return
        http.hook = lambda _: None
        if change == "token":
            Path(config["transport"]["token_file"]).write_text("TEST-replaced")
        elif change == "policy":
            opened._value["registration_sha256"] = "0" * 64
        else:
            from copy import deepcopy

            added = deepcopy(item)
            added.update(sequence=2, previous_hash=digest(item))
            opened.box.append(added)  # Valid signed concurrent TEST source append, not mutation.

    http.hook = hook
    with pytest.raises(ValueError):
        opened.flush()
    assert not any(m.startswith("append_") for m in http.calls)
    assert opened.box.status()["acknowledged"] == 0


def test_real_writer_SIGKILL_then_official_TLS_CLI_API_ACK_loss_and_revoke(
    source, h, metered_user, tls_origin, tmp_path
):
    from conftest import query
    from test_allocation_authority_provider import register as register_allocation
    from test_release_authority import register as register_release

    opened, config, _, _, _ = source
    registered, kind = opened.box.registered, opened.remote.kind
    original = retained_rows(opened)
    opened.close()  # Original production objects do not survive into recovery.
    url, ca, state = tls_origin
    config["transport"].update(
        server=url,
        ca_file=str(ca),
        ca_sha256=hashlib.sha256(ca.read_bytes()).hexdigest(),
        connect_address="127.0.0.1",
    )
    Path(config["transport"]["token_file"]).write_text("scoped-token")
    (register_allocation if kind == "allocation" else register_release)(
        h, registered, "scoped-token"
    )
    before = {
        t: query(h, "SELECT count(*) n FROM control." + t)[0]["n"]
        for t in ("ledger", "usage_intervals")
    }
    lost = False
    statuses = []

    def protocol(method, path, body):
        nonlocal lost
        reply = h.client.request(
            method, path, json=body, headers={"Authorization": "Bearer scoped-token"}
        )
        statuses.append((method, path, reply.status_code))
        if method == "POST" and reply.status_code == 200 and not lost:
            lost = True
            return 0, {}  # Actual TLS socket closes AFTER real API/PG acceptance.
        return reply.status_code, reply.json()

    state["TEST_protocol"] = protocol
    config_file = tmp_path / "source-replay-TEST.json"
    config_file.write_bytes(canonical(config))
    config_file.chmod(0o600)
    database = Path(config["directory"]) / (
        "allocation.sqlite" if kind == "allocation" else "release.sqlite"
    )
    native = tmp_path / "unavailable-native-TEST"
    native.mkdir(mode=0o700)
    (native / "boundary.sqlite3-journal").write_bytes(b"TEST unrelated unresolved native IO")
    script = """import sqlite3,sys
c=sqlite3.connect(sys.argv[1]);c.execute('BEGIN IMMEDIATE')
print('TEST writer retained',flush=True)
sys.stdin.buffer.read(1)
"""
    child = subprocess.Popen(
        [sys.executable, "-B", "-c", script, str(database)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    fd = os.pidfd_open(child.pid)
    try:
        assert child.stdout.readline() == b"TEST writer retained\n"
        signal.pidfd_send_signal(fd, signal.SIGKILL)  # Only this newly spawned TEST child.
        assert child.wait(5) == -signal.SIGKILL
    finally:
        if child.poll() is None:
            signal.pidfd_send_signal(fd, signal.SIGKILL)
            child.wait(5)
        os.close(fd)
        for stream in (child.stdin, child.stdout, child.stderr):
            stream.close()
    args = [
        sys.executable,
        "-B",
        "-m",
        "gpu_platform_agent.runtime_" + kind + "_source",
        "--source",
        str(config_file),
        "--flush",
    ]

    def invoke():
        result = subprocess.run(args, capture_output=True, timeout=30)
        assert b"scoped-token" not in result.stdout + result.stderr
        return result

    first = invoke()
    assert first.returncode == 1 and lost, (statuses, first.stderr.decode())
    with sqlite3.connect(database) as c:
        assert c.execute("SELECT count(*) FROM acks").fetchone() == (0,)
    second = invoke()
    assert second.returncode == 0 and not second.stderr
    result = json.loads(second.stdout)
    assert result["acknowledged"] == 1 and not result["settlement_authorized"]
    assert sum(m == "POST" for m, *_ in state["requests"]) == 1
    with h.db.uow() as u:
        getattr(u, kind + "_authority").revoke(registered["registration"]["source_id"], 1)
        u.commit()
    assert invoke().returncode == 1
    with sqlite3.connect(database) as c:
        table = "snapshots" if kind == "allocation" else "facts"
        assert (
            c.execute(
                "SELECT session,seq,raw,envelope FROM " + table + " ORDER BY session,seq"
            ).fetchall()
            == original
        )
    assert {t: query(h, "SELECT count(*) n FROM control." + t)[0]["n"] for t in before} == before
    assert (
        native / "boundary.sqlite3-journal"
    ).read_bytes() == b"TEST unrelated unresolved native IO"


@pytest.mark.parametrize("method", ["flush", "close"])
def test_fork_rejects_before_inherited_source_mutex_or_IO(source, method):
    import select

    opened, _, http, _, _ = source
    with opened._replay_mutex:
        pid = os.fork()
        if pid == 0:
            try:
                getattr(opened, method)()
            except ValueError:
                os._exit(0)
            os._exit(71)
        fd = os.pidfd_open(pid)
        try:
            poll = select.poll()
            poll.register(fd, select.POLLIN)
            if not poll.poll(5000):
                signal.pidfd_send_signal(fd, signal.SIGKILL)  # Only our own TEST fork.
            _, status = os.waitpid(pid, 0)
            assert os.waitstatus_to_exitcode(status) == 0
        finally:
            os.close(fd)
    assert not http.calls and opened.box.status()["acknowledged"] == 0
