"""Provider-side Create/Start gate; not an installed native enforcer or source.

The injected lease MUST serialize intent, native effect and result against fence,
revocation and competitors using the provider's existing durable journal. This
module creates no journal, grant, registration, usage or release fact. Neither a
workload binding nor a test lease confers actual runtime authority.
"""

from dataclasses import asdict, dataclass, replace
from datetime import UTC, datetime

from gpu_platform_contracts.workload_bindings import WorkloadBinding
from gpu_platform_evidence import digest
from gpu_platform_evidence.allocation_lifecycle import NodeScope
from gpu_platform_evidence.node_observation import sha, uuid
from gpu_platform_evidence.runtime_allocation import INTENT, SNAPSHOT, binding_sha256

LAUNCH = frozenset({"create", "start"})
RECOVERY = frozenset({"terminate", "kill", "delete"})
OBSERVE = frozenset({"state"})
ERRORS = frozenset(
    {
        "RuntimeGuardClockInvalid",
        "RuntimeGuardBindingInvalid",
        "RuntimeGuardGenerationInvalid",
        "RuntimeGuardRankInvalid",
        "RuntimeGuardGroupBindingChanged",
        "RuntimeGuardScopeInvalid",
        "RuntimeGuardCurrentStateInvalid",
        "RuntimeGuardOutcomeInvalid",
        "RuntimeGuardTargetChanged",
        "RuntimeGuardScopeChanged",
        "RuntimeGuardPermissionDenied",
        "RuntimeGuardOwnershipChanged",
        "RuntimeGuardBootChanged",
        "RuntimeGuardAllocationNotCurrent",
        "RuntimeGuardSourceNotCurrent",
        "RuntimeGuardDeadlineNotCurrent",
        "RuntimeGuardLaunchFenced",
        "RuntimeGuardLaunchExpiredOrFuture",
        "RuntimeGuardTargetInvalid",
        "RuntimeGuardOperationUnsupported",
        "RuntimeGuardProviderUnavailable",
        "RuntimeGuardReconciliationRequired",
        "RuntimeGuardClockRegressed",
        "RuntimeGuardNativeOutcomeUnknown",
        "RuntimeGuardProviderFailed",
    }
)


class RuntimeGuardError(ValueError):
    def __init__(self, code):
        super().__init__(code if code in ERRORS else "RuntimeGuardProviderFailed")


def check(value, code):
    if not value:
        raise RuntimeGuardError(code)


def aware(value):
    check(
        type(value) is datetime and value.tzinfo is not None and value.utcoffset() is not None,
        "RuntimeGuardClockInvalid",
    )
    return value.astimezone(UTC)


