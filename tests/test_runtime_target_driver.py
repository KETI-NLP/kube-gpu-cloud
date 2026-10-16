"""Real signed S1 fixtures; cgroup/kernel/BPF proofs explicitly TEST only."""

import os
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import replace
from types import SimpleNamespace

import pytest
import test_runtime_gpu_allocation as fixtures
import test_runtime_gpu_slice as managed
from gpu_platform_agent import runtime_device_install
from gpu_platform_agent import runtime_target_driver as m
from gpu_platform_agent.boundary_journal import SignedDispatchJournal
from gpu_platform_agent.runtime_gpu_allocation import OriginalGPUAllocationIssuer
from gpu_platform_agent.runtime_gpu_deadline_kernel import (
    GPUDeadlineAnchorCustody,
    GPUDeadlineKernelCustody,
)
from gpu_platform_agent.runtime_rm_root_lifecycle_probe import (
    BUILD_ID,
    KERNEL,
    MODULE_SHA256,
    SRCVERSION,
)
from gpu_platform_agent.runtime_sandbox_kernel import CgroupIdentity
from gpu_platform_evidence import digest, runtime_dispatch
from gpu_platform_evidence import runtime_gpu_deadline_kernel as deadline_contract
from gpu_platform_evidence import runtime_target_driver as c
from gpu_platform_evidence.node_observation import public_key

target = fixtures.target
elf = fixtures.elf
native_setup = fixtures.native_setup
native_os = fixtures.native_os
head = fixtures.head
handler_setup = fixtures.handler_setup
gpu_setup = fixtures.gpu_setup
image_native = fixtures.image_native
inputs = managed.inputs
prepared = managed.prepared
setup = fixtures.setup


def rows(capture):
    return capture.authority.journal.state().get("gpu_driver_observations", [])


def original_end(capture, setup, monkeypatch, *, retired=False):
    """Existing real signed Close/outbox, positive kernel end explicitly TEST."""
    _, node, issuer, *_ = setup
    if not retired:
        node.device.install(deny=True)
    state = capture.authority.journal.state()
    original = capture.held.original
    proof = dict(
        boundary=deepcopy(state["gpu_allocation_open"]["boundary"]),
        deny_program=None if retired else state["operations"]["device-deny"]["program"],
        anchor_invocation=original.service_invocation,
        anchor_sha256=digest(original.record()),
        census_sha256=digest("TEST whole host end, not GPU return"),
        tasks_examined=2,
        fds_examined=0,
    )
    if retired:
        proof.update(
            original_anchor=original.record(),
            anchor_exit=dict(
                profile="original-pidfd-exit/v1",
                original_sha256=original.anchor.sha256,
                device=1,
                inode=2,
                mode=0o600,
                exited=True,
            ),
            member_end=dict(state="Retired", identity=original.cgroup.__dict__),
        )
    scans = []

    def inspect(_):
        scans.append(True)
        return deepcopy(proof)

    monkeypatch.setattr(
        issuer.custody, "inspect_retired_end" if retired else "inspect_end", inspect
    )
    return proof, scans


