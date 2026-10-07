"""Real Go/store/member transport; host/PID1/native/driver positives TEST only."""

import os
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from types import SimpleNamespace

import pytest
import test_runtime_daemon_enrollment as fixture
from gpu_platform_agent.runtime_gpu_host_member import OriginalGPUHostMemberBuilder
from test_runtime_gpu_plan_creator import diagnosed_rpc

target = fixture.target
elf = fixture.elf
native_setup = fixture.native_setup
native_os = fixture.native_os
head = fixture.head
handler_setup = fixture.handler_setup
gpu_setup = fixture.gpu_setup
image_native = fixture.image_native
incoming = fixture.incoming
genesis = fixture.genesis
planned = fixture.planned
oracle = fixture.oracle
original_go_manager = fixture.original_go_manager


@pytest.mark.parametrize("case", ["late-prepared", "bounded-wait", "error", "expected-error"])
def test_TEST_preparation_observation_bounded_without_cancelling_work(monkeypatch, case):
    clock, calls, process = [0.0], [], object()
    states = ["starting", "starting", "prepared"] if case == "late-prepared" else ["starting"]
    if case in {"error", "expected-error"}:
        states = ["error"]

    def status(p, **request):
        assert p is process and request == {"operation": "status"}
        calls.append(request)
        clock[0] += 15 if case == "late-prepared" else 31
        return {"state": states.pop(0) if len(states) > 1 else states[0]}

    monkeypatch.setattr(fixture.c, "command", status)
    monkeypatch.setattr(fixture.c, "time", SimpleNamespace(monotonic=lambda: clock[0]))
    monkeypatch.setattr(fixture.c, "select", SimpleNamespace(select=lambda *_: None))
    if case in {"bounded-wait", "error"}:
        with pytest.raises(AssertionError):
            fixture.c.state(process, "prepared")
        assert len(calls) == (2 if case == "bounded-wait" else 1)
    else:
        expected = "error" if case == "expected-error" else "prepared"
        assert fixture.c.state(process, expected) == {"state": expected}
        assert len(calls) == (1 if case == "expected-error" else 3)
    # Only status reads were made: no Finish, retry, cancellation or authority.
    assert all(call == {"operation": "status"} for call in calls)


@pytest.fixture
def inputs(image_native, tmp_path, monkeypatch):
    # Compile the approved TEST OCI as managed from the outset, including the
    # original cgroup and FD-export policy; never rewrite a product artifact.
    value = fixture.inputs.__wrapped__(image_native, tmp_path, monkeypatch)
    value[1]["gpu_managed"] = True
    return value


def enroll(planned, owner, records, *, rejected=False):
    owner.publish()
    with fixture.supply_f.serving(owner, allow_rejection=rejected):
        if rejected:
            from gpu_platform_agent.runtime_creator_lease import CreatorLeaseError

            result = None
            try:
                with owner.plan.creation_lease.rpc():
                    result = fixture.begin(planned, records)
            except CreatorLeaseError:
                # Only an actually returned rejection may accompany a lost
                # lease. Never swallow pre-body failures or turn no reply into
                # a pass. Each test checks exact builder-stage consumption.
                assert result == {"rejected": True}
        else:
            with diagnosed_rpc(owner.plan.creation_lease):
                result = fixture.begin(planned, records)
    return result


def test_same_operational_host_pair_supplied_before_pinned_member_construction(planned):
    controls = {"live": True}
    with fixture.enrollment_setup(planned, gpu_host=controls) as (
        plan,
        owner,
        records,
        _,
        calls,
        _,
        _,
    ):
        builder = plan.builder
        assert type(builder) is OriginalGPUHostMemberBuilder and not builder.attempted
        assert plan.creation_lease is builder.lease
        assert plan.creation_lease.owner is builder.runtime.owner
        assert enroll(planned, owner, records) == {"rejected": False}
        member = plan.member
        assert len(calls) == 1 and builder.member is member and builder.source is plan.source
        assert member.factory["gpu_host_runtime"] is builder.runtime
        assert member.factory["gpu_kernel_policy"] is builder.policy
        assert member.factory["creation_lease"] is member.handoff["creation_lease"] is builder.lease
        assert member.handoff["gpu_managed"] is True and member.begun
        # The original source can publish/finish; this is NOT GPU execution.
        with builder.lease.rpc(plan.target):
            assert fixture.supply_f.command(planned[0], "supply-publish") == {"rejected": False}
        with builder.lease.rpc():
            assert fixture.supply_f.command(planned[0], "supply-finish") == {"rejected": False}
        assert member.control.first is None and not builder.runtime.owner.gpu_claims
        with pytest.raises(ValueError):
            builder(plan.target, fixture.module.decode_json(plan.allocation_json, "plan"))
        assert len(calls) == 1


