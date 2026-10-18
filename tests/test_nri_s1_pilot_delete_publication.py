"""Uninitialized DELETE journal publication must stop before transport."""

import errno
import fcntl
import os
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Event

import pytest
from gpu_platform_agent import nri_s1_pilot_delete_journal as journal
from test_nri_s1_pilot_rollback import run, setup, status


@pytest.mark.parametrize("read_only", [False, True])
def test_initialized_reopen_accepts_shared_directory_lock_without_mutation(tmp_path, read_only):
    from test_nri_s1_pilot_delete import fixture

    _, _, _, _, install, original, _ = fixture(tmp_path)
    original.close()
    directory = install.directory
    before = {p.name: p.read_bytes() for p in directory.iterdir()}
    lock = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        fcntl.flock(lock, fcntl.LOCK_SH | fcntl.LOCK_NB)
        reopened = journal.S1PilotDeleteJournal(install, read_only=read_only)
        try:
            assert reopened.snapshot()["intent_durable"] is False
            assert {p.name: p.read_bytes() for p in directory.iterdir()} == before
        finally:
            reopened.close()
    finally:
        os.close(lock)
        install.close()


@pytest.mark.parametrize("reader", ["status", "step"])
def test_reader_cannot_open_published_file_before_scope_commit(tmp_path, monkeypatch, reader):
    options, directory, api, factory, bound, _, _, kwargs = setup(tmp_path)
    path = directory / "s1-pilot-delete.sqlite"
    created, release = Event(), Event()
    original = os.open

    def paused_open(name, flags, *args, **kw):
        fd = original(name, flags, *args, **kw)
        if Path(name) == path and flags & os.O_EXCL:
            created.set()
            if not release.wait(10):
                os.close(fd)
                raise RuntimeError("TEST publication rendezvous expired")
        return fd

    monkeypatch.setattr(journal.os, "open", paused_open)
    try:
        with ThreadPoolExecutor(max_workers=1) as pool:
            writer = pool.submit(run, options, kwargs)
            try:
                assert created.wait(10)
                assert path.exists() and path.stat().st_size == 0
                assert api.delete_calls == [] and factory.calls == []
                with pytest.raises(ValueError, match="S1PilotDeleteInitializationBusy"):
                    (status if reader == "status" else run)(options, kwargs)
                assert api.delete_calls == [] and factory.calls == []
            finally:
                release.set()
            assert writer.result(timeout=10)["status"] == "DeletedOne"
        assert len(api.delete_calls) == 1
        assert status(options, kwargs)["status"] == "VerifyJobChildren"
    finally:
        release.set()
        bound.close()


def test_busy_writer_does_not_publish_file_or_contact_transport(tmp_path):
    options, directory, api, factory, bound, _, _, kwargs = setup(tmp_path)
    lock = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with pytest.raises(ValueError, match="S1PilotDeleteInitializationBusy"):
            run(options, kwargs)
        assert not (directory / "s1-pilot-delete.sqlite").exists()
        assert api.delete_calls == factory.calls == []
    finally:
        os.close(lock)
    try:
        assert run(options, kwargs)["status"] == "DeletedOne"
        assert len(api.delete_calls) == 1
    finally:
        bound.close()


def test_postcommit_validation_failure_releases_lock_for_explicit_restart(tmp_path, monkeypatch):
    options, directory, api, factory, bound, _, _, kwargs = setup(tmp_path)
    original = journal.S1PilotDeleteJournal._validate

    def fail_after_validation(self):
        original(self)
        raise OSError(errno.EIO, "TEST failure after durable initialization")

    try:
        with monkeypatch.context() as patch:
            patch.setattr(journal.S1PilotDeleteJournal, "_validate", fail_after_validation)
            with pytest.raises(OSError, match="after durable initialization"):
                run(options, kwargs)
        assert api.delete_calls == factory.calls == []
        assert (directory / "s1-pilot-delete.sqlite").stat().st_size > 0
        current = status(options, kwargs)
        assert current["status"] == "Delete"
        # Initialization itself changes -1 to operation0. Restart must inspect
        # the current CAS; it must not silently adopt the caller's old state.
        with pytest.raises(ValueError, match="S1PilotRollbackOperationChanged"):
            run(options, kwargs)
        assert api.delete_calls == factory.calls == []
        kwargs["expected_operation_index"] = current["expected_operation_index"]
        kwargs["expected_event_head"] = current["rollback_event_head"]
        assert run(options, kwargs)["status"] == "DeletedOne"
        assert len(api.delete_calls) == 1
        with pytest.raises(ValueError):
            run(options, kwargs)
        assert len(api.delete_calls) == 1
    finally:
        bound.close()


def test_creator_process_exit_releases_lock_but_retains_uninitialized_history(tmp_path):
    options, directory, api, factory, bound, _, _, kwargs = setup(tmp_path)
    path = directory / "s1-pilot-delete.sqlite"
    child = os.fork()
    if child == 0:
        original = os.open

        def exit_after_publication(name, flags, *args, **kw):
            fd = original(name, flags, *args, **kw)
            if Path(name) == path and flags & os.O_EXCL:
                os._exit(73)
            return fd

        journal.os.open = exit_after_publication
        try:
            run(options, kwargs)
        except BaseException:
            os._exit(74)
        os._exit(75)
    try:
        _, result = os.waitpid(child, 0)
        assert os.waitstatus_to_exitcode(result) == 73
        assert path.exists() and path.stat().st_size == 0
        lock = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        finally:
            os.close(lock)
        for action in (status, run):
            with pytest.raises(sqlite3.OperationalError, match="no such table: scope"):
                action(options, kwargs)
            assert path.exists() and path.stat().st_size == 0
        assert api.delete_calls == factory.calls == []
    finally:
        bound.close()


def test_lock_io_failure_closes_directory_fd_and_never_initializes(tmp_path, monkeypatch):
    options, directory, api, factory, bound, _, _, kwargs = setup(tmp_path)
    before = len(os.listdir("/proc/self/fd"))

    def denied(*args):
        raise OSError(errno.EIO, "TEST flock failure")

    try:
        with monkeypatch.context() as patch:
            patch.setattr(journal.fcntl, "flock", denied)
            with pytest.raises(OSError, match="TEST flock failure"):
                run(options, kwargs)
        assert len(os.listdir("/proc/self/fd")) == before
        assert not (directory / "s1-pilot-delete.sqlite").exists()
        assert api.delete_calls == factory.calls == []
        assert run(options, kwargs)["status"] == "DeletedOne"
        assert len(api.delete_calls) == 1
    finally:
        bound.close()


def test_readonly_constructor_shares_lock_without_journal_mutation(tmp_path):
    options, directory, api, factory, bound, _, _, kwargs = setup(tmp_path)
    try:
        assert run(options, kwargs)["status"] == "DeletedOne"
        before = {p.name: p.read_bytes() for p in directory.iterdir()}
        contacts = len(factory.calls)
        lock = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
        try:
            fcntl.flock(lock, fcntl.LOCK_SH | fcntl.LOCK_NB)
            current = status(options, kwargs)
            assert current["status"] == "VerifyJobChildren"
            kwargs["expected_operation_index"] = current["expected_operation_index"]
            kwargs["expected_event_head"] = current["rollback_event_head"]
            assert {p.name: p.read_bytes() for p in directory.iterdir()} == before
            assert len(factory.calls) == contacts and len(api.delete_calls) == 1
        finally:
            os.close(lock)
        assert run(options, kwargs)["status"] == "EvidenceRecorded"
        assert len(api.delete_calls) == 1
    finally:
        bound.close()
