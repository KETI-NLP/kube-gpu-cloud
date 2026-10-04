"""Probe metadata/guard plumbing only; never start systemd or a real container."""

import json
from dataclasses import asdict, replace
from pathlib import Path

import oci_deadline_cpu_probe as probe
import pytest
import test_scoped_runtime_guard as fixture_guard
from gpu_platform_agent import scoped_runtime_guard as guard
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.scoped_runc import DirectoryPin, NativeTransportError
from gpu_platform_agent.systemd_deadline import DeadlinePlan
from gpu_platform_evidence import generate
from gpu_platform_evidence import runtime_dispatch as contract
from test_workload_compiler import NOW

target = fixture_guard.target


@pytest.fixture
def metadata(target, tmp_path, monkeypatch):
    from gpu_platform_agent import systemd_deadline

    monkeypatch.setattr(systemd_deadline, "local_boot", lambda: target.boot_id)
    root, bundle = tmp_path / "root", tmp_path / "bundle"
    root.mkdir(mode=0o700)
    bundle.mkdir(mode=0o700)
    plan = DeadlinePlan(target, "a" * 64, diagnostic=True)
    value = {
        "target": {name: getattr(target, name) for name in target.__dataclass_fields__},
        "root": str(root),
        "bundle": str(bundle),
        "root_pin": asdict(DirectoryPin.capture(str(root))),
        "bundle_pin": asdict(DirectoryPin.capture(str(bundle))),
        "binary_sha256": "b" * 64,
        "anchor_sha256": plan.anchor_sha256,
        "parent_group": "/trial/" + plan.service,
        "journal": str(tmp_path / "journal"),
        "key": generate()[0],
        "identities": {plan.service: "1" * 32, plan.timer: "2" * 32},
        "fault": None,
    }
    value["target"]["binding"] = target.binding.model_dump(mode="json")
    value["target"]["start_before"] = target.start_before.isoformat()
    path = tmp_path / "fixture.json"
    path.write_text(json.dumps(value))
    path.chmod(0o600)
    return path, value, target


def test_default_reader_has_no_positive_launch_authority_or_OS_mutation(metadata, monkeypatch):
    from gpu_platform_agent import scoped_runc

    def no_effect(*_args, **_kwargs):
        raise AssertionError("must not invoke actual runc or systemd")

    monkeypatch.setattr(scoped_runc._Native, "invoke_checked", no_effect)
    adapter, authority, scope = probe.fixture_adapter(metadata[0], create=True)
    with authority:
        assert scope.plan.diagnostic
        with authority.lease(metadata[2], "state") as lease:
            current = lease.current()
        assert current.permission_current and current.ownership_current
        assert not current.allocation_current and not current.source_current
        assert not current.independent_deadline_current and current.launch_fenced
        with pytest.raises(guard.RuntimeGuardError, match="^RuntimeGuardAllocationNotCurrent$"):
            adapter.invoke("create", clock=lambda: NOW)
        assert authority.journal.bundle()["records"] == []


def test_reopen_reuses_original_pins_target_and_diagnostic_key(metadata):
    adapter, authority, _ = probe.fixture_adapter(metadata[0], create=True)
    before = authority.journal.bundle()
    digest = adapter.custody_sha256
    authority.close()
    restarted, current, _ = probe.fixture_adapter(metadata[0])
    with current:
        assert restarted.custody_sha256 == digest and restarted.target.sha256 == metadata[2].sha256
        assert current.journal.bundle() == before


def test_test_only_launch_reader_requires_actual_OS_readback_not_just_booleans(
    metadata, monkeypatch
):
    from gpu_platform_agent.systemd_deadline import SystemdDeadlineReader

    def unavailable(*_args, **_kwargs):
        raise OSError("private systemd text")

    monkeypatch.setattr(SystemdDeadlineReader, "inspect", unavailable)
    adapter, authority, _ = probe.fixture_adapter(metadata[0], launch=True, create=True)
    with authority:
        with pytest.raises(guard.RuntimeGuardError, match="^RuntimeGuardProviderFailed$"):
            adapter.invoke("create", clock=lambda: NOW)
        assert authority.journal.bundle()["records"] == []


@pytest.mark.parametrize("field", ["permission_current", "ownership_current"])
def test_known_replay_still_requires_current_permission_ownership(metadata, field):
    adapter, authority, _ = probe.fixture_adapter(metadata[0], create=True)
    with authority:
        authority.journal.append(
            "Dispatch",
            contract.operation_id(authority.journal.binding, "create"),
            {"operation": "create", "target_sha256": adapter.target.sha256},
        )
        with authority.lease(adapter.target, "create") as lease:
            lease.finish(0)
        current = authority.current_reader(adapter.target, "state")
        authority.current_reader = lambda _t, _o: replace(current, **{field: False})
        with pytest.raises(guard.RuntimeGuardError):
            adapter.invoke("create", clock=lambda: NOW)


