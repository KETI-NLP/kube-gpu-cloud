"""v2 local models: explicit generations and evidence composition, no cluster access."""

from dataclasses import FrozenInstanceError, replace
from uuid import uuid4

import pytest
from gpu_platform_evidence import allocation_lifecycle as c


def uid():
    return str(uuid4())


@pytest.fixture
def model():
    scope = c.NodeScope(uid(), uid(), uid())
    identity = c.AllocationIdentity(
        uid(), 0, uid(), uid(), 0, uid(), "worker", "GPU-" + uid(), scope
    )
    sources = tuple(
        c.SourceRegistration(
            uid(),
            uid(),
            1,
            "fixture-" + name + "-v2",
            str(index) * 64,
            str(index + 4) * 64,
            name,
            scope,
            "a" * 64,
            (identity.device_uuid,),
            c.PROFILE_CAPS["fixture-" + name + "-v2"],
        )
        for index, name in enumerate(("authority", "observer", "fence", "witness"), 1)
    )
    return identity, sources


def prepared(model):
    identity, sources = model
    state = c.Lifecycle(identity)
    state = c.authority_transition(state, "Dispatch", sources[0], 1, "a" * 64)
    return c.authority_transition(state, "Prepared", sources[0], 2, "b" * 64)


def binding(state, generation=0):
    return c.RuntimeBinding(
        state.identity.fingerprint,
        "containerd://" + "e" * 64,
        "containerd://" + str(generation + 1) * 64,
        generation,
        "nvidia",
        state.identity.scope,
        "f" * 64,
    )


def observed(state, observer, record, kinds=("Create", "Start", "PostStart", "Stop")):
    for sequence, kind in enumerate(kinds, 1):
        state = c.observe_runtime(state, record.container_id, kind, observer, sequence, "a" * 64)
    return state


def released(model, generations=1):
    _, sources = model
    state = prepared(model)
    for generation in range(generations):
        record = binding(state, generation)
        state = c.bind_runtime(state, record)
        state = observed(state, sources[1], record)
    state = c.authority_transition(state, "Release", sources[0], 3, "c" * 64)
    return c.authority_transition(state, "Released", sources[0], 4, "d" * 64)


def proof(state, sources):
    return c.ReleaseEvidence(
        state.identity.fingerprint,
        *(s.fingerprint for s in sources),
        state.authority_event_hash,
        c.runtime_head(state),
        tuple(r.binding.container_id for r in state.runtimes),
        "e" * 64,
        True,
        True,
        True,
        True,
        True,
    )


def test_prepare_before_container_and_generation_preserves_identity(model):
    state = prepared(model)
    assert state.allocation == "PreparedByAuthority" and state.runtimes == ()
    original = state.identity
    record = binding(state)
    state = c.bind_runtime(state, record)
    assert state.identity is original
    assert state.runtimes[0].state == "AbsentUnproven"
    assert c.bind_runtime(state, record) == state
    with pytest.raises(FrozenInstanceError):
        record.generation = 2


def test_start_is_not_running_and_stop_not_release(model):
    state = prepared(model)
    record = binding(state)
    state = c.bind_runtime(state, record)
    state = observed(state, model[1][1], record, ("Create", "Start"))
    assert state.runtimes[0].state == "StartRequested"
    state = c.observe_runtime(state, record.container_id, "Stop", model[1][1], 3, "b" * 64)
    assert state.runtimes[0].state == "StoppedObserved"
    assert state.allocation == "PreparedByAuthority" and state.release == "Pending"
    assert (
        not state.execution_enabled and not state.accounting_eligible and not state.release_verified
    )


def test_container_creation_failure_retains_unknown_release(model):
    state = released(model, 0)
    assessed = c.assess_release(state, proof(state, model[1]), *model[1])
    assert assessed.release == "Unknown"
    assert "RuntimeCoverageIncomplete" in assessed.assessment_issues


def test_complete_fixture_composition_two_generations_does_not_enable_product(model):
    state = released(model, 2)
    state = c.assess_release(state, proof(state, model[1]), *model[1])
    assert state.release == "Verified"
    assert (
        not state.execution_enabled and not state.release_verified and not state.accounting_eligible
    )
    assert len(state.runtimes) == 2 and not state.issues


