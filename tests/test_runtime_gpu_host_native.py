"""Real S1/child/pidfds and worker threads; root/PID1/unit/GPU positives TEST only."""

import json
import os
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace
from threading import Event, Thread

import pytest
from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
from gpu_platform_agent.runtime_gpu_host_admission import OriginalGPUHostAdmission
from gpu_platform_evidence import canonical
from test_runtime_gpu_host_runtime import case as case
from test_runtime_gpu_host_runtime import codec as codec
from test_runtime_gpu_host_runtime import daemon_elf as daemon_elf
from test_runtime_gpu_host_runtime import host as host
from test_runtime_gpu_host_runtime import installed as installed
from test_runtime_gpu_host_runtime import startup as startup
from test_runtime_gpu_host_runtime import target as target


def test_same_runtime_32_worker_current_reads_same_S1_no_writable_thread_use(startup, monkeypatch):
    s = startup
    owner = s.session.start(**s.inputs)
    journal = s.host.journal
    head = journal.host_status()["event_head"]
    admission, reads = s.session._admission, []

    def counted():
        reads.append(True)
        return admission()

    monkeypatch.setattr(s.session, "_admission", counted)
    with ThreadPoolExecutor(8) as pool:

        def worker(_):
            # Original writable SQLite is STILL thread-affine.
            with pytest.raises(sqlite3.ProgrammingError):
                journal.host_status()
            s.session.current()
            owner.current()
            return journal.host_read()

        rows = list(pool.map(worker, range(32)))
    assert all(r["event_head"] == head for r in rows)
    assert journal.host_status()["event_head"] == head and len(s.host.controls["starts"]) == 2
    assert type(owner.gpu_host_admission) is OriginalGPUHostAdmission
    assert len(reads) == 64  # One complete gate per runtime/owner current, not two.
    assert s.session.stop() == 0


def test_worker_sees_new_stop_intent_without_positive_snapshot_cache(startup):
    s = startup
    owner = s.session.start(**s.inputs)
    with ThreadPoolExecutor(1) as pool:
        assert pool.submit(owner.current).result() is None
        actor = replace(s.host.plan.controller, cgroup="/TEST-external-cleanup", start_ticks=99)
        s.host.journal.host_creator_stop_event(
            s.host.plan.record(), json.loads(canonical(asdict(actor))), "HostCreatorStopIntent"
        )
        with pytest.raises(ValueError):
            pool.submit(owner.current).result()
        with pytest.raises(ValueError):
            pool.submit(s.session.current).result()
        row = pool.submit(s.host.journal.host_read).result()
    assert row["unknown_request_outcome"] and s.session.owner.gpu_claims == {}
    # Original owned child stop must not ask for fresh host admission.
    assert s.session.stop() == 0
    assert s.host.journal.host_status()["unknown_request_outcome"]


def test_original_creator_then_runtime_lock_order_worker_callback_does_not_deadlock(startup):
    s = startup
    owner = s.session.start(**s.inputs)
    acquired, go, completed, errors = Event(), Event(), Event(), []

    def callback():
        try:
            with owner.metadata:
                acquired.set()
                assert go.wait(5)
                s.session.current()
        except Exception as error:
            errors.append(type(error).__name__)
        finally:
            completed.set()

    thread = Thread(target=callback, daemon=True)
    thread.start()
    assert acquired.wait(5)

    def admission():
        s.session.current()

    with ThreadPoolExecutor(1) as pool:
        queued = pool.submit(admission)
        go.set()
        assert completed.wait(5)
        queued.result(timeout=5)
    thread.join(5)
    assert not thread.is_alive() and not errors
    assert s.session.stop() == 0


@pytest.mark.parametrize("changed", ["header", "directory", "items", "inode"])
def test_same_S1_worker_read_pin_drift_not_adopted(startup, changed):
    s = startup
    s.session.start(**s.inputs)
    journal = s.host.journal
    if changed == "header":
        journal.header["attempt_id"] = "f" * 36
    elif changed == "directory":
        journal.read_view_args["directory"] += "-other"
    elif changed == "items":
        journal.read_view_args["items"][0]["metadata"]["name"] += "-other"
    else:
        path = journal.directory / "s1-install.sqlite"
        retained = journal.directory / "retained-original.sqlite"
        path.rename(retained)
        path.write_bytes(retained.read_bytes())
        path.chmod(0o600)
    with ThreadPoolExecutor(1) as pool:
        with pytest.raises(ValueError, match="ReadViewChanged"):
            pool.submit(journal.host_read).result()
    assert len(s.host.controls["starts"]) == 2


def test_readonly_worker_constructor_no_create_write_and_fork_denied(startup, monkeypatch):
    s = startup
    s.session.start(**s.inputs)
    journal = s.host.journal
    paths_before = sorted(p.name for p in journal.directory.iterdir())
    head = journal.host_status()["event_head"]
    init = S1InstallJournal.__init__
    seen = []

    def reader(self, *args, **kwargs):
        assert kwargs["read_only"] is True
        init(self, *args, **kwargs)
        seen.append(self)
        with pytest.raises(sqlite3.OperationalError):
            self.c.execute("INSERT INTO events VALUES(99,'x','x','x')")

    monkeypatch.setattr(S1InstallJournal, "__init__", reader)
    with ThreadPoolExecutor(1) as pool:
        assert pool.submit(journal.host_read).result()["event_head"] == head
    assert len(seen) == 1 and paths_before == sorted(p.name for p in journal.directory.iterdir())
    journal.origin_pid = os.getpid() + 1
    with pytest.raises(ValueError, match="Forked"):
        journal.host_read()
