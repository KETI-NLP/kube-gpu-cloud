"""Explicit pre-effect operating selection; no return producer or accountant.

Use the existing creator/runtime locks, signed dispatch journal and registered
release source. No caller receipt, timestamp, callback or new allocator exists.
Rebinding requires exactly the already retained policy; it never retries an
uncertain allocation. A missing legacy policy is NEVER inferred on recovery.
"""

from dataclasses import dataclass

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import runtime_gpu_operating_policy as contract
from gpu_platform_evidence.node_observation import public_key
from gpu_platform_evidence.operational_release import BASIS

from gpu_platform_agent.runtime_allocation_source_install import _registered
from gpu_platform_agent.runtime_release_source import RuntimeReleaseSource
from gpu_platform_agent.scoped_runtime_guard import aware, validate_current
from gpu_platform_agent.strict_json import decode_json


@dataclass(frozen=True, repr=False)
class _Binding:
    source: RuntimeReleaseSource
    box: object
    remote: object
    raw: bytes


def check(value):
    if not value:
        raise ValueError("RuntimeGPUOperatingPolicyRejected")


def select(issuer, source, *, session_id):
    check(type(source) is RuntimeReleaseSource)
    with (
        issuer.creation_lease.owner.metadata,
        issuer.authority.lease(issuer.target, "state") as lease,
    ):
        issuer._binding()
        validate_current(
            lease.current(), issuer.target, launch=False, now=aware(issuer.node.handler.clock())
        )
        source.current()
        value = {
            "profile": contract.PROFILE,
            "basis": BASIS,
            "target_sha256": issuer.target.sha256,
            "intent_sha256": issuer.target.allocation_sha256,
            "creator_sha256": issuer.creation_lease.owner.creator_identity.sha256,
            "device_uuids": list(issuer.node.handler.native.gpu_spec.devices),
            "allocation_source": issuer.reader.box.registered,
            "release_source": source.box.registered,
            "release_session_id": session_id,
            "release_source_policy_sha256": digest(source._value),
        }
        raw = canonical(value)
        value = decode_json(raw, "operating policy")
        journal = issuer.authority.journal
        state = journal.state()
        retained = state.get(contract.STATE)
        # Same original policy may be rebound after metadata recovery. New/late
        # selection must precede even AllocationAttempt, not merely successful Open.
        contract.validate(
            value, journal.binding, public_key(journal.key), {} if retained else state["operations"]
        )
        if retained is None:
            check(not issuer.attempted)
            check(
                not any(
                    k in state
                    for k in (
                        "gpu_allocation_attempt",
                        "gpu_allocation_open",
                        "allocation_snapshots",
                    )
                )
            )
        else:
            check(retained == value)
        if issuer.operating_policy is not None:
            check(issuer.operating_policy is issuer._operating_policy_pin)
            check(issuer.operating_policy.source is source and issuer.operating_policy.raw == raw)
        _registered(source.remote, source.box.registered)
        validate_current(
            lease.current(), issuer.target, launch=False, now=aware(issuer.node.handler.clock())
        )
        source.current()
        check(canonical(source.box.registered) == canonical(value["release_source"]))
        check(digest(source._value) == value["release_source_policy_sha256"])
        if retained is None:
            journal.append(contract.KIND, contract.record_id(journal.binding, value), value)
        # Real installed hosts use the existing authenticated central reader.
        # Pin exactly the prefix ending at selection before any grant. If I/O
        # fails the local policy remains immutable, but no in-memory binding is
        # installed: allocate/current cannot silently continue after failed pin.
        from gpu_platform_agent.runtime_permission_reader import CentralRuntimePermissions

        central = issuer.authority.current_reader
        if type(central) is CentralRuntimePermissions:
            bundle = journal.bundle()
            end = next(
                i + 1 for i, r in enumerate(bundle["records"]) if r["body"]["kind"] == contract.KIND
            )
            bundle["records"] = bundle["records"][:end]

            def checked():
                check(issuer.authority.current_reader is central)
                issuer._binding()
                # This is immutable metadata pin/rebind, not native admission.
                # Reuse selection's original custody/current-policy checks.
                # A lost native preparation stays lost and allocate() still
                # rejects it; metadata recovery must not revive or require it.
                source.current()
                validate_current(
                    lease.current(),
                    issuer.target,
                    launch=False,
                    now=aware(issuer.node.handler.clock()),
                )

            central.remote.retain_operating(
                central.ref,
                bundle,
                "pin",
                phase="Owned" if state.get("gpu_allocation_attempt") else "NewAdmission",
                current=checked,
            )
        binding = issuer.operating_policy or _Binding(source, source.box, source.remote, raw)
        issuer.operating_policy = issuer._operating_policy_pin = binding
        current(issuer)
        return digest(value)


def current(issuer):
    """Fresh source checks before each original grant effect, never new authority."""
    policy = issuer.authority.journal.state().get(contract.STATE)
    bound = issuer.operating_policy
    if policy is None:
        check(bound is issuer._operating_policy_pin is None)
        return
    check(type(bound) is _Binding and bound is issuer._operating_policy_pin)
    check(canonical(policy) == bound.raw)
    check(bound.source.box is bound.box and bound.source.remote is bound.remote)
    bound.source.current()
    check(bound.source.box.registered == policy["release_source"])
    check(digest(bound.source._value) == policy["release_source_policy_sha256"])
    check(issuer.reader.box.registered == policy["allocation_source"])
    check(issuer.target.allocation_sha256 == policy["intent_sha256"])
    check(issuer.creation_lease.owner.creator_identity.sha256 == policy["creator_sha256"])
    check(list(issuer.node.handler.native.gpu_spec.devices) == policy["device_uuids"])
    _registered(bound.source.remote, bound.source.box.registered)
    bound.source.current()
