"""Real local Go/kernel enrollment; central/GPU/native/mount remain TEST data."""

import time
import traceback
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path

import pytest
import test_runtime_daemon_enrollment as enrollment
from gpu_platform_agent import runtime_creator_lease as creator
from gpu_platform_agent import runtime_daemon_enrollment as module
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle
from gpu_platform_evidence import canonical
from runtime_member_fixture import member_fixture

target = enrollment.target
elf = enrollment.elf
native_setup = enrollment.native_setup
native_os = enrollment.native_os
head = enrollment.head
handler_setup = enrollment.handler_setup
gpu_setup = enrollment.gpu_setup
image_native = enrollment.image_native
inputs = enrollment.inputs
incoming = enrollment.incoming
genesis = enrollment.genesis
planned = enrollment.planned
oracle = enrollment.oracle
original_go_manager = enrollment.original_go_manager


@contextmanager
def diagnosed_rpc(lease, *, rejected_after_body=False):
    """TEST: preserve primary failure type/location, never locals/private text."""
    completed = False
    try:
        with lease.rpc():
            yield
            completed = True
    except creator.CreatorLeaseError as error:
        if rejected_after_body and completed:
            return
        chain, seen = [], set()
        while error is not None and id(error) not in seen:
            seen.add(id(error))
            frames = traceback.extract_tb(error.__traceback__)
            chain.append(
                (
                    type(error).__name__,
                    [(Path(frame.filename).name, frame.lineno, frame.name) for frame in frames],
                )
            )
            error = error.__context__
        pytest.fail(repr(chain))
    else:
        assert not rejected_after_body


def begin(plan, owner, planned, records):
    with enrollment.supply_f.serving(owner), plan.creation_lease.rpc():
        assert enrollment.begin(planned, records) == {"rejected": False}


def finish(plan, genesis):
    with plan.creation_lease.rpc():
        assert enrollment.supply_f.command(genesis, "supply-finish") == {"rejected": False}


def test_one_preCID_lease_binds_original_Go_store_and_full_factory(planned):
    genesis, _, root, *_ = planned
    with enrollment.enrollment_setup(planned, coordinated=True) as (
        plan,
        owner,
        records,
        launch_records,
        calls,
        _,
        receipt,
    ):
        lease = plan.creation_lease
        assert type(lease) is creator.OriginalGPUPlanCreationLease
        assert lease._bound is None and not calls and not root.exists()
        assert b'"container_id"' not in lease.target.allocation_json
        key = lease.sha256
        owner.publish()
        begin(plan, owner, planned, records)
        assert len(calls) == 1 and lease._bound is plan.target
        assert (
            plan.member.factory["creation_lease"] is plan.member.handoff["creation_lease"] is lease
        )
        assert lease.sha256 == key and plan.member.membership.receipt == plan.receipt
        assert plan.member.begun and not root.exists()
        with lease.rpc(plan.target):
            assert enrollment.supply_f.command(genesis, "supply-publish") == {"rejected": False}
        finish(plan, genesis)
        enrollment.mount_f.mount(planned)  # TEST rename, never real GPU/mount acceptance.
        completed = False
        with diagnosed_rpc(lease, rejected_after_body=True):
            enrollment.supply_f.command(
                genesis, "installed-control", root=str(launch_records), namespace="k8s.io"
            )
            enrollment.c.state(genesis[4], "prepared")
            enrollment.c.dispatch(genesis, receipt)
            until = time.monotonic() + 60
            while plan.member.control.owner.completed < 1:
                assert time.monotonic() < until
                plan.stop.wait(0.005)
            assert plan.member.control.first.node is not None
            assert plan.member.control.owner.rejected == 1
            assert lease._execution == plan.member.control.first.node.handler.native.target
            assert plan.member.control.first.node.handler.authority.journal.state()["sequence"] == 0
            enrollment.supply_f.command(genesis, "finish")
            # The TEST native rejection consumes this original preparation;
            # post-Create admission recheck must fail, not restore a fresh lease.
            enrollment.c.state(genesis[4], "error")
            completed = True
        assert completed  # RPC privacy must not turn an earlier assertion into a pass.
        with pytest.raises(creator.CreatorLeaseError):
            lease.current()


def test_metadata_owner_restart_reuses_same_GPU_plan_lease_and_single_builder(planned):
    with enrollment.enrollment_setup(planned, coordinated=True) as (
        plan,
        owner,
        records,
        _,
        calls,
        _,
        _,
    ):
        lease = plan.creation_lease
        owner.publish()
        begin(plan, owner, planned, records)
        finish(plan, planned[0])
        declaration = records / "enrollment/k8s.io" / (plan.pod_uid + ".json")
        original = declaration.read_bytes(), declaration.stat().st_ino
        listener = owner.channel.dup()  # SAME installation-held listener.
        owner.close()
        with listener:
            restarted = module.OriginalDaemonEnrollmentOwner(
                plan, listener, owner.path, owner.parent_pin, owner.socket_pin
            )
            try:
                restarted.publish()
                with diagnosed_rpc(lease):
                    original_receipt = module.decode_json(plan.receipt, "original receipt")
                    assert plan.install(original_receipt)["state"] == "enrolled"
                assert plan.creation_lease is plan.member.factory["creation_lease"] is lease
                assert len(calls) == 1 and lease._bound is plan.target
                assert (declaration.read_bytes(), declaration.stat().st_ino) == original
                enrollment.first_f.unclaimed(planned[0])
            finally:
                restarted.close()


