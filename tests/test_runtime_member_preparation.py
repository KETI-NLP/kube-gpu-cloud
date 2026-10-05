"""Actual API/auth/fresh /tmp PG preparation; no actual Pod/CID/GPU authority."""

import io
import json
from dataclasses import replace
from datetime import timedelta
from uuid import uuid4

import pytest
import test_runtime_permission_api as f
from gpu_platform_agent.authority_relay import AuthorityRemote
from gpu_platform_agent.runtime_permission_reader import (
    RuntimePermissionError,
    RuntimePermissionRemote,
    binding_reference,
)
from gpu_platform_evidence import runtime_member_preparation as contract
from gpu_platform_evidence import runtime_permissions as permission
from test_administration import membership
from test_runtime_allocation_head_api import APITransport

target = f.target
metered_user = f.metered_user


@pytest.fixture
def pending(target):
    return replace(target, allocation_binding_profile="intent-v2", spec_sha256="0" * 64)


def request(target):
    return {
        "profile": contract.PROFILE,
        "nonce": str(uuid4()),
        "reference": binding_reference(target),
        "operation": "create",
        "phase": "NewAdmission",
    }


def post(h, value, token=None):
    return h.client.post(
        contract.PATH, json=value, headers={"Authorization": "Bearer " + (token or h.operator)}
    )


@pytest.mark.parametrize("rank", [0, 1])
def test_original_central_rank_template_LWS_UID_before_bundle_has_no_authority_or_writes(
    h, pending, rank, monkeypatch
):
    from gpu_platform.adapters.postgres.serving_groups import ServingGroups

    def no_ready_graph(*_):
        raise AssertionError("Ready/CID graph must not be a pre-Create dependency")

    monkeypatch.setattr(ServingGroups, "last_observation", no_ready_graph)
    value = request(replace(pending, rank=rank))
    before = f.counts(h)
    response = post(h, value)
    assert response.status_code == 200, response.text
    result = contract.response(response.json(), value)
    assert result["member"]["node"]["rank"] == rank
    template = result["member"]["template"]
    assert template["spec"]["containers"][0]["name"] == "engine"
    assert template["metadata"]["labels"]["gpu-platform.dev/role"] == (
        "leader" if rank == 0 else "worker"
    )
    assert all(result[k] is False for k in permission.CEILING)
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["pragma"] == "no-cache"
    assert f.counts(h) == before


@pytest.mark.parametrize("token", ["user", "member", "source", "unknown"])
def test_no_user_member_or_ingest_credential_reads_private_template(h, pending, token):
    credential = {
        "user": h.token,
        "member": h.bob,
        "source": "source-fixture",
        "unknown": "unknown-fixture",
    }[token]
    before = f.counts(h)
    response = post(h, request(pending), credential)
    assert response.status_code in {401, 403}
    assert response.headers["cache-control"] == "no-store"
    assert f.counts(h) == before


@pytest.mark.parametrize(
    "bad", ["owned", "operation", "custody", "extra", "legacy", "spec", "nonce", "half-program"]
)
def test_enrollment_preparation_request_is_closed_pending_only(h, pending, bad):
    value = request(pending)
    if bad == "owned":
        value["phase"] = "Owned"
    elif bad == "operation":
        value["operation"] = "start"
    elif bad == "custody":
        value["reference"]["custody_sha256"] = "a" * 64
    elif bad == "extra":
        value["member_enrollment_authorized"] = True
    elif bad == "legacy":
        value["reference"].pop("allocation_binding_profile")
    elif bad == "spec":
        value["reference"]["spec_sha256"] = "a" * 64
    elif bad == "nonce":
        value["nonce"] = "not-uuid"
    else:
        value["reference"]["program_intent_sha256"] = "a" * 64
    before = f.counts(h)
    response = post(h, value)
    assert response.status_code == 422
    assert response.headers["cache-control"] == "no-store"
    assert f.counts(h) == before


def test_current_user_revocation_blocks_preparation_without_releasing_original_holds(h, pending):
    assert post(h, request(pending)).status_code == 200
    assert membership(h).status_code == 200
    before = f.counts(h)
    assert post(h, request(pending)).status_code in {403, 404, 409}
    assert f.counts(h) == before


class Hook(APITransport):
    def __init__(self, client, change):
        super().__init__(client)
        self.change = change

    def open(self, request, timeout):
        body = json.loads(super().open(request, timeout).read())
        self.change(body)
        return io.BytesIO(json.dumps(body).encode())


def remote(h, fixture, transport=None):
    return RuntimePermissionRemote(
        AuthorityRemote(
            "allocation", "http://127.0.0.1", h.operator, opener=transport or APITransport(h.client)
        ),
        clock=lambda: fixture["now"],
    )


def test_remote_brackets_real_API_and_returns_immutable_original_preparation_without_cache(
    h, pending, metered_user
):
    transport = APITransport(h.client)
    reader, calls = remote(h, metered_user, transport), []

    def current():
        calls.append(True)  # Explicit current fixture, not native authority.

    first = reader.prepare_member(pending, current=current)
    assert repr(first) == "PreparedRuntimeMember()" and calls == [True, True]
    changed = first.record()
    changed["template"]["spec"].clear()
    assert first.record()["template"]["spec"]
    second = reader.prepare_member(pending, current=current)
    assert second == first and len(transport.calls) == 2 and len(calls) == 4


@pytest.mark.parametrize(
    "bad",
    [
        "hash",
        "binding",
        "group",
        "rank",
        "template",
        "runtime",
        "ceiling",
        "extra",
        "stale",
        "namespace",
    ],
)
def test_remote_malformed_substituted_or_stale_policy_never_becomes_member_grant(
    h, pending, metered_user, bad
):
    def change(body):
        if bad == "hash":
            body["request_sha256"] = "f" * 64
        elif bad == "binding":
            body["binding_sha256"] = "f" * 64
        elif bad == "group":
            body["member"]["group_id"] = str(uuid4())
        elif bad == "rank":
            body["member"]["node"]["rank"] = 1
        elif bad == "template":
            body["member"]["template"]["spec"].clear()
        elif bad == "runtime":
            body["member"]["runtime_class"] = {"handler": "untrusted"}
        elif bad == "ceiling":
            body["execution_enabled"] = True
        elif bad == "extra":
            body["member"]["approved_CID"] = pending.container_id
        elif bad == "namespace":
            body["member"]["namespace"]["name"] = "foreign"
        else:
            body["observed_at"] = (metered_user["now"] - timedelta(seconds=30)).isoformat()

    before = f.counts(h)
    reader = remote(h, metered_user, Hook(h.client, change))
    with pytest.raises(RuntimePermissionError, match="^RuntimePermissionUnavailable$"):
        reader.prepare_member(pending, current=lambda: None)
    assert f.counts(h) == before


def test_original_current_is_rechecked_after_network_before_preparation_returns(
    h, pending, metered_user
):
    calls = []

    def current():
        calls.append(True)
        if len(calls) == 2:
            raise ValueError("original custody changed during I/O")

    with pytest.raises(RuntimePermissionError, match="^RuntimePermissionUnavailable$"):
        remote(h, metered_user).prepare_member(pending, current=current)
    assert calls == [True, True]