@pytest.mark.parametrize(
    "field", ["fresh", "fence_applied", "deadline_verified", "processes_absent", "witness_accepted"]
)
def test_missing_independent_fact_denies_release(model, field):
    state = released(model)
    evidence = replace(proof(state, model[1]), **{field: False})
    result = c.assess_release(state, evidence, *model[1])
    assert result.release == "Unknown" and "Unproven:" + field in result.assessment_issues


@pytest.mark.parametrize("index", range(4))
@pytest.mark.parametrize("change", ["revision", "epoch", "revoked", "boot"])
def test_current_registration_change_rejects_old_proof(model, index, change):
    state = released(model)
    evidence = proof(state, model[1])
    sources = list(model[1])
    changes = {
        "revision": {"revision": 2},
        "epoch": {"epoch": uid()},
        "revoked": {"revoked": True},
        "boot": {"scope": replace(state.identity.scope, boot_id=uid())},
    }
    sources[index] = replace(sources[index], **changes[change])
    result = c.assess_release(state, evidence, *sources)
    assert result.release == "Unknown"
    assert "RegistrationChanged" in result.assessment_issues


@pytest.mark.parametrize("attribute", ["source_id", "principal", "public_key"])
def test_independent_identity_cannot_be_same_under_new_source_name(model, attribute):
    sources = list(model[1])
    sources[3] = replace(sources[3], **{attribute: getattr(sources[0], attribute)})
    state = released(model)
    result = c.assess_release(state, proof(state, sources), *sources)
    assert "IndependentIdentityMissing" in result.assessment_issues


def test_omitted_generation_and_stale_runtime_head_rejected(model):
    state = released(model, 2)
    evidence = replace(proof(state, model[1]), bindings=(state.runtimes[-1].binding.container_id,))
    result = c.assess_release(state, evidence, *model[1])
    assert "RuntimeCoverageIncomplete" in result.assessment_issues
    evidence = replace(proof(state, model[1]), runtime_head_hash="0" * 64)
    assert "EvidenceHeadChanged" in c.assess_release(state, evidence, *model[1]).assessment_issues


@pytest.mark.parametrize(
    "kind,sequence,origin",
    [("PostStart", 1, "callback"), ("Create", 2, "callback"), ("Create", 1, "reconcile")],
)
def test_gap_and_reconcile_never_invent_runtime_history(model, kind, sequence, origin):
    state = prepared(model)
    record = binding(state)
    state = c.bind_runtime(state, record)
    state = c.observe_runtime(
        state, record.container_id, kind, model[1][1], sequence, "b" * 64, origin=origin
    )
    assert state.allocation == "Quarantined" and state.runtimes[0].state == "Gap"


def test_exact_runtime_duplicate_is_idempotent_conflicting_duplicate_quarantines(model):
    state = prepared(model)
    record = binding(state)
    state = c.bind_runtime(state, record)
    state = c.observe_runtime(state, record.container_id, "Create", model[1][1], 1, "a" * 64)
    assert (
        c.observe_runtime(state, record.container_id, "Create", model[1][1], 1, "a" * 64) == state
    )
    assert (
        c.observe_runtime(state, record.container_id, "Create", model[1][1], 1, "b" * 64).allocation
        == "Quarantined"
    )


def test_running_or_unresolved_previous_generation_blocks_new_binding(model):
    state = prepared(model)
    first = binding(state)
    state = c.bind_runtime(state, first)
    state = observed(state, model[1][1], first, ("Create", "Start", "PostStart"))
    result = c.bind_runtime(state, binding(state, 1))
    assert len(result.runtimes) == 2 and result.allocation == "Quarantined"
    assert "PreviousGenerationUnresolved" in result.issues


@pytest.mark.parametrize("change", ["container", "generation", "scope", "allocation"])
def test_binding_identity_is_immutable(model, change):
    state = prepared(model)
    first = binding(state)
    state = c.bind_runtime(state, first)
    second = binding(state, 1)
    changes = {
        "container": {"container_id": first.container_id},
        "generation": {"generation": 0},
        "scope": {"scope": replace(first.scope, boot_id=uid())},
        "allocation": {"allocation_hash": "0" * 64},
    }
    result = c.bind_runtime(state, replace(second, **changes[change]))
    assert result.allocation == "Quarantined"


