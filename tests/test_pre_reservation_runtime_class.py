"""Real pure TOML/contract/carrier; no actual node, GPU, source or live custody."""

import copy
import hashlib
import json
from uuid import uuid4

import pytest
from gpu_platform_agent.runtime_daemon_process import DaemonProcessError
from gpu_platform_evidence import canonical
from test_runtime_pre_reservation_transport import declaration, run
from test_runtime_serving_handler_config import alias
from test_runtime_serving_handler_config import source as source  # noqa: F401

from scripts import probe_runtime_pre_reservation_inputs as probe


def explicit(prefix=None, handler="gpu-platform-scoped"):
    value = declaration()
    if prefix is not None:
        value["prefix"] = str(prefix)
    return value | {
        "profile": probe.RUNTIME_CLASS_PROFILE,
        "runtime_class": {
            "contract": "user-serving-runtime-class-v1",
            "object": {"name": "gpu-platform-scoped", "uid": str(uuid4())},
            "handler": handler,
        },
    }


def test_explicit_input_is_detached_and_legacy_shape_is_unchanged():
    old = declaration()
    assert probe.inputs(old) == old and probe.inputs(old) is not old
    original = explicit()
    parsed = probe.inputs(original)
    original["runtime_class"]["handler"] = "different"
    assert parsed["runtime_class"]["handler"] == "gpu-platform-scoped"


def test_selected_scoped_handler_and_original_legacy_config_gate(source):
    raw = alias(source["config"].read_bytes())
    # The legacy capsule fixture uses an unversioned prefix. The real collector
    # requires the independently declared content installation prefix.
    from scripts.install_runtime_pilot_inputs import PREFIX

    selected = explicit(str(PREFIX) + "-TEST")
    raw = raw.replace(str(PREFIX).encode(), selected["prefix"].encode())
    original = canonical(selected)
    report = probe.handler_preflight(raw, selected)
    assert report["runtime_class"] == selected["runtime_class"]
    assert report["runtime_config_sha256"] == hashlib.sha256(raw).hexdigest()
    assert report["runtime_handler_verified"]
    assert not report["allocation_fence_release_accounting_authority"]
    assert canonical(selected) == original
    legacy = {k: selected[k] for k in ("prefix", "manifest_sha256", "boot_id")}
    assert probe.handler_preflight(raw, legacy) is None


def test_actual_shaped_nvidia_reference_cannot_use_unrelated_scoped_alias(source, monkeypatch):
    from scripts.install_runtime_pilot_inputs import PREFIX

    selected = explicit(str(PREFIX) + "-TEST", handler="nvidia")
    selected["runtime_class"]["object"]["name"] = "nvidia"
    raw = alias(source["config"].read_bytes())
    raw = raw.replace(str(PREFIX).encode(), selected["prefix"].encode())
    # Pure compatibility must not open or create a host/source path or start a process.
    monkeypatch.setattr(probe.os, "open", lambda *_a, **_k: pytest.fail("unexpected host IO"))
    with pytest.raises(DaemonProcessError):
        probe.handler_preflight(raw, selected)


@pytest.mark.parametrize(
    "fault", ("profile", "no-profile", "no-runtime", "extra", "uid", "handler", "boolean")
)
def test_bad_or_incomplete_runtime_selection_is_not_legacy_fallback(fault, monkeypatch):
    value = explicit()
    if fault == "profile":
        value["profile"] = "foreign"
    elif fault == "no-profile":
        value.pop("profile")
    elif fault == "no-runtime":
        value.pop("runtime_class")
    elif fault == "extra":
        value["credential"] = "TEST-private-never-output"
    elif fault == "uid":
        value["runtime_class"]["object"]["uid"] = "not-uid"
    elif fault == "handler":
        value["runtime_class"]["handler"] = "../nvidia"
    else:
        value["runtime_class"]["handler"] = True
    monkeypatch.setattr(probe, "_source", lambda: pytest.fail("wire before validation"))
    with pytest.raises(ValueError):
        probe.packet(value)


def test_same_pinned_carrier_preserves_explicit_selection_without_claiming_host_authority(
    monkeypatch,
):
    selected = explicit()
    code = "import json,sys\ndef main():\n print(json.dumps({'TEST':json.load(sys.stdin),'authority':False}));return 0\n"
    monkeypatch.setattr(probe, "_source", lambda: code)
    wire = probe.packet(selected)
    original = copy.deepcopy(selected)
    selected["runtime_class"]["object"]["uid"] = str(uuid4())
    result = run(probe.launcher(), wire)
    assert result.returncode == 0 and not result.stderr
    assert json.loads(result.stdout) == {"TEST": original, "authority": False}
