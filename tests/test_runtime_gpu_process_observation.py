"""Original process/capture integration. GPU/kernel/OS/current are TEST fixtures."""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import replace
from pathlib import Path

import pytest
import test_runtime_target_driver as original
from gpu_platform_agent import runtime_sandbox_process as process
from gpu_platform_agent.runtime_permission_reader import CentralRuntimePermissions
from gpu_platform_evidence import digest
from gpu_platform_evidence import runtime_dispatch as dispatch
from gpu_platform_evidence import runtime_gpu_process_observation as binding_contract
from gpu_platform_evidence.node_observation import public_key
from runtime_sandbox_process_fixture import configure_process

target = original.target
elf = original.elf
native_setup = original.native_setup
native_os = original.native_os
head = original.head
handler_setup = original.handler_setup
gpu_setup = original.gpu_setup
image_native = original.image_native
inputs = original.inputs
prepared = original.prepared
setup = original.setup
installed = original.installed


@pytest.fixture
def linked(installed, monkeypatch):
    capture, fixture, control = installed
    _, node, issuer, *_ = fixture
    native = node.handler.native
    s = dict(
        target=native.target, adapter=native, root=Path(native.root), bundle=Path(native.bundle)
    )
    port = configure_process(s, monkeypatch)
    group = capture.group_pin
    port["group"] = process.CgroupIdentity(group.device, group.inode + 1, 0, 0, 0o40755)
    authority = node.handler.authority
    central = authority.current_reader
    assert type(central) is CentralRuntimePermissions
    # Explicit TEST composition before any allocation/device/native effects,
    # in the same order as the actual installed GPU factory.
    authority.current_reader = central.original_reader
    reader = process.OriginalNativeCurrentReader(authority, native, clock=node.handler.clock)
    CentralRuntimePermissions(
        authority, native.target, central.remote, central.peer_sha256, program=central.program
    )
    issuer.allocate()
    # Existing synthetic remote acknowledges the exact original Open, not a
    # fabricated replacement snapshot or direct SQL. OS/fence positives below
    # are explicit TEST ports; this is not installed/pilot admission proof.
    planned = fixture[0]
    planned[2].flush(planned[3])
    current = planned[7][3]
    current[0] = replace(current[0], independent_deadline_current=True, launch_fenced=False)
    return dict(
        capture=capture, fixture=fixture, control=control, node=node, reader=reader, port=port
    )


def invoke(s, operation):
    # This fixture supplies synthetic OS/current ports, not the full installed
    # systemd kernel custody. Exercise the same fixed native callback/journal;
    # actual installed handler admission remains covered independently.
    handler = s["node"].handler
    return handler.native.invoke(operation, clock=handler.clock)


@pytest.mark.parametrize("installed", [False, True], indirect=True)
def test_original_create_binds_existing_capture_before_receipt_and_new_start(linked):
    s = linked
    capture, authority = s["capture"], s["node"].handler.authority
    prior = capture.retain()
    assert "process_binding_sha256" not in prior
    assert invoke(s, "create")["native_invoked"]
    state = authority.journal.state()
    bound = state["gpu_driver_process"]
    assert bound["process_sha256"] == digest(state["gpu_process"])
    assert bound["capture_start_sha256"] == digest(state["gpu_driver_capture_start"])
    assert bound["capture_ready_sha256"] == digest(state["gpu_driver_capture_ready"])
    bodies = [r["body"] for r in authority.journal.bundle()["records"]]
    kinds = [r["kind"] for r in bodies]
    assert kinds.index("GPUProcess") < kinds.index("GPUDriverProcess")
    assert next(
        i
        for i, r in enumerate(bodies)
        if r["kind"] == "Receipt" and r["payload"]["operation"] == "create"
    ) > kinds.index("GPUDriverProcess")
    assert state["operations"]["create"]["process_observation_required"]
    assert invoke(s, "start")["native_invoked"]
    after = capture.retain()
    assert after["process_binding_sha256"] == digest(bound)
    assert state["gpu_driver_observations"][0] == prior
    assert "process_binding_sha256" not in prior
    assert all(
        v is False
        for k, v in bound.items()
        if k
        in (
            "process_birth_verified",
            "physical_authority",
            "accounting_eligible",
            "complete_FD_VMA_history",
        )
    )


