"""Immutable source history + actual local API/PG; host/GPU transitions are TEST."""

import copy
import hashlib
from types import SimpleNamespace
from uuid import uuid4

import psycopg
import pytest
from gpu_platform.application.serving_incident_driver import ServingIncidentDriverService
from gpu_platform.domain.incident_source_handover import derive
from gpu_platform.domain.models import Problem
from gpu_platform_contracts.serving_incidents import pending_authority
from gpu_platform_evidence import digest, generate
from test_allocation_authority_provider import source_registration
from test_incident_maintenance import maintenance_case as maintenance_case
from test_incident_maintenance import native, prepare, snapshot
from test_quota_accounting import query
from test_serving_incidents import accounting
from test_serving_incidents import incident_case as incident_case
from test_user_serving_routes import route_case as route_case


def pin(body):
    r = body["registration"]
    return dict(
        source_id=r["source_id"],
        epoch=r["epoch"],
        revision=r["revision"],
        registration_sha256=digest(body),
        revoked=False,
    )


@pytest.fixture
def component():
    cluster, node, boot, after_boot = (str(uuid4()) for _ in range(4))
    _, old = source_registration(node, boot)
    old["registration"]["scope"]["cluster_uid"] = cluster
    before = dict(rank=0, node_uid=node, boot_id=boot, device_uuids=old["registration"]["devices"])
    current = {**before, "boot_id": after_boot}
    records = {}
    for kind in ("allocation", "release"):
        previous = copy.deepcopy(old)
        if kind == "release":
            previous["registration"].update(
                source_id=str(uuid4()),
                epoch=str(uuid4()),
                public_key=generate()[1],
                principal="independent-release-authority",
                profile="operational-release-v1",
                capabilities=["operational_release"],
            )
        new = copy.deepcopy(previous)
        new["registration"].update(epoch=str(uuid4()), revision=2, public_key=generate()[1])
        new["registration"]["scope"]["boot_id"] = after_boot
        before[kind + "_source"], current[kind + "_source"] = pin(previous), pin(new)
        source = dict(
            id=new["registration"]["source_id"],
            epoch=new["registration"]["epoch"],
            revision=2,
            revoked=False,
            body=new,
        )
        records[kind] = dict(
            before_registration=previous,
            current_registration=new,
            before_source=source,
            current_source=source,
        )
    return SimpleNamespace(cluster=cluster, before=before, current=current, records=records)


def projected(c):
    return derive(c.cluster, c.before, c.current, c.records)


def test_complete_rotated_pair_derives_only_central_credential_retirement(component):
    c = component
    value = projected(c)
    assert value["ready"] is True
    assert [r["disposition"] for r in value["sources"]] == ["SupersededEpoch"] * 2
    assert all(r["old_credential_current"] is False for r in value["sources"])
    assert not value["native_fence_verified"] and not value["device_reaccepted"]
    assert "public_key" not in str(value) and "token" not in str(value)


@pytest.mark.parametrize(
    "fault",
    [
        "same-boot",
        "node",
        "rank",
        "devices",
        "missing-history",
        "old-history-sha",
        "new-history-sha",
        "current-body",
        "current-epoch",
        "current-revision",
        "revoked",
        "same-epoch",
        "same-key",
        "old-source-missing",
        "new-source-missing",
        "wrong-cluster",
    ],
)
def test_incomplete_history_or_live_drift_is_not_reacceptance(component, fault):
    c, r = component, component.records["release"]
    if fault == "same-boot":
        c.current["boot_id"] = c.before["boot_id"]
    elif fault in {"node", "rank", "devices"}:
        c.current[{"node": "node_uid", "rank": "rank", "devices": "device_uuids"}[fault]] = {
            "node": str(uuid4()),
            "rank": 1,
            "devices": ["GPU-" + str(uuid4())],
        }[fault]
    elif fault == "missing-history":
        r["before_registration"] = None
    elif fault == "old-history-sha":
        c.before["release_source"]["registration_sha256"] = "0" * 64
    elif fault == "new-history-sha":
        c.current["release_source"]["registration_sha256"] = "0" * 64
    elif fault == "current-body":
        r["current_source"] = {**r["current_source"], "body": r["before_registration"]}
    elif fault == "current-epoch":
        r["current_source"]["epoch"] = str(uuid4())
    elif fault == "current-revision":
        r["current_source"]["revision"] += 1
    elif fault == "revoked":
        r["current_source"]["revoked"] = True
    elif fault in {"same-epoch", "same-key"}:
        field = "epoch" if fault == "same-epoch" else "public_key"
        r["current_registration"]["registration"][field] = r["before_registration"]["registration"][
            field
        ]
        c.current["release_source"] = pin(r["current_registration"])
        r["current_source"]["epoch"] = c.current["release_source"]["epoch"]
    elif fault == "old-source-missing":
        r["before_source"] = None
    elif fault == "new-source-missing":
        r["current_source"] = None
    else:
        c.cluster = str(uuid4())
    value = projected(c)
    assert not value["ready"] and not value["sources"]
    assert not value["native_fence_verified"] and not value["device_reaccepted"]


