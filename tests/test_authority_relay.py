import json
from pathlib import Path

import pytest
from gpu_platform_agent.authority_relay import AuthorityRemote, read_registration, read_token
from gpu_platform_evidence import canonical


class Response:
    def __init__(self, value):
        self.value = canonical(value)

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return None

    def read(self, maximum):
        assert maximum == 1024 * 1024 + 1
        return self.value


class Opener:
    def __init__(self, values):
        self.values = list(values)
        self.requests = []

    def open(self, request, timeout):
        assert timeout == 10
        self.requests.append(request)
        return Response(self.values.pop(0))


def test_private_relay_uses_exact_origin_paths_headers_and_domains():
    opener = Opener(
        [
            {"items": []},
            {"session_id": "session"},
            {"id": "receipt"},
            {"decision": "Accepted"},
        ]
    )
    remote = AuthorityRemote("allocation", "http://127.0.0.1:8443/", "private-token", opener=opener)
    assert remote.list_sessions() == {"items": []}
    assert remote.get_session("session") == {"session_id": "session"}
    assert remote.get_receipt("session", 1) == {"id": "receipt"}
    assert remote.append_snapshot({"body": {}, "signature": "a" * 128}) == {"decision": "Accepted"}
    assert [request.full_url for request in opener.requests] == [
        "http://127.0.0.1:8443/internal/v1/allocation-authority-sessions",
        "http://127.0.0.1:8443/internal/v1/allocation-authority-sessions/session",
        "http://127.0.0.1:8443/internal/v1/allocation-authority-sessions/session/receipts/1",
        "http://127.0.0.1:8443/internal/v1/allocation-authority-snapshots",
    ]
    assert all(
        request.get_header("Authorization") == "Bearer private-token" for request in opener.requests
    )
    with pytest.raises(ValueError, match="AuthorityDomainMismatch"):
        remote.append_fact({})


@pytest.mark.parametrize(
    "server,kwargs",
    [
        ("http://example.test", {}),
        ("https://example.test", {}),
        ("http://user@127.0.0.1", {}),
        ("http://127.0.0.1/path", {}),
        ("http://127.0.0.1", {"ca_file": "/tmp/no", "ca_sha256": "0" * 64}),
    ],
)
def test_private_relay_rejects_unpinned_or_ambiguous_origins(server, kwargs):
    with pytest.raises(ValueError):
        AuthorityRemote("allocation", server, "token", opener=Opener([]), **kwargs)


def test_registration_is_canonical_and_token_is_owner_private(tmp_path):
    registration = tmp_path / "registration.json"
    registration.write_bytes(canonical({"registration": {"source_id": "source"}}))
    registration.chmod(0o644)
    assert read_registration(registration)["registration"]["source_id"] == "source"
    registration.write_text(json.dumps({"registration": {"source_id": "source"}}, indent=2))
    with pytest.raises(ValueError, match="Canonical"):
        read_registration(registration)

    token = tmp_path / "token"
    token.write_text("secret-token\n")
    token.chmod(0o600)
    assert read_token(token) == "secret-token"
    token.chmod(0o640)
    with pytest.raises(ValueError, match="Private"):
        read_token(token)

    relative = Path("relative-token")
    with pytest.raises(ValueError, match="Absolute"):
        read_token(relative)


def test_management_headers_are_closed_and_exact():
    opener = Opener([{"revision": 1}])
    remote = AuthorityRemote("allocation", "http://127.0.0.1", "operator", opener=opener)
    assert remote.register_source({"registration": {}}, 0, "material-123") == {"revision": 1}
    request = opener.requests[0]
    assert request.full_url == "http://127.0.0.1/api/v1/allocation-authority-sources"
    assert request.get_header("If-match") == '"0"'
    assert request.get_header("Idempotency-key") == "material-123"
    assert request.get_header("Authorization") == "Bearer operator"


@pytest.mark.parametrize(
    "revision,key",
    [
        (True, "k"),
        (-1, "k"),
        (10**18, "k"),
        (0, ""),
        (0, "x" * 129),
        (0, "x\r\nHost: evil"),
        (0, "x y"),
        (0, "한글"),
    ],
)
def test_management_header_injection_is_rejected(revision, key):
    opener = Opener([])
    remote = AuthorityRemote("allocation", "http://127.0.0.1", "operator", opener=opener)
    with pytest.raises(ValueError, match="AuthorityManagementRejected"):
        remote.register_source({}, revision, key)
    assert opener.requests == []


def test_management_cannot_supply_headers_to_intake_or_get():
    remote = AuthorityRemote("allocation", "http://127.0.0.1", "operator", opener=Opener([]))
    for path, body in [
        ("/internal/v1/allocation-authority-snapshots", {}),
        ("/api/v1/allocation-authority-sources", None),
    ]:
        with pytest.raises(ValueError, match="AuthorityManagementRejected"):
            remote.request(path, body, management=(0, "k"))
