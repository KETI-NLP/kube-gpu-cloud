"""First CPU OS capture/journal tests: local PG/ELF, explicit OS/kernel fixtures."""

import os
from dataclasses import replace

import pytest
import test_runtime_sandbox_deadline_install as install
from gpu_platform_agent import runtime_sandbox_kernel as k
from gpu_platform_agent.runtime_handler import RuntimeHandlerError
from gpu_platform_evidence import runtime_dispatch as contract
from test_runtime_permission_api import counts
from test_runtime_sandbox_member import placement_case as placement_case
from test_runtime_sandbox_member import registry_case as registry_case
from test_runtime_sandbox_member import sandbox as sandbox

elf = install.elf
base = install.base
setup = install.setup


def test_first_capture_keeps_original_group_FD_until_custody_owns_duplicate(setup, monkeypatch):
    s = setup
    with install.first.caller(s) as (original, scope):
        handler, _ = install.create(s, original, scope)
        handler.install_deadline("anchor")

        def initialize(self, reader, snapshot, *, group_fd):
            assert os.fstat(group_fd).st_ino > 0  # Still inside ORIGINAL opened context.
            self.retained_group_fd = group_fd

        monkeypatch.setattr(k._SandboxKernelCustody, "__init__", initialize)
        held = k.SandboxDeadlineAnchorCustody.capture(s["reader"], "01" * 16)
        assert held.retained_group_fd > 2
        with pytest.raises(OSError):
            os.fstat(held.retained_group_fd)  # Only this TEST constructor skipped duplication.


def test_first_capture_signed_before_success_same_handles_transfer_then_restart(h, setup):
    s = setup
    before = counts(h)
    with install.first.caller(s) as (original, scope):
        handler, receipt = install.create(s, original, scope)
        handler.install_deadline("anchor")
        state = handler.authority.journal.state()
        assert state["operations"]["deadline-anchor"]["kernel_identity_required"] is True
        assert state["operations"]["deadline-anchor"]["exit_code"] == 0
        assert "deadline_kernel" not in state
        held = handler.authority.sandbox_anchor_custody
        kernel, group = held.anchor, held.group
        assert state["deadline_anchor"] == held.original.record()
        assert s["kernel_fixture"]["captures"] == 1
        handler.install_deadline("timer")
        current = handler.authority.journal.state()
        custody = handler.authority.sandbox_kernel_custody
        assert custody.anchor is kernel and custody.group is group
        assert held.anchor is held.group is None
        assert current["deadline_kernel"] == custody.original.record()
        assert current["operations"]["deadline-timer"]["kernel_identity_required"] is True
        assert len(s["kernel_fixture"]["handles"]) == 2
        history = handler.authority.journal.bundle()
        kinds = [r["body"]["kind"] for r in history["records"]]
        assert kinds == [
            "Dispatch",
            "Observation",
            "SandboxDeadlineAnchor",
            "Receipt",
            "Dispatch",
            "Observation",
            "SandboxDeadlineKernel",
            "Receipt",
        ]
        for role in ("anchor", "timer"):
            assert not handler.install_deadline(role)["native_invoked"]
        assert handler.authority.journal.bundle() == history
        with pytest.raises(RuntimeHandlerError):
            handler.invoke("create")  # Kernel/OS metadata never creates independent grant.
        handler.authority.close()
        assert kernel.closed and group.closed
        with install.restored(s, receipt) as retained:
            assert (
                retained.installer.launch_gate().kernel_custody.original.record()
                == current["deadline_kernel"]
            )
            assert retained.authority.journal.bundle() == history
            assert s["kernel_fixture"]["captures"] == 1
    assert counts(h) == before and len(s["unit_calls"]) == 2
    assert install.first.calls(s["root"]) == []


@pytest.mark.parametrize("mode", ["same", "exit", "pid_reuse", "group_replaced"])
def test_anchor_known_restart_timer_uses_only_signed_original_never_recaptures(
    setup, monkeypatch, mode
):
    s = setup
    with install.first.caller(s) as (original, scope):
        handler, receipt = install.create(s, original, scope)
        handler.install_deadline("anchor")
        history = handler.authority.journal.bundle()
        handler.authority.close()

        def no_capture(*_):
            raise AssertionError("TEST restore must not call first-effect capture")

        monkeypatch.setattr(k.SandboxDeadlineAnchorCustody, "capture", no_capture)
        if mode == "exit":
            s["kernel_fixture"]["live"] = False
        elif mode == "pid_reuse":
            s["kernel_fixture"]["anchor"] = replace(s["kernel_fixture"]["anchor"], start_ticks=124)
        elif mode == "group_replaced":
            s["kernel_fixture"]["group"] = replace(s["kernel_fixture"]["group"], inode=20)
        with install.restored(s, receipt) as retained:
            if mode == "same":
                assert retained.install_deadline("timer")["native_invoked"]
                assert len(s["unit_calls"]) == 2
                assert (
                    retained.authority.journal.state()["deadline_anchor"]
                    == history["records"][2]["body"]["payload"]
                )
            else:
                with pytest.raises(RuntimeHandlerError):
                    retained.install_deadline("timer")
                assert len(s["unit_calls"]) == 1
                assert retained.authority.journal.bundle() == history
        assert s["kernel_fixture"]["captures"] == 1


