"""Existing journal + typed OS and emulated BPF; native ELF is not GPU authority."""

import os
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import replace
from datetime import timedelta

import pytest
import test_runtime_handler as fixtures
from gpu_platform_agent import runtime_device_install as install
from gpu_platform_agent.cgroup_devices import (
    BpfDeviceKernel,
    CharacterRule,
    DevicePolicy,
    ProgramPin,
)
from gpu_platform_agent.runtime_dispatch_journal import RuntimeDispatchAuthority
from gpu_platform_agent.runtime_handler import RuntimeHandler, RuntimeHandlerError
from gpu_platform_evidence import runtime_dispatch as contract

target = fixtures.target
elf = fixtures.elf
native_setup = fixtures.native_setup
native_os = fixtures.native_os
head = fixtures.head
handler_setup = fixtures.setup


@pytest.fixture
def setup(handler_setup, tmp_path, monkeypatch):
    h, a, native, os_installer, *_ = handler_setup
    fixtures.installed(handler_setup)
    group = tmp_path / "owned-cgroup-fixture"
    group.mkdir(mode=0o700)
    kernel = BpfDeviceKernel()
    calls, programs, reads = [], {}, []
    rules = DevicePolicy((CharacterRule(1, 3, "r"), CharacterRule(195, 0, "rw")))
    factory = install.RuntimeDeviceInstaller(
        a, os_installer.reader, rules, kernel=kernel, clock=lambda: handler_setup[6][0]
    )

    @contextmanager
    def opened(path, *, directory):
        assert path == factory.path and directory
        fd = os.open(group, os.O_RDONLY | os.O_DIRECTORY)
        try:
            yield fd
        finally:
            os.close(fd)

    def identity(fd):
        value = os.fstat(fd)
        return value.st_dev, value.st_ino, value.st_uid, value.st_mode

    @contextmanager
    def loaded(policy):
        calls.append(("load", policy.sha256))
        pin = ProgramPin(len(calls) + 100, "a" * 16, len(calls) + 10, os.getuid(), 136)
        programs[pin.program_id] = pin
        yield pin.program_id, pin

    def attach(fd, program_fd, *, before_effect):
        before_effect()
        calls.append(("attach", program_fd))
        return programs[program_fd]

    def current(fd, pin):
        reads.append(pin.program_id)
        assert programs.get(pin.program_id) == pin
        return pin

    monkeypatch.setattr(install, "opened", opened)
    monkeypatch.setattr(kernel, "group", identity)
    monkeypatch.setattr(kernel, "loaded", loaded)
    monkeypatch.setattr(kernel, "attach", attach)
    monkeypatch.setattr(kernel, "current", current)
    a.device_gate = factory
    return handler_setup, factory, kernel, calls, programs, reads, group


def test_installs_original_policy_observation_and_receipt_before_native_launch(setup):
    s, factory, _, calls, programs, reads, _ = setup
    assert factory.install()["native_invoked"]
    assert s[1].journal.state()["sequence"] == 9
    assert s[0].invoke("create")["native_invoked"]
    assert s[0].invoke("start")["native_invoked"]
    assert len(calls) == 2 and len(programs) == 1 and len(reads) >= 8
    assert s[1].journal.state()["sequence"] == 13
    assert not factory.inspect(s[2].target)["physical_release_verified"]


def test_competitors_share_original_lease_and_install_once(setup):
    s, factory, _, calls, *_ = setup
    with ThreadPoolExecutor(max_workers=16) as pool:
        results = list(pool.map(lambda _: factory.install(), range(32)))
    assert sum(r["native_invoked"] for r in results) == 1 and len(calls) == 2
    assert s[1].journal.state()["sequence"] == 9


@pytest.mark.parametrize("lost", ["DeviceProgram", "Receipt"])
def test_original_kernel_effect_is_unresolved_after_observation_or_receipt_loss(setup, lost):
    s, factory, _, calls, *_ = setup
    append = s[1].journal.append

    def fail(kind, *args):
        if kind == lost:
            raise OSError("private credentials")
        return append(kind, *args)

    s[1].journal.append = fail
    with pytest.raises(install.DeviceInstallError):
        factory.install()
    s[1].journal.append = append
    old = s[1].journal.state()["operations"]["device-allow"]
    assert old["exit_code"] is None and (old["program"] is None) == (lost == "DeviceProgram")
    with pytest.raises(install.DeviceInstallError, match="^RuntimeDeviceInstallUnresolved$"):
        factory.install()
    with pytest.raises(RuntimeHandlerError):
        s[0].invoke("create")
    assert len(calls) == 2 and not fixtures.native_fixture.calls(s[-1])
    # Owned deny is allowed without adopting the lost allow program identity.
    assert factory.install(deny=True)["native_invoked"]
    assert s[1].journal.state()["operations"]["device-allow"] == old


