"""Existing signed journal + TEST bpffs/root/BPF only, not live admission."""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import asdict, replace

import pytest
from gpu_platform_agent import runtime_gpu_kernel_install as install
from gpu_platform_agent.cgroup_devices import ProgramPin
from gpu_platform_evidence import digest
from gpu_platform_evidence import runtime_gpu_boundary as contract
from test_cgroup_device_link_pin import pin_emulation
from test_runtime_gpu_kernel_link_install import (
    elf as elf,
)
from test_runtime_gpu_kernel_link_install import (
    gpu_setup as gpu_setup,
)
from test_runtime_gpu_kernel_link_install import (
    handler_setup as handler_setup,
)
from test_runtime_gpu_kernel_link_install import (
    head as head,
)
from test_runtime_gpu_kernel_link_install import (
    image_native as image_native,
)
from test_runtime_gpu_kernel_link_install import (
    inputs as inputs,
)
from test_runtime_gpu_kernel_link_install import (
    native_os as native_os,
)
from test_runtime_gpu_kernel_link_install import (
    native_setup as native_setup,
)
from test_runtime_gpu_kernel_link_install import (
    original_link as original_link,
)
from test_runtime_gpu_kernel_link_install import (
    prepared as prepared,
)
from test_runtime_gpu_kernel_link_install import (
    setup as setup,
)
from test_runtime_gpu_kernel_link_install import (
    target as target,
)


@pytest.fixture
def pinned(original_link, monkeypatch, tmp_path):
    s = original_link
    binding = s.node.handler.authority.journal.binding
    port, state, directory = pin_emulation(
        monkeypatch,
        tmp_path,
        s.link_native,
        token=digest(binding),
        root_owner=True,
    )
    prior = s.installer
    assert not prior.attempted and prior.original_link is None
    s.owner.gpu_boundary_installer = None  # TEST setup, before any effects.
    value = install.OriginalGPUKernelInstaller(
        s.node,
        s.lease,
        prior.host_init,
        s.root,
        s.parent,
        prior.policy,
        kernel=s.kernel,
        link_kernel=s.link_native.port,
        link_pin_port=port,
    )
    s.installer, s.pin_port, s.pin_state, s.pin_directory = value, port, state, directory
    try:
        yield s
    finally:
        if value.original_link is not None:
            value.original_link.close()


def test_original_pin_intent_receipt_required_before_program_ready(pinned):
    s = pinned
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: s.installer.install(), range(16)))
    assert sum(r["native_invoked"] for r in results) == 1
    assert all(
        not r["physical_release_verified"] and not r["settlement_authorized"] for r in results
    )
    journal = s.node.handler.authority.journal
    state = journal.state()["gpu_kernel_boundary"]
    assert state["attempt"]["profile"] == contract.PIN_PROFILE and state["ready"]
    assert state["pin"]["file_pin"] == asdict(s.installer.link_file_pin)
    assert [r["body"]["kind"] for r in journal.bundle()["records"][-6:]] == [
        "GPUKernelAttempt",
        "GPUKernelLink",
        "GPUKernelPinIntent",
        "GPUKernelPin",
        "GPUKernelProgram",
        "GPUKernelReady",
    ]
    assert s.pin_state["calls"].count(6) == 1
    assert s.link_native.state["calls"].count(28) == 1
    before = journal.bundle()
    assert not s.installer.install()["native_invoked"]
    assert journal.bundle() == before


@pytest.mark.parametrize(
    "kind", ["GPUKernelPinIntent", "GPUKernelPin", "GPUKernelProgram", "GPUKernelReady"]
)
@pytest.mark.parametrize("committed", [False, True])
def test_signed_pin_result_loss_no_attach_or_pin_retry(pinned, monkeypatch, kind, committed):
    s = pinned
    journal = s.node.handler.authority.journal
    append = journal.append

    def lost(k, operation, payload):
        if k == kind:
            if committed:
                append(k, operation, payload)
            raise OSError("TEST outcome lost")
        return append(k, operation, payload)

    monkeypatch.setattr(journal, "append", lost)
    with pytest.raises(install.GPUKernelInstallError):
        s.installer.install()
    monkeypatch.setattr(journal, "append", append)
    counts = (s.pin_state["calls"].count(6), s.link_native.state["calls"].count(28))
    if kind == "GPUKernelReady" or (kind == "GPUKernelProgram" and committed):
        assert not s.installer.install()["native_invoked"]
    else:
        with pytest.raises(install.GPUKernelInstallError):
            s.installer.install()
    assert (s.pin_state["calls"].count(6), s.link_native.state["calls"].count(28)) == counts


def test_pin_syscall_loss_preserves_unknown_even_if_path_survives(pinned):
    s = pinned
    s.pin_state["fault"] = "pin-result"
    with pytest.raises(install.GPUKernelInstallError):
        s.installer.install()
    state = s.node.handler.authority.journal.state()["gpu_kernel_boundary"]
    assert "pin_intent" in state and "pin" not in state and state["program"] is None
    assert (s.pin_directory / s.pin_port.leaf).exists()
    with pytest.raises(install.GPUKernelInstallError):
        s.installer.install()
    assert s.pin_state["calls"] == [6]


