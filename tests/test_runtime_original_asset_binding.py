"""LOCAL TEST operator assets only; no current source or native/physical authority."""

import ast
import inspect
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path

import pytest
from gpu_platform_agent.runtime_member_compile import prepare_template
from gpu_platform_evidence import canonical
from test_runtime_first_observation_preflight import planned as planned
from test_runtime_gpu_host_execution import declaration as declaration
from test_runtime_gpu_host_execution import target as target

from scripts import runtime_original_native_frame as frame


def bind(value, selected):
    entry = getattr(frame, "bind_original_assets", None)
    if entry is not None:
        return entry(value, selected)
    # Execute the exact old main-frame relocation expression. A different
    # original archive/key prefix is not the template's runtime prefix.
    node = next(
        n
        for n in ast.walk(ast.parse(inspect.getsource(frame._main)))
        if isinstance(n, ast.Assign)
        and ast.unparse(n.targets[0]) == "document"
        and "canonical(document)" in ast.unparse(n.value)
        and ".replace(" in ast.unparse(n.value)
    )
    scope = dict(
        document=dict(prefix="/TEST/old-runtime", execution=deepcopy(value)),
        old=Path("/TEST/old-runtime"),
        prefix=Path("/TEST/new-runtime"),
        stage=Path("/TEST/new-stage"),
        v=dict(template_stage="/TEST/old-stage"),
        canonical=canonical,
        json=__import__("json"),
    )
    exec(
        compile(ast.Module(body=[node], type_ignores=[]), "<original-asset-relocation>", "exec"),
        scope,
    )
    return scope["document"]["execution"]


@pytest.fixture
def assets(planned):
    value = deepcopy(planned[0]["execution"])
    for kind in ("sandbox", "gpu"):
        value[kind]["key_file"] = "/TEST/old-keys/" + kind + ".key"
        value[kind]["archive"] = "/TEST/old-images/" + kind + ".tar"
    selected = dict(
        keys=dict(
            keys={k: dict(path="/TEST/selected-keys/" + k + ".key") for k in ("sandbox", "gpu")}
        ),
        pause=dict(
            archive="/TEST/selected-images/pause.tar",
            reference="registry.invalid/approved-pause@sha256:" + "a" * 64,
            **deepcopy(value["sandbox"]["user"]),
        ),
        user_archive=dict(destination="/TEST/selected-application/program.tar"),
    )
    return value, selected


def test_original_frame_uses_explicit_current_keys_not_unrelated_old_prefix(assets):
    value, selected = assets
    result = bind(value, selected)
    for kind in ("sandbox", "gpu"):
        assert result[kind]["key_file"] == selected["keys"]["keys"][kind]["path"]


def test_original_frame_uses_explicit_current_archives_and_pause_policy(assets):
    value, selected = assets
    result = bind(value, selected)
    assert result["sandbox"]["archive"] == selected["pause"]["archive"]
    assert result["sandbox"]["reference"] == selected["pause"]["reference"]
    assert result["sandbox"]["user"] == {k: selected["pause"][k] for k in value["sandbox"]["user"]}
    assert result["gpu"]["archive"] == selected["user_archive"]["destination"]


def test_detached_binding_is_pure_and_other_authority_fields_unchanged(assets, monkeypatch):
    value, selected = assets
    before = canonical((value, selected))
    monkeypatch.setattr(os, "open", lambda *_a, **_kw: pytest.fail("IO"))
    monkeypatch.setattr(subprocess, "run", lambda *_a, **_kw: pytest.fail("RPC"))
    result = bind(value, selected)
    assert canonical((value, selected)) == before
    assert result is not value
    for kind in ("sandbox", "gpu"):
        for key in value[kind].keys() - {"key_file", "archive", "reference", "user"}:
            assert canonical(result[kind][key]) == canonical(value[kind][key])
    for key in value.keys() - {"sandbox", "gpu"}:
        assert canonical(result[key]) == canonical(value[key])
    result["sandbox"]["user"]["supplemental_groups"].append(7)
    assert canonical((value, selected)) == before


