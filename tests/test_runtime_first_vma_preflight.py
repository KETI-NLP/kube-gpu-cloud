"""Official VMA preparation with TEST metadata ports; no host/source authority."""

import pytest
from gpu_platform_agent import rm_vma_custody_capture as custody
from gpu_platform_agent import runtime_rm_cleanup_probe as context
from gpu_platform_agent import runtime_rm_history_capture as history
from gpu_platform_agent import runtime_rm_vma_layout as layout
from gpu_platform_agent import runtime_target_driver_preflight as target_preflight
from gpu_platform_evidence import canonical, digest
from test_runtime_first_observation_preflight import planned as planned  # noqa: F401
from test_runtime_first_observation_preflight import run
from test_runtime_gpu_host_execution import declaration as declaration  # noqa: F401
from test_runtime_gpu_host_execution import target as target  # noqa: F401
from test_runtime_gpu_release_sources import v3

from scripts import runtime_first_driver_probe as module
from scripts import runtime_original_native_frame as frame


@pytest.fixture(
    params=[
        history.VMA_CUSTODY_PROFILE,
        history.VMA_JOINT_PROFILE,
        history.VMA_CONTEXT_PROFILE,
        history.CLIENT_STORAGE_PROFILE,
    ]
)
def vma(planned, monkeypatch, request):
    doc, scope, current, events, controls = planned
    doc["execution"]["rm_history_observation"] = request.param

    def original():
        events.append("vma-current")
        current()
        if controls["fault"] == "context":
            raise ValueError("TEST original context lost")

    def bound(boot, callback, *, driver):
        assert boot == scope["boot_id"] and callback is current and driver is True
        events.append("vma-context")
        original()
        return original, 100, 100  # TEST ownership only, not an actual host PID.

    def public(callback, **kwargs):
        assert kwargs == (
            dict(joint=True)
            if request.param
            in {
                history.VMA_JOINT_PROFILE,
                history.VMA_CONTEXT_PROFILE,
                history.CLIENT_STORAGE_PROFILE,
            }
            else {}
        )
        assert callback is original
        original()
        events.append("vma-layout")
        if controls["fault"] == "layout":
            raise ValueError("TEST public ABI unreadable")
        if controls["fault"] == "revoke":
            controls["revoked"] = True
        return tuple(reversed(layout.LAYOUT)) if controls["fault"] == "different" else layout.LAYOUT

    monkeypatch.setattr(context, "_context", bound)
    monkeypatch.setattr(layout, "public_layout", public)

    def mapping_abi(callback):
        assert request.param in {history.VMA_CONTEXT_PROFILE, history.CLIENT_STORAGE_PROFILE}
        assert callback is original
        assert "vma-layout" in events
        original()
        events.append("mapping-ABI")
        if controls["fault"] == "mapping-ABI":
            raise ValueError("TEST unsupported mapping ABI")

    monkeypatch.setattr(custody, "_context_abi", mapping_abi)
    return planned


def test_official_VMA_template_reaches_exact_public_ABI_before_any_reservation(vma):
    doc, _, _, events, _ = vma
    before = canonical(doc)
    result = run(vma)
    assert canonical(doc) == before and result["template_sha256"] == digest(doc)
    assert events.index("target") < events.index("vma-context") < events.index("vma-layout")
    assert result["target_driver_preflight"]["rm_vma_public_layout"] == list(layout.LAYOUT)
    assert (
        result["target_driver_preflight"]["rm_history_observation"]
        == doc["execution"]["rm_history_observation"]
    )
    assert result["driver_query_required"] is False and "ALL_mode" not in result
    for key in (
        "capture_started",
        "source_authenticated",
        "native_invoked",
        "quiescence_verified",
        "physical_or_execution_or_accounting_authority",
    ):
        assert result[key] is False


