"""Real local locks/journal/source recovery; GPU/root/current remote are TEST.

No actual allocation/return, pilot acceptance or central settlement is claimed.
"""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import replace
from uuid import uuid4

import pytest
import test_runtime_gpu_allocation as fixtures
from gpu_platform_agent.release_outbox import ReleaseOutbox
from gpu_platform_agent.runtime_device_install import DeviceInstallError
from gpu_platform_agent.runtime_gpu_allocation import (
    GPUAllocationError,
    OriginalGPUAllocationIssuer,
)
from gpu_platform_agent.runtime_release_source import RuntimeReleaseSource
from gpu_platform_evidence import canonical, digest, generate
from gpu_platform_evidence import runtime_dispatch as dispatch
from gpu_platform_evidence import runtime_gpu_operating_policy as contract
from gpu_platform_evidence.node_observation import public_key
from gpu_platform_evidence.operational_release import BASIS, CAPABILITY, PROFILE
from test_runtime_allocation_source import record
from test_runtime_allocation_source_install import current as registered_response

target = fixtures.target
elf = fixtures.elf
native_setup = fixtures.native_setup
native_os = fixtures.native_os
head = fixtures.head
handler_setup = fixtures.handler_setup
gpu_setup = fixtures.gpu_setup
image_native = fixtures.image_native
inputs = fixtures.inputs
prepared = fixtures.prepared
setup = fixtures.setup


@pytest.fixture
def selected_source(setup, tmp_path, monkeypatch):
    registered = deepcopy(setup[0][2].registered)
    key, pub = generate()
    registered["registration"].update(
        source_id=str(uuid4()),
        epoch=str(uuid4()),
        public_key=pub,
        principal="TEST-operating-" + uuid4().hex,
        capabilities=[CAPABILITY],
        profile=PROFILE,
    )
    box = ReleaseOutbox(tmp_path / "operating-source", registered, key, threadsafe=True)
    box.close()
    private = tmp_path / "operating-private"
    private.mkdir(mode=0o700)
    declaration = record(tmp_path / "operating-source", registered, key, str(uuid4()), private)
    declaration["profile"] = "gpu-platform-runtime-release-source/v1"
    del declaration["session_id"], declaration["max_age_us"]
    source = RuntimeReleaseSource(declaration, threadsafe=True)
    responses = [registered_response(registered)]
    reads = []

    def response():
        reads.append(True)
        return deepcopy(responses[0])

    monkeypatch.setattr(source.remote, "get_registration", response)
    try:
        yield source, str(uuid4()), responses, reads, declaration, response
    finally:
        source.close()


def select(setup, selected_source):
    source, session, *_ = selected_source
    return setup[2].select_operational_release(source, session_id=session)


def rechain(bundle, key, bodies):
    result, previous = deepcopy(bundle), "0" * 64
    rows = []
    for seq, body in enumerate(bodies, 1):
        body.update(sequence=seq, previous_hash=previous, payload_sha256=digest(body["payload"]))
        row = dispatch.signed(key, dispatch.JOURNAL, body)
        rows.append(row)
        previous = digest(row)
    result["records"] = rows
    return result


def test_prospective_selection_grant_original_claim_and_no_release(setup, selected_source):
    prepared, node, issuer, owner, _, calls, *_ = setup
    before = node.handler.authority.journal.state()
    policy_hash = select(setup, selected_source)
    state = node.handler.authority.journal.state()
    policy = state[contract.STATE]
    assert digest(policy) == policy_hash and policy["basis"] == BASIS
    assert policy["release_source"]["registration"]["capabilities"] == [CAPABILITY]
    assert not owner.gpu_claims and not calls
    assert state["operations"] == before["operations"]
    assert not any(
        state[k] for k in ("accounting_eligible", "release_verified", "execution_enabled")
    )
    issuer.allocate()
    kinds = [r["body"]["kind"] for r in node.handler.authority.journal.bundle()["records"]]
    assert (
        kinds.index(contract.KIND)
        < kinds.index("GPUAllocationAttempt")
        < kinds.index("GPUAllocationOpen")
    )
    assert len(calls) == 2 and owner.gpu_claims
    assert prepared[2].status()["retained"] == 1
    assert selected_source[0].box.status()["retained"] == 0
    assert "gpu_claim_release_intent" not in node.handler.authority.journal.state()
    assert "gpu_physical_facts" not in node.handler.authority.journal.state()
    assert issuer.allocate()["retained"] == 1 and len(calls) == 2


