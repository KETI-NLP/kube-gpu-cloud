"""Original native journal reopening must not create/adopt a replacement.

Real local SQLite/flock/native CPU fixture; no actual GPU/fence authority.
"""

import json
import os
import signal
import sqlite3
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing

import pytest
from gpu_platform_agent import boundary_journal as module
from gpu_platform_agent import scoped_runtime_guard as guard
from gpu_platform_agent.runtime_dispatch_journal import RuntimeDispatchAuthority
from test_runtime_dispatch_journal import (
    elf as elf,
)
from test_runtime_dispatch_journal import native_fixture, run
from test_runtime_dispatch_journal import (
    native_setup as native_setup,
)
from test_runtime_dispatch_journal import (
    setup as setup,
)
from test_runtime_dispatch_journal import (
    target as target,
)


def reopen(c):
    return RuntimeDispatchAuthority(
        c[2].journal.directory,
        c[0],
        c[1].custody_sha256,
        c[3],
        current_reader=lambda *_: c[4][0],
    )


def test_missing_original_writer_lock_is_not_created_by_recovery(setup):
    c = setup
    c[2].close()
    path = c[2].journal.directory / "writer.lock"
    path.unlink()
    before = (path.parent / "boundary.sqlite3").read_bytes()
    try:
        other = reopen(c)
    except (OSError, ValueError):
        pass
    else:
        other.close()
    assert not path.exists()
    assert (path.parent / "boundary.sqlite3").read_bytes() == before


def test_database_disappears_after_validation_does_not_create_replacement(setup, monkeypatch):
    c = setup
    c[2].close()
    path = c[2].journal.directory / "boundary.sqlite3"
    saved = path.with_name("retained-original.sqlite3")
    read = module.private_read

    def lost(name, limit):
        result = read(name, limit)
        if name == path:
            path.rename(saved)
        return result

    monkeypatch.setattr(module, "private_read", lost)
    with pytest.raises((OSError, ValueError, sqlite3.Error)):
        reopen(c)
    assert not path.exists()
    assert saved.exists() and not (path.parent / "boundary.sqlite3-journal").exists()


def test_empty_replacement_is_rejected_without_writing_sqlite_header(setup):
    c = setup
    c[2].close()
    path = c[2].journal.directory / "boundary.sqlite3"
    path.rename(path.with_name("retained-original.sqlite3"))
    path.touch(mode=0o600)
    with pytest.raises((OSError, ValueError, sqlite3.Error)):
        reopen(c)
    assert path.read_bytes() == b""


@pytest.mark.parametrize("name", ["writer.lock", "boundary.sqlite3"])
def test_live_original_writer_rejects_path_replacement_without_new_record(setup, name):
    journal = setup[2].journal
    path = journal.directory / name
    saved = path.with_name("retained-" + name)
    before = (journal.directory / "boundary.sqlite3").read_bytes()
    path.rename(saved)
    path.touch(mode=0o600)
    try:
        with pytest.raises((OSError, ValueError, sqlite3.Error)):
            journal.state()
        assert (
            saved.read_bytes()
            if name == "boundary.sqlite3"
            else (journal.directory / "boundary.sqlite3").read_bytes()
        ) == before
        assert path.read_bytes() == b""
    finally:
        os.replace(saved, path)


def test_live_writer_lock_loss_cannot_open_a_second_writer(setup):
    journal = setup[2].journal
    path = journal.directory / "writer.lock"
    saved = path.with_name("retained-writer.lock")
    path.rename(saved)
    try:
        try:
            other = reopen(setup)
        except (OSError, ValueError):
            pass
        else:
            other.close()
        assert not path.exists()
    finally:
        os.replace(saved, path)


def test_existing_uri_metacharacters_reopen_exact_original_without_creation(setup):
    c = setup
    run(c)
    before = c[2].journal.bundle()
    c[2].close()
    old = c[2].journal.directory
    moved = old.with_name("original ?#% journal")
    old.rename(moved)
    with module.SignedDispatchJournal(
        moved, c[2].journal.binding, c[3], contract=module_contract()
    ) as j:
        assert j.bundle() == before
    assert not old.exists()


def module_contract():
    from gpu_platform_evidence import runtime_dispatch

    return runtime_dispatch


def test_existing_WAL_store_is_not_silently_converted_to_DELETE(setup):
    c = setup
    c[2].close()
    path = c[2].journal.directory / "boundary.sqlite3"
    with closing(sqlite3.connect(path)) as db:
        assert db.execute("PRAGMA journal_mode=WAL").fetchone() == ("wal",)
    before = path.read_bytes()
    with pytest.raises(ValueError):
        reopen(c)
    assert path.read_bytes() == before
    with closing(sqlite3.connect(path)) as db:
        assert db.execute("PRAGMA journal_mode").fetchone() == ("wal",)


