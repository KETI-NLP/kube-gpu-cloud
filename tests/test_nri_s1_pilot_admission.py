"""Pilot admission CLI composition remains dry-run-only and private-input-bound."""

import hashlib
import json
from uuid import uuid4

import pytest
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.nri_s1_pilot_admission import (
    CONTRACT,
    run_pilot_admission,
)
from gpu_platform_agent.nri_s1_pilot_transport import PilotTLSConfig
from test_nri_s1_dryrun import SUBJECT, AuthorizedPilotDryRunAPI
from test_nri_s1_preflight import pilot_fixture
from test_nri_s1_review import CPU_IMAGE, IMAGE


class AdmissionAPI(AuthorizedPilotDryRunAPI):
    def verify_scope(self, registered):
        assert registered["registration"]["scope"]["cluster_uid"] == self.target_cluster_uid
        return {
            "transport_scope_verified": True,
            "exact_identity_snapshot": True,
            "api_endpoint_and_ca_verified": True,
            "credential_subject_verified": False,
            "namespace_isolation_verified": False,
            "install_authorized": False,
        }


class Factory:
    def __init__(self, registered):
        self.registered = registered
        self.calls = []
        self.api = None

    def __call__(self, config):
        assert isinstance(config, PilotTLSConfig)
        self.calls.append(config)
        self.api = AdmissionAPI(self.registered, config.target)
        self.api.target_cluster_uid = config.target["cluster_uid"]
        return self.api


def private(path, value):
    path.write_text(json.dumps(value))
    path.chmod(0o600)
    return str(path)


def fixture(tmp_path):
    registered, target, _ = pilot_fixture()
    ca = tmp_path / "ca.pem"
    token = tmp_path / "token"
    ca.write_text("synthetic public CA")
    token.write_text("synthetic-private-token")
    token.chmod(0o600)
    target["ca_sha256"] = hashlib.sha256(ca.read_bytes()).hexdigest()
    source = private(tmp_path / "registration.json", registered)
    target_file = private(tmp_path / "target.json", target)
    factory = Factory(registered)
    options = {
        "ca_file": str(ca),
        "token_file": str(token),
        "observer_image": IMAGE,
        "cpu_image": CPU_IMAGE,
        "expected_subject": SUBJECT,
        "attempt_id": str(uuid4()),
        "receipt_file": str(tmp_path / "admission-receipt.json"),
        "transport_factory": factory,
    }
    return registered, target, source, target_file, options, factory


def test_private_cli_composition_verifies_scope_authority_and_eight_dry_runs(tmp_path):
    _, _, source, target_file, options, factory = fixture(tmp_path)
    report = run_pilot_admission(source, target_file, **options)
    assert report["contract"] == CONTRACT
    assert report["registration_digest"]
    assert report["dry_run_request_count"] == 8
    assert report["transport"]["transport_scope_verified"] is True
    assert report["admission"]["all_eight_individual_dry_runs_passed"] is True
    assert report["admission"]["credential_subject_verified"] is True
    assert report["actual_create_issued"] is False
    assert report["generated_uids_recorded"] is False
    assert report["host_or_gpu_state_verified"] is False
    assert report["central_accounting_touched"] is False
    assert report["install_authorized"] is False
    assert report["admission_receipt"]["durable"] is True
    receipt = tmp_path / "admission-receipt.json"
    assert receipt.stat().st_mode & 0o777 == 0o600
    assert hashlib.sha256(receipt.read_bytes()).hexdigest() == report["admission_receipt"]["sha256"]
    assert len(factory.calls) == 1
    assert factory.api.authority_checks == 8
    assert len(factory.api.responses) == 8
    assert not factory.api.conflicts
    assert "synthetic-private-token" not in json.dumps(report)
    assert all(response["metadata"]["uid"] not in str(report) for response in factory.api.responses)


@pytest.mark.parametrize("fault", ["registration_mode", "target_duplicate", "subject", "image"])
def test_invalid_private_inputs_fail_before_transport_or_api_contact(tmp_path, fault):
    _, _, source, target_file, options, factory = fixture(tmp_path)
    if fault == "registration_mode":
        (tmp_path / "registration.json").chmod(0o644)
    elif fault == "target_duplicate":
        raw = (tmp_path / "target.json").read_text()
        (tmp_path / "target.json").write_text(raw[:-1] + ',"node":"duplicate"}')
    elif fault == "subject":
        options["expected_subject"] = " subject"
    else:
        options["observer_image"] = "observer:latest"
    with pytest.raises((ProtocolError, ValueError)):
        run_pilot_admission(source, target_file, **options)
    assert factory.calls == []


def test_target_and_registration_scope_mismatch_fails_before_factory(tmp_path):
    registered, target, source, _, options, factory = fixture(tmp_path)
    target["node_uid"] = "00000000-0000-4000-8000-000000000001"
    target_file = private(tmp_path / "changed-target.json", target)
    assert target["node_uid"] != registered["registration"]["scope"]["node_uid"]
    with pytest.raises(ValueError, match="S1PilotRegistrationScopeMismatch"):
        run_pilot_admission(source, target_file, **options)
    assert factory.calls == []
