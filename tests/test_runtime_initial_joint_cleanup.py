"""Real original S1/CPU/GPU signed raw + locks; TEST PID1/BPF/native/HTTP."""

from contextlib import contextmanager

import pytest
import test_runtime_parent_owned_joint as f
from gpu_platform_agent import runtime_initial_joint_cleanup as initial
from gpu_platform_agent.runtime_gpu_current import GPUCurrentError
from gpu_platform_agent.runtime_host_owned import HostOwnedRecoveryError
from gpu_platform_evidence import digest

elf = f.elf
gpu_setup = f.gpu_setup
handler_setup = f.handler_setup
head = f.head
image_native = f.image_native
inputs = f.inputs
native_os = f.native_os
native_setup = f.native_setup
prepared = f.prepared
retained = f.retained
setup = f.setup
target = f.target
joint = f.joint
declared = f.declared
FACTORY_REJECTED = (HostOwnedRecoveryError, GPUCurrentError)


def cpu_history(d):
    from gpu_platform_agent import runtime_bootstrap as bootstrap

    ref = d["journal"].host_read()["operations"]["sandbox_reference"]["response"]
    return bootstrap.inspect(ref["directory"], ref["bootstrap_sha256"])


@contextmanager
def restore(d):
    s = d["s"]
    with initial.restore_initial_sandbox(
        s["s"]["s1"],
        s["s"]["host_plan"],
        actor=s["actor"],
        permission_remotes={r["binding"]["target_sha256"]: s["remote"] for r in s["member_refs"]},
        sandbox_permission_remote=s["cpu"]["remote"],
        clock=s["s"]["factory"]["clock"],
        link_pin_port=s["pin_fixture"]["port"],
    ) as owner:
        owner.sandbox.runtime.handler.installer.run = s["cpu"]["run"]
        yield owner


@pytest.mark.parametrize("retained", ["pin-known", "pin-program-only"], indirect=True)
def test_initial_known_pin_cleans_CPU_without_GPU_Ready_native_parent_or_root(declared):
    d = declared
    before = d["journal"].host_read()
    with restore(d) as owner:
        gpu_raw = {k: n.handler.authority.journal.bundle() for k, n in owner.gpu.nodes.items()}
        result = owner.cleanup()
        assert result["original_app_cleanup_recorded"] and result["GPU_native_effects"] == 0
        assert not result["parent_stopped"] and not result["root_detached"]
        assert not result["physical_release_verified"] and not result["settlement_authorized"]
        assert {
            k: n.handler.authority.journal.bundle() for k, n in owner.gpu.nodes.items()
        } == gpu_raw
        for op in ("state", "device-allow", "kill", "create", "start"):
            h = owner.gpu.root_node.handler
            with pytest.raises(ValueError):
                h.authority.current_reader(h.native.target, op)
        assert owner.cleanup()["sandbox_results"] == []
    with restore(d) as owner:
        assert owner.cleanup()["sandbox_results"] == []
    assert d["journal"].host_read() == before and d["s"]["parent_controls"]["dispatched"] == 0
    assert 34 not in d["s"]["pin_fixture"]["native"].state["calls"]


@pytest.mark.parametrize("retained", ["pin-ready", "pin-unknown"], indirect=True)
def test_normal_ready_or_unknown_pin_cannot_select_initial_control_factory(declared):
    before = declared["journal"].host_read()
    with pytest.raises(HostOwnedRecoveryError), restore(declared):
        pytest.fail("No initial cleanup authority")
    assert declared["journal"].host_read() == before


