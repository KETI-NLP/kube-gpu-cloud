"""Replay immutable dispatch scalars into LOCAL diagnostic handle generations.

Tokens include the capture epoch and original publication sequence, never just
a reused numeric handle. No source/S1/key, physical profile, durable state,
release, budget, Credit or accountant is created here. Native parent-Free0 is
only local metadata retirement, not success of every child firmware free.
"""

import struct
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from typing import TypedDict

from gpu_platform_agent import rm_dispatch_history as history
from gpu_platform_agent.gsp_free_diagnostic import DiagnosticError


def _check(value, reason):
    if not value:
        raise DiagnosticError(reason)


@dataclass(frozen=True, repr=False)
class Record:
    sequence: int
    worker: int
    command: int
    parameter_bytes: int
    kind: int
    scalars: tuple[int, ...] = field(repr=False)

    @property
    def successful(self):
        return self.kind != 0 and self.scalars[6:] == (0, 0)


@dataclass(frozen=True, repr=False)
class Batch:
    capture_epoch: str
    records: tuple[Record, ...] = field(repr=False)
    sealed: bool
    original_source_authenticated: bool = field(default=False, init=False)
    complete_GPU_inventory: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


def decode(projection, scope: history.Scope, *, current: Callable[[], history.Scope]) -> Batch:
    def check_current():
        try:
            value = current()
        except Exception:
            raise DiagnosticError("rm-history-current-reader") from None
        _check(
            type(value) is history.Scope and asdict(value) == asdict(scope), "rm-history-current"
        )

    _check(type(scope) is history.Scope, "rm-history-scope")
    check_current()
    _check(
        type(projection) is dict and set(projection) == {"mode", "frames", "status"},
        "rm-history-shape",
    )
    _check(projection["mode"] == history.MODE, "rm-history-mode")
    frames = projection["frames"]
    _check(type(frames) is tuple and len(frames) == 2, "rm-history-frames")
    header, raw = frames
    _check(
        type(header) is type(raw) is bytes
        and len(header) == 80
        and len(raw) == history.LIMIT * history.RECORD_BYTES,
        "rm-history-frames",
    )
    state = projection["status"]
    _check(
        type(state) is dict
        and set(state) == {"scope_matches", "stable", "sealed"}
        and all(type(v) is bool for v in state.values()),
        "rm-history-status",
    )
    _check(
        state["scope_matches"] and state["stable"] and header[:40] == header[40:],
        "rm-history-drift",
    )
    armed, reserved, published, active, errors = struct.unpack_from("<5Q", header)
    _check(armed in {1, 2} and state["sealed"] == (armed == 2), "rm-history-seal")
    _check(
        errors == active == 0 and reserved == published and reserved <= history.LIMIT,
        "rm-history-gap",
    )
    records = []
    for index in range(reserved):
        row = raw[index * history.RECORD_BYTES : (index + 1) * history.RECORD_BYTES]
        seq, worker, command, size, *words = struct.unpack("<2Q12I", row)
        scalars, kind, padding = tuple(words[:8]), words[8], words[9]
        _check(seq == index + 1 and padding == 0, "rm-history-sequence")
        _check(0 < worker >> 32 < 2**31 and 0 < worker & 0xFFFFFFFF < 2**31, "rm-history-worker")
        spec = history.SPECS.get((command, size))
        if spec is None:
            _check(
                kind == 0 and scalars[:6] == (0,) * 6 and scalars[6] == 0xFFFFFFFF,
                "rm-history-opaque",
            )
        else:
            expected, spans = spec
            _check(kind == expected, "rm-history-ABI")
            allowed = {at for _, count, start in spans for at in range(start, start + count)} | set(
                range(28, 32)
            )
            data = row[24:56]
            _check(
                all(data[at] == 0 for at in range(32) if at not in allowed), "rm-history-padding"
            )
        records.append(Record(seq, worker, command, size, kind, scalars))
    _check(
        raw[reserved * history.RECORD_BYTES :]
        == bytes((history.LIMIT - reserved) * history.RECORD_BYTES),
        "rm-history-tail",
    )
    check_current()
    return Batch(scope.capture_epoch, tuple(records), armed == 2)


@dataclass(frozen=True, repr=False)
class ObjectGeneration:
    client_generation: tuple[str, int]
    handle: int = field(repr=False)
    generation: tuple[str, int]
    parent: int = field(repr=False)
    klass: int | None
    native_retired_at: int | None
    duplicated_from: tuple[tuple[str, int], tuple[str, int]] | None = field(repr=False)


