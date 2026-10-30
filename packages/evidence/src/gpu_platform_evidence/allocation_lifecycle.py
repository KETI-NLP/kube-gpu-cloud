"""Local v2 allocation model. Fixture conclusions never authorize execution or billing."""

import re
from dataclasses import asdict, dataclass, replace
from enum import StrEnum
from typing import Literal

from gpu_platform_evidence import digest
from gpu_platform_evidence.node_observation import sha, uuid

SCHEMA = "allocation-lifecycle-v2"


def check(condition: bool, reason: str) -> None:
    if not condition:
        raise ValueError(reason)


def natural(value: int) -> None:
    check(type(value) is int and 0 <= value < 2**63, "InvalidInteger")


class Capability(StrEnum):
    OBSERVE = "runtime_events"
    ALLOCATE = "allocation_authority"
    FENCE = "launch_fence"
    DEADLINE = "independent_deadline"
    RELEASE = "physical_release"
    OPERATIONAL_RELEASE = "operational_release"
    PUBLISH = "accounting_publish"


# Build-time ceilings, not a client-controlled profile registry. No live authority exists.
PROFILE_CAPS = {
    "allocation-authority-v1": frozenset({Capability.ALLOCATE}),
    "launch-fence-v1": frozenset({Capability.FENCE}),
    "independent-deadline-v1": frozenset({Capability.DEADLINE}),
    "physical-release-v1": frozenset({Capability.RELEASE}),
    "operational-release-v1": frozenset({Capability.OPERATIONAL_RELEASE}),
    "fixture-authority-v2": frozenset({Capability.ALLOCATE}),
    "fixture-observer-v2": frozenset({Capability.OBSERVE}),
    "fixture-fence-v2": frozenset({Capability.FENCE, Capability.DEADLINE}),
    "fixture-witness-v2": frozenset({Capability.RELEASE}),
    "nri-observation-v2": frozenset({Capability.OBSERVE}),
}


@dataclass(frozen=True)
class NodeScope:
    cluster_uid: str
    node_uid: str
    boot_id: str

    def __post_init__(self) -> None:
        for value in asdict(self).values():
            uuid(value)


@dataclass(frozen=True)
class SourceRegistration:
    source_id: str
    epoch: str
    revision: int
    profile: str
    build_digest: str
    public_key: str
    principal: str
    scope: NodeScope
    authority_binding: str
    devices: tuple[str, ...]
    capabilities: frozenset[Capability]
    revoked: bool = False

    def __post_init__(self) -> None:
        uuid(self.source_id)
        uuid(self.epoch)
        natural(self.revision)
        check(self.revision > 0, "InvalidRevision")
        for value in (self.build_digest, self.public_key, self.authority_binding):
            sha(value)
        check(
            isinstance(self.principal, str) and 0 < len(self.principal) <= 256, "InvalidPrincipal"
        )
        check(type(self.scope) is NodeScope, "InvalidScope")
        check(self.profile in PROFILE_CAPS, "UnsupportedProfile")
        check(type(self.capabilities) is frozenset, "ImmutableCapabilitiesRequired")
        check(all(type(c) is Capability for c in self.capabilities), "InvalidCapability")
        check(self.capabilities <= PROFILE_CAPS[self.profile], "CapabilityEscalation")
        check(type(self.revoked) is bool, "InvalidRevocation")
        check(type(self.devices) is tuple and len(self.devices) <= 256, "InvalidDevices")
        check(len(set(self.devices)) == len(self.devices), "DuplicateDevice")
        for device in self.devices:
            check(isinstance(device, str) and device.startswith("GPU-"), "FullGPURequired")
            uuid(device[4:])

    @property
    def fingerprint(self) -> str:
        value = asdict(self)
        value["capabilities"] = sorted(self.capabilities)
        return digest(value)

    def require(self, capability: Capability, identity: "AllocationIdentity") -> None:
        check(not self.revoked, "SourceRevoked")
        check(capability in self.capabilities, "CapabilityDenied")
        check(self.scope == identity.scope, "SourceScopeChanged")
        check(identity.device_uuid in self.devices, "DeviceOutsideScope")


@dataclass(frozen=True)
class ClaimBinding:
    namespace: str
    name: str
    uid: str
    allocation_hash: str
    pod_uids: tuple[str, ...]

    def __post_init__(self) -> None:
        for value in (self.namespace, self.name):
            check(bool(re.fullmatch(r"[a-z0-9][a-z0-9.-]{0,252}", value)), "InvalidClaimName")
        uuid(self.uid)
        sha(self.allocation_hash)
        check(type(self.pod_uids) is tuple and len(self.pod_uids) == 1, "SharedClaimUnsupported")
        uuid(self.pod_uids[0])