@pytest.mark.parametrize("retained", ["pin-known"], indirect=True)
@pytest.mark.parametrize("mutation", ["flags", "proof", "snapshot", "cpu_member"])
def test_changed_original_control_policy_cannot_dispatch_CPU(declared, mutation):
    with restore(declared) as owner:
        raw = owner.sandbox.runtime.handler.authority.journal.bundle()
        if mutation == "flags":
            owner.gpu.installation_control_only = False
        elif mutation == "proof":
            owner.proof["member_heads"][owner.gpu.root_sha256]["head"] = "f" * 64
        elif mutation == "snapshot":
            owner.gpu.snapshot["event_head"] = "f" * 64
        else:
            owner.sandbox.reference["plan_sha256"] = "f" * 64
        with pytest.raises(HostOwnedRecoveryError):
            owner.cleanup()
        assert owner.sandbox.runtime.handler.authority.journal.bundle() == raw


@pytest.mark.parametrize("retained", ["pin-known"], indirect=True)
@pytest.mark.parametrize("side", ["gpu", "cpu"])
def test_all_current_Owned_permissions_required_before_CPU_effect(declared, monkeypatch, side):
    s = declared["s"]
    remote = s["remote"] if side == "gpu" else s["cpu"]["remote"]
    inspect = remote.inspect

    def revoked(*args, **kwargs):
        value = inspect(*args, **kwargs)
        value["ownership_current"] = False
        return value

    monkeypatch.setattr(remote, "inspect", revoked)
    # CPU uses the same original transport in a clock-guarded reader.
    if side == "cpu":
        transport = remote.transport.request

        def deny(path, query):
            result = transport(path, query)
            result["ownership_current"] = False
            return result

        monkeypatch.setattr(remote.transport, "request", deny)
    before = declared["journal"].host_read()
    raw_before = cpu_history(declared)
    # The retained GPU context relabels errors while unwinding. Either closed
    # original factory rejection is valid; NO CPU intent/effect may be written.
    with pytest.raises(FACTORY_REJECTED), restore(declared):
        pytest.fail("Current rights required")
    assert declared["journal"].host_read() == before
    assert cpu_history(declared) == raw_before


@pytest.mark.parametrize("retained", ["pin-known"], indirect=True)
@pytest.mark.parametrize("loss", ["intent", "result", "known-output"])
def test_restart_preserves_CPU_Unknown_and_replays_only_Known_without_resend(
    declared, monkeypatch, loss
):
    with restore(declared) as owner:
        raw = owner.sandbox.runtime.handler.authority.journal
        append = raw.append

        def lost(kind, *args, **kwargs):
            payload = args[-1] if args else kwargs.get("payload")
            target = payload and payload.get("operation") == "deadline-stop-timer"
            if target and kind == "Receipt" and loss == "result":
                raise OSError("TEST receipt not durable")
            result = append(kind, *args, **kwargs)
            if target and (
                kind == "Dispatch"
                and loss == "intent"
                or kind == "Receipt"
                and loss == "known-output"
            ):
                raise OSError("TEST durable output lost")
            return result

        with monkeypatch.context() as m:
            m.setattr(raw, "append", lost)
            with pytest.raises(HostOwnedRecoveryError):
                owner.cleanup()
        state = raw.state()
        assert (state["operations"]["deadline-stop-timer"]["exit_code"] is None) == (
            loss != "known-output"
        )
        history = raw.bundle()
    with restore(declared) as owner:
        if loss == "known-output":
            result = owner.cleanup()
            assert result["original_app_cleanup_recorded"]
            assert len(result["sandbox_results"]) == 1  # Original anchor only, no timer retry.
        else:
            with pytest.raises(HostOwnedRecoveryError):
                owner.cleanup()
            assert owner.sandbox.runtime.handler.authority.journal.bundle() == history


@pytest.mark.parametrize("retained", ["pin-known"], indirect=True)
def test_original_GPU_dispatch_blocks_CPU_cleanup_without_Ready_bypass(declared):
    from gpu_platform_agent import runtime_bootstrap as bootstrap
    from gpu_platform_agent.boundary_journal import SignedDispatchJournal
    from gpu_platform_evidence import runtime_dispatch

    ref = declared["s"]["member_refs"][-1]
    _, key, _, _ = bootstrap.load(ref["directory"], ref["bootstrap_sha256"])
    with SignedDispatchJournal(
        ref["directory"], ref["binding"], key, contract=runtime_dispatch, create=False
    ) as raw:
        raw.append(
            "Dispatch",
            runtime_dispatch.operation_id(raw.binding, "kill"),
            dict(operation="kill", target_sha256=ref["binding"]["target_sha256"]),
        )
    with pytest.raises(HostOwnedRecoveryError), restore(declared):
        pytest.fail("Not an empty original GPU app history")


