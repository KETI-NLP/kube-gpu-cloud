"""Existing committed Raw links only; never physical or full FD/VMA authority."""

import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import asdict, fields, replace

import pytest
from gpu_platform_agent import rm_outer_close_decode as outer
from gpu_platform_agent import rm_root_free_decode as roots
from test_rm_outer_close_decode import material as outer_material
from test_rm_root_free_decode import material, tracescope
from test_rm_root_lineage import altered


def decode(raw, scope):
    return roots.decode(raw, scope, current=lambda: scope)


def test_Root_file_lineage_retains_exact_original_close_and_private_object():
    scope = tracescope()
    raw = material(scope)
    before = deepcopy(raw)
    value = decode(raw, scope)
    file = value.roots[0].lineage.source
    assert file is value.roots[0].lineage.stored_OS_info
    assert file.outer_close is value.outer_spans[0]
    assert file.outer_close.original_file is value.original.original.files[0]
    assert file.file_release_entry_observed and file.file_release_return_observed
    assert file.private_cleanup_return_observed
    assert not value.roots[0].lineage.complete_Unix_FD_lifetime
    assert not value.physical_authority and raw == before


def changed(*, other=False, **options):
    scope, raw = altered(other=other)
    snapshot = outer_material(scope, **options)
    return scope, dict(
        raw, frames=(*raw["frames"][:26], *snapshot["frames"][-2:], *raw["frames"][28:])
    )


@pytest.mark.parametrize("private,status", [(3, 0), (7, 0), (27, -1), (27, 42)])
def test_outer_snapshot_is_not_replaced_by_later_private_cleanup_or_status(private, status):
    scope, raw = changed(private=private, status=status)
    before = deepcopy(raw)
    value = decode(raw, scope)
    file = value.roots[0].lineage.source
    assert file.file_release_entry_observed and file.file_release_return_observed
    assert file.outer_close.private_phase_at_return == private
    assert file.outer_close.close_status == status
    assert (
        file.private_cleanup_return_observed
    )  # Later snapshot, not a correction of the old return.
    assert all(
        getattr(file.outer_close, f.name) is False for f in fields(file.outer_close) if not f.init
    )
    assert not value.roots[0].lineage.firmware_completion_verified
    assert raw == before


def test_distinct_OS_info_file_has_its_own_pending_close_not_the_source_return():
    scope, raw = changed(other=True, pending=True)
    value = decode(raw, scope)
    line = value.roots[0].lineage
    assert line.source is not line.stored_OS_info
    assert line.source.outer_close is value.outer_spans[0]
    assert line.stored_OS_info.outer_close is value.outer_spans[1]
    assert line.source.file_release_return_observed
    assert line.stored_OS_info.file_release_entry_observed
    assert not line.stored_OS_info.file_release_return_observed
    assert line.stored_OS_info.outer_close.returned is None
    assert line.stored_OS_info.private_cleanup_return_observed


def test_missing_distinct_OS_info_close_is_not_filled_by_equal_task_or_source_close():
    scope, raw = changed(other=True, missing=True)
    line = decode(raw, scope).roots[0].lineage
    assert line.source.file_release_entry_observed
    assert line.stored_OS_info.outer_close is None
    assert not line.stored_OS_info.file_release_entry_observed
    assert not line.stored_OS_info.file_release_return_observed
    assert line.stored_OS_info.private_cleanup_return_observed


def test_no_outer_close_does_not_gain_file_release_from_private_free():
    scope = tracescope()
    raw = material(scope)
    fs = list(raw["frames"])
    fs[26], fs[27] = bytes(64), bytes(512)
    # No orphan firmware copy may claim a span that this new fixture omits.
    fs[28:] = [bytes(len(f)) for f in fs[28:]]
    value = decode(dict(raw, frames=tuple(fs)), scope)
    line = value.roots[0].lineage
    assert line.source.private_cleanup_return_observed
    assert line.source.outer_close is None
    assert not line.source.file_release_entry_observed
    assert not line.source.file_release_return_observed
    assert not line.complete_Unix_FD_lifetime and not value.physical_authority