def test_known_pin_original_object_recovery_not_new_installation(pinned):
    s = pinned
    s.installer.install()
    state = s.node.handler.authority.journal.state()["gpu_kernel_boundary"]
    held = s.installer.original_link
    program, link = held.program, held.link
    held.close()
    # This primitive receives the complete original Known signed receipt. The
    # installer is NOT reconstituted/adopted and full Owned restore remains off.
    restored = install.reopen_known_root_link(s.node, s.root, s.pin_port)
    try:
        assert asdict(restored.current()) == state["link"]["link"]
        assert restored.program == program and restored.link == link
        assert s.pin_state["calls"].count(6) == 1
        assert s.link_native.state["calls"].count(28) == 1
        with pytest.raises(install.GPUKernelInstallError):
            s.installer.install()  # Cannot silently substitute its original FD.
    finally:
        restored.close()


def test_unknown_pin_cannot_be_reopened_from_existing_path(pinned):
    s = pinned
    s.pin_state["fault"] = "pin-result"
    with pytest.raises(install.GPUKernelInstallError):
        s.installer.install()
    assert (s.pin_directory / s.pin_port.leaf).exists()
    with pytest.raises(install.GPUKernelInstallError):
        install.reopen_known_root_link(s.node, s.root, s.pin_port)
    assert s.pin_state["calls"] == [6]


@pytest.mark.parametrize("kind", ["GPUKernelPin", "GPUKernelProgram", "GPUKernelReady"])
@pytest.mark.parametrize("committed", [False, True])
def test_known_pin_control_recovery_does_not_require_or_manufacture_ready(
    pinned, monkeypatch, kind, committed
):
    s = pinned
    journal = s.node.handler.authority.journal
    append = journal.append

    def lost(k, operation, payload):
        if k == kind:
            if committed:
                append(k, operation, payload)
            raise OSError("TEST outcome lost")
        return append(k, operation, payload)

    monkeypatch.setattr(journal, "append", lost)
    with pytest.raises(install.GPUKernelInstallError):
        s.installer.install()
    monkeypatch.setattr(journal, "append", append)
    before = journal.bundle()
    if kind == "GPUKernelPin" and not committed:
        with pytest.raises(install.GPUKernelInstallError):
            install.reopen_known_root_link(s.node, s.root, s.pin_port)
    else:
        recovered = install.reopen_known_root_link(s.node, s.root, s.pin_port)
        recovered.close()
    assert journal.bundle() == before  # No Program/Ready promotion or repair.
    assert s.pin_state["calls"].count(6) == 1
    assert s.link_native.state["calls"].count(28) == 1


def test_known_restore_rechecks_current_permission_and_closes_candidate(pinned, monkeypatch):
    s = pinned
    s.installer.install()
    object_call = s.pin_port._object
    current = s.prepared[7][3]

    def revoked(command, path, *, fd=0):
        result = object_call(command, path, fd=fd)
        assert command == 7
        current[0] = replace(current[0], permission_current=False)
        return result

    monkeypatch.setattr(s.pin_port, "_object", revoked)
    with pytest.raises(install.GPUKernelInstallError, match="^RuntimeGPUKernelInstallRejected$"):
        install.reopen_known_root_link(s.node, s.root, s.pin_port)
    import os

    with pytest.raises(OSError):
        os.fstat(s.pin_state["obtained"][-1])
    assert s.pin_state["calls"].count(6) == 1


@pytest.mark.parametrize(
    "field", ["inode", "device", "owner", "mode", "links", "size", "mtime_ns", "ctime_ns"]
)
def test_duplicate_signed_pin_mutation_rejected_without_state_change(pinned, field):
    s = pinned
    s.installer.install()
    journal = s.node.handler.authority.journal
    state = journal.state()["gpu_kernel_boundary"]
    payload = deepcopy(state["pin"])
    payload["file_pin"][field] += 1
    before = journal.bundle()
    with pytest.raises(ValueError):
        journal.append(
            "GPUKernelPin", contract.record_id(journal.binding, "GPUKernelPin", payload), payload
        )
    assert journal.bundle() == before


def test_pinned_program_without_pin_receipt_is_rejected(pinned):
    s = pinned
    journal = s.node.handler.authority.journal
    attempt = s.installer._attempt()
    pin = ProgramPin(101, "a" * 16, 222, 0, 128)  # TEST metadata, no load effect.
    s.installer._append("GPUKernelAttempt", attempt)
    s.installer._append(
        "GPUKernelLink",
        {
            "attempt_sha256": digest(attempt),
            "program": asdict(pin),
            "link": dict(link_id=120, program_id=pin.program_id, cgroup_id=1, attach_type=6),
        },
    )
    before = journal.bundle()
    with pytest.raises(ValueError):
        s.installer._append(
            "GPUKernelProgram", {"attempt_sha256": digest(attempt), "program": asdict(pin)}
        )
    assert journal.bundle() == before and s.pin_state["calls"] == []


def test_known_pin_removal_blocks_same_installer_readback(pinned):
    s = pinned
    s.installer.install()
    (s.pin_directory / s.pin_port.leaf).rename(s.pin_directory / "not_original_path")
    with pytest.raises(install.GPUKernelInstallError):
        s.installer.install()
    assert s.pin_state["calls"].count(6) == 1
