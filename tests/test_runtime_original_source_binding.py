"""Original frame source composition, with LOCAL TEST declarations only."""

import ast
import inspect
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from uuid import uuid4

import pytest
import test_runtime_first_observation_preflight as observation_fixtures
import test_runtime_gpu_host_execution as execution_fixtures
from gpu_platform_agent import runtime_gpu_host_execution as execution
from gpu_platform_agent.runtime_gpu_release_sources import CLASSES, inputs
from gpu_platform_evidence import canonical
from test_runtime_gpu_release_sources import v3

from scripts import runtime_original_native_frame as frame

planned = observation_fixtures.planned
declaration = execution_fixtures.declaration
target = execution_fixtures.target


def bind(value, sources):
    entry = getattr(frame, "bind_original_release_sources", None)
    if entry is not None:
        return entry(value, sources)
    # Execute the original official loop, not a hand-written model. This
    # reproduces the missing-v2-key failure before extracting the helper.
    tree = ast.parse(inspect.getsource(frame))
    loop = next(
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.For)
        and ast.unparse(node.target) == "kind"
        and "execution['release_sources']" in ast.unparse(node)
    )
    namespace = dict(execution=deepcopy(value), x=dict(source_inputs=sources), uuid4=uuid4)
    exec(
        compile(ast.Module(body=[loop], type_ignores=[]), "<original-source-loop>", "exec"),
        namespace,
    )
    return namespace["execution"]


def test_original_v2_binds_no_release_sources_before_observation(planned):
    value = planned[0]["execution"]
    before = canonical(value)
    result = bind(value, {})
    assert canonical(result) == before == canonical(value)
    assert result is not value and "driver" not in result and "release_sources" not in result
    document = deepcopy(planned[0])
    document["execution"] = result
    report = observation_fixtures.module.probe_template(document, planned[1], planned[2])
    assert report["driver_query_required"] is False
    assert report["capture_started"] is report["source_authenticated"] is False


def test_v2_never_reads_even_supplied_unrelated_release_metadata(planned):
    value = planned[0]["execution"]
    result = bind(value, {kind: None for kind, _, _ in CLASSES})
    assert canonical(result) == canonical(value)


@pytest.fixture
def released(planned, declaration):
    value = deepcopy(planned[0]["execution"])
    value["bound_profile"] = execution.RELEASE_PROFILE
    configured = v3(declaration)
    for key in ("driver", "release_sources"):
        value[key] = configured[key]
    sources = {
        kind: dict(source=deepcopy(value["release_sources"][kind]["source"]))
        for kind, _, _ in CLASSES
    }
    for kind, item in sources.items():
        for field in ("directory", "key_file", "registration_file"):
            item["source"][field] = "/TEST/fresh-original/" + kind + "/" + field
    return value, sources


def test_v3_retains_driver_and_all_three_sources_with_fresh_distinct_sessions(released, planned):
    value, sources = released
    before = canonical((value, sources))
    result = bind(value, sources)
    assert canonical((value, sources)) == before
    assert result["driver"] == value["driver"]
    actual = inputs(result["release_sources"])
    assert set(actual) == {"profile", *(kind for kind, _, _ in CLASSES)}
    assert not (
        {actual[k]["session_id"] for k, _, _ in CLASSES}
        & {value["release_sources"][k]["session_id"] for k, _, _ in CLASSES}
    )
    for kind, _, _ in CLASSES:
        assert actual[kind]["source"] == sources[kind]["source"]
    for key in value.keys() - {"release_sources"}:
        assert canonical(result[key]) == canonical(value[key])
    document = deepcopy(planned[0])
    document["execution"] = result
    prepared = observation_fixtures.compiler.prepare_template(document)
    assert canonical(prepared) == canonical(document)


@pytest.mark.parametrize("fault", ["unknown", "base", "driver-in-v2", "release-in-v2"])
def test_observation_mode_is_explicit_and_cannot_drop_release_fields(planned, fault):
    value = planned[0]["execution"]
    if fault == "unknown":
        value["bound_profile"] = "TEST unsupported"
    elif fault == "base":
        value["bound_profile"] = execution.PROFILE
    else:
        value["driver" if fault == "driver-in-v2" else "release_sources"] = {}
    before = canonical(value)
    with pytest.raises((ValueError, KeyError, TypeError)):
        bind(value, {})
    assert canonical(value) == before


@pytest.mark.parametrize(
    "fault",
    [
        "missing-driver",
        "missing-declared-sources",
        "bad-declared-profile",
        "extra-declared-field",
        "missing-original",
        "bad-original",
        "shared-directory",
        "shared-key",
        "shared-registration",
        "extra-original-field",
    ],
)
def test_v3_bad_or_partial_input_never_becomes_observation_or_partial_output(released, fault):
    value, sources = released
    if fault == "missing-driver":
        del value["driver"]
    elif fault == "missing-declared-sources":
        del value["release_sources"]
    elif fault == "bad-declared-profile":
        value["release_sources"]["profile"] = "TEST wrong"
    elif fault == "extra-declared-field":
        value["release_sources"]["authority"] = True
    elif fault == "missing-original":
        del sources["physical_release"]
    elif fault == "bad-original":
        sources["physical_release"]["source"]["profile"] = "TEST wrong"
    elif fault.startswith("shared-"):
        key = {
            "shared-directory": "directory",
            "shared-key": "key_file",
            "shared-registration": "registration_file",
        }[fault]
        sources["physical_release"]["source"][key] = sources["launch_fence"]["source"][key]
    else:
        sources["physical_release"]["source"]["authority"] = True
    before = canonical((value, sources))
    with pytest.raises((ValueError, KeyError, TypeError)):
        bind(value, sources)
    assert canonical((value, sources)) == before


def test_repeated_and_competing_preparations_are_not_a_cached_session_or_grant(released):
    value, sources = released
    before = canonical((value, sources))
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: bind(value, sources), range(16)))
    assert canonical((value, sources)) == before
    assert (
        len(
            {
                result["release_sources"][kind]["session_id"]
                for result in results
                for kind, _, _ in CLASSES
            }
        )
        == 48
    )
    del sources["physical_release"]
    with pytest.raises((ValueError, KeyError)):
        bind(value, sources)


def test_official_frame_uses_binding_before_full_compiler_and_probe():
    tree = ast.parse(inspect.getsource(frame._main))
    calls = [
        n
        for n in ast.walk(tree)
        if isinstance(n, ast.Call)
        and isinstance(n.func, ast.Name)
        and n.func.id == "bind_original_release_sources"
    ]
    assert len(calls) == 1
    call = calls[0]
    assert ast.unparse(call.args[0]) == "execution"
    assert ast.unparse(call.args[1]) == "x['source_inputs']"
    full = [
        n.lineno
        for n in ast.walk(tree)
        if isinstance(n, ast.Call)
        and isinstance(n.func, ast.Name)
        and n.func.id == "prepare_template"
    ]
    assert full and call.lineno < min(full)
    assert "probe_template" in inspect.getsource(frame._main)
