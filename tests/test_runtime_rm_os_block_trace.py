"""TEST BPF interpreter/syscalls only; never kernel/physical-return authority."""

import hashlib
import struct

import pytest
import test_runtime_target_driver_trace as prior
from gpu_platform_agent import runtime_rm_os_block_trace as m
from gpu_platform_agent import runtime_target_driver_trace as target


class VM(prior.VM):
    def __init__(self):
        super().__init__(rm=True)

    def instructions(self, kind):
        return target.instructions(17, 18, 19, 77, 4, kind, rm=True, all_rm_blocks=True)

    def allocate(self, pointer, size, *, tid=41, group=77):
        self.put(0x5000, pointer)
        self.event("create-entry", size=size, tid=tid, group=group)
        self.event("create-return", tid=tid, group=group)


@pytest.mark.parametrize("size", [1, 100, 624, 1024, 65536, 2**32 - 1])
def test_non_root_blocks_retained_until_same_positive_free_return(size):
    v = VM()
    v.allocate(0x6000, size)
    assert v.counts[:5] == [1, 1, 0, 0, 0] and len(v.objects) == 1
    v.event("destroy-entry", pid=99, tid=100, group=999, target=0x6000)
    assert v.counts[:5] == [1, 1, 1, 0, 0] and len(v.objects) == 1
    v.event("destroy-return", pid=99, tid=100, group=999)
    assert v.counts[:5] == [1, 1, 1, 1, 0] and not v.objects


def test_root_freed_does_not_discard_other_or_shared_candidate_blocks():
    v = VM()
    v.allocate(0x6000, 624)
    v.allocate(0x7000, 100, tid=42)
    v.free(0x6000)
    assert v.counts[:5] == [2, 2, 1, 1, 0] and set(v.objects) == {0x7000}
    v.free(0x7000, tid=101)
    assert v.counts[:5] == [2, 2, 2, 2, 0] and not v.threads


def test_other_cgroup_and_unselected_frees_never_adopt_external_blocks():
    v = VM()
    v.allocate(0x6000, 100, group=78)
    v.free(0x6000)
    assert v.counts[:5] == [0] * 5 and not v.objects


@pytest.mark.parametrize(
    "fault",
    [
        "full",
        "object_full",
        "read_error",
        "delete_error",
        "status",
        "null",
        "duplicate",
        "nested-create",
        "nested-selected-free",
        "double-free",
        "ABA",
        "limit",
    ],
)
def test_incomplete_ambiguous_and_capacity_failures_latch_original_error(fault):
    v = VM()
    if fault in {"full", "object_full", "read_error", "delete_error"}:
        setattr(v, fault, True)
    v.put(0x5000, 0 if fault == "null" else 0x6000)
    if fault == "limit":
        v.put(0x2018, target.LIMIT)
    v.event("create-entry", size=100)
    if fault == "nested-create":
        v.event("create-entry", size=200)
    v.event("create-return", status=1 if fault == "status" else 0)
    if fault in {"duplicate", "ABA"}:
        v.allocate(0x6000, 200, tid=42)
    if fault == "nested-selected-free":
        v.allocate(0x7000, 200, tid=42)
        v.event("destroy-entry", tid=100)
        v.event("destroy-entry", tid=100, target=0x7000)
    if fault == "double-free":
        v.event("destroy-entry", tid=100)
        v.event("destroy-entry", tid=101)
    assert v.counts[4] > 0


@pytest.mark.parametrize(
    "missing", ["create-entry", "create-return", "destroy-entry", "destroy-return"]
)
def test_missing_callback_never_looks_balanced(missing):
    v = VM()
    v.put(0x5000, 0x6000)
    for event in ("create-entry", "create-return", "destroy-entry", "destroy-return"):
        if event != missing:
            v.event(event, size=100)
    assert v.counts[:5] != [1, 1, 1, 1, 0]


@pytest.mark.parametrize("flag", [None, 0, 1, "all"])
def test_profile_is_explicit_bool_and_never_uvm(flag):
    with pytest.raises(ValueError):
        target.instructions(17, 18, 19, 77, 4, "create-entry", rm=True, all_rm_blocks=flag)


def test_all_blocks_profile_cannot_select_uvm():
    with pytest.raises(ValueError):
        target.instructions(17, 18, 19, 77, 4, "create-entry", rm=False, all_rm_blocks=True)


@pytest.mark.parametrize(
    "rm,hashes",
    [
        (
            True,
            [
                "a85c79074fd5c07506cd4a98fec7e043f8fd529cc3ff279096e488f6ab848f84",
                "a89db99ece902117cbe733d4166ab19354664f484a765dd43654bd501d56154d",
                "f2d44a98ce0f8f6d7383ebf82ff376f96148e339660ead7d49a83d454b899022",
                "a2245b3756548c0cdd74b1f9ce9f328f09298dca9f4953aaf249aee4bf0a7bc9",
            ],
        ),
        (
            False,
            [
                "0ddfc50926e77606bd7dcbbf6ae8e8e39082066c8584a19cff993b691ffb524d",
                "a89db99ece902117cbe733d4166ab19354664f484a765dd43654bd501d56154d",
                "f2d44a98ce0f8f6d7383ebf82ff376f96148e339660ead7d49a83d454b899022",
                "a2245b3756548c0cdd74b1f9ce9f328f09298dca9f4953aaf249aee4bf0a7bc9",
            ],
        ),
    ],
)
def test_existing_rm_candidate_and_uvm_bytecode_unchanged(rm, hashes):
    assert [
        hashlib.sha256(target.instructions(17, 18, 19, 77, 4, k, rm=rm)).hexdigest()
        for k in ("create-entry", "create-return", "destroy-entry", "destroy-return")
    ] == hashes


@pytest.mark.parametrize(
    "kind", ["create-entry", "create-return", "destroy-entry", "destroy-return"]
)
def test_all_instructions_reachable_and_no_ldimm_tail_jump(kind):
    raw = VM().instructions(kind)
    starts = set()
    i = 0
    while i < len(raw) // 8:
        starts.add(i)
        i += 2 if raw[i * 8] == 0x18 else 1
    todo = [0]
    seen = set()
    while todo:
        i = todo.pop()
        assert i in starts
        if i in seen:
            continue
        seen.add(i)
        op, _, off, _ = struct.unpack_from("=BBhi", raw, i * 8)
        if op == 0x95:
            continue
        if op in {0x05, 0x15, 0x55, 0x5D, 0x35}:
            todo.append(i + off + 1)
        if op != 0x05:
            todo.append(i + (2 if op == 0x18 else 1))
    assert seen == starts


def test_backend_single_use_and_all_four_zero_miss_links(monkeypatch):
    trace, state = prior.native_backend(monkeypatch, True)
    trace.__class__ = m.RMOSBlockTrace
    with trace:
        assert len(trace.coverage()) == 4
    assert len(trace.fds) == 15 and state["closed"] == list(reversed(trace.fds))
    with pytest.raises(ValueError):
        trace.__enter__()


@pytest.mark.parametrize("fail_at", range(1, 29))
def test_every_partial_setup_closes_only_owned_fds(monkeypatch, fail_at):
    trace, state = prior.native_backend(monkeypatch, True, fail_at=fail_at)
    trace.__class__ = m.RMOSBlockTrace
    with pytest.raises(OSError):
        trace.__enter__()
    assert trace.closed and state["closed"] == list(reversed(trace.fds))
