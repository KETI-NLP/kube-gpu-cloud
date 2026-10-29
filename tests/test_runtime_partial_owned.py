"""Actual original S1/RO custody; process/Owned/GPU end positives are TEST.

No actual GPU/host cleanup, missing-pair adoption or physical return evidence.
"""

import json
import os
import select
import signal
import sqlite3
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from copy import deepcopy
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_kernel_end as end
from gpu_platform_agent import runtime_native_fd_custody as module
from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
from gpu_platform_agent.runtime_host_owned import OwnedHostRecovery
from test_runtime_native_fd_receiver import receiver as receiver


@pytest.fixture
def partial(receiver, monkeypatch):
    base, _, query, _, journal, _, _, publisher = receiver
    reader = S1InstallJournal(**journal.read_view_args, read_only=True)
    parent = module.OriginalNativeCustodian(
        base.custody, publisher, json.loads(base.startup), base.channel, original_s1=reader
    )
    controls = dict(dead=True, allowed=True, cleanup=0, checks=0)

    def exited(handle):
        assert handle is publisher
        if not controls["dead"]:
            raise ValueError("TEST original producer remains live")
        return dict(exited=True, TEST=True)

    monkeypatch.setattr(end, "pidfd_exit", exited)
    monkeypatch.setattr(end, "cgroup_end", lambda *_: pytest.fail("no retained native pair"))
    monkeypatch.setattr(module, "read_prefix", lambda *_: pytest.fail("no native Raw is adopted"))
    owner = object.__new__(OwnedHostRecovery)
    snapshot = journal.host_read()
    owner.gpu = SimpleNamespace(
        actor=parent.custody.actor,
        journal=journal,
        snapshot=snapshot,
        plan=SimpleNamespace(record=lambda: snapshot["operations"]["creator"]["plan"]),
        refs={query["reference"]["binding"]["target_sha256"]: query["reference"]},
    )
    owner.sandbox = SimpleNamespace(actor=parent.custody.actor, snapshot=snapshot)
    owner.current = lambda: None  # TEST native positive only.

    def permissions():
        controls["checks"] += 1
        if not controls["allowed"]:
            raise ValueError("TEST current Owned rights revoked")

    def cleanup():
        permissions()
        controls["cleanup"] += 1
        return dict(original_app_cleanup_recorded=True)

    owner._permissions, owner.cleanup = permissions, cleanup
    try:
        yield parent, owner, controls, journal, reader, query
    finally:
        parent.close()
        reader.close()


def test_pre_effect_original_S1_allows_existing_cleanup_without_fabricating_pair(partial):
    parent, owner, control, journal, reader, _ = partial
    before = journal.host_read()
    result = parent.cleanup_owned(owner)
    assert result["original_app_cleanup_recorded"]
    assert result["original_native_pair_available"] is False
    assert result["retained_native_end"] is None and not result["native_metadata_retired"]
    assert not result["physical_release_verified"] and not result["settlement_authorized"]
    assert parent.held is parent.record is parent.cleanup_receipt is None
    assert parent.cleanup_owned(owner) == result and control["cleanup"] == 2
    assert journal.host_read() == reader.host_read() == before
    parent.close()
    assert reader.host_read() == before  # Borrowed original is never closed by the custodian.


@pytest.mark.parametrize("fault", ["live", "rights", "scope", "S1-pin", "half-pair", "snapshot"])
def test_partial_cleanup_fault_never_creates_or_disposes_originals(partial, fault):
    parent, owner, control, _, _, _ = partial
    if fault == "live":
        control["dead"] = False
    elif fault == "rights":
        control["allowed"] = False
    elif fault == "scope":
        owner.gpu.plan = SimpleNamespace(record=lambda: {})
    elif fault == "S1-pin":
        parent.s1_pin = ("FOREIGN",)
    elif fault == "half-pair":
        parent.record = b"{}"
    else:
        owner.sandbox.snapshot = {}
    with pytest.raises((ValueError, KeyError)):
        parent.cleanup_owned(owner)
    assert control["cleanup"] == 0 and parent.held is None and not parent.retired


def test_missing_pair_remains_ineligible_for_Raw_even_with_original_S1(partial, monkeypatch):
    from gpu_platform_agent import runtime_allocation_recovery as allocation

    parent, *_ = partial
    monkeypatch.setattr(
        allocation,
        "RuntimeAllocationRawRecovery",
        lambda *_a, **_k: pytest.fail("source credentials"),
    )
    with pytest.raises(ValueError):
        parent.recover_raw()


def test_same_bytes_replacement_is_not_original_pre_effect_reader(partial):
    parent, _, _, journal, _, _ = partial
    path = journal.directory / "s1-install.sqlite"
    replacement = path.with_suffix(".TEST-copy")
    replacement.write_bytes(path.read_bytes())
    replacement.chmod(0o600)
    os.replace(replacement, path)  # Only our disposable TEST store.
    with pytest.raises(ValueError):
        parent.cleanup_snapshot()