def test_same_signed_bytes_in_replacement_directory_do_not_rebase_live_store(setup):
    c = setup
    journal = c[2].journal
    path = journal.directory
    saved = path.with_name("retained-original-directory")
    path.rename(saved)
    path.mkdir(mode=0o700)
    for name in ("writer.lock", "boundary.sqlite3"):
        (path / name).write_bytes((saved / name).read_bytes())
        (path / name).chmod(0o600)
    before = {name: (path / name).read_bytes() for name in ("writer.lock", "boundary.sqlite3")}
    with pytest.raises(ValueError):
        journal.bundle()
    assert {name: (path / name).read_bytes() for name in before} == before
    assert native_fixture.calls(c[6]) == []


@pytest.mark.parametrize("replace", [False, True])
def test_loss_after_sqlite_connect_rejected_before_mode_or_data_write(setup, monkeypatch, replace):
    c = setup
    c[2].close()
    path = c[2].journal.directory / "boundary.sqlite3"
    saved = path.with_name("retained-connected.sqlite3")
    before = path.read_bytes()
    connect = module.sqlite3.connect

    def changed(*args, **kwargs):
        connection = connect(*args, **kwargs)
        path.rename(saved)
        if replace:
            path.touch(mode=0o600)
        return connection

    monkeypatch.setattr(module.sqlite3, "connect", changed)
    with pytest.raises((ValueError, OSError)):
        reopen(c)
    assert saved.read_bytes() == before
    assert path.read_bytes() == b"" if replace else not path.exists()


@pytest.mark.parametrize("name", ["writer.lock", "boundary.sqlite3", "directory"])
def test_slow_replay_rechecks_original_path_after_signature_validation(setup, monkeypatch, name):
    c = setup
    journal = c[2].journal
    path = journal.directory if name == "directory" else journal.directory / name
    saved = path.with_name("retained-replay-" + path.name)
    replay = journal.contract.replay
    before = journal.bundle()

    def changed(*args, **kwargs):
        state = replay(*args, **kwargs)
        path.rename(saved)
        if name == "directory":
            path.mkdir(mode=0o700)
        else:
            path.touch(mode=0o600)
        return state

    try:
        with monkeypatch.context() as patch:
            patch.setattr(journal.contract, "replay", changed)
            with pytest.raises(ValueError):
                journal.bundle()
    finally:
        if name == "directory":
            path.rmdir()  # Only this new empty TEST replacement; retain original.
        os.replace(saved, path)
    assert journal.bundle() == before
    assert native_fixture.calls(c[6]) == []


def test_32_reopen_competitors_keep_exactly_one_existing_native_writer(setup):
    c = setup
    c[2].close()
    barrier = threading.Barrier(32)

    def attempt(_):
        barrier.wait(timeout=10)
        try:
            return reopen(c)
        except BlockingIOError:
            return None

    with ThreadPoolExecutor(max_workers=32) as pool:
        results = list(pool.map(attempt, range(32)))
    winners = [v for v in results if v is not None]
    try:
        assert len(winners) == 1
        assert winners[0].journal.state()["sequence"] == 0
        assert native_fixture.calls(c[6]) == []
    finally:
        for winner in winners:
            winner.close()


@pytest.mark.parametrize("phase", ["insert", "commit"])
def test_transaction_path_loss_preserves_commit_or_rollback_without_native_dispatch(
    setup, monkeypatch, phase
):
    c = setup
    journal = c[2].journal
    connection = journal.db
    path = journal.directory / "boundary.sqlite3"
    saved = path.with_name("retained-transaction.sqlite3")

    class TESTResponseLoss:
        def __getattr__(self, name):
            return getattr(connection, name)

        def execute(self, sql, *args):
            result = connection.execute(sql, *args)
            if (phase == "insert" and sql.startswith("INSERT INTO records")) or (
                phase == "commit" and sql == "COMMIT"
            ):
                path.rename(saved)
                path.touch(mode=0o600)
            return result

    monkeypatch.setattr(journal, "db", TESTResponseLoss())
    try:
        with c[2].lease(c[0], "create") as lease:
            with pytest.raises(ValueError):
                lease.intent()
        assert path.read_bytes() == b"" and not connection.in_transaction
        assert native_fixture.calls(c[6]) == []
    finally:
        os.replace(saved, path)
    bundle = journal.bundle()
    assert len(bundle["records"]) == (1 if phase == "commit" else 0)
    c[2].close()
    with reopen(c) as fresh:
        c[1].authority = fresh
        if phase == "commit":
            with pytest.raises(guard.RuntimeGuardError, match="ReconciliationRequired"):
                run(c)
            assert native_fixture.calls(c[6]) == []
        else:
            assert run(c)["native_invoked"]
            assert native_fixture.calls(c[6]) == ["create"]


