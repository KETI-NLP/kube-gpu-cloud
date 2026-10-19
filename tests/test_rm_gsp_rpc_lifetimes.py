"""CPU-emitted map model and pure replay, NOT live source/GPU authority."""

import struct
from dataclasses import FrozenInstanceError, fields, replace

import pytest
from gpu_platform_agent import rm_gsp_rpc_lifetimes as m
from gpu_platform_agent.gsp_free_diagnostic import DiagnosticError
from test_gsp_free_diagnostic import checksum
from test_rm_dispatch_completion import alloc
from test_rm_gsp_call_copies import ACTOR, VM

ROOT = 0x11223344


def allocation(root=0, parent=0, obj=ROOT, klass=0x41, size=120):
    raw = bytearray(alloc(root=root, parent=parent, obj=obj, klass=klass))
    struct.pack_into("<I", raw, 24, size)
    return bytes(raw)


def packet(function, direction, seq, queue, client, parent, obj, klass=0, size=0):
    raw = bytearray(96 if function == 10 else 112)
    struct.pack_into("<3I", raw, 32, 0, queue, 1)
    pending = 0xFFFFFFFF if direction == "tx" else 0
    struct.pack_into(
        "<8I",
        raw,
        48,
        0x03000000,
        0x43505256,
        len(raw) - 48,
        function,
        pending,
        pending,
        seq,
        0,
    )
    words = (
        (client, parent, obj, 0)
        if function == 10
        else (
            client,
            parent,
            obj,
            klass,
            0,
            size,
            0,
            0,
        )
    )
    struct.pack_into("<4I" if function == 10 else "<8I", raw, 80, *words)
    return checksum(raw)


class Scenario:
    def __init__(self):
        self.vm = VM()
        self.seq = 0

    def rpc(self, function, parent, obj, klass=0, size=0):
        self.seq += 1
        for direction in ("tx", "rx"):
            raw = packet(function, direction, self.seq, self.seq, ROOT, parent, obj, klass, size)
            for kind in ("entry", "return"):
                self.vm.copy(kind, direction=direction, raw=raw)

    def create(self):
        self.vm.begin(allocation(obj=0))
        self.vm.end(allocation())

    def children(self):
        device = allocation(ROOT, ROOT, 1001, 0x80, 56)
        self.vm.begin(device)
        self.rpc(103, 0, 0, size=120)  # Lazy remote client, NOT native Root creation.
        self.rpc(103, ROOT, 1001, 0x80, 56)
        self.vm.end(device)
        sub = allocation(ROOT, 1001, 1002, 0x2080, 4)
        self.vm.begin(sub)
        self.rpc(103, 1001, 1002, 0x2080, 4)
        self.vm.end(sub)

    def free(self, *, root=False, rpc=True):
        raw = struct.pack("<4I", ROOT, 0 if root else ROOT, ROOT if root else 1001, 0)
        self.vm.begin(raw, command=0x29)
        if rpc:
            for obj in (1002, 1001, ROOT):
                self.rpc(10, 0, obj)  # RPC Free parent zero, not native subtree parent.
        self.vm.end(raw, command=0x29)

    def run(self):
        self.create()
        self.children()
        self.free()
        self.children()  # SAME native client, NEW remote client and numeric object reuse.
        self.free(root=True)
        self.create()  # SAME numeric native client, NEW native generation, no observed RPC.
        self.free(root=True, rpc=False)
        assert self.vm.seal() == 1
        return self.vm.batch()


@pytest.fixture(scope="module")
def batch():
    return Scenario().run()


def patch_copy(batch, index, offset, value, *, repair=True):
    copies = list(batch.copies)
    raw = bytearray(copies[index].entry)
    struct.pack_into("<I", raw, offset, value)
    raw = checksum(raw) if repair else bytes(raw)
    copies[index] = replace(copies[index], entry=raw, copied=raw)
    return replace(batch, copies=tuple(copies))


def test_lazy_remote_recreation_does_not_recreate_native_client_or_alias_token_domains(batch):
    result = m.replay(batch)
    assert not result.unresolved and result.observed_rpc_lifetimes_closed
    assert len(result.pairs) == 12 and len(result.remote_clients) == 2
    assert len(result.remote_objects) == 4 and len(result.native_processes) == 1
    native = result.native_processes[0].lineage
    assert len(native.clients) == 2 and len(native.objects) == 4 and native.native_metadata_closed
    a, b = result.remote_clients
    assert a.native_client == b.native_client == native.clients[0].generation
    assert a.generation != b.generation and a.free_reply[1] < b.generation[1][1]
    # First native slot == first copy slot numerically, but never the same generation domain.
    assert a.native_client == a.generation[1] and a.native_client != a.generation
    assert {o.remote_client for o in result.remote_objects} == {a.generation, b.generation}
    assert len({o.generation for o in result.remote_objects}) == 4
    assert len({o.native_object for o in result.remote_objects}) == 4
    assert all(o.free_request and o.free_reply for o in result.remote_objects)
    assert not any(getattr(result, f.name) for f in fields(result) if not f.init)
    assert type(result).__repr__ is object.__repr__
    assert type(result.pairs[0]).__repr__ is object.__repr__
    with pytest.raises(FrozenInstanceError):
        result.physical_authority = True