@pytest.mark.parametrize("revoked", [False, True])
def test_new_source_ID_requires_original_source_revocation_not_name_adoption(component, revoked):
    c = component
    for kind in ("allocation", "release"):
        r = c.records[kind]
        r["before_source"] = dict(id=c.before[kind + "_source"]["source_id"], revoked=revoked)
        r["current_registration"]["registration"]["source_id"] = str(uuid4())
        c.current[kind + "_source"] = pin(r["current_registration"])
        r["current_source"]["id"] = c.current[kind + "_source"]["source_id"]
    value = projected(c)
    assert value["ready"] is revoked
    if revoked:
        assert [r["disposition"] for r in value["sources"]] == ["RevokedSource"] * 2


def official_transitions(h, case, monkeypatch, *, replace=False):
    receipt = prepare(h, case)
    journals, previous_hashes, tokens = [], [], []
    case["handover_release_keys"] = []
    for path, binding, key in zip(case["paths"], case["bindings"], case["keys"], strict=True):
        with native.IncidentMaintenance(path, binding, key) as producer:
            producer.arm(lambda: case["manager"].read(h.operator, case["row"]["id"]))
    for index, (path, binding, key, pair) in enumerate(
        zip(case["paths"], case["bindings"], case["keys"], case["pairs"], strict=True)
    ):
        boot = str(uuid4())
        with monkeypatch.context() as patch:
            patch.setattr(
                native, "host_snapshot", lambda b, current_boot=boot: snapshot(b, current_boot)
            )
            with native.IncidentMaintenance(path, binding, key) as producer:
                journals.append(producer.after())
        for kind, body in zip(("allocation", "release"), pair, strict=True):
            source_id = body["registration"]["source_id"]
            old = query(
                h,
                f"SELECT revision,token_hash FROM control.{kind}_authority_sources WHERE id=%s",
                (source_id,),
            )[0]
            previous_hashes.append((kind, old["token_hash"]))
            new = copy.deepcopy(body)
            private, pub = generate()
            if kind == "release":
                case["handover_release_keys"].append(private)
            new["registration"].update(
                epoch=str(uuid4()),
                public_key=pub,
                revision=1 if replace else old["revision"] + 1,
            )
            if replace:
                new["registration"]["source_id"] = str(uuid4())
            new["registration"]["scope"]["boot_id"] = boot
            token = "TEST-source-" + uuid4().hex
            tokens.append(token)
            response = h.client.post(
                f"/api/v1/{kind}-authority-sources",
                json=dict(
                    project_id=str(case["row"]["project_id"]),
                    registration=new,
                    token_hash=hashlib.sha256(token.encode()).hexdigest(),
                    reason="TEST official boot/key rotation",
                ),
                headers={
                    "Authorization": "Bearer " + h.operator,
                    "If-Match": f'"{0 if replace else old["revision"]}"',
                    "Idempotency-Key": f"handover-{index}-{kind}",
                },
            )
            assert response.status_code == 200, response.text
            if replace:
                response = h.client.post(
                    f"/api/v1/{kind}-authority-sources/{source_id}:revoke",
                    json=dict(
                        project_id=str(case["row"]["project_id"]),
                        reason="TEST retire original source",
                    ),
                    headers={
                        "Authorization": "Bearer " + h.operator,
                        "If-Match": f'"{old["revision"]}"',
                        "Idempotency-Key": f"revoke-{index}-{kind}",
                    },
                )
                assert response.status_code == 200, response.text
    body = dict(maintenance_id=receipt["id"], receipt_sha256=digest(receipt), journals=journals)
    case["manager"].observe(
        h.operator, case["row"]["id"], body, case["revision"], "observe-official"
    )
    return body, previous_hashes, tokens


