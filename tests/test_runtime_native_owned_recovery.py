"""Actual S1/FD wire; Root/SELF/Owned/end positives are explicit TEST ports.

No actual GPU cleanup, physical return, fresh source fact or settlement proof.
"""

import json
import os
import select
import signal
import threading
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_kernel_end as end
from gpu_platform_agent import runtime_native_fd_custody as module
from gpu_platform_agent.runtime_cri_transport import receive
from gpu_platform_agent.runtime_host_owned import OwnedHostRecovery
from test_runtime_native_fd_receiver import receiver as receiver


@pytest.fixture
def captured(receiver, monkeypatch):
    parent, peer, query, state, journal, reads, held, publisher = receiver
    parent._accept(query, (publisher.fd, publisher.fd))
    with receive(peer, module.LIMIT):
        pass
    held[0].anchor, held[0].group = object(), object()
    controls = dict(
        producer_dead=True,
        anchor_dead=True,
        group_empty=True,
        permission=True,
        calls=[],
        effects=0,
        end_reads=0,
    )

    def exited(handle):
        selected = "producer_dead" if handle is publisher else "anchor_dead"
        assert handle is publisher or handle is held[0].anchor
        if not controls[selected]:
            raise ValueError("TEST original process not positively exited")
        return dict(exited=True, TEST=True)

    def empty(group):
        assert group is held[0].group
        controls["end_reads"] += 1
        if not controls["group_empty"]:
            raise ValueError("TEST original group not positively empty")
        return dict(state="Empty", TEST=True)

    monkeypatch.setattr(end, "pidfd_exit", exited)
    monkeypatch.setattr(end, "cgroup_end", empty)
    snapshot = journal.host_read()
    owner = object.__new__(OwnedHostRecovery)
    owner.gpu = SimpleNamespace(
        actor=parent.custody.actor,
        journal=journal,
        snapshot=snapshot,
        plan=SimpleNamespace(record=lambda: snapshot["operations"]["creator"]["plan"]),
        refs={query["reference"]["binding"]["target_sha256"]: query["reference"]},
    )
    owner.sandbox = SimpleNamespace(actor=parent.custody.actor, snapshot=snapshot)
    owner.current = lambda: controls["calls"].append("current")

    def permissions():
        controls["calls"].append("permission")
        if not controls["permission"]:
            raise ValueError("TEST current Owned rights revoked")

    def cleanup():
        permissions()
        controls["effects"] += 1  # TEST existing cleanup, not a real kernel effect.
        return dict(
            original_app_cleanup_recorded=True,
            physical_release_verified=False,
            settlement_authorized=False,
        )

    owner._permissions, owner.cleanup = permissions, cleanup
    return parent, owner, controls, state, held[0], journal, query


def test_unissued_original_cleanup_retires_only_metadata_and_replay_has_fresh_rights(captured):
    parent, owner, control, _, held, *_ = captured
    answer = parent.cleanup_owned(owner)
    assert answer["native_metadata_retired"] and held.closed and parent.retired
    assert not answer["physical_release_verified"] and not answer["settlement_authorized"]
    # Result dictionaries cannot edit the private immutable metadata receipt.
    answer["retained_native_end"]["group"]["state"] = "FOREIGN"
    assert parent.cleanup_owned(owner)["retained_native_end"]["group"]["state"] == "Empty"
    assert control["end_reads"] == 1 and control["effects"] == 2
    control["permission"] = False
    with pytest.raises(ValueError):
        parent.cleanup_owned(owner)
    assert control["effects"] == 2
    parent.close()


@pytest.mark.parametrize(
    "fault", ["producer", "anchor", "group", "permission", "snapshot", "member", "plan"]
)
def test_failed_original_cleanup_or_currentness_keeps_original_FDs(captured, fault):
    parent, owner, control, _, held, _, _ = captured
    if fault == "producer":
        control["producer_dead"] = False
    elif fault == "anchor":
        control["anchor_dead"] = False
    elif fault == "group":
        control["group_empty"] = False
    elif fault == "permission":
        control["permission"] = False
    elif fault == "snapshot":
        owner.sandbox.snapshot = {}
    elif fault == "member":
        owner.gpu.refs = {}
    else:
        owner.gpu.plan = SimpleNamespace(record=lambda: {})
    with pytest.raises(ValueError):
        parent.cleanup_owned(owner)
    assert not held.closed and not parent.retired
    held.pins()
    if fault in ("producer", "permission", "snapshot", "member", "plan"):
        assert control["effects"] == 0


