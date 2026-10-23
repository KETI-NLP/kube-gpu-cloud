"""Same synthetic committed Raw; observed lineage is NOT release authority."""

import json
import os
import struct
import subprocess
import sys
from copy import deepcopy
from dataclasses import asdict, fields
from pathlib import Path

import pytest
from gpu_platform_agent import rm_root_free_decode as module
from test_rm_root_free_decode import material, tracescope


def altered(*, birth=1, parent=1, other=False, unknown=False, closed=True, descendant=False):
    from test_rm_client_context_decode import material as context_material

    scope = tracescope()
    raw = material(scope)
    original = context_material(scope, other=other, unknown=unknown, closed=closed)
    fs = [bytearray(f) for f in (*original["frames"], *raw["frames"][24:])]
    # Compose TEST source bytes before decoding, never patch actual signed Raw.
    if descendant:
        for offset in (8, 16, 72, 80):
            struct.pack_into("<Q", fs[19], offset, 3)
        struct.pack_into("<3Q", fs[19], 128 + 2 * 24, 400 << 32 | 400, 150, 2)
    else:
        struct.pack_into("<Q", fs[19], 128 + 24 + 16, parent)
    struct.pack_into("<I", fs[23], 0, birth)
    # Open-only private generations cannot also have synthetic close records.
    if not closed:
        for i in range(24, 28):
            fs[i] = bytearray(len(fs[i]))
        for i in range(28, 31):
            fs[i] = bytearray(len(fs[i]))
    return scope, dict(raw, frames=tuple(bytes(f) for f in fs))


def decoded(raw=None, scope=None):
    scope = scope or tracescope()
    raw = raw or material(scope)
    return module.decode(raw, scope, current=lambda: scope)


def test_same_private_generation_keeps_original_ancestor_task_not_numeric_PID_owner():
    scope = tracescope()
    raw = material(scope)
    before = deepcopy(raw)
    value = decoded(raw, scope)
    root = value.roots[0]
    view = root.lineage
    assert raw == before and view is not None
    assert view.invoking_task_generation == (scope.capture_epoch, 2)
    assert view.invoking_task_start_boottime_ns == 100
    assert view.source is view.stored_OS_info
    assert view.source.private_generation == (scope.capture_epoch, 1)
    assert view.source.birth_task_generation == (scope.capture_epoch, 1)
    assert view.source.birth_task_start_boottime_ns == 90
    assert view.source.relation_to_invoking_task == "on-invoker-wake-initiator-chain"
    assert view.source.private_cleanup_return_observed
    # Each observation is retained; a consumed response is not a native Free.
    assert root.successful_consumed_response_observed
    assert view.native_client_interval == (2, None)
    assert (
        view.native_reference_generations
        == view.native_retirement_unobserved
        == ((scope.capture_epoch, 2),)
    )
    assert all(getattr(view, f.name) is False for f in fields(view) if not f.init)
    assert "typed-firmware-root-free-response-unresolved" in root.unresolved


@pytest.mark.parametrize(
    "options,relationship",
    [
        ({"birth": 2}, "same-observed-task"),
        ({"parent": 0}, "other-observed-task"),
        ({"birth": 3, "descendant": True}, "invoker-on-file-birth-wake-initiator-chain"),
    ],
)
def test_relationships_use_only_original_generation_edges(options, relationship):
    scope, raw = altered(**options)
    before = deepcopy(raw)
    value = decoded(raw, scope)
    assert value.roots[0].lineage.source.relation_to_invoking_task == relationship
    assert raw == before and not value.physical_authority


def test_distinct_files_born_in_same_task_never_merge_by_task_or_PID():
    scope, raw = altered(other=True)
    root = decoded(raw, scope).roots[0]
    assert root.lineage.source.private_generation == (scope.capture_epoch, 1)
    assert root.lineage.stored_OS_info.private_generation == (scope.capture_epoch, 2)
    assert (
        root.lineage.source.birth_task_generation
        == root.lineage.stored_OS_info.birth_task_generation
    )
    assert root.lineage.source is not root.lineage.stored_OS_info
    assert root.lineage.source != root.lineage.stored_OS_info