@pytest.mark.parametrize("retained", ["pin-known"], indirect=True)
def test_initial_cleanup_cannot_complete_a_CPU_Unknown_create(declared):
    from gpu_platform_evidence import runtime_dispatch

    with restore(declared) as owner:
        raw = owner.sandbox.runtime.handler.authority.journal
        raw.append(
            "Dispatch",
            runtime_dispatch.operation_id(raw.binding, "create"),
            dict(operation="create", target_sha256=raw.binding["target_sha256"]),
        )
        result = owner.cleanup()
        assert not result["original_app_cleanup_recorded"]
        assert result["sandbox_receipt"]["unresolved_operations"] == ["create"]
        assert raw.state()["operations"]["create"]["exit_code"] is None
        assert digest(owner.gpu.snapshot) == digest(declared["journal"].host_read())


@pytest.mark.parametrize("retained", ["pin-known"], indirect=True)
@pytest.mark.parametrize("when", ["intent", "effect"])
def test_GPU_revocation_during_CPU_IO_preserves_original_pending_or_known_receipt(
    declared, monkeypatch, when
):
    s = declared["s"]
    flags = dict(revoked=False)
    inspect = s["remote"].inspect

    def checked(*args, **kwargs):
        result = inspect(*args, **kwargs)
        if flags["revoked"]:
            result["permission_current"] = False
        return result

    monkeypatch.setattr(s["remote"], "inspect", checked)
    with restore(declared) as owner:
        raw = owner.sandbox.runtime.handler.authority.journal
        if when == "intent":
            request = s["cpu"]["remote"].transport.request

            def revoke_during_query(path, query):
                response = request(path, query)
                if (
                    query["operation"] == "deadline-stop-timer"
                    and "deadline-stop-timer" in raw.state()["operations"]
                ):
                    flags["revoked"] = True
                return response

            monkeypatch.setattr(s["cpu"]["remote"].transport, "request", revoke_during_query)
        else:
            stop = owner.sandbox.stop_deadline

            def revoke_after_effect(role):
                result = stop(role)
                flags["revoked"] = True
                return result

            owner.sandbox.stop_deadline = revoke_after_effect
        with pytest.raises(HostOwnedRecoveryError):
            owner.cleanup()
        state = raw.state()
        assert (state["operations"]["deadline-stop-timer"]["exit_code"] is None) == (
            when == "intent"
        )
        history = raw.bundle()
    flags["revoked"] = False
    # Remove only the TEST injection, not the durable original outcome.
    monkeypatch.setattr(
        s["cpu"]["remote"].transport,
        "request",
        request if when == "intent" else s["cpu"]["remote"].transport.request,
    )
    with restore(declared) as owner:
        if when == "intent":
            with pytest.raises(HostOwnedRecoveryError):
                owner.cleanup()
            assert owner.sandbox.runtime.handler.authority.journal.bundle() == history
        else:
            assert len(owner.cleanup()["sandbox_results"]) == 1


@pytest.mark.parametrize("retained", ["pin-known"], indirect=True)
@pytest.mark.parametrize("joint", ["binding", "group_id", "pod_uid"], indirect=True)
def test_partial_cleanup_does_not_join_a_different_original_workload(declared):
    before = declared["journal"].host_read()
    raw_before = cpu_history(declared)
    with pytest.raises(FACTORY_REJECTED), restore(declared):
        pytest.fail("A different CPU workload is not the original joint owner")
    assert declared["journal"].host_read() == before
    assert cpu_history(declared) == raw_before