@pytest.mark.parametrize("fault", ["context", "layout", "different", "revoke", "gsp", "target"])
def test_failed_ABI_or_current_never_falls_back_or_returns_ready(vma, fault):
    vma[-1]["fault"] = fault
    with pytest.raises(ValueError):
        run(vma)
    if fault in {"gsp", "target"}:
        assert "vma-context" not in vma[-2]


def test_fresh_invocation_rechecks_ABI_after_earlier_success(vma):
    run(vma)
    vma[-1]["fault"] = "layout"
    with pytest.raises(ValueError):
        run(vma)
    assert vma[-2].count("vma-layout") == 2


def test_revoked_restart_does_not_reuse_prior_readability(vma):
    run(vma)
    before = list(vma[-2])
    vma[-1]["revoked"] = True
    with pytest.raises(ValueError):
        run(vma)
    assert vma[-2] == before


@pytest.mark.parametrize("field", ["driver", "release_sources"])
def test_mixed_return_policy_still_rejected_before_VMA_metadata(vma, field):
    vma[0]["execution"][field] = {}
    with pytest.raises(ValueError):
        run(vma)
    assert not any(e in {"gsp", "target", "vma-context"} for e in vma[-2])


@pytest.mark.parametrize("reject", [False, True])
def test_VMA_in_release_v3_keeps_mandatory_ALL_after_ABI(vma, declaration, monkeypatch, reject):
    doc, scope, current, events, _ = vma
    released = v3(declaration)
    doc["execution"]["bound_profile"] = released["profile"]
    for key in ("driver", "release_sources"):
        doc["execution"][key] = released[key]

    def query(value, expected, callback, *, source):
        assert value == released["driver"] and expected == scope and callback is current and source
        assert "vma-layout" in events
        events.append("ALL")
        if reject:
            raise ValueError("TEST unsupported ALL, no observation fallback")
        return {"ALL_mode": 3, "physical_or_execution_or_accounting_authority": False}

    monkeypatch.setattr(module, "probe_isolated", query)
    if reject:
        with pytest.raises(ValueError):
            run(vma)
    else:
        result = run(vma)
        assert result["ALL_mode"] == 3
        assert result["target_driver_preflight"]["rm_vma_public_layout"] == list(layout.LAYOUT)
    assert events.count("ALL") == 1


def test_original_Root_Free_path_does_not_read_the_VMA_ABI(vma):
    vma[0]["execution"]["rm_history_observation"] = history.ROOT_FREE_PROFILE
    run(vma)
    assert "vma-context" not in vma[-2] and "vma-layout" not in vma[-2]


def test_official_source_assembly_preserves_VMA_without_reading_unrelated_release_inputs(vma):
    doc = vma[0]
    before = canonical(doc)
    bound = frame.bind_original_release_sources(doc["execution"], {})
    assert canonical(bound) == canonical(doc["execution"]) and bound is not doc["execution"]
    doc["execution"] = bound
    assert (
        run(vma)["target_driver_preflight"]["rm_history_observation"]
        == doc["execution"]["rm_history_observation"]
    )
    assert canonical(doc) == before


def test_VMA_report_does_not_mutate_the_original_target_readability_record(vma, monkeypatch):
    target_report = {"TEST-original-readonly-port": "target", "capture_ready": False}
    before = canonical(target_report)
    monkeypatch.setattr(target_preflight, "preflight", lambda **_: target_report)
    report = run(vma)
    assert canonical(target_report) == before
    assert report["target_driver_preflight"] is not target_report


@pytest.mark.parametrize("fault", ["context", "layout", "different", "revoke"])
def test_failed_VMA_release_preflight_cannot_query_ALL_or_downgrade(vma, declaration, fault):
    released = v3(declaration)
    value = vma[0]["execution"]
    value["bound_profile"] = released["profile"]
    for key in ("driver", "release_sources"):
        value[key] = released[key]
    vma[-1]["fault"] = fault
    # planned's original mandatory-query stub fails if called at all.
    with pytest.raises(ValueError):
        run(vma)
