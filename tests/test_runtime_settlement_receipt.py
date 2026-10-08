"""Real local API/PG/remote binding; signed allocation/return/OS are TEST fixtures."""

# ruff: noqa: F811

import io
import json
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from gpu_platform.application.runtime_permissions import RuntimePermissionService
from gpu_platform_agent.authority_relay import AuthorityRemote
from gpu_platform_agent.runtime_permission_reader import (
    RuntimePermissionError,
    RuntimePermissionRemote,
    reference,
)
from gpu_platform_agent.scoped_runtime_guard import RuntimeTarget
from gpu_platform_evidence import digest
from gpu_platform_evidence import runtime_permissions as permissions
from gpu_platform_evidence import runtime_settlement_receipt as contract
from gpu_platform_evidence.runtime_allocation import INTENT, binding_sha256
from test_administration import OPERATOR
from test_quota_accounting import query
from test_runtime_allocation_head_api import APITransport
from test_serving_groups import group_row
from test_serving_settlement_bridge import durable_settlement
from test_user_serving_metering import metered_user  # noqa: F401
from test_user_serving_observations import observed  # noqa: F401


@pytest.fixture
def settled(h, observed, monkeypatch):
    f = durable_settlement(h, observed, monkeypatch)
    # Fixture metering uses future logical times. Wait only for its explicit
    # closed timestamp before asserting the real DB clock's current receipt.
    ended = datetime.fromisoformat(f["allocation_sources"][0][3]["allocation"]["ended_at"])
    delay = (ended - datetime.now(UTC)).total_seconds()
    assert delay < 10
    if delay > 0:
        time.sleep(delay + 0.01)
    return f


def request(f, h, rank=0):
    a = f["allocation_sources"][rank][3]["allocation"]
    t = RuntimeTarget.from_group(
        group_row(h, f["row"]),
        allocation_id=a["allocation_id"],
        generation=a["generation"],
        rank=rank,
        boot_id=a["boot_id"],
        pod_uid=a["pod_uid"],
        container_id=a["container_id"],
        spec_sha256="a" * 64,
        allocation_sha256=binding_sha256(a, INTENT),
        allocation_binding_profile=INTENT,
    )
    return {
        "profile": contract.PROFILE,
        "nonce": str(uuid4()),
        "reference": reference(t, "c" * 64),
        "settlement_id": f["challenge"]["id"],
    }


def post(h, value, token=None):
    return h.client.post(
        contract.PATH, json=value, headers={"Authorization": "Bearer " + (token or h.operator)}
    )


def unchanged(h):
    tables = (
        "ledger",
        "usage_intervals",
        "credit_holds",
        "reservations",
        "serving_group_events",
        "serving_settlements",
        "serving_settlement_decisions",
        "serving_release_evidence",
        "serving_usage_candidate_provenance",
        "serving_release_candidate_provenance",
        "allocation_authority_snapshots",
        "release_authority_facts",
        "audit",
        "quota_buckets",
        "credit_budget_periods",
        "credit_postings",
        "priced_usage",
    )
    return {t: query(h, "SELECT * FROM control." + t + " ORDER BY 1") for t in tables}


def test_current_receipt_binds_both_original_ranks_and_reuses_terminal_accounting(h, settled):
    before = unchanged(h)
    for rank in (0, 1):
        q = request(settled, h, rank)
        r = post(h, q)
        assert r.status_code == 200, r.text
        contract.response(r.json(), q)
        assert r.headers["cache-control"] == "no-store"
        assert all(r.json()[k] is False for k in permissions.CEILING)
        assert r.json()["allocation"] == settled["allocation_sources"][rank][3]["allocation"]
        assert r.json()["snapshot"]["credit_charge_microcredits"] > 0
        assert r.json()["snapshot"]["usage_interval_count"] == 2
    assert unchanged(h) == before


@pytest.mark.parametrize(
    "field",
    [
        "allocation_id",
        "allocation_sha256",
        "generation",
        "rank",
        "node_uid",
        "boot_id",
        "pod_uid",
        "container_id",
        "attempt_id",
        "group_id",
        "target_sha256",
        "binding_sha256",
        "start_before",
        "deadline",
        "custody_sha256",
        "extra",
    ],
)
def test_substituted_reference_cannot_receive_a_different_original_receipt(h, settled, field):
    q = request(settled, h)
    if field in ("generation", "rank"):
        q["reference"][field] += 1
    elif field == "extra":
        q["reference"][field] = True
    elif field in ("deadline", "start_before"):
        q["reference"][field] = "2030-01-01T00:00:00+00:00"
    elif field.endswith("sha256") or field == "container_id":
        q["reference"][field] = "f" * 64
    else:
        q["reference"][field] = str(uuid4())
    # Custody digest is a caller's local handle: the API echoes/binds it but
    # cannot prove native custody. Rebind the target digest for fields that
    # otherwise fail the central target reconstruction before receipt checks.
    if field != "target_sha256":
        ref = q["reference"]
        body = {
            "binding": group_row(h, settled["row"])["binding"]["user_runtime"],
            **{
                k: ref[k]
                for k in (
                    "group_id",
                    "allocation_id",
                    "generation",
                    "rank",
                    "boot_id",
                    "pod_uid",
                    "container_id",
                    "spec_sha256",
                    "allocation_sha256",
                    "start_before",
                    "allocation_binding_profile",
                )
            },
        }
        ref["target_sha256"] = digest(body)
    before = unchanged(h)
    r = post(h, q)
    if field == "custody_sha256":
        assert r.status_code == 200
        assert r.json()["custody_sha256"] == "f" * 64
        assert not r.json()["physical_release_verified"]
    else:
        assert r.status_code in (404, 409, 422), r.text
    assert unchanged(h) == before