@pytest.fixture
def installed(setup, monkeypatch, tmp_path, request):
    prepared, node, issuer, owner, *_ = setup
    state = dict(fault=None, observations=0, closes=[], generation=0)
    group = node.handler.installer.plan.anchor_group
    held = object.__new__(GPUDeadlineAnchorCustody)
    # Original signed GPU anchor already exists in setup's source journal only
    # when the production kernel-identity profile is used. Explicit TEST anchor
    # record is populated below through the existing signed journal fixture.
    original_record = node.handler.authority.journal.state().get("deadline_anchor")
    if original_record is None:
        from gpu_platform_agent.runtime_cri_peer import ShimIdentity
        from gpu_platform_agent.runtime_gpu_deadline_kernel import GPUAnchorSnapshot

        # See setup's exact original anchor unit outcome, not an actual lookup.
        st = node.handler.authority.journal.state()
        ident = ShimIdentity.inspect_kernel(os.getpid())
        ident = replace(
            ident, uid=0, gid=0, parent_pid=1, cgroup=group, boot_id=owner.scope.boot_id
        )
        # Same explicit TEST group() port the production fixture provides.
        with runtime_device_install.opened(node.device.path, directory=True) as group_fd:
            dev, ino, uid, mode = node.device.kernel.group(group_fd)
        gp = CgroupIdentity(dev, ino, 0, 0, mode)
        original = GPUAnchorSnapshot(
            node.handler.installer.plan.sha256,
            node.handler.native.target.sha256,
            st["operations"]["deadline-anchor"]["invocations"]["anchor"],
            ident,
            gp,
        )
        # Build a NEW TEST signed journal from fixture unit outcomes, with the
        # kernel identity required from its FIRST dispatch. Do not retrofit or
        # overwrite the existing legacy fixture history (nor any pilot raw).
        authority = node.handler.authority
        old = authority.journal
        new = SignedDispatchJournal(
            tmp_path / "prospective-S1",
            old.binding,
            old.key,
            contract=runtime_dispatch,
            create=True,
            threadsafe=True,
        )
        for record in old.bundle()["records"]:
            body = runtime_dispatch.verify_signed(
                record,
                public_key(old.key),
                runtime_dispatch.JOURNAL,
            )
            payload = deepcopy(body["payload"])
            if body["kind"] == "Dispatch" and payload["operation"] in {
                "deadline-anchor",
                "deadline-timer",
            }:
                payload["kernel_identity_profile"] = deadline_contract.ANCHOR_PROFILE
            new.append(body["kind"], body["operation_id"], payload)
            if body["kind"] == "Observation" and payload["operation"] == "deadline-anchor":
                new.append(
                    "GPUDeadlineAnchor",
                    runtime_dispatch.anchor_record_id(new.binding, original.record()),
                    original.record(),
                )
            if body["kind"] == "Observation" and payload["operation"] == "deadline-timer":
                combined = original.with_timer(payload["invocations"]["timer"])
                new.append(
                    "GPUDeadlineKernel",
                    runtime_dispatch.kernel_record_id(new.binding, combined.record()),
                    combined.record(),
                )
        old.close()
        authority.journal = new
        authority.gpu_allocation_issuer = None
        issuer = OriginalGPUAllocationIssuer(node, issuer.custody)
        setup = (prepared, node, issuer, owner, *setup[4:])
        original = combined
        held = object.__new__(GPUDeadlineKernelCustody)
    else:
        from gpu_platform_agent.runtime_gpu_deadline_kernel import GPUAnchorSnapshot

        original = GPUAnchorSnapshot.from_record(original_record)
    held.original = original
    held.group = SimpleNamespace(
        group=group, original=original.cgroup, inspect=lambda: original.cgroup
    )
    held.inspect = lambda _: original
    held.close = lambda: None  # TEST handle has no borrowed OS descriptors.
    if type(held) is GPUDeadlineKernelCustody:
        node.handler.authority.gpu_deadline_kernel_custody = held
    else:
        node.handler.authority.gpu_deadline_anchor_custody = held
    monkeypatch.setattr(m, "_context", lambda boot, cb, **_: (cb, os.getpid(), os.getpid()))
    monkeypatch.setattr(
        m,
        "_compiled_profile",
        lambda _: dict(
            kernel=KERNEL,
            module_sha256=MODULE_SHA256,
            build_id=BUILD_ID,
            srcversion=SRCVERSION,
            object_bytes=624,
        ),
    )
    monkeypatch.setattr(m, "_loaded_profile", lambda cb: cb())
    monkeypatch.setattr(
        m,
        "Path",
        lambda _: SimpleNamespace(
            read_text=lambda: "bad" if state["fault"] == "UVM-version" else "580.178.04"
        ),
    )

    class Trace:
        def __init__(self, current, inode, level, *, rm, thread_bound=False, release=False):
            self.current, self.rm, self.closed = current, rm, False
            self.release = release
            self.baseline_coverage = [
                dict(
                    kind=k,
                    link_id=i + (1 if rm else 5),
                    program_id=i + (101 if rm else 105),
                    program_tag="a" * 16,
                    kernel_probe_missed=0,
                    BPF_recursion_missed=0,
                )
                for i, k in enumerate(
                    (
                        "destroy-return",
                        "destroy-entry",
                        "deferred-return",
                        "deferred-entry",
                        "create-return",
                        "create-entry",
                    )
                    if release
                    else ("destroy-return", "destroy-entry", "create-return", "create-entry")
                )
            ]

        def __enter__(self):
            if state["fault"] == "start" and not self.rm:
                raise OSError("TEST setup failed")
            self.current()
            return self

        def state(self):
            self.current()
            state["observations"] += 1
            n = state["generation"]
            if state["fault"] == "changing":
                n += state["observations"]
            result = dict(
                created_entries=n,
                created_returns=n,
                destroy_entries=n,
                destroy_returns=n,
                errors=int(state["fault"] == "counter"),
            )
            if self.release:
                result.update(
                    deferred_entries=0,
                    deferred_returns=0,
                    retired_objects=n,
                )
            return result

        def coverage(self):
            if state["fault"] == "coverage":
                raise ValueError("TEST missing callback")
            return self.baseline_coverage

        def close(self):
            if not self.closed:
                self.closed = True
                state["closes"].append(self.rm)
                if state["fault"] == "close":
                    raise OSError("TEST uncertain close")

    monkeypatch.setattr(m, "TargetTrace", Trace)
    from gpu_platform_agent import runtime_target_driver_actor as actor

    monkeypatch.setattr(actor, "_context", m._context)
    monkeypatch.setattr(actor, "_compiled_profile", m._compiled_profile)
    monkeypatch.setattr(actor, "_loaded_profile", m._loaded_profile)
    monkeypatch.setattr(actor, "Path", m.Path)
    monkeypatch.setattr(actor, "TargetTrace", Trace)

    def release_trace(current, inode, level, **kwargs):
        return Trace(current, inode, level, rm=False, release=True, **kwargs)

    monkeypatch.setattr(actor, "TargetUVMReleaseTrace", release_trace)
    from gpu_platform_agent import runtime_uvm_release_trace as uvm_release

    monkeypatch.setattr(uvm_release, "TargetUVMReleaseTrace", release_trace)
    from gpu_platform_agent import runtime_rm_retirement_trace as generations
    from gpu_platform_evidence import runtime_rm_generation as generation_contract

    class Generations:
        def __init__(self, current, inode, level, *, thread_bound=False):
            self._TEST_current, self.group_id, self.level = current, inode, level
            self.closed = False
            self.tid = __import__("threading").get_native_id()
            self.baseline_coverage = [
                dict(
                    kind=k,
                    link_id=1001 + i,
                    program_id=1101 + i,
                    program_tag="b" * 16,
                    kernel_probe_missed=0,
                    BPF_recursion_missed=0,
                )
                for i, k in enumerate(
                    ("destroy-return", "destroy-entry", "create-return", "create-entry") * 2
                )
            ]

        def __enter__(self):
            self._TEST_current()
            self.os_blocks = object.__new__(generations._RetirementOS)
            self.locks = object.__new__(generations._RetirementRW)
            for i, tr in enumerate((self.os_blocks, self.locks)):
                tr.group_id, tr.level, tr.closed = self.group_id, self.level, False
                tr.current = self._TEST_current
                tr.baseline_coverage = self.baseline_coverage[i * 4 : (i + 1) * 4]
                tr._fresh = tr.current
            return self

        def state(self):
            self.os_blocks.current()
            assert __import__("threading").get_native_id() == self.tid and not self.closed
            n = state["generation"]
            value = dict(
                profile=generation_contract.PROFILE,
                OS=dict(
                    created_entries=n,
                    created_returns=n,
                    destroy_entries=n,
                    destroy_returns=n,
                    errors=0,
                ),
                RW=dict(
                    created_entries=n,
                    created_returns=n,
                    destroy_entries=n,
                    destroy_returns=n,
                    errors=0,
                ),
                generations=n,
                retained_address_rows=n,
                retained_prior_generations=0,
                positive_ordinary_free_returns=0,
                positive_RW_free_returns=n,
                pending_generations=0,
                metadata_history_verified=True,
                whole_GPU_or_fence_or_accounting_or_execution_authority=False,
            )
            if state["fault"] == "gen-pending" and n:
                for key in ("OS", "RW"):
                    value[key]["destroy_returns"] -= 1
                value["positive_RW_free_returns"] -= 1
                value["pending_generations"] += 1
            generation_contract.validate(value)
            return value

        def coverage(self):
            self.os_blocks.current()
            return self.baseline_coverage

        def close(self):
            assert __import__("threading").get_native_id() == self.tid
            if not self.closed:
                self.closed = True
                state["closes"].append("generations")
                for tr in (getattr(self, "os_blocks", None), getattr(self, "locks", None)):
                    if tr is not None:
                        tr.closed = True

    monkeypatch.setattr(generations, "RMRetirementTrace", Generations)
    mode = getattr(request, "param", False)
    if type(mode) is tuple:
        threaded, profile = mode
    else:
        profile = mode if type(mode) is str and mode in c.PROFILES else c.PROFILE
        threaded = True if profile in {c.V2, c.V3, c.V4, c.V5, c.V6} else mode
    capture = m.OriginalTargetDriverLifecycle(
        node,
        threaded=threaded,
        profile=profile,
    )
    try:
        yield capture, setup, state
    finally:
        capture.close()


