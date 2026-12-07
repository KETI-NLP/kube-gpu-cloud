"""Exercise byte-preserving scoped replay against the real intake and Postgres."""

import hashlib
import runpy
from pathlib import Path
from uuid import uuid4

import pytest
from gpu_platform_agent.authority_relay import AuthorityRemote
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.allocation_authority import signed as sign_snapshot
from gpu_platform_evidence.release_authority import signed as sign_fact
from test_allocation_authority_provider import snapshot, source_registration
from test_authority_source_transport import management_headers
from test_release_authority import allocation, release_fact
from test_release_authority import source_registration as release_registration
from test_user_serving_metering import metered_user  # noqa: F401

relay = runpy.run_path(
    str(Path(__file__).resolve().parents[1] / "deploy/authority-outbox-review/relay.py")
)["relay_originals"]


@pytest.mark.parametrize("kind", ["allocation", "release"])
def test_scoped_delivery_restarts_after_lost_response(h, metered_user, monkeypatch, kind):  # noqa: F811
    f = metered_user
    if kind == "allocation":
        key, registered = source_registration(str(uuid4()), str(uuid4()))
        registered["registration"]["scope"]["cluster_uid"] = f["binding"]["cluster_uid"]
        item = snapshot(f, registered)
        envelope = sign_snapshot(key, registered, item)
    else:
        key, registered = release_registration(f, "physical_release", 0)
        item = release_fact(f, registered, allocation(f, registered, 0))
        envelope = sign_fact(key, registered, item)
    r = registered["registration"]
    a = item["allocation"]
    scope = dict(
        kind=kind,
        sourceID=r["source_id"],
        epoch=r["epoch"],
        nodeUID=a["node_uid"],
        boot=a["boot_id"],
        group=a["group_id"],
        attempt=a["attempt_id"],
        rank=a["rank"],
        containerID=a["container_id"],
        podUID=a["pod_uid"],
        deviceUUID=a["device_uuids"][0],
        registrationSHA=digest(registered),
    )
    token = uuid4().hex
    response = h.client.post(
        f"/api/v1/{kind}-authority-sources",
        headers=management_headers(h, "enroll"),
        json={
            "project_id": h.project,
            "registration": registered,
            "token_hash": hashlib.sha256(token.encode()).hexdigest(),
            "reason": "test relay",
        },
    )
    assert response.status_code == 200
    posts = []

    class Transport(AuthorityRemote):
        def request(self, path, body=None):
            headers = {"Authorization": "Bearer " + token}
            if body is None:
                response = h.client.get(path, headers=headers)
                if response.status_code == 404:
                    return None
            else:
                posts.append(path)
                response = h.client.post(path, json=body, headers=headers)
            assert response.status_code == 200, response.text
            if body is not None and len(posts) == 1:
                raise OSError("response lost")
            return response.json()

    remote = Transport(kind, "http://localhost", token)
    records = [
        (item["session_id"], 1, canonical(item).decode(), canonical(envelope).decode(), None)
    ]

    def run(target=scope, rows=records):
        return relay(target, registered, rows, remote_factory=lambda _: remote)

    monkeypatch.setenv("RELAY_MODE", "deliver")
    assert run(rows=[])["relayState"] == "AwaitingSignedSource"
    with pytest.raises(ValueError, match="WorkloadIdentityChanged"):
        run(scope | {"podUID": str(uuid4())})
    with pytest.raises(ValueError, match="Signature"):
        invalid = envelope | {"signature": "0" * 128}
        run(rows=[(*records[0][:3], canonical(invalid).decode(), None)])
    assert not posts
    with pytest.raises(OSError, match="response lost"):
        run()
    assert run() == run() == {"relayState": "CentralReceiptsVerified", "centralReceiptsVerified": 1}
    assert len(posts) == 1
