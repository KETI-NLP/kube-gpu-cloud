"""Closed current vs legacy full release inputs; no installation authority."""

from copy import deepcopy
from pathlib import Path

import pytest

from scripts import install_runtime_pilot_inputs as installer
from scripts.build_runtime_daemon_overlay import frontend_inventory


def legacy():
    native = {name: "1" * 64 for name in installer.LEGACY_WHOLE_NATIVE_INPUTS}
    payload = {name: "2" * 64 for name in installer.LEGACY_WHOLE_REQUIRED_PAYLOAD}
    for module in installer.PACKAGE_MODULES:
        payload[module + "/__init__.py"] = "3" * 64
    return dict(native_sha256=native, package_payload_sha256=payload)


def current():
    value = legacy()
    for n in installer.WHOLE_NATIVE_INPUTS:
        value["native_sha256"][n] = "4" * 64
    for n in installer.WHOLE_REQUIRED_PAYLOAD:
        value["package_payload_sha256"][n] = "5" * 64
    return value


def test_original_legacy_closure_remains_readable_unchanged():
    value = legacy()
    original = deepcopy(value)
    assert len(installer.whole_frontend_inputs(value)) == 64 and value == original


def test_current_closure_covers_cache_code_in_existing_shim_and_whole_python():
    repo = Path(__file__).resolve().parents[1]
    value = frontend_inventory(repo, whole=True)
    assert set(value["native_sha256"]) == set(installer.WHOLE_NATIVE_INPUTS)
    assert "packages/agent/native/imagecache/cache_linux.go" in value["native_sha256"]
    assert "gpu_platform_agent/runtime_image_cache.py" in value["package_payload_sha256"]
    assert len(installer.whole_frontend_inputs(value)) == 64


@pytest.mark.parametrize(
    "fault",
    [
        "new-python-old-native",
        "old-python-new-native",
        "missing-cache",
        "extra-native",
        "missing-prepare",
        "missing-image",
        "bad-hash",
    ],
)
def test_mixed_missing_or_extra_cache_closure_is_rejected(fault):
    value = current()
    if fault == "new-python-old-native":
        value["native_sha256"] = legacy()["native_sha256"]
    elif fault == "old-python-new-native":
        value["package_payload_sha256"] = legacy()["package_payload_sha256"]
    elif fault == "missing-cache":
        value["native_sha256"].pop("packages/agent/native/imagecache/cache_linux.go")
    elif fault == "extra-native":
        value["native_sha256"]["packages/agent/native/unknown.go"] = "a" * 64
    elif fault == "missing-prepare":
        value["package_payload_sha256"].pop("gpu_platform_agent/runtime_image_prepare.py")
    elif fault == "missing-image":
        value["package_payload_sha256"].pop("gpu_platform_agent/runtime_image.py")
    else:
        value["native_sha256"]["packages/agent/native/imagecache/cache_linux.go"] = "invalid"
    with pytest.raises(installer.InstallationError):
        installer.whole_frontend_inputs(value)