@pytest.mark.parametrize("committed", [False, True, "omitted"])
def test_binding_publication_loss_keeps_unknown_no_reexecution_and_owned_cleanup(
    linked, monkeypatch, committed
):
    s = linked
    authority = s["node"].handler.authority
    append = authority.journal.append

    def lost(kind, *args):
        if kind == binding_contract.KIND:
            if committed == "omitted":
                return None
            if committed:
                append(kind, *args)
            raise OSError("TEST binding publication reply lost")
        return append(kind, *args)

    with monkeypatch.context() as patch:
        patch.setattr(authority.journal, "append", lost)
        with pytest.raises(ValueError):
            invoke(s, "create")
    state = authority.journal.state()
    assert state["operations"]["create"]["exit_code"] is None
    assert ("gpu_driver_process" in state) is (committed is True)
    before = authority.journal.bundle()
    for op in ("create", "start"):
        with pytest.raises(ValueError):
            invoke(s, op)
        assert authority.journal.bundle() == before
    s["port"]["live"] = False
    assert invoke(s, "kill")["native_invoked"]
    kinds = [r["body"]["kind"] for r in authority.journal.bundle()["records"]]
    assert kinds.count("GPUProcess") == 1 and kinds.count(binding_contract.KIND) == int(
        committed is True
    )
    assert (
        Path(s["node"].handler.native.root, "calls").read_text().splitlines().count("create") == 1
    )
    assert not authority.journal.state()["release_verified"]


def test_new_start_rechecks_original_capture_and_process_without_coupling_owned_cleanup(linked):
    s = linked
    capture = s["capture"]
    authority = s["node"].handler.authority
    assert invoke(s, "create")["native_invoked"]
    before = authority.journal.bundle()
    original_pin = capture.process_binding_pin
    original_process = s["port"]["process"]
    for fault in ("coverage", "UVM-version", "pin", "slot", "pid-reuse", "exit"):
        if fault in {"coverage", "UVM-version"}:
            s["control"]["fault"] = fault
        elif fault == "pin":
            capture.process_binding_pin = b"TEST replaced pin"
        elif fault == "slot":
            capture.issuer.driver_lifecycle = None
        elif fault == "pid-reuse":
            s["port"]["process"] = replace(original_process, start_ticks=322)
        else:
            s["port"]["live"] = False
        with pytest.raises(ValueError):
            invoke(s, "start")
        assert authority.journal.bundle() == before
        s["control"]["fault"] = None
        capture.process_binding_pin = original_pin
        capture.issuer.driver_lifecycle = capture
        s["port"]["process"] = original_process
        s["port"]["live"] = True
    capture.close()
    with pytest.raises(ValueError):
        invoke(s, "start")
    assert authority.journal.bundle() == before
    s["port"]["live"] = False
    assert invoke(s, "delete")["native_invoked"]
    assert not authority.journal.state()["release_verified"]


def replay_variant(s, change):
    """Re-sign only a LOCAL TEST copy; original history is never overwritten."""
    journal = s["node"].handler.authority.journal
    bodies = [deepcopy(r["body"]) for r in journal.bundle()["records"]]
    bodies = change(bodies)
    previous = "0" * 64
    records = []
    for number, body in enumerate(bodies, 1):
        body.update(sequence=number, previous_hash=previous, payload_sha256=digest(body["payload"]))
        if body["kind"] == binding_contract.KIND:
            body["operation_id"] = binding_contract.record_id(journal.binding, body["payload"])
        record = dispatch.signed(journal.key, dispatch.JOURNAL, body)
        records.append(record)
        previous = digest(record)
    return dispatch.replay(
        dispatch.envelope(journal.binding, journal.key, records),
        journal.binding,
        public_key(journal.key),
    )


