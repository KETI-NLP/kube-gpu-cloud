"""Actual local PG/API/CPU signed references; Root/OS/native positives TEST.

No actual pause/GPU/physical return/fence or Credit settlement acceptance.
"""

import os
import threading
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import asdict, replace
from types import SimpleNamespace

import pytest
import test_runtime_sandbox_host_reference as cpu
from gpu_platform_agent import runtime_host_owned_command as command
from gpu_platform_agent.runtime_handler import RuntimeHandlerError
from gpu_platform_agent.runtime_native_fd_custody import OriginalNativeCustodian
from gpu_platform_evidence import canonical, digest
from test_administration import OPERATOR, membership
from test_runtime_permission_api import counts

elf = cpu.elf
base = cpu.base
setup = cpu.setup
placement_case = cpu.placement_case
registry_case = cpu.registry_case
sandbox = cpu.sandbox
original = cpu.original


@pytest.fixture
def partial_cpu(original, tmp_path, monkeypatch, request):
    s = original
    handler, receipt, ref = cpu.publish(s)
    stage = getattr(request, "param", "created")
    if stage != "published":
        cpu.installed.deadline.install(handler)
    if stage == "unknown-create":
        append = handler.authority.journal.append

        def lost(kind, *args):
            if kind == "Receipt" and args[-1].get("operation") == "create":
                raise OSError("TEST original CPU receipt lost")
            return append(kind, *args)

        with monkeypatch.context() as fault:
            fault.setattr(handler.authority.journal, "append", lost)
            with pytest.raises(RuntimeHandlerError):
                handler.invoke("create")
    elif stage == "created":
        handler.invoke("create")
        assert handler.authority.journal.state()["operations"]["create"]["exit_code"] == 0
    before = deepcopy(handler.authority.journal.state())
    handler.authority.close()
    actor = replace(cpu.actor(s), cgroup="/system.slice/TEST-original-owned-recovery.service")
    s["current_fixture"]["controller"] = actor
    token = tmp_path / "TEST-partial-operator-token"
    token.write_text("TEST-unused-transport-token")
    token.chmod(0o600)
    manager = s["installation"].manager
    value = dict(
        profile=command.PROFILE,
        startup=dict(
            journal=s["s1"].read_view_args,
            manager={
                k: getattr(manager, k) for k in ("manager_sha256", "library", "library_sha256")
            },
            daemon=s["s1"].host_read()["operations"]["daemon"]["request"],
        ),
        actor=asdict(actor),
        expected_snapshot_sha256=digest(s["s1"].host_read()),
        permissions=dict(
            origin="http://127.0.0.1",
            kind="allocation",
            token_file=str(token),
            ca_file=None,
            ca_sha256=None,
            connect_address=None,
        ),
    )
    parent = object.__new__(OriginalNativeCustodian)
    parent.pid, parent.lock = os.getpid(), threading.RLock()
    parent.custody, parent.s1_pin = SimpleNamespace(actor=actor), s["s1"].read_view_pin
    parent.held = parent.record = parent.cleanup_receipt = None
    parent.retired = False
    # Only original producer exit/pre-effect ownership is TEST here. Actual
    # S1/CPU bootstrap, native/central rights and existing cleanup stay intact.
    parent.owned_declaration = lambda: value
    parent.cleanup_snapshot = lambda: s["s1"].host_read()
    monkeypatch.setattr(command, "KernelProcessHandle", cpu.installed.current.KernelProcessHandle)
    monkeypatch.setattr(command, "now", lambda: s["now"])
    monkeypatch.setattr(command, "RuntimePermissionRemote", lambda *_a, **_k: s["remote"])
    from gpu_platform_agent import runtime_sandbox_host_recovery as module

    original_restore = module.restore_owned_sandbox

    @contextmanager
    def restored(*args, **kwargs):
        with original_restore(*args, **kwargs) as owner:
            owner.runtime.handler.installer.run = s["run"]  # Existing TEST systemd port.
            yield owner

    monkeypatch.setattr(module, "restore_owned_sandbox", restored)
    return s, parent, value, before, receipt, stage


