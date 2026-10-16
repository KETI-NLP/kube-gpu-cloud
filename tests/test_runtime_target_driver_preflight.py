"""Read-only original identity ordering; compiled/kernel positive is TEST only."""

from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_target_driver_preflight as m
from gpu_platform_evidence.runtime_target_driver import PROFILE, V2, V3, V4, V5, V6


@pytest.fixture
def backend(monkeypatch):
    events, control = [], {"uvm": "580.178.04", "lost": False}

    def context(boot, current, *, driver):
        assert boot == "TEST-boot" and driver

        def original():
            events.append("current")
            if control["lost"]:
                raise ValueError("TEST original lost")
            assert current() is None

        original()
        return original, 1, 1

    def compiled(current):
        events.append("compiled")
        current()
        return {"TEST-exact-profile": True}

    def loaded(current):
        events.append("loaded")
        current()

    def path(name):
        assert name == "/sys/module/nvidia_uvm/version"
        events.append("version")
        return SimpleNamespace(read_text=lambda: control["uvm"])

    monkeypatch.setattr(m, "_context", context)
    monkeypatch.setattr(m, "_compiled_profile", compiled)
    monkeypatch.setattr(m, "_loaded_profile", loaded)
    monkeypatch.setattr(m, "Path", path)
    return events, control


@pytest.mark.parametrize("profile", [PROFILE, V2, V3, V4, V5])
def test_readonly_compatibility_is_neither_capture_ready_nor_ALL_or_grant(backend, profile):
    events, _ = backend
    value = m.preflight(boot_id="TEST-boot", profile=profile, current=lambda: None)
    assert events.index("compiled") < events.index("version") < events.index("loaded")
    assert value["readonly"] and value["observation_profile"] == profile
    for k in [
        "capture_ready",
        "ALL_readability_verified",
        "allocation_authority_verified",
        "physical_release_verified",
        "settlement_authorized",
        "execution_enabled",
    ]:
        assert value[k] is False


@pytest.mark.parametrize("profile", [None, [], {}, True, "", "unsupported"])
def test_unknown_profile_rejected_before_any_original_reads(backend, profile):
    events, _ = backend
    with pytest.raises(ValueError):
        m.preflight(boot_id="TEST-boot", profile=profile, current=lambda: None)
    assert events == []


@pytest.mark.parametrize("when", ["before", "compiled", "version", "loaded"])
def test_current_or_compiled_loss_never_returns_positive_report(backend, when):
    events, _ = backend

    def current():
        if when == "before" or when in events:
            raise ValueError("TEST original lost")

    with pytest.raises(ValueError):
        m.preflight(boot_id="TEST-boot", profile=PROFILE, current=current)


@pytest.mark.parametrize("version", ["", "580.95.05", "580.178.04\nforeign"])
def test_different_or_unknown_UVM_version_rejected(backend, version):
    _, control = backend
    control["uvm"] = version
    with pytest.raises(ValueError):
        m.preflight(boot_id="TEST-boot", profile=V2, current=lambda: None)


def test_restart_repeats_original_compatibility_instead_of_adopting_cached_success(backend):
    events, control = backend
    m.preflight(boot_id="TEST-boot", profile=V2, current=lambda: None)
    control["lost"] = True
    with pytest.raises(ValueError):
        m.preflight(boot_id="TEST-boot", profile=V2, current=lambda: None)
    assert events.count("compiled") == 1


@pytest.mark.parametrize("fault", [None, "ops-or-ABI", "compiled", "current"])
def test_V6_public_ABI_and_ops_are_readonly_checked_before_reserve_and_not_cached(
    backend, monkeypatch, fault
):
    from gpu_platform_agent import runtime_rm_export_private as exporter

    events, control = backend

    def ops(current):
        events.append("export-ABI")
        current()
        if fault == "ops-or-ABI" or control.get("export-lost"):
            raise ValueError("TEST missing original public ABI/ops")
        if fault == "current":
            control["lost"] = True
            current()
        return (
            {"TEST-other-build": True} if fault == "compiled" else {"TEST-exact-profile": True},
            99,
            100,
        )

    monkeypatch.setattr(exporter, "_ops", ops)
    if fault is not None:
        with pytest.raises(ValueError):
            m.preflight(boot_id="TEST-boot", profile=V6, current=lambda: None)
        assert "version" not in events
        return
    result = m.preflight(boot_id="TEST-boot", profile=V6, current=lambda: None)
    assert events.index("compiled") < events.index("export-ABI") < events.index("version")
    assert result["readonly"] and not result["capture_ready"] and not result["execution_enabled"]
    control["export-lost"] = True
    with pytest.raises(ValueError):
        m.preflight(boot_id="TEST-boot", profile=V6, current=lambda: None)
    assert events.count("export-ABI") == 2