def test_same_TGID_different_thread_still_uses_original_task_generation():
    scope = tracescope()
    raw = material(scope)
    fs = [bytearray(f) for f in raw["frames"]]
    worker = 200 << 32 | 201
    struct.pack_into("<Q", fs[19], 128 + 24, worker)
    for i in range(4):
        struct.pack_into("<Q", fs[1], i * 128 + 8, worker)
    struct.pack_into("<I", fs[1], 124, 200)
    root = decoded(dict(raw, frames=tuple(bytes(f) for f in fs)), scope).roots[0]
    assert root.lineage.invoking_task_generation == (scope.capture_epoch, 2)
    assert root.lineage.source.birth_task_generation == (scope.capture_epoch, 1)
    assert root.lineage.source.relation_to_invoking_task == "on-invoker-wake-initiator-chain"


def test_unobserved_OS_info_is_not_filled_from_source_birth_task_or_cached_PID():
    scope, raw = altered(unknown=True)
    root = decoded(raw, scope).roots[0]
    assert root.lineage.source is not None and root.lineage.stored_OS_info is None
    assert "clientOSInfo-private-birth-unobserved" in root.unresolved
    assert not root.lineage.process_birth_verified


def test_native_Free_return_does_not_invent_private_close_or_firmware_retirement():
    scope, raw = altered(closed=False)
    root = decoded(raw, scope).roots[0]
    assert not root.lineage.source.private_cleanup_return_observed
    assert root.lineage.native_client_interval == (2, 8)
    assert not root.lineage.native_retirement_unobserved
    assert not root.successful_consumed_response_observed
    assert not root.lineage.firmware_completion_verified


def test_same_task_number_in_distinct_capture_epoch_never_forms_shared_origin():
    from dataclasses import replace
    from uuid import uuid4

    first = tracescope()
    second = replace(first, capture_epoch=str(uuid4()))
    a = decoded(scope=first).roots[0].lineage
    b = decoded(scope=second).roots[0].lineage
    assert a.source.birth_task_generation[1] == b.source.birth_task_generation[1]
    assert a.source.private_generation != b.source.private_generation
    assert a.native_reference_generations != b.native_reference_generations


@pytest.mark.parametrize(
    "parameter",
    [
        "physical_authority",
        "accounting_eligible",
        "firmware_completion_verified",
        "process_birth_verified",
        "complete_Unix_FD_lifetime",
    ],
)
def test_derived_lineage_cannot_accept_authority_flags(parameter):
    view = decoded().roots[0].lineage
    kwargs = {f.name: getattr(view, f.name) for f in fields(view) if f.init}
    with pytest.raises(TypeError):
        module.RootLineage(**kwargs, **{parameter: True})


@pytest.mark.parametrize("fault", ["cycle", "future-parent", "unknown-birth"])
def test_bad_original_generation_edges_fail_before_a_partial_lineage_is_returned(fault):
    scope = tracescope()
    raw = material(scope)
    fs = [bytearray(f) for f in raw["frames"]]
    if fault == "unknown-birth":
        struct.pack_into("<I", fs[23], 0, 255)
    else:
        struct.pack_into("<Q", fs[19], 128 + 24 + 16, 2 if fault == "cycle" else 3)
    with pytest.raises(ValueError):
        decoded(dict(raw, frames=tuple(bytes(f) for f in fs)), scope)


def test_restart_rederives_identical_view_from_original_bytes_not_prior_process_state(tmp_path):
    scope = tracescope()
    raw = material(scope)
    expected = json.loads(json.dumps(asdict(decoded(raw, scope).roots[0].lineage)))
    code = """
import json,sys
from dataclasses import asdict
from gpu_platform_agent import rm_root_free_decode as m
from gpu_platform_agent.rm_dispatch_windows import Scope
v=json.load(sys.stdin)
s=Scope(**v['scope'])
raw=dict(mode=v['mode'],status=v['status'],frames=tuple(bytes.fromhex(f) for f in v['frames']))
r=m.decode(raw,s,current=lambda:s)
print(json.dumps(asdict(r.roots[0].lineage)),flush=True)
"""
    payload = dict(
        scope=asdict(scope),
        mode=raw["mode"],
        status=raw["status"],
        frames=[f.hex() for f in raw["frames"]],
    )
    p = subprocess.run(
        [sys.executable, "-I", "-B", "-c", code],
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        cwd=tmp_path,
        env={"PATH": os.defpath},
    )
    assert p.returncode == 0, p.stderr
    assert json.loads(p.stdout) == expected and not list(Path(tmp_path).iterdir())
