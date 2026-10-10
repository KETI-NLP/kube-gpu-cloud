"""Real API/current auth and fresh /tmp PG; Pod/boot/native positives are TEST."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import timedelta
from uuid import uuid4

import pytest
from gpu_platform.adapters.postgres.credit_management import CreditManagement
from gpu_platform_agent.runtime_permission_reader import RuntimePermissionError
from gpu_platform_evidence import runtime_member_resolution as contract
from gpu_platform_evidence import runtime_permissions as permission
from runtime_member_fixture import member_fixture
from test_administration import membership
from test_runtime_member_preparation import Hook
from test_runtime_permission_api import counts
from test_runtime_sandbox_member import (
    placement_case as placement_case,
)
from test_runtime_sandbox_member import (
    post,
    remote,
)
from test_runtime_sandbox_member import (
    registry_case as registry_case,
)
from test_runtime_sandbox_member import (
    sandbox as sandbox,
)


def selector(target):
    return {
        "group_id": target.group_id,
        "cluster_uid": target.scope.cluster_uid,
        "node_uid": target.scope.node_uid,
        "boot_id": target.boot_id,
        "pod_uid": target.pod_uid,
        "rank": target.rank,
    }


def request(target):
    return {
        "profile": contract.PROFILE,
        "nonce": str(uuid4()),
        "reference": selector(target),
        "operation": "create",
        "phase": "NewAdmission",
    }


@pytest.mark.parametrize("rank", [0, 1])
def test_actual_locked_group_supplies_binding_attempt_generation_and_times_no_writes(
    h, sandbox, rank
):
    target, now = sandbox
    target = replace(target, rank=rank)
    before = counts(h)
    query = request(target)
    contract.bound_query(query, target.record())
    reply = post(h, query)
    assert reply.status_code == 200, reply.text
    result = contract.response(reply.json(), query)
    assert result["target"] == target.record()
    assert result["member"]["node"]["rank"] == rank
    assert result["observed_at"] == now.isoformat()
    assert all(result[k] is False for k in permission.CEILING)
    assert not set(query["reference"]) & {"attempt_id", "generation", "deadline", "binding_sha256"}
    assert reply.headers["cache-control"] == "no-store"
    assert reply.headers["pragma"] == "no-cache"
    assert counts(h) == before


@pytest.mark.parametrize(
    "bad",
    [
        "attempt_id",
        "generation",
        "deadline",
        "binding",
        "target_sha256",
        "allocation_id",
        "container_id",
        "custody_sha256",
        "rank-bool",
        "rank-high",
        "nonce",
        "Owned",
        "start",
        "grant",
    ],
)
def test_closed_resolution_rejects_future_bindings_ownership_and_native_claims(h, sandbox, bad):
    target, _ = sandbox
    query = request(target)
    if bad == "rank-bool":
        query["reference"]["rank"] = True
    elif bad == "rank-high":
        query["reference"]["rank"] = 2
    elif bad == "nonce":
        query["nonce"] = "invalid"
    elif bad == "Owned":
        query["phase"] = "Owned"
    elif bad == "start":
        query["operation"] = "start"
    elif bad == "grant":
        query["execution_enabled"] = True
    else:
        query["reference"][bad] = "f" * 64
    before = counts(h)
    assert post(h, query).status_code == 422
    assert counts(h) == before


@pytest.mark.parametrize("bad", ["group_id", "cluster_uid", "node_uid", "rank"])
def test_selector_must_match_actual_current_group_placement(h, sandbox, bad):
    target, _ = sandbox
    query = request(target)
    query["reference"][bad] = 1 if bad == "rank" else str(uuid4())
    before = counts(h)
    assert post(h, query).status_code in {404, 409}
    assert counts(h) == before


@pytest.mark.parametrize("credential", ["user", "member", "source", "unknown"])
def test_no_private_template_disclosure_to_nonoperators(h, sandbox, credential):
    target, _ = sandbox
    token = {"user": h.token, "member": h.bob, "source": "ingest-TEST", "unknown": "unknown-TEST"}[
        credential
    ]
    before = counts(h)
    assert post(h, request(target), token).status_code in {401, 403}
    assert counts(h) == before


def test_sdk_current_bracket_immutable_target_then_existing_graph_checks_actual_Pod(h, sandbox):
    target, now = sandbox
    reader = remote(h, now)
    calls = []
    before = counts(h)
    selected, prepared = reader.resolve_member(selector(target), current=lambda: calls.append(True))
    assert selected == target and calls == [True, True]
    assert repr(selected) == "SandboxMemberTarget()" and repr(prepared) == "PreparedRuntimeMember()"
    graph, receipt, objects, _ = member_fixture(selected, prepared)
    graph.before_store(receipt["pod_name"])
    assert graph.receipt is None and not graph.attempted
    pod = next(v for v in objects.values() if v["kind"] == "Pod")
    pod["metadata"]["uid"] = str(uuid4())
    with pytest.raises(ValueError):
        graph.before_store(receipt["pod_name"])
    assert counts(h) == before  # Central selector echo was never a Pod proof.


@pytest.mark.parametrize(
    "bad",
    [
        "hash",
        "extra",
        "ceiling",
        "target",
        "binding",
        "attempt",
        "generation",
        "time",
        "template",
        "stale",
    ],
)
def test_sdk_substituted_or_stale_response_never_becomes_authority(h, sandbox, bad):
    target, now = sandbox

    def change(body):
        if bad == "hash":
            body["request_sha256"] = "f" * 64
        elif bad == "extra":
            body["allocation_authorized"] = True
        elif bad == "ceiling":
            body["execution_enabled"] = True
        elif bad == "target":
            body["target"]["pod_uid"] = str(uuid4())
        elif bad == "binding":
            body["target"]["binding"]["nodes"][0]["uid"] = str(uuid4())
        elif bad == "attempt":
            body["target"]["binding"]["attempt_id"] = str(uuid4())
        elif bad == "generation":
            body["target"]["generation"] = True
        elif bad == "time":
            body["target"]["start_before"] = now.replace(tzinfo=None).isoformat()
        elif bad == "template":
            body["member"]["template"]["spec"].clear()
        else:
            body["observed_at"] = (now - timedelta(seconds=30)).isoformat()

    before = counts(h)
    with pytest.raises(RuntimePermissionError, match="^RuntimePermissionUnavailable$"):
        remote(h, now, Hook(h.client, change)).resolve_member(
            selector(target), current=lambda: None
        )
    assert counts(h) == before


def test_revocation_no_cached_re_admission_or_unknown_hold_release(h, sandbox):
    target, now = sandbox
    reader = remote(h, now)
    reader.resolve_member(selector(target), current=lambda: None)
    assert membership(h).status_code == 200
    before = counts(h)
    with pytest.raises(RuntimePermissionError):
        reader.resolve_member(selector(target), current=lambda: None)
    assert counts(h) == before


def test_exact_start_and_deadline_boundaries_do_not_release_original_holds(h, sandbox, monkeypatch):
    target, _ = sandbox
    query = request(target)
    before = counts(h)
    for boundary in (target.start_before, target.binding.deadline):
        monkeypatch.setattr(CreditManagement, "now", lambda _, at=boundary: at)
        assert post(h, query).status_code == 409
        assert counts(h) == before


def test_current_stop_cannot_be_recertified_as_new_generation_by_resolution(h, sandbox):
    target, _ = sandbox
    query = request(target)
    result = post(h, query)
    assert result.status_code == 200
    deployment = result.json()["deployment_id"]
    row = h.client.get(f"/api/v1/serving-deployments/{deployment}", headers=h.headers)
    assert row.status_code == 200
    stopped = h.client.post(
        f"/api/v1/serving-deployments/{deployment}:stop",
        json={"reason": "TEST current member stop"},
        headers={
            **h.headers,
            "If-Match": f'"{row.json()["revision"]}"',
            "Idempotency-Key": "resolution-stop",
        },
    )
    assert stopped.status_code == 200, stopped.text
    before = counts(h)
    assert post(h, query).status_code == 409
    assert counts(h) == before


@pytest.mark.parametrize("bad", ["before", "after", "slow"])
def test_current_custody_loss_or_slow_final_gate_discards_response(h, sandbox, bad):
    target, now = sandbox
    reader = remote(h, now)
    calls = []

    def current():
        calls.append(True)
        if len(calls) == (1 if bad == "before" else 2):
            if bad == "slow":
                reader.clock = lambda: now + timedelta(seconds=11)
            else:
                raise ValueError("TEST changed original custody")

    before = counts(h)
    with pytest.raises(RuntimePermissionError):
        reader.resolve_member(selector(target), current=current)
    assert counts(h) == before


def test_32_concurrent_reads_and_new_reader_restart_have_no_effect_or_cache(h, sandbox):
    target, now = sandbox
    before = counts(h)
    query = request(target)
    with ThreadPoolExecutor(max_workers=8) as pool:
        replies = list(pool.map(lambda _: post(h, {**query, "nonce": str(uuid4())}), range(32)))
    assert all(r.status_code == 200 for r in replies)
    assert all(r.json()["target"] == target.record() for r in replies)
    first = remote(h, now).resolve_member(selector(target), current=lambda: None)
    again = remote(h, now).resolve_member(selector(target), current=lambda: None)
    assert first == again and counts(h) == before
