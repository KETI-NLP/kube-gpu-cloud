"""Local signed outbox/current API link; no actual allocation or GPU authority."""

import copy
import hashlib
import multiprocessing
from concurrent.futures import ThreadPoolExecutor
from dataclasses import FrozenInstanceError, replace
from datetime import timedelta
from uuid import uuid4

import pytest
import test_scoped_runc as native_fixture
import test_scoped_runtime_guard as guard_fixture
from gpu_platform_agent import scoped_runtime_guard as guard
from gpu_platform_agent.allocation_outbox import AllocationOutbox
from gpu_platform_agent.runtime_allocation_head import (
    AllocationHeadError,
    RuntimeAllocationHeadReader,
)
from gpu_platform_agent.runtime_dispatch_journal import RuntimeDispatchAuthority
from gpu_platform_agent.scoped_runc import ScopedRunc
from gpu_platform_evidence import digest, generate
from test_allocation_authority_provider import source_registration
from test_allocation_outbox import Remote
from test_workload_compiler import NOW

target = guard_fixture.target
elf = native_fixture.elf
native_setup = native_fixture.setup


class HeadRemote(Remote):
    def __init__(self, registered):
        super().__init__(registered)
        self.calls = []
        self.hook = lambda _operation, _count: None

    def list_sessions(self):
        self.calls.append("catalog")
        self.hook("catalog", self.calls.count("catalog"))
        return super().list_sessions()

    def get_session(self, sid):
        self.calls.append("session")
        self.hook("session", self.calls.count("session"))
        value = super().get_session(sid)
        return (
            None
            if value is None
            else value
            | {
                "accounting_eligible": False,
                "release_verified": False,
            }
        )

    def get_receipt(self, sid, seq):
        self.calls.append("receipt")
        self.hook("receipt", self.calls.count("receipt"))
        return super().get_receipt(sid, seq)


@pytest.fixture
def setup(target, tmp_path):
    key, registered = source_registration(target.scope.node_uid, target.boot_id)
    registered["registration"]["scope"]["cluster_uid"] = target.scope.cluster_uid
    value = {
        "schema": "allocation-authority-snapshot-v1",
        "session_id": str(uuid4()),
        "sequence": 1,
        "previous_hash": "0" * 64,
        "observed_at": NOW.isoformat(),
        "allocation": {
            "rank": target.rank,
            "allocation_id": target.allocation_id,
            "generation": target.generation,
            "group_id": target.group_id,
            "attempt_id": str(target.binding.attempt_id),
            "node_uid": target.scope.node_uid,
            "boot_id": target.boot_id,
            "pod_uid": target.pod_uid,
            "container_id": target.container_id,
            "device_uuids": registered["registration"]["devices"],
            "gpu": 1,
            "cpu": 250,
            "memory": 268435456,
            "started_at": NOW.isoformat(),
            "ended_at": None,
        },
        "accounting_eligible": False,
        "release_verified": False,
        "execution_enabled": False,
    }
    target = replace(target, allocation_sha256=digest(value["allocation"]))
    box = AllocationOutbox(tmp_path / "allocation", registered, key, threadsafe=True)
    remote = HeadRemote(registered)
    box.append(value)
    box.flush(remote)
    reader = RuntimeAllocationHeadReader(
        box,
        remote,
        target,
        registration_sha256=digest(registered),
        session_id=value["session_id"],
        max_age=timedelta(seconds=30),
        clock=lambda: NOW,
    )
    remote.calls.clear()
    try:
        yield target, box, remote, reader, value, key
    finally:
        box.close()


def test_fresh_read_is_closed_immutable_and_read_only_without_authority_flags(setup):
    target, box, remote, reader, value, _ = setup
    path = box.directory / "allocation.sqlite"
    before = hashlib.sha256(path.read_bytes()).hexdigest(), box.status()
    head = reader.inspect(target)
    assert head.target_sha256 == target.sha256 and head.snapshot_sha256 == digest(value)
    assert head.sequence == 1 and head.session_id == value["session_id"]
    assert set(head.__dataclass_fields__) == {
        "target_sha256",
        "registration_sha256",
        "source_id",
        "epoch",
        "revision",
        "session_id",
        "sequence",
        "snapshot_sha256",
        "envelope_sha256",
        "receipt_sha256",
    }
    with pytest.raises(FrozenInstanceError):
        head.sequence = 2
    assert remote.calls == ["catalog", "session", "receipt", "session", "catalog"]
    assert before == (hashlib.sha256(path.read_bytes()).hexdigest(), box.status())
    assert not box.status()["accounting_eligible"] and not box.status()["execution_enabled"]


