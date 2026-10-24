"""Installed declarations are CPU-only compatibility, NEVER GPU/source proof."""

import copy
import json
import socket
import subprocess
from dataclasses import fields
from pathlib import Path

import pytest
import test_release_generation_imports as imports
import test_release_runtime_imports as fresh
from gpu_platform.entrypoints import release_install_probe as install
from gpu_platform.entrypoints import release_storage_diagnostic_probe as probe
from gpu_platform_agent import rm_client_storage_capture as capture
from gpu_platform_agent import rm_client_storage_decode as decode
from gpu_platform_agent import rm_client_storage_program as program
from gpu_platform_agent import rm_client_storage_trace as trace
from gpu_platform_agent import runtime_rm_history_capture as history
from gpu_platform_agent import runtime_rm_user_tasks as users
from gpu_platform_evidence import runtime_gsp_diagnostic as wire
from gpu_platform_evidence import runtime_task_process_window as window
from test_release_install_smoke import fixture

installed = fresh.installed
inputs = fresh.inputs
NEW_MODULES = install.RUNTIME_MODULES[-9:]


def test_real_declarations_need_no_capture_native_socket_or_host_IO(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("TEST declaration inspection attempted execution or IO")

    with monkeypatch.context() as patch:
        for cls in (capture._ClientStorageCapture, trace._ClientStorageTrace):
            patch.setattr(cls, "__init__", forbidden)
        patch.setattr(history.OriginalRMHistoryCapture, "__init__", forbidden)
        patch.setattr(Path, "open", forbidden)
        patch.setattr(socket, "socket", forbidden)
        patch.setattr(subprocess, "Popen", forbidden)
        receipt = probe.inspect()
    assert receipt == probe.expected()
    assert len(NEW_MODULES) == 9 and len(set(NEW_MODULES)) == 9
    assert receipt["declared_links"] == 64  # declaration, NOT attachment
    assert receipt["physical_authority"] is receipt["accounting_eligible"] is False
    receipt["legacy_frame_counts"].append(41)
    assert probe.inspect()["legacy_frame_counts"] == [35, 37, 39]


@pytest.mark.parametrize(
    "target,name,value",
    [
        (wire, "CLIENT_STORAGE_MODE", "TEST-alias"),
        (decode, "FRAME_SIZES", (1,) * 41),
        (capture._ClientStorageCapture, "MODE", "TEST-alias"),
        (program, "LIMIT", 63),
        (program, "ROW_BYTES", 64),
        (program, "SHAPES", ()),
        (program, "KINDS", ("TEST-alias",)),
        (trace, "program", None),
        (trace._ClientStorageTrace, "STATE_BYTES", 64),
        (history, "CLIENT_STORAGE_PROFILE", "TEST-alias"),
        (window, "DERIVED_MODES", ()),
        (window, "DESCENDANT_MODES", ()),
        (users, "ClientStorageUserView", object),
    ],
)
def test_changed_real_declaration_fails_closed(monkeypatch, target, name, value):
    monkeypatch.setattr(target, name, value)
    with pytest.raises(ValueError, match="declarations changed"):
        probe.inspect()


@pytest.mark.parametrize("fault", ["profile", "mode-key", "window", "factory", "legacy", "alias"])
def test_registration_factory_legacy_and_unknown_mode_are_exact(monkeypatch, fault):
    if fault == "profile":
        monkeypatch.setitem(history.PROFILES, probe.CAPTURE_PROFILE, "TEST-wrong")
    elif fault == "mode-key":
        monkeypatch.setitem(history.PROFILES, probe.MODE, probe.MODE)
    elif fault == "window":
        monkeypatch.setitem(window.WINDOW_PROFILES, probe.MODE, "original-task-process-window/v3")
    elif fault == "factory":
        monkeypatch.setattr(history.OriginalRMHistoryCapture, "_trace_factory", lambda self: object)
    else:
        original = wire.frame_sizes
        wrong = wire.VMA_CUSTODY_MODE if fault == "legacy" else probe.REJECTED_MODE
        monkeypatch.setattr(
            wire, "frame_sizes", lambda mode: (1,) if mode == wrong else original(mode)
        )
    with pytest.raises(ValueError, match="declarations changed"):
        probe.inspect()


@pytest.mark.parametrize("model", [decode.Storage, decode.Inventory, users.ClientStorageUserView])
@pytest.mark.parametrize("name,value", [("default", True), ("default", 0), ("init", True)])
def test_false_authority_fields_cannot_be_promoted_or_constructor_inputs(
    monkeypatch, model, name, value
):
    field = next(item for item in fields(model) if item.name == "physical_authority")
    monkeypatch.setattr(field, name, value)
    with pytest.raises(ValueError, match="declarations changed"):
        probe.inspect()


@pytest.mark.parametrize("key", list(probe.expected()))
def test_receipt_requires_every_closed_field(key):
    receipt = probe.expected()
    receipt.pop(key)
    with pytest.raises(ValueError, match="declarations changed"):
        probe.validate(receipt)


@pytest.mark.parametrize(
    "key,value",
    [
        ("physical_authority", True),
        ("physical_authority", 0),
        ("sensor_started", 0),
        ("declared_links", 64.0),
        ("declared_frame_count", True),
        ("declared_frame_bytes", float("nan")),
        ("profile", "TEST-alias"),
        ("mode", probe.REJECTED_MODE),
        ("extra", False),
        ("native_invoked", object()),
    ],
)
def test_receipt_rejects_aliases_bool_number_confusion_extras_and_nonfinite(key, value):
    receipt = probe.expected()
    receipt[key] = value
    with pytest.raises(ValueError, match="declarations changed"):
        probe.validate(receipt)


def test_current_receipt_required_and_old062_never_accepts_new_field():
    current, manifest = fixture()
    assert len(install._validate_probe(current, manifest)) == 27
    current.pop("storage_diagnostic")
    with pytest.raises(ValueError, match="invalid release install probe"):
        install._validate_probe(current, manifest)
    current["runtime_imports"] = {
        name: current["runtime_imports"][name] for name in install.SCHEMA062_RUNTIME_MODULES
    }
    assert len(install._validate_probe(current, manifest, source_schema_version=62)) == 27
    current["storage_diagnostic"] = probe.expected()
    with pytest.raises(ValueError, match="invalid release install probe"):
        install._validate_probe(current, manifest, source_schema_version=62)


@pytest.mark.parametrize("name", NEW_MODULES)
@pytest.mark.parametrize("fault", ["missing", "dependency", "shadowed"])
def test_new_imports_require_same_fresh_site(installed, tmp_path, name, fault):
    imports.test_every_v3_provider_is_really_imported_from_fresh_install(
        installed, tmp_path, name, fault
    )


@pytest.mark.parametrize("name", NEW_MODULES)
@pytest.mark.parametrize("fault", ["imported-hash", "duplicate", "symlink"])
def test_new_import_bytes_require_same_unique_regular_wheel(inputs, name, fault):
    imports.test_v3_import_bytes_require_exact_unique_regular_wheel_members(inputs, name, fault)


def test_fresh_process_does_not_reuse_changed_declaration_success(installed):
    first = fresh.run(installed)
    assert first.returncode == 0, first.stderr
    path = installed / "gpu_platform/entrypoints/release_storage_diagnostic_probe.py"
    before = path.read_bytes()
    wrong = copy.deepcopy(probe.expected())
    wrong["physical_authority"] = True
    path.write_text("def inspect():\n    return " + repr(wrong) + "\n")
    changed = fresh.run(installed)
    assert changed.returncode == 0  # TEST stub; parent must still reject its receipt.
    _, manifest = fixture()
    with pytest.raises(ValueError, match="declarations changed"):
        install._validate_probe(json.loads(changed.stdout), manifest)
    path.write_bytes(before)
    restored = fresh.run(installed)
    assert restored.returncode == 0
    assert json.loads(restored.stdout) == json.loads(first.stdout)
