"""TEST BPF interpreter, not GPU evidence; legacy bytecode remains exact."""

import hashlib
import struct

import pytest
from gpu_platform_agent import rm_control_copy_program as copy
from gpu_platform_agent import rm_control_queue_program as p
from test_rm_control_copy_program import TARGETS
from test_rm_control_queue_program import RTARGETS, VM


@pytest.fixture
def compact_vm(monkeypatch):
    original_copy, original_receipt = copy.instructions, p.receipt
    monkeypatch.setattr(copy, "instructions", lambda *a, **k: original_copy(*a, **k, compact=True))
    monkeypatch.setattr(p, "receipt", lambda *a, **k: original_receipt(*a, **k, compact=True))
    value = VM()
    value.extra_arrays[43] = (value.UNBOUND_ROWS, 4, 1024)
    return value


def test_legacy_three_programs_match_independent_committed_v0823_bytecode():
    v = VM()
    expected = {
        "entry": "23ece38af39bdf3462cc80c93f0e1d8e4751e45acd960b26039d110e8ca65079",
        "return": "4a6717b2beeadf5e1f218c2b0e2d91dd242550c03eebd83ebc6bb620dde4df52",
        "receipt": "ce57e73c8aae63a4ff9b07749df0f1e6ecb91b243fca52bf88c0a935510da4ec",
    }
    for kind in ("entry", "return"):
        code = copy.instructions(
            v.scope, (17, 18, 19), (21, 22, 23), 40, 41, 42, 43, TARGETS, kind, queues=(44, 45, 46)
        )
        assert hashlib.sha256(code).hexdigest() == expected[kind]
    code = p.receipt(v.scope, (17, 18, 19), (21, 22, 23), 40, 43, 45, 47, 48, RTARGETS)
    assert hashlib.sha256(code).hexdigest() == expected["receipt"]


def test_v2_unbound_pair_and_poll_use_one_u32_each_no_pointer_export(compact_vm):
    v = compact_vm
    v.start_control()
    v.end_control()
    clock = v.get(v.STATE + 40)
    v.pair()
    v.recognize()
    assert v.get(v.STATE + 48) == 0 and v.get(v.STATE + 40) == clock
    assert v.get(v.COPY_STATE + 56) == 3
    assert struct.unpack("<3I", v.read(v.UNBOUND_ROWS, 12)) == (
        1 | 1 << 9 | 1 << 13,
        1 | 2 << 9 | 1 << 13,
        1 | 4 << 9 | 1 << 13,
    )


def test_all_1024_unclassified_obligations_retained_and_1025_is_sticky_Gap(compact_vm):
    v = compact_vm
    v.start_control()
    for _ in range(1024):
        v.recognize(parent=RTARGETS[1] + 4)
    assert v.get(v.STATE + 48) == 0 and v.get(v.COPY_STATE + 56) == 1024
    before = v.read(v.UNBOUND_ROWS, 4096)
    assert struct.unpack("<1024I", before) == (1 | 8 << 9,) * 1024
    v.recognize(parent=RTARGETS[1] + 4)
    assert v.get(v.STATE + 48) != 0 and v.get(v.COPY_STATE + 56) == 1025
    assert v.read(v.UNBOUND_ROWS, 4096) == before


def test_copy_entries_after_512_do_not_become_unmatched_returns_or_silent_drops(compact_vm):
    v = compact_vm
    v.start_control()
    v.end_control()
    for _ in range(300):
        v.pair()
    assert v.get(v.STATE + 48) == 0 and v.get(v.COPY_STATE + 56) == 600
    rows = struct.unpack("<600I", v.read(v.UNBOUND_ROWS, 2400))
    assert rows == (1 | 1 << 9 | 1 << 13, 1 | 2 << 9 | 1 << 13) * 300
