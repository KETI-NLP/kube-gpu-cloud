"""Generated storage boundary over CPU VM, NOT live source/physical proof."""

import struct

import pytest
from gpu_platform_agent import rm_client_context_program as context
from gpu_platform_agent import rm_client_storage_program as m
from gpu_platform_agent.rm_dispatch_windows import STATE_BYTES, initial_state
from test_rm_client_context_program import CLIENT, RETURNS
from test_rm_client_context_program import VM as ContextVM
from test_rm_dispatch_history import ACTOR

MAPS = (61, 62, 63, 64, 65, 66)


class VM(ContextVM):
    STORAGE_COUNTERS, STORAGE_ROWS, STORAGE_HISTORY = 0x50800000, 0x50810000, 0x50820000

    def __init__(self):
        super().__init__()
        self.task_hash_stride = 128
        self.task_hashes |= {62: ({}, 8), 64: ({}, 8), 65: ({}, 40)}
        self.task_key_words = {65: 2}
        self.extra_arrays |= {
            61: (self.STORAGE_COUNTERS, 32, 1),
            63: (self.STORAGE_ROWS, m.ROW_BYTES, m.LIMIT),
            66: (self.STORAGE_HISTORY, 48, m.LIMIT),
        }
        self.write(self.STORAGE_COUNTERS, bytes(32))
        self.write(self.STORAGE_ROWS, bytes(m.ROW_BYTES * m.LIMIT))
        self.write(self.STORAGE_HISTORY, bytes(48 * m.LIMIT))
        self.opened()

    def code(self, kind):
        return context.instructions(
            self.scope,
            (17, 18, 19),
            (21, 22, 23),
            30,
            kind,
            RETURNS,
            storage_binding=(61, 62, 63, 66),
        )

    def context_event(
        self, kind, *, lr=None, pid=ACTOR >> 32, worker=ACTOR, client=CLIENT, length=100
    ):
        self.write(self.CONTEXT, bytes(272))
        name = kind.startswith("name")
        if not kind.endswith("return"):
            self.put(self.CONTEXT + 240, RETURNS[1 if name else 0] if lr is None else lr)
            if name:
                self.put(self.CONTEXT, client + 416)
                self.put(self.CONTEXT + 8, length)
                self.put(self.CONTEXT + 184, client)
            else:
                self.put(self.CONTEXT + 152, client)
        else:
            self.put(self.CONTEXT, pid)
        return self.run(self.code(kind), worker)

    def born(self, *, complete=True, result=0):
        self.start_root()
        self.assigned()
        if complete:
            self.complete_root(status=result)

    def free(self, kind="free-entry", *, worker=ACTOR + 100, pointer=CLIENT, result=0):
        self.write(self.CONTEXT, bytes(272))
        self.put(self.CONTEXT, pointer if kind.endswith("entry") else result)
        return self.run(m.instructions(self.scope, (17, 18, 19), MAPS, kind), worker)

    def row(self, index=0):
        return struct.unpack("<8I", self.read(self.STORAGE_ROWS + index * 32, 32))

    def counts(self):
        return struct.unpack("<4Q", self.read(self.STORAGE_COUNTERS, 32))

    def claim(self):
        return self.STORAGE_HISTORY + ((self.get(self.master()) >> 2) - 1) * 48

    def master(self):
        return self.task_hashes[62][0][CLIENT]

    def clean(self):
        assert self.get(self.STATE + 32) == self.get(self.STATE + 48) == 0
        assert not self.task_hashes[64][0] and not self.task_hashes[65][0]


@pytest.mark.parametrize("result", [0, 7, 0xFFFFFFFF])
def test_same_original_getter_publishes_once_and_free_void_return_never_means_status(result):
    v = VM()
    v.born()
    assert v.row() == (1, 1, 1, 0, 0, 0, 0, 0)
    v.group += 1  # actual deferred actor is outside the original cgroup
    v.free()
    assert v.row() == (3, 1, 1, 2, 0, 1, 0, 0)
    v.free("free-return", result=result)
    assert v.row() == (7, 1, 1, 2, 3, 1, 0, 0) and v.counts() == (1, 1, 1, 3)
    assert v.get(v.master()) == 7 and len(v.task_hashes[62][0]) == 1
    v.clean()
    exported = v.read(v.STORAGE_ROWS, m.LIMIT * m.ROW_BYTES)
    assert all(struct.pack("<Q", value) not in exported for value in (CLIENT, ACTOR))


@pytest.mark.parametrize("result", [0, 42])
def test_birth_is_before_native_result_and_failed_constructor_cleanup_is_not_lost(result):
    v = VM()
    v.born(complete=False)
    v.free(worker=ACTOR)
    v.free("free-return", worker=ACTOR)
    v.complete_root(status=result)
    assert v.row() == (7, 1, 1, 2, 3, 0, 0, 0)
    v.clean()