@pytest.mark.parametrize("error_type", [OSError, KeyboardInterrupt, SystemExit])
def test_constructor_primary_failure_and_original_lock_survive_close_error(
    setup, monkeypatch, error_type
):
    c = setup
    original = c[2].journal.bundle()
    directory = c[2].journal.directory
    c[2].close()
    lock_identity = module.SignedDispatchJournal._identity((directory / "writer.lock").lstat())
    database_bytes = (directory / "boundary.sqlite3").read_bytes()
    primary = error_type("TEST primary interruption")
    connect, close = module.sqlite3.connect, module.SignedDispatchJournal.close
    owned = []

    class TESTCloseError:
        def __init__(self, connection):
            self.connection = connection

        def __getattr__(self, name):
            return getattr(self.connection, name)

        def close(self):
            self.connection.close()
            raise RuntimeError("TEST cleanup interruption")

    def rejected(_):
        raise primary

    def observed_close(journal):
        # Check the exact resources owned by this interrupted constructor, not
        # process-wide FD numbers that unrelated SQLite GC can close/reuse.
        owned.append((journal.lock, journal.db.connection))
        return close(journal)

    with monkeypatch.context() as patch:
        patch.setattr(module.sqlite3, "connect", lambda *a, **kw: TESTCloseError(connect(*a, **kw)))
        patch.setattr(module.SignedDispatchJournal, "state", rejected)
        patch.setattr(module.SignedDispatchJournal, "close", observed_close)
        with pytest.raises(error_type) as caught:
            reopen(c)
        assert caught.value is primary
    assert len(owned) == 1 and owned[0][0].closed
    with pytest.raises(sqlite3.ProgrammingError, match="closed"):
        owned[0][1].execute("SELECT 1")
    assert (
        module.SignedDispatchJournal._identity((directory / "writer.lock").lstat()) == lock_identity
    )
    assert (directory / "boundary.sqlite3").read_bytes() == database_bytes
    with reopen(c) as fresh:
        assert fresh.journal.state()["sequence"] == 0 and fresh.journal.bundle() == original


@pytest.mark.parametrize("change", ["opened", "closed"])
def test_interrupted_constructor_cleanup_is_not_confused_by_unrelated_FD_churn(
    setup, monkeypatch, change
):
    connect = module.sqlite3.connect
    descriptor = os.open(os.devnull, os.O_RDONLY | os.O_CLOEXEC) if change == "closed" else None
    changed = []

    def with_unrelated_churn(*args, **kwargs):
        nonlocal descriptor
        if not changed:
            changed.append(change)
            if change == "closed":
                os.close(descriptor)
                descriptor = None
            else:
                descriptor = os.open(os.devnull, os.O_RDONLY | os.O_CLOEXEC)
        return connect(*args, **kwargs)

    monkeypatch.setattr(module.sqlite3, "connect", with_unrelated_churn)
    try:
        test_constructor_primary_failure_and_original_lock_survive_close_error(
            setup, monkeypatch, KeyboardInterrupt
        )
        assert changed == [change]
    finally:
        if descriptor is not None:
            os.close(descriptor)


WRITER = r"""
import json,sys
from gpu_platform_agent.boundary_journal import SignedDispatchJournal
from gpu_platform_evidence import runtime_dispatch as contract
value=json.loads(sys.stdin.buffer.readline())
with SignedDispatchJournal(value['directory'],value['binding'],value['key'],contract=contract) as journal:
 journal.db.execute('PRAGMA cache_size=1')
 journal.db.execute('BEGIN IMMEDIATE')
 for seq in range(1000,1064):
  journal.db.execute('INSERT INTO records VALUES (?,?)',(seq,json.dumps({'TEST_uncommitted': 'x'*4096})))
 print('original-writer-pending',flush=True)
 sys.stdin.buffer.read()
 raise AssertionError('TEST writer must be killed, not committed')
"""


def test_real_original_writer_SIGKILL_keeps_committed_history_and_native_replay_only(setup):
    c = setup
    run(c)
    journal = c[2].journal
    before = journal.bundle()
    c[2].close()
    child = subprocess.Popen(
        [sys.executable, "-B", "-c", WRITER],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    fd = os.pidfd_open(child.pid)
    try:
        child.stdin.write(
            json.dumps(
                dict(directory=str(journal.directory), binding=journal.binding, key=c[3])
            ).encode()
            + b"\n"
        )
        child.stdin.flush()
        assert child.stdout.readline() == b"original-writer-pending\n"
        assert (journal.directory / "boundary.sqlite3-journal").exists()
        with pytest.raises(BlockingIOError):
            reopen(c)
        signal.pidfd_send_signal(fd, signal.SIGKILL)
        assert child.wait(timeout=10) == -signal.SIGKILL
        # Existing native SQLite writer recovery, not read-only raw recovery,
        # an invented commit/Close or permission to execute an unknown effect.
        with reopen(c) as fresh:
            c[1].authority = fresh
            assert fresh.journal.bundle() == before
            assert run(c)["native_invoked"] is False
            assert native_fixture.calls(c[6]) == ["create"]
            assert fresh.journal.state()["release_verified"] is False
    finally:
        if child.poll() is None:
            signal.pidfd_send_signal(fd, signal.SIGKILL)
            child.wait(timeout=10)
        os.close(fd)
        for stream in (child.stdin, child.stdout, child.stderr):
            stream.close()