def test_32_partial_cleanup_competitors_recheck_current_rights_without_pair(partial):
    parent, owner, control, *_ = partial
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: parent.cleanup_owned(owner), range(32)))
    assert all(r["original_app_cleanup_recorded"] for r in results)
    assert all(not r["native_metadata_retired"] for r in results)
    assert control["cleanup"] == 32 and control["checks"] >= 128
    control["allowed"] = False
    with pytest.raises(ValueError):
        parent.cleanup_owned(owner)
    assert control["cleanup"] == 32


def test_revocation_during_final_S1_read_denies_partial_completion(partial, monkeypatch):
    parent, owner, control, *_ = partial
    snapshot, reads = parent.cleanup_snapshot, []

    def checked():
        value = snapshot()
        reads.append(value)
        if len(reads) == 2:
            control["allowed"] = False  # TEST current rights lost during final slow read.
        return value

    monkeypatch.setattr(parent, "cleanup_snapshot", checked)
    with pytest.raises(ValueError):
        parent.cleanup_owned(owner)
    assert control["cleanup"] == 1 and not parent.retired and parent.held is None


def test_GPU_only_cleanup_rechecks_rights_after_last_S1_read(partial, monkeypatch):
    from gpu_platform_agent import runtime_gpu_app_cleanup as cleanup
    from gpu_platform_agent.runtime_gpu_owned_graph import OwnedGPUHostGraph

    parent, owner, control, *_ = partial
    graph = object.__new__(OwnedGPUHostGraph)
    graph.__dict__.update(owner.gpu.__dict__)
    graph.current = owner.current
    graph._permissions = lambda _: owner._permissions()  # Explicit TEST native/Owned positives.
    monkeypatch.setattr(cleanup, "cleanup_apps", lambda _: dict(original_app_cleanup_recorded=True))
    snapshot, calls = parent.cleanup_snapshot, []

    def checked():
        value = snapshot()
        calls.append(value)
        if len(calls) == 2:
            control["allowed"] = False
        return value

    monkeypatch.setattr(parent, "cleanup_snapshot", checked)
    with pytest.raises(ValueError):
        parent.cleanup_gpu_owned(graph)
    assert parent.held is parent.cleanup_receipt is None and not parent.retired


@pytest.mark.parametrize("method", ["cleanup_snapshot", "cleanup_gpu_owned"])
def test_partial_cleanup_fork_denies_before_inherited_mutex(partial, method):
    from gpu_platform_agent.runtime_gpu_owned_graph import OwnedGPUHostGraph

    parent, *_ = partial
    args = [object.__new__(OwnedGPUHostGraph)] if method == "cleanup_gpu_owned" else []
    locked, release = threading.Event(), threading.Event()

    def hold():
        with parent.lock:
            locked.set()
            release.wait(5)

    thread = threading.Thread(target=hold)
    thread.start()
    assert locked.wait(2)
    child = os.fork()
    if child == 0:
        try:
            getattr(parent, method)(*args)
        except ValueError:
            os._exit(92)
        os._exit(91)
    fd = os.pidfd_open(child)
    try:
        poll = select.poll()
        poll.register(fd, select.POLLIN)
        exited = bool(poll.poll(1500))
        if not exited:
            signal.pidfd_send_signal(fd, signal.SIGKILL)  # Our own disposable TEST child only.
        _, status = os.waitpid(child, 0)
        assert exited and status == 92 << 8
    finally:
        os.close(fd)
        release.set()
        thread.join(timeout=2)
        assert not thread.is_alive()


def test_no_pre_effect_reader_cannot_be_replaced_by_matching_filename(receiver, monkeypatch):
    parent, _, _, _, _, _, _, publisher = receiver
    monkeypatch.setattr(end, "pidfd_exit", lambda h: dict(TEST=h is publisher, exited=True))
    with pytest.raises(ValueError):
        parent.cleanup_snapshot()


@pytest.mark.parametrize("bad", ["writable", "foreign-startup", "closed"])
def test_original_reader_port_is_exact_live_readonly_and_same_scope(receiver, bad):
    base, _, _, _, journal, *_ = receiver
    startup = json.loads(base.startup)
    with closing(S1InstallJournal(**journal.read_view_args, read_only=True)) as reader:
        if bad == "foreign-startup":
            startup = deepcopy(startup)
            startup["journal"]["attempt_id"] = "00000000-0000-4000-8000-000000000000"
        elif bad == "closed":
            reader.close()
        with pytest.raises((ValueError, sqlite3.ProgrammingError)):
            module.original_s1_pin(journal if bad == "writable" else reader, startup)