def test_direct_first_install_without_original_creator_RPC_cannot_bind(planned):
    with enrollment.enrollment_setup(planned, coordinated=True) as (plan, _, _, _, calls, _, _):
        lease = plan.creation_lease
        with pytest.raises(module.EnrollmentError):
            plan.install(member_fixture(planned[0][0])[1])
        assert plan.attempted and not calls and lease._bound is None
        with pytest.raises(creator.CreatorLeaseError):
            with lease.rpc():
                pytest.fail("fresh RPC after rejected binding")


@pytest.mark.parametrize("bad", ["builder", "plan-target", "receipt", "resource-type"])
def test_failed_first_bind_or_builder_never_recreates_GPU_plan(planned, bad, monkeypatch):
    with enrollment.enrollment_setup(planned, coordinated=True) as (
        plan,
        owner,
        records,
        _,
        calls,
        hooks,
        _,
    ):
        lease = plan.creation_lease
        owner.publish()
        if bad == "builder":

            def failed(*_):
                raise ValueError("TEST private value")

            hooks[0] = failed
        else:
            original = plan._derive

            def changed(receipt):
                target, intent = original(receipt)
                if bad == "plan-target":
                    target = replace(target, spec_sha256="f" * 64)
                elif bad == "receipt":
                    altered = module.decode_json(plan.receipt, "TEST")
                    altered["container_id"] = "f" * 64
                    plan.receipt = canonical(altered)
                else:
                    intent = dict(intent, cpu=True)
                    target = replace(target, allocation_sha256="f" * 64)
                return target, intent

            monkeypatch.setattr(plan, "_derive", changed)
        with enrollment.supply_f.serving(owner), pytest.raises(creator.CreatorLeaseError):
            with lease.rpc():
                assert enrollment.begin(planned, records) == {"rejected": True}
        count = len(calls)
        assert count == (1 if bad == "builder" else 0)
        with pytest.raises(creator.CreatorLeaseError):
            lease.current()
        with pytest.raises(module.EnrollmentError):
            plan.install(member_fixture(planned[0][0])[1])
        assert len(calls) == count and plan.attempted


@pytest.mark.parametrize("which", ["creator", "daemon", "plan", "time"])
def test_plan_constructor_rejects_changed_binding_or_new_matching_holder(planned, which):
    with enrollment.enrollment_setup(planned, coordinated=True) as (plan, _, _, _, calls, _, _):
        lease = plan.creation_lease
        with (
            KernelProcessHandle(lease.owner.creator_identity) as other_creator,
            KernelProcessHandle(lease.owner.daemon_identity) as other_daemon,
        ):
            template = module.decode_json(plan.allocation_json, "plan")
            if which == "plan":
                template["cpu"] += 1
            with pytest.raises(module.EnrollmentError):
                module.OriginalDaemonMemberPlan(
                    plan.binding,
                    template,
                    plan.binding.issued_at if which == "time" else plan.start_before,
                    build_member=plan.builder,
                    creation_lease=lease,
                    creator=other_creator if which == "creator" else plan.creator,
                    daemon_handle=other_daemon if which == "daemon" else plan.daemon_handle,
                    source_root=plan.source_root,
                )
        assert not calls and lease._bound is None
        lease.current()


def test_unbound_plan_never_accepts_runtime_target_and_RPC_key_stays_original(planned):
    with enrollment.enrollment_setup(planned, coordinated=True) as (plan, _, _, _, calls, _, _):
        lease = plan.creation_lease
        with pytest.raises(creator.CreatorLeaseError):
            with lease(planned[0][0]):
                pytest.fail("unbound application adopted")
        with lease.rpc():
            assert lease.owner.active_member == lease.sha256
            lease.current()
        assert not calls and lease._bound is None


@pytest.mark.parametrize("bad", ["type", "allocation", "spec", "outside-RPC"])
def test_final_bundle_rejects_unvalidated_or_changed_handoff(planned, bad, monkeypatch):
    genesis, _, _, *_ = planned
    with enrollment.enrollment_setup(planned, coordinated=True) as (
        plan,
        owner,
        records,
        launch_records,
        _,
        _,
        receipt,
    ):
        lease = plan.creation_lease
        owner.publish()
        begin(plan, owner, planned, records)
        with lease.rpc(plan.target):
            assert enrollment.supply_f.command(genesis, "supply-publish") == {"rejected": False}
        finish(plan, genesis)
        enrollment.mount_f.mount(planned)
        bind = lease.bind_bundle
        seen = []

        def changed(bundle):
            seen.append(True)
            if bad == "type":
                bundle = bundle.target
            elif bad == "allocation":
                bundle = replace(bundle, target=replace(bundle.target, allocation_sha256="f" * 64))
            elif bad == "spec":
                bundle = replace(bundle, target=replace(bundle.target, spec_sha256="f" * 64))
            else:
                lease.owner.active_member = None
            bind(bundle)

        monkeypatch.setattr(lease, "bind_bundle", changed)
        completed = False
        with diagnosed_rpc(lease, rejected_after_body=True):
            enrollment.supply_f.command(
                genesis, "installed-control", root=str(launch_records), namespace="k8s.io"
            )
            enrollment.c.state(genesis[4], "prepared")
            enrollment.c.dispatch(genesis, receipt)
            until = time.monotonic() + 60
            while plan.member.control.owner.completed < 1:
                assert time.monotonic() < until
                plan.stop.wait(0.005)
            assert seen == [True] and plan.member.control.first.node is None
            assert lease._execution is None and lease._lost
            enrollment.supply_f.command(genesis, "finish")
            enrollment.c.state(genesis[4], "error")
            completed = True
        assert completed
