"""Real original creator pidfds/journal/outbox; GPU/root/BPF are explicit TEST doubles.

No actual device allocation, root attachment, OCI seccomp installation, fence,
physical return or central accounting acceptance is asserted by these tests.
"""

import os
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import replace
from datetime import timedelta
from pathlib import Path

import pytest
import test_runtime_allocation_intent as fixtures
from gpu_platform_agent import runtime_device_install as device_install
from gpu_platform_agent import runtime_gpu_allocation as issuer_mod
from gpu_platform_agent import runtime_gpu_node
from gpu_platform_agent import runtime_provision as provision
from gpu_platform_agent.cgroup_devices import BpfDeviceKernel, ProgramPin
from gpu_platform_agent.runtime_allocation_publish import RuntimeAllocationPublisher
from gpu_platform_agent.runtime_gpu_kernel_custody import OriginalGPUKernelCustody
from gpu_platform_agent.runtime_handler import RuntimeHandlerError
from gpu_platform_evidence import digest
from gpu_platform_evidence import runtime_gpu_allocation as contract
from test_runtime_creator_lease import member_for, original
from test_runtime_image_native import target as image_target

elf = fixtures.elf
native_setup = fixtures.native_setup
native_os = fixtures.native_os
head = fixtures.head
handler_setup = fixtures.handler_setup
gpu_setup = fixtures.gpu_setup
image_native = fixtures.image_native
inputs = fixtures.inputs
prepared = fixtures.prepared


@pytest.fixture
def target(tmp_path):
    # Full binding/OCI/native permissions remain fixtures; only boot identity
    # matches local original pidfds so creator lock/identity checks are real.
    return replace(
        image_target.__wrapped__(tmp_path),
        boot_id=Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
    )


@pytest.fixture
def setup(prepared, monkeypatch):
    bundle, factory, *rest = prepared
    with original(member_for(bundle.target)) as (owner, _, _):
        lease = owner.application(bundle.target)
        factory["creation_lease"] = lease
        node, receipt = provision.create_node(bundle, **factory)
        try:
            node.handler.installer.run = prepared[7][2].installer.run
            node.handler.install_deadline("anchor")
            node.handler.install_deadline("timer")
            kernel, calls, programs = BpfDeviceKernel(), [], {}

            def group(fd):
                s = os.fstat(fd)
                return s.st_dev, s.st_ino, 0, s.st_mode

            @contextmanager
            def loaded(policy):
                pin = ProgramPin(101 + len(calls), "a" * 16, 10 + len(calls), 0, 136)
                programs[pin.program_id] = pin
                calls.append(("load", policy.sha256))
                yield pin.program_id, pin

            def attach(fd, program_fd, *, before_effect):
                before_effect()
                calls.append(("attach", program_fd))
                return programs[program_fd]

            def current(fd, pin):
                assert programs.get(pin.program_id) == pin
                return pin

            monkeypatch.setattr(kernel, "group", group)
            monkeypatch.setattr(kernel, "loaded", loaded)
            monkeypatch.setattr(kernel, "attach", attach)
            monkeypatch.setattr(kernel, "current", current)
            monkeypatch.setattr(issuer_mod, "opened", device_install.opened)
            node.device.kernel = kernel
            # Exact typed object but EXPLICIT synthetic privileged boundary.
            # Its constructor/root/proc/driver proof is tested separately.
            custody = object.__new__(OriginalGPUKernelCustody)
            custody.lease = lease
            boundary = {
                "policy_sha256": "b" * 64,
                "root": {"device": 1, "inode": 1, "owner": 0, "mode": 0o40755},
                "parent": {"device": 1, "inode": 2, "owner": 0, "mode": 0o40755},
                "program": {
                    "program_id": 999,
                    "tag": "b" * 16,
                    "load_time_ns": 1,
                    "owner": 0,
                    "translated_bytes": 168,
                },
                "creator_sha256": owner.creator_identity.sha256,
                "namespace_inode": 1,
            }
            custody.inspect = lambda *_args, **_kwargs: deepcopy(boundary)
            custody._original = lambda: None
            issuer = issuer_mod.OriginalGPUAllocationIssuer(node, custody)
            yield prepared, node, issuer, owner, lease, calls, programs, boundary, receipt
        finally:
            node.handler.authority.close()


