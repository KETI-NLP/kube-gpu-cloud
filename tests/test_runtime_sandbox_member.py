"""Fresh /tmp PG/auth/current; synthetic original stores/TLS/lease, no GPU rights."""

import io
import json
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from gpu_platform.adapters.postgres.credit_management import CreditManagement
from gpu_platform_agent.authority_relay import AuthorityRemote
from gpu_platform_agent.runtime_member_graph import RuntimeMemberError
from gpu_platform_agent.runtime_permission_reader import (
    RuntimePermissionError,
    RuntimePermissionRemote,
    binding_reference,
)
from gpu_platform_agent.runtime_sandbox_member import (
    OriginalSandboxMemberPreparation,
    SandboxMemberTarget,
    SandboxPreparationError,
)
from gpu_platform_contracts.workload_bindings import WorkloadBinding
from gpu_platform_evidence import runtime_permissions as permission
from gpu_platform_evidence import runtime_sandbox_preparation as contract
from runtime_member_fixture import member_fixture
from test_administration import membership
from test_runtime_allocation_head_api import APITransport
from test_runtime_permission_api import counts
from test_serving_groups import group_row
from test_serving_placement_registry import registry_case as registry_case
from test_user_lws_runtime_class import registered
from test_user_serving_prepare import placement_case as placement_case


@pytest.fixture
def sandbox(h, registry_case, monkeypatch):
    _, _, worker = registered(h, registry_case)
    assert worker.once()
    group = group_row(h, registry_case.row)
    now = datetime.now(UTC)
    monkeypatch.setattr(CreditManagement, "now", lambda _: now)
    target = SandboxMemberTarget(
        WorkloadBinding.model_validate(group["binding"]["user_runtime"]),
        str(group["id"]),
        1,
        0,
        str(uuid4()),
        str(uuid4()),
        group["start_before"],
    )
    return target, now


def request(target):
    return {
        "profile": contract.PROFILE,
        "nonce": str(uuid4()),
        "reference": binding_reference(target),
        "operation": "create",
        "phase": "NewAdmission",
    }


def post(h, body, token=None):
    return h.client.post(
        contract.PATH, json=body, headers={"Authorization": "Bearer " + (token or h.operator)}
    )


def remote(h, now, transport=None):
    return RuntimePermissionRemote(
        AuthorityRemote(
            "allocation", "http://127.0.0.1", h.operator, opener=transport or APITransport(h.client)
        ),
        clock=lambda: now,
    )


@pytest.mark.parametrize("rank", [0, 1])
def test_pause_read_before_CID_allocation_or_ready_uses_original_central_accounting(
    h, sandbox, rank, monkeypatch
):
    from gpu_platform.adapters.postgres.serving_groups import ServingGroups

    monkeypatch.setattr(
        ServingGroups, "last_observation", lambda *_: pytest.fail("Ready dependency")
    )
    target, _ = sandbox
    target = replace(target, rank=rank)
    before = counts(h)
    query = request(target)
    assert not set(query["reference"]) & {
        "allocation_id",
        "allocation_sha256",
        "container_id",
        "spec_sha256",
    }
    result = post(h, query)
    assert result.status_code == 200, result.text
    value = contract.response(result.json(), query)
    assert value["member"]["node"]["rank"] == rank
    assert value["member"]["template"]["spec"]["containers"][0]["name"] == "engine"
    assert all(value[k] is False for k in permission.CEILING)
    assert result.headers["cache-control"] == "no-store"
    assert counts(h) == before
    assert repr(target) == "SandboxMemberTarget()"


@pytest.mark.parametrize(
    "bad",
    [
        "allocation_id",
        "allocation_sha256",
        "container_id",
        "spec_sha256",
        "custody_sha256",
        "allocation_binding_profile",
        "program_intent_sha256",
        "execution_enabled",
        "rank",
        "generation",
        "nonce",
        "Owned",
        "start",
        "app-profile",
        "fake-target",
    ],
)
def test_closed_pause_reference_never_borrows_GPU_or_owns_execution(h, sandbox, bad):
    target, _ = sandbox
    q = request(target)
    if bad in {"rank", "generation"}:
        q["reference"][bad] = True
    elif bad == "nonce":
        q[bad] = "bad"
    elif bad == "Owned":
        q["phase"] = bad
    elif bad == "start":
        q["operation"] = bad
    elif bad == "app-profile":
        q["profile"] = "gpu-platform-runtime-member-preparation/v1"
    elif bad == "fake-target":
        q["reference"]["target_sha256"] = "f" * 64
    else:
        q["reference"][bad] = "f" * 64
    before = counts(h)
    assert post(h, q).status_code in {409, 422}
    assert counts(h) == before