def test_builder_before_original_store_CID_binding_rejected_before_installation_IO(planned):
    controls = {"live": True}
    with fixture.enrollment_setup(planned, gpu_host=controls) as (
        plan,
        owner,
        records,
        _,
        calls,
        _,
        _,
    ):
        assert plan.creation_lease._bound is None
        with pytest.raises(ValueError):
            plan.builder(planned[0][0], planned[0][1]["allocation"])
        assert not calls and not plan.builder.attempted and plan.member is None


def test_same_lease_cannot_compose_second_plan_or_replace_original_builder(planned):
    with fixture.enrollment_setup(planned, gpu_host={"live": True}) as (
        plan,
        owner,
        records,
        _,
        calls,
        _,
        _,
    ):
        builder, lease = plan.builder, plan.creation_lease
        assert lease.gpu_host_member_builder is lease.gpu_host_member_builder_pin is builder
        with pytest.raises(ValueError):
            builder.runtime.member_plan(
                plan.binding,
                fixture.module.decode_json(plan.allocation_json, "plan"),
                plan.start_before,
                creation_lease=lease,
                policy=builder.policy,
                native_inputs=builder.native_inputs,
                build_member=builder.builder,
                source_root=str(records),
            )
        assert lease.gpu_host_member_builder is builder and not calls and not builder.attempted


@pytest.mark.parametrize("change", ["clear", "replace"])
def test_original_lease_builder_reference_clear_or_replacement_denied(planned, change):
    with fixture.enrollment_setup(planned, gpu_host={"live": True}) as (
        plan,
        owner,
        records,
        _,
        calls,
        _,
        _,
    ):
        lease = plan.creation_lease
        lease.gpu_host_member_builder = None if change == "clear" else object()
        with pytest.raises(ValueError):
            lease.current()
        with pytest.raises(ValueError):
            plan.current()
        assert lease.gpu_host_member_builder_pin is plan.builder and not calls


def test_builder_and_plan_current_use_one_complete_original_host_gate(planned, monkeypatch):
    with fixture.enrollment_setup(planned, gpu_host={"live": True}) as (
        plan,
        owner,
        records,
        _,
        calls,
        _,
        _,
    ):
        builder, observed = plan.builder, []
        original = builder.runtime._admission

        def counted():
            observed.append(True)
            original()

        monkeypatch.setattr(builder.runtime, "_admission", counted)
        builder.current()
        assert len(observed) == 1
        plan.current()
        assert len(observed) == 2
        assert not calls and not plan.creation_lease.owner.gpu_claims


def test_wrong_approved_plan_does_not_reserve_another_builder(planned):
    with fixture.enrollment_setup(planned, gpu_host={"live": True}) as (
        plan,
        owner,
        records,
        _,
        calls,
        _,
        _,
    ):
        builder = plan.builder
        value = fixture.module.decode_json(plan.allocation_json, "plan")
        value["pod_uid"] = "22222222-2222-4222-8222-222222222222"
        with pytest.raises(ValueError):
            builder.runtime.member_plan(
                plan.binding,
                value,
                plan.start_before,
                creation_lease=plan.creation_lease,
                policy=builder.policy,
                native_inputs=builder.native_inputs,
                build_member=builder.builder,
                source_root=str(records),
            )
        assert plan.creation_lease.gpu_host_member_builder is builder and not calls