def test_original_grant_open_raw_and_current_bit_only(setup):
    prepared, node, issuer, owner, _, calls, _, _, _ = setup
    authority = node.handler.authority
    with authority.lease(issuer.target, "state") as lease:
        assert not lease.current().allocation_current
    result = issuer.allocate()
    state = authority.journal.state()
    opened = state["gpu_allocation_open"]
    assert state["gpu_allocation_attempt"]["creator_sha256"] == owner.creator_identity.sha256
    assert opened["snapshot"]["allocation"]["started_at"] == prepared[5][0].isoformat()
    assert opened["snapshot"]["allocation"]["ended_at"] is None
    assert result["journaled"] == result["retained"] == 1
    assert len(calls) == 2 and not result["physical_release_verified"]
    with authority.lease(issuer.target, "state") as lease:
        current = lease.current()
        assert current.allocation_current
        assert not current.source_current and not current.independent_deadline_current
        assert current.launch_fenced
    node.flush_allocation()
    with pytest.raises(RuntimeHandlerError):
        node.handler.invoke("create")
    assert "create" not in authority.journal.state()["operations"]
    assert issuer.allocate()["retained"] == 1 and len(calls) == 2


def test_32_competitors_do_not_repeat_grant_or_open(setup):
    _, node, issuer, _, _, calls, *_ = setup
    with ThreadPoolExecutor(max_workers=16) as pool:
        results = list(pool.map(lambda _: issuer.allocate(), range(32)))
    assert all(r["retained"] == 1 for r in results) and len(calls) == 2
    kinds = [r["body"]["kind"] for r in node.handler.authority.journal.bundle()["records"]]
    assert kinds.count("GPUAllocationAttempt") == kinds.count("GPUAllocationOpen") == 1
    assert kinds.count("AllocationSnapshot") == 1


@pytest.mark.parametrize(
    "lost",
    [
        "GPUAllocationAttempt",
        "DeviceProgram",
        "Receipt",
        "GPUAllocationOpen",
        "AllocationSnapshot",
        "outbox",
    ],
)
@pytest.mark.parametrize("committed", [False, True])
def test_loss_never_regrants_and_retained_open_recovers_without_current(setup, lost, committed):
    prepared, node, issuer, owner, lease, calls, *_ = setup
    journal, box = node.handler.authority.journal, prepared[2]
    append, box_append = journal.append, box.append
    fired = [False]

    def fail(kind, *args):
        if kind == lost and not fired[0]:
            fired[0] = True
            if committed:
                append(kind, *args)
            raise OSError("TEST private credential")
        return append(kind, *args)

    def fail_box(*args):
        fired[0] = True
        if committed:
            box_append(*args)
        raise OSError("TEST private credential")

    journal.append = fail
    if lost == "outbox":
        box.append = fail_box
    with pytest.raises(issuer_mod.GPUAllocationError, match="^RuntimeGPUAllocationRejected$"):
        issuer.allocate()
    journal.append, box.append = append, box_append
    assert fired[0] and issuer.attempted and owner.gpu_claims and lease._lost
    effects = len(calls)
    with pytest.raises(issuer_mod.GPUAllocationError):
        issuer.allocate()
    assert len(calls) == effects
    state = journal.state()
    if state.get("gpu_allocation_open") is not None:
        original = deepcopy(state["gpu_allocation_open"]["snapshot"])
        prepared[5][0] = issuer.target.binding.deadline + timedelta(seconds=60)
        prepared[7][3][0] = replace(
            prepared[7][3][0], permission_current=False, ownership_current=False
        )
        recovered = RuntimeAllocationPublisher(node.handler.authority, issuer.target).recover()
        assert recovered["retained"] == 1
        assert journal.state()["allocation_snapshots"][0]["snapshot"] == original
    else:
        assert box.status()["retained"] == 0
        assert not state.get("allocation_snapshots")
    assert len(calls) == effects


