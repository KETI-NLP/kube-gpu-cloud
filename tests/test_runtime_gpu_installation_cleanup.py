"""Original signed raw/S1, emulated PID1/BPF only. No actual GPU authority."""

from concurrent.futures import ThreadPoolExecutor

import pytest
import test_runtime_gpu_root_recovery as f
from gpu_platform_agent.runtime_gpu_current import GPUCurrentError
from gpu_platform_agent.runtime_gpu_installation_cleanup import restore_installation_parent
from gpu_platform_agent.runtime_gpu_parent_stop import recorded_parent_stop

elf = f.elf
gpu_setup = f.gpu_setup
handler_setup = f.handler_setup
head = f.head
image_native = f.image_native
inputs = f.inputs
members = f.members
native_os = f.native_os
native_setup = f.native_setup
prepared = f.prepared
ready = f.ready
retained = f.retained
setup = f.setup
shared = f.shared
target = f.target


def parent(s):
    return restore_installation_parent(
        s["s"]["s1"],
        s["s"]["host_plan"],
        actor=s["actor"],
        permission_remotes={r["binding"]["target_sha256"]: s["remote"] for r in s["member_refs"]},
        clock=s["s"]["factory"]["clock"],
        link_pin_port=s["pin_fixture"]["port"],
        manager=s["parent_manager"],
    )


@pytest.mark.parametrize("retained", ["pin-known", "pin-program-only"], indirect=True)
def test_initial_known_pin_closes_parent_and_recovers_original_detach_without_backfill(ready):
    s = ready
    # Ordinary native Owned recovery remains unavailable without complete Ready.
    with pytest.raises(GPUCurrentError), f.f.restore(s):
        pytest.fail("Missing Ready cannot provide native currentness")
    with parent(s) as control:
        g = control.graph
        before = {sha: n.handler.authority.journal.bundle() for sha, n in g.nodes.items()}
        entry = g.root_node.handler.authority.journal.state()["gpu_kernel_boundary"]
        assert not entry["ready"]
        assert all(not n.handler.authority.journal.state()["operations"] for n in g.nodes.values())
        for n in g.nodes.values():
            h = n.handler
            for op in ("state", "device-deny", "kill", "create", "start"):
                with pytest.raises(ValueError):
                    h.authority.current_reader(h.native.target, op)
        with pytest.raises(GPUCurrentError):
            g.dispatch_all("kill")
        with ThreadPoolExecutor(max_workers=4) as pool:
            answers = list(pool.map(lambda _: control.stop(), range(8)))
        assert sum(v["stop_dispatched"] for v in answers) == 1
        assert all(
            v["parent_stop_job_done"] and not v["physical_release_verified"] for v in answers
        )
        assert {sha: n.handler.authority.journal.bundle() for sha, n in g.nodes.items()} == before
    assert not recorded_parent_stop(s["s"]["s1"], s["s"]["host_plan"])["stop_dispatched"]
    # New context can only detach the EXACT original link, with unchanged raw.
    with f.recover(s) as control:
        assert control.reader.program == control.original.program
        assert control.entry == entry
        assert control.detach()["native_invoked"]
        assert not control.detach()["native_invoked"]
    assert s["pin_fixture"]["native"].state["calls"].count(34) == 1
    assert s["flags"]["bpf_effects"] == []


@pytest.mark.parametrize("retained", ["pin-unknown"], indirect=True)
def test_unknown_pin_path_not_a_control_receipt(ready):
    s = ready
    before = s["s"]["s1"].host_read()
    with pytest.raises(GPUCurrentError), parent(s):
        pytest.fail("Unknown pin must not be adopted")
    assert s["s"]["s1"].host_read() == before
    assert s["parent_controls"]["dispatched"] == 0
    assert 34 not in s["pin_fixture"]["native"].state["calls"]


@pytest.mark.parametrize("retained", ["pin-known"], indirect=True)
@pytest.mark.parametrize("loss", ["reply", "result"])
def test_initial_unknown_parent_not_reissued_after_context_loss(ready, loss):
    s = ready
    s["parent_controls"]["reply_loss" if loss == "reply" else "result_loss"] = True
    with parent(s) as control:
        with pytest.raises(GPUCurrentError):
            control.stop()
    assert s["parent_controls"]["dispatched"] == 1
    with pytest.raises(GPUCurrentError), parent(s):
        pytest.fail("No second parent controller")
    with pytest.raises(GPUCurrentError), f.recover(s):
        pytest.fail("No Known parent")
    assert s["parent_controls"]["dispatched"] == 1
    assert 34 not in s["pin_fixture"]["native"].state["calls"]


