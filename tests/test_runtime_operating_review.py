"""Real API/auth/new TMP PG + signed original S1; native/GPU positives are TEST.

Retention is not settlement acceptance. No actual cluster, GPU or backing proof.
"""

# ruff: noqa: F811

import hashlib
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import replace
from datetime import timedelta
from uuid import uuid4

import psycopg
import pytest
import test_runtime_gpu_operational_fact as native
from gpu_platform.adapters.postgres.credit_management import CreditManagement
from gpu_platform.adapters.postgres.runtime_operating_review import retain
from gpu_platform.application.user_workloads import UserWorkloadService as Service
from gpu_platform.domain.models import Problem
from gpu_platform_agent.authority_relay import AuthorityRemote
from gpu_platform_agent.runtime_gpu_operational_fact import OriginalGPUOperationalReleaseFactIssuer
from gpu_platform_agent.runtime_permission_reader import RuntimePermissionRemote, reference
from gpu_platform_evidence import canonical, digest, generate
from gpu_platform_evidence import runtime_dispatch as dispatch
from gpu_platform_evidence import runtime_gpu_operating_policy as selection
from gpu_platform_evidence import runtime_operating_review as contract
from gpu_platform_evidence.allocation_authority import signed as allocation_signed
from gpu_platform_evidence.node_observation import ZERO, public_key
from gpu_platform_evidence.operational_release import BASIS
from gpu_platform_evidence.release_authority import signed as release_signed
from test_allocation_authority_provider import source_registration
from test_quota_accounting import query
from test_runtime_allocation_head_api import APITransport
from test_runtime_permission_api import target as api_target
from test_user_serving_metering import metered_user  # noqa: F401


def post(h, value, token=None):
    return h.client.post(
        contract.PATH, json=value, headers={"Authorization": "Bearer " + (token or h.operator)}
    )


def sources(h, group, allocation, release):
    with h.db.uow() as u:
        actor = Service.actor(u, h.operator)
        for kind, registered in (("allocation", allocation), ("release", release)):
            getattr(u, kind + "_authority").register(
                registered,
                hashlib.sha256(uuid4().bytes).hexdigest(),
                0,
                actor=actor,
                project_id=group["project_id"],
            )
        u.commit()


def pin_bundle(scope, key, policy):
    body = dict(
        sequence=1,
        previous_hash=ZERO,
        scope_hash=digest(scope),
        observed_ns=1,
        kind=selection.KIND,
        operation_id=selection.record_id(scope, policy),
        payload=policy,
        payload_sha256=digest(policy),
        accounting_eligible=False,
        release_verified=False,
        execution_enabled=False,
    )
    return dispatch.envelope(scope, key, [dispatch.signed(key, dispatch.JOURNAL, body)])


@pytest.fixture
def api_pin(h, metered_user):
    target = replace(api_target.__wrapped__(metered_user), allocation_binding_profile="intent-v2")
    ref = reference(target, "c" * 64)
    key, a = source_registration(target.scope.node_uid, target.boot_id)
    a["registration"]["scope"]["cluster_uid"] = target.scope.cluster_uid
    release_key, pub = generate()
    r = deepcopy(a)
    r["registration"].update(
        source_id=str(uuid4()),
        epoch=str(uuid4()),
        public_key=pub,
        principal="TEST operating source",
        capabilities=["operational_release"],
        profile="operational-release-v1",
    )
    sources(h, metered_user["group"], a, r)
    key_journal, _ = generate()
    scope = dict(
        profile=dispatch.PROFILE,
        **{
            k: ref[k]
            for k in ("target_sha256", "custody_sha256", "cluster_uid", "node_uid", "boot_id")
        },
    )
    policy = dict(
        profile=selection.PROFILE,
        basis=BASIS,
        target_sha256=target.sha256,
        intent_sha256=target.allocation_sha256,
        creator_sha256="d" * 64,
        device_uuids=a["registration"]["devices"],
        allocation_source=a,
        release_source=r,
        release_session_id=str(uuid4()),
        release_source_policy_sha256="e" * 64,
    )
    value = dict(
        profile=contract.PROFILE,
        nonce=str(uuid4()),
        reference=ref,
        mode="pin",
        phase="NewAdmission",
        journal=pin_bundle(scope, key_journal, policy),
    )
    contract.replay(value)
    return value, a, r, key, release_key