@pytest.mark.parametrize(
    "index,offset,value,repair,reason",
    [
        (0, 32, 1, False, "RPC-checksum"),
        (0, 40, 2, True, "unqualified-RPC-shape"),
        (0, 48, 0, True, "unqualified-RPC-shape"),
        (0, 52, 0, True, "unqualified-RPC-shape"),
        (0, 56, 68, True, "unqualified-RPC-shape"),
        (0, 60, 999, True, "unqualified-RPC-shape"),
        (0, 76, 1, True, "unqualified-RPC-shape"),
        (0, 72, 0xFFFFFFFF, True, "unqualified-RPC-shape"),
        (0, 108, 1, True, "allocation-reserved"),
        (0, 64, 0, True, "request-status"),
        (0, 68, 0, True, "request-status"),
        (0, 96, 1, True, "request-status"),
        (1, 80, ROOT + 1, True, "changed-target-or-order"),
        (1, 84, ROOT, True, "changed-target-or-order"),
        (1, 88, ROOT, True, "changed-target-or-order"),
        (1, 92, 1, True, "changed-target-or-order"),
        (1, 100, 0, True, "changed-target-or-order"),
        (1, 104, 1, True, "changed-target-or-order"),
        (1, 64, 1, True, "native-or-reply-status"),
        (1, 68, 0xFFFFFFFF, True, "native-or-reply-status"),
        (1, 96, 1, True, "native-or-reply-status"),
        (2, 72, 1, True, "RPC-sequence-reuse-without-queue-epoch"),
        (2, 36, 1, True, "queue-wrap-reuse-or-multiple-unqualified-queues"),
        (3, 36, 1, True, "queue-wrap-reuse-or-multiple-unqualified-queues"),
        (1, 72, 777, True, "no-same-invocation-request"),
    ],
)
def test_ambiguous_protocol_never_closes_or_grants(batch, index, offset, value, repair, reason):
    changed = patch_copy(batch, index, offset, value, repair=repair)
    result = m.replay(changed)
    assert reason in {i.reason for i in result.unresolved}
    assert not result.observed_rpc_lifetimes_closed and not result.accounting_eligible
    assert m.replay(batch).observed_rpc_lifetimes_closed  # No retained mutable replay state.


@pytest.mark.parametrize("change", ["missing-reply", "orphan", "opaque", "page", "changed-copy"])
def test_missing_asynchronous_partial_or_changed_copy_keeps_original_unresolved(batch, change):
    copies = list(batch.copies)
    if change == "missing-reply":
        del copies[1]
    else:
        overrides = {
            "orphan": dict(invocation=None),
            "opaque": dict(flags=5),
            "page": dict(page_index=1),
            "changed-copy": dict(copied=bytes(112)),
        }
        copies[0] = replace(copies[0], **overrides[change])
    result = m.replay(replace(batch, copies=tuple(copies)))
    assert result.unresolved and not result.observed_rpc_lifetimes_closed


@pytest.mark.parametrize(
    "which", ["remote-root-size", "object-size", "free-parent", "missing-alloc"]
)
def test_native_metadata_or_root_free_cannot_substitute_remote_lifecycle(batch, which):
    if which == "missing-alloc":
        changed = replace(batch, copies=batch.copies[2:])
    else:
        index, offset, value = {
            "remote-root-size": (0, 100, 4),
            "object-size": (2, 100, 120),
            "free-parent": (6, 84, ROOT),
        }[which]
        changed = patch_copy(patch_copy(batch, index, offset, value), index + 1, offset, value)
    result = m.replay(changed)
    assert result.unresolved and not result.observed_rpc_lifetimes_closed


def test_same_client_native_concurrency_is_not_serialized_by_completion_order(batch):
    calls = list(batch.calls)
    calls[2] = replace(calls[2], begin=calls[1].begin + 1)
    result = m.replay(replace(batch, calls=tuple(calls)))
    assert "shared-client-call-overlap" in {i.reason for i in result.unresolved}
    assert not result.observed_rpc_lifetimes_closed


@pytest.mark.parametrize("kind", [0, 7, 8, 9])
def test_opaque_shared_delegated_or_unmapped_native_semantics_stay_unresolved(batch, kind):
    calls = list(batch.calls)
    calls[1] = replace(calls[1], kind=kind)
    result = m.replay(replace(batch, calls=tuple(calls)))
    assert result.unresolved and not result.observed_rpc_lifetimes_closed


def test_reused_process_handle_numbers_are_not_cross_process_adopted(batch):
    calls = list(batch.calls)
    calls[0] = replace(calls[0], worker=ACTOR + (1 << 32))
    result = m.replay(replace(batch, calls=tuple(calls)))
    assert result.unresolved and not result.observed_rpc_lifetimes_closed


def test_native_failure_cannot_be_overridden_by_successful_RPCs(batch):
    calls = list(batch.calls)
    c = calls[1]
    calls[1] = replace(c, after=(*c.after[:6], 1, 0))
    result = m.replay(replace(batch, calls=tuple(calls)))
    assert result.unresolved and not result.observed_rpc_lifetimes_closed


@pytest.mark.parametrize("value", [None, (), object()])
def test_wrong_replay_container_rejected(value):
    with pytest.raises(DiagnosticError):
        m.replay(value)
