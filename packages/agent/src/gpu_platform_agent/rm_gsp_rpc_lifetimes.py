"""Pure replay of observed RPC metadata, NOT firmware/GPU lifetime authority.

Reuse native lineage; retain original call/copy tokens. A native client can
outlive several lazy remote client alloc/Free RPC cycles. No assumed queue
epoch, native/RPC linearization, consumed reply, allocation parameters, journal,
source, release, budget, Credit or accountant. Unsupported/ambiguous evidence
stays explicit and cannot close even the diagnostic graph.
"""

import struct
from dataclasses import dataclass, field, replace

from gpu_platform_agent import rm_dispatch_lineage as native
from gpu_platform_agent import rm_gsp_call_decode as joint
from gpu_platform_agent.gsp_free_diagnostic import (
    HEADER_VERSION,
    PENDING,
    SIGNATURE,
    DiagnosticError,
)

Token = tuple[str, int]
RemoteToken = tuple[str, Token]


@dataclass(frozen=True)
class Unresolved:
    kind: str
    token: Token
    reason: str


@dataclass(frozen=True, repr=False)
class NativeProcess:
    process: int
    lineage: native.Lineage = field(repr=False)


@dataclass(frozen=True, repr=False)
class Pair:
    invocation: Token
    request: Token
    reply: Token
    worker: int
    begin: int
    end: int
    function: int
    rpc_sequence: int
    tx_queue_sequence: int
    rx_queue_sequence: int
    client: int = field(repr=False)
    parent: int = field(repr=False)
    object: int = field(repr=False)
    klass: int | None
    params_size: int
    flags: int
    reply_status: tuple[int, int, int]
    queue: Token | None = None  # Capture-local observation, NOT queue lifetime/generation.


@dataclass(frozen=True, repr=False)
class RemoteClient:
    native_client: Token
    generation: RemoteToken  # Domain + ORIGINAL copy token, never native Root token.
    alloc_reply: Token
    free_request: Token | None = None
    free_reply: Token | None = None


@dataclass(frozen=True, repr=False)
class RemoteObject:
    native_object: Token
    remote_client: RemoteToken
    generation: RemoteToken
    alloc_reply: Token
    klass: int
    free_request: Token | None = None
    free_reply: Token | None = None


@dataclass(frozen=True, repr=False)
class Lifetimes:
    native_processes: tuple[NativeProcess, ...] = field(repr=False)
    pairs: tuple[Pair, ...] = field(repr=False)
    remote_clients: tuple[RemoteClient, ...] = field(repr=False)
    remote_objects: tuple[RemoteObject, ...] = field(repr=False)
    unresolved: tuple[Unresolved, ...]
    observed_rpc_lifetimes_closed: bool
    original_source_authenticated: bool = field(default=False, init=False)
    queue_lifetime_proven: bool = field(default=False, init=False)
    firmware_reply_consumed: bool = field(default=False, init=False)
    allocation_parameters_observed: bool = field(default=False, init=False)
    RM_linearization_proven: bool = field(default=False, init=False)
    generation_authority: bool = field(default=False, init=False)
    complete_GPU_inventory: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