def test_nested_unselected_free_has_explicit_frame_not_outer_completion():
    v = VM()
    v.born()
    v.free()
    v.free(pointer=CLIENT + 8)
    v.free("free-return")
    assert v.row()[0] == 3 and v.counts() == (1, 1, 0, 2)
    v.free("free-return")
    assert v.row()[0] == 7
    v.clean()


@pytest.mark.parametrize("kind", m.KINDS)
def test_unknown_or_unmatched_other_worker_free_is_not_adopted(kind):
    v = VM()
    v.born()
    v.free(kind, pointer=CLIENT + 8)
    assert v.row()[0] == 1 and v.counts() == (1, 0, 0, 1)
    v.clean()


def test_wrong_return_worker_keeps_original_pending_not_retired():
    v = VM()
    v.born()
    v.free(worker=ACTOR + 100)
    v.free("free-return", worker=ACTOR + 101)
    assert v.row()[0] == 3 and v.get(v.master()) & 3 == 2
    assert v.task_hashes[65][0]
    v.free("free-return", worker=ACTOR + 100)
    assert v.row()[0] == 7
    v.clean()


@pytest.mark.parametrize(
    "fault",
    ["ordinal", "generation", "birth", "worker", "native-ordinal", "native-worker", "native-flags"],
)
def test_original_claim_or_native_identity_race_cannot_complete_saved_entry(fault):
    v = VM()
    v.born()
    v.free()
    if fault.startswith("native-"):
        offset = {"native-ordinal": 0, "native-worker": 8, "native-flags": 112}[fault]
        v.put(v.RECORDS + offset, 0)
    else:
        offset = {"ordinal": 8, "generation": 16, "birth": 40, "worker": 24}[fault]
        v.put(v.claim() + offset, v.get(v.claim() + offset) + 1)
    v.free("free-return")
    assert v.get(v.STATE + 48) != 0 and v.row()[0] == 3


def test_free_without_new_observed_birth_is_unselected_not_a_second_completion():
    v = VM()
    v.born()
    v.free()
    v.free("free-return")
    original = v.read(v.claim(), 48)
    v.free()  # same numeric pointer after its original free return
    assert v.read(v.claim(), 48) == original
    assert v.row()[0] == 7 and v.counts() == (1, 1, 1, 3)
    v.clean()


def test_new_original_native_invocation_cannot_republish_reused_pointer():
    v = VM()
    v.born()
    original = v.read(v.claim(), 48)
    v.start_root()
    v.assigned()
    assert v.get(v.STATE + 48) and v.read(v.claim(), 48) == original
    assert v.row()[0] == 1


@pytest.mark.parametrize("fault", ["scope", "seal", "epoch"])
@pytest.mark.parametrize("kind", m.KINDS)
def test_scope_loss_does_not_mutate_pending_or_public_rows(fault, kind):
    v = VM()
    v.born()
    v.free()
    if fault == "scope":
        v.put(v.STATE + 64, 0)
    else:
        v.put(v.STATE + (8 if fault == "seal" else 0), 2)
    before = (v.row(), v.counts(), dict(v.task_hashes[65][0]))
    v.free(kind)
    assert (v.row(), v.counts(), v.task_hashes[65][0]) == before
    assert v.get(v.STATE + 32) == 0


@pytest.mark.parametrize(
    "counter,limit", [(0, m.LIMIT), (8, m.LIMIT), (16, m.LIMIT), (24, m.LIMIT * 3)]
)
def test_capacity_exhaustion_is_gap_not_repaired(counter, limit):
    v = VM()
    if counter == 0:
        v.put(v.STORAGE_COUNTERS + counter, limit)
        v.born()
    else:
        v.born()
        if counter == 16:
            v.free()
        v.put(v.STORAGE_COUNTERS + counter, limit)
        v.free("free-return" if counter == 16 else "free-entry")
    assert v.get(v.STATE + 48) and v.row()[0] != 7


@pytest.mark.parametrize("kind", m.KINDS)
def test_fresh_or_unarmed_native_has_no_admission_or_reads(kind):
    v = VM()
    v.write(v.STATE, initial_state(v.scope))
    before = v.read(v.STATE, STATE_BYTES)
    v.helpers.clear()
    v.free(kind)
    assert v.helpers == [1] and v.read(v.STATE, STATE_BYTES) == before
    assert v.counts() == (0, 0, 0, 0)