@dataclass(frozen=True)
class AllocationIdentity:
    allocation_id: str
    generation: int
    group_id: str
    attempt_id: str
    rank: int
    pod_uid: str
    container_name: str
    device_uuid: str
    scope: NodeScope
    resource_name: str = "nvidia.com/gpu"
    claim: ClaimBinding | None = None

    def __post_init__(self) -> None:
        for value in (self.allocation_id, self.group_id, self.attempt_id, self.pod_uid):
            uuid(value)
        natural(self.generation)
        natural(self.rank)
        check(type(self.scope) is NodeScope, "InvalidScope")
        check(
            bool(re.fullmatch(r"[a-z0-9][a-z0-9-]{0,62}", self.container_name)),
            "InvalidContainerName",
        )
        check(self.resource_name == "nvidia.com/gpu", "UnsupportedResource")
        check(self.device_uuid.startswith("GPU-"), "FullGPURequired")
        uuid(self.device_uuid[4:])
        if self.claim is not None:
            check(type(self.claim) is ClaimBinding, "InvalidClaim")
            check(self.claim.pod_uids == (self.pod_uid,), "ClaimPodMismatch")

    @property
    def fingerprint(self) -> str:
        return digest({"schema": SCHEMA, **asdict(self)})


@dataclass(frozen=True)
class RuntimeBinding:
    allocation_hash: str
    sandbox_id: str
    container_id: str
    generation: int
    runtime_handler: str
    scope: NodeScope
    evidence_hash: str

    def __post_init__(self) -> None:
        sha(self.allocation_hash)
        sha(self.evidence_hash)
        natural(self.generation)
        check(type(self.scope) is NodeScope, "InvalidScope")
        for value in (self.sandbox_id, self.container_id):
            check(bool(re.fullmatch(r"containerd://[a-f0-9]{64}", value)), "InvalidRuntimeID")
        check(
            bool(re.fullmatch(r"[a-z0-9][a-z0-9.-]{0,127}", self.runtime_handler)), "InvalidHandler"
        )


class AllocationState(StrEnum):
    INTENT = "IntentRecorded"
    DISPATCHED = "DispatchedUnknown"
    PREPARED = "PreparedByAuthority"
    RELEASING = "ReleaseRequested"
    RELEASED = "ReleasedByAuthority"
    QUARANTINED = "Quarantined"


class RuntimeState(StrEnum):
    ABSENT = "AbsentUnproven"
    CREATED = "CreatedObserved"
    START = "StartRequested"
    RUNNING = "RunningObserved"
    STOPPED = "StoppedObserved"
    REMOVED = "RemovedObserved"
    GAP = "Gap"


@dataclass(frozen=True)
class RuntimeRecord:
    binding: RuntimeBinding
    state: RuntimeState = RuntimeState.ABSENT
    sequence: int = 0
    last_event_hash: str | None = None
    source_hash: str | None = None


@dataclass(frozen=True)
class Lifecycle:
    identity: AllocationIdentity
    allocation: AllocationState = AllocationState.INTENT
    runtimes: tuple[RuntimeRecord, ...] = ()
    authority_hash: str | None = None
    authority_sequence: int = 0
    authority_event_hash: str | None = None
    release: Literal["Pending", "Verified", "Rejected", "Unknown"] = "Pending"
    issues: tuple[str, ...] = ()
    assessment_issues: tuple[str, ...] = ()

    @property
    def execution_enabled(self) -> bool:
        return False

    @property
    def accounting_eligible(self) -> bool:
        return False

    @property
    def release_verified(self) -> bool:
        return False

    def quarantine(self, reason: str) -> "Lifecycle":
        return replace(
            self,
            allocation=AllocationState.QUARANTINED,
            release="Unknown",
            issues=tuple(dict.fromkeys((*self.issues, reason))),
        )