@pytest.mark.parametrize(
    "partial_cpu", ["published", "deadlines", "created", "unknown-create"], indirect=True
)
def test_original_CPU_only_cleanup_never_fabricates_GPU_inventory_or_pair(partial_cpu, h):
    s, parent, _, before, receipt, stage = partial_cpu
    host, accounting = s["s1"].host_read(), counts(h)
    assert "gpu_references" not in host["operations"]
    assert parent.seal_original_inventory() == "NoOriginalGPUInventory"
    assert s["s1"].host_read() == host
    if stage == "unknown-create":
        with pytest.raises(ValueError):
            command.execute("--cleanup-owned", None, original_native=parent)
    else:
        answer = command.execute("--cleanup-owned", None, original_native=parent)
        assert answer["current_owned_verified"] and answer["original_app_cleanup_recorded"]
        assert answer["cleanup_scope"] == answer["cleanup"]["cleanup_scope"] == "OriginalCPUOnly"
        assert answer["inventory_sha256"] is None and answer["original_gpu_members"] == 0
        assert not answer["physical_release_verified"] and not answer["settlement_authorized"]
        assert not answer["cleanup"]["native_metadata_retired"]
        assert command.execute("--cleanup-owned", None, original_native=parent)[
            "original_app_cleanup_recorded"
        ]
    assert parent.held is parent.cleanup_receipt is None and not parent.retired
    assert counts(h) == accounting and s["s1"].host_read() == host
    _, key, _, _ = cpu.bootstrap.load(s["directory"], receipt)
    from gpu_platform_agent.boundary_journal import SignedDispatchJournal
    from gpu_platform_evidence import runtime_dispatch as contract

    with SignedDispatchJournal(
        s["directory"],
        parent.cleanup_snapshot()["operations"]["sandbox_reference"]["response"]["binding"],
        key,
        contract=contract,
        create=False,
    ) as journal:
        if stage == "unknown-create":
            assert journal.state()["operations"]["create"] == before["operations"]["create"]


def test_CPU_only_cleanup_rechecks_real_central_revocation(partial_cpu, h):
    s, parent, *_ = partial_cpu
    assert membership(h, target=OPERATOR).status_code == 200
    revoked = counts(h)
    with pytest.raises(ValueError):
        command.execute("--cleanup-owned", None, original_native=parent)
    assert counts(h) == revoked and not parent.retired
    assert s["s1"].host_read()["physical_release_verified"] is False


def test_CPU_only_is_not_a_caller_selected_private_CLI_flag(partial_cpu, tmp_path):
    _, _, value, *_ = partial_cpu
    path = tmp_path / "TEST-private-owned.json"
    path.write_bytes(canonical(value | {"cleanup_scope": "OriginalCPUOnly"}))
    path.chmod(0o600)
    with pytest.raises(ValueError):
        command.execute("--cleanup-owned", str(path))


@pytest.mark.parametrize("stage", ["published", "deadlines", "created", "unknown-create"])
def test_official_CPU_only_cleanup_derived_from_original_S1_without_parent(
    original, tmp_path, monkeypatch, stage, h
):
    s, _parent, value, before, receipt, _ = partial_cpu.__wrapped__(
        original, tmp_path, monkeypatch, SimpleNamespace(param=stage)
    )
    path = tmp_path / "TEST-original-recovery.json"
    path.write_bytes(canonical(value))
    path.chmod(0o600)
    host, accounting = s["s1"].host_read(), counts(h)
    answer = command.execute("--cleanup-owned", str(path))
    assert answer["cleanup_scope"] == "OriginalCPUOnly" and answer["current_owned_verified"]
    assert answer["original_app_cleanup_recorded"] == (stage != "unknown-create")
    assert not answer["physical_release_verified"] and not answer["settlement_authorized"]
    assert counts(h) == accounting and s["s1"].host_read() == host
    # Reopen through the same official command, not a replacement creator.
    replay = command.execute("--cleanup-owned", str(path))
    assert not replay["cleanup"]["sandbox_results"]
    assert replay["original_app_cleanup_recorded"] == (stage != "unknown-create")
    assert receipt == host["operations"]["sandbox_reference"]["response"]["bootstrap_sha256"]
    assert before["operations"].get("create", {}).get("exit_code") == (
        0 if stage == "created" else None
    )