def accounts(h):
    return {
        table: query(h, "SELECT * FROM control." + table + " ORDER BY 1")
        for table in (
            "ledger",
            "usage_intervals",
            "credit_holds",
            "reservations",
            "serving_settlement_decisions",
            "serving_invocation_slots",
        )
    }


def test_API_prospective_pin_race_restart_nonce_and_no_accounting(h, api_pin):
    value = api_pin[0]
    before = accounts(h)
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda _: post(h, value), range(8)))
    assert all(r.status_code == 200 for r in results), [r.text for r in results]
    contract.response(results[0].json(), value)
    assert not results[0].json()["settlement_authorized"]
    rows = query(h, "SELECT * FROM control.runtime_operating_pins")
    assert len(rows) == 1 and bytes(rows[0]["body"]) == canonical(
        {k: value[k] for k in ("reference", "journal")}
    )
    assert len(query(h, "SELECT * FROM control.audit WHERE action='runtime-operating.pin'")) == 1
    # New service/transport/request after lost response: original bytes only.
    remote = RuntimePermissionRemote(
        AuthorityRemote(
            "allocation", "http://127.0.0.1", h.operator, opener=APITransport(h.client)
        ),
        clock=lambda: query(h, "SELECT created_at FROM control.runtime_operating_pins")[0][
            "created_at"
        ],
    )
    reads = []
    result = remote.retain_operating(
        value["reference"],
        value["journal"],
        "pin",
        phase="NewAdmission",
        current=lambda: reads.append(True),
    )
    assert result["journal_sha256"] == digest(value["journal"]) and len(reads) == 2
    assert query(h, "SELECT * FROM control.runtime_operating_pins") == rows
    assert accounts(h) == before


@pytest.mark.parametrize("token", ["user", "member", "source", "invalid"])
def test_API_pin_needs_current_operator_not_source_bearer(h, api_pin, token):
    credential = {
        "user": h.token,
        "member": h.bob,
        "source": "TEST-ingest",
        "invalid": "TEST-invalid",
    }[token]
    assert post(h, api_pin[0], credential).status_code in {401, 403}
    assert not query(h, "SELECT * FROM control.runtime_operating_pins")


@pytest.mark.parametrize("mutation", ["signature", "scope", "late", "physical", "fields", "owned"])
def test_API_pin_rejects_forged_late_or_implicit_contract(h, api_pin, mutation):
    value = deepcopy(api_pin[0])
    if mutation == "signature":
        value["journal"]["records"][0]["signature"] = "0" * 128
    elif mutation == "scope":
        value["reference"]["custody_sha256"] = "f" * 64
    elif mutation == "late":
        # A post-effect transcript is not a prospective prefix.
        value["journal"]["records"] += deepcopy(value["journal"]["records"])
    elif mutation == "physical":
        value["journal"]["records"][0]["body"]["payload"]["basis"] = "physical-release-v1"
    elif mutation == "fields":
        value["settlement_authorized"] = True
    else:
        value["phase"] = "Owned"
    before = accounts(h)
    assert post(h, value).status_code in {409, 422}
    assert not query(h, "SELECT * FROM control.runtime_operating_pins")
    assert accounts(h) == before