def authority_transition(
    state: Lifecycle, action: str, source: SourceRegistration, sequence: int, raw_hash: str
) -> Lifecycle:
    """Trusted fixture input only; callers cannot use this as a signed live wire parser."""
    source.require(Capability.ALLOCATE, state.identity)
    natural(sequence)
    sha(raw_hash)
    event_hash = digest([action, source.fingerprint, sequence, raw_hash])
    if state.authority_hash not in (None, source.fingerprint):
        return state.quarantine("AuthorityChanged")
    if sequence == state.authority_sequence and event_hash == state.authority_event_hash:
        return state
    if sequence != state.authority_sequence + 1:
        return state.quarantine("AuthoritySequenceConflict")
    transitions = {
        (AllocationState.INTENT, "Dispatch"): AllocationState.DISPATCHED,
        (AllocationState.DISPATCHED, "Prepared"): AllocationState.PREPARED,
        (AllocationState.DISPATCHED, "Release"): AllocationState.RELEASING,
        (AllocationState.PREPARED, "Release"): AllocationState.RELEASING,
        (AllocationState.RELEASING, "Released"): AllocationState.RELEASED,
    }
    target = transitions.get((state.allocation, action))
    if target is None:
        return state.quarantine("InvalidAuthorityTransition")
    return replace(
        state,
        allocation=target,
        authority_hash=source.fingerprint,
        authority_sequence=sequence,
        authority_event_hash=event_hash,
        release="Pending",
        assessment_issues=(),
    )


def bind_runtime(state: Lifecycle, binding: RuntimeBinding) -> Lifecycle:
    if (
        binding.scope != state.identity.scope
        or binding.allocation_hash != state.identity.fingerprint
    ):
        return state.quarantine("RuntimeScopeChanged")
    if any(r.binding == binding for r in state.runtimes):
        return state
    if any(
        r.binding.container_id == binding.container_id or r.binding.generation == binding.generation
        for r in state.runtimes
    ):
        return state.quarantine("RuntimeBindingConflict")
    if state.runtimes and binding.generation <= max(r.binding.generation for r in state.runtimes):
        return state.quarantine("RuntimeGenerationRegression")
    result = replace(
        state,
        runtimes=(*state.runtimes, RuntimeRecord(binding)),
        release="Pending",
        assessment_issues=(),
    )
    if state.allocation != AllocationState.PREPARED:
        return result.quarantine("BindingOutsidePreparedAllocation")
    if any(r.state not in (RuntimeState.STOPPED, RuntimeState.REMOVED) for r in state.runtimes):
        return result.quarantine("PreviousGenerationUnresolved")
    return result


def observe_runtime(
    state: Lifecycle,
    container_id: str,
    kind: str,
    source: SourceRegistration,
    sequence: int,
    raw_hash: str,
    *,
    origin: str = "callback",
) -> Lifecycle:
    source.require(Capability.OBSERVE, state.identity)
    natural(sequence)
    sha(raw_hash)
    matches = [r for r in state.runtimes if r.binding.container_id == container_id]
    if not matches:
        return state.quarantine("UnboundRuntime")
    record = matches[0]
    event_hash = digest([kind, origin, sequence, raw_hash, source.fingerprint])
    if sequence == record.sequence and event_hash == record.last_event_hash:
        return state
    transitions = {
        (RuntimeState.ABSENT, "Create"): RuntimeState.CREATED,
        (RuntimeState.CREATED, "Start"): RuntimeState.START,
        (RuntimeState.START, "PostStart"): RuntimeState.RUNNING,
        (RuntimeState.CREATED, "Stop"): RuntimeState.STOPPED,
        (RuntimeState.START, "Stop"): RuntimeState.STOPPED,
        (RuntimeState.RUNNING, "Stop"): RuntimeState.STOPPED,
        (RuntimeState.STOPPED, "Remove"): RuntimeState.REMOVED,
        (RuntimeState.CREATED, "Remove"): RuntimeState.REMOVED,
    }
    issue = None
    if record.source_hash not in (None, source.fingerprint):
        issue = "RuntimeSourceChanged"
    elif sequence != record.sequence + 1:
        issue = "RuntimeSequenceGap"
    elif origin != "callback":
        issue = "RecoveredUnproven"
    target = transitions.get((record.state, kind))
    if target is None:
        issue = issue or "RuntimeOrderConflict"
    updated = replace(
        record,
        state=target if target is not None and not issue else RuntimeState.GAP,
        sequence=sequence,
        last_event_hash=event_hash,
        source_hash=source.fingerprint,
    )
    result = replace(
        state,
        runtimes=tuple(updated if r == record else r for r in state.runtimes),
        release="Pending",
        assessment_issues=(),
    )
    return result.quarantine(issue) if issue else result


