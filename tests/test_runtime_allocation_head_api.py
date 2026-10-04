"""Fresh /tmp PostgreSQL + real API auth/intake; not actual pilot authority."""

import copy
import hashlib
import io
import urllib.error
from dataclasses import replace
from datetime import timedelta
from uuid import uuid4

import pytest
import test_scoped_runtime_guard as guard_fixture
import test_user_serving_metering as metering_fixture
from gpu_platform_agent.allocation_outbox import AllocationOutbox
from gpu_platform_agent.authority_relay import AuthorityRemote
from gpu_platform_agent.runtime_allocation_head import (
    AllocationHeadError,
    RuntimeAllocationHeadReader,
)
from gpu_platform_evidence import digest
from gpu_platform_evidence.allocation_authority import signed
from test_allocation_authority_provider import source_registration
from test_authority_source_transport import management_headers, source_headers
from test_quota_accounting import query
from test_workload_compiler import NOW

target = guard_fixture.target
metered_user = metering_fixture.metered_user


class APITransport:
    """urllib port -> actual TestClient/API/UoW; no independent fake source engine."""

    def __init__(self, client):
        self.client, self.calls = client, []

    def open(self, request, timeout):
        self.calls.append((request.get_method(), request.full_url))
        response = self.client.request(
            request.get_method(),
            request.full_url,
            content=request.data,
            headers=dict(request.header_items()),
        )
        if response.status_code >= 400:
            raise urllib.error.HTTPError(request.full_url, response.status_code, "API", {}, None)
        return io.BytesIO(response.content)


@pytest.fixture
def setup(h, metered_user, target, tmp_path):
    f = metered_user
    target = replace(
        target,
        group_id=str(f["group"]["id"]),
        binding=target.binding.model_copy(update={"attempt_id": f["group"]["attempt_id"]}),
    )
    key, registered = source_registration(target.scope.node_uid, target.boot_id)
    registered["registration"]["scope"]["cluster_uid"] = target.scope.cluster_uid
    credential = "local-allocation-test-" + uuid4().hex
    body = {
        "project_id": h.project,
        "registration": registered,
        "token_hash": hashlib.sha256(credential.encode()).hexdigest(),
        "reason": "local CPU proof",
    }
    response = h.client.post(
        "/api/v1/allocation-authority-sources",
        json=body,
        headers=management_headers(h, "reader-source-register"),
    )
    assert response.status_code == 200
    value = {
        "schema": "allocation-authority-snapshot-v1",
        "session_id": str(uuid4()),
        "sequence": 1,
        "previous_hash": "0" * 64,
        "observed_at": NOW.isoformat(),
        "allocation": {
            "rank": target.rank,
            "allocation_id": target.allocation_id,
            "generation": target.generation,
            "group_id": target.group_id,
            "attempt_id": str(target.binding.attempt_id),
            "node_uid": target.scope.node_uid,
            "boot_id": target.boot_id,
            "pod_uid": target.pod_uid,
            "container_id": target.container_id,
            "device_uuids": registered["registration"]["devices"],
            "gpu": 1,
            "cpu": 250,
            "memory": 268435456,
            "started_at": NOW.isoformat(),
            "ended_at": None,
        },
        "accounting_eligible": False,
        "release_verified": False,
        "execution_enabled": False,
    }
    target = replace(target, allocation_sha256=digest(value["allocation"]))
    transport = APITransport(h.client)
    remote = AuthorityRemote("allocation", "http://127.0.0.1", credential, opener=transport)
    box = AllocationOutbox(tmp_path / "outbox", registered, key)
    box.append(value)
    assert box.flush(remote)["delivered"] == 1
    reader = RuntimeAllocationHeadReader(
        box,
        remote,
        target,
        registration_sha256=digest(registered),
        session_id=value["session_id"],
        max_age=timedelta(seconds=30),
        clock=lambda: NOW,
    )
    transport.calls.clear()
    try:
        yield target, box, remote, reader, value, key, registered, credential, transport, h
    finally:
        box.close()


