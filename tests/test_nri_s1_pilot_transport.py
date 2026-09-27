"""Pinned pilot HTTPS transport verifies identity but never grants install authority."""

import hashlib
import io
import json
import subprocess
from uuid import uuid4

import pytest
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.nri_s1_dryrun import verify_pilot_admission
from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
from gpu_platform_agent.nri_s1_pilot_create import (
    _create_next_pilot_object as create_next_pilot_object,
)
from gpu_platform_agent.nri_s1_pilot_transport import (
    PilotKubernetesHTTPS,
    PilotTLSConfig,
)
from test_nri_s1_dryrun import AuthorizedPilotDryRunAPI
from test_nri_s1_pilot_create import SUBJECT, PilotCreateAPI
from test_nri_s1_preflight import PilotAPI, pilot_fixture


class Response(io.BytesIO):
    def __init__(self, value, status=200):
        super().__init__(b"" if value is None else json.dumps(value).encode())
        self.status = status


class TextResponse(io.BytesIO):
    def __init__(self, value):
        super().__init__(value.encode())
        self.status = 200


class LogOpener:
    def __init__(self, target):
        self.target = target
        self.calls = []

    def open(self, request, timeout):
        assert timeout == 5
        assert request.get_header("Authorization") == "Bearer scoped-pilot-token"
        path = request.full_url[len(self.target["server"].rstrip("/")) :]
        self.calls.append((request.method, path))
        return TextResponse("bounded smoke log\n")


class Opener:
    def __init__(self, target, api):
        self.target = target
        self.api = api
        self.calls = []
        self.drift_at = None
        self.delete_status = 202
        self.delete_body = {"apiVersion": "v1", "kind": "Status", "status": "Success"}

    def open(self, request, timeout):
        assert timeout == 5
        assert request.get_header("Authorization") == "Bearer scoped-pilot-token"
        assert request.full_url.startswith(self.target["server"])
        path = request.full_url[len(self.target["server"].rstrip("/")) :]
        self.calls.append((request.method, path))
        if self.drift_at == len(self.calls):
            self.api.node["status"]["nodeInfo"]["bootID"] = "changed-boot"
        if request.method == "DELETE":
            body = json.loads(request.data)
            assert body["preconditions"]["uid"]
            return Response(self.delete_body, self.delete_status)
        body = json.loads(request.data) if request.data is not None else None
        return Response(
            self.api.request(request.method, path, body)
            if body is not None
            else self.api.request(request.method, path)
        )


def tls_files(tmp_path):
    key, ca, token = (tmp_path / name for name in ("key.pem", "ca.pem", "token"))
    subprocess.run(
        [
            "openssl",
            "req",
            "-x509",
            "-newkey",
            "rsa:2048",
            "-nodes",
            "-days",
            "1",
            "-subj",
            "/CN=pilot.invalid",
            "-keyout",
            str(key),
            "-out",
            str(ca),
        ],
        check=True,
        capture_output=True,
        timeout=15,
    )
    token.write_text("scoped-pilot-token")
    token.chmod(0o600)
    return ca, token


def transport_fixture(tmp_path, api_class=PilotAPI):
    registered, target, items = pilot_fixture()
    ca, token = tls_files(tmp_path)
    target["ca_sha256"] = hashlib.sha256(ca.read_bytes()).hexdigest()
    config = PilotTLSConfig(target, ca_file=str(ca), token_file=str(token))
    transport = PilotKubernetesHTTPS(config)
    api = api_class(registered, target)
    opener = Opener(target, api)
    transport.http = opener
    return registered, target, items, ca, token, transport, opener


def test_exact_https_scope_verification_is_double_read_and_non_authoritative(tmp_path):
    registered, target, _, _, _, transport, opener = transport_fixture(tmp_path)
    assert transport.scope_verified is False
    with pytest.raises(ProtocolError, match="scope not verified"):
        transport.request("POST", "/api/v1/namespaces", {"kind": "Namespace"})
    with pytest.raises(ProtocolError, match="scope not verified"):
        transport.delete_with_status("/api/v1/namespaces/unsafe", {})
    assert opener.calls == []
    report = transport.verify_scope(registered)
    expected = [
        "/api/v1/namespaces/kube-system",
        "/api/v1/namespaces/" + target["system_namespace"],
        "/api/v1/namespaces/" + target["trial_namespace"],
        "/api/v1/nodes/" + target["node"],
    ] * 2
    assert opener.calls == [("GET", path) for path in expected]
    assert transport.scope_verified is True
    assert transport.scope == {key: target[key] for key in ("context", "server", "ca_sha256")}
    assert report["exact_identity_snapshot"] is True
    assert report["api_endpoint_and_ca_verified"] is True
    assert report["transport_scope_verified"] is True
    assert report["credential_subject_verified"] is False
    assert report["namespace_isolation_verified"] is False
    assert report["install_authorized"] is False
    assert "scoped-pilot-token" not in json.dumps(report)