def test_inspect_does_not_append_flush_or_repair_ACK(setup, monkeypatch):
    def forbidden(*_args):
        raise AssertionError("must not write an allocation, ACK or raw snapshot")

    monkeypatch.setattr(setup[1], "append", forbidden)
    monkeypatch.setattr(setup[1], "flush", forbidden)
    monkeypatch.setattr(setup[2], "append_snapshot", forbidden)
    assert setup[3].inspect(setup[0]).sequence == 1


def test_unrelated_zero_tail_does_not_block_current_target_or_prove_return(setup):
    original = setup[2].list_sessions
    empty = {"session_id": str(uuid4()), "maximum_sequence": 0}
    setup[2].list_sessions = lambda: {"items": [*original()["items"], empty]}
    assert setup[3].inspect(setup[0]).sequence == 1


@pytest.mark.parametrize(
    "field,value",
    [
        pytest.param("source_id", str(uuid4()), id="source-id"),
        pytest.param("epoch", str(uuid4()), id="epoch"),
        pytest.param("session_id", str(uuid4()), id="session-id"),
        ("current_registration", False),
        ("current_registration", 1),
        ("state", "Gap"),
        ("state", "Conflict"),
        ("state", "RevokedOrSuperseded"),
        ("head_sequence", True),
        ("maximum_sequence", 2),
        ("head_hash", "f" * 64),
        ("accounting_eligible", True),
        ("release_verified", 0),
    ],
)
def test_central_session_identity_gap_conflict_rotation_and_flags_rejected(setup, field, value):
    remote = setup[2]
    original = remote.get_session
    remote.get_session = lambda sid: original(sid) | {field: value}
    with pytest.raises(AllocationHeadError, match="^RuntimeAllocationHeadRejected$"):
        setup[3].inspect(setup[0])
    assert not setup[1].status()["quarantined"]


@pytest.mark.parametrize(
    "mode", ["missing", "unknown", "private-error", "unknown-catalog", "duplicate"]
)
def test_unavailable_or_unbounded_remote_is_redacted_and_never_absence(setup, mode):
    remote = setup[2]
    if mode == "private-error":

        def failure(*_args):
            raise OSError("secret://private-credential-never-return")

        remote.get_session = failure
    elif mode == "missing":
        remote.get_session = lambda _sid: None
    elif mode == "unknown":
        original = remote.get_session
        remote.get_session = lambda sid: original(sid) | {"unexpected": "private"}
    elif mode == "unknown-catalog":
        remote.list_sessions = lambda: {
            "items": [{"session_id": str(uuid4()), "maximum_sequence": 1}]
        }
    else:
        original = remote.list_sessions
        remote.list_sessions = lambda: {"items": original()["items"] * 2}
    with pytest.raises(AllocationHeadError, match="^RuntimeAllocationHeadRejected$"):
        setup[3].inspect(setup[0])


@pytest.mark.parametrize("change", ["missing", "id", "flag", "head", "decision"])
def test_exact_immutable_receipt_required_not_just_matching_snapshot_hash(setup, change):
    remote, value = setup[2], setup[4]
    receipt = copy.deepcopy(remote.receipts[(value["session_id"], 1)])
    if change == "missing":
        receipt = None
    elif change == "id":
        receipt["id"] = str(uuid4())
    elif change == "flag":
        receipt["execution_enabled"] = True
    elif change == "head":
        receipt["head_sequence"] = 0
    else:
        receipt["decision"] = "Gap"
    remote.get_receipt = lambda *_args: receipt
    with pytest.raises(AllocationHeadError):
        setup[3].inspect(setup[0])


@pytest.mark.parametrize("seconds", [-1, 31])
def test_future_clock_or_stale_snapshot_rejected_without_timeout_release(setup, seconds):
    setup[3].clock = lambda: NOW + timedelta(seconds=seconds)
    with pytest.raises(AllocationHeadError):
        setup[3].inspect(setup[0])


def test_slow_remote_and_clock_regression_checked_after_IO(setup):
    for final in [NOW - timedelta(microseconds=1), NOW + timedelta(seconds=31)]:
        ticks = iter([NOW, final])
        setup[3].clock = lambda ticks=ticks: next(ticks)
        with pytest.raises(AllocationHeadError):
            setup[3].inspect(setup[0])


@pytest.mark.parametrize("phase", ["session", "receipt", "catalog"])
def test_remote_revocation_between_reads_is_not_a_cached_positive(setup, phase):
    remote = setup[2]

    def invalidate(operation, count):
        if operation == phase and count == (2 if phase != "receipt" else 1):
            raise PermissionError("private rotated bearer")

    remote.hook = invalidate
    with pytest.raises(AllocationHeadError):
        setup[3].inspect(setup[0])


def heartbeat(setup, *, acknowledge=True):
    _, box, remote, _, first, _ = setup
    value = copy.deepcopy(first)
    value.update(sequence=2, previous_hash=digest(first))
    box.append(value)
    if acknowledge:
        box.flush(remote)
    return value