@pytest.mark.parametrize(
    "bad",
    [
        "gpu_host_runtime",
        "gpu_kernel_policy",
        "gpu_native_inputs",
        "clone_policy",
        "stop_after_build",
    ],
)
def test_missing_substituted_or_lost_host_pair_no_rebuild_no_source_publication(planned, bad):
    controls = {"live": True}
    controls["omit" if bad.startswith("gpu_") else bad] = bad if bad.startswith("gpu_") else True
    with fixture.enrollment_setup(planned, gpu_host=controls) as (
        plan,
        owner,
        records,
        _,
        calls,
        _,
        _,
    ):
        assert enroll(planned, owner, records, rejected=True) == {"rejected": True}
        assert plan.attempted and plan.builder.attempted and len(calls) == 1
        assert plan.member is plan.source is None
        if bad in {"clone_policy", "stop_after_build"}:
            # Original resources returned by the builder are retained even
            # though post-build validation fails. No speculative close/adopt.
            assert plan.builder.member is not None and plan.builder.source is not None
        assert not (records / "k8s.io" / (planned[0][0].container_id + ".json")).exists()
        assert not plan.creation_lease.owner.gpu_claims
        controls["live"] = True
        with pytest.raises(ValueError):
            plan.builder(plan.target, {})
        assert len(calls) == 1


@pytest.mark.parametrize(
    "drift",
    [
        "policy",
        "equal-policy",
        "runtime",
        "builder",
        "native-inputs",
        "native-binary",
        "fork",
        "parent",
        "host",
    ],
)
def test_original_builder_input_parent_or_host_drift_denied_before_builder_IO(planned, drift):
    controls = {"live": True}
    with fixture.enrollment_setup(planned, gpu_host=controls) as (
        plan,
        owner,
        records,
        _,
        calls,
        _,
        _,
    ):
        builder = plan.builder
        if drift == "policy":
            builder.policy = replace(builder.policy, ancestor_id=778)
        elif drift == "equal-policy":
            builder.policy = replace(builder.policy)
        elif drift == "runtime":
            builder.runtime = object()
        elif drift == "builder":
            builder.builder = lambda *_args, **_kwargs: None
        elif drift == "native-inputs":
            builder.native_inputs = object()
        elif drift == "native-binary":
            builder.native_inputs.binary_sha256 = "0" * 64
        elif drift == "fork":
            builder.pid = os.getpid() + 1
        elif drift == "parent":
            builder.runtime.host.groups["parent"].inspect = lambda: type(
                "Pin", (), {"inode": 778}
            )()
        else:
            controls["live"] = False
        with pytest.raises((ValueError, AssertionError)):
            builder.current()
        with pytest.raises((ValueError, AssertionError)):
            plan.current()
        assert not calls and not builder.attempted and plan.member is None
        assert not plan.creation_lease.owner.gpu_claims


def test_original_pair_identity_drift_during_host_IO_rejected_before_builder(planned, monkeypatch):
    controls = {"live": True}
    with fixture.enrollment_setup(planned, gpu_host=controls) as (
        plan,
        owner,
        records,
        _,
        calls,
        _,
        _,
    ):
        builder = plan.builder
        original = builder.runtime._admission

        def changed():
            original()
            builder.policy = replace(builder.policy)

        monkeypatch.setattr(builder.runtime, "_admission", changed)
        with pytest.raises(ValueError):
            builder.current()
        assert not calls and not builder.attempted and not plan.creation_lease.owner.gpu_claims