@pytest.mark.parametrize("retained", ["pin-known"], indirect=True)
@pytest.mark.parametrize("during_get", [False, True])
def test_initial_all_member_owned_revocation_before_and_after_reopen(
    ready, monkeypatch, during_get
):
    s = ready
    with parent(s) as control:
        control.stop()
    borrower = s["member_refs"][-1]["binding"]["target_sha256"]
    inspect = s["remote"].inspect
    revoked = [not during_get]

    def current(ref, operation, phase):
        v = inspect(ref, operation, phase)
        if revoked[0] and ref["target_sha256"] == borrower:
            v["ownership_current"] = False
        return v

    monkeypatch.setattr(s["remote"], "inspect", current)
    s["pin_fixture"]["state"]["race"] = lambda: revoked.__setitem__(0, True)
    before = s["pin_fixture"]["state"]["calls"].count(7)
    with pytest.raises(GPUCurrentError), f.recover(s):
        pytest.fail("All current members required")
    assert s["pin_fixture"]["state"]["calls"].count(7) == before + int(during_get)
    assert 34 not in s["pin_fixture"]["native"].state["calls"]


@pytest.mark.parametrize("retained", ["pin-known"], indirect=True)
def test_borrower_original_dispatch_blocks_initial_parent_before_effect(ready):
    from gpu_platform_agent import runtime_bootstrap as bootstrap
    from gpu_platform_agent.runtime_dispatch_journal import SignedDispatchJournal, binding, contract

    s = ready
    ref = s["member_refs"][-1]
    _, key, native, _ = bootstrap.load(ref["directory"], ref["bootstrap_sha256"])
    with SignedDispatchJournal(
        ref["directory"],
        binding(native.target, native.custody_sha256),
        key,
        contract=contract,
        create=False,
    ) as j:
        j.append(
            "Dispatch",
            contract.operation_id(j.binding, "kill"),
            dict(operation="kill", target_sha256=native.target.sha256),
        )
    with pytest.raises(GPUCurrentError), parent(s):
        pytest.fail("No native cleanup grant from partial install")
    assert s["parent_controls"]["dispatched"] == 0


@pytest.mark.parametrize("retained", ["pin-known"], indirect=True)
def test_control_policy_change_cannot_enable_normal_dispatch(ready):
    s = ready
    with parent(s) as control:
        control.graph.installation_control_only = False
        with pytest.raises(GPUCurrentError):
            control.stop()
        with pytest.raises(GPUCurrentError):
            control.graph.dispatch_all("kill")
    assert s["parent_controls"]["dispatched"] == 0


@pytest.mark.parametrize("retained", ["pin-known"], indirect=True)
@pytest.mark.parametrize("when", ["before", "intent", "effect"])
def test_initial_parent_all_member_revocation_retains_unknown_without_reissue(
    ready, monkeypatch, when
):
    s = ready
    inspect = s["remote"].inspect
    borrower = s["member_refs"][-1]["binding"]["target_sha256"]

    def revoked(ref, operation, phase):
        value = inspect(ref, operation, phase)
        intent = "parent_stop" in s["s"]["s1"].host_read()["operations"]
        effect = s["parent_controls"]["dispatched"] > 0
        if ref["target_sha256"] == borrower and (
            when == "before" or (when == "intent" and intent) or (when == "effect" and effect)
        ):
            value["permission_current"] = False
        return value

    if when == "before":
        monkeypatch.setattr(s["remote"], "inspect", revoked)
        with pytest.raises(GPUCurrentError), parent(s):
            pytest.fail("No initial current permission")
    else:
        with parent(s) as control:
            monkeypatch.setattr(s["remote"], "inspect", revoked)
            with pytest.raises(GPUCurrentError):
                control.stop()
    assert s["parent_controls"]["dispatched"] == int(when == "effect")
    state = s["s"]["s1"].host_read()["operations"].get("parent_stop")
    assert state is None if when == "before" else state["response"] is None
    assert 34 not in s["pin_fixture"]["native"].state["calls"]