def test_new_current_heartbeat_same_allocation_replaces_no_identity_or_source_pin(setup):
    first = setup[3].inspect(setup[0])
    value = heartbeat(setup)
    second = setup[3].inspect(setup[0])
    assert first.sequence == 1 and second.sequence == 2
    assert second.snapshot_sha256 == digest(value)
    assert first.target_sha256 == second.target_sha256
    assert first.registration_sha256 == second.registration_sha256


def test_local_tail_changes_during_remote_read_fail_and_unacknowledged_tail_stays_unrepaired(setup):
    remote = setup[2]
    remote.hook = lambda op, _count: (
        heartbeat(setup, acknowledge=False) if op == "receipt" else None
    )
    with pytest.raises(AllocationHeadError):
        setup[3].inspect(setup[0])
    assert setup[1].status()["retained"] == 2 and setup[1].status()["acknowledged"] == 1


@pytest.mark.parametrize(
    "field",
    [
        "allocation_id",
        "group_id",
        "pod_uid",
        "boot_id",
        "container_id",
        "allocation_sha256",
    ],
)
def test_original_target_pin_never_rebased_even_to_another_valid_target(setup, field):
    value = "f" * 64 if field in {"container_id", "allocation_sha256"} else str(uuid4())
    with pytest.raises(AllocationHeadError):
        setup[3].inspect(replace(setup[0], **{field: value}))


def test_registration_replaced_or_quarantined_local_source_rejected_before_remote(setup):
    registered = setup[1].registered
    original = registered["registration"]["revision"]
    registered["registration"]["revision"] += 1
    with pytest.raises(AllocationHeadError):
        setup[3].inspect(setup[0])
    registered["registration"]["revision"] = original
    with pytest.raises(ValueError):
        setup[1].quarantine("test-only-existing-Unknown")
    with pytest.raises(AllocationHeadError):
        setup[3].inspect(setup[0])
    assert setup[2].calls == []


def test_restart_read_only_no_signing_key_and_same_original_registration_session(setup):
    target, box, remote, _, value, _ = setup
    directory, registered = box.directory, box.registered
    box.close()
    reopened = AllocationOutbox(directory, registered)
    try:
        reader = RuntimeAllocationHeadReader(
            reopened,
            remote,
            target,
            registration_sha256=digest(registered),
            session_id=value["session_id"],
            max_age=timedelta(seconds=30),
            clock=lambda: NOW,
        )
        assert reopened.private_key is None and reader.inspect(target).sequence == 1
    finally:
        reopened.close()


def test_reader_rejects_fork_inherited_SQLite_and_custody(setup):
    context = multiprocessing.get_context("fork")
    read, write = context.Pipe(duplex=False)

    def child():
        try:
            setup[3].inspect(setup[0])
        except AllocationHeadError:
            write.send(True)
        else:
            write.send(False)
        finally:
            write.close()

    process = context.Process(target=child)
    process.start()
    assert read.poll(5) and read.recv() is True
    process.join(5)
    assert process.exitcode == 0
    read.close()
    write.close()


@pytest.fixture
def integration(setup, native_setup, tmp_path):
    target = replace(setup[0], spec_sha256=native_setup[0].spec_sha256)
    reader = RuntimeAllocationHeadReader(
        setup[1],
        setup[2],
        target,
        registration_sha256=digest(setup[1].registered),
        session_id=setup[4]["session_id"],
        max_age=timedelta(seconds=30),
        clock=lambda: NOW,
    )
    adapter = ScopedRunc(target, **native_setup[3])
    state = [
        guard.CurrentRuntime(target.sha256, target.scope, True, True, True, False, True, False)
    ]
    authority = RuntimeDispatchAuthority(
        tmp_path / "dispatch",
        target,
        adapter.custody_sha256,
        generate()[0],
        current_reader=lambda _target, _op: state[0],
        allocation_head_reader=reader,
        create=True,
    )
    adapter.authority = authority
    try:
        yield adapter, authority, state, native_setup[4], setup[2], reader
    finally:
        authority.close()


def run(integration, operation="create"):
    return integration[0].invoke(operation, clock=lambda: NOW)


def test_source_reader_connected_to_existing_guard_and_native_without_granting_other_caps(
    integration,
):
    assert run(integration)["native_invoked"]
    assert native_fixture.calls(integration[3]) == ["create"]
    # Four fresh reads: before intent, after intent, native preparation, after native.
    assert integration[4].calls.count("receipt") == 4
    assert integration[1].journal.state()["sequence"] == 2
    assert not integration[1].journal.state()["execution_enabled"]


