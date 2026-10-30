"""Official v4 template/binding path; remote/Pod/native positives are TEST."""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy

import pytest
from gpu_platform_agent import runtime_gpu_host_execution as execution
from gpu_platform_agent import runtime_gpu_operating_sources as operating
from gpu_platform_agent import runtime_member_compile as compiler
from gpu_platform_agent import runtime_member_resolution as resolution
from gpu_platform_evidence import canonical, digest
from test_runtime_gpu_host_execution import declaration as declaration
from test_runtime_gpu_host_execution import target as target
from test_runtime_gpu_operating_sources import v4
from test_runtime_member_prepare import pending

from scripts import runtime_first_driver_probe as probe
from scripts import runtime_original_native_frame as frame


@pytest.fixture
def planned(declaration):
    document, member, case = pending(declaration)
    selected = v4(declaration)
    document["execution"].update(
        bound_profile=execution.OPERATING_PROFILE,
        infrastructure=deepcopy(selected["infrastructure"]),
        operating_release=deepcopy(selected["operating_release"]),
    )
    return document, member, case


def test_operating_template_prepare_complete_and_current_member_bind(planned, monkeypatch):
    document, member, case = planned
    original = canonical(document)
    prepared = compiler.prepare_template(document)
    assert canonical(prepared) == original and prepared is not document
    compiled = compiler.complete_template(prepared, member)
    assert compiled["bound_profile"] == execution.OPERATING_PROFILE
    assert compiled["operating_release"] == document["execution"]["operating_release"]
    graph, remote, queries = case[4], case[-2], case[-1]
    monkeypatch.setattr(resolution, "KubernetesHTTPS", lambda _: graph.upstream)
    current = []
    bound = resolution.bind_execution(compiled, remote, current=lambda: current.append(1))
    assert execution.inputs(bound) == bound and bound["profile"] == execution.OPERATING_PROFILE
    assert bound["operating_release"] == compiled["operating_release"]
    assert "driver" not in bound and "release_sources" not in bound
    assert queries == [member["member_selector"]] and current
    assert canonical(document) == original


def test_original_frame_binds_explicit_operating_session_not_new_identity(planned):
    value = planned[0]["execution"]
    supplied = deepcopy(value["operating_release"])
    supplied.pop("profile")
    supplied["source"]["directory"] = "/TEST/original-operating-source"
    sources = {"operational_release": supplied}
    original = canonical((value, sources))
    result = frame.bind_original_release_sources(value, sources)
    assert result is not value
    assert result["operating_release"] == dict(profile=operating.PROFILE, **supplied)
    assert result["operating_release"]["session_id"] == value["operating_release"]["session_id"]
    assert canonical((value, sources)) == original
    for key in value.keys() - {"operating_release"}:
        assert canonical(result[key]) == canonical(value[key])