def test_API_pin_conflict_immutable_and_revoked_replay(h, api_pin):
    value, _, r, *_ = api_pin
    assert post(h, value).status_code == 200
    changed = deepcopy(value)
    key, _ = generate()
    policy = changed["journal"]["records"][0]["body"]["payload"]
    changed["journal"] = pin_bundle(changed["journal"]["scope"], key, policy)
    assert post(h, changed).status_code == 409
    with psycopg.connect(h.dsn) as c, pytest.raises(psycopg.errors.RaiseException):
        c.execute("DELETE FROM control.runtime_operating_pins")
    with h.db.uow() as u:
        u.release_authority.revoke(
            r["registration"]["source_id"],
            1,
            actor=Service.actor(u, h.operator),
            project_id=metered_project(h),
        )
        u.commit()
    assert post(h, value).status_code == 409


def metered_project(h):
    from uuid import UUID

    return UUID(h.project)


# Original producer fixtures: actual local signing/locks/pidfds and TEST native
# ports. Repository current checks are real SQL/signature/head checks. The real
# API/current-user admission policy is exercised separately above.
elf = native.elf
native_setup = native.native_setup
native_os = native.native_os
head = native.head
handler_setup = native.handler_setup
gpu_setup = native.gpu_setup
image_native = native.image_native
inputs = native.inputs
prepared = native.prepared
setup = native.setup
operating = native.operating


@pytest.fixture
def target(tmp_path, metered_user):
    old = native.fixtures.target.__wrapped__(tmp_path)
    return replace(
        old,
        group_id=str(metered_user["group"]["id"]),
        binding=old.binding.model_copy(update={"attempt_id": metered_user["group"]["attempt_id"]}),
    )


def repository(h, group, value):
    with h.db.uow() as u:
        actor = Service.actor(u, h.operator)
        current = u.serving_groups.get(actor.tenant_id, group["deployment_id"], lock=True)
        state = retain(u, actor, current, value)
        u.commit()
        return state


@pytest.fixture
def selected_source(setup, tmp_path, monkeypatch, h, metered_user, request):
    gen = native.fixtures.selected_source.__wrapped__(setup, tmp_path, monkeypatch)
    selected = next(gen)
    issuer = setup[2]
    sources(h, metered_user["group"], issuer.reader.box.registered, selected[0].box.registered)
    original = issuer.select_operational_release

    def select(source, *, session_id):
        result = original(source, session_id=session_id)
        monkeypatch.setattr(CreditManagement, "now", lambda _: issuer.node.handler.clock())
        journal = issuer.authority.journal.bundle()
        value = dict(
            profile=contract.PROFILE,
            nonce=str(uuid4()),
            reference=reference(issuer.target, issuer.node.custody_sha256),
            mode="pin",
            phase="NewAdmission",
            journal=journal,
        )
        # Callback is before the operating fixture invokes allocate/device-allow.
        assert "gpu_allocation_attempt" not in issuer.authority.journal.state()
        if request.node.name != "test_original_return_without_prior_central_pin_rejected":
            repository(h, metered_user["group"], value)
        return result

    monkeypatch.setattr(issuer, "select_operational_release", select)
    try:
        yield selected
    finally:
        with pytest.raises(StopIteration):
            next(gen)


def finished(h, metered_user, operating):
    o = operating
    o.issuer.close_operational_allocation()
    producer = OriginalGPUOperationalReleaseFactIssuer(
        o.node, o.source, session_id=o.session, bootstrap_sha256=o.bootstrap_sha256
    )
    producer.observe()
    state = o.node.handler.authority.journal.state()
    with h.db.uow() as u:
        for kind, box, rows, signer in (
            (
                "allocation",
                o.issuer.reader.box,
                [r["snapshot"] for r in state["allocation_snapshots"]],
                allocation_signed,
            ),
            (
                "release",
                o.source.box,
                [r["fact"] for r in state["gpu_operational_facts"]],
                release_signed,
            ),
        ):
            repo = getattr(u, kind + "_authority")
            registered = box.registered
            row = u.conn.execute(
                f"SELECT * FROM control.{kind}_authority_sources WHERE id=%s",
                (registered["registration"]["source_id"],),
            ).fetchone()
            for raw in rows:
                assert (
                    repo.append(row, signer(box.private_key, registered, raw))["decision"]
                    == "Accepted"
                )
        u.commit()
    value = dict(
        profile=contract.PROFILE,
        nonce=str(uuid4()),
        reference=reference(o.issuer.target, o.node.custody_sha256),
        mode="return",
        phase="Owned",
        journal=o.node.handler.authority.journal.bundle(),
    )
    return value, producer