def test_32_competitors_one_immutable_policy(setup, selected_source):
    with ThreadPoolExecutor(max_workers=8) as pool:
        hashes = list(pool.map(lambda _: select(setup, selected_source), range(32)))
    assert len(set(hashes)) == 1
    rows = setup[1].handler.authority.journal.bundle()["records"]
    assert sum(r["body"]["kind"] == contract.KIND for r in rows) == 1
    assert setup[5] == [] and setup[3].gpu_claims == {}


def test_policy_without_original_issuer_cannot_use_legacy_device_installer(setup, selected_source):
    select(setup, selected_source)
    setup[1].handler.authority.gpu_allocation_issuer = None
    with pytest.raises(DeviceInstallError):
        setup[2].device.install()
    assert setup[5] == [] and setup[3].gpu_claims == {}
    assert "device-allow" not in setup[1].handler.authority.journal.state()["operations"]


@pytest.mark.parametrize("operation", ["device-allow", "create", "start"])
def test_selected_replay_requires_original_attempt_and_open(setup, selected_source, operation):
    select(setup, selected_source)
    if operation != "device-allow":
        setup[2].allocate()
    journal = setup[1].handler.authority.journal
    bodies = [deepcopy(r["body"]) for r in journal.bundle()["records"]]
    if operation != "device-allow":
        end = next(i for i, b in enumerate(bodies) if b["kind"] == "GPUAllocationOpen")
        bodies = bodies[:end]
    payload = {"operation": operation, "target_sha256": setup[2].target.sha256}
    if operation == "device-allow":
        # Even a well-formed device policy dispatch cannot skip Attempt.
        payload.update(
            plan_sha256=setup[2].device.plan_sha256,
            policy_sha256=setup[2].device.policy_sha256,
            cgroup={"device": 1, "inode": 2, "owner": 0, "mode": 0o40755},
        )
    bodies.append(
        bodies[-1]
        | {
            "kind": "Dispatch",
            "payload": payload,
            "operation_id": dispatch.operation_id(journal.binding, operation),
        }
    )
    forged = rechain(journal.bundle(), journal.key, bodies)
    with pytest.raises(ValueError):
        dispatch.replay(forged, journal.binding, public_key(journal.key))


@pytest.mark.parametrize("committed", [False, True])
def test_policy_append_loss_no_grant_and_exact_retry(
    setup, selected_source, monkeypatch, committed
):
    journal = setup[1].handler.authority.journal
    append = journal.append

    def lost(kind, *args):
        if kind == contract.KIND:
            if committed:
                append(kind, *args)
            raise OSError("TEST private secret never printed")
        return append(kind, *args)

    monkeypatch.setattr(journal, "append", lost)
    with pytest.raises(GPUAllocationError, match="^RuntimeGPUAllocationRejected$"):
        select(setup, selected_source)
    assert setup[5] == [] and setup[3].gpu_claims == {} and not setup[2].attempted
    monkeypatch.setattr(journal, "append", append)
    select(setup, selected_source)
    setup[2].allocate()
    assert len(setup[5]) == 2


def test_missing_retained_binding_cannot_fall_back_or_revive_consumed_preparation(
    setup, selected_source
):
    select(setup, selected_source)
    setup[2].operating_policy = setup[2]._operating_policy_pin = None
    with pytest.raises(GPUAllocationError):
        setup[2].allocate()
    assert setup[5] == [] and setup[3].gpu_claims == {} and setup[4]._lost
    # Restoring metadata does not erase the earlier failed native preparation.
    select(setup, selected_source)
    with pytest.raises(GPUAllocationError):
        setup[2].allocate()
    assert setup[5] == [] and setup[3].gpu_claims == {} and setup[4]._lost