@pytest.mark.parametrize("stage", ["SandboxDeadlineAnchor", "SandboxDeadlineKernel"])
@pytest.mark.parametrize("committed", [False, True])
def test_kernel_publication_loss_keeps_original_unit_unresolved_no_retry_effect(
    setup, monkeypatch, stage, committed
):
    s = setup
    role = "anchor" if stage == "SandboxDeadlineAnchor" else "timer"
    with install.first.caller(s) as (original, scope):
        handler, receipt = install.create(s, original, scope)
        if role == "timer":
            handler.install_deadline("anchor")
        append = handler.authority.journal.append

        def loss(kind, *args):
            if kind == stage:
                if committed:
                    append(kind, *args)
                raise OSError("TEST kernel publication reply lost")
            return append(kind, *args)

        with monkeypatch.context() as patch:
            patch.setattr(handler.authority.journal, "append", loss)
            with pytest.raises(RuntimeHandlerError):
                handler.install_deadline(role)
        state = handler.authority.journal.state()
        assert state["operations"]["deadline-" + role]["exit_code"] is None
        assert (
            ("deadline_anchor" if role == "anchor" else "deadline_kernel") in state
            if committed
            else ("deadline_anchor" if role == "anchor" else "deadline_kernel") not in state
        )
        history = handler.authority.journal.bundle()
        effects = len(s["unit_calls"])
        handler.authority.close()
        with install.restored(s, receipt, recovery_only=True) as retained:
            with pytest.raises(RuntimeHandlerError):
                retained.install_deadline(role)
            assert retained.authority.journal.bundle() == history
            assert len(s["unit_calls"]) == effects
            retained.stop_deadline(role)
            assert (
                retained.authority.journal.state()["operations"]["deadline-stop-" + role][
                    "exit_code"
                ]
                == 0
            )
            assert s["kernel_fixture"]["captures"] == 1
    assert install.first.calls(s["root"]) == []


@pytest.mark.parametrize(
    "mode", ["capture_failure", "revoked_after_capture", "process_exit_after_capture"]
)
def test_capture_failure_or_post_capture_revocation_has_no_success_receipt_or_rebase(
    setup, monkeypatch, mode
):
    s = setup
    original_capture = k.SandboxDeadlineAnchorCustody.capture

    def capture(*args):
        if mode == "capture_failure":
            raise k.SandboxKernelError()
        held = original_capture(*args)
        if mode == "revoked_after_capture":
            s["state"][0] = replace(s["state"][0], permission_current=False)
        else:
            s["kernel_fixture"]["live"] = False
        return held

    monkeypatch.setattr(k.SandboxDeadlineAnchorCustody, "capture", capture)
    with install.first.caller(s) as (original, scope):
        handler, _ = install.create(s, original, scope)
        with pytest.raises(RuntimeHandlerError):
            handler.install_deadline("anchor")
        state = handler.authority.journal.state()
        assert state["operations"]["deadline-anchor"]["exit_code"] is None
        assert state["operations"]["deadline-anchor"]["invocations"] == {"anchor": "01" * 16}
        assert len(s["unit_calls"]) == 1 and install.first.calls(s["root"]) == []
        handler.authority.close()
        assert all(h.closed for h in s["kernel_fixture"]["handles"])


def test_marker_requires_original_anchor_before_receipt_and_full_kernel_before_timer_receipt(
    setup, monkeypatch
):
    s = setup
    with install.first.caller(s) as (original, scope):
        handler, _ = install.create(s, original, scope)
        journal = handler.authority.journal
        append = journal.append

        def omit_anchor(kind, *args):
            if kind == "SandboxDeadlineAnchor":
                return journal.state()  # TEST swallowed publication must not be success.
            return append(kind, *args)

        with monkeypatch.context() as patch:
            patch.setattr(journal, "append", omit_anchor)
            with pytest.raises(RuntimeHandlerError):
                handler.install_deadline("anchor")
        assert journal.state()["operations"]["deadline-anchor"]["exit_code"] is None
        raw = handler.authority.sandbox_anchor_custody.original.record()
        journal.append(
            "SandboxDeadlineAnchor", contract.anchor_record_id(journal.binding, raw), raw
        )
        # Explicit TEST completion of original missing receipt, never product repair SQL.
        handler.installer._append(
            "Receipt",
            "deadline-anchor",
            {"operation": "deadline-anchor", "exit_code": 0, "invocations": {"anchor": "01" * 16}},
        )

        def omit_kernel(kind, *args):
            if kind == "SandboxDeadlineKernel":
                return journal.state()
            return append(kind, *args)

        with monkeypatch.context() as patch:
            patch.setattr(journal, "append", omit_kernel)
            with pytest.raises(RuntimeHandlerError):
                handler.install_deadline("timer")
        assert journal.state()["operations"]["deadline-timer"]["exit_code"] is None
        assert "deadline_kernel" not in journal.state()
        with pytest.raises(RuntimeHandlerError):
            handler.invoke("create")


def test_anchor_contract_no_timer_invention_and_closed_roundtrip(setup):
    s = setup
    with install.first.caller(s) as (original, scope):
        handler, _ = install.create(s, original, scope)
        handler.install_deadline("anchor")
        raw = handler.authority.journal.state()["deadline_anchor"]
        assert "timer_invocation" not in raw
        assert k.SandboxAnchorSnapshot.from_record(raw).record() == raw
        with pytest.raises(k.SandboxKernelError):
            k.SandboxAnchorSnapshot.from_record(raw | {"timer_invocation": "02" * 16})