def test_closed_current_source_head_receipt_via_real_API_auth_and_existing_SQL(setup):
    target, box, _, reader, value, _, _, _, transport, h = setup
    head = reader.inspect(target)
    assert head.sequence == 1 and head.snapshot_sha256 == digest(value)
    assert len(transport.calls) == 5 and all(method == "GET" for method, _ in transport.calls)
    assert box.status()["acknowledged"] == 1
    assert query(h, "SELECT count(*) n FROM control.allocation_authority_snapshots")[0]["n"] == 1
    assert query(h, "SELECT count(*) n FROM control.serving_usage_reports")[0]["n"] == 0


@pytest.mark.parametrize("mode", ["revoke", "rotate"])
def test_current_API_authority_revoke_and_rotate_reject_old_head_and_preserve_raw(setup, mode):
    target, box, _, reader, _, _, registered, _, _, h = setup
    sid = registered["registration"]["source_id"]
    if mode == "revoke":
        response = h.client.post(
            f"/api/v1/allocation-authority-sources/{sid}:revoke",
            json={"project_id": h.project, "reason": "retire local source"},
            headers=management_headers(h, "reader-source-revoke", 1),
        )
    else:
        _, rotated = source_registration(target.scope.node_uid, target.boot_id)
        rotated["registration"].update(source_id=sid, revision=2)
        rotated["registration"]["scope"]["cluster_uid"] = target.scope.cluster_uid
        response = h.client.post(
            "/api/v1/allocation-authority-sources",
            json={
                "project_id": h.project,
                "registration": rotated,
                "token_hash": hashlib.sha256(uuid4().hex.encode()).hexdigest(),
                "reason": "rotate local source",
            },
            headers=management_headers(h, "reader-source-rotate", 1),
        )
    assert response.status_code == 200
    with pytest.raises(AllocationHeadError, match="^RuntimeAllocationHeadRejected$"):
        reader.inspect(target)
    assert not box.status()["quarantined"]
    assert query(h, "SELECT count(*) n FROM control.allocation_authority_snapshots")[0]["n"] == 1


def test_current_central_head_ahead_of_restored_local_prefix_cannot_be_rebased(setup, tmp_path):
    target, box, remote, reader, value, key, registered, _, _, _ = setup
    backup = AllocationOutbox(tmp_path / "retained-prefix", registered, key)
    try:
        backup.append(value)
        backup.flush(remote)
        second = copy.deepcopy(value)
        second.update(sequence=2, previous_hash=digest(value))
        box.append(second)
        box.flush(remote)
        assert reader.inspect(target).sequence == 2
        old_reader = RuntimeAllocationHeadReader(
            backup,
            remote,
            target,
            registration_sha256=digest(registered),
            session_id=value["session_id"],
            max_age=timedelta(seconds=30),
            clock=lambda: NOW,
        )
        with pytest.raises(AllocationHeadError):
            old_reader.inspect(target)
        assert backup.status()["retained"] == 1 and backup.status()["acknowledged"] == 1
    finally:
        backup.close()


def test_central_gap_is_preserved_and_cannot_be_repaired_by_head_reader(setup):
    target, box, remote, reader, value, key, registered, credential, _, h = setup
    third = copy.deepcopy(value)
    third.update(sequence=3, previous_hash="f" * 64)
    response = h.client.post(
        "/internal/v1/allocation-authority-snapshots",
        json=signed(key, registered, third),
        headers=source_headers(credential),
    )
    assert response.status_code == 200 and response.json()["decision"] == "Gap"
    with pytest.raises(AllocationHeadError):
        reader.inspect(target)
    assert remote.get_session(value["session_id"])["state"] == "Gap"
    assert box.status()["acknowledged"] == 1 and box.status()["retained"] == 1


@pytest.mark.parametrize(
    "raw",
    [
        b'{"items":[],"items":[]}',
        b'{"items":NaN}',
        b'{"items":Infinity}',
    ],
)
def test_authority_transport_uses_shared_strict_JSON_before_currentness(raw):
    class Transport:
        def open(self, _request, timeout):
            return io.BytesIO(raw)

    remote = AuthorityRemote("allocation", "http://127.0.0.1", "test-only", opener=Transport())
    with pytest.raises(RuntimeError, match="^InvalidAuthorityResponse$"):
        remote.list_sessions()