def test_deny_is_independent_of_source_and_expired_launch_window_but_not_permission(setup):
    s, factory, _, calls, *_ = setup
    factory.install()
    s[0].invoke("create")
    s[6][0] = s[2].target.binding.deadline + timedelta(seconds=1)
    s[1].allocation_head_reader = None
    s[0].head_reader = None
    s[0].head_policy = None
    assert factory.install(deny=True)["native_invoked"]
    assert not factory.install(deny=True)["native_invoked"] and len(calls) == 4
    with pytest.raises(RuntimeHandlerError):
        s[0].invoke("start")
    assert s[0].invoke("kill")["native_invoked"]
    assert s[0].invoke("delete")["native_invoked"]
    assert not s[1].journal.state()["release_verified"]


@pytest.mark.parametrize("field", ["permission_current", "ownership_current"])
def test_permission_revocation_before_effect_has_no_policy_attach(setup, field):
    s, factory, kernel, calls, *_ = setup
    original = kernel.group

    def revoke(fd):
        s[5][0] = replace(s[5][0], **{field: False})
        return original(fd)

    kernel.group = revoke
    with pytest.raises(install.DeviceInstallError):
        factory.install()
    assert not calls and s[1].journal.state()["sequence"] == 6


@pytest.mark.parametrize("field", ["permission_current", "ownership_current"])
def test_kernel_read_revocation_after_effect_preserves_original_pin_and_unresolved(setup, field):
    s, factory, kernel, calls, *_ = setup
    original = kernel.current

    def revoke(fd, pin):
        result = original(fd, pin)
        s[5][0] = replace(s[5][0], **{field: False})
        return result

    kernel.current = revoke
    with pytest.raises(install.DeviceInstallError):
        factory.install()
    assert len(calls) == 2
    entry = s[1].journal.state()["operations"]["device-allow"]
    assert entry["exit_code"] is None and entry["program"] is not None


@pytest.mark.parametrize(
    "mutation", ["program-loss", "group-replaced", "gate-removed", "policy-changed", "deny-intent"]
)
def test_new_launch_rejects_loss_or_policy_change_without_native_effect(setup, mutation, tmp_path):
    s, factory, _, calls, programs, _, group = setup
    factory.install()
    if mutation == "program-loss":
        programs.clear()
    elif mutation == "group-replaced":
        group.rename(tmp_path / "old-group")
        group.mkdir(mode=0o700)
    elif mutation == "gate-removed":
        s[1].device_gate = None
    elif mutation == "policy-changed":
        factory.policy = DevicePolicy((CharacterRule(195, 1, "rw"),))
    else:
        append = s[1].journal.append
        s[1].journal.append = lambda kind, *args: (
            append(kind, *args) if kind == "Dispatch" else (_ for _ in ()).throw(OSError())
        )
        with pytest.raises(install.DeviceInstallError):
            factory.install(deny=True)
        s[1].journal.append = append
    with pytest.raises(RuntimeHandlerError):
        s[0].invoke("create")
    assert (
        not fixtures.native_fixture.calls(s[-1])
        and "create" not in s[1].journal.state()["operations"]
    )


def test_restart_with_original_key_and_journal_does_not_default_or_rebase_device_gate(setup):
    s, factory, kernel, calls, *_ = setup
    factory.install()
    key, directory = s[1].journal.key, s[1].journal.directory
    s[1].close()
    with RuntimeDispatchAuthority(
        directory,
        s[2].target,
        s[2].custody_sha256,
        key,
        current_reader=lambda *_: s[5][0],
        allocation_head_reader=s[4],
    ) as a:
        s[2].authority = a
        s[3].authority = a
        h = RuntimeHandler(a, s[2], s[3], clock=lambda: s[6][0])
        with pytest.raises(RuntimeHandlerError):
            h.invoke("create")
        gate = install.RuntimeDeviceInstaller(
            a, s[3].reader, factory.policy, kernel=kernel, clock=lambda: s[6][0]
        )
        a.device_gate = gate
        assert not gate.install()["native_invoked"]
        assert h.invoke("create")["native_invoked"] and len(calls) == 2


def test_policy_install_does_not_upgrade_allocation_or_independent_deadline(setup):
    s, factory, *_ = setup
    s[5][0] = replace(s[5][0], allocation_current=False, independent_deadline_current=False)
    factory.install()
    with pytest.raises(RuntimeHandlerError):
        s[0].invoke("create")
    assert not s[5][0].allocation_current and not s[5][0].independent_deadline_current
    assert not fixtures.native_fixture.calls(s[-1])


def test_fresh_kernel_query_permission_revocation_blocks_launch_before_intent(setup):
    s, factory, kernel, *_ = setup
    factory.install()
    original = kernel.current

    def revoke(fd, pin):
        result = original(fd, pin)
        s[5][0] = replace(s[5][0], permission_current=False)
        return result

    kernel.current = revoke
    with pytest.raises(RuntimeHandlerError):
        s[0].invoke("create")
    assert "create" not in s[1].journal.state()["operations"]