@pytest.mark.parametrize("retained", ["pin-known"], indirect=True)
@pytest.mark.parametrize("loss", ["intent", "native", "result"])
def test_initial_root_unknown_after_parent_never_reopened_or_reexecuted(ready, monkeypatch, loss):
    s = ready
    with parent(s) as control:
        control.stop()
    with f.recover(s) as control:
        if loss == "intent":
            control._append("HostRootDetachIntent")
        else:
            if loss == "native":
                s["pin_fixture"]["native"].state["loss"] = True
            else:
                append = control.journal.host_root_detach_event

                def lost(plan, actor, proof, phase, answer=None):
                    if phase.endswith("Result"):
                        raise OSError("TEST response not published")
                    return append(plan, actor, proof, phase, answer)

                monkeypatch.setattr(control.journal, "host_root_detach_event", lost)
            with pytest.raises(GPUCurrentError):
                control.detach()
    before = (
        tuple(s["pin_fixture"]["state"]["calls"]),
        tuple(s["pin_fixture"]["native"].state["calls"]),
    )
    with pytest.raises(GPUCurrentError), f.recover(s):
        pytest.fail("Existing Unknown cannot reopen an original control")
    assert before == (
        tuple(s["pin_fixture"]["state"]["calls"]),
        tuple(s["pin_fixture"]["native"].state["calls"]),
    )


@pytest.mark.parametrize("retained", ["pin-known"], indirect=True)
def test_signed_borrower_dispatch_during_last_slow_pid1_check_denied_before_parent_intent(ready):
    from gpu_platform_agent.runtime_dispatch_journal import contract

    s = ready
    with parent(s) as control:
        # The graph already owns each original journal/lease. Advance ONLY the
        # TEST signed borrower head; no native effect or SQL alteration.
        borrower = control.graph.nodes[s["member_refs"][-1]["binding"]["target_sha256"]]
        j = borrower.handler.authority.journal
        called = [False]

        def slow():
            if not called[0]:
                called[0] = True
                j.append(
                    "Dispatch",
                    contract.operation_id(j.binding, "kill"),
                    dict(operation="kill", target_sha256=j.binding["target_sha256"]),
                )

        s["parent_controls"]["central_hook"] = slow
        with pytest.raises(GPUCurrentError):
            control.stop()
    assert called[0]
    assert s["parent_controls"]["dispatched"] == 0
    assert "parent_stop" not in s["s"]["s1"].host_read()["operations"]


@pytest.mark.parametrize("retained", ["pin-known"], indirect=True)
@pytest.mark.parametrize("change", ["root-program", "borrower-boundary"])
def test_late_signed_kernel_history_not_adopted_during_parent_current_io(ready, change):
    import copy

    from gpu_platform_evidence import digest
    from gpu_platform_evidence import runtime_gpu_boundary as boundary

    s = ready
    with parent(s) as control:
        g = control.graph
        root = g.root_node.handler.authority.journal
        root_entry = root.state()["gpu_kernel_boundary"]
        called = [False]

        def slow():
            if called[0]:
                return
            called[0] = True
            if change == "root-program":
                j = root
                kind = "GPUKernelProgram"
                payload = dict(
                    attempt_sha256=digest(root_entry["attempt"]),
                    program=root_entry["link"]["program"],
                )
            else:
                j = g.nodes[
                    s["member_refs"][-1]["binding"]["target_sha256"]
                ].handler.authority.journal
                kind = "GPUKernelAttempt"
                payload = copy.deepcopy(root_entry["attempt"])
                payload["target_sha256"] = j.binding["target_sha256"]
                payload["pin_destination"]["leaf"] = "gpu_root_" + digest(j.binding)
            j.append(kind, boundary.record_id(j.binding, kind, payload), payload)

        s["parent_controls"]["central_hook"] = slow
        with pytest.raises(GPUCurrentError):
            control.stop()
    assert called[0] and s["parent_controls"]["dispatched"] == 0
    assert "parent_stop" not in s["s"]["s1"].host_read()["operations"]
