"""Shared TEST interruptions around real raw recovery locks and SQLite connections."""

import errno
import fcntl
import os
import sqlite3
from pathlib import Path

import pytest


def closed_fd(descriptor):
    with pytest.raises(OSError) as caught:
        os.fstat(descriptor)
    assert caught.value.errno == errno.EBADF


def writer_lock_available(directory):
    descriptor = os.open(Path(directory, "writer.lock"), os.O_RDONLY | os.O_CLOEXEC)
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        fcntl.flock(descriptor, fcntl.LOCK_UN)
    finally:
        os.close(descriptor)


def construction_interruption(
    recovery_class, source_class, value, stage, error_type, monkeypatch, *, cleanup_failure=False
):
    captured = {}
    original_open = recovery_class._open_journal
    error = error_type("TEST constructor interruption")
    original_raw = Path(value["directory"], "boundary.sqlite3").read_bytes()

    def journal(self, declaration):
        state = original_open(self, declaration)
        captured.update(recovery=self, descriptor=self.lock_fd)
        if stage == "journal":
            raise error
        return state

    def source_current(self):
        captured["source"] = self
        raise error

    def prefix(self, state):
        captured["source"] = self.source
        if cleanup_failure:
            original_close = self.source.close

            def failed_cleanup():
                original_close()
                raise OSError("TEST secondary cleanup failure")

            patch.setattr(self.source, "close", failed_cleanup)
        raise error

    try:
        with monkeypatch.context() as patch:
            patch.setattr(recovery_class, "_open_journal", journal)
            if stage == "source":
                patch.setattr(source_class, "current", source_current)
            elif stage == "prefix":
                patch.setattr(recovery_class, "_prefix", prefix)
            with pytest.raises(error_type) as caught:
                recovery_class(value)
            assert caught.value is error
        recovered = captured["recovery"]
        writer_lock_available(value["directory"])
        assert recovered.closed and recovered.lock_fd is None
        closed_fd(captured["descriptor"])
        if "source" in captured:
            assert captured["source"].closed
            with pytest.raises(sqlite3.ProgrammingError):
                captured["source"].box.c.execute("SELECT 1")
        restarted = recovery_class(value)
        try:
            recovered.close()  # No second cleanup or close of a reused descriptor.
            assert restarted.recover()["retained"] >= 1
            restarted.current()
        finally:
            restarted.close()
        assert Path(value["directory"], "boundary.sqlite3").read_bytes() == original_raw
    finally:
        # Keep baseline failure reproduction from leaking TEST resources too.
        if "source" in captured:
            captured["source"].close()
        if "recovery" in captured:
            captured["recovery"].close()


def close_failure(recovery_class, value, error_type, monkeypatch):
    recovery = recovery_class(value)
    descriptor = recovery.lock_fd
    original_close = recovery.source.close
    calls = []

    def fail_close():
        calls.append(True)
        original_close()
        raise error_type("TEST source close result lost")

    try:
        with monkeypatch.context() as patch:
            patch.setattr(recovery.source, "close", fail_close)
            with pytest.raises((OSError, ValueError, KeyboardInterrupt)):
                recovery.close()
            writer_lock_available(value["directory"])
            assert recovery.closed and recovery.lock_fd is None
            closed_fd(descriptor)
            restarted = recovery_class(value)
            try:
                recovery.close()
                assert calls == [True]
                assert restarted.recover()["retained"] >= 1
                restarted.current()
            finally:
                restarted.close()
    finally:
        recovery.close()