@pytest.mark.parametrize("token", ["user", "member", "ingest", "unknown"])
def test_receipt_still_requires_current_operator_not_submitter_or_source(h, settled, token):
    credential = {
        "user": h.token,
        "member": h.bob,
        "ingest": "allocation-source-fixture",
        "unknown": "unknown-fixture",
    }[token]
    # bob is the independent administrator in durable_settlement, not an
    # ordinary member. Disable that admin flag to check the member branch.
    if token == "member":
        query(
            h,
            "UPDATE control.principals SET policy_admin=false WHERE token_hash=encode(sha256(%s::bytea),'hex')",
            (h.bob.encode(),),
        )
    before = unchanged(h)
    assert post(h, request(settled, h), credential).status_code in (401, 403)
    assert unchanged(h) == before


@pytest.mark.parametrize(
    "change",
    ["operator", "reviewer", "meter", "runtime", "allocation", "release", "head", "conflict"],
)
def test_current_revocation_or_head_change_denies_receipt_without_reopening_settlement(
    h, settled, change
):
    if change == "operator":
        query(h, "UPDATE control.principals SET disabled=true WHERE id=%s", (OPERATOR,))
    elif change == "reviewer":
        query(
            h,
            "UPDATE control.principals SET disabled=true WHERE id=(SELECT actor_id FROM control.serving_settlement_decisions WHERE id=%s)",
            (settled["challenge"]["id"],),
        )
    elif change == "meter":
        query(
            h,
            "UPDATE control.serving_meter_sources SET disabled=true,revision=revision+1 WHERE id=%s",
            (settled["release"]["id"],),
        )
    elif change == "runtime":
        query(h, "UPDATE control.observation_sources SET revoked=true")
    elif change in ("allocation", "release"):
        table = change + "_authority_sources"
        query(h, "UPDATE control." + table + " SET revoked=true")
    else:
        setting = "head_hash=repeat('0',64)" if change == "head" else "conflict=true"
        query(h, "UPDATE control.allocation_authority_sessions SET " + setting)
    before = unchanged(h)
    assert post(h, request(settled, h)).status_code in (401, 403, 409)
    assert unchanged(h) == before


def test_32_competing_reads_and_new_service_restart_do_not_reaccount_or_release(h, settled):
    before = unchanged(h)
    q = request(settled, h)
    with ThreadPoolExecutor(max_workers=8) as pool:
        replies = list(pool.map(lambda _: post(h, q), range(32)))
    assert all(r.status_code == 200 for r in replies), [
        r.text for r in replies if r.status_code != 200
    ]
    restarted = RuntimePermissionService(h.db.uow).settlement_receipt(h.operator, q)
    contract.response(restarted, q)
    assert len({r.json()["snapshot"]["release_candidate_digest"] for r in replies}) == 1
    assert unchanged(h) == before


@pytest.mark.parametrize(
    "fault",
    [
        "nonce",
        "snapshot",
        "allocation",
        "ceiling",
        "false-approved",
        "stale",
        "network",
        "local-custody",
    ],
)
def test_remote_binding_failure_or_local_revocation_does_not_release_claim(h, settled, fault):
    class Changed(APITransport):
        def open(self, req, timeout):
            if fault == "network":
                raise OSError("sensitive operator credential")
            v = json.loads(super().open(req, timeout).read())
            if fault == "nonce":
                v["request_sha256"] = "f" * 64
            elif fault == "snapshot":
                v["snapshot"]["ledger_sha256"] = "f" * 64
            elif fault == "allocation":
                v["allocation"]["device_uuids"] = ["GPU-" + str(uuid4())]
            elif fault == "ceiling":
                v["physical_release_verified"] = True
            elif fault == "false-approved":
                v["central_settlement_approved"] = False
            elif fault == "stale":
                v["observed_at"] = "2020-01-01T00:00:00+00:00"
            return io.BytesIO(json.dumps(v).encode())

    before = unchanged(h)
    calls = []
    q = request(settled, h)
    remote = RuntimePermissionRemote(
        AuthorityRemote("allocation", "http://127.0.0.1", h.operator, opener=Changed(h.client))
    )

    def current():
        calls.append(True)
        if fault == "local-custody" and len(calls) == 2:
            raise ValueError("sensitive local custody")

    with pytest.raises(RuntimePermissionError, match="^RuntimePermissionUnavailable$"):
        remote.settlement_receipt(q["reference"], q["settlement_id"], current=current)
    assert calls and unchanged(h) == before


def test_remote_uses_new_nonce_and_same_current_checks_before_after_each_read(h, settled):
    transport = APITransport(h.client)
    remote = RuntimePermissionRemote(
        AuthorityRemote("allocation", "http://127.0.0.1", h.operator, opener=transport)
    )
    q = request(settled, h)
    calls = []
    before = unchanged(h)
    first = remote.settlement_receipt(
        q["reference"], q["settlement_id"], current=lambda: calls.append(True)
    )
    second = remote.settlement_receipt(
        q["reference"], q["settlement_id"], current=lambda: calls.append(True)
    )
    assert len(calls) == 4 and first["request_sha256"] != second["request_sha256"]
    assert first["snapshot"]["ledger_sha256"] == second["snapshot"]["ledger_sha256"]
    assert unchanged(h) == before