@dataclass(frozen=True, repr=False)
class ClientGeneration:
    handle: int = field(repr=False)
    generation: tuple[str, int]
    native_retired_at: int | None


@dataclass(frozen=True, repr=False)
class Lineage:
    clients: tuple[ClientGeneration, ...] = field(repr=False)
    objects: tuple[ObjectGeneration, ...] = field(repr=False)
    unresolved_sequences: tuple[int, ...]
    native_metadata_closed: bool
    original_source_authenticated: bool = field(default=False, init=False)
    generation_authority: bool = field(default=False, init=False)
    complete_GPU_inventory: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


class _ClientState(TypedDict):
    handle: int
    generation: tuple[str, int]
    native_retired_at: int | None


class _ObjectState(TypedDict):
    client_generation: tuple[str, int]
    handle: int
    generation: tuple[str, int]
    parent: int
    klass: int | None
    native_retired_at: int | None
    duplicated_from: tuple[tuple[str, int], tuple[str, int]] | None


def lineage(batch: Batch) -> Lineage:
    """Pure replay only; a new/restarted collector cannot adopt prior clients.

    Unknown commands, failures, unclassified controls and delegation are kept
    unresolved, not silently rolled back or promoted to complete coverage.
    Independent physical graph/firmware/end/fence checks remain necessary.
    """
    _check(type(batch) is Batch, "rm-lineage-batch")
    clients: list[_ClientState] = []
    objects: list[_ObjectState] = []
    live: dict[int, _ClientState] = {}
    unresolved: list[int] = []
    epoch = batch.capture_epoch
    for event in batch.records:
        seq, words, kind = event.sequence, event.scalars, event.kind
        root, parent, handle, klass, aux0, aux1, _, _ = words
        if not event.successful:
            unresolved.append(seq)
            continue  # Failed allocation never adopts a pre-existing handle.
        if kind in {1, 2, 5} and root == parent == 0 and klass in {0, 1, 0x41}:
            _check(handle > 0 and handle not in live, "rm-lineage-client-reuse")
            generation = (epoch, seq)
            clients.append(dict(handle=handle, generation=generation, native_retired_at=None))
            live[handle] = clients[-1]
            continue
        if kind == 6:
            # Only the exact read-only command whitelist already used by our
            # RM client census is classified here; no generic CONTROL-is-read.
            if handle not in {0x201, 0x205, 0x2080014A, 0x20800102, 0x2080018D, 0x2080018E}:
                unresolved.append(seq)
            continue
        if kind == 8:
            unresolved.append(seq)  # Share policy alone does not close peer refs.
            continue
        _check(root in live, "rm-lineage-missing-client")
        client = live[root]
        generation = client["generation"]
        owned = [
            o
            for o in objects
            if o["client_generation"] == generation and o["native_retired_at"] is None
        ]
        by_handle = {o["handle"]: o for o in owned}
        if kind == 3:
            if handle == root:
                client["native_retired_at"] = seq
                for obj in owned:
                    obj["native_retired_at"] = seq
                del live[root]
            else:
                _check(handle in by_handle, "rm-lineage-missing-object")
                retired = {handle}
                while True:
                    more = {o["handle"] for o in owned if o["parent"] in retired}
                    if more <= retired:
                        break
                    retired |= more
                for obj in owned:
                    if obj["handle"] in retired:
                        obj["native_retired_at"] = seq
            continue
        _check(kind in {1, 2, 4, 5, 7, 9}, "rm-lineage-unsupported")
        _check(parent == root or parent in by_handle, "rm-lineage-missing-parent")
        _check(handle > 0 and handle != root and handle not in by_handle, "rm-lineage-object-reuse")
        source: _ObjectState | None = None
        object_class: int | None = klass
        if kind == 7:
            source_client = live.get(klass)
            candidates = [
                o
                for o in objects
                if source_client is not None
                and o["client_generation"] == source_client["generation"]
                and o["handle"] == aux0
                and o["native_retired_at"] is None
            ]
            if len(candidates) == 1:
                source = candidates[0]
                object_class = source["klass"]
            else:
                object_class = None
                unresolved.append(seq)
        else:
            _check(klass > 0, "rm-lineage-object-class")
        objects.append(
            dict(
                client_generation=generation,
                handle=handle,
                generation=(epoch, seq),
                parent=parent,
                klass=object_class,
                native_retired_at=None,
                duplicated_from=(source["client_generation"], source["generation"])
                if source
                else None,
            )
        )
    return Lineage(
        tuple(ClientGeneration(**v) for v in clients),
        tuple(ObjectGeneration(**v) for v in objects),
        tuple(unresolved),
        batch.sealed and not live and not unresolved,
    )