@pytest.mark.parametrize("loss", ["kernel", "boundary", "claims", "reader", "session"])
def test_current_never_caches_positive_after_original_custody_loss(setup, loss):
    _, node, issuer, owner, _, _, programs, boundary, _ = setup
    issuer.allocate()
    assert issuer.current()
    if loss == "kernel":
        programs.clear()
    elif loss == "boundary":
        boundary["parent"]["inode"] += 1
    elif loss == "claims":
        owner.gpu_claims.clear()
    elif loss == "reader":
        node.handler.authority.allocation_head_reader = None
    else:
        issuer.reader.session_id = "other"
    with pytest.raises(issuer_mod.GPUAllocationError, match="^RuntimeGPUAllocationRejected$"):
        issuer.current()


def test_bound_issuer_cannot_be_bypassed_by_plain_install_or_removal(setup):
    _, node, issuer, _, _, calls, *_ = setup
    with pytest.raises(device_install.DeviceInstallError):
        node.device.install()
    assert not calls
    issuer.allocate()
    node.handler.authority.gpu_allocation_issuer = None
    with node.handler.authority.lease(issuer.target, "state") as lease:
        assert not lease.current().allocation_current
    with pytest.raises(device_install.DeviceInstallError):
        node.device.install()


def test_permission_loss_during_boundary_read_does_not_grant(setup):
    prepared, node, issuer, _, _, calls, *_ = setup
    original = issuer.custody.inspect

    def lose(*args, **kwargs):
        prepared[7][3][0] = replace(prepared[7][3][0], ownership_current=False)
        return original(*args, **kwargs)

    issuer.custody.inspect = lose
    with pytest.raises(issuer_mod.GPUAllocationError):
        issuer.allocate()
    assert not calls and not node.handler.authority.journal.state().get("gpu_allocation_open")


def test_permission_rechecked_after_slow_allocation_current_io(setup):
    prepared, node, issuer, *_ = setup
    issuer.allocate()
    original = issuer.custody.inspect

    def revoke(*args, **kwargs):
        prepared[7][3][0] = replace(prepared[7][3][0], ownership_current=False)
        return original(*args, **kwargs)

    issuer.custody.inspect = revoke
    with node.handler.authority.lease(issuer.target, "state") as lease:
        current = lease.current()
        assert current.allocation_current and not current.ownership_current


@pytest.mark.parametrize(
    "change", ["root", "parent", "creator", "program", "intent", "open_time", "return", "extra"]
)
def test_closed_original_open_contract_rejects_changed_proof(setup, change):
    _, node, issuer, *_ = setup
    issuer.allocate()
    state = node.handler.authority.journal.state()
    value = deepcopy(state["gpu_allocation_open"])
    if change in {"root", "parent"}:
        value["boundary"][change]["owner"] = 1000
    elif change == "creator":
        value["boundary"]["creator_sha256"] = "invalid"
    elif change == "program":
        value["program"]["program_id"] += 1
    elif change == "intent":
        value["intent_sha256"] = "f" * 64
    elif change == "open_time":
        value["snapshot"]["allocation"]["started_at"] = issuer.target.binding.deadline.isoformat()
    elif change == "return":
        value["snapshot"]["release_verified"] = True
    else:
        value["physical_return"] = True
    with pytest.raises((ValueError, KeyError)):
        contract.validate(value, node.handler.authority.journal.binding, state["operations"])


def test_owned_deny_is_not_a_return_or_claim_free(setup):
    _, node, issuer, owner, lease, calls, *_ = setup
    issuer.allocate()
    old = deepcopy(node.handler.authority.journal.state()["gpu_allocation_open"])
    lease._lost = True
    assert node.device.install(deny=True)["native_invoked"]
    assert len(calls) == 4 and owner.gpu_claims
    assert node.handler.authority.journal.state()["gpu_allocation_open"] == old
    assert not old["snapshot"]["release_verified"]