def replay(batch: joint.Batch, *, queue_bindings=None) -> Lifetimes:
    """Only after original Raw COMMIT/strict joint decode/current admission.

    Endpoints delimit copied observations, not RM linearization. Shared-client
    concurrent calls cannot be serialized by completion order. Process identity
    here is a capture-local label, never process-birth/source attestation.
    """
    if type(batch) is not joint.Batch or len(batch.calls) > 256 or len(batch.copies) > 128:
        raise DiagnosticError("rm-rpc-batch")
    if queue_bindings is not None:
        if type(queue_bindings) is not dict or set(queue_bindings) != {
            c.token for c in batch.copies
        }:
            raise DiagnosticError("rm-rpc-queue-bindings")
        for copy in batch.copies:
            token = queue_bindings[copy.token]
            if (
                type(token) is not tuple
                or len(token) != 2
                or token[0] != copy.token[0]
                or type(token[1]) is not int
                or not 0 < token[1] <= 128
            ):
                raise DiagnosticError("rm-rpc-queue-bindings")
    issues: list[Unresolved] = []

    def issue(kind, token, reason):
        value = Unresolved(kind, token, reason)
        if value not in issues:
            issues.append(value)

    calls = {call.token: call for call in batch.calls}
    if len(calls) != len(batch.calls):
        raise DiagnosticError("rm-rpc-calls")
    processes: list[NativeProcess] = []
    by_process: dict[int, list] = {}
    for call in batch.calls:
        by_process.setdefault(call.worker >> 32, []).append(call)
    for process_id, members in by_process.items():
        ambiguous: set[Token] = set()
        for index, left in enumerate(members):
            roots = {left.before[0], left.after[0]}
            if left.before[:3] == (0, 0, 0) and left.after[3] in {0, 1, 0x41}:
                roots.add(left.after[2])
            roots.discard(0)
            for right in members[index + 1 :]:
                peers = {right.before[0], right.after[0]}
                if right.before[:3] == (0, 0, 0) and right.after[3] in {0, 1, 0x41}:
                    peers.add(right.after[2])
                if roots & peers and max(left.begin, right.begin) < min(left.end, right.end):
                    ambiguous.update((left.token, right.token))
        if ambiguous:
            for token in sorted(ambiguous):
                issue("native", token, "shared-client-call-overlap")
            continue  # No invented order or numeric-handle rewriting of this process.
        records = tuple(
            native.Record(c.token[1], c.worker, c.command, c.parameter_bytes, c.kind, c.after)
            for c in sorted(members, key=lambda c: c.end)
        )
        try:
            # SAME original IDs and scalar outputs, not a forged old wire/header.
            lineage = native.lineage(native.Batch(members[0].token[0], records, True))
        except DiagnosticError:
            for call in members:
                issue("native", call.token, "native-lineage-unresolved")
            continue
        processes.append(NativeProcess(process_id, lineage))
        for sequence in lineage.unresolved_sequences:
            issue("native", (members[0].token[0], sequence), "native-semantics-unresolved")

    def wire(copy):
        raw = copy.entry
        if (
            not copy.supported_prefix
            or copy.invocation not in calls
            or raw != copy.copied
            or copy.page_index != 0
            or len(raw) not in (96, 112)
        ):
            issue("copy", copy.token, "unmatched-opaque-or-partial")
            return None
        count = struct.unpack_from("<I", raw, 40)[0]
        version, signature, length, function, result, private, seq, gfid = struct.unpack_from(
            "<8I", raw, 48
        )
        if (
            raw[:32] != bytes(32)
            or raw[44:48] != bytes(4)
            or count != 1
            or version != HEADER_VERSION
            or signature != SIGNATURE
            or gfid != 0
            or function not in (10, 103)
            or length != (48 if function == 10 else 64)
            or len(raw) != 48 + length
            or seq == PENDING
        ):
            issue("copy", copy.token, "unqualified-RPC-shape")
            return None
        checksum = 0
        for (word,) in struct.iter_unpack("<I", raw):
            checksum ^= word
        if checksum:
            issue("copy", copy.token, "RPC-checksum")
            return None
        words = struct.unpack_from("<4I" if function == 10 else "<8I", raw, 80)
        if function == 103 and words[7] != 0:
            issue("copy", copy.token, "allocation-reserved")
            return None
        return function, seq, result, private, words, struct.unpack_from("<I", raw, 36)[0]

    pending: dict[tuple, tuple] = {}
    pairs: list[Pair] = []
    sequences: dict[tuple, Token] = {}
    last_rpc: dict[Token | None, tuple[int, Token]] = {}
    last_queue: dict[tuple, tuple[int, Token]] = {}
    for copy in sorted(batch.copies, key=lambda c: c.begin):
        value = wire(copy)
        if value is None:
            continue
        function, seq, result, private, words, queue = value
        domain = None if queue_bindings is None else queue_bindings[copy.token]
        prior_queue = last_queue.get((domain, copy.direction))
        if prior_queue is not None and queue <= prior_queue[0]:
            issue("copy", prior_queue[1], "queue-wrap-reuse-or-multiple-unqualified-queues")
            issue("copy", copy.token, "queue-wrap-reuse-or-multiple-unqualified-queues")
        last_queue[domain, copy.direction] = queue, copy.token
        key = domain, copy.invocation, function, seq
        if copy.direction == "tx":
            previous_rpc = last_rpc.get(domain)
            if previous_rpc is not None and seq <= previous_rpc[0]:
                issue("copy", previous_rpc[1], "RPC-wrap-reuse-or-unqualified-order")
                issue("copy", copy.token, "RPC-wrap-reuse-or-unqualified-order")
            last_rpc[domain] = seq, copy.token
            if (domain, seq) in sequences:
                issue("copy", sequences[domain, seq], "RPC-sequence-reuse-without-queue-epoch")
                issue("copy", copy.token, "RPC-sequence-reuse-without-queue-epoch")
                continue
            sequences[domain, seq] = copy.token
            if result != PENDING or private != PENDING or words[3 if function == 10 else 4] != 0:
                issue("copy", copy.token, "request-status")
                continue
            pending[key] = (copy, value)
        elif copy.direction == "rx":
            old = pending.pop(key, None)
            if old is None:
                issue("copy", copy.token, "no-same-invocation-request")
                continue
            tx, sent = old
            before = sent[4]
            target_bytes = 3 if function == 10 else 4
            same = before[:target_bytes] == words[:target_bytes]
            if function == 103:
                same = same and before[5:] == words[5:]
            if not same or tx.end >= copy.begin or tx.worker != copy.worker:
                issue("copy", copy.token, "changed-target-or-order")
                continue
            assert copy.invocation is not None
            pairs.append(
                Pair(
                    copy.invocation,
                    tx.token,
                    copy.token,
                    copy.worker,
                    tx.begin,
                    copy.end,
                    function,
                    seq,
                    sent[5],
                    queue,
                    words[0],
                    words[1],
                    words[2],
                    None if function == 10 else words[3],
                    0 if function == 10 else words[5],
                    0 if function == 10 else words[6],
                    (result, private, words[3 if function == 10 else 4]),
                    domain,
                )
            )
        else:
            issue("copy", copy.token, "direction")
    for copy, _ in pending.values():
        issue("copy", copy.token, "missing-same-invocation-reply")

    clients: list[RemoteClient] = []
    objects: list[RemoteObject] = []
    live: dict[tuple, int] = {}
    object_live: dict[tuple[RemoteToken, int], int] = {}
    last_reply: dict[tuple, int] = {}

    def visible(generation, retired, call):
        created = calls.get(generation)
        ended = calls.get((generation[0], retired)) if retired is not None else None
        return (
            created is not None
            and (created.token == call.token or created.end < call.begin)
            and (retired is None or ended is not None and call.end <= ended.end)
        )

    for pair in sorted(pairs, key=lambda p: p.end):
        call = calls[pair.invocation]
        if pair.reply_status != (0, 0, 0) or not call.successful:
            issue("pair", pair.request, "native-or-reply-status")
            continue
        process = next((p for p in processes if p.process == pair.worker >> 32), None)
        candidates = (
            []
            if process is None
            else [
                client
                for client in process.lineage.clients
                if client.handle == pair.client
                and visible(client.generation, client.native_retired_at, call)
            ]
        )
        if len(candidates) != 1:
            issue("pair", pair.request, "missing-original-native-client")
            continue
        client = candidates[0]
        token = client.generation
        client_key = token, pair.queue
        if pair.begin <= last_reply.get(client_key, 0):
            issue("pair", pair.request, "overlapping-client-RPCs")
            continue
        last_reply[client_key] = pair.end
        if pair.function == 103 and (pair.parent, pair.object, pair.klass) == (0, 0, 0):
            created = calls[client.generation]
            if created.kind not in {1, 2} or (pair.params_size, pair.flags) != created.after[4:6]:
                issue("pair", pair.request, "remote-client-allocation-metadata")
                continue
            if client_key in live:
                issue("pair", pair.request, "remote-client-reuse-without-Free-reply")
                continue
            live[client_key] = len(clients)
            clients.append(RemoteClient(token, ("remote-client", pair.request), pair.reply))
            continue
        if client_key not in live:
            issue("pair", pair.request, "missing-observed-remote-client-alloc")
            continue
        index = live[client_key]
        remote = clients[index]
        object_key = remote.generation, pair.object
        if pair.function == 103:
            assert process is not None
            targets = [
                obj
                for obj in process.lineage.objects
                if obj.client_generation == token
                and obj.handle == pair.object
                and obj.klass == pair.klass
                and obj.generation == pair.invocation
                and visible(obj.generation, obj.native_retired_at, call)
            ]
            if (
                len(targets) != 1
                or object_key in object_live
                or pair.klass is None
                or pair.parent != targets[0].parent
                or call.kind not in {1, 2}
                or (pair.params_size, pair.flags) != call.after[4:6]
            ):
                issue("pair", pair.request, "unmapped-or-reused-native-object")
                continue
            object_live[object_key] = len(objects)
            objects.append(
                RemoteObject(
                    targets[0].generation,
                    remote.generation,
                    ("remote-object", pair.request),
                    pair.reply,
                    pair.klass,
                )
            )
        elif call.kind != 3:
            issue("pair", pair.request, "non-Free-native-invocation")
        elif pair.parent != 0:
            issue("pair", pair.request, "unqualified-Free-parent")
        elif pair.object == pair.client:
            if any(generation == remote.generation for generation, _ in object_live):
                issue("pair", pair.request, "remote-client-Free-with-live-objects")
                continue
            clients[index] = replace(remote, free_request=pair.request, free_reply=pair.reply)
            del live[client_key]
        elif object_key not in object_live:
            issue("pair", pair.request, "missing-observed-remote-object-alloc")
        else:
            obj_index = object_live[object_key]
            obj = objects[obj_index]
            assert process is not None
            original = next(o for o in process.lineage.objects if o.generation == obj.native_object)
            if original.native_retired_at != call.token[1]:
                issue("pair", pair.request, "Free-outside-native-object-retirement")
                continue
            objects[obj_index] = replace(obj, free_request=pair.request, free_reply=pair.reply)
            del object_live[object_key]
    for index in live.values():
        issue("pair", clients[index].generation[1], "no-observed-remote-client-Free")
    for index in object_live.values():
        issue("pair", objects[index].generation[1], "no-observed-remote-object-Free")
    for process in processes:
        if not process.lineage.native_metadata_closed:
            for client in process.lineage.clients:
                if client.native_retired_at is None:
                    issue("native", client.generation, "no-observed-native-client-Free")
    closed = (
        bool(pairs)
        and not issues
        and bool(processes)
        and all(p.lineage.native_metadata_closed for p in processes)
        and not live
        and not object_live
    )
    return Lifetimes(
        tuple(processes), tuple(pairs), tuple(clients), tuple(objects), tuple(issues), closed
    )