@pytest.mark.parametrize("token", ["user", "member", "unknown", "source"])
def test_pause_templates_are_operator_only_no_ingest_or_user_grant(h, sandbox, token):
    target, _ = sandbox
    credential = {
        "user": h.token,
        "member": h.bob,
        "unknown": "unknown-fixture",
        "source": "ingest-fixture",
    }[token]
    before = counts(h)
    assert post(h, request(target), credential).status_code in {401, 403}
    assert counts(h) == before


def test_revocation_recheck_retains_same_unknown_holds_without_accounting(h, sandbox):
    target, _ = sandbox
    assert post(h, request(target)).status_code == 200
    assert membership(h).status_code == 200
    before = counts(h)
    assert post(h, request(target)).status_code in {403, 404, 409}
    assert counts(h) == before


@pytest.fixture
def original(h, sandbox):
    target, now = sandbox
    reader = remote(h, now)
    prepared = reader.prepare_member(target, current=lambda: None)  # explicit TEST original current
    graph, receipt, objects, calls = member_fixture(target, prepared)
    lock, held = threading.RLock(), threading.local()

    @contextmanager
    def lease(t):
        assert t is target
        with lock:
            held.active = True
            try:
                yield
            finally:
                held.active = False

    checks = []

    def current():
        assert held.active  # fixture, NOT actual native sole creator or fence
        checks.append(True)

    owner = OriginalSandboxMemberPreparation(
        target, reader, graph.upstream, creation_lease=lease, current=current
    )
    return owner, receipt, objects, calls, checks


def test_original_pause_receipt_repeated_current_is_same_lease_without_GPU_target(h, original):
    owner, receipt, _, calls, checks = original
    before = counts(h)
    owner.accept(receipt)
    assert owner.graph.receipt is not None and checks and calls
    assert not hasattr(owner.target, "allocation_id") and not hasattr(owner.target, "container_id")
    assert not hasattr(owner, "create") and not hasattr(owner, "release")
    with ThreadPoolExecutor(max_workers=4) as pool:
        assert list(pool.map(lambda _: owner.current(), range(8))) == [None] * 8
    assert counts(h) == before
    pin = owner.graph.receipt
    owner.accept(receipt)  # Exact metadata replay, same identity/current, no new native admission.
    assert owner.graph.receipt == pin and not owner.lost and counts(h) == before


def test_observed_Pod_requires_original_Run_receipt_no_re_admission(h, original):
    owner, _, _, _, _ = original
    before = counts(h)
    with pytest.raises(SandboxPreparationError):
        owner.observed_pod("original-pod")
    assert owner.lost and not owner.graph.attempted and owner.graph.receipt is None
    assert counts(h) == before


@pytest.mark.parametrize("change", [None, "name", "uid", "deleted", "revoked"])
def test_observed_Pod_rechecks_signed_Run_graph_and_current_central_no_accounting(
    h, original, change
):
    owner, receipt, objects, calls, _ = original
    owner.accept(receipt)
    pin = owner.graph.receipt
    before = counts(h)
    pod = next(v for v in objects.values() if v["kind"] == "Pod")
    name = "original-pod"
    if change == "name":
        name = "foreign"
    elif change == "uid":
        pod["metadata"]["uid"] = str(uuid4())
    elif change == "deleted":
        pod["metadata"]["deletionTimestamp"] = "2026-10-11T00:00:00Z"
    elif change == "revoked":
        assert membership(h).status_code == 200
        before = counts(h)  # Authorized revocation has its own required audit.
    prior = len(calls)
    if change is None:
        assert json.loads(owner.observed_pod(name))["metadata"]["uid"] == owner.target.pod_uid
        assert len(calls) > prior and not owner.lost
    else:
        with pytest.raises(SandboxPreparationError):
            owner.observed_pod(name)
        assert owner.lost
    assert owner.graph.receipt == pin and counts(h) == before


