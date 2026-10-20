"""Exact R580 PID-list mutations, not cached ProcID or delegation authority.

Only successful original 0xd04 copied requests enter this replay. The target
integer is ignored for PID policy equality. Unknown inherited defaults stay
unknown until replacement; neither replacement nor revoke repairs an earlier
uncertain native history. No source, state store, journal or accountant.
"""

from dataclasses import dataclass, field

from gpu_platform_agent import rm_core_controls as core
from gpu_platform_agent.runtime_rm_cleanup_probe import check


@dataclass(frozen=True, repr=False)
class State:
    # None means an unobserved inherited/global list, NOT an empty list.
    entries: tuple[tuple[bool, int], ...] | None = field(repr=False)

    @property
    def conditional_PID_allow_mask(self):
        """Defined PID-list rights IF its kernel callback matches.

        Require never grants rights. This is not the actual callback result,
        cached access map, global policy, or permission to duplicate anything.
        """
        if self.entries is None:
            return None
        return dict(self.entries).get(False, 0) & 15


def update(state, request):
    check(type(state) is State)
    check(type(request) is tuple and len(request) == 4)
    target, mask, kind, action = request
    check(all(type(n) is int and 0 <= n < 2**32 for n in (target, mask)))
    check(type(kind) is int and kind == 4 and type(action) is int and 0 <= action < 8)
    check(
        state.entries is None
        or type(state.entries) is tuple
        and all(
            type(row) is tuple
            and len(row) == 2
            and type(row[0]) is bool
            and type(row[1]) is int
            and 0 <= row[1] < 2**32
            for row in state.entries
        )
        and tuple(sorted(dict(state.entries).items())) == state.entries
    )
    compose, revoke, require = bool(action & 4), bool(action & 1), bool(action & 2)
    if compose and state.entries is None:
        return State(None)
    entries = dict(state.entries or ()) if compose else {}
    if revoke:
        if require in entries:
            remaining = entries[require] & ~mask
            # rsAccessMaskIsEmpty tests the FOUR defined rights, not all32.
            if remaining & 15:
                entries[require] = remaining
            else:
                del entries[require]
    else:
        entries[require] = entries.get(require, 0) | mask
    return State(tuple(sorted(entries.items())))


@dataclass(frozen=True, repr=False)
class Change:
    invocation: tuple[str, int]
    client_generation: tuple[str, int]
    before: State = field(repr=False)
    after: State = field(repr=False)


@dataclass(frozen=True, repr=False)
class ClientOrigin:
    client_generation: tuple[str, int]
    invoking_task_generation: tuple[str, int]
    invoking_task_start_boottime_ns: int
    cached_ProcID_observed: bool = field(default=False, init=False)
    process_birth_verified: bool = field(default=False, init=False)


@dataclass(frozen=True, repr=False)
class UnobservedFree:
    """Successful exact NVOS00, not evidence of an absent or freed object.

    Earlier retired generations are candidates only, never an adoption of
    the unobserved object. This obligation survives a later native root Free.
    """

    invocation: tuple[str, int]
    client_generation: tuple[str, int]
    earlier_retired_generations: tuple[tuple[str, int], ...]
    unresolved: tuple[str, ...] = field(
        default=(
            "unobserved-object-or-idempotent-Free",
            "external-backing-and-Unix-FD-lifetime-unresolved",
        ),
        init=False,
    )
    native_object_absence_verified: bool = field(default=False, init=False)
    complete_Unix_FD_lifetime: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


@dataclass(frozen=True, repr=False)
class History:
    changes: tuple[Change, ...] = field(repr=False)
    client_origins: tuple[ClientOrigin, ...] = field(repr=False)
    unmodeled_invocations: tuple[tuple[str, int], ...]
    core_controls: tuple[core.Control, ...] = field(repr=False)
    unobserved_frees: tuple[UnobservedFree, ...] = field(repr=False)
    complete_policy_or_delegation_history: bool = field(default=False, init=False)
    cached_client_process_identity_verified: bool = field(default=False, init=False)
    global_policy_and_cached_rights_verified: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


