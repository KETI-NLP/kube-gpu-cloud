"""TEST original-generation reuse and interleavings, NOT physical authority."""

import struct

import pytest
from test_rm_client_context_program import CLIENT
from test_rm_client_storage_program import MAPS, VM
from test_rm_dispatch_history import ACTOR


def history(v, i=0):
    return v.read(v.STORAGE_HISTORY + i * 48, 48)


def retired(v):
    v.free()
    v.free("free-return")


def again(v, *, result=0):
    v.start_root()
    v.assigned()
    v.complete_root(status=result)


@pytest.mark.parametrize("generations", [2, 3, 8, 64])
def test_positive_reuse_appends_original_rows_with_strict_predecessor_chain(generations):
    v = VM()
    v.born()
    snapshots = []
    for i in range(generations):
        if i:
            again(v)
        assert all((v.row(j), history(v, j)) == old for j, old in enumerate(snapshots))
        assert v.get(v.master()) == (i + 1) * 4 + 1
        assert v.row(i) == (1, i + 1, 3 * i + 1, 0, 0, 0, i, 0)
        retired(v)
        assert v.get(v.master()) == (i + 1) * 4 + 3
        assert v.row(i) == (7, i + 1, 3 * i + 1, 3 * i + 2, 3 * i + 3, 1, i, 0)
        immutable = struct.unpack("<6Q", history(v, i))
        assert immutable[0] == CLIENT and immutable[1] == i + 1
        assert immutable[3:] == (ACTOR, i * 4 + 3 if i else 0, (i + 1) * 4 + 1)
        snapshots.append((v.row(i), history(v, i)))
        v.clean()
    assert v.counts() == (generations,) * 3 + (generations * 3,)
    assert len(v.task_hashes[62][0]) == 1  # CAS changes the token, never key eviction


@pytest.mark.parametrize("status", [0, 42])
def test_failed_root_result_remains_in_original_history_not_relabelled_success(status):
    v = VM()
    v.born(result=status)
    retired(v)
    original = v.read(v.RECORDS, 128), v.row(), history(v)
    again(v)
    assert (v.read(v.RECORDS, 128), v.row(), history(v)) == original
    assert v.row(1)[0] == 1
    v.clean()


@pytest.mark.parametrize("stage", ["birth", "free-entry", "unmatched-return"])
def test_live_or_pending_generation_is_not_reused_on_timeout_or_nearby_return(stage):
    v = VM()
    v.born()
    if stage != "birth":
        v.free()
    if stage == "unmatched-return":
        v.free("free-return", worker=ACTOR + 101)
    token, immutable, row = v.get(v.master()), history(v), v.row()
    again(v)
    assert v.get(v.STATE + 48)
    assert (v.get(v.master()), history(v), v.row()) == (token, immutable, row)
    assert v.row(1) == (0,) * 8


@pytest.mark.parametrize(
    "fault",
    [
        "public-phase",
        "public-root",
        "public-return",
        "private-pointer",
        "private-token",
        "zero-generation",
        "overflow-generation",
        "cycle",
    ],
)
def test_reuse_requires_positive_matching_old_public_and_immutable_history(fault):
    v = VM()
    v.born()
    retired(v)
    if fault.startswith("public-"):
        at, value = {"public-phase": (0, 3), "public-root": (4, 999), "public-return": (16, 0)}[
            fault
        ]
        v.put(v.STORAGE_ROWS + at, value, 4)
    elif fault.startswith("private-"):
        v.put(v.claim() + (0 if fault == "private-pointer" else 40), 999)
    else:
        v.put(
            v.master(),
            {"zero-generation": 3, "overflow-generation": 65 * 4 + 3, "cycle": 2 * 4 + 3}[fault],
        )
    before = v.get(v.master()), history(v), v.row()
    again(v)
    assert v.get(v.STATE + 48)
    assert (v.get(v.master()), history(v), v.row()) == before
    assert v.row(1)[0] == 0


@pytest.mark.parametrize("failure", ["old-error", "old-frame-cleanup-failure"])
def test_existing_gap_is_not_generation_permission_even_with_return_row(failure):
    v = VM()
    v.born()
    v.free()
    if failure == "old-frame-cleanup-failure":
        v.delete_failure = True
    v.free("free-return")
    v.delete_failure = False
    v.put(v.STATE + 48, 1)
    before = v.get(v.master()), history(v), v.row()
    again(v)
    assert (v.get(v.master()), history(v), v.row()) == before
    assert history(v, 1) == bytes(48) and v.row(1)[0] == 0


def test_losing_generation_CAS_does_not_overwrite_competitor_or_old_rows():
    v = VM()
    v.born()
    retired(v)
    before = v.row(), history(v)
    master = v.master()
    hits = []

    def competing(vm, address, operation):
        if address == master and operation == 0xF1:
            hits.append(True)
            vm.put(master, 99)
            vm.before_atomic = None

    v.before_atomic = competing
    again(v)
    assert hits == [True] and v.get(v.STATE + 48)
    assert v.get(master) == 99 and (v.row(), history(v)) == before
    assert v.row(1)[0] == 0  # reserved/incomplete history is not a committed new birth


def test_old_saved_return_cannot_retire_new_generation_at_same_pointer():
    v = VM()
    v.born()
    v.free()
    pending = dict(v.task_hashes[65][0])
    depth = dict(v.task_hashes[64][0])
    v.free("free-return")
    old = v.row(), history(v)
    again(v)
    newer = v.get(v.master()), v.row(1), history(v, 1)
    # TEST delayed/replayed old frame, not a source recovery permission.
    v.task_hashes[65][0].update(pending)
    v.task_hashes[64][0].update(depth)
    v.free("free-return")
    assert v.get(v.STATE + 48)
    assert (v.get(v.master()), v.row(1), history(v, 1)) == newer
    assert (v.row(), history(v)) == old


@pytest.mark.parametrize("when", ["birth", "free-entry", "free-return"])
def test_scope_change_at_generation_CAS_keeps_gap_not_reuse_authority(when):
    v = VM()
    v.born()
    retired(v)
    if when != "birth":
        again(v)
    if when == "free-return":
        v.free()
    target = v.master()

    def revoked(vm, address, operation):
        if address == target and operation == 0xF1:
            vm.put(vm.STATE + 64, 0)
            vm.before_atomic = None

    v.before_atomic = revoked
    if when == "birth":
        again(v)
    else:
        v.free(when)
    assert v.get(v.STATE + 48) and v.get(v.STATE + 32) == 0


@pytest.mark.parametrize(
    "maps",
    [
        (61, 62, 63, 64, 65),
        (61, 62, 63, 64, 65, 65),
        (17, 62, 63, 64, 65, 66),
        (True, 62, 63, 64, 65, 66),
    ],
)
def test_six_map_abi_rejects_old_shape_or_native_alias(maps):
    from gpu_platform_agent import rm_client_storage_program as m

    v = VM()
    with pytest.raises(ValueError):
        m.instructions(v.scope, (17, 18, 19), maps, "free-entry")
    assert len(MAPS) == len(m.SHAPES) == 6