@dataclass(frozen=True)
class RuntimeTarget:
    binding: WorkloadBinding
    group_id: str
    allocation_id: str
    generation: int
    rank: int
    boot_id: str
    pod_uid: str
    container_id: str
    spec_sha256: str
    start_before: datetime
    allocation_sha256: str
    allocation_binding_profile: str = SNAPSHOT

    def __post_init__(self):
        check(type(self.binding) is WorkloadBinding, "RuntimeGuardBindingInvalid")
        check(
            len(self.binding.nodes) == 2 and self.binding.queue is not None,
            "RuntimeGuardBindingInvalid",
        )
        for value in (self.group_id, self.allocation_id, self.boot_id, self.pod_uid):
            uuid(value)
        for value in (self.container_id, self.spec_sha256, self.allocation_sha256):
            sha(value)
        check(
            type(self.allocation_binding_profile) is str
            and self.allocation_binding_profile in {SNAPSHOT, INTENT},
            "RuntimeGuardBindingInvalid",
        )
        check(
            type(self.generation) is int and 1 <= self.generation < 2**63,
            "RuntimeGuardGenerationInvalid",
        )
        check(
            type(self.rank) is int and 0 <= self.rank < len(self.binding.nodes),
            "RuntimeGuardRankInvalid",
        )
        check(
            self.binding.issued_at <= aware(self.start_before) < self.binding.deadline,
            "RuntimeGuardBindingInvalid",
        )

    @property
    def scope(self):
        return NodeScope(
            str(self.binding.cluster_uid), str(self.binding.nodes[self.rank].uid), self.boot_id
        )

    @property
    def sha256(self):
        return digest(self.record())

    def record(self):
        # Omit the new discriminator for legacy custody. Do not reinterpret or
        # rewrite any retained v1 target, bootstrap, journal or unit name.
        return {
            "binding": self.binding.model_dump(mode="json"),
            **{
                name: aware(getattr(self, name)).isoformat()
                if name == "start_before"
                else getattr(self, name)
                for name in self.__dataclass_fields__
                if name != "binding"
                and not (name == "allocation_binding_profile" and getattr(self, name) == SNAPSHOT)
            },
        }

    def matches_allocation(self, value):
        return binding_sha256(value, self.allocation_binding_profile) == self.allocation_sha256

    @classmethod
    def from_group(cls, group, **identity):
        """Use a trusted current group row, never request-supplied admission flags."""
        try:
            binding = WorkloadBinding.model_validate(group["binding"]["user_runtime"])
            scope = group["binding"]
            check(
                str(group["attempt_id"]) == str(binding.attempt_id)
                and aware(group["deadline"]) == binding.deadline
                and scope["cluster_uid"] == str(binding.cluster_uid)
                and scope["namespace"] == binding.namespace.name
                and scope["namespace_uid"] == str(binding.namespace.uid)
                and scope["scope_id"] == str(binding.scope_id)
                and binding.queue is not None
                and scope["queue"] == binding.queue.name
                and scope["queue_uid"] == str(binding.queue.uid)
                and scope["ranks"]
                == [
                    {
                        "node_name": node.name,
                        "node_uid": str(node.uid),
                        "architecture": node.architecture,
                    }
                    for node in binding.nodes
                ],
                "RuntimeGuardGroupBindingChanged",
            )
            return cls(
                binding=binding,
                group_id=str(group["id"]),
                start_before=aware(group["start_before"]),
                **identity,
            )
        except (ValueError, TypeError, KeyError, AttributeError):
            raise RuntimeGuardError("RuntimeGuardGroupBindingChanged") from None


@dataclass(frozen=True)
class CurrentRuntime:
    """Trusted provider read under its lease, not a user or signed ACK assertion."""

    target_sha256: str
    scope: NodeScope
    permission_current: bool
    ownership_current: bool
    allocation_current: bool
    source_current: bool
    independent_deadline_current: bool
    launch_fenced: bool

    def __post_init__(self):
        sha(self.target_sha256)
        check(type(self.scope) is NodeScope, "RuntimeGuardScopeInvalid")
        for name in (
            "permission_current",
            "ownership_current",
            "allocation_current",
            "source_current",
            "independent_deadline_current",
            "launch_fenced",
        ):
            check(type(getattr(self, name)) is bool, "RuntimeGuardCurrentStateInvalid")


@dataclass(frozen=True)
class PriorOutcome:
    state: str
    exit_code: int | None = None

    def __post_init__(self):
        check(self.state in {"Known", "Unresolved"}, "RuntimeGuardOutcomeInvalid")
        check(
            self.state == "Unresolved"
            and self.exit_code is None
            or self.state == "Known"
            and type(self.exit_code) is int
            and 0 <= self.exit_code <= 255,
            "RuntimeGuardOutcomeInvalid",
        )


@dataclass(frozen=True)
class RuntimeState:
    """Closed native State projection, never an allocation or release fact."""

    container_id: str
    status: str
    pid: int

    def __post_init__(self):
        sha(self.container_id)
        check(
            type(self.status) is str and self.status in {"created", "running", "stopped"},
            "RuntimeGuardOutcomeInvalid",
        )
        check(
            type(self.pid) is int
            and (
                self.status == "stopped"
                and self.pid == 0
                or self.status != "stopped"
                and 0 < self.pid < 2**31
            ),
            "RuntimeGuardOutcomeInvalid",
        )