def test_original_capture_before_grant_real_signed_S1_idempotency_and_history(installed):
    capture, setup, state = installed
    _, node, issuer, owner, *_ = setup
    assert not rows(capture)
    issuer.allocate()
    state["generation"] = 3
    value = capture.retain()
    assert capture.retain() == value and rows(capture) == [value]
    assert all(value[k] is False for k in c.FALSE.split()) and owner.gpu_claims
    state["generation"] = 4
    capture.retain(close=True)
    assert capture.closed and state["closes"] == [False, True]
    before = state["observations"]
    assert len(capture.retained()) == 2 and state["observations"] == before
    with pytest.raises(ValueError):
        capture.retain()
    with pytest.raises(ValueError):
        m.OriginalTargetDriverLifecycle(node)


@pytest.mark.parametrize(
    "fault",
    ["counter", "coverage", "changing", "permission", "mapping", "capture", "slot", "UVM-version"],
)
def test_current_failure_no_observation_and_cleanup_keeps_original_claim(installed, fault):
    capture, setup, state = installed
    _, _, issuer, owner, *_ = setup
    issuer.allocate()
    claims = dict(owner.gpu_claims)
    if fault in {"counter", "coverage", "changing", "UVM-version"}:
        state["fault"] = fault
    elif fault == "permission":
        before = capture.authority.current_reader
        capture.authority.current_reader = lambda *a: replace(before(*a), permission_current=False)
    elif fault == "mapping":
        capture.mapping_raw = b"changed"
    elif fault == "capture":
        capture.capture = b"changed"
    else:
        issuer.driver_lifecycle = None
    with pytest.raises(ValueError):
        capture.retain()
    assert not rows(capture) and capture.closed and owner.gpu_claims == claims