@pytest.mark.parametrize(
    "bad", ["kind", "CID", "pod", "runtime", "parent", "engine", "GPU", "hash", "missing"]
)
def test_pause_receipt_is_independent_closed_and_failure_consumes_attempt(original, bad):
    owner, receipt, _, _, _ = original
    good = deepcopy(receipt)
    key = {
        "kind": "kind",
        "CID": "container_id",
        "pod": "pod_uid",
        "runtime": "runtime",
        "parent": "sandbox_id",
        "engine": "container_name",
        "GPU": "allocation_id",
        "hash": "container_record_sha256",
        "missing": "sandbox_record_sha256",
    }[bad]
    if bad == "missing":
        receipt.pop(key)
    else:
        receipt[key] = "unapproved"
    with pytest.raises(SandboxPreparationError):
        owner.accept(receipt)
    assert owner.lost
    with pytest.raises(SandboxPreparationError):
        owner.accept(good)


def test_current_revocation_after_accept_keeps_receipt_and_budget_not_pause_execution(h, original):
    owner, receipt, _, _, _ = original
    owner.accept(receipt)
    pin = owner.graph.receipt
    assert membership(h).status_code == 200
    before = counts(h)
    with pytest.raises(SandboxPreparationError):
        owner.current()
    assert owner.graph.receipt == pin and owner.lost and counts(h) == before


def test_changed_actual_Pod_and_lost_reply_do_not_rebuild_pause_or_adopt_new_identity(original):
    owner, receipt, objects, _, _ = original
    owner.accept(receipt)
    pin = owner.graph.receipt
    pod = next(v for v in objects.values() if v["kind"] == "Pod")
    pod["metadata"]["uid"] = str(uuid4())
    with pytest.raises(SandboxPreparationError):
        owner.current()
    assert owner.graph.receipt == pin and owner.lost


class MutatedResponse(APITransport):
    def __init__(self, client, change):
        super().__init__(client)
        self.change = change

    def open(self, request, timeout):
        body = json.loads(super().open(request, timeout).read())
        self.change(body)
        return io.BytesIO(json.dumps(body).encode())


@pytest.mark.parametrize(
    "bad", ["hash", "profile", "target", "member", "ceiling", "stale", "allocation"]
)
def test_substituted_stale_or_GPU_grant_response_is_never_pause_preparation(h, sandbox, bad):
    target, now = sandbox

    def change(body):
        if bad == "hash":
            body["request_sha256"] = "f" * 64
        elif bad == "profile":
            body["profile"] = "gpu-platform-runtime-member-preparation/v1"
        elif bad == "target":
            body["target_sha256"] = "f" * 64
        elif bad == "member":
            body["member"]["lws_uid"] = str(uuid4())
            body["member"]["template_sha256"] = "f" * 64
        elif bad == "ceiling":
            body["execution_enabled"] = True
        elif bad == "stale":
            body["observed_at"] = (now - timedelta(seconds=30)).isoformat()
        else:
            body["allocation_id"] = str(uuid4())

    before = counts(h)
    with pytest.raises(RuntimePermissionError):
        remote(h, now, MutatedResponse(h.client, change)).prepare_member(
            target, current=lambda: None
        )
    assert counts(h) == before


def test_original_custody_rechecked_after_IO_and_reply_loss_is_not_cached(h, sandbox):
    target, now = sandbox
    calls = []

    def current():
        calls.append(True)
        if len(calls) == 2:
            raise ValueError("TEST custody changed")

    with pytest.raises(RuntimePermissionError):
        remote(h, now).prepare_member(target, current=current)
    assert calls == [True, True]


def test_pause_graph_cannot_be_used_as_GPU_original_member(original):
    owner, receipt, _, _, _ = original
    foreign = receipt | {"kind": "container", "container_name": "engine", "sandbox_id": "f" * 64}
    with pytest.raises(RuntimeMemberError):
        owner.graph.accept(foreign)


def test_reply_loss_keeps_original_receipt_and_never_retries_preparation(h, original):
    owner, receipt, _, _, _ = original
    owner.accept(receipt)
    pin, attempts = owner.graph.receipt, []

    def lost(*_):
        attempts.append(True)
        raise TimeoutError("TEST reply lost AFTER central request")

    owner.remote.transport.request = lost
    before = counts(h)
    with pytest.raises(SandboxPreparationError):
        owner.current()
    with pytest.raises(SandboxPreparationError):
        owner.current()
    assert owner.lost and owner.graph.receipt == pin and attempts == [True]
    assert counts(h) == before


