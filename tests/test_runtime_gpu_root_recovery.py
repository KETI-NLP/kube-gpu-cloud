"""Original signed custody/SQLite, TEST host/PID1/BPF. Not actual GPU return."""

import os
from concurrent.futures import ThreadPoolExecutor

import pytest
import test_runtime_gpu_root_detach as f
from gpu_platform_agent import runtime_gpu_owned as owned
from gpu_platform_agent.runtime_gpu_app_cleanup import cleanup_apps
from gpu_platform_agent.runtime_gpu_current import GPUCurrentError
from gpu_platform_agent.runtime_gpu_parent_stop import OriginalGPUParentStop
from gpu_platform_agent.runtime_gpu_root_detach import OriginalGPURootDetach, recorded_root_detach
from gpu_platform_agent.runtime_gpu_root_recovery import restore_root_detach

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


def stopped(s):
    with f.restore(s) as graph:
        cleanup_apps(graph)
        parent = OriginalGPUParentStop(graph, s["parent_manager"])
        try:
            assert parent.stop()["parent_stop_job_done"]
        finally:
            parent.close()
    assert all(g.fd is None for g in s["flags"]["groups"])


def recover(s):
    return restore_root_detach(
        s["s"]["s1"],
        s["s"]["host_plan"],
        actor=s["actor"],
        permission_remotes={r["binding"]["target_sha256"]: s["remote"] for r in s["member_refs"]},
        clock=s["s"]["factory"]["clock"],
        link_pin_port=s["pin_fixture"]["port"],
    )


@pytest.mark.parametrize("retained", ["pin-ready"], indirect=True)
def test_closed_owner_session_parent_gone_restores_only_original_detach_once(ready, monkeypatch):
    s = ready
    stopped(s)
    original = owned.CgroupHandle

    class NoParent(original):
        def __init__(self, group, identity):
            assert group == "/", "No vanished parent inspection or adoption"
            super().__init__(group, identity)

    monkeypatch.setattr(owned, "CgroupHandle", NoParent)
    before = s["pin_fixture"]["state"]["calls"].count(7)
    with recover(s) as control:
        assert s["pin_fixture"]["state"]["calls"].count(7) == before + 1
        for node in control.graph.nodes.values():
            h = node.handler
            for op in ("state", "create", "start", "device-allow", "kill"):
                with pytest.raises(ValueError):
                    h.authority.current_reader(h.native.target, op)
            assert h.authority.gpu_allocation_issuer is h.authority.gpu_host_admission is None
        with pytest.raises(GPUCurrentError):
            control.graph.dispatch_all("kill")
        with ThreadPoolExecutor(max_workers=4) as pool:
            answers = list(pool.map(lambda _: control.detach(), range(8)))
        assert sum(v["native_invoked"] for v in answers) == 1
        assert all(
            not v["physical_release_verified"] and not v["settlement_authorized"] for v in answers
        )
    assert s["pin_fixture"]["native"].state["calls"].count(34) == 1
    assert s["parent_controls"]["dispatched"] == 1
    assert all(g.fd is None for g in s["flags"]["groups"])
    assert not recorded_root_detach(s["s"]["s1"], s["s"]["host_plan"])["native_invoked"]
    # Known is historical metadata; not a second cleanup/attachment recovery.
    before = s["pin_fixture"]["state"]["calls"].count(7)
    with pytest.raises(GPUCurrentError), recover(s):
        pytest.fail("Known result cannot acquire another native control")
    assert s["pin_fixture"]["state"]["calls"].count(7) == before


@pytest.mark.parametrize("retained", ["pin-ready"], indirect=True)
@pytest.mark.parametrize("loss", ["intent", "native", "result"])
def test_new_owner_never_retries_existing_unknown_root_effect(ready, monkeypatch, loss):
    s = ready
    with f.restore(s) as graph:
        cleanup_apps(graph)
        parent = OriginalGPUParentStop(graph, s["parent_manager"])
        try:
            parent.stop()
            control = OriginalGPURootDetach(parent)
            j = s["s"]["s1"]
            if loss == "intent":
                control._append("HostRootDetachIntent")
            else:
                if loss == "native":
                    s["pin_fixture"]["native"].state["loss"] = True
                else:
                    append = j.host_root_detach_event

                    def lost(plan, operator, proof, phase, answer=None):
                        if phase.endswith("Result"):
                            raise OSError("TEST original result not published")
                        return append(plan, operator, proof, phase, answer)

                    monkeypatch.setattr(j, "host_root_detach_event", lost)
                with pytest.raises(GPUCurrentError):
                    control.detach()
        finally:
            parent.close()
    counts = (
        tuple(s["pin_fixture"]["state"]["calls"]),
        tuple(s["pin_fixture"]["native"].state["calls"]),
    )
    with pytest.raises(GPUCurrentError), recover(s):
        pytest.fail("Unknown must not reopen or detach")
    assert counts == (
        tuple(s["pin_fixture"]["state"]["calls"]),
        tuple(s["pin_fixture"]["native"].state["calls"]),
    )