@pytest.mark.parametrize("committed", [False, True])
def test_lost_append_response_is_retained_history_not_resampling_or_rearm(
    installed, monkeypatch, committed
):
    capture, setup, state = installed
    setup[2].allocate()
    journal = capture.authority.journal
    append = journal.append

    def lost(*args):
        if committed:
            append(*args)
        raise OSError("TEST response lost")

    monkeypatch.setattr(journal, "append", lost)
    with pytest.raises(OSError):
        capture.retain()
    count = state["observations"]
    assert len(capture.retained()) == int(committed) and state["observations"] == count
    assert capture.closed and setup[3].gpu_claims


@pytest.mark.parametrize(
    "fault",
    [
        "capture",
        "regression",
        "authority",
        "bool-count",
        "limit",
        "miss",
        "late-start",
        "wrong-head",
        "group",
        "new-fields",
    ],
)
def test_signed_payload_laundering_monotonicity_and_late_capture_refused(installed, fault):
    capture, setup, state = installed
    setup[2].allocate()
    state["generation"] = 2
    value = capture.retain()
    candidate = deepcopy(value)
    if fault == "capture":
        candidate["capture"]["mapping_sha256"] = "f" * 64
    elif fault == "regression":
        candidate["UVM"]["created_entries"] = 1
    elif fault == "authority":
        candidate["physical_release_verified"] = True
    elif fault == "bool-count":
        candidate["UVM"]["errors"] = False
    elif fault == "limit":
        candidate["UVM"]["created_entries"] = 1025
    elif fault == "miss":
        candidate["capture"]["UVM_coverage"][0]["kernel_probe_missed"] = 1
    elif fault == "late-start":
        candidate["capture"]["start_sequence"] = capture.authority.journal.state()["sequence"]
    elif fault == "wrong-head":
        candidate["capture"]["start_head"] = "f" * 64
    elif fault == "group":
        candidate["capture"]["cgroup"]["inode"] += 1
    else:
        candidate["claimed_all_resources"] = True
    candidate["capture_sha256"] = digest(candidate["capture"])
    before = capture.authority.journal.bundle()
    with pytest.raises(ValueError):
        capture.authority.journal.append(
            "GPUDriverObservation",
            c.record_id(capture.authority.journal.binding, candidate),
            candidate,
        )
    assert capture.authority.journal.bundle() == before