def test_two_original_accepts_replay_one_identity_attempt_not_two_native_admissions(original):
    owner, receipt, _, _, _ = original

    def accept(_):
        try:
            owner.accept(receipt)
            return "prepared"
        except SandboxPreparationError:
            return "rejected"

    with ThreadPoolExecutor(max_workers=2) as pool:
        result = list(pool.map(accept, range(2)))
    assert result == ["prepared", "prepared"]
    assert owner.graph.attempted and owner.graph.receipt and not owner.lost


@pytest.mark.parametrize(
    "field", ["container_id", "container_record_sha256", "sandbox_record_sha256"]
)
def test_replay_cannot_replace_accepted_CID_or_original_record_and_retains_budget(
    h, original, field
):
    owner, receipt, _, _, _ = original
    owner.accept(receipt)
    pin, before = owner.graph.receipt, counts(h)
    changed = receipt | {field: "f" * 64}
    with pytest.raises(SandboxPreparationError):
        owner.accept(changed)
    assert owner.lost and owner.graph.receipt == pin and counts(h) == before
    with pytest.raises(SandboxPreparationError):
        owner.accept(receipt)


def test_actual_API_restart_rechecks_saved_independent_target_no_native_recovery(h, sandbox):
    from fastapi.testclient import TestClient
    from gpu_platform.transport.api import create_app

    target, _ = sandbox
    body = target.record()
    body.pop("profile")
    body["binding"] = WorkloadBinding.model_validate(body["binding"])
    body["start_before"] = datetime.fromisoformat(body["start_before"])
    saved = SandboxMemberTarget(**body)
    assert saved == target and saved.sha256 == target.sha256
    before = counts(h)
    first = post(h, request(target)).json()
    with TestClient(
        create_app(h.service, h.db.run, "test-restart-cursor-secret-over-32-bytes")
    ) as client:
        reply = client.post(
            contract.PATH, json=request(saved), headers={"Authorization": "Bearer " + h.operator}
        )
        assert reply.status_code == 200, reply.text
        assert first["member"] == reply.json()["member"]
        assert first["request_sha256"] != reply.json()["request_sha256"]
        assert membership(h).status_code == 200
        frozen = counts(h)
        assert client.post(
            contract.PATH, json=request(saved), headers={"Authorization": "Bearer " + h.operator}
        ).status_code in {403, 404, 409}
    assert counts(h) == frozen and first["execution_enabled"] is False
    assert before["reservation"] == frozen["reservation"] and before["credit"] == frozen["credit"]


def test_stop_blocks_pause_new_preparation_without_force_releasing_original_group(h, sandbox):
    target, _ = sandbox
    first = post(h, request(target))
    assert first.status_code == 200
    deployment = first.json()["deployment_id"]
    current = h.client.get("/api/v1/serving-deployments/" + deployment, headers=h.headers).json()
    response = h.client.post(
        "/api/v1/serving-deployments/" + deployment + ":stop",
        json={"reason": "pause admission stop TEST"},
        headers={
            **h.headers,
            "If-Match": '"' + str(current["revision"]) + '"',
            "Idempotency-Key": "pause-stop",
        },
    )
    assert response.status_code == 200, response.text
    before = counts(h)
    assert post(h, request(target)).status_code == 409
    assert counts(h) == before


def test_reply_loss_latches_while_metadata_lock_is_held_before_competitor_enters(
    original, monkeypatch
):
    owner, receipt, _, _, _ = original
    owner.accept(receipt)
    entered, release, attempts = threading.Event(), threading.Event(), []
    original_set = OriginalSandboxMemberPreparation.__setattr__

    def setter(self, name, value):
        if self is owner and name == "lost" and value is True and not self.lost:
            entered.set()
            assert release.wait(5)
        original_set(self, name, value)

    monkeypatch.setattr(OriginalSandboxMemberPreparation, "__setattr__", setter)

    def lost(*_):
        attempts.append(True)
        raise TimeoutError("TEST original reply lost")

    owner.remote.transport.request = lost

    def current():
        with pytest.raises(SandboxPreparationError):
            owner.current()

    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(current)
        try:
            assert entered.wait(5)
            acquired = owner.mutex.acquire(blocking=False)
            if acquired:
                owner.mutex.release()
            assert not acquired  # Loss setter still owns exact metadata lock.
            second = pool.submit(current)
        finally:
            release.set()
        first.result()
        second.result()
    assert attempts == [True] and owner.lost and owner.graph.receipt