@pytest.mark.parametrize("retained", ["pin-ready"], indirect=True)
@pytest.mark.parametrize("during_get", [False, True])
def test_all_member_central_owned_revocation_before_and_after_slow_get(
    ready, monkeypatch, during_get
):
    s = ready
    stopped(s)
    native = s["pin_fixture"]
    inspect = s["remote"].inspect
    # Last/borrowed member revocation, not merely the installing root's mask.
    borrower = s["member_refs"][-1]["binding"]["target_sha256"]
    revoked = [not during_get]

    def current(ref, operation, phase):
        value = inspect(ref, operation, phase)
        if revoked[0] and ref["target_sha256"] == borrower:
            value["ownership_current"] = False
        return value

    monkeypatch.setattr(s["remote"], "inspect", current)
    native["state"]["race"] = lambda: revoked.__setitem__(0, True)
    before = native["state"]["calls"].count(7)
    with pytest.raises(GPUCurrentError), recover(s):
        pytest.fail("All-member current Owned required")
    assert native["state"]["calls"].count(7) == before + int(during_get)
    assert 34 not in native["native"].state["calls"]
    assert "root_detach" not in s["s"]["s1"].host_read()["operations"]
    assert all(g.fd is None for g in s["flags"]["groups"])
    if during_get:
        with pytest.raises(OSError):
            os.fstat(native["state"]["obtained"][-1])  # Failed candidate FD, not pin unlink.


@pytest.mark.parametrize("retained", ["pin-ready"], indirect=True)
def test_root_recovery_cannot_precede_known_parent_result(ready):
    s = ready
    counts = list(s["pin_fixture"]["state"]["calls"])
    with pytest.raises(GPUCurrentError), recover(s):
        pytest.fail("No parent result")
    assert counts == s["pin_fixture"]["state"]["calls"]


@pytest.mark.parametrize("retained", ["pin-ready"], indirect=True)
@pytest.mark.parametrize("change", ["raw-head", "inode", "actor-boot", "mode"])
def test_original_custody_head_inode_boot_and_mode_cannot_be_adopted(ready, monkeypatch, change):
    s = ready
    stopped(s)
    if change == "raw-head":
        # A valid signed new intent in an otherwise empty borrower journal
        # cannot replace the fixed head. Only TEST local raw; no native effect,
        # central DB edit or historical pilot raw replacement.
        from gpu_platform_agent import runtime_bootstrap as bootstrap

        ref = s["member_refs"][-1]
        _, key, native, _ = bootstrap.load(ref["directory"], ref["bootstrap_sha256"])
        from gpu_platform_agent.runtime_dispatch_journal import (
            SignedDispatchJournal,
            binding,
            contract,
        )

        with SignedDispatchJournal(
            ref["directory"],
            binding(native.target, native.custody_sha256),
            key,
            contract=contract,
            create=False,
        ) as journal:
            before = journal.state()
            journal.append(
                "Dispatch",
                contract.operation_id(journal.binding, "kill"),
                dict(operation="kill", target_sha256=native.target.sha256),
            )
            assert journal.state()["head"] != before["head"]
    elif change == "inode":
        port = s["pin_fixture"]["port"]
        from pathlib import Path

        path = Path(port.directory) / port.leaf
        path.rename(path.with_name("historical-original"))
        path.touch(mode=0o600)  # TEST ordinary temp file, never actual bpffs.
    elif change == "actor-boot":
        from dataclasses import replace

        s["flags"]["controller"] = replace(
            s["actor"], boot_id="ffffffff-ffff-4fff-8fff-ffffffffffff"
        )
    else:
        with recover(s) as control:
            control.graph.root_control_only = False
            with pytest.raises(GPUCurrentError):
                control.detach()
        assert 34 not in s["pin_fixture"]["native"].state["calls"]
        return
    with pytest.raises(GPUCurrentError), recover(s):
        pytest.fail("Original custody changed")
    assert 34 not in s["pin_fixture"]["native"].state["calls"]