def test_original_return_raw_prefix_receipts_current_heads_and_race(h, metered_user, operating):
    value, _ = finished(h, metered_user, operating)
    before = accounts(h)
    with ThreadPoolExecutor(max_workers=4) as pool:
        states = list(pool.map(lambda _: repository(h, metered_user["group"], value), range(8)))
    assert all(s == states[0] for s in states)
    assert len(query(h, "SELECT * FROM control.runtime_operating_returns")) == 1
    assert len(query(h, "SELECT * FROM control.audit WHERE action='runtime-operating.return'")) == 1
    assert accounts(h) == before
    assert operating.setup[3].gpu_claims
    assert (
        states[0]["gpu_operational_facts"][-1]["fact"]["evidence"]["physical_backing_verified"]
        is False
    )
    with psycopg.connect(h.dsn) as c, pytest.raises(psycopg.errors.RaiseException):
        c.execute("UPDATE control.runtime_operating_returns SET fact_hash=%s", ("a" * 64,))


def test_current_review_replays_original_retained_rank_before_requiring_both(
    h, metered_user, operating, monkeypatch
):
    from gpu_platform.adapters.postgres import runtime_operating_review as repository_module

    value, _ = finished(h, metered_user, operating)
    repository(h, metered_user["group"], value)
    before = accounts(h)
    original, checked = repository_module._current, []

    def current(*args):
        original(*args)
        checked.append(args[2]["reference"]["rank"])

    monkeypatch.setattr(repository_module, "_current", current)
    with h.db.uow() as u, pytest.raises(Problem, match="OperatingOriginalHistoryRequired"):
        repository_module.current(u.conn, metered_user["group"])
    assert checked == [0]  # Signed pin/prefix/Close/raw/head accepted for original rank 0.
    assert accounts(h) == before and operating.setup[3].gpu_claims


def test_original_return_without_prior_central_pin_rejected(h, metered_user, operating):
    value, _ = finished(h, metered_user, operating)
    assert not query(h, "SELECT * FROM control.runtime_operating_pins")
    before = accounts(h)
    with pytest.raises(Problem, match="OperatingProspectivePinRequired"):
        repository(h, metered_user["group"], value)
    assert not query(h, "SELECT * FROM control.runtime_operating_returns")
    assert accounts(h) == before


def test_lost_central_pin_response_blocks_grant_until_same_prefix_ack(
    setup, selected_source, monkeypatch
):
    from gpu_platform_agent.runtime_gpu_allocation import GPUAllocationError

    _, node, issuer, owner, _, effects, *_ = setup
    source, session, *_ = selected_source
    remote = node.handler.authority.current_reader.remote
    original = remote.retain_operating

    def lost(*args, **kwargs):
        original(*args, **kwargs)
        raise RuntimeError("TEST pin committed; response lost")

    monkeypatch.setattr(remote, "retain_operating", lost)
    with pytest.raises(GPUAllocationError):
        issuer.select_operational_release(source, session_id=session)
    state = node.handler.authority.journal.state()
    assert "gpu_operating_policy" in state and "gpu_allocation_attempt" not in state
    assert issuer.operating_policy is None and not effects and not owner.gpu_claims
    # Check the gate without consuming an allocator preparation on a rejected
    # explicit allocate(). The existing sticky rejected-preparation rule stays.
    with pytest.raises(ValueError):
        issuer._operating_current()
    assert not effects and not owner.gpu_claims
    monkeypatch.setattr(remote, "retain_operating", original)
    issuer.select_operational_release(source, session_id=session)
    issuer.allocate()
    assert len(effects) == 2 and owner.gpu_claims