@pytest.mark.parametrize("stage", ["attempt", "open", "device"])
def test_allocated_or_uncertain_history_never_retires_metadata_on_cleanup_success(captured, stage):
    parent, owner, _, state, held, *_ = captured
    if stage == "device":
        state["operations"]["device-allow"] = dict(exit_code=None)
    else:
        state["gpu_allocation_" + stage] = {"TEST": True}
    answer = parent.cleanup_owned(owner)
    assert answer["original_app_cleanup_recorded"] and not answer["native_metadata_retired"]
    assert not held.closed and not parent.retired
    with pytest.raises(ValueError):
        parent.close()


def test_revocation_during_end_read_denies_metadata_disposal(captured, monkeypatch):
    parent, owner, control, _, held, *_ = captured

    def group(_):
        control["permission"] = False
        return dict(state="Empty", TEST=True)

    monkeypatch.setattr(end, "cgroup_end", group)
    with pytest.raises(ValueError):
        parent.cleanup_owned(owner)
    assert not held.closed and not parent.retired


def test_32_cleanup_competitors_keep_one_private_end_receipt(captured):
    parent, owner, control, _, held, *_ = captured
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: parent.cleanup_owned(owner), range(32)))
    assert all(r["native_metadata_retired"] for r in results)
    assert held.closed and control["end_reads"] == 1


def test_changed_original_head_during_end_cannot_dispose_metadata(captured, monkeypatch):
    parent, owner, _, state, held, *_ = captured

    def group(_):
        state["gpu_allocation_attempt"] = {"TEST": "new committed history during end read"}
        state["head"] = "e" * 64
        return dict(state="Empty", TEST=True)

    monkeypatch.setattr(end, "cgroup_end", group)
    with pytest.raises(ValueError):
        parent.cleanup_owned(owner)
    assert not held.closed and not parent.retired


@pytest.mark.parametrize("missing", ["close", "fact"])
def test_missing_committed_raw_denied_before_source_constructor(captured, monkeypatch, missing):
    from gpu_platform_agent import runtime_allocation_recovery as allocation
    from gpu_platform_agent import runtime_release_recovery as release

    parent, _, _, state, *_ = captured
    if missing == "fact":
        state["gpu_allocation_close"] = {"TEST": True}
    monkeypatch.setattr(
        allocation, "RuntimeAllocationRawRecovery", lambda *_a, **_k: pytest.fail("source/key")
    )
    monkeypatch.setattr(
        release, "RuntimeReleaseRawRecovery", lambda *_a, **_k: pytest.fail("source/key")
    )
    with pytest.raises(ValueError):
        parent.recover_raw(capability="allocation" if missing == "close" else "physical_release")


@pytest.mark.parametrize("bad", ["record", "S1", "scope"])
def test_recovery_revalidates_original_S1_record_and_scope(captured, bad):
    parent, _, _, _, held, journal, _ = captured
    if bad == "record":
        data = json.loads(parent.record)
        data["reference"]["directory"] += "-FOREIGN"
        parent.record = module.canonical(data)
    elif bad == "S1":
        parent.s1_pin = ("FOREIGN",)
    else:
        # Same original S1 cannot silently become another member reference.
        data = json.loads(parent.record)
        data["reference"]["binding"]["node_uid"] = "00000000-0000-4000-8000-000000000000"
        parent.record = module.canonical(data)
    with pytest.raises(ValueError):
        parent.recovery_original()
    assert not held.closed


def test_receipt_is_not_recovered_by_new_parent_or_clearable_attempt(captured):
    parent, owner, _, _, held, *_ = captured
    parent.cleanup_owned(owner)
    assert held.closed
    old = parent.cleanup_receipt
    assert type(old) is bytes
    # Metadata tombstone is not an allocator/physical return token.
    result = deepcopy(parent.cleanup_owned(owner))
    assert not result["physical_release_verified"] and not result["settlement_authorized"]


@pytest.fixture
def cutoff(captured, monkeypatch):
    from gpu_platform_agent import runtime_gpu_host_references as references

    parent, _, _, _, _, journal, _ = captured
    # Signed members are exercised separately. Here privileged prefix/identity
    # remain TEST, but S1 transactions, CAS/hash replay and reopening are real.
    monkeypatch.setattr(
        references,
        "verify_inventory",
        lambda j, p: j.host_read()["operations"]["gpu_references"]["response"],
    )
    return captured