def validate_current(current, target, *, launch, now):
    from gpu_platform_agent.runtime_sandbox_execution import (
        CurrentSandboxRuntime,
        SandboxExecutionTarget,
    )

    sandbox = type(target) is SandboxExecutionTarget
    check(
        type(current) is (CurrentSandboxRuntime if sandbox else CurrentRuntime),
        "RuntimeGuardCurrentStateInvalid",
    )
    check(current.target_sha256 == target.sha256, "RuntimeGuardTargetChanged")
    check(
        current.scope.cluster_uid == target.scope.cluster_uid
        and current.scope.node_uid == target.scope.node_uid,
        "RuntimeGuardScopeChanged",
    )
    check(current.permission_current, "RuntimeGuardPermissionDenied")
    check(current.ownership_current, "RuntimeGuardOwnershipChanged")
    if launch:
        check(current.scope == target.scope, "RuntimeGuardBootChanged")
        if not sandbox:
            check(current.allocation_current, "RuntimeGuardAllocationNotCurrent")
        check(current.source_current, "RuntimeGuardSourceNotCurrent")
        check(current.independent_deadline_current, "RuntimeGuardDeadlineNotCurrent")
        check(not current.launch_fenced, "RuntimeGuardLaunchFenced")
        binding = target.binding
        check(
            binding.issued_at <= now < binding.expires_at <= binding.deadline
            and now < target.start_before,
            "RuntimeGuardLaunchExpiredOrFuture",
        )


def result(target, operation, exit_code, *, invoked):
    return {
        "contract": "gpu-platform-scoped-runtime-invocation/v1",
        "target_sha256": target.sha256,
        "operation": operation,
        "native_exit_code": exit_code,
        "native_invoked": invoked,
        "allocation_authority_verified": False,
        "independent_deadline_verified": False,
        "physical_release_verified": False,
        "settlement_authorized": False,
    }


def read_current(lease, *, launch):
    # Live source I/O applies only to NEW launch. Known/recovery/State retain
    # their exact current permission/ownership checks without a vanished source.
    reader = getattr(lease, "current_launch", None) if launch else None
    return reader() if reader is not None else lease.current()


