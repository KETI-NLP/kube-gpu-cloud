"""Retained native call windows -> exact580 reference inventory component.

No new hooks, GET APIs, source, journal, accountant or authority. Called after
the existing original Raw COMMIT. Duplicate references share an origin across
native clients; freeing a parent retires only that client's references. Root
and object handle reuse keep prior generations. Overlapping mutations, foreign
sources, import backings and delegation remain explicit unresolved evidence.
This replay is NOT an exhaustive driver/firmware inventory or a live producer.
"""

from dataclasses import dataclass, field
from typing import Any

from gpu_platform_evidence import runtime_rm_ownership as wire
from gpu_platform_evidence.runtime_rm_driver import DRIVER

from gpu_platform_agent import rm_dispatch_window_decode as native
from gpu_platform_agent.gsp_free_diagnostic import DiagnosticError

READS = frozenset({0x201, 0x205, 0x2080014A, 0x20800102, 0x2080018D, 0x2080018E})


def check(value):
    if not value:
        raise DiagnosticError("rm-ownership-input")


@dataclass(frozen=True, repr=False)
class Inventory:
    capture_epoch: str
    clients: tuple[tuple[int, int, int | None], ...] = field(repr=False)
    references: tuple[tuple[int, int, int, int, int, int, int | None], ...] = field(repr=False)
    unresolved: tuple[tuple[int, str], ...]
    capacity: int = field(default=256, repr=False)
    backend_qualified: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)

    def record(self):
        check(type(self.capacity) is int and self.capacity in {256, 1024})
        value = dict(
            profile=wire.PROFILE if self.capacity == 256 else wire.LARGE_PROFILE,
            abi_driver=DRIVER,
            capture_epoch=self.capture_epoch,
            clients=[
                dict(zip(("generation", "created_at", "native_retired_at"), r, strict=True))
                for r in self.clients
            ],
            references=[
                dict(
                    zip(
                        (
                            "generation",
                            "client_generation",
                            "parent_generation",
                            "origin_generation",
                            "class_id",
                            "created_at",
                            "native_retired_at",
                        ),
                        r,
                        strict=True,
                    )
                )
                for r in self.references
            ],
            unresolved=[dict(sequence=s, reason=r) for s, r in self.unresolved],
            blockers=list(wire.BLOCKERS),
            backend_qualified=False,
        )
        wire.validate(value)
        return value


