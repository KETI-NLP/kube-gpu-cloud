"""TEST callback maps/user selections, not actual SCM/FD/GPU release proof."""

import struct
from dataclasses import FrozenInstanceError, fields, replace

import pytest
from gpu_platform_agent import rm_task_file_decode as combined
from gpu_platform_agent.runtime_rm_user_tasks import select
from test_rm_task_file_custody import scenario
from test_user_task_window_contract import cut


def material(file_returned=True, exporter_returned=True):
    traces, raw = scenario()
    frames = list(raw["frames"])
    if not file_returned:
        head = bytearray(frames[17])
        for offset in (16, 24, 80, 88):
            struct.pack_into("<Q", head, offset, 0)
        frames[17] = bytes(head)
        phase = bytearray(frames[18])
        struct.pack_into("<I", phase, 4, 3)
        frames[18] = bytes(phase)
    if not exporter_returned:
        head = bytearray(frames[13])
        for offset in (272, 280, 336, 344):
            struct.pack_into("<Q", head, offset, 0)
        frames[13] = bytes(head)
        phase = bytearray(frames[14])
        struct.pack_into("<I", phase, 4, 3)
        frames[14] = bytes(phase)
    raw = dict(raw, frames=tuple(frames))
    scope = traces[0].scope
    return combined.decode(raw, scope, current=lambda: scope), raw


@pytest.mark.parametrize(
    "file_returned,exporter_returned", [(False, False), (True, False), (True, True)]
)
def test_both_original_callback_results_remain_distinct_without_closure_authority(
    file_returned, exporter_returned
):
    inventory, raw = material(file_returned, exporter_returned)
    before = raw.copy()
    view = select(inventory, cut(), dict(pid=41), "a" * 64)
    assert len(view.import_lifetimes) == len(view.imports) == 1
    lifetime = view.import_lifetimes[0]
    assert lifetime.invocation == view.imports[0].invocation
    assert lifetime.buffer_generation == view.imports[0].buffer_generation
    assert lifetime.file_release_callback_returned is file_returned
    assert lifetime.exporter_release_callback_returned is exporter_returned
    assert all(getattr(view, f.name) is False for f in fields(view) if not f.init)
    assert raw == before
    with pytest.raises(FrozenInstanceError):
        lifetime.file_release_callback_returned = True


def test_unresolved_preexisting_import_does_not_gain_a_matching_ordinal_or_default_success():
    inventory, _ = material()
    imported = replace(inventory.imports[0], buffer_generation=None, same_creator_task=False)
    inventory = replace(inventory, imports=(imported,))
    view = select(inventory, cut(), dict(pid=41), "a" * 64)
    assert view.import_lifetimes[0].buffer_generation is None
    assert view.import_lifetimes[0].file_release_callback_returned is None
    assert view.import_lifetimes[0].exporter_release_callback_returned is None
    assert not view.delegation_closed


def test_foreign_creator_is_still_referenced_not_relabelled_user_ownership():
    inventory, _ = material(False, False)
    imported = replace(inventory.imports[0], same_creator_task=False)
    view = select(replace(inventory, imports=(imported,)), cut(), dict(pid=41), "a" * 64)
    assert not view.imports[0].same_creator_task
    assert view.import_lifetimes[0].buffer_generation == imported.buffer_generation
    assert view.import_lifetimes[0].file_release_callback_returned is False
    assert not view.physical_authority


def test_separate_invocations_of_same_file_keep_separate_references():
    inventory, _ = material()
    imported = inventory.imports[0]
    second = replace(imported, invocation=inventory.tasks.allocations.native.calls[-1].token)
    assert second.invocation != imported.invocation
    view = select(replace(inventory, imports=(imported, second)), cut(), dict(pid=41), "a" * 64)
    assert [r.invocation for r in view.import_lifetimes] == [imported.invocation, second.invocation]
    assert len({r.buffer_generation for r in view.import_lifetimes}) == 1
    assert not view.delegation_closed


@pytest.mark.parametrize(
    "fault",
    [
        "missing-file",
        "missing-buffer",
        "duplicate-file",
        "duplicate-buffer",
        "foreign-epoch",
        "file-int",
        "buffer-int",
        "wrong-order",
    ],
)
def test_missing_replaced_or_inconsistent_generation_never_yields_lifetime_success(fault):
    inventory, _ = material()
    file = inventory.files.files[0]
    buffer = inventory.files.buffers.buffers[0]
    files = (file,)
    buffers = (buffer,)
    imports = inventory.imports
    if fault == "missing-file":
        files = ()
    if fault == "missing-buffer":
        buffers = ()
    if fault == "duplicate-file":
        files = (file, file)
    if fault == "duplicate-buffer":
        buffers = (buffer, buffer)
    if fault == "foreign-epoch":
        imports = (replace(imports[0], buffer_generation=("f" * 36, file.generation[1])),)
    if fault == "file-int":
        files = (replace(file, file_release_callback_returned=1),)
    if fault == "buffer-int":
        buffers = (replace(buffer, release_callback_returned=1),)
    if fault == "wrong-order":
        files = (replace(file, file_release_callback_returned=False),)
    inventory = replace(
        inventory,
        files=replace(
            inventory.files, files=files, buffers=replace(inventory.files.buffers, buffers=buffers)
        ),
        imports=imports,
    )
    with pytest.raises(ValueError):
        select(inventory, cut(), dict(pid=41), "a" * 64)


def test_other_task_or_precut_imports_do_not_enter_the_user_lifetime_view():
    inventory, _ = material()
    assert select(inventory, cut(), dict(pid=200), "a" * 64).import_lifetimes == ()
    fullcut = cut()
    fullcut.update(native_calls=4, native_clock=8)
    view = select(inventory, fullcut, dict(pid=41), "a" * 64)
    assert view.import_lifetimes == () and not view.delegation_closed


def test_decoder_replay_keeps_same_view_and_original_raw_bytes():
    inventory, raw = material(False, False)
    first = select(inventory, cut(), dict(pid=41), "a" * 64)
    scope = scenario()[0][0].scope
    again = combined.decode(raw, scope, current=lambda: scope)
    second = select(again, cut(), dict(pid=41), "a" * 64)
    assert second == first and second.import_lifetimes[0].file_release_callback_returned is False
