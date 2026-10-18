"""Read-only eligibility before reserve; no actual kernel/verifier/GPU proof."""

from io import StringIO
from types import SimpleNamespace

import pytest
from gpu_platform_agent import gsp_origin_trace as origin
from gpu_platform_agent.runtime_gsp_origin import PROFILE
from gpu_platform_evidence.runtime_target_driver import PROFILE as DRIVER

from scripts import runtime_first_driver_probe as script


@pytest.mark.parametrize("traceable", [True, False, "duplicate"])
def test_readonly_eligibility_discards_address_without_opening_any_tracing_FD(
    monkeypatch, traceable
):
    calls = []
    monkeypatch.setattr(origin, "_context", lambda b, cb, **_: (cb, 0, 0))
    monkeypatch.setattr(origin, "_compiled_profile", lambda cb: (cb(), {"TEST-module": True})[1])
    monkeypatch.setattr(origin, "resolve_send", lambda cb: (cb(), 0x1000000)[1])
    text = "os_mem_copy [nvidia]\n" * (2 if traceable == "duplicate" else 1 if traceable else 0)
    monkeypatch.setattr(origin, "Path", lambda _: SimpleNamespace(open=lambda: StringIO(text)))
    if traceable is True:
        result = origin.preflight(boot_id="TEST-boot", current=lambda: calls.append(True))
        assert result["readonly"] and not result["capture_ready"]
        assert not result["physical_authority"] and not result["accounting_eligible"]
        assert "16777216" not in str(result) and "send_function" not in result
    else:
        with pytest.raises(ValueError):
            origin.preflight(boot_id="TEST-boot", current=lambda: calls.append(True))
    assert calls


@pytest.mark.parametrize("fault", [None, "gsp", "ALL"])
def test_closed_GSP_compatibility_precedes_mandatory_ALL_and_never_substitutes_for_it(
    monkeypatch, fault
):
    from gpu_platform_agent import runtime_target_driver_preflight as old

    events = []
    scope = dict(boot_id="TEST-boot")
    declared = dict(scope=scope)
    monkeypatch.setattr(script, "declaration", lambda _: None)
    monkeypatch.setattr(old, "preflight", lambda **_: {"TEST-old-compatibility": True})

    def diagnostic(**_):
        events.append("gsp-readonly")
        if fault == "gsp":
            raise ValueError("TEST incompatible")
        return {"readonly": True, "physical_authority": False}

    def mandatory(*_):
        events.append("mandatory-ALL")
        if fault == "ALL":
            raise ValueError("TEST unsupported ALL")
        return {"ALL_mode": 3}

    monkeypatch.setattr(origin, "preflight", diagnostic)
    monkeypatch.setattr(script, "probe", mandatory)
    monkeypatch.setattr(script, "probe_isolated", lambda *a, source: mandatory(*a))
    value = dict(driver=declared, target_driver_observation=DRIVER, gsp_origin_observation=PROFILE)
    if fault is None:
        result = script.probe_execution(value, scope, lambda: None)
        assert result["ALL_mode"] == 3 and not result["gsp_origin_preflight"]["physical_authority"]
    else:
        with pytest.raises(ValueError):
            script.probe_execution(value, scope, lambda: None)
    assert events == (["gsp-readonly"] if fault == "gsp" else ["gsp-readonly", "mandatory-ALL"])