def test_positive_original_exit_closes_existing_inventory_once_and_survives_reopen(cutoff):
    parent, _, _, _, held, journal, _ = cutoff
    before = journal.host_read()
    count = journal.c.execute("SELECT count(*) FROM events").fetchone()[0]
    assert parent.seal_original_inventory() == "AdmissionClosed"
    after = journal.host_read()
    assert after["operations"]["gpu_references"]["response"]["closed"]
    assert before["operations"]["gpu_references"]["response"]["closed"] is False
    assert parent.seal_original_inventory() == "AlreadyRecorded"
    assert journal.c.execute("SELECT count(*) FROM events").fetchone()[0] == count + 1
    assert journal.host_read() == after and not held.closed
    assert not any(after[k] for k in ("physical_release_verified", "settlement_authorized"))


@pytest.mark.parametrize(
    "fault", ["live-producer", "missing-member", "CAS", "before-commit", "lost-reply"]
)
def test_cutoff_failure_preserves_originals_and_never_reinitializes(cutoff, monkeypatch, fault):
    from gpu_platform_agent import runtime_gpu_host_references as references

    parent, _, controls, _, held, journal, query = cutoff
    before = journal.host_read()
    method = module.S1InstallJournal.host_gpu_reference
    if fault == "live-producer":
        controls["producer_dead"] = False
    elif fault == "missing-member":
        monkeypatch.setattr(
            references,
            "verify_inventory",
            lambda *_: (_ for _ in ()).throw(ValueError("TEST signature/member missing")),
        )
    elif fault == "CAS":

        def raced(j, p):
            from test_runtime_gpu_host_references import ref

            j.host_gpu_reference(p.record(), ref((j, p), 2))
            return before["operations"]["gpu_references"]["response"]

        monkeypatch.setattr(references, "verify_inventory", raced)
    elif fault == "before-commit":
        append = module.S1InstallJournal._append

        def failed(j, *args):
            append(j, *args)
            raise OSError("TEST transaction interrupted")

        monkeypatch.setattr(module.S1InstallJournal, "_append", failed)
    else:

        def lost(j, *args, **kwargs):
            method(j, *args, **kwargs)
            raise OSError("TEST durable cutoff response lost")

        monkeypatch.setattr(module.S1InstallJournal, "host_gpu_reference", lost)
    with pytest.raises((OSError, ValueError)):
        parent.seal_original_inventory()
    assert not held.closed and not parent.retired
    if fault == "lost-reply":
        monkeypatch.setattr(module.S1InstallJournal, "host_gpu_reference", method)
        assert parent.seal_original_inventory() == "AlreadyRecorded"
    elif fault != "CAS":
        assert journal.host_read() == before
    assert (
        query["reference"]
        in journal.host_read()["operations"]["gpu_references"]["response"]["members"]
    )


def test_32_original_cutoff_competitors_keep_one_existing_event(cutoff):
    parent, _, _, _, held, journal, _ = cutoff
    count = journal.c.execute("SELECT count(*) FROM events").fetchone()[0]
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: parent.seal_original_inventory(), range(32)))
    assert results.count("AdmissionClosed") == 1 and results.count("AlreadyRecorded") == 31
    assert journal.c.execute("SELECT count(*) FROM events").fetchone()[0] == count + 1
    assert not held.closed


@pytest.mark.parametrize(
    "method",
    [
        "recovery_original",
        "seal_original_inventory",
        "owned_declaration",
        "cleanup_owned",
        "recover_raw",
    ],
)
def test_fork_denies_before_inherited_parent_mutex(captured, method):
    parent, owner, *_ = captured
    locked, release = threading.Event(), threading.Event()

    def holder():
        with parent.lock:
            locked.set()
            release.wait(5)

    thread = threading.Thread(target=holder)
    thread.start()
    assert locked.wait(2)
    child = os.fork()
    if child == 0:
        try:
            getattr(parent, method)(*([owner] if method == "cleanup_owned" else []))
        except ValueError:
            os._exit(92)
        os._exit(91)
    fd = os.pidfd_open(child)
    try:
        poll = select.poll()
        poll.register(fd, select.POLLIN)
        exited = bool(poll.poll(1500))
        if not exited:
            signal.pidfd_send_signal(fd, signal.SIGKILL)  # Only our own TEST fork.
        _, status = os.waitpid(child, 0)
        assert exited and status == 92 << 8
    finally:
        os.close(fd)
        release.set()
        thread.join(timeout=2)
        assert not thread.is_alive()