@pytest.mark.parametrize("replace", [False, True])
def test_real_API_rotates_both_source_kinds_and_retires_old_credentials_without_refund(
    h, maintenance_case, monkeypatch, replace
):
    case, before = maintenance_case, accounting(h)
    body, previous_hashes, tokens = official_transitions(h, case, monkeypatch, replace=replace)
    original = copy.deepcopy(body)
    service = ServingIncidentDriverService(h.db.uow)
    value = service.read(h.operator, case["row"]["id"])
    assert value["source_handover_ready"] is True and not value["probe_current"]
    for node in value["inputs"]:
        handover = node["source_handover"]
        assert handover["ready"] and not handover["native_fence_verified"]
        assert all(
            s["disposition"] == ("RevokedSource" if replace else "SupersededEpoch")
            for s in handover["sources"]
        )
    for kind, old_hash in previous_hashes:
        with h.db.uow() as u, pytest.raises(Problem, match="SourceUnauthenticated"):
            getattr(u, kind + "_authority").authenticate(old_hash)
    assert accounting(h) == before and body == original
    path = f"/api/v1/user-serving-deployments/{case['row']['id']}/incident/driver-probe"
    response = h.client.get(path, headers={"Authorization": "Bearer " + h.operator})
    assert response.status_code == 200 and response.json()["source_handover_ready"] is True
    assert all(response.json()[k] is False for k in pending_authority())
    assert "token_hash" not in response.text and all(token not in response.text for token in tokens)


def test_direct_boot_edit_stays_diagnostic_and_cannot_claim_retired_source_epochs(
    h, maintenance_case, monkeypatch
):
    from test_incident_maintenance import transitions

    case = maintenance_case
    _, body = transitions(h, case, monkeypatch)
    case["manager"].observe(h.operator, case["row"]["id"], body, case["revision"], "observe")
    before = accounting(h)
    value = ServingIncidentDriverService(h.db.uow).read(h.operator, case["row"]["id"])
    assert len(value["inputs"]) == 2  # No new gate on the diagnostic own-context probe.
    assert value["source_handover_ready"] is False
    assert all(not n["source_handover"]["ready"] for n in value["inputs"])
    assert accounting(h) == before


def test_full_original_maintenance_official_source_handover_and_signed_driver_cut(
    h, maintenance_case, monkeypatch, tmp_path
):
    from gpu_platform.application.user_workloads import UserWorkloadService
    from gpu_platform_agent.boundary_journal import SignedDispatchJournal
    from gpu_platform_agent.incident_driver import selected
    from gpu_platform_evidence import incident_driver as contract
    from test_incident_driver_probe import Library, cuda

    case = maintenance_case
    body, _, _ = official_transitions(h, case, monkeypatch)
    original = copy.deepcopy(body)
    service = ServingIncidentDriverService(h.db.uow)
    view = service.read(h.operator, case["row"]["id"])
    assert view["source_handover_ready"] and view["readmission_cut"] is None
    before, journals = accounting(h), []
    for index, (node, key) in enumerate(
        zip(view["inputs"], case["handover_release_keys"], strict=True)
    ):
        binding, _ = selected(
            view, node["scope"]["node_uid"], "/usr/lib/x86_64-linux-gnu/libcuda.so.580.0", "a" * 64
        )
        with SignedDispatchJournal(
            tmp_path / f"current-{index}", binding, key, contract=contract, create=True
        ) as journal:
            journal.append("DriverProbeDispatch", payload=dict(nonce=str(uuid4())))
            journal.append(
                "DriverProbeCompleted",
                payload=cuda.exercise(Library(binding), binding, lambda: None),
            )
            journals.append(journal.bundle())
    retained = service.retain(
        h.operator,
        case["row"]["id"],
        dict(journals=journals, reason="TEST full source/driver cut"),
        case["revision"],
        "retain-full",
    )
    current = service.read(h.operator, case["row"]["id"])
    cut = current["readmission_cut"]
    assert current["probe_current"] and cut["source_and_driver_cut_ready"] is True
    assert cut["probe_receipt_sha256"] == digest(retained)
    assert cut["plan_sha256"] == view["inputs"][0]["scope"]["plan_sha256"]
    assert all(cut[k] is False for k in pending_authority())
    assert not cut["current_native_fence_verified"]
    assert ServingIncidentDriverService(h.db.uow).read(h.operator, case["row"]["id"]) == current
    values = dict(
        probe_id=retained["id"], receipt_sha256=digest(retained), reason="TEST independent"
    )
    with pytest.raises(Problem):
        service.review(h.operator, case["row"]["id"], values, case["revision"], "self-review")
    with h.db.uow() as u:
        reviewer = UserWorkloadService.actor(u, h.bob)
    query(
        h,
        "UPDATE control.principals SET policy_admin=true,revision=revision+1 WHERE id=%s",
        (reviewer.id,),
    )
    service.review(h.bob, case["row"]["id"], values, case["revision"], "independent")
    assert service.read(h.bob, case["row"]["id"])["readmission_cut"]["source_and_driver_cut_ready"]
    assert accounting(h) == before and body == original
    from uuid import UUID

    from gpu_platform.application.authority_sources import AuthoritySourceService

    source = view["inputs"][0]["source_handover"]["sources"][1]["current"]
    AuthoritySourceService(h.db.uow, "release").revoke(
        h.operator,
        UUID(source["source_id"]),
        UUID(case["row"]["project_id"]),
        source["revision"],
        "TEST after-retention revocation",
        "revoke-after-retention",
    )
    historical = service.read(h.operator, case["row"]["id"])
    assert historical["probe"]["state"] == "DriverProbeReviewed"
    assert not historical["source_handover_ready"] and historical["readmission_cut"] is None
    assert current["readmission_cut"] == cut and cut["source_and_driver_cut_ready"]
    assert accounting(h) == before and body == original