@pytest.mark.parametrize(
    "fault",
    [
        "missing-keys",
        "missing-gpu-key",
        "shared-key",
        "relative-key",
        "traversal-key",
        "null-key",
        "missing-pause",
        "bad-reference",
        "relative-pause",
        "bad-user",
        "bad-groups",
        "missing-user-archive",
        "relative-user-archive",
    ],
)
def test_bad_explicit_selection_never_falls_back_to_old_assets(assets, fault):
    value, selected = assets
    if fault == "missing-keys":
        del selected["keys"]
    elif fault == "missing-gpu-key":
        del selected["keys"]["keys"]["gpu"]
    elif fault == "shared-key":
        selected["keys"]["keys"]["gpu"]["path"] = selected["keys"]["keys"]["sandbox"]["path"]
    elif fault in {"relative-key", "traversal-key", "null-key"}:
        selected["keys"]["keys"]["gpu"]["path"] = {
            "relative-key": "TEST/key",
            "traversal-key": "/TEST/../key",
            "null-key": None,
        }[fault]
    elif fault == "missing-pause":
        del selected["pause"]
    elif fault == "bad-reference":
        selected["pause"]["reference"] = "registry.invalid/pause:latest"
    elif fault == "relative-pause":
        selected["pause"]["archive"] = "TEST/pause.tar"
    elif fault == "bad-user":
        selected["pause"]["run_as_user"] = True
    elif fault == "bad-groups":
        selected["pause"]["supplemental_groups"] = None
    elif fault == "missing-user-archive":
        del selected["user_archive"]
    else:
        selected["user_archive"]["destination"] = "TEST/app.tar"
    before = canonical((value, selected))
    with pytest.raises((ValueError, KeyError, TypeError)):
        bind(value, selected)
    assert canonical((value, selected)) == before


def test_explicit_external_shared_image_prefix_is_not_forbidden_or_copied(assets):
    value, selected = assets
    selected["user_archive"]["destination"] = selected["pause"]["archive"]
    result = bind(value, selected)
    assert result["sandbox"]["archive"] == result["gpu"]["archive"]
    assert result["sandbox"]["key_file"] != result["gpu"]["key_file"]


def test_full_compiler_still_rejects_unrelated_bad_operator_policy(assets, planned):
    value, selected = assets
    doc = deepcopy(planned[0])
    doc["execution"] = bind(value, selected)
    assert prepare_template(doc) == doc
    doc["execution"]["permission"]["server"] = "http://TEST.invalid"
    with pytest.raises(ValueError):
        prepare_template(doc)


def test_competing_and_repeated_composition_never_caches_or_mutates_assets(assets):
    value, selected = assets
    before = canonical((value, selected))
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: bind(value, selected), range(16)))
    assert canonical((value, selected)) == before
    assert all(canonical(r) == canonical(results[0]) for r in results)
    selected["keys"]["keys"]["gpu"]["path"] = "/TEST/different-current/gpu.key"
    assert bind(value, selected)["gpu"]["key_file"] != results[0]["gpu"]["key_file"]


def test_new_process_uses_selected_assets_and_has_no_old_selection_cache(assets):
    value, selected = assets
    code = """import json,sys
from scripts.runtime_original_native_frame import bind_original_assets
v=json.load(sys.stdin)
try:
 result=bind_original_assets(v['execution'],v['selected'])
 print(json.dumps(dict(result=result)))
except (KeyError,TypeError,ValueError):
 print(json.dumps(dict(rejected=True)))
"""

    def child():
        result = subprocess.run(
            [sys.executable, "-B", "-c", code],
            input=canonical(dict(execution=value, selected=selected)),
            capture_output=True,
            check=True,
            timeout=20,
        )
        return json.loads(result.stdout)

    assert child()["result"]["gpu"]["key_file"] == selected["keys"]["keys"]["gpu"]["path"]
    del selected["keys"]["keys"]["gpu"]
    assert child() == dict(rejected=True)


def test_official_frame_binds_assets_before_full_compile_preflight_and_journal():
    tree = ast.parse(inspect.getsource(frame._main))
    calls = [
        n
        for n in ast.walk(tree)
        if isinstance(n, ast.Call)
        and isinstance(n.func, ast.Name)
        and n.func.id == "bind_original_assets"
    ]
    assert len(calls) == 1
    assert ast.unparse(calls[0].args[0]) == "execution"
    assert ast.unparse(calls[0].args[1]) == "x"
    source = inspect.getsource(frame._main)
    assert (
        source.index("bind_original_assets(")
        < source.index("prepare_template(document)")
        < source.index('["probe_template"](')
    )