@pytest.mark.parametrize("status,body", [(202, "Success"), (204, None)])
def test_delete_returns_actual_status_and_body_after_scope_verification(tmp_path, status, body):
    registered, _, _, _, _, transport, opener = transport_fixture(tmp_path)
    transport.verify_scope(registered)
    opener.delete_status = status
    opener.delete_body = (
        None if body is None else {"apiVersion": "v1", "kind": "Status", "status": body}
    )
    path = "/apis/batch/v1/namespaces/gpu-trial-pilot/jobs/cpu-canary1"
    actual_status, actual_body = transport.delete_with_status(
        path,
        {
            "apiVersion": "v1",
            "kind": "DeleteOptions",
            "preconditions": {"uid": "owned-uid"},
        },
    )
    assert actual_status == status
    assert (None if actual_body is None else actual_body["status"]) == body
    assert opener.calls[-1] == ("DELETE", path)


def test_identity_drift_or_private_token_failure_never_verifies_scope(tmp_path):
    registered, _, _, _, token, transport, opener = transport_fixture(tmp_path)
    opener.drift_at = 5
    with pytest.raises(ValueError, match="S1PilotNodeBootChanged"):
        transport.verify_scope(registered)
    assert transport.scope_verified is False

    opener.drift_at = None
    token.chmod(0o644)
    with pytest.raises(ProtocolError, match="owner-only"):
        transport.verify_scope(registered)
    assert transport.scope_verified is False


def test_target_endpoint_and_ca_inputs_fail_closed_before_api_contact(tmp_path):
    registered, target, _, ca, token, _, _ = transport_fixture(tmp_path)
    with pytest.raises(ProtocolError, match="credential files"):
        PilotTLSConfig(target, ca_file="relative-ca.pem", token_file=str(token))
    bad = dict(target)
    bad["server"] = "http://pilot.invalid"
    with pytest.raises(ProtocolError, match="target"):
        PilotTLSConfig(bad, ca_file=str(ca), token_file=str(token))

    alias = tmp_path / "ca-link.pem"
    alias.symlink_to(ca)
    config = PilotTLSConfig(target, ca_file=str(alias), token_file=str(token))
    with pytest.raises(ProtocolError, match="unavailable"):
        PilotKubernetesHTTPS(config)

    config = PilotTLSConfig(target, ca_file=str(ca), token_file=str(token))
    target["node"] = "replacement-node"
    transport = PilotKubernetesHTTPS(config)
    assert transport.target["node"] != target["node"]
    assert transport.scope_verified is False
    assert registered["registration"]["scope"]["node_uid"] == transport.target["node_uid"]


def test_scoped_logs_require_verified_transport_and_pinned_namespace(tmp_path):
    _, target, _, _, _, transport, _ = transport_fixture(tmp_path)
    opener = LogOpener(target)
    transport.http = opener
    with pytest.raises(ProtocolError, match="log scope"):
        transport.logs_scoped(target["trial_namespace"], "nri-image-smoke-v0215", "smoke")
    transport.scope_verified = True
    assert (
        transport.logs_scoped(target["trial_namespace"], "nri-image-smoke-v0215", "smoke")
        == "bounded smoke log\n"
    )
    assert opener.calls == [
        (
            "GET",
            "/api/v1/namespaces/"
            + target["trial_namespace"]
            + "/pods/nri-image-smoke-v0215/log?container=smoke&limitBytes=65536",
        )
    ]
    with pytest.raises(ProtocolError, match="log scope"):
        transport.logs_scoped("other", "nri-image-smoke-v0215", "smoke")


def test_verified_transport_drives_existing_durable_create_port(tmp_path):
    registered, target, items, _, _, transport, opener = transport_fixture(tmp_path, PilotCreateAPI)
    directory = tmp_path / "install"
    directory.mkdir(mode=0o700)
    journal = S1InstallJournal(directory, registered, items, str(uuid4()), pilot_target=target)
    try:
        transport.verify_scope(registered)
        first = journal.items[0]
        report = create_next_pilot_object(transport, journal, first, expected_subject=SUBJECT)
        assert journal.snapshot()["created_responses"] == 1
        assert report["uid"] == journal.create_progress()["created"][0]["uid"]
        assert report["pilot_install_complete"] is False
        assert any(method == "POST" for method, _ in opener.calls)
    finally:
        journal.close()


def test_verified_https_transport_drives_current_authority_admission_only(tmp_path):
    registered, target, items, _, _, transport, opener = transport_fixture(
        tmp_path, AuthorizedPilotDryRunAPI
    )
    transport.verify_scope(registered)
    report = verify_pilot_admission(transport, registered, items, target, expected_subject=SUBJECT)
    assert report["all_eight_individual_dry_runs_passed"] is True
    assert report["current_create_access_verified"] is True
    assert report["actual_create_issued"] is False
    assert report["install_authorized"] is False
    assert len([path for method, path in opener.calls if "dryRun=All" in path]) == 8