def test_operating_preflight_is_deny_only_no_driver_capture_source_or_IO(planned, monkeypatch):
    import os

    from gpu_platform_agent import runtime_gpu_operating_sources

    document = planned[0]
    original = canonical(document)
    scope = deepcopy(document["execution"]["gpu"]["mapping"]["scope"])
    checks = []
    monkeypatch.setattr(os, "open", lambda *_a, **_kw: pytest.fail("file IO"))
    monkeypatch.setattr(probe, "probe_execution", lambda *_a, **_kw: pytest.fail("physical ALL"))
    monkeypatch.setattr(probe, "_capture_preflight", lambda *_a, **_kw: pytest.fail("capture"))
    monkeypatch.setattr(
        runtime_gpu_operating_sources,
        "RuntimeReleaseSource",
        lambda *_a, **_kw: pytest.fail("source opened"),
    )
    result = probe.probe_template(document, scope, lambda: checks.append(1))
    assert result["bound_profile"] == execution.OPERATING_PROFILE
    assert result["scope"] == scope and result["template_sha256"] == digest(document)
    assert result["operating_release_sha256"] == digest(document["execution"]["operating_release"])
    assert len(checks) >= 3 and canonical(document) == original
    assert "ALL_mode" not in result
    assert all(
        result[k] is False
        for k in (
            "driver_query_required",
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
        "driver",
        "release_sources",
        "target_driver_observation",
        "gsp_origin_observation",
        "rm_history_observation",
        "gsp_observer",
        "observation_control",
        "source-profile",
        "session",
        "relative-key",
        "infrastructure-scope",
        "missing-infrastructure",
        "fallback",
    ],
)
def test_operating_mode_mixing_and_invalid_policy_rejected_before_prepare(planned, fault):
    document = planned[0]
    value = document["execution"]
    if fault in {
        "driver",
        "release_sources",
        "target_driver_observation",
        "gsp_origin_observation",
        "rm_history_observation",
        "gsp_observer",
        "observation_control",
    }:
        value[fault] = {}
    elif fault == "source-profile":
        value["operating_release"]["profile"] = "runtime-gpu-original-release-sources/v1"
    elif fault == "session":
        value["operating_release"]["session_id"] = "not-a-session"
    elif fault == "relative-key":
        value["operating_release"]["source"]["key_file"] = "relative"
    elif fault == "infrastructure-scope":
        value["infrastructure"]["scope"]["node_uid"] = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
    elif fault == "missing-infrastructure":
        del value["infrastructure"]
    else:
        value["bound_profile"] = execution.RELEASE_PROFILE
    original = canonical(document)
    with pytest.raises((ValueError, KeyError, TypeError)):
        compiler.prepare_template(document)
    assert canonical(document) == original


@pytest.mark.parametrize("field", ["cluster_uid", "node_uid", "boot_id"])
def test_preflight_expected_scope_mismatch_cannot_pass(planned, field):
    document = planned[0]
    scope = deepcopy(document["execution"]["gpu"]["mapping"]["scope"])
    scope[field] = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
    with pytest.raises(ValueError):
        probe.probe_template(document, scope, lambda: None)


@pytest.mark.parametrize("at", [1, 2, 3])
def test_each_new_preflight_rechecks_current_and_never_reuses_prior_report(planned, at):
    document = planned[0]
    scope = document["execution"]["gpu"]["mapping"]["scope"]
    probe.probe_template(document, scope, lambda: None)
    calls = []

    def current():
        calls.append(1)
        if len(calls) == at:
            raise ValueError("TEST current revoked")

    with pytest.raises(ValueError, match="TEST current revoked"):
        probe.probe_template(document, scope, current)
    assert len(calls) == at


def test_concurrent_preflight_and_reopened_template_never_mutate_session(planned):
    document = planned[0]
    scope = document["execution"]["gpu"]["mapping"]["scope"]
    original = canonical(document)
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(
            pool.map(lambda _: probe.probe_template(document, scope, lambda: None), range(16))
        )
    assert len({canonical(r) for r in results}) == 1 and canonical(document) == original
    import json

    reopened = json.loads(original)
    assert probe.probe_template(reopened, scope, lambda: None) == results[0]
    supplied = deepcopy(reopened["execution"]["operating_release"])
    supplied.pop("profile")
    bound = frame.bind_original_release_sources(
        reopened["execution"], {"operational_release": supplied}
    )
    assert bound["operating_release"] == document["execution"]["operating_release"]


@pytest.mark.parametrize("fault", ["missing", "extra", "old-profile", "session", "relative-key"])
def test_frame_rejects_bad_original_operating_inputs_without_mutating_template(planned, fault):
    value = planned[0]["execution"]
    supplied = deepcopy(value["operating_release"])
    supplied.pop("profile")
    if fault == "extra":
        supplied["callback"] = True
    elif fault == "old-profile":
        supplied["profile"] = "runtime-gpu-original-release-sources/v1"
    elif fault == "session":
        supplied["session_id"] = False
    elif fault == "relative-key":
        supplied["source"]["key_file"] = "relative"
    sources = {} if fault == "missing" else {"operational_release": supplied}
    original = canonical((value, sources))
    with pytest.raises((ValueError, KeyError, TypeError)):
        frame.bind_original_release_sources(value, sources)
    assert canonical((value, sources)) == original
