"""Native process + shared production storage, with test-only currentness/key."""

import copy
import multiprocessing
import sqlite3
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import pytest
import test_scoped_runc as native_fixture
from cryptography.exceptions import InvalidSignature
from gpu_platform_agent import scoped_runtime_guard as guard
from gpu_platform_agent.boundary_journal import BoundaryJournal
from gpu_platform_agent.runtime_dispatch_journal import (
    RuntimeDispatchAuthority,
    RuntimeDispatchError,
)
from gpu_platform_evidence import boundary_events, digest, generate
from gpu_platform_evidence import runtime_dispatch as c
from gpu_platform_evidence.node_observation import public_key
from test_workload_compiler import NOW

elf = native_fixture.elf
target = native_fixture.target
native_setup = native_fixture.setup


@pytest.fixture
def setup(native_setup, tmp_path):
    target, _, adapter, options, root, bundle, binary = native_setup
    key = generate()[0]
    state = [guard.CurrentRuntime(target.sha256, target.scope, True, True, True, True, True, False)]
    authority = RuntimeDispatchAuthority(
        tmp_path / "journal",
        target,
        adapter.custody_sha256,
        key,
        current_reader=lambda target, operation: state[0],
        create=True,
    )
    adapter.authority = authority
    try:
        yield target, adapter, authority, key, state, options, root, bundle, binary
    finally:
        authority.close()


def run(setup, operation="create"):
    return setup[1].invoke(operation, clock=lambda: NOW)


def reopen(setup):
    authority = setup[2]
    authority.close()
    new = RuntimeDispatchAuthority(
        authority.journal.directory,
        setup[0],
        setup[1].custody_sha256,
        setup[3],
        current_reader=lambda target, operation: setup[4][0],
    )
    setup[1].authority = new
    return new


def test_native_process_committed_history_reopens_known_without_reexecution(setup):
    assert run(setup)["native_exit_code"] == 0
    bundle = setup[2].journal.bundle()
    assert [r["body"]["kind"] for r in bundle["records"]] == ["Dispatch", "Receipt"]
    assert native_fixture.calls(setup[6]) == ["create"]
    with reopen(setup) as authority:
        assert authority.journal.bundle() == bundle
        assert run(setup)["native_invoked"] is False
        assert run(setup, "start")["native_exit_code"] == 0
        assert native_fixture.calls(setup[6]) == ["create", "start"]
        assert all(
            authority.journal.state()[k] is False
            for k in ("accounting_eligible", "release_verified", "execution_enabled")
        )


@pytest.mark.parametrize("mode", ["sleep", "signal"])
def test_actual_timeout_signal_retains_dispatch_without_receipt_or_retry(setup, mode):
    (setup[6] / "behavior").write_text(mode)
    setup[1].timeout = 0.05
    with pytest.raises(guard.RuntimeGuardError, match="^RuntimeGuardNativeOutcomeUnknown$"):
        run(setup)
    before = setup[2].journal.bundle()
    assert len(before["records"]) == 1
    with reopen(setup) as authority:
        with pytest.raises(guard.RuntimeGuardError, match="^RuntimeGuardReconciliationRequired$"):
            run(setup)
        assert authority.journal.bundle() == before
    assert native_fixture.calls(setup[6]) == ["create"]


@pytest.mark.parametrize(
    "phase,committed",
    [("Dispatch", False), ("Dispatch", True), ("Receipt", False), ("Receipt", True)],
)
def test_commit_or_response_loss_reopen_has_no_second_native_effect(
    setup, monkeypatch, phase, committed
):
    append = setup[2].journal.append

    def fail(kind, *args, **kwargs):
        if kind == phase:
            if committed:
                append(kind, *args, **kwargs)
            raise OSError("private journal credential must not escape")
        return append(kind, *args, **kwargs)

    monkeypatch.setattr(setup[2].journal, "append", fail)
    with pytest.raises(guard.RuntimeGuardError):
        run(setup)
    assert native_fixture.calls(setup[6]) == ([] if phase == "Dispatch" else ["create"])
    with reopen(setup):
        if phase == "Dispatch" and not committed:
            assert run(setup)["native_invoked"]
        elif phase == "Receipt" and committed:
            assert run(setup)["native_invoked"] is False
        else:
            with pytest.raises(
                guard.RuntimeGuardError, match="^RuntimeGuardReconciliationRequired$"
            ):
                run(setup)
    assert native_fixture.calls(setup[6]) == (
        ["create"] if not (phase == "Dispatch" and committed) else []
    )