def test_device_competition_including_old_boot_retains_hold(model):
    state = released(model)
    challenger = replace(state.identity, allocation_id=uid())
    for identity in (
        challenger,
        replace(challenger, scope=replace(challenger.scope, boot_id=uid())),
    ):
        with pytest.raises(ValueError, match="DeviceBusyOrUnknown"):
            c.admit_identity(identity, (state,))
    fixture_verified = c.assess_release(state, proof(state, model[1]), *model[1])
    c.admit_identity(challenger, (fixture_verified,))
    assert not fixture_verified.release_verified


def test_claim_requires_one_exact_pod_and_reuse_is_not_implicit(model):
    identity, _ = model
    with pytest.raises(ValueError, match="SharedClaim"):
        c.ClaimBinding("ns", "claim", uid(), "a" * 64, (identity.pod_uid, uid()))
    claim = c.ClaimBinding("ns", "claim", uid(), "a" * 64, (identity.pod_uid,))
    old = replace(identity, claim=claim)
    with pytest.raises(ValueError, match="ClaimPodMismatch"):
        replace(old, pod_uid=uid())
    with pytest.raises(ValueError, match="ClaimReuse"):
        c.admit_identity(replace(old, generation=1), (c.Lifecycle(old),))


@pytest.mark.parametrize("profile", ["fixture-observer-v2", "nri-observation-v2"])
def test_observer_cannot_claim_authority_or_billing(model, profile):
    observer = replace(model[1][1], profile=profile)
    for capability in (
        c.Capability.ALLOCATE,
        c.Capability.PUBLISH,
        c.Capability.RELEASE,
        c.Capability.DEADLINE,
    ):
        with pytest.raises(ValueError, match="CapabilityEscalation"):
            replace(observer, capabilities=frozenset({capability}))
    with pytest.raises(ValueError, match="CapabilityDenied"):
        c.authority_transition(c.Lifecycle(model[0]), "Dispatch", observer, 1, "a" * 64)


def test_authority_sequence_and_epoch_conflicts(model):
    state = prepared(model)
    assert c.authority_transition(state, "Prepared", model[1][0], 2, "b" * 64) == state
    assert (
        c.authority_transition(state, "Prepared", model[1][0], 2, "c" * 64).allocation
        == "Quarantined"
    )
    assert (
        c.authority_transition(
            state, "Release", replace(model[1][0], epoch=uid()), 3, "c" * 64
        ).allocation
        == "Quarantined"
    )


@pytest.mark.parametrize(
    "field,value",
    [
        ("rank", True),
        ("generation", -1),
        ("resource_name", "nvidia.com/mig-1g"),
        ("device_uuid", "MIG-invalid"),
    ],
)
def test_invalid_allocation_is_rejected(model, field, value):
    with pytest.raises(ValueError):
        replace(model[0], **{field: value})


def test_fresh_evidence_can_resolve_a_previous_unknown_assessment(model):
    state = released(model)
    good = proof(state, model[1])
    unknown = c.assess_release(state, replace(good, fresh=False), *model[1])
    assert unknown.release == "Unknown" and unknown.assessment_issues
    recovered = c.assess_release(unknown, good, *model[1])
    assert recovered.release == "Verified" and not recovered.assessment_issues
    assert not recovered.release_verified


def test_fresh_proof_cannot_clear_a_structural_quarantine(model):
    state = released(model).quarantine("UnobservedRuntime")
    result = c.assess_release(state, proof(state, model[1]), *model[1])
    assert result.release == "Unknown" and result.issues == ("UnobservedRuntime",)
    assert "UnobservedRuntime" in result.assessment_issues


def test_different_authority_binding_is_not_an_independent_witness(model):
    state = released(model)
    sources = list(model[1])
    sources[3] = replace(sources[3], authority_binding="f" * 64)
    result = c.assess_release(state, proof(state, sources), *sources)
    assert "AuthorityBindingMismatch" in result.assessment_issues


def test_new_observation_invalidates_previous_release_assessment(model):
    state = released(model)
    old_proof = proof(state, model[1])
    verified = c.assess_release(state, old_proof, *model[1])
    assert verified.release == "Verified"
    changed = c.observe_runtime(
        verified, state.runtimes[0].binding.container_id, "Remove", model[1][1], 5, "c" * 64
    )
    assert changed.release == "Pending"
    with pytest.raises(ValueError, match="DeviceBusyOrUnknown"):
        c.admit_identity(replace(state.identity, allocation_id=uid()), (changed,))
    assert c.assess_release(changed, old_proof, *model[1]).release == "Unknown"
    assert c.assess_release(changed, proof(changed, model[1]), *model[1]).release == "Verified"