@pytest.mark.parametrize(
    "fault",
    [
        "foreign-context",
        "foreign-span",
        "copied-file",
        "duplicate",
        "unknown",
        "null-file",
        "wrong-type",
        "list",
    ],
)
def test_equal_generation_from_other_decode_or_fabricated_join_never_adopted(fault):
    scope = tracescope()
    value = decode(material(scope), scope)
    other = decode(material(scope), scope)
    context, spans = value.original, value.outer_spans
    if fault == "foreign-context":
        context = other.original
    elif fault == "foreign-span":
        spans = other.outer_spans
    elif fault == "copied-file":
        spans = (replace(spans[0], original_file=replace(spans[0].original_file)), *spans[1:])
    elif fault == "duplicate":
        spans = (*spans, spans[0])
    elif fault == "unknown":
        spans = (replace(spans[0], private_generation=(scope.capture_epoch, 99)), *spans[1:])
    elif fault == "null-file":
        spans = (replace(spans[0], original_file=None), *spans[1:])
    elif fault == "wrong-type":
        spans = (None,)
    else:
        spans = list(spans)
    with pytest.raises(ValueError):
        outer.bindings(spans, context)
    with pytest.raises(ValueError):
        roots._lineages(context, spans)


@pytest.mark.parametrize(
    "flag", ["complete_Unix_FD_lifetime", "physical_authority", "firmware_completion_verified"]
)
def test_observed_file_release_does_not_make_existing_authority_flags_constructor_inputs(flag):
    scope = tracescope()
    value = decode(material(scope), scope)
    lineage = value.roots[0].lineage
    with pytest.raises(TypeError):
        type(lineage)(
            **{f.name: getattr(lineage, f.name) for f in fields(lineage) if f.init}, **{flag: True}
        )
    assert all(getattr(lineage, f.name) is False for f in fields(lineage) if not f.init)
    assert not value.original_source_authenticated and not value.accounting_eligible


def test_concurrent_pure_replays_keep_each_original_file_and_cannot_exchange_spans():
    scope = tracescope()
    raw = material(scope)
    before = deepcopy(raw)
    with ThreadPoolExecutor(max_workers=8) as pool:
        views = list(pool.map(lambda _: decode(raw, scope), range(16)))
    for index, value in enumerate(views):
        assert value.roots[0].lineage.source.outer_close is value.outer_spans[0]
        assert value.outer_spans[0].original_file is value.original.original.files[0]
        with pytest.raises(ValueError):
            roots._lineages(value.original, views[(index + 1) % len(views)].outer_spans)
    assert raw == before


def test_fresh_interpreters_reconstruct_same_links_but_not_previous_live_custody():
    scope, raw = changed(other=True, pending=True)
    before = deepcopy(raw)
    data = dict(
        scope=asdict(scope),
        mode=raw["mode"],
        frames=[f.hex() for f in raw["frames"]],
        status=raw["status"],
    )
    code = """
import json,sys
from gpu_platform_agent.rm_dispatch_windows import Scope
from gpu_platform_agent.rm_root_free_decode import decode
v=json.loads(sys.stdin.buffer.read())
s=Scope(**v.pop('scope'))
v['frames']=tuple(bytes.fromhex(f) for f in v['frames'])
x=decode(v,s,current=lambda:s)
l=x.roots[0].lineage
assert l.source.outer_close is x.outer_spans[0]
assert l.source.outer_close.original_file is x.original.original.files[0]
assert l.stored_OS_info.outer_close is x.outer_spans[1]
assert not l.complete_Unix_FD_lifetime and not x.physical_authority
print(json.dumps(dict(source_return=l.source.file_release_return_observed,
    stored_return=l.stored_OS_info.file_release_return_observed,physical_authority=x.physical_authority)))
"""
    env = dict(os.environ, PYTHONPATH=os.pathsep.join(sys.path))
    for _ in range(2):
        child = subprocess.run(
            [sys.executable, "-B", "-c", code],
            input=json.dumps(data).encode(),
            capture_output=True,
            timeout=30,
            check=True,
            env=env,
        )
        assert json.loads(child.stdout) == dict(
            source_return=True, stored_return=False, physical_authority=False
        )
        assert not child.stderr
    assert raw == before


@pytest.mark.parametrize("phase", [0, 1, 3, 7])
def test_same41_user_root_keeps_original_file_close_independent_of_storage_free(phase):
    from client_storage_fixtures import material as storage_material
    from gpu_platform_agent import rm_client_storage_decode as storage
    from test_client_storage_user import selected

    scope = tracescope()
    raw = storage_material(scope, phase=phase)
    before = deepcopy(raw)
    observed = storage.decode(raw, scope, current=lambda: scope)
    original = observed.original.original
    view = selected(observed)
    for root in view.root_observations:
        assert any(root is r for r in original.roots)
        for file in (root.lineage.source, root.lineage.stored_OS_info):
            if file is not None and file.outer_close is not None:
                assert any(file.outer_close is c for c in original.outer_spans)
                assert any(
                    file.outer_close.original_file is f for f in original.original.original.files
                )
    assert not view.physical_authority and not view.accounting_eligible
    assert raw == before