def test_32_competitors_same_existing_writer_one_native_effect(setup):
    barrier = threading.Barrier(32)

    def competitor(_):
        barrier.wait()
        return run(setup)

    with ThreadPoolExecutor(max_workers=32) as executor:
        results = list(executor.map(competitor, range(32)))
    assert sum(result["native_invoked"] for result in results) == 1
    assert native_fixture.calls(setup[6]) == ["create"]
    assert setup[2].journal.state()["sequence"] == 2


def test_second_process_owner_cannot_acquire_inherited_or_new_custody(setup):
    context = multiprocessing.get_context("fork")
    read, write = context.Pipe(duplex=False)

    def child():
        inherited, fresh = False, False
        try:
            run(setup)
        except guard.RuntimeGuardError:
            inherited = True
        try:
            RuntimeDispatchAuthority(
                setup[2].journal.directory,
                setup[0],
                setup[1].custody_sha256,
                setup[3],
                current_reader=lambda target, operation: setup[4][0],
            )
        except BlockingIOError:
            fresh = True
        write.send((inherited, fresh))
        write.close()

    process = context.Process(target=child)
    process.start()
    write.close()
    assert read.poll(10)
    assert read.recv() == (True, True)
    process.join(timeout=10)
    assert process.exitcode == 0
    read.close()
    assert native_fixture.calls(setup[6]) == []


@pytest.mark.parametrize("operation", ["kill", "delete", "state"])
def test_owned_recovery_without_create_source_deadline_or_original_spec(setup, operation):
    setup[4][0] = replace(
        setup[4][0],
        source_current=False,
        allocation_current=False,
        independent_deadline_current=False,
        launch_fenced=True,
    )
    (setup[7] / "config.json").unlink()
    assert run(setup, operation)["native_exit_code"] == 0


def test_state_fresh_at_journal_capacity_without_new_history(setup, monkeypatch):
    monkeypatch.setattr(c, "MAX_RECORDS", 1)
    with pytest.raises(guard.RuntimeGuardError, match="^RuntimeGuardNativeOutcomeUnknown$"):
        run(setup)
    before = setup[2].journal.bundle()
    assert run(setup, "state")["native_invoked"]
    assert run(setup, "state")["native_invoked"]
    assert setup[2].journal.bundle() == before


@pytest.mark.parametrize("operation", ["kill", "delete"])
def test_recovery_intent_prevents_new_launch_but_is_not_a_physical_fence(setup, operation):
    assert run(setup, operation)["physical_release_verified"] is False
    with pytest.raises(guard.RuntimeGuardError, match="^RuntimeGuardProviderFailed$"):
        run(setup)
    assert native_fixture.calls(setup[6]) == [operation]


@pytest.mark.parametrize("create", ["missing", "unknown", "failed"])
def test_start_requires_known_successful_create_in_same_history(setup, create):
    if create == "unknown":
        with setup[2].lease(setup[0], "create") as lease:
            lease.intent()
    elif create == "failed":
        (setup[6] / "behavior").write_text("exit7")
        run(setup)
    before = native_fixture.calls(setup[6])
    with pytest.raises(guard.RuntimeGuardError, match="^RuntimeGuardProviderFailed$"):
        run(setup, "start")
    assert native_fixture.calls(setup[6]) == before


@pytest.mark.parametrize("field", ["binary_sha256", "root", "bundle"])
def test_changed_transport_does_not_replay_known_or_open_other_root(setup, field):
    run(setup)
    setattr(setup[1], field, "f" * 64 if field == "binary_sha256" else "/tmp/private-different")
    with pytest.raises(guard.RuntimeGuardError, match="^RuntimeGuardProviderFailed$"):
        run(setup)


@pytest.mark.parametrize(
    "method,args", [("current", ()), ("lookup", ()), ("intent", ()), ("finish", (0,))]
)
def test_escaped_lease_cannot_read_or_mutate_outside_custody(setup, method, args):
    with setup[2].lease(setup[0], "create") as lease:
        pass
    with pytest.raises(RuntimeDispatchError):
        getattr(lease, method)(*args)
    assert setup[2].journal.state()["sequence"] == 0


def test_other_thread_cannot_use_active_lease(setup):
    with setup[2].lease(setup[0], "create") as lease:
        with ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(lease.intent)
            with pytest.raises(RuntimeDispatchError):
                future.result()
    assert setup[2].journal.state()["sequence"] == 0


@pytest.mark.parametrize(
    "action",
    [
        "UPDATE identity SET body='{}'",
        "DELETE FROM identity",
        "UPDATE records SET body='{}'",
        "DELETE FROM records",
    ],
)
def test_existing_storage_triggers_keep_native_history_immutable(setup, action):
    run(setup)
    with pytest.raises(sqlite3.IntegrityError):
        setup[2].journal.db.execute(action)
    assert setup[2].journal.state()["sequence"] == 2