def invoke(
    target,
    operation,
    *,
    authority=None,
    native=None,
    clock=lambda: datetime.now(UTC),
    on_state=None,
):
    """At most one native attempt; unresolved effects require provider reconciliation.

    authority.lease(target, operation) is a context manager over existing native
    provider custody. Its lease supplies current(), lookup(), intent(), finish().
    intent() must durably commit BEFORE I/O; finish() commits the native result.
    lookup() returns None or PriorOutcome, never synthesizes success from absence.
    native.invoke(target, operation) must bind the exact binary/root/spec/container
    and implement the independent deadline. allocation_sha256 pins original raw
    (snapshot-v1) or the separate stable planned identity (intent-v2). Neither
    is a new assignment, a source fact, an execution grant or an account.
    There is no default live backend.
    """
    from gpu_platform_agent.runtime_sandbox_execution import SandboxExecutionTarget

    check(type(target) in {RuntimeTarget, SandboxExecutionTarget}, "RuntimeGuardTargetInvalid")
    try:
        # Pydantic's frozen model does not freeze nested checkpoint dictionaries.
        # Detach and revalidate before custody so a caller cannot mutate the
        # metadata passed to native I/O after its fingerprint was checked.
        target = (
            target.detached()
            if type(target) is SandboxExecutionTarget
            else replace(
                target,
                binding=WorkloadBinding.model_validate_json(target.binding.model_dump_json()),
            )
        )
    except (ValueError, TypeError, AttributeError):
        raise RuntimeGuardError("RuntimeGuardBindingInvalid") from None
    check(
        type(operation) is str and operation in LAUNCH | RECOVERY | OBSERVE,
        "RuntimeGuardOperationUnsupported",
    )
    check(authority is not None and native is not None, "RuntimeGuardProviderUnavailable")
    check(
        on_state is None or operation == "state" and callable(on_state),
        "RuntimeGuardOperationUnsupported",
    )
    try:
        with authority.lease(target, operation) as lease:
            initial = aware(clock())
            effect_time = initial
            validate_current(lease.current(), target, launch=False, now=initial)

            def validate_launch(lower):
                current = read_current(lease, launch=True)
                observed = aware(clock())
                check(observed >= lower, "RuntimeGuardClockRegressed")
                validate_current(current, target, launch=True, now=observed)
                return observed

            def dispatch(after):
                # A fixed native adapter can do bounded binary/spec preparation
                # first. Recheck under the SAME custody immediately before its
                # process launch, so preparation cannot extend the start window.
                def before_effect():
                    nonlocal effect_time
                    if operation in LAUNCH:
                        final = validate_launch(after)
                    else:
                        final = aware(clock())
                        check(final >= after, "RuntimeGuardClockRegressed")
                        validate_current(lease.current(), target, launch=False, now=final)
                    effect_time = final

                checked = getattr(native, "invoke_checked", None)
                return (
                    checked(target, operation, before_effect=before_effect)
                    if checked is not None
                    else native.invoke(target, operation)
                )

            if operation in OBSERVE:
                # A live read is not an idempotent mutation result. Never cache
                # state or require new writable journal capacity to observe it.
                try:
                    observation = dispatch(initial)
                    if type(observation) is RuntimeState:
                        check(
                            observation.container_id == target.container_id,
                            "RuntimeGuardOutcomeInvalid",
                        )
                        exit_code = 0
                    else:
                        check(on_state is None, "RuntimeGuardOutcomeInvalid")
                        exit_code = observation
                    check(
                        type(exit_code) is int and 0 <= exit_code <= 255,
                        "RuntimeGuardOutcomeInvalid",
                    )
                except Exception:
                    raise RuntimeGuardError("RuntimeGuardNativeOutcomeUnknown") from None
                if type(observation) is RuntimeState:
                    # Capture and consumer execute under the SAME existing
                    # custody. Recheck after capture and after PID pinning;
                    # no writable journal entry or cached State is created.
                    after = aware(clock())
                    check(after >= effect_time, "RuntimeGuardClockRegressed")
                    validate_current(lease.current(), target, launch=False, now=after)
                    if on_state is not None:
                        try:
                            on_state(observation)
                        except Exception:
                            raise RuntimeGuardError("RuntimeGuardNativeOutcomeUnknown") from None
                    final = aware(clock())
                    check(final >= after, "RuntimeGuardClockRegressed")
                    validate_current(lease.current(), target, launch=False, now=final)
                    return result(target, operation, 0, invoked=True) | {
                        "state": asdict(observation)
                    }
                return result(target, operation, exit_code, invoked=True)
            previous = lease.lookup()
            if previous is not None:
                check(type(previous) is PriorOutcome, "RuntimeGuardOutcomeInvalid")
                check(previous.state == "Known", "RuntimeGuardReconciliationRequired")
                validate_current(lease.current(), target, launch=False, now=aware(clock()))
                return result(target, operation, previous.exit_code, invoked=False)
            if operation in LAUNCH:
                initial = validate_launch(initial)
            else:
                validate_current(lease.current(), target, launch=False, now=initial)
            lease.intent()
            immediate = aware(clock())
            check(immediate >= initial, "RuntimeGuardClockRegressed")
            if operation in LAUNCH:
                immediate = validate_launch(immediate)
            else:
                validate_current(lease.current(), target, launch=False, now=immediate)
            effect_time = immediate
            # Do not retry any native failure, timeout or lost result here.
            try:
                exit_code = dispatch(immediate)
                check(
                    type(exit_code) is int and 0 <= exit_code <= 255, "RuntimeGuardOutcomeInvalid"
                )
                if operation in LAUNCH:
                    validate_launch(effect_time)
                lease.finish(exit_code)
            except Exception:
                raise RuntimeGuardError("RuntimeGuardNativeOutcomeUnknown") from None
            return result(target, operation, exit_code, invoked=True)
    except RuntimeGuardError:
        raise
    except Exception:
        raise RuntimeGuardError("RuntimeGuardProviderFailed") from None