@pytest.mark.parametrize("stage", [1, 2, 3, 4])
@pytest.mark.parametrize("loss", ["original-program", "current-permission"])
def test_four_launch_checks_preserve_intent_and_never_retry_after_loss(setup, stage, loss):
    s, factory, _, _, programs, *_ = setup
    factory.install()
    original, checks = factory.inspect, []

    def inspect(target):
        checks.append(target.sha256)
        if len(checks) == stage:
            if loss == "original-program":
                programs.clear()
            else:
                s[5][0] = replace(s[5][0], permission_current=False)
        return original(target)

    factory.inspect = inspect
    with pytest.raises(RuntimeHandlerError):
        s[0].invoke("create")
    assert len(checks) == stage
    entry = s[1].journal.state()["operations"].get("create")
    assert (entry is None) == (stage == 1)
    if entry is not None:
        assert entry["exit_code"] is None
    expected = ["create"] if stage == 4 else []
    assert fixtures.native_fixture.calls(s[-1]) == expected
    if stage > 1:
        before = s[1].journal.bundle()
        s[5][0] = replace(s[5][0], permission_current=True)
        with pytest.raises(RuntimeHandlerError):
            s[0].invoke("create")
        assert s[1].journal.bundle() == before
        assert fixtures.native_fixture.calls(s[-1]) == expected


def test_known_and_owned_recovery_do_not_require_vanished_device_gate(setup):
    s, factory, kernel, *_ = setup
    factory.install()
    s[0].invoke("create")
    s[1].device_gate = None
    kernel.current = lambda *_: pytest.fail("launch-only dependency")
    assert not s[0].invoke("create")["native_invoked"]
    assert s[0].invoke("kill")["native_invoked"]
    assert s[0].invoke("delete")["native_invoked"]
    s[5][0] = replace(s[5][0], permission_current=False)
    with pytest.raises(RuntimeHandlerError):
        s[0].invoke("create")
    assert not s[1].journal.state()["release_verified"]


@pytest.mark.parametrize(
    "field,value",
    [
        ("program_id", 0),
        ("program_id", True),
        ("tag", "f" * 17),
        ("tag", "G" * 16),
        ("load_time_ns", 0),
        ("load_time_ns", True),
        ("owner", 2**32),
        ("owner", -1),
        ("translated_bytes", 0),
        ("translated_bytes", 65537),
        ("untrusted_flag", True),
    ],
)
def test_signed_journal_rejects_malformed_program_before_receipt(setup, field, value):
    s, factory, _, calls, *_ = setup
    append = s[1].journal.append

    def corrupt(kind, op, payload):
        if kind == "DeviceProgram":
            payload = deepcopy(payload)
            payload["program"][field] = value
        return append(kind, op, payload)

    s[1].journal.append = corrupt
    with pytest.raises(install.DeviceInstallError):
        factory.install()
    s[1].journal.append = append
    assert len(calls) == 2
    assert s[1].journal.state()["sequence"] == 7
    assert s[1].journal.state()["operations"]["device-allow"]["program"] is None
    with pytest.raises(install.DeviceInstallError, match="^RuntimeDeviceInstallUnresolved$"):
        factory.install()
    assert len(calls) == 2


@pytest.mark.parametrize("changed", ["original-program", "nonzero-receipt"])
def test_receipt_requires_exact_original_program_and_zero_result(setup, changed):
    s, factory, _, calls, *_ = setup
    append = s[1].journal.append

    def corrupt(kind, op, payload):
        if kind == "Receipt":
            payload = deepcopy(payload)
            if changed == "original-program":
                payload["program"]["program_id"] += 1
            else:
                payload["exit_code"] = 1
        return append(kind, op, payload)

    s[1].journal.append = corrupt
    with pytest.raises(install.DeviceInstallError):
        factory.install()
    s[1].journal.append = append
    entry = s[1].journal.state()["operations"]["device-allow"]
    assert entry["exit_code"] is None and entry["program"] is not None
    assert s[1].journal.state()["sequence"] == 8 and len(calls) == 2


def test_deny_intent_cannot_use_an_allow_policy_or_claim_other_group(setup):
    s, factory, *_ = setup
    factory.install()
    journal = s[1].journal
    owner = journal.state()["operations"]["device-allow"]
    payload = {
        "operation": "device-deny",
        "target_sha256": factory.target.sha256,
        "plan_sha256": factory.plan_sha256,
        "policy_sha256": factory.policy_sha256,
        "cgroup": owner["cgroup"],
    }
    op = contract.operation_id(journal.binding, "device-deny")
    with pytest.raises(ValueError):
        journal.append("Dispatch", op, payload)
    payload["policy_sha256"] = DevicePolicy(()).sha256
    payload["cgroup"] = dict(owner["cgroup"], inode=owner["cgroup"]["inode"] + 1)
    with pytest.raises(ValueError):
        journal.append("Dispatch", op, payload)
    assert journal.state()["sequence"] == 9
