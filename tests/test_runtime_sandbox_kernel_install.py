"""Existing signed journal/fresh PG tests; unit/kernel/native rights are fixtures."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import pytest
import test_runtime_sandbox_deadline_install as install
from gpu_platform_agent import runtime_sandbox_kernel as k
from gpu_platform_agent.runtime_cri_peer import ShimIdentity
from gpu_platform_agent.runtime_handler import RuntimeHandlerError
from gpu_platform_agent.systemd_deadline_install import DeadlineInstallError
from gpu_platform_evidence import digest
from gpu_platform_evidence import runtime_dispatch as contract
from test_runtime_permission_api import counts
from test_runtime_sandbox_member import placement_case as placement_case
from test_runtime_sandbox_member import registry_case as registry_case
from test_runtime_sandbox_member import sandbox as sandbox

elf = install.elf
base = install.base
os_setup = install.setup


@pytest.fixture
def setup(os_setup, monkeypatch):
    s = os_setup
    anchor = ShimIdentity(
        100,
        1,
        123,
        s["target"].scope.boot_id,
        0,
        0,
        s["plan"].anchor_sha256,
        "/system.slice/" + s["plan"].service,
        ((1, 2), (3, 4), (5, 6)),
    )
    original = k.SandboxKernelSnapshot(
        s["plan"].sha256,
        s["target"].sha256,
        "01" * 16,
        "02" * 16,
        anchor,
        k.CgroupIdentity(17, 19, 0, 0, 0o40755),
    )
    live = [True]

    class Held:
        def __init__(self, pin):
            self.pin = pin
            self.closed = False

        def inspect(self):
            if self.closed or not live[0]:
                raise OSError("TEST original lost; no numeric adoption")
            return self.pin

        def close(self):
            self.closed = True

    monkeypatch.setattr(k, "KernelProcessHandle", Held)
    monkeypatch.setattr(k, "CgroupHandle", lambda _group, pin: Held(pin))
    monkeypatch.setattr(
        k.ShimIdentity, "inspect_kernel", lambda _pid: replace(anchor, pid=1, parent_pid=0)
    )
    s.update(kernel_original=original, kernel_live=live)
    return s


def started(s):
    return install.first.caller(s)


def legacy_install(handler):
    """Seed explicit PRE-v341 unit history, not a production profile switch.

    These v340 manual-snapshot tests cover retained old journals. New production
    CPU installs always capture; no opt-out or positive provider is added.
    """
    installer = handler.installer
    for role, command in zip(
        ("anchor", "timer"), installer.plan.commands(installer.clock()), strict=True
    ):
        operation = "deadline-" + role
        installer._append(
            "Dispatch",
            operation,
            {
                "operation": operation,
                "target_sha256": installer.plan.target.sha256,
                "plan_sha256": installer.plan_sha256,
                "command_sha256": digest(command),
            },
        )
        installer.run(command)  # TEST adapter, not actual systemd.
        pin = installer.reader.identity(
            installer.plan.service if role == "anchor" else installer.plan.timer
        )
        installer._append(
            "Observation", operation, {"operation": operation, "invocations": {role: pin}}
        )
        installer._append(
            "Receipt",
            operation,
            {"operation": operation, "exit_code": 0, "invocations": {role: pin}},
        )


def test_same_signed_journal_once_32_competitors_restore_mandatory_original_kernel(h, setup):
    s = setup
    before = counts(h)
    with started(s) as (original, scope):
        handler, receipt = install.create(s, original, scope)
        legacy_install(handler)
        history = handler.authority.journal.bundle()
        with ThreadPoolExecutor(max_workers=8) as workers:
            values = list(
                workers.map(
                    lambda _: handler.installer.retain_kernel_custody(s["kernel_original"]),
                    range(32),
                )
            )
        assert all(v == s["kernel_original"].record() for v in values)
        current = handler.authority.journal.bundle()
        assert current["records"][:-1] == history["records"]
        assert current["records"][-1]["body"]["kind"] == "SandboxDeadlineKernel"
        assert (
            handler.installer.launch_gate().kernel_custody
            is handler.authority.sandbox_kernel_custody
        )
        with pytest.raises(RuntimeHandlerError):
            handler.invoke("create")  # Still no independent native deadline bit.
        assert install.first.calls(s["root"]) == []
        held = handler.authority.sandbox_kernel_custody
        handler.authority.close()
        assert held.anchor is held.group is None
        with install.restored(s, receipt) as retained:
            assert retained.authority.journal.bundle() == current
            gate = retained.installer.launch_gate()
            assert gate.kernel_custody.original == s["kernel_original"]
            s["kernel_live"][0] = False
            with pytest.raises(DeadlineInstallError):
                retained.installer.launch_gate()
            with pytest.raises(RuntimeHandlerError):
                retained.invoke("create")
            assert retained.authority.journal.bundle() == current
    assert counts(h) == before and len(s["unit_calls"]) == 2


@pytest.mark.parametrize("when", ["before", "after"])
def test_publication_loss_same_record_retry_no_second_genesis_or_adoption(setup, when):
    s = setup
    with started(s) as (original, scope):
        handler, _ = install.create(s, original, scope)
        legacy_install(handler)
        journal = handler.authority.journal
        old = journal.append

        def append(kind, *args):
            if kind == "SandboxDeadlineKernel":
                if when == "after":
                    old(kind, *args)
                raise OSError("TEST publication response lost")
            return old(kind, *args)

        journal.append = append
        with pytest.raises(DeadlineInstallError):
            handler.installer.retain_kernel_custody(s["kernel_original"])
        assert ("deadline_kernel" in journal.state()) is (when == "after")
        journal.append = old
        assert (
            handler.installer.retain_kernel_custody(s["kernel_original"])
            == s["kernel_original"].record()
        )
        assert (
            sum(r["body"]["kind"] == "SandboxDeadlineKernel" for r in journal.bundle()["records"])
            == 1
        )
        before = journal.bundle()
        with pytest.raises(DeadlineInstallError):
            handler.installer.retain_kernel_custody(
                replace(
                    s["kernel_original"],
                    anchor=replace(s["kernel_original"].anchor, start_ticks=124),
                )
            )
        assert journal.bundle() == before


@pytest.mark.parametrize("mode", ["before_units", "create", "revoked", "old_gate"])
def test_original_capture_requires_known_units_current_auth_and_cannot_retrofit_after_effect(
    setup, mode
):
    s = setup
    with started(s) as (original, scope):
        handler, _ = install.create(s, original, scope)
        if mode != "before_units":
            legacy_install(handler)
        if mode == "create":
            s["state"][0] = replace(s["state"][0], independent_deadline_current=True)
            handler.invoke("create")
        elif mode == "revoked":
            s["state"][0] = replace(s["state"][0], permission_current=False)
        elif mode == "old_gate":
            stale = handler.installer.launch_gate()
            handler.installer.retain_kernel_custody(s["kernel_original"])
            handler.authority.native_deadline_gate = stale
            with handler.authority.lease(s["target"], "create") as lease:
                with pytest.raises(install.RuntimeDispatchError):
                    lease.current_launch()
            return
        history = handler.authority.journal.bundle()
        with pytest.raises(DeadlineInstallError):
            handler.installer.retain_kernel_custody(s["kernel_original"])
        assert handler.authority.journal.bundle() == history


def test_signed_contract_rejects_duplicate_wrong_scope_before_units_and_unknown_fields(setup):
    s = setup
    with started(s) as (original, scope):
        handler, _ = install.create(s, original, scope)
        journal = handler.authority.journal
        raw = s["kernel_original"].record()
        with pytest.raises(ValueError):
            journal.append(
                "SandboxDeadlineKernel", contract.kernel_record_id(journal.binding, raw), raw
            )
        legacy_install(handler)
        for value in [
            raw | {"physical_release_verified": True},
            raw | {"target_sha256": "f" * 64},
            raw | {"service_invocation": "07" * 16},
        ]:
            with pytest.raises(ValueError):
                journal.append(
                    "SandboxDeadlineKernel",
                    contract.kernel_record_id(journal.binding, value),
                    value,
                )
        handler.installer.retain_kernel_custody(s["kernel_original"])
        before = journal.bundle()
        with pytest.raises(ValueError):
            journal.append(
                "SandboxDeadlineKernel", contract.kernel_record_id(journal.binding, raw), raw
            )
        assert journal.bundle() == before