@pytest.mark.parametrize(
    "change",
    [
        "signature",
        "domain",
        "head",
        "sequence",
        "bool-sequence",
        "exit-bool",
        "exit-range",
        "grant",
        "release",
        "execution",
        "profile",
        "target",
        "receipt-first",
        "duplicate",
        "payload-extra",
    ],
)
def test_replay_rejects_corruption_or_authority_promotion(setup, change):
    run(setup)
    journal = setup[2].journal
    bundle = copy.deepcopy(journal.bundle())
    body = bundle["records"][-1]["body"]
    domain = c.JOURNAL
    if change == "signature":
        bundle["records"][-1]["signature"] = "0" * 128
    elif change == "domain":
        domain = boundary_events.JOURNAL
    elif change == "head":
        body["previous_hash"] = "f" * 64
    elif change in {"sequence", "bool-sequence"}:
        body["sequence"] = 7 if change == "sequence" else True
    elif change in {"exit-bool", "exit-range"}:
        body["payload"]["exit_code"] = True if change == "exit-bool" else 256
    elif change in {"grant", "release", "execution"}:
        body[
            {
                "grant": "accounting_eligible",
                "release": "release_verified",
                "execution": "execution_enabled",
            }[change]
        ] = True
    elif change == "profile":
        bundle["scope"]["profile"] = boundary_events.PROFILE
    elif change == "target":
        body["operation_id"] = "f" * 64
    elif change == "receipt-first":
        bundle["records"] = bundle["records"][1:]
        body["sequence"], body["previous_hash"] = 1, "0" * 64
    elif change == "duplicate":
        bundle["records"].append(copy.deepcopy(bundle["records"][-1]))
        body = bundle["records"][-1]["body"]
        body["sequence"], body["previous_hash"] = 3, digest(bundle["records"][-2])
    else:
        body["payload"]["extra"] = "private data"
    body["payload_sha256"] = digest(body["payload"])
    if change != "signature":
        bundle["records"][-1] = c.signed(setup[3], domain, body)
    with pytest.raises((ValueError, InvalidSignature)):
        c.replay(bundle, journal.binding, public_key(setup[3]))


def test_fixture_profile_cannot_open_native_store(setup):
    with pytest.raises(ValueError):
        BoundaryJournal(setup[2].journal.directory, setup[2].journal.binding, setup[3])
    assert setup[2].journal.state()["sequence"] == 0


def test_record_order_is_sequence_not_wall_time_admission(setup, monkeypatch):
    import gpu_platform_agent.boundary_journal as storage

    monkeypatch.setattr(storage.time, "time_ns", lambda: 100)
    run(setup)
    monkeypatch.setattr(storage.time, "time_ns", lambda: 50)
    run(setup, "start")
    assert setup[2].journal.state()["sequence"] == 4
    assert all(
        r["body"]["execution_enabled"] is False for r in setup[2].journal.bundle()["records"]
    )


@pytest.mark.parametrize("field", ["permission_current", "ownership_current", "source_current"])
def test_current_denial_after_known_create_still_prevents_start(setup, field):
    run(setup)
    setup[4][0] = replace(setup[4][0], **{field: False})
    before = setup[2].journal.bundle()
    with pytest.raises(guard.RuntimeGuardError):
        run(setup, "start")
    assert setup[2].journal.bundle() == before
    assert native_fixture.calls(setup[6]) == ["create"]


@pytest.mark.parametrize(
    "field,value", [("generation", 2), ("container_id", "f" * 64), ("allocation_sha256", "f" * 64)]
)
def test_changed_exact_target_cannot_acquire_same_retained_custody(setup, field, value):
    with pytest.raises(RuntimeDispatchError):
        with setup[2].lease(replace(setup[0], **{field: value}), "create"):
            pytest.fail("different target admitted")
    assert setup[2].journal.state()["sequence"] == 0


def test_wrong_key_or_custody_cannot_rebase_retained_journal(setup):
    setup[2].close()
    for key, custody in [(generate()[0], setup[1].custody_sha256), (setup[3], "f" * 64)]:
        with pytest.raises(ValueError):
            RuntimeDispatchAuthority(
                setup[2].journal.directory,
                setup[0],
                custody,
                key,
                current_reader=lambda target, operation: setup[4][0],
            )


def test_live_current_reader_exception_is_redacted_without_dispatch(setup):
    def fail(*args):
        raise OSError("private runtime currentness credential")

    setup[2].current_reader = fail
    with pytest.raises(guard.RuntimeGuardError, match="^RuntimeGuardProviderFailed$"):
        run(setup)
    assert setup[2].journal.state()["sequence"] == 0
