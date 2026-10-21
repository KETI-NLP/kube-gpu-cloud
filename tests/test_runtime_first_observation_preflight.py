"""Full TEST operator templates; no real host/GPU/source/grant is supplied."""

import ast
import inspect
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy

import pytest
from gpu_platform_agent import runtime_gpu_host_execution as execution
from gpu_platform_agent import runtime_gsp_origin as origin
from gpu_platform_agent import runtime_member_compile as compiler
from gpu_platform_agent import runtime_rm_history_capture as history
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.runtime_target_driver import V6
from test_runtime_gpu_host_execution import declaration as declaration
from test_runtime_gpu_host_execution import target as target
from test_runtime_gpu_infrastructure import declared as participants
from test_runtime_gpu_release_sources import v3
from test_runtime_member_prepare import pending

from scripts import runtime_first_driver_probe as module
from scripts import runtime_original_native_frame as frame


@pytest.fixture
def planned(declaration, monkeypatch):
    from gpu_platform_agent import gsp_origin_trace, runtime_target_driver_preflight

    doc, _, _ = pending(declaration)
    value = doc["execution"]
    value["bound_profile"] = execution.INFRASTRUCTURE_PROFILE
    scope = deepcopy(value["gpu"]["mapping"]["scope"])
    value["infrastructure"] = participants()
    value["infrastructure"]["scope"] = deepcopy(scope)
    for row in value["infrastructure"]["participants"]:
        row["process"]["boot_id"] = scope["boot_id"]
    value.update(
        target_driver_observation=V6,
        gsp_origin_observation=origin.PROFILE,
        rm_history_observation=history.ROOT_FREE_PROFILE,
    )
    assert canonical(compiler.prepare_template(doc)) == canonical(doc)
    events = []
    controls = {"revoked": False, "fault": None}

    def current():
        if controls["revoked"]:
            raise ValueError("TEST current authorization revoked")
        events.append("current")

    def observed(kind, **kwargs):
        assert kwargs["boot_id"] == scope["boot_id"] and kwargs["current"] is current
        current()
        events.append(kind)
        if controls["fault"] == kind:
            raise ValueError("TEST original compatibility unreadable")
        if controls["fault"] == kind + "-revoke":
            controls["revoked"] = True
        return {"TEST-original-readonly-port": kind, "capture_ready": False}

    monkeypatch.setattr(gsp_origin_trace, "preflight", lambda **kw: observed("gsp", **kw))
    monkeypatch.setattr(
        runtime_target_driver_preflight, "preflight", lambda **kw: observed("target", **kw)
    )
    monkeypatch.setattr(module, "probe_isolated", lambda *_a, **_kw: pytest.fail("NVML queried"))
    return doc, scope, current, events, controls


def run(planned):
    doc, scope, current, *_ = planned
    # Reproduce the old official frame's execution-only call before the new
    # template entry exists. Losing that entry again must fail this regression.
    entry = getattr(module, "probe_template", None)
    return (
        module.probe_execution(doc["execution"], scope, current)
        if entry is None
        else entry(doc, scope, current)
    )


def test_existing_observation_v2_prepares_without_unrelated_return_query(planned):
    doc, scope, _, events, _ = planned
    original = canonical(doc)
    result = run(planned)
    assert canonical(doc) == original
    assert result["bound_profile"] == execution.INFRASTRUCTURE_PROFILE
    assert result["scope"] == scope and result["template_sha256"] == digest(doc)
    assert [s for s in events if s != "current"] == ["gsp", "target"]
    assert result["driver_query_required"] is False and "ALL_mode" not in result
    assert all(
        result[k] is False
        for k in (
            "capture_started",
            "source_authenticated",
            "native_invoked",
            "quiescence_verified",
            "physical_or_execution_or_accounting_authority",
        )
    )