def test_permission_revoked_during_source_query_prevents_policy_commit(
    setup, selected_source, monkeypatch
):
    source = selected_source[0]
    response = selected_source[-1]

    def revoke():
        setup[0][7][3][0] = replace(setup[0][7][3][0], permission_current=False)
        return response()

    monkeypatch.setattr(source.remote, "get_registration", revoke)
    before = canonical(setup[1].handler.authority.journal.bundle())
    with pytest.raises(GPUAllocationError):
        select(setup, selected_source)
    assert canonical(setup[1].handler.authority.journal.bundle()) == before
    assert setup[3].gpu_claims == {} and setup[5] == []


@pytest.mark.parametrize("damage", ["closed-source", "source-replaced", "policy-mutated"])
def test_original_source_custody_required_before_grant(setup, selected_source, damage):
    select(setup, selected_source)
    source = selected_source[0]
    if damage == "closed-source":
        source.close()
    elif damage == "source-replaced":
        source.remote = object()
    else:
        source._value["transport"]["server"] = "http://localhost:1234"
    with pytest.raises(GPUAllocationError):
        setup[2].allocate()
    assert setup[5] == [] and setup[3].gpu_claims == {}


def test_revocation_after_grant_keeps_claim_no_open_or_repeat(setup, selected_source, monkeypatch):
    select(setup, selected_source)
    kernel = setup[2].device.kernel
    attach = kernel.attach

    def revoked(*args, **kwargs):
        result = attach(*args, **kwargs)
        selected_source[2][0]["current_registration"] = False
        return result

    monkeypatch.setattr(kernel, "attach", revoked)
    with pytest.raises(GPUAllocationError):
        setup[2].allocate()
    assert len(setup[5]) == 2 and setup[3].gpu_claims
    assert "gpu_allocation_open" not in setup[1].handler.authority.journal.state()
    with pytest.raises(GPUAllocationError):
        setup[2].allocate()
    assert len(setup[5]) == 2 and setup[3].gpu_claims


@pytest.mark.parametrize("stage", ["before-selection", "before-grant", "at-attach"])
def test_revoked_remote_registration_prevents_effect(setup, selected_source, monkeypatch, stage):
    source, _, responses, reads, *_ = selected_source
    if stage != "before-selection":
        select(setup, selected_source)
    if stage == "at-attach":
        inspect = setup[2].custody.inspect

        def revoke(*args, **kwargs):
            responses[0]["current_registration"] = False
            return inspect(*args, **kwargs)

        monkeypatch.setattr(setup[2].custody, "inspect", revoke)
    else:
        responses[0]["current_registration"] = False
    with pytest.raises(GPUAllocationError):
        select(setup, selected_source) if stage == "before-selection" else setup[2].allocate()
    assert reads and source.box.status()["retained"] == 0
    assert all(call[0] != "attach" for call in setup[5])


@pytest.mark.parametrize("late", ["open", "attempt"])
def test_legacy_attempt_or_open_cannot_acquire_operating_basis(
    setup, selected_source, monkeypatch, late
):
    issuer, journal = setup[2], setup[1].handler.authority.journal
    if late == "attempt":
        monkeypatch.setattr(
            issuer.device,
            "install",
            lambda **_: (_ for _ in ()).throw(OSError("TEST uncertain grant")),
        )
        with pytest.raises(GPUAllocationError):
            issuer.allocate()
        assert "gpu_allocation_attempt" in journal.state()
    else:
        issuer.allocate()
    raw = canonical(journal.bundle())
    with pytest.raises(GPUAllocationError):
        select(setup, selected_source)
    assert canonical(journal.bundle()) == raw and contract.STATE not in journal.state()


def test_exact_policy_rebind_reopened_source_no_new_grant(setup, selected_source, monkeypatch):
    source, session, _, _, declaration, response = selected_source
    original_hash = select(setup, selected_source)
    setup[2].allocate()
    journal = setup[1].handler.authority.journal
    before = canonical(journal.bundle())
    source.close()
    reopened = RuntimeReleaseSource(declaration)
    monkeypatch.setattr(reopened.remote, "get_registration", response)
    setup[1].handler.authority.gpu_allocation_issuer = None
    resumed = OriginalGPUAllocationIssuer(setup[1], setup[2].custody)
    try:
        assert resumed.select_operational_release(reopened, session_id=session) == original_hash
        assert resumed.allocate()["retained"] == 1
        assert canonical(journal.bundle()) == before and len(setup[5]) == 2
    finally:
        reopened.close()