def test_restart_recomputes_handover_and_live_revocation_removes_readiness(
    h, maintenance_case, monkeypatch
):
    from uuid import UUID

    from gpu_platform.application.authority_sources import AuthoritySourceService

    case = maintenance_case
    official_transitions(h, case, monkeypatch)
    service = ServingIncidentDriverService(h.db.uow)
    first = service.read(h.operator, case["row"]["id"])
    assert first["source_handover_ready"]
    assert ServingIncidentDriverService(h.db.uow).read(h.operator, case["row"]["id"]) == first
    source = first["inputs"][0]["source_handover"]["sources"][1]["current"]
    before = accounting(h)
    AuthoritySourceService(h.db.uow, "release").revoke(
        h.operator,
        UUID(source["source_id"]),
        UUID(case["row"]["project_id"]),
        source["revision"],
        "TEST current source revoked",
        "revoke-current",
    )
    value = service.read(h.operator, case["row"]["id"])
    assert not value["source_handover_ready"] and not value["inputs"]
    assert all(value[k] is False for k in pending_authority())
    assert accounting(h) == before and first["source_handover_ready"]


def test_current_source_rows_are_locked_and_registration_history_is_immutable(
    h, maintenance_case, monkeypatch
):
    from gpu_platform.application.serving_incidents import ServingIncidentService
    from gpu_platform.application.user_serving_recovery import UserServingRecoveryService

    case = maintenance_case
    official_transitions(h, case, monkeypatch)
    before = accounting(h)
    with h.db.uow() as u:
        _, d, g, w = UserServingRecoveryService.locked(u, h.operator, case["row"]["id"])
        plan = ServingIncidentService.plan(u, d, g, w)
        old = case["plan"]["target"]["registered_device_scope"]["candidates"][0]
        current = plan["target"]["registered_device_scope"]["candidates"][0]
        assert u.serving_incidents.source_handover(g, old, current)["ready"]
        for kind in ("allocation", "release"):
            with (
                psycopg.connect(h.dsn) as competing,
                pytest.raises(psycopg.errors.LockNotAvailable),
            ):
                competing.execute(
                    f"SELECT id FROM control.{kind}_authority_sources WHERE id=%s FOR UPDATE NOWAIT",
                    (current[kind + "_source"]["source_id"],),
                )
    for kind in ("allocation", "release"):
        source_id = current[kind + "_source"]["source_id"]
        for operation in ("UPDATE", "DELETE"):
            with pytest.raises(psycopg.Error):
                query(
                    h,
                    (
                        f"UPDATE control.{kind}_authority_registrations SET body='{{}}'"
                        if operation == "UPDATE"
                        else f"DELETE FROM control.{kind}_authority_registrations"
                    )
                    + " WHERE source_id=%s",
                    (source_id,),
                )
    assert accounting(h) == before
