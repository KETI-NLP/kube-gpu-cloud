"""Original signed journal + TEST root/link syscalls; NOT actual GPU evidence."""

import os
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import asdict
from types import SimpleNamespace

import pytest
from gpu_platform_agent import cgroup_device_link as link_mod
from gpu_platform_agent import runtime_gpu_kernel_install as install
from gpu_platform_agent import runtime_gpu_node as gpu_node
from gpu_platform_agent.cgroup_device_link import BpfCgroupDeviceLink
from gpu_platform_evidence import digest
from gpu_platform_evidence import runtime_gpu_boundary as contract
from test_cgroup_device_link import emulated
from test_runtime_gpu_kernel_install import (
    elf as elf,
)
from test_runtime_gpu_kernel_install import (
    gpu_setup as gpu_setup,
)
from test_runtime_gpu_kernel_install import (
    handler_setup as handler_setup,
)
from test_runtime_gpu_kernel_install import (
    head as head,
)
from test_runtime_gpu_kernel_install import (
    image_native as image_native,
)
from test_runtime_gpu_kernel_install import (
    inputs as inputs,
)
from test_runtime_gpu_kernel_install import (
    native_os as native_os,
)
from test_runtime_gpu_kernel_install import (
    native_setup as native_setup,
)
from test_runtime_gpu_kernel_install import (
    prepared as prepared,
)
from test_runtime_gpu_kernel_install import (
    setup as setup,
)
from test_runtime_gpu_kernel_install import (
    target as target,
)


@pytest.fixture
def original_link(setup, monkeypatch):
    s = setup
    # Explicit TEST root UID port, local to THIS module; do not change the
    # developer process/global os UID or relax the product's owner check.
    monkeypatch.setattr(
        link_mod, "os", SimpleNamespace(getuid=lambda: 0, getpid=os.getpid, close=os.close)
    )
    # Same installer construction pin; no post-construction product rebinding.
    # Recreate TEST owner slot before ANY installation effect, using exact
    # constructor and original handles. Existing fixture's legacy owner never ran.
    assert s.node.handler.authority.journal.state().get("gpu_kernel_boundary") is None
    assert not s.calls
    s.owner.gpu_boundary_installer = None
    native = emulated(s.kernel, monkeypatch, s.programs, group_fd=s.root.fd)
    group = native.kernel.group(9)
    original_create = native.port.create

    def create(group_fd, program_fd, *, before_effect):
        assert group_fd == s.root.fd
        return original_create(group_fd, program_fd, before_effect=before_effect)

    monkeypatch.setattr(native.port, "create", create)
    value = install.OriginalGPUKernelInstaller(
        s.node,
        s.lease,
        s.installer.host_init,
        s.root,
        s.parent,
        s.installer.policy,
        kernel=s.kernel,
        link_kernel=native.port,
    )
    s.installer, s.link_native = value, native
    assert group[1] == 1
    try:
        yield s
    finally:
        if value.original_link is not None:
            value.original_link.close()  # TEST owner shutdown, not a return receipt.


def test_new_original_link_receipt_same_journal_and_retained_owner_repeat(original_link):
    s = original_link
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: s.installer.install(), range(16)))
    assert sum(r["native_invoked"] for r in results) == 1
    journal = s.node.handler.authority.journal
    state = journal.state()["gpu_kernel_boundary"]
    assert state["ready"] and state["link"]["program"] == state["program"]
    assert state["link"]["link"] == asdict(s.installer.original_link.link)
    assert [r["body"]["kind"] for r in journal.bundle()["records"][-4:]] == [
        "GPUKernelAttempt",
        "GPUKernelLink",
        "GPUKernelProgram",
        "GPUKernelReady",
    ]
    assert s.link_native.state["calls"].count(28) == 1
    assert not any(c[0] == "attach" for c in s.calls)
    before = journal.bundle()
    assert not s.installer.install()["native_invoked"]
    assert journal.bundle() == before
    assert all(
        not r["physical_release_verified"] and not r["settlement_authorized"] for r in results
    )


@pytest.mark.parametrize(
    "kind", ["GPUKernelAttempt", "GPUKernelLink", "GPUKernelProgram", "GPUKernelReady"]
)
@pytest.mark.parametrize("committed", [False, True])
def test_original_create_journal_loss_never_reattaches_or_falls_back(
    original_link, monkeypatch, kind, committed
):
    s = original_link
    journal = s.node.handler.authority.journal
    append = journal.append

    def lost(k, operation, payload):
        if k == kind:
            if committed:
                append(k, operation, payload)
            raise OSError("TEST secret result lost")
        return append(k, operation, payload)

    monkeypatch.setattr(journal, "append", lost)
    with pytest.raises(install.GPUKernelInstallError):
        s.installer.install()
    monkeypatch.setattr(journal, "append", append)
    count = s.link_native.state["calls"].count(28)
    if kind == "GPUKernelReady" or (committed and kind == "GPUKernelProgram"):
        assert not s.installer.install()["native_invoked"]
    else:
        with pytest.raises(install.GPUKernelInstallError):
            s.installer.install()
    assert s.link_native.state["calls"].count(28) == count
    assert not any(c[0] == "attach" for c in s.calls)