@pytest.mark.parametrize(
    "field", ["allocation_current", "independent_deadline_current", "launch_fenced"]
)
def test_fresh_source_head_cannot_supply_allocation_deadline_or_fence_authority(integration, field):
    integration[2][0] = replace(integration[2][0], **{field: field == "launch_fenced"})
    with pytest.raises(guard.RuntimeGuardError):
        run(integration)
    assert native_fixture.calls(integration[3]) == []
    assert integration[1].journal.state()["sequence"] == 0


@pytest.mark.parametrize("operation", ["create", "kill", "delete", "state"])
def test_known_or_owned_recovery_state_do_not_need_vanished_launch_source(integration, operation):
    if operation == "create":
        run(integration)

    def unavailable(*_args):
        raise ConnectionError("private source lost")

    integration[4].get_session = unavailable
    integration[2][0] = replace(
        integration[2][0],
        allocation_current=False,
        independent_deadline_current=False,
        launch_fenced=True,
    )
    assert run(integration, operation)["native_invoked"] == (operation != "create")


def test_source_loss_after_dispatch_keeps_Unresolved_and_replay_never_calls_remote(integration):
    remote = integration[4]

    def failure(op, count):
        if op == "receipt" and count == 2:
            raise ConnectionError("source lost after intent")

    remote.hook = failure
    with pytest.raises(guard.RuntimeGuardError):
        run(integration)
    assert integration[1].journal.state()["sequence"] == 1
    remote.calls.clear()
    with pytest.raises(guard.RuntimeGuardError, match="^RuntimeGuardReconciliationRequired$"):
        run(integration)
    assert remote.calls == [] and native_fixture.calls(integration[3]) == []


def test_source_loss_after_real_native_effect_does_not_commit_known_receipt(integration):
    remote = integration[4]

    def failure(op, count):
        if op == "receipt" and count == 4:
            raise PermissionError("source revoked after actual effect")

    remote.hook = failure
    with pytest.raises(guard.RuntimeGuardError, match="^RuntimeGuardNativeOutcomeUnknown$"):
        run(integration)
    assert native_fixture.calls(integration[3]) == ["create"]
    assert integration[1].journal.state()["sequence"] == 1
    with pytest.raises(guard.RuntimeGuardError, match="^RuntimeGuardReconciliationRequired$"):
        run(integration)
    assert native_fixture.calls(integration[3]) == ["create"]
    assert run(integration, "delete")["native_invoked"]
    assert integration[1].journal.state()["operations"]["create"]["exit_code"] is None


def test_32_competitors_share_existing_custody_and_only_one_native_effect(integration):
    with ThreadPoolExecutor(max_workers=32) as pool:
        results = list(pool.map(lambda _index: run(integration), range(32)))
    assert sum(result["native_invoked"] for result in results) == 1
    assert native_fixture.calls(integration[3]) == ["create"]
    assert integration[4].calls.count("receipt") == 4


@pytest.mark.parametrize("phase", [1, 2, 3, 4])
def test_slow_head_lookup_cannot_extend_original_launch_window(integration, phase):
    current = [NOW]

    def slow(_operation, count):
        if _operation == "receipt" and count == phase:
            current[0] = integration[0].target.start_before

    integration[4].hook = slow
    with pytest.raises(guard.RuntimeGuardError):
        integration[0].invoke("create", clock=lambda: current[0])
    assert integration[1].journal.state()["sequence"] == (0 if phase == 1 else 1)
    assert native_fixture.calls(integration[3]) == (["create"] if phase == 4 else [])
    if phase != 1:
        integration[4].calls.clear()
        with pytest.raises(guard.RuntimeGuardError, match="^RuntimeGuardReconciliationRequired$"):
            run(integration)
        assert integration[4].calls == []


@pytest.mark.parametrize("max_age", [timedelta(0), timedelta(seconds=-1), 30, True, None])
def test_trusted_freshness_policy_must_be_explicit_positive_timedelta(setup, max_age):
    with pytest.raises(AllocationHeadError):
        RuntimeAllocationHeadReader(
            setup[1],
            setup[2],
            setup[0],
            registration_sha256=digest(setup[1].registered),
            session_id=setup[4]["session_id"],
            max_age=max_age,
        )


@pytest.mark.parametrize("phase", [1, 2, 3, 4])
@pytest.mark.parametrize(
    "field",
    [
        "permission_current",
        "ownership_current",
        "allocation_current",
        "independent_deadline_current",
        "launch_fenced",
    ],
)
def test_provider_revocation_during_head_IO_is_rechecked_after_lookup(integration, phase, field):
    def changed(operation, count):
        if operation == "receipt" and count == phase:
            integration[2][0] = replace(
                integration[2][0],
                **{field: field == "launch_fenced"},
            )

    integration[4].hook = changed
    with pytest.raises(guard.RuntimeGuardError):
        run(integration)
    assert integration[1].journal.state()["sequence"] == (0 if phase == 1 else 1)
    assert native_fixture.calls(integration[3]) == (["create"] if phase == 4 else [])