@pytest.mark.parametrize(
    "binding", [(61, 61, 63, 66), (17, 62, 63, 66), [61, 62, 63, 66], (True, 62, 63, 66)]
)
def test_optional_getter_binding_rejects_alias_or_non_owned_FD(binding):
    v = VM()
    with pytest.raises(ValueError):
        context.instructions(
            v.scope, (17, 18, 19), (21, 22, 23), 30, "name-return", RETURNS, storage_binding=binding
        )


@pytest.mark.parametrize("fault", ["insert", "nonzero-row", "PID-field", "OSInfo-field"])
def test_birth_publication_failure_is_retained_not_repaired(fault):
    v = VM()
    v.start_root()
    for kind in ("pid-entry", "pid-return", "name-entry"):
        v.context_event(kind)
    if fault == "insert":
        v.insert_failure = True
    elif fault == "nonzero-row":
        v.put(v.STORAGE_ROWS + 24, 1)
    else:
        v.put(CLIENT + (280 if fault == "PID-field" else 400), 0, 4 if fault == "PID-field" else 8)
    v.context_event("name-return")
    assert v.get(v.STATE + 48) and v.row()[0] == 0


def test_deep_nested_unselected_frees_stop_at_bound_without_completing_original():
    v = VM()
    v.born()
    v.free()
    for _ in range(8):
        v.free(pointer=CLIENT + 8)
    assert v.get(v.STATE + 48) and v.row()[0] == 3
    assert len(v.task_hashes[65][0]) == 8


@pytest.mark.parametrize("fault", ["frame-insert", "frame-delete"])
def test_frame_failure_never_rolls_back_custody_or_clears_original_error(fault):
    v = VM()
    v.born()
    if fault == "frame-insert":
        v.insert_failure = True
        v.free()
        assert v.get(v.master()) & 3 == 2 and v.row()[0] == 3
    else:
        v.free()
        v.delete_failure = True
        v.free("free-return")
        assert v.get(v.master()) & 3 == 3 and v.row()[0] == 7
        assert v.task_hashes[65][0]
    assert v.get(v.STATE + 48)


@pytest.mark.parametrize("point", ["claim-CAS", "public-CAS"])
def test_mid_callback_native_scope_loss_is_error_even_if_private_phase_advanced(point):
    v = VM()
    v.born()
    target = v.master() if point == "claim-CAS" else v.STORAGE_ROWS

    def before_atomic(vm, address, operation):
        if address == target and operation == 0xF1:
            vm.put(vm.STATE + 64, 0)
            vm.before_atomic = None

    v.before_atomic = before_atomic
    v.free()
    assert v.get(v.STATE + 48) and v.get(v.STATE + 32) == 0


def test_fresh_maps_do_not_adopt_old_pending_or_same_pointer():
    old = VM()
    old.born()
    old.free()
    fresh = VM()
    fresh.free("free-return")
    fresh.free()
    assert fresh.counts() == (0, 0, 0, 0) and fresh.row() == (0,) * 8
    assert old.row()[0] == 3 and old.task_hashes[65][0]
    fresh.clean()


@pytest.mark.parametrize("kind", m.KINDS)
def test_free_program_never_reads_kernel_parameters_or_return_register_as_pointer(kind):
    v = VM()
    v.born()
    v.free()
    v.helpers.clear()
    v.reads.clear()
    v.free(kind, pointer=CLIENT + 8, result=2**64 - 1)
    assert 113 not in v.helpers and not v.reads


def test_other_root_pointer_can_free_nested_without_completing_outer():
    v = VM()
    v.born()
    other = CLIENT + 4096
    v.write(other, v.read(CLIENT, 624))
    v.task_public_reads |= {(other + 280, 4), (other + 400, 8)}
    v.start_root()
    for kind in ("pid-entry", "pid-return", "name-entry", "name-return"):
        v.context_event(kind, client=other)
    v.complete_root()
    v.free()
    v.free(pointer=other)
    v.free("free-return")
    assert v.row()[0] == 3 and v.row(1)[0] == 7
    v.free("free-return")
    assert v.row()[0] == v.row(1)[0] == 7 and v.counts() == (2, 2, 2, 6)
    v.clean()


@pytest.mark.parametrize(
    "maps", [(61, 62, 63, 64), (61, 62, 63, 64, 64), (17, 62, 63, 64, 65), (True, 62, 63, 64, 65)]
)
def test_free_builder_cannot_alias_native_or_accept_other_shapes(maps):
    v = VM()
    with pytest.raises(ValueError):
        m.instructions(v.scope, (17, 18, 19), maps, "free-entry")


@pytest.mark.parametrize("kind", ["entry", "serverFreeResourceTree"])
def test_other_hook_is_not_a_fallback(kind):
    v = VM()
    with pytest.raises(ValueError):
        m.instructions(v.scope, (17, 18, 19), MAPS, kind)