def test_exact_signed_references_order_flags_and_legacy_raw_no_backfill(linked):
    s = linked
    invoke(s, "create")
    journal = s["node"].handler.authority.journal
    before = journal.bundle()
    for field in (
        "capture_start_sha256",
        "capture_ready_sha256",
        "process_sha256",
        "physical_authority",
        "extra",
    ):

        def change(bodies, field=field):
            payload = next(b["payload"] for b in bodies if b["kind"] == binding_contract.KIND)
            payload[field] = True if field == "physical_authority" else "f" * 64
            return bodies

        with pytest.raises(ValueError):
            replay_variant(s, change)

    def missing_process(bodies):
        return [b for b in bodies if b["kind"] != "GPUProcess"]

    with pytest.raises(ValueError):
        replay_variant(s, missing_process)

    def late(bodies):
        bound = next(b for b in bodies if b["kind"] == binding_contract.KIND)
        return [b for b in bodies if b is not bound] + [bound]

    with pytest.raises(ValueError):
        replay_variant(s, late)

    def missing_declaration(bodies):
        next(
            b["payload"]
            for b in bodies
            if b["kind"] == "Dispatch" and b["payload"]["operation"] == "create"
        ).pop("process_observation_profile")
        return bodies

    with pytest.raises(ValueError):
        replay_variant(s, missing_declaration)

    def legacy(bodies):
        return missing_declaration([b for b in bodies if b["kind"] != binding_contract.KIND])

    old = replay_variant(s, legacy)
    assert old["operations"]["create"]["exit_code"] == 0 and "gpu_driver_process" not in old
    assert journal.bundle() == before
    with pytest.raises(ValueError):
        s["capture"].bind_process(s["reader"])
    assert journal.bundle() == before


def test_observation_cannot_reference_future_binding_or_drop_or_replace_original_reference(linked):
    s = linked
    invoke(s, "create")
    capture = s["capture"]
    value = capture.retain()
    journal = s["node"].handler.authority.journal
    before = journal.bundle()
    for mode in ("drop", "wrong"):
        candidate = deepcopy(value)
        if mode == "drop":
            candidate.pop("process_binding_sha256")
        else:
            candidate["process_binding_sha256"] = "f" * 64
        with pytest.raises(ValueError):
            journal.append(
                "GPUDriverObservation", original.c.record_id(journal.binding, candidate), candidate
            )
        assert journal.bundle() == before

    def future(bodies):
        index = next(i for i, b in enumerate(bodies) if b["kind"] == binding_contract.KIND)
        observation = deepcopy(bodies[-1])
        assert observation["kind"] == "GPUDriverObservation"
        return bodies[:index] + [observation]

    with pytest.raises(ValueError):
        replay_variant(s, future)
    assert journal.bundle() == before


def test_competing_create_keeps_one_process_one_binding_one_native_effect(linked):
    s = linked
    with ThreadPoolExecutor(max_workers=8) as pool:
        values = list(pool.map(lambda _: invoke(s, "create"), range(32)))
    assert sum(v["native_invoked"] for v in values) == 1
    journal = s["node"].handler.authority.journal
    kinds = [r["body"]["kind"] for r in journal.bundle()["records"]]
    assert kinds.count("GPUProcess") == kinds.count(binding_contract.KIND) == 1
    assert (
        Path(s["node"].handler.native.root, "calls").read_text().splitlines().count("create") == 1
    )


def test_non_original_callback_does_not_consume_binding_or_create_new_process(linked):
    s = linked
    capture = s["capture"]
    journal = s["node"].handler.authority.journal
    before = journal.bundle()
    with pytest.raises(ValueError):
        capture.bind_process(s["reader"])
    assert not capture.process_binding_attempted and capture.process_binding_pin is None
    assert journal.bundle() == before
    assert invoke(s, "create")["native_invoked"]
    assert journal.state()["gpu_driver_process"]["process_sha256"] == digest(
        journal.state()["gpu_process"]
    )