def test_metadata_issuer_slot_loss_cannot_rearm_same_original_capture(installed):
    capture, setup, state = installed
    capture.close()
    setup[2].driver_lifecycle = None
    before = len(state["closes"])
    with pytest.raises(ValueError):
        m.OriginalTargetDriverLifecycle(setup[1])
    assert setup[3].gpu_driver_captures[capture.target.sha256] is capture
    assert len(state["closes"]) == before and not setup[3].gpu_claims


def test_foreign_worker_cannot_sample_or_close_original_maps(installed):
    capture, setup, state = installed
    setup[2].allocate()
    capture.retain()
    count = state["observations"]

    def denied(_):
        with pytest.raises(ValueError):
            capture.retain()
        with pytest.raises(ValueError):
            capture.close()

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(denied, range(16)))
    assert state["observations"] == count and not capture.closed and setup[3].gpu_claims


def test_close_uncertainty_attempts_both_cleanup_and_preserves_logical_end(installed):
    capture, setup, state = installed
    setup[2].allocate()
    state["fault"] = "close"
    with pytest.raises(ValueError):
        capture.retain(close=True)
    assert capture.closed and state["closes"] == [False, True]
    assert capture.retained()[0]["capture_closed"] is True and setup[3].gpu_claims


def test_no_new_generation_or_observation_after_logical_end(installed):
    capture, setup, state = installed
    setup[2].allocate()
    value = capture.retain(close=True)
    candidate = deepcopy(value)
    candidate["capture_closed"] = False
    before = capture.authority.journal.bundle()
    with pytest.raises(ValueError):
        capture.authority.journal.append(
            "GPUDriverObservation",
            c.record_id(capture.authority.journal.binding, candidate),
            candidate,
        )
    assert capture.authority.journal.bundle() == before


@pytest.mark.parametrize("installed", [True, c.V2], indirect=True)
def test_official_threaded_capture_metadata_restart_uses_same_actor_and_signed_S1(installed):
    capture, setup, state = installed
    setup[2].allocate()
    actor, ports = capture.actor, tuple(capture.traces)
    state["generation"] = 3
    for _ in range(2):
        with ThreadPoolExecutor(max_workers=4) as pool:
            values = list(pool.map(lambda _: capture.retain(), range(4)))
        assert values == [values[0]] * 4
        assert capture.actor is actor and tuple(capture.traces) == ports and actor.thread.is_alive()
        assert len(rows(capture)) == 1 and setup[3].gpu_claims
    with ThreadPoolExecutor(max_workers=1) as pool:
        value = pool.submit(capture.retain, close=True).result()
    assert value["capture_closed"] and capture.closed and not actor.thread.is_alive()
    assert len(capture.retained()) == 2 and state["closes"] == [False, True]


@pytest.mark.parametrize("installed", [True, c.V2], indirect=True)
@pytest.mark.parametrize("committed", [False, True])
def test_threaded_lost_journal_response_keeps_raw_claim_and_dead_actor(
    installed, monkeypatch, committed
):
    capture, setup, state = installed
    setup[2].allocate()
    append = capture.authority.journal.append

    def lost(*args):
        if committed:
            append(*args)
        raise OSError("TEST response lost")

    monkeypatch.setattr(capture.authority.journal, "append", lost)
    with ThreadPoolExecutor(max_workers=1) as pool, pytest.raises(OSError):
        pool.submit(capture.retain).result()
    before = state["observations"]
    assert len(capture.retained()) == int(committed) and state["observations"] == before
    assert not capture.actor.thread.is_alive() and setup[3].gpu_claims
    with pytest.raises(ValueError):
        m.OriginalTargetDriverLifecycle(setup[1], threaded=True)


@pytest.mark.parametrize("installed", [True, c.V2], indirect=True)
def test_existing_controller_observe_and_close_preserve_same_capture_and_end(
    installed, monkeypatch
):
    capture, setup, state = installed
    _, node, issuer, owner, *_ = setup
    issuer.allocate()
    monkeypatch.setattr(issuer, "observe", lambda: {})  # TEST relay only, not physical authority.
    original_end(capture, setup, monkeypatch)

    def dispatch(op):
        return node.dispatch(
            dict(operation=op, target_sha256=node.target_sha256, custody_sha256=node.custody_sha256)
        )

    assert dispatch("allocation-observe")["native_invoked"] is False
    assert len(rows(capture)) == 1 and capture.actor.thread.is_alive()
    dispatch("allocation-close")
    before = capture.authority.journal.bundle()
    dispatch("allocation-close")
    assert capture.authority.journal.bundle() == before
    assert capture.retained()[-1]["capture_closed"] and not capture.actor.thread.is_alive()
    with pytest.raises(ValueError):
        dispatch("allocation-observe")
    assert owner.gpu_claims