class _Replay:
    """One-shot private input to the EXISTING native reference replay."""

    def __init__(self, batch, policies, tasks):
        from gpu_platform_agent.rm_policy_copy_decode import Policy
        from gpu_platform_agent.rm_task_generations_decode import Inventory as Tasks

        check(type(tasks) is Tasks and tasks.allocations.native == batch)
        check(type(policies) is tuple and all(type(p) is Policy for p in policies))
        self.batch, self.tasks = batch, tasks
        self.policies = {p.invocation: p for p in policies}
        check(len(self.policies) == len(policies))
        expected = {c.token for c in batch.calls if c.kind == 6 and c.before[2] == 0xD04}
        check(set(self.policies) == expected)
        for call in batch.calls:
            if call.token not in expected:
                continue
            p = self.policies[call.token]
            check(call.command == 0x2A and call.parameter_bytes == 32)
            check(call.before[:6] == call.after[:6])
            check(call.before[0] == call.before[1] and call.before[3:6] == (0, 12, 0))
            check(type(p.copy_status) is type(p.control_status) is int)
            check(0 <= p.copy_status < 2**32 and p.control_status == call.after[6])
            check((p.copied_request is None) == bool(p.copy_status))
            if p.copied_request is not None:
                check(type(p.copied_request) is tuple and len(p.copied_request) == 4)
                check(all(type(n) is int for n in p.copied_request))
                a, b, c, d = p.copied_request
                check(0 <= a < 2**32 and 0 <= b < 2**32 and 0 <= c < 2**16 and 0 <= d < 256)
        self.states: dict[int, State] = {}
        self.changes: list[Change] = []
        self.origins: list[ClientOrigin] = []
        self.core_controls: list[core.Control] = []
        self.unobserved_frees: list[UnobservedFree] = []
        self.started = self.closed = False

    def begin(self, batch):
        check(not self.started and not self.closed and batch is self.batch)
        self.started = True

    def is_policy(self, call):
        return call.token in self.policies

    def requires_core(self, call):
        """A qualified command cannot fall back to the legacy number-only READS.

        A missing/retired/wrong-class object or rejected ABI stays unknown in
        this explicit replay. The separate legacy inventory remains unchanged.
        """
        check(self.started and not self.closed)
        return any(spec[1] == call.before[2] for spec in core.SPECS)

    def root(self, call, generation):
        check(self.started and not self.closed and generation not in self.states)
        bindings = {i.invocation: i.task_generation for i in self.tasks.invocations}
        task_id = bindings[call.token]
        task = self.tasks.tasks[task_id[1] - 1]
        check(task.generation == task_id and task.worker == call.worker)
        self.origins.append(ClientOrigin(call.token, task_id, task.start_boottime_ns))
        self.states[generation] = State(None)

    def control(self, call, client):
        check(self.started and not self.closed)
        p = self.policies.get(call.token)
        if p is None or p.copy_status or not call.successful:
            return False
        request = p.copied_request
        if request is None or request[2] != 4 or request[3] & ~7:
            return False
        before = self.states[client]
        after = update(before, request)
        self.changes.append(Change(call.token, (call.token[0], client), before, after))
        self.states[client] = after
        return True

    def finish(self):
        check(self.started and not self.closed)
        self.closed = True
        consumed = {c.invocation for c in self.changes}
        return History(
            tuple(self.changes),
            tuple(self.origins),
            tuple(sorted(set(self.policies) - consumed)),
            tuple(self.core_controls),
            tuple(self.unobserved_frees),
        )

    def unobserved_free(self, call, client, retired):
        """Only after the existing replay found a LIVE client, no live object.

        The public compatibility branch can return NV_OK without finding a
        resource. Cache invalidation and external/deferred references remain
        unresolved. hObjectParent is ignored by Nv01FreeWithSecInfo, but its
        original scalar must still be unchanged. Never handle root/client
        absence, failed calls, races or already poisoned history here.
        """
        check(self.started and not self.closed)
        if (
            type(call.kind) is not int
            or call.kind != 3
            or type(call.command) is not int
            or call.command != 0x29
            or type(call.parameter_bytes) is not int
            or call.parameter_bytes != 16
            or not call.successful
            or call.before[:6] != call.after[:6]
            or call.before[3:6] != (0, 0, 0)
            or not call.before[0]
            or not call.before[2]
            or call.before[0] == call.before[2]
        ):
            return False
        check(type(client) is int and client in self.states)
        check(
            type(retired) is tuple
            and all(type(g) is int and 0 < g <= 1024 for g in retired)
            and tuple(sorted(set(retired))) == retired
        )
        self.unobserved_frees.append(
            UnobservedFree(
                call.token,
                (call.token[0], client),
                tuple((call.token[0], generation) for generation in retired),
            )
        )
        return True

    def core_control(self, call, class_id, resource_generation):
        check(self.started and not self.closed)
        item = core.classify(call, class_id, resource_generation)
        if item is None:
            return False
        self.core_controls.append(item)
        return True