def test_missing_issuer_on_recovery_masks_external_fixture_positive(setup):
    prepared, node, issuer, *_ = setup
    issuer.allocate()
    state = node.handler.authority.journal.state()
    assert digest(state["gpu_allocation_open"]["snapshot"]) == digest(
        state["allocation_snapshots"][0]["snapshot"]
    )
    node.handler.authority.gpu_allocation_issuer = None
    prepared[7][3][0] = replace(prepared[7][3][0], allocation_current=True)
    with node.handler.authority.lease(issuer.target, "state") as lease:
        assert not lease.current().allocation_current
    assert node.flush_allocation()["acknowledged"] == 1


def test_metadata_restore_retains_original_creator_claim_program_and_open(setup):
    prepared, node, issuer, owner, lease, calls, _, _, receipt = setup
    issuer.allocate()
    before = node.handler.authority.journal.bundle()
    claims = dict(owner.gpu_claims)
    node.handler.authority.close()
    factory = prepared[1]
    with runtime_gpu_node.restore(
        str(factory["journal_directory"]),
        receipt,
        current_reader=factory["current_reader"],
        head_reader=factory["head_reader"],
        os_reader=factory["os_reader"],
        clock=factory["clock"],
        kernel=node.device.kernel,
    ) as restored:
        other = issuer_mod.OriginalGPUAllocationIssuer(restored, issuer.custody)
        assert other.creation_lease is lease and owner.gpu_claims == claims
        assert other.current() and other.allocate()["retained"] == 1
        assert restored.handler.authority.journal.bundle() == before
        assert len(calls) == 2


def test_prior_plain_device_allow_is_never_promoted_to_original_open(setup):
    _, node, issuer, owner, _, calls, *_ = setup
    node.handler.authority.gpu_allocation_issuer = None
    node.device.install()
    assert len(calls) == 2
    other = issuer_mod.OriginalGPUAllocationIssuer(node, issuer.custody)
    with pytest.raises(issuer_mod.GPUAllocationError):
        other.allocate()
    assert not owner.gpu_claims
    assert not node.handler.authority.journal.state().get("gpu_allocation_open")
    assert len(calls) == 2


def test_another_original_claim_is_not_freed_by_absence_or_timeout(setup):
    prepared, node, issuer, owner, _, calls, *_ = setup
    gpu = next(iter(node.handler.native.gpu_spec.devices))
    owner.gpu_claims[gpu] = ("TEST other retained Unknown",)
    with pytest.raises(issuer_mod.GPUAllocationError):
        issuer.allocate()
    assert owner.gpu_claims[gpu] == ("TEST other retained Unknown",) and not calls
    assert prepared[2].status()["retained"] == 0


def test_deny_only_index_replacement_cannot_reset_original_owner(setup):
    _, _, issuer, owner, _, calls, *_ = setup
    owner.gpu_claims = {}
    with pytest.raises(issuer_mod.GPUAllocationError):
        issuer.allocate()
    assert not calls


def test_uncommitted_open_attempt_masks_fixture_positive_after_provider_loss(setup):
    prepared, node, issuer, _, _, calls, *_ = setup
    journal = node.handler.authority.journal
    append = journal.append

    def loss(kind, *args):
        if kind == "GPUAllocationOpen":
            raise OSError("TEST lost Open")
        return append(kind, *args)

    journal.append = loss
    with pytest.raises(issuer_mod.GPUAllocationError):
        issuer.allocate()
    journal.append = append
    assert journal.state().get("gpu_allocation_attempt") is not None
    assert journal.state().get("gpu_allocation_open") is None
    node.handler.authority.gpu_allocation_issuer = None
    prepared[7][3][0] = replace(prepared[7][3][0], allocation_current=True)
    with node.handler.authority.lease(issuer.target, "state") as lease:
        assert not lease.current().allocation_current
    assert len(calls) == 2 and prepared[2].status()["retained"] == 0