def test_whole_owner_fd_loss_not_repaired_by_link_id_or_program_current(original_link):
    s = original_link
    s.installer.install()
    s.installer.original_link.close()
    before = s.node.handler.authority.journal.bundle()
    with pytest.raises(install.GPUKernelInstallError):
        s.installer.install()
    assert s.link_native.state["calls"].count(28) == 1
    assert s.node.handler.authority.journal.bundle() == before


@pytest.mark.parametrize(
    "field,value", [("link_id", True), ("program_id", 999), ("cgroup_id", 2), ("attach_type", 7)]
)
def test_invalid_link_signed_record_rolls_back_original_journal(original_link, field, value):
    s = original_link
    j = s.node.handler.authority.journal
    attempt = s.installer._attempt()
    j.append(
        "GPUKernelAttempt", contract.record_id(j.binding, "GPUKernelAttempt", attempt), attempt
    )
    with s.kernel.loaded(s.installer.policy) as (_, pin):
        payload = dict(
            attempt_sha256=digest(attempt),
            program=asdict(pin),
            link=dict(link_id=120, program_id=pin.program_id, cgroup_id=1, attach_type=6),
        )
        payload["link"][field] = value
        before = deepcopy(j.bundle())
        with pytest.raises(ValueError):
            j.append(
                "GPUKernelLink", contract.record_id(j.binding, "GPUKernelLink", payload), payload
            )
        assert j.bundle() == before and "link" not in j.state()["gpu_kernel_boundary"]


def test_wrong_kernel_port_constructor_rejected_before_effect(setup):
    s = setup
    with pytest.raises(install.GPUKernelInstallError):
        install.OriginalGPUKernelInstaller(
            s.node,
            s.lease,
            s.installer.host_init,
            s.root,
            s.parent,
            s.installer.policy,
            kernel=s.kernel,
            link_kernel=BpfCgroupDeviceLink(type(s.kernel)()),
        )
    assert not s.calls


def test_legacy_attempt_cannot_be_relabelled_as_original_link(original_link):
    s = original_link
    j = s.node.handler.authority.journal
    attempt = s.installer._attempt()
    attempt["profile"] = contract.PROFILE
    j.append(
        "GPUKernelAttempt", contract.record_id(j.binding, "GPUKernelAttempt", attempt), attempt
    )
    with s.kernel.loaded(s.installer.policy) as (_, pin):
        payload = dict(
            attempt_sha256=digest(attempt),
            program=asdict(pin),
            link=dict(link_id=120, program_id=pin.program_id, cgroup_id=1, attach_type=6),
        )
        before = j.bundle()
        with pytest.raises(ValueError):
            j.append(
                "GPUKernelLink", contract.record_id(j.binding, "GPUKernelLink", payload), payload
            )
        assert j.bundle() == before


def test_new_link_profile_missing_creation_receipt_cannot_record_program(original_link):
    s = original_link
    j = s.node.handler.authority.journal
    attempt = s.installer._attempt()
    j.append(
        "GPUKernelAttempt", contract.record_id(j.binding, "GPUKernelAttempt", attempt), attempt
    )
    with s.kernel.loaded(s.installer.policy) as (_, pin):
        payload = dict(attempt_sha256=digest(attempt), program=asdict(pin))
        before = j.bundle()
        with pytest.raises(ValueError):
            j.append(
                "GPUKernelProgram",
                contract.record_id(j.binding, "GPUKernelProgram", payload),
                payload,
            )
        assert j.bundle() == before


def test_link_receipt_cannot_change_program_or_be_repeated(original_link):
    s = original_link
    s.installer.install()
    j = s.node.handler.authority.journal
    state = j.state()["gpu_kernel_boundary"]
    before = j.bundle()
    payload = state["link"]
    # Even a differently keyed duplicate has no second link slot; replay is
    # append-only. Exact original retry is handled by the SAME installer.
    with pytest.raises(ValueError):
        j.append("GPUKernelLink", "f" * 64, payload)
    assert j.bundle() == before


def test_allocation_custody_checks_retained_original_link_not_just_program(original_link):
    s = original_link
    s.installer.install()
    custody = s.installer.custody_for(s.lease)
    assert custody.original_link is s.installer.original_link
    custody._link_current()
    s.installer.original_link.close()
    with pytest.raises(ValueError):
        custody._link_current()


def test_worker_context_restart_rebinds_same_original_installer_and_link_fd(original_link):
    s = original_link
    s.installer.install()
    held = s.installer.original_link
    before = s.node.handler.authority.journal.bundle()
    s.node.handler.authority.close()
    factory = s.prepared[1]
    with gpu_node.restore(
        str(factory["journal_directory"]),
        s.receipt,
        current_reader=factory["current_reader"],
        head_reader=factory["head_reader"],
        os_reader=factory["os_reader"],
        clock=factory["clock"],
        kernel=s.kernel,
    ) as restored:
        s.installer.rebind(restored)
        assert not s.installer.install()["native_invoked"]
        assert s.installer.custody_for(s.lease).original_link is held
        assert restored.handler.authority.journal.bundle() == before
        assert s.link_native.state["calls"].count(28) == 1