@pytest.mark.parametrize("change", ["target", "key", "root_pin"])
def test_changed_retained_fixture_cannot_rebase_existing_journal(metadata, change):
    path, value, _ = metadata
    _, authority, _ = probe.fixture_adapter(path, create=True)
    authority.close()
    if change == "target":
        value["target"]["generation"] += 1
    elif change == "key":
        value["key"] = generate()[0]
    else:
        value["root_pin"]["inode"] += 1
    path.write_text(json.dumps(value))
    with pytest.raises(ValueError):
        probe.fixture_adapter(path)


@pytest.mark.parametrize("mode", ["public", "symlink", "duplicate", "unknown", "oversize"])
def test_fixture_is_private_bounded_unique_closed_metadata(metadata, mode):
    path, value, _ = metadata
    if mode == "public":
        path.chmod(0o644)
    elif mode == "symlink":
        link = path.parent / "linked.json"
        link.symlink_to(path)
        path = link
    elif mode == "duplicate":
        path.write_text('{"key":"not-printed","key":"not-printed"}')
    elif mode == "unknown":
        path.write_text(json.dumps(value | {"unexpected": "not-printed"}))
    else:
        path.write_bytes(b" " * (1024 * 1024 + 1))
    with pytest.raises((ValueError, OSError, AssertionError, ProtocolError)):
        probe.fixture_adapter(path, create=True)
    assert not Path(value["journal"]).exists()


def test_replaced_directory_not_recaptured_as_owned(metadata):
    adapter, authority, _ = probe.fixture_adapter(metadata[0], create=True)
    root = Path(metadata[1]["root"])
    root.rename(root.with_name("retained-root"))
    root.mkdir(mode=0o700)
    with authority:
        with pytest.raises(NativeTransportError):
            authority.current_reader(adapter.target, "state")


def test_receipt_fault_is_test_only_and_does_not_remove_dispatch(metadata):
    path, value, _ = metadata
    value["fault"] = "LoseStartReceipt"
    path.write_text(json.dumps(value))
    adapter, authority, _ = probe.fixture_adapter(path, launch=True, create=True)
    with authority:
        create_id = contract.operation_id(authority.journal.binding, "create")
        authority.journal.append(
            "Dispatch", create_id, {"operation": "create", "target_sha256": adapter.target.sha256}
        )
        authority.journal.append("Receipt", create_id, {"operation": "create", "exit_code": 0})
        operation_id = contract.operation_id(authority.journal.binding, "start")
        authority.journal.append(
            "Dispatch", operation_id, {"operation": "start", "target_sha256": adapter.target.sha256}
        )
        with pytest.raises(RuntimeError, match="^CPUTrialInjectedReceiptLoss$"):
            authority.journal.append(
                "Receipt", operation_id, {"operation": "start", "exit_code": 0}
            )
        assert authority.journal.state()["operations"]["start"]["exit_code"] is None
    adapter, restarted, _ = probe.fixture_adapter(path)
    with restarted:
        with pytest.raises(guard.RuntimeGuardError, match="^RuntimeGuardReconciliationRequired$"):
            adapter.invoke("start", clock=lambda: NOW)
        assert len(restarted.journal.bundle()["records"]) == 3


def test_fault_requires_explicit_native_launch_opt_in_before_any_IO():
    with pytest.raises(AssertionError):
        probe.probe(Path("/not-opened"), lose_start_receipt=True)


@pytest.mark.parametrize("fault", ["LoseCreateReceipt", "arbitrary-fault"])
def test_no_other_fault_or_native_flags(metadata, fault):
    path, value, _ = metadata
    value["fault"] = fault
    path.write_text(json.dumps(value))
    with pytest.raises(AssertionError):
        probe.fixture_adapter(path, create=True)
    assert not Path(value["journal"]).exists()


@pytest.mark.parametrize("operation", ["run", "state", "kill", "delete", "start --bundle=/"])
def test_scoped_child_accepts_only_fixed_launch_operations(operation):
    with pytest.raises(AssertionError):
        probe.enter_scoped("/not-opened", operation)


@pytest.mark.parametrize("name", ["launch", "create"])
def test_switches_are_strict_booleans_before_any_file_read(name):
    with pytest.raises(AssertionError):
        probe.fixture_adapter(Path("/not-opened"), **{name: 1})