@pytest.mark.parametrize("installed", [True, c.V2], indirect=True)
def test_controller_cannot_silently_drop_retained_capture_after_metadata_slot_loss(installed):
    capture, setup, _ = installed
    _, node, issuer, owner, *_ = setup
    issuer.allocate()
    issuer.driver_lifecycle = None
    with pytest.raises(ValueError):
        node.dispatch(
            dict(
                operation="allocation-observe",
                target_sha256=node.target_sha256,
                custody_sha256=node.custody_sha256,
            )
        )
    assert not rows(capture) and owner.gpu_claims and capture.actor.thread.is_alive()


@pytest.mark.parametrize("installed", [c.V2], indirect=True)
@pytest.mark.parametrize("fault", ["bool", "too-many", "regression", "profile", "miss", "extra"])
def test_v2_signed_deferred_record_closed_shape_monotonicity_and_no_upgrade(installed, fault):
    capture, setup, state = installed
    setup[2].allocate()
    state["generation"] = 3
    value = capture.retain()
    assert value["profile"] == c.V2 and value["UVM_release"]["retired_objects"] == 3
    assert len(value["capture"]["UVM_coverage"]) == 6
    candidate = deepcopy(value)
    if fault == "bool":
        candidate["UVM_release"]["deferred_entries"] = False
    elif fault == "too-many":
        candidate["UVM_release"]["retired_objects"] = 4
    elif fault == "regression":
        candidate["UVM_release"]["retired_objects"] = 2
    elif fault == "profile":
        candidate["profile"] = c.PROFILE
        del candidate["UVM_release"]
        candidate["capture"]["UVM_coverage"] = [
            r for r in candidate["capture"]["UVM_coverage"] if not r["kind"].startswith("deferred")
        ]
    elif fault == "miss":
        candidate["capture"]["UVM_coverage"][2]["kernel_probe_missed"] = 1
    else:
        candidate["UVM_release"]["FD_close_proves_release"] = True
    candidate["capture_sha256"] = digest(candidate["capture"])
    before = capture.authority.journal.bundle()
    with pytest.raises(ValueError):
        capture.authority.journal.append(
            "GPUDriverObservation",
            c.record_id(capture.authority.journal.binding, candidate),
            candidate,
        )
    assert capture.authority.journal.bundle() == before and setup[3].gpu_claims


@pytest.mark.parametrize("installed", [c.V2], indirect=True)
def test_v2_logical_end_with_pending_objects_is_not_physical_authority(installed):
    capture, setup, _ = installed
    setup[2].allocate()
    value = capture.retain()
    candidate = deepcopy(value)
    candidate["UVM"].update(created_entries=2, created_returns=2)
    candidate["UVM_release"]["deferred_entries"] = 1
    candidate["capture_closed"] = True
    capture.authority.journal.append(
        "GPUDriverObservation", c.record_id(capture.authority.journal.binding, candidate), candidate
    )
    assert rows(capture)[-1] == candidate and all(candidate[k] is False for k in c.FALSE.split())
    assert setup[3].gpu_claims
    with pytest.raises(ValueError):
        capture.retain()


@pytest.mark.parametrize("installed", [False, True, c.V2], indirect=True)
def test_durable_terminal_blocks_old_idempotent_value_before_sampling(installed):
    capture, setup, state = installed
    setup[2].allocate()
    value = capture.retain()
    terminal = deepcopy(value)
    terminal["capture_closed"] = True
    journal = capture.authority.journal
    journal.append("GPUDriverObservation", c.record_id(journal.binding, terminal), terminal)
    before, raw = state["observations"], journal.bundle()
    with pytest.raises(ValueError):
        capture.retain()
    assert state["observations"] == before and journal.bundle() == raw
    assert capture.closed and capture.failed and setup[3].gpu_claims
    assert capture.retained() == [value, terminal]


@pytest.mark.parametrize("installed", [c.V2], indirect=True)
def test_v2_profile_drift_cannot_select_another_capture_or_history(installed):
    capture, setup, _ = installed
    setup[2].allocate()
    capture.retain()
    capture.profile = c.PROFILE
    with pytest.raises(ValueError):
        capture.retained()
    with pytest.raises(ValueError):
        capture.retain()
    assert setup[3].gpu_claims and not capture.actor.thread.is_alive()
