"""Explicit v4 cut, unchanged legacy bytes; TEST inventory, no GPU authority."""

from copy import deepcopy

import pytest
from derived_user_window_fixtures import MATERIALS, material
from gpu_platform_agent import runtime_rm_history_capture as history
from gpu_platform_agent.runtime_rm_user_tasks import select
from gpu_platform_evidence import runtime_gsp_diagnostic as wire
from gpu_platform_evidence import runtime_task_process_window as m
from test_task_lineage_program import cut as old_cut


def cut(mode):
    return dict(old_cut(), profile=m.DERIVED_LINEAGE_PROFILE, mode=mode)


@pytest.mark.parametrize("mode", sorted(MATERIALS))
def test_every_explicit_derived_mode_has_a_closed_v4_root_and_same_1024_256_limits(mode):
    assert set(MATERIALS) == m.DERIVED_MODES and len(m.DERIVED_MODES) == 17
    assert m.WINDOW_PROFILES[mode] == m.DERIVED_LINEAGE_PROFILE
    assert mode in m.DESCENDANT_MODES
    value = cut(mode)
    m.window(value)
    m.window(value | dict(native_calls=1024, native_clock=2048))
    for changes in (dict(native_calls=1025, native_clock=2050), dict(task_count=257)):
        with pytest.raises(ValueError):
            m.window(value | changes)
    for profile in (m.PROFILE, m.LINEAGE_PROFILE, m.LARGE_LINEAGE_PROFILE):
        with pytest.raises(ValueError):
            m.window(value | dict(profile=profile))


@pytest.mark.parametrize(
    "mode", [wire.TASK_FILE_MODE, wire.TASK_LINEAGE_MODE, wire.TASK_LINEAGE_LARGE_MODE, "other"]
)
def test_v4_cannot_relabel_legacy_or_unknown_capture(mode):
    with pytest.raises(ValueError):
        m.window(cut(mode))


@pytest.mark.parametrize("profile", [None, True, [], {}, "other"])
def test_non_string_or_unknown_profile_is_closed_contract_rejection(profile):
    with pytest.raises(ValueError):
        m.window(cut(wire.CONTROL_QUEUE_MODE) | dict(profile=profile))


@pytest.mark.parametrize("mode", sorted(MATERIALS))
def test_derived_committed_lineage_keeps_exact_root_and_all_unselected_Raw(mode):
    # Decode through the SAME existing component selected by product retain.
    from gpu_platform_agent import rm_task_lineage_decode as lineage
    from test_rm_task_page_origins import tracescope

    scope = tracescope()
    raw = material(mode, scope)
    before = deepcopy(raw)
    roots = vmas = storage = None
    if mode == wire.PAGE_GUARD_MODE:
        combined = lineage.decode(
            dict(raw, mode=wire.TASK_LINEAGE_LARGE_MODE, frames=raw["frames"][:20]),
            scope,
            current=lambda: scope,
        )
    else:
        module = {
            wire.TASK_PAGE_MODE: history.task_pages,
            wire.POLICY_COPY_MODE: history.policy_copy,
            wire.UNIX_REGISTRATION_MODE: history.unix_registration,
            wire.UNIX_FILE_MODE: history.unix_files,
            wire.CLIENT_CONTEXT_MODE: history.client_context,
            wire.FIRMWARE_CONTROL_MODE: history.firmware_control,
            wire.CONTROL_COPY_MODE: history.control_copies,
            wire.CONTROL_QUEUE_MODE: history.control_queue,
            wire.CONTROL_QUEUE_COMPACT_MODE: history.control_queue,
            wire.CLOSE_SPAN_MODE: history.close_span,
            wire.OUTER_CLOSE_MODE: history.outer_close,
            wire.ROOT_FREE_MODE: history.root_free,
            wire.VMA_CUSTODY_MODE: history.vma_custody,
            wire.VMA_JOINT_MODE: history.vma_custody,
            wire.VMA_CONTEXT_MODE: history.mapping_custody,
            wire.CLIENT_STORAGE_MODE: history.client_storage,
        }[mode]
        decode = module.decode_joint if mode == wire.VMA_JOINT_MODE else module.decode
        value = decode(raw, scope, current=lambda: scope)
        if mode == wire.ROOT_FREE_MODE:
            roots = value
        elif mode == wire.CLIENT_STORAGE_MODE:
            storage, vmas, roots = value, value.original, value.original.original
        elif mode in {wire.VMA_CUSTODY_MODE, wire.VMA_JOINT_MODE, wire.VMA_CONTEXT_MODE}:
            vmas, roots = value, value.original
        while type(value) is not history.task_pages.Inventory:
            value = value.original
        combined = value.lineage
    selected = select(
        combined,
        cut(mode),
        dict(pid=200),
        "a" * 64,
        root_inventory=roots,
        vma_inventory=vmas,
        storage_inventory=storage,
    )
    assert selected.invocations and all(t[1] > 2 for t in selected.invocations)
    assert not selected.physical_authority and not selected.accounting_eligible
    assert raw == before
    with pytest.raises(ValueError):
        select(
            combined,
            cut(mode),
            dict(pid=201),
            "a" * 64,
            root_inventory=roots,
            vma_inventory=vmas,
            storage_inventory=storage,
        )


@pytest.mark.parametrize("mode", sorted(MATERIALS))
def test_before_Create_requires_same_Begin_Ready_no_read_or_raw(mode):
    from gpu_platform_evidence import digest

    entry = dict(
        begin=dict(mode=mode, captured="TEST"), ready=dict(mode=mode, captured="TEST-ready")
    )
    value = cut(mode) | dict(
        begin_sha256=digest(entry["begin"]), ready_sha256=digest(entry["ready"])
    )
    m.before_create(value, {mode: entry})
    from gpu_platform_evidence import runtime_gpu_process_observation as process

    assert process.intent_profile({mode: entry}) == process.DERIVED_PROFILE
    for field in ("read", "raw", "end", "cleanup"):
        with pytest.raises(ValueError):
            m.before_create(value, {mode: entry | {field: {}}})
        with pytest.raises(ValueError):
            process.intent_profile({mode: entry | {field: {}}})
    with pytest.raises(ValueError):
        m.before_create(value | dict(ready_sha256="0" * 64), {mode: entry})


def test_no_optional_history_keeps_legacy_intent_and_multiple_derived_modes_are_ambiguous():
    from gpu_platform_evidence import runtime_gpu_process_observation as process

    assert process.intent_profile({}) == process.PROFILE
    assert (
        process.intent_profile({wire.TASK_LINEAGE_LARGE_MODE: dict(begin={}, ready={})})
        == process.PROFILE
    )
    with pytest.raises(ValueError):
        process.intent_profile({mode: dict(begin={}, ready={}) for mode in MATERIALS})