@pytest.mark.parametrize(
    "fault",
    [
        "wrong-node",
        "wrong-boot",
        "wrong-cluster",
        "base-v1",
        "unknown-mode",
        "release-missing-driver",
        "release-field-in-v2",
        "driver-in-v2",
        "no-capture",
        "no-history",
        "wrong-history",
        "wrong-capture",
        "source-field",
        "http-permission",
        "host-namespace",
        "invalid-runtime",
        "extra-template-field",
    ],
)
def test_policy_scope_and_mode_rejection_precedes_native_queries(planned, fault):
    doc, scope, _, events, _ = planned
    value = doc["execution"]
    if fault.startswith("wrong-") and fault.split("-", 1)[1] in {"node", "boot", "cluster"}:
        field = {"node": "node_uid", "boot": "boot_id", "cluster": "cluster_uid"}[
            fault.split("-", 1)[1]
        ]
        scope[field] = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
    elif fault == "base-v1":
        value["bound_profile"] = execution.PROFILE
        del value["infrastructure"]
    elif fault == "unknown-mode":
        value["bound_profile"] = "TEST unknown"
    elif fault == "release-missing-driver":
        value["bound_profile"] = execution.RELEASE_PROFILE
    elif fault == "release-field-in-v2":
        value["release_sources"] = {}
    elif fault == "driver-in-v2":
        value["driver"] = {}
    elif fault == "no-capture":
        for field in (
            "gsp_origin_observation",
            "target_driver_observation",
            "rm_history_observation",
        ):
            del value[field]
    elif fault == "no-history":
        del value["rm_history_observation"]
    elif fault == "wrong-history":
        value["rm_history_observation"] = history.PROFILE
    elif fault == "wrong-capture":
        value["target_driver_observation"] = "TEST unsupported"
    elif fault == "source-field":
        value["source"]["caller_authority"] = True
    elif fault == "http-permission":
        value["permission"]["server"] = "http://central.invalid"
    elif fault == "host-namespace":
        doc["create_config"]["linux"]["security_context"]["namespace_options"]["network"] = 2
    elif fault == "invalid-runtime":
        doc["runtime_config_base64"] = "not-base64!"
    else:
        doc["authority"] = True
    with pytest.raises((ValueError, KeyError, TypeError)):
        run(planned)
    assert [e for e in events if e != "current"] == []


@pytest.mark.parametrize("fault", ["gsp", "target", "gsp-revoke", "target-revoke"])
def test_failed_or_revoked_observation_never_falls_back_to_ALL(planned, fault):
    planned[-1]["fault"] = fault
    with pytest.raises(ValueError):
        run(planned)


def test_preflight_result_is_not_cached_after_current_revocation(planned):
    run(planned)
    planned[-1]["revoked"] = True
    before = list(planned[-2])
    with pytest.raises(ValueError):
        run(planned)
    assert planned[-2] == before


@pytest.mark.parametrize("reject", [False, True])
def test_release_v3_still_uses_its_mandatory_ALL_path(planned, declaration, monkeypatch, reject):
    doc, scope, current, events, _ = planned
    released = v3(declaration)
    doc["execution"]["bound_profile"] = execution.RELEASE_PROFILE
    for key in ("driver", "release_sources"):
        doc["execution"][key] = released[key]
    calls = []

    def mandatory(value, expected, callback):
        assert value["driver"] == released["driver"] and expected == scope and callback is current
        calls.append("ALL")
        if reject:
            raise ValueError("TEST original ALL rejected")
        return {"ALL_mode": 3, "physical_or_execution_or_accounting_authority": False}

    monkeypatch.setattr(module, "probe_execution", mandatory)
    if reject:
        with pytest.raises(ValueError):
            run(planned)
    else:
        assert run(planned)["ALL_mode"] == 3
    assert calls == ["ALL"] and not any(e in {"gsp", "target"} for e in events)


def test_independent_competing_readonly_plans_do_not_create_a_shared_grant(planned):
    before = canonical(planned[0])
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: run(planned), range(16)))
    assert len({canonical(r) for r in results}) == 1 and canonical(planned[0]) == before


def test_official_frame_uses_the_whole_validated_operator_template():
    tree = ast.parse(inspect.getsource(frame))
    calls = [
        n
        for n in ast.walk(tree)
        if isinstance(n, ast.Call)
        and isinstance(n.func, ast.Subscript)
        and isinstance(n.func.value, ast.Name)
        and n.func.value.id == "probe_namespace"
    ]
    assert len(calls) == 1 and ast.literal_eval(calls[0].func.slice) == "probe_template"
    assert isinstance(calls[0].args[0], ast.Name) and calls[0].args[0].id == "document"