@pytest.mark.parametrize(
    "case", ["no-pin", "changed-prefix", "fork", "wrong-receipt", "revoked", "gap"]
)
def test_return_missing_original_or_currentness_never_releases(h, metered_user, operating, case):
    value, _ = finished(h, metered_user, operating)
    before = accounts(h)
    if case == "no-pin":
        value["reference"]["rank"] = 1
    elif case == "changed-prefix":
        value["journal"]["journal_key"] = public_key(generate()[0])
    elif case == "fork":
        bodies = [deepcopy(r["body"]) for r in value["journal"]["records"]]
        bodies[0]["observed_ns"] += 1
        value["journal"] = native.fixtures.rechain(
            value["journal"], operating.node.handler.authority.journal.key, bodies
        )
        contract.replay(value)  # Valid signatures still cannot replace ORIGINAL prefix.
    elif case == "wrong-receipt":
        fact = next(
            r
            for r in value["journal"]["records"]
            if r["body"]["kind"] == "GPUOperationalReleaseFact"
        )
        fact["body"]["payload"]["receipts"]["runtime_end"]["anchor_exit"]["exited"] = False
    else:
        with h.db.uow() as u:
            r = operating.source.box.registered["registration"]
            if case == "revoked":
                u.release_authority.revoke(
                    r["source_id"],
                    1,
                    actor=Service.actor(u, h.operator),
                    project_id=metered_project(h),
                )
            else:
                raw = deepcopy(
                    operating.node.handler.authority.journal.state()["gpu_operational_facts"][-1][
                        "fact"
                    ]
                )
                raw.update(sequence=raw["sequence"] + 2, previous_hash="f" * 64)
                row = u.conn.execute(
                    "SELECT * FROM control.release_authority_sources WHERE id=%s", (r["source_id"],)
                ).fetchone()
                assert (
                    u.release_authority.append(
                        row,
                        release_signed(
                            operating.source.box.private_key, operating.source.box.registered, raw
                        ),
                    )["decision"]
                    == "Gap"
                )
            u.commit()
    with pytest.raises((ValueError, Problem)):
        repository(h, metered_user["group"], value)
    assert not query(h, "SELECT * FROM control.runtime_operating_returns")
    assert accounts(h) == before and operating.setup[3].gpu_claims


def test_new_current_head_extends_retained_history_without_overwrite(h, metered_user, operating):
    value, producer = finished(h, metered_user, operating)
    repository(h, metered_user["group"], value)
    previous = query(h, "SELECT * FROM control.runtime_operating_returns")[0]
    before = accounts(h)
    operating.setup[0][5][0] += timedelta(microseconds=1)
    producer.observe()
    raw = operating.node.handler.authority.journal.state()["gpu_operational_facts"][-1]["fact"]
    registered = operating.source.box.registered
    with h.db.uow() as u:
        source = u.conn.execute(
            "SELECT * FROM control.release_authority_sources WHERE id=%s",
            (registered["registration"]["source_id"],),
        ).fetchone()
        assert (
            u.release_authority.append(
                source, release_signed(operating.source.box.private_key, registered, raw)
            )["decision"]
            == "Accepted"
        )
        u.commit()
    with pytest.raises(Problem, match="OperatingReturnNotCurrent"):
        repository(h, metered_user["group"], value)
    value["journal"] = operating.node.handler.authority.journal.bundle()
    repository(h, metered_user["group"], value)
    rows = query(h, "SELECT * FROM control.runtime_operating_returns ORDER BY journal_sequence")
    assert len(rows) == 2 and rows[0] == previous
    assert (
        rows[1]["fact_hash"] == digest(raw)
        and rows[1]["journal_sequence"] > rows[0]["journal_sequence"]
    )
    assert accounts(h) == before and operating.setup[3].gpu_claims