def replay(batch, capture_epoch, *, _capacity=256, _inherited=None):
    """Rebuild from one committed batch only; no restart adoption/checkpoint.

    Ordinals come from original call slots, NOT completion order. An interval
    race poisons all involved client handles for this replay, so a later Free
    cannot manufacture certainty about an unobserved side effect.
    """
    supported = type(batch) is native.Batch
    if not supported:
        from gpu_platform_agent import rm_gsp_call_decode as joint

        supported = type(batch) is joint.Batch
    check(type(_capacity) is int and _capacity in {256, 1024})
    check(supported and type(batch.calls) is tuple and len(batch.calls) <= _capacity)
    calls = batch.calls
    check(
        all(
            type(c) is native.Call and c.token == (capture_epoch, i + 1)
            for i, c in enumerate(calls)
        )
    )
    # These are already strictly decoded windows. Still reject impossible
    # direct construction instead of sorting malformed inputs into validity.
    check(all(type(c.begin) is type(c.end) is int and 0 < c.begin < c.end <= 4096 for c in calls))
    check(len({v for c in calls for v in (c.begin, c.end)}) == 2 * len(calls))
    check(all(len(c.before) == len(c.after) == 8 for c in calls))
    check(
        all(
            type(c.worker) is int
            and 0 < c.worker >> 32 < 2**31
            and 0 < c.worker & 0xFFFFFFFF < 2**31
            for c in calls
        )
    )
    check(all(type(v) is int and 0 <= v < 2**32 for c in calls for v in (*c.before, *c.after)))
    if _inherited is not None:
        from gpu_platform_agent.rm_inherited_policy import _Replay

        check(type(_inherited) is _Replay and _capacity == 1024)
        _inherited.begin(batch)
    clients: list[dict[str, Any]] = []
    refs: list[dict[str, Any]] = []
    live: dict[tuple[int, int], dict[str, Any]] = {}
    issues: set[tuple[int, str]] = set()
    poisoned: set[int] = set()
    racing: set[int] = set()

    def issue(call, reason):
        issues.add((call.token[1], reason))

    def touched(call):
        root, _, handle, source, _, _, _, _ = call.after
        # Root creation has root=0, but its returned handle is its identity.
        own = (root or handle) if call.kind in {1, 2, 5} else root
        return {n for n in (own, source if call.kind == 7 else 0) if n}

    for i, left in enumerate(calls):
        for right in calls[i + 1 :]:
            if left.begin < right.end and right.begin < left.end:
                if left.kind == right.kind == 6 and (
                    _inherited is None
                    or not (_inherited.is_policy(left) or _inherited.is_policy(right))
                ):
                    continue
                shared = touched(left) & touched(right)
                if shared:
                    poisoned |= shared
                    racing |= {left.token[1], right.token[1]}
                    issue(left, "overlapping-mutation")
                    issue(right, "overlapping-mutation")

    for call in sorted(calls, key=lambda c: c.begin):
        seq = call.token[1]
        pid = call.worker >> 32  # private lookup only, never serialized as process identity
        root, parent, handle, klass, aux, flags, _, _ = call.after
        if touched(call) & poisoned:
            issue(call, "overlapping-mutation" if seq in racing else "uncertain-client-history")
            continue
        if not call.successful:
            issue(call, "failed-or-opaque-call")
            poisoned |= touched(call)
            continue
        before = call.before[:6]
        expected = call.after[:6]
        # The public Unix NV_ESC_RM_ALLOC branch forces userspace root
        # classes 0/1/0x41 to NV01_ROOT_CLIENT. Only this exact root request
        # may normalize that field; all other scalar comparisons stay pinned.
        if (
            (call.kind, call.command, call.parameter_bytes) in {(1, 0x2B, 32), (2, 0x2B, 48)}
            and before[0] == before[1] == expected[0] == expected[1] == 0
            and before[3] in {0, 1, 0x41}
            and expected[3] == 0x41
        ):
            before = (*before[:3], 0x41, *before[4:])
        # Public allocation/duplicate handles are INOUT: zero can request a
        # generated output handle. Owner/parent/class/source inputs stay pinned.
        if call.kind in {1, 2, 5, 7, 9} and before[2] == 0:
            before, expected = before[:2] + before[3:], expected[:2] + expected[3:]
        if before != expected:
            issue(call, "changed-input-scalars")
            poisoned |= touched(call) | {call.before[0]}
            continue
        if call.kind == 6:
            if _inherited is not None and _inherited.is_policy(call):
                client = live.get((pid, root))
                if client is not None and _inherited.control(call, client["generation"]):
                    # Known inherited-list mutation is not an allocation or
                    # Free. External recipients/cached ProcID stay unresolved.
                    issue(call, "share-recipient-unresolved")
                    continue
            if _inherited is not None:
                # Resolve the ORIGINAL live root/object, never a class or
                # handle discovered later. Core queries can still retain
                # Unix device-FD references: that obligation is NOT retired.
                client = live.get((pid, root))
                resource = None
                if client is not None:
                    if parent == root:
                        resource = (0x41, client["generation"])
                    else:
                        found = [
                            r
                            for r in refs
                            if r["client_generation"] == client["generation"]
                            and r["handle"] == parent
                            and r["native_retired_at"] is None
                        ]
                        if len(found) == 1:
                            resource = (found[0]["class_id"], found[0]["generation"])
                if resource is not None and _inherited.core_control(
                    call, resource[0], (capture_epoch, resource[1])
                ):
                    continue
            # Exact legacy GET_BUILD_VERSION header; no payload/pointers read.
            # SET_INHERITED_SHARE_POLICY (0xd04) is deliberately NOT a read.
            version_query = (
                call.command == 0x2A
                and call.parameter_bytes == 32
                and root == parent
                and (handle, klass, aux, flags) == (0x101, 0, 40, 0)
            )
            legacy_read = handle in READS and not (
                _inherited is not None and _inherited.requires_core(call)
            )
            if not legacy_read and not version_query:
                issue(call, "unclassified-control")
                poisoned |= touched(call)
            continue
        if call.kind == 8:
            issue(call, "share-recipient-unresolved")
            poisoned |= touched(call)
            continue
        key = (pid, root)
        if call.kind in {1, 2, 5} and root == parent == 0 and klass in {0, 1, 0x41}:
            check(handle > 0)
            key = (pid, handle)
            if key in live:
                issue(call, "live-handle-reuse")
                poisoned.add(handle)
                continue
            created = dict(generation=seq, created_at=call.end, native_retired_at=None)
            clients.append(created)
            live[key] = created
            if _inherited is not None:
                _inherited.root(call, seq)
            continue
        client = live.get(key)
        if client is None:
            issue(call, "missing-client")
            poisoned |= touched(call)
            continue
        owned = {
            r["handle"]: r
            for r in refs
            if r["client_generation"] == client["generation"] and r["native_retired_at"] is None
        }
        if call.kind == 3:
            if handle == root:
                client["native_retired_at"] = call.end
                for ref in owned.values():
                    ref["native_retired_at"] = call.end
                del live[key]
            elif handle not in owned:
                issue(call, "missing-object")
                # NVOS00's public compatibility branch may return NV_OK for
                # an absent resource. Do not invent a reference/retirement,
                # or erase this unresolved obligation. In the explicit lane
                # only, keep unrelated observed native generations usable.
                # Prior poison/races/failures already stopped above.
                earlier_retired = tuple(
                    sorted(
                        r["generation"]
                        for r in refs
                        if r["client_generation"] == client["generation"]
                        and r["handle"] == handle
                        and r["native_retired_at"] is not None
                    )
                )
                if _inherited is not None and _inherited.unobserved_free(
                    call, client["generation"], earlier_retired
                ):
                    continue
                poisoned |= touched(call)
            else:
                retired = {owned[handle]["generation"]}
                while True:
                    more = {
                        r["generation"] for r in owned.values() if r["parent_generation"] in retired
                    }
                    if more <= retired:
                        break
                    retired |= more
                for ref in owned.values():
                    if ref["generation"] in retired:
                        ref["native_retired_at"] = call.end
            continue
        if call.kind not in {1, 2, 4, 5, 7, 9}:
            raise DiagnosticError("rm-ownership-kind")
        if parent != root and parent not in owned:
            issue(call, "missing-parent")
            poisoned |= touched(call)
            continue
        if handle == root or handle in owned or handle == 0:
            issue(call, "live-handle-reuse")
            poisoned |= touched(call)
            continue
        origin = seq
        if call.kind == 7:
            # hClientSrc/hObjectSrc are NOT class IDs. Resolve a unique LIVE
            # original client/ref, including another captured process. No
            # adoption of a preexisting source or match after its retirement.
            source_clients = [c for (_, h), c in live.items() if h == klass]
            source = [
                r
                for r in refs
                if len(source_clients) == 1
                and r["client_generation"] == source_clients[0]["generation"]
                and r["handle"] == aux
                and r["native_retired_at"] is None
            ]
            if len(source) != 1:
                issue(call, "duplicate-source-unresolved")
                poisoned |= touched(call)
                continue
            if flags != 0:
                issue(call, "duplicate-flags-unsupported")
                poisoned |= touched(call)
                continue
            origin, klass = source[0]["origin_generation"], source[0]["class_id"]
        # Class0071 can arrive through the ordinary NVOS21/NVOS64 allocation
        # wrappers too. ABI4 is not the complete list of memory constructors.
        # Never let a missing descriptor make an import look fully owned.
        if call.kind != 7 and (call.kind == 4 or klass in {0x3E, 0x71}):
            issue(
                call,
                "import-backing-unresolved" if klass == 0x71 else "allocation-backing-unresolved",
            )
        check(klass > 0)
        refs.append(
            dict(
                generation=seq,
                client_generation=client["generation"],
                parent_generation=client["generation"]
                if parent == root
                else owned[parent]["generation"],
                origin_generation=origin,
                class_id=klass,
                created_at=call.end,
                native_retired_at=None,
                handle=handle,
            )
        )

    result = Inventory(
        capture_epoch,
        tuple(
            (c["generation"], c["created_at"], c["native_retired_at"])
            for c in sorted(clients, key=lambda c: c["generation"])
        ),
        tuple(
            tuple(
                r[k]
                for k in (
                    "generation",
                    "client_generation",
                    "parent_generation",
                    "origin_generation",
                    "class_id",
                    "created_at",
                    "native_retired_at",
                )
            )
            for r in sorted(refs, key=lambda r: r["generation"])
        ),
        tuple(sorted(issues)),
        capacity=_capacity,
    )
    result.record()
    return result