def admit_identity(identity: AllocationIdentity, retained: tuple[Lifecycle, ...]) -> None:
    """Local fixture admission. A physical device is never freed by a runtime Stop or ACK."""
    for previous in retained:
        old = previous.identity
        if old == identity:
            continue
        check(
            (old.allocation_id, old.generation) != (identity.allocation_id, identity.generation),
            "AllocationIdentityConflict",
        )
        if old.allocation_id == identity.allocation_id:
            check(identity.generation > old.generation, "AllocationGenerationRegression")
        if old.claim and identity.claim and old.claim.uid == identity.claim.uid:
            raise ValueError("ClaimReuseUnsupported")
        if (old.scope.cluster_uid, old.scope.node_uid, old.device_uuid) == (
            identity.scope.cluster_uid,
            identity.scope.node_uid,
            identity.device_uuid,
        ):
            # Even a model-level Verified must not free a real device.
            check(
                previous.release == "Verified"
                and not previous.issues
                and previous.allocation == AllocationState.RELEASED,
                "DeviceBusyOrUnknown",
            )


@dataclass(frozen=True)
class ReleaseEvidence:
    allocation_hash: str
    authority_hash: str
    observer_hash: str
    fence_hash: str
    witness_hash: str
    authority_event_hash: str
    runtime_head_hash: str
    bindings: tuple[str, ...]
    raw_hash: str
    fresh: bool
    fence_applied: bool
    deadline_verified: bool
    processes_absent: bool
    witness_accepted: bool

    def __post_init__(self) -> None:
        for key, value in asdict(self).items():
            if key.endswith("_hash"):
                sha(value)
        check(
            type(self.bindings) is tuple and len(set(self.bindings)) == len(self.bindings),
            "InvalidBindingCoverage",
        )
        for name in (
            "fresh",
            "fence_applied",
            "deadline_verified",
            "processes_absent",
            "witness_accepted",
        ):
            check(type(getattr(self, name)) is bool, "InvalidEvidenceBoolean")


def runtime_head(state: Lifecycle) -> str:
    return digest([asdict(r) for r in state.runtimes])


def assess_release(
    state: Lifecycle,
    evidence: ReleaseEvidence,
    authority: SourceRegistration,
    observer: SourceRegistration,
    fence: SourceRegistration,
    witness: SourceRegistration,
) -> Lifecycle:
    """Composition verifier for injected local facts; no production profile or usage publisher."""
    issues = list(state.issues)
    sources = (authority, observer, fence, witness)
    for source, capability in zip(
        sources,
        (Capability.ALLOCATE, Capability.OBSERVE, Capability.FENCE, Capability.RELEASE),
        strict=True,
    ):
        try:
            source.require(capability, state.identity)
        except ValueError as error:
            issues.append(str(error))
    if Capability.DEADLINE not in fence.capabilities:
        issues.append("IndependentDeadlineMissing")
    for attribute in ("source_id", "principal", "public_key"):
        if len({getattr(s, attribute) for s in sources}) != 4:
            issues.append("IndependentIdentityMissing")
    if len({s.authority_binding for s in sources}) != 1:
        issues.append("AuthorityBindingMismatch")
    if any(not s.profile.startswith("fixture-") for s in sources):
        issues.append("LiveCompositionNotAccepted")
    if (
        evidence.authority_hash,
        evidence.observer_hash,
        evidence.fence_hash,
        evidence.witness_hash,
    ) != tuple(s.fingerprint for s in sources):
        issues.append("RegistrationChanged")
    if evidence.allocation_hash != state.identity.fingerprint:
        issues.append("AllocationMismatch")
    if (
        state.allocation != AllocationState.RELEASED
        or state.authority_hash != authority.fingerprint
    ):
        issues.append("AuthorityReleaseMissing")
    if (
        evidence.authority_event_hash != state.authority_event_hash
        or evidence.runtime_head_hash != runtime_head(state)
    ):
        issues.append("EvidenceHeadChanged")
    if (
        not state.runtimes
        or set(evidence.bindings) != {r.binding.container_id for r in state.runtimes}
        or any(
            r.state not in (RuntimeState.STOPPED, RuntimeState.REMOVED)
            or r.source_hash != observer.fingerprint
            for r in state.runtimes
        )
    ):
        issues.append("RuntimeCoverageIncomplete")
    for field in (
        "fresh",
        "fence_applied",
        "deadline_verified",
        "processes_absent",
        "witness_accepted",
    ):
        if not getattr(evidence, field):
            issues.append("Unproven:" + field)
    return replace(
        state,
        release="Unknown" if issues else "Verified",
        assessment_issues=tuple(dict.fromkeys(issues)),
    )