def test_metadata_owner_restart_reuses_original_plan_builder_host_pair_and_source(planned):
    controls = {"live": True}
    with fixture.enrollment_setup(planned, gpu_host=controls) as (
        plan,
        owner,
        records,
        _,
        calls,
        _,
        _,
    ):
        assert enroll(planned, owner, records) == {"rejected": False}
        with plan.creation_lease.rpc():
            assert fixture.supply_f.command(planned[0], "supply-finish") == {"rejected": False}
        member, source, builder = plan.member, plan.source, plan.builder
        native_inputs = builder.native_inputs
        declaration = records / "enrollment/k8s.io" / (plan.pod_uid + ".json")
        original = declaration.read_bytes(), declaration.stat().st_ino
        listener = owner.channel.dup()  # SAME held listener, not endpoint discovery.
        owner.close()
        with listener:
            restarted = fixture.module.OriginalDaemonEnrollmentOwner(
                plan, listener, owner.path, owner.parent_pin, owner.socket_pin
            )
            try:
                restarted.publish()
                with plan.creation_lease.rpc():
                    assert (
                        plan.install(fixture.module.decode_json(plan.receipt, "receipt"))["state"]
                        == "enrolled"
                    )
                assert (plan.member, plan.source, plan.builder) == (member, source, builder)
                assert member.factory["gpu_native_inputs"] is builder.native_inputs is native_inputs
                assert not native_inputs.attempted
                assert (
                    len(calls) == 1
                    and (declaration.read_bytes(), declaration.stat().st_ino) == original
                )
                assert not builder.runtime.owner.gpu_claims
            finally:
                restarted.close()


def test_competing_calls_cannot_rebuild_same_retained_member(planned):
    controls = {"live": True}
    with fixture.enrollment_setup(planned, gpu_host=controls) as (
        plan,
        owner,
        records,
        _,
        calls,
        _,
        _,
    ):
        assert enroll(planned, owner, records) == {"rejected": False}

        def denied(_):
            with pytest.raises(ValueError):
                plan.builder(plan.target, {})

        with ThreadPoolExecutor(4) as pool:
            list(pool.map(denied, range(8)))
        assert len(calls) == 1 and plan.builder.member is plan.member
        assert not plan.creation_lease.owner.gpu_claims


def test_member_equal_policy_replacement_after_publication_rejected(planned):
    controls = {"live": True}
    with fixture.enrollment_setup(planned, gpu_host=controls) as (
        plan,
        owner,
        records,
        _,
        calls,
        _,
        _,
    ):
        assert enroll(planned, owner, records) == {"rejected": False}
        member = plan.member
        member.factory["gpu_kernel_policy"] = replace(plan.builder.policy)
        with pytest.raises(ValueError):
            member.current()
        assert len(calls) == 1 and not plan.creation_lease.owner.gpu_claims


def test_full_first_factory_cannot_use_metadata_positive_as_missing_root_native_authority(
    planned, monkeypatch
):
    controls, reached = {"live": True}, []
    with fixture.enrollment_setup(planned, gpu_host=controls) as (
        plan,
        owner,
        records,
        launch_records,
        calls,
        _,
        receipt,
    ):
        builder, lease = plan.builder, plan.creation_lease
        assert enroll(planned, owner, records) == {"rejected": False}
        with lease.rpc(plan.target):
            assert fixture.supply_f.command(planned[0], "supply-publish") == {"rejected": False}
        with lease.rpc():
            assert fixture.supply_f.command(planned[0], "supply-finish") == {"rejected": False}
        fixture.mount_f.mount(planned)  # TEST rename, no actual mount/driver effect.

        def reject(node, creation_lease, policy, *, caller_scope):
            assert creation_lease is lease and policy is builder.policy
            assert (
                node.handler.installer.plan.gpu_managed and caller_scope.call.operation == "create"
            )
            reached.append(node)
            raise ValueError("TEST root/driver provider intentionally absent")

        monkeypatch.setattr(builder.runtime, "prepare_native", reject)
        with diagnosed_rpc(lease, rejected_after_body=True):
            fixture.supply_f.command(
                planned[0], "installed-control", root=str(launch_records), namespace="k8s.io"
            )
            fixture.c.state(planned[0][4], "prepared")
            fixture.c.dispatch(planned[0], receipt)
            until = time.monotonic() + 60  # TEST observation; no effect cancellation/retry.
            while plan.member.control.owner.completed < 1:
                assert time.monotonic() < until
                plan.stop.wait(0.005)
            assert reached == [] and plan.member.control.first.node is None
            assert builder.native_inputs.attempted and builder.native_inputs.reader is None
            assert (
                builder.native_inputs.installation is None
            )  # Unprivileged TEST creator, not root.
            assert not builder.runtime.owner.gpu_claims and len(calls) == 1
            fixture.supply_f.command(planned[0], "finish")
            fixture.c.state(planned[0][4], "error")