def test_rebind_different_session_denied_preserves_original(setup, selected_source):
    select(setup, selected_source)
    before = canonical(setup[1].handler.authority.journal.bundle())
    with pytest.raises(GPUAllocationError):
        setup[2].select_operational_release(selected_source[0], session_id=str(uuid4()))
    assert canonical(setup[1].handler.authority.journal.bundle()) == before


@pytest.mark.parametrize(
    "field",
    [
        "basis",
        "target_sha256",
        "intent_sha256",
        "creator_sha256",
        "device_uuids",
        "release_session_id",
        "release_source_policy_sha256",
        "capability",
        "scope",
        "authority",
        "devices",
        "principal",
        "public_key",
        "source_id",
        "extra",
    ],
)
def test_closed_contract_rejects_identity_or_semantic_change(setup, selected_source, field):
    select(setup, selected_source)
    journal = setup[1].handler.authority.journal
    policy = deepcopy(journal.state()[contract.STATE])
    if field == "capability":
        policy["release_source"]["registration"].update(
            capabilities=["physical_release"], profile="physical-release-v1"
        )
    elif field in {"scope", "authority", "devices", "principal", "public_key", "source_id"}:
        r, a = (policy[k]["registration"] for k in ("release_source", "allocation_source"))
        name = "authority_binding" if field == "authority" else field
        r[name] = (
            deepcopy(a[name])
            if field in {"principal", "public_key", "source_id"}
            else (
                str(uuid4())
                if field == "authority"
                else []
                if field == "devices"
                else {**r["scope"], "boot_id": str(uuid4())}
            )
        )
    elif field == "extra":
        policy["settlement_authorized"] = True
    else:
        policy[field] = [] if field == "device_uuids" else "invalid"
    with pytest.raises(ValueError):
        contract.validate(
            policy, journal.binding, public_key(journal.key), journal.state()["operations"]
        )


@pytest.mark.parametrize("damage", ["late", "duplicate", "attempt", "open-source", "physical"])
def test_signed_replay_cannot_reorder_rebind_or_mix_release_semantics(
    setup, selected_source, damage
):
    select(setup, selected_source)
    setup[2].allocate()
    journal = setup[1].handler.authority.journal
    bundle = journal.bundle()
    bodies = [deepcopy(r["body"]) for r in bundle["records"]]
    index = next(i for i, b in enumerate(bodies) if b["kind"] == contract.KIND)
    if damage == "late":
        bodies.append(bodies.pop(index))
    elif damage == "duplicate":
        bodies.insert(index + 1, deepcopy(bodies[index]))
    elif damage == "physical":
        bodies.append(bodies[index] | {"kind": "GPUPhysicalReleaseFact", "payload": {}})
    elif damage == "attempt":
        row = next(b for b in bodies if b["kind"] == "GPUAllocationAttempt")
        row["payload"]["intent_sha256"] = "e" * 64
    else:
        row = next(b for b in bodies if b["kind"] == "GPUAllocationOpen")
        row["payload"]["registered"]["registration"]["epoch"] = str(uuid4())
    forged = rechain(bundle, journal.key, bodies)
    with pytest.raises(ValueError):
        dispatch.replay(forged, journal.binding, public_key(journal.key))


def test_permission_loss_selection_has_no_journal_or_claim_effect(setup, selected_source):
    source_before = canonical(setup[1].handler.authority.journal.bundle())
    setup[0][7][3][0] = replace(setup[0][7][3][0], permission_current=False)
    with pytest.raises(GPUAllocationError):
        select(setup, selected_source)
    assert canonical(setup[1].handler.authority.journal.bundle()) == source_before
    assert setup[3].gpu_claims == {} and setup[5] == []