def test_registration_race_releases_journal_before_creator_lock(setup):
    _, node, issuer, owner, *_ = setup
    authority = node.handler.authority
    mutex = authority.mutex
    optimistic, bound = threading.Event(), threading.Event()
    owner_thread = threading.get_ident()
    counts = [0]

    class ControlledJournalLock:
        def __enter__(self):
            if threading.get_ident() != owner_thread:
                counts[0] += 1
                if counts[0] == 1:
                    optimistic.set()
                    assert bound.wait(5)  # TEST ordering only, no runtime timeout.
                else:
                    assert owner.metadata._is_owned()
            return mutex.__enter__()

        def __exit__(self, *args):
            return mutex.__exit__(*args)

    authority.gpu_allocation_issuer = None
    authority.mutex = ControlledJournalLock()

    def read():
        with authority.lease(issuer.target, "state") as lease:
            return lease.current().allocation_current

    try:
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(read)
            assert optimistic.wait(5)
            with owner.metadata, mutex:
                authority.gpu_allocation_issuer = issuer
            bound.set()
            assert future.result(timeout=5) is False
    finally:
        authority.mutex = mutex
    assert counts[0] >= 2


def test_known_native_result_survives_lost_gpu_program_without_reexecution(setup):
    prepared, node, issuer, owner, _, calls, programs, *_ = setup
    issuer.allocate()
    node.flush_allocation()
    prepared[7][3][0] = replace(
        prepared[7][3][0], independent_deadline_current=True, launch_fenced=False
    )
    assert node.handler.invoke("create")["native_invoked"]
    before = node.handler.authority.journal.bundle()
    programs.clear()
    result = node.handler.invoke("create")
    assert result["native_exit_code"] == 0 and not result["native_invoked"]
    assert node.handler.authority.journal.bundle() == before
    assert len(calls) == 2 and owner.gpu_claims
    assert not result["physical_release_verified"]


def test_new_launch_after_current_kernel_loss_remains_rejected_without_regrant(setup):
    prepared, node, issuer, owner, _, calls, programs, *_ = setup
    issuer.allocate()
    node.flush_allocation()
    prepared[7][3][0] = replace(
        prepared[7][3][0], independent_deadline_current=True, launch_fenced=False
    )
    before = node.handler.authority.journal.bundle()
    programs.clear()
    with pytest.raises(RuntimeHandlerError):
        node.handler.invoke("create")
    assert node.handler.authority.journal.bundle() == before
    assert len(calls) == 2 and owner.gpu_claims


def test_permission_rechecked_after_failed_slow_gpu_proof(setup):
    prepared, node, issuer, *_ = setup
    issuer.allocate()

    def revoke(*_args, **_kwargs):
        prepared[7][3][0] = replace(prepared[7][3][0], ownership_current=False)
        raise issuer_mod.GPUAllocationError()

    issuer.custody.inspect = revoke
    with node.handler.authority.lease(issuer.target, "state") as lease:
        current = lease.current()
        assert not current.allocation_current and not current.ownership_current


@pytest.mark.parametrize("failure", ["retain", "before-effect", None])
def test_original_parent_FD_gate_before_claim_attempt_and_device_effect(
    setup, monkeypatch, failure
):
    from gpu_platform_agent import runtime_native_fd_custody as publication

    _, node, issuer, owner, _, effects, *_ = setup
    events = []

    class TESTPublisher:
        def retain(self, runtime, supplied):
            assert supplied is node and runtime is owner
            assert not owner.gpu_claims and not issuer.attempted and not effects
            assert node.handler.authority.journal.state().get("gpu_allocation_attempt") is None
            events.append("retain")
            if failure == "retain":
                raise OSError("TEST ACK outcome unknown; must not grant")

        def before_effect(self, runtime, supplied):
            assert supplied is node and runtime is owner and events[0] == "retain"
            events.append("before-effect")
            if failure == "before-effect":
                raise OSError("TEST manager lost")

    monkeypatch.setattr(publication, "publisher_for", lambda supplied: (TESTPublisher(), owner))
    if failure is None:
        issuer.allocate()
        assert events[0] == "retain" and events.count("before-effect") >= 1
        assert effects and node.handler.authority.journal.state().get("gpu_allocation_open")
    else:
        with pytest.raises(issuer_mod.GPUAllocationError):
            issuer.allocate()
        assert not effects
        state = node.handler.authority.journal.state()
        assert state.get("gpu_allocation_attempt") is state.get("gpu_allocation_open") is None
        if failure == "retain":
            assert not owner.gpu_claims and not issuer.attempted
        else:
            assert owner.gpu_claims and issuer.attempted  # Existing uncertainty retention.
