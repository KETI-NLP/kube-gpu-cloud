"""Secure import dry-runs are current, secret-free, and durably one-shot."""

import base64
import copy
import json
import subprocess
import sys
from datetime import timedelta
from uuid import uuid4

import pytest
from gpu_platform_agent.kubernetes_http import KubernetesError
from test_nri_s1_secure_import_lifecycle import API, SUBJECT
from test_render_nri_s1_secure_import import NOW, options, private, target

from scripts import nri_s1_secure_import_dryrun as dryrun
from scripts import render_nri_s1_secure_import as renderer


def setup(tmp_path):
    tmp_path.mkdir(mode=0o700, parents=True, exist_ok=True)
    tmp_path.chmod(0o700)
    target_value = target()
    target_file = private(tmp_path / "target.json", json.dumps(target_value).encode())
    plan = tmp_path / "plan"
    renderer.write_plan(plan, renderer.render_plan(**options()), target=target_value)
    ca = private(tmp_path / "cluster-ca.pem", b"synthetic-ca")
    token = private(tmp_path / "token", b"synthetic-token\n")
    attempt = str(uuid4())
    receipt = tmp_path / "dryrun-receipt"
    return target_value, target_file, plan, ca, token, attempt, receipt


class DryRunAPI(API):
    def __init__(self, target_value):
        super().__init__(target_value)
        self.scope_verified = False
        self.dryrun_calls = []
        self.response_loss_kind = None
        self.response_mismatch_kind = None
        self.persist_kind = None
        self.drift_kind = None

    def request(self, method, path, body=None, *, patch=False):
        if method == "POST" and path.endswith(dryrun.DRY_RUN_QUERY):
            self.calls.append((method, path))
            self.dryrun_calls.append(body["kind"])
            if self.response_loss_kind == body["kind"]:
                raise OSError("simulated dry-run response loss")
            answer = copy.deepcopy(body)
            answer["metadata"]["uid"] = str(uuid4())
            answer["metadata"]["resourceVersion"] = "dry-run-only"
            if self.response_mismatch_kind == body["kind"]:
                answer["kind"] = "Pod"
            if self.persist_kind == body["kind"]:
                self.objects[dryrun._path(body)] = copy.deepcopy(answer)
            if self.drift_kind == body["kind"]:
                self.node["metadata"]["uid"] = str(uuid4())
            return answer
        return super().request(method, path, body, patch=patch)


def factory(api):
    return lambda _config: api


def run(values, api):
    target_value, target_file, plan, ca, token, attempt, receipt = values
    return dryrun.run_dryrun(
        receipt,
        plan,
        target_file,
        attempt,
        SUBJECT,
        ca_file=str(ca),
        token_file=str(token),
        now=NOW,
        transport_factory=factory(api),
    )


def verify(values):
    _target_value, target_file, plan, _ca, _token, attempt, receipt = values
    return dryrun.verify_receipt(receipt, plan, target_file, attempt, SUBJECT)


def test_four_dry_runs_are_current_nonpersistent_and_secret_free_across_restart(tmp_path):
    values = setup(tmp_path)
    api = DryRunAPI(values[0])
    summary = run(values, api)

    assert api.dryrun_calls == list(dryrun.KINDS)
    assert api.objects == {}
    assert summary == verify(values)
    assert summary["accepted_count"] == 4
    assert summary["server_dry_run_complete"] is True
    assert summary["secret_payload_request_may_have_been_issued"] is True
    assert summary["secret_payload_request_issued_verified"] is True
    assert summary["secret_payload_response_accepted"] is True
    assert summary["actual_create_issued"] is False
    raw = b"".join(row.read_bytes() for row in values[-1].iterdir())
    secret = b"a" * 64
    assert secret not in raw
    assert base64.b64encode(secret) not in raw
    assert all(
        "dryRun=All&fieldValidation=Strict" in path
        for method, path in api.calls
        if method == "POST" and "dryRun" in path
    )


@pytest.mark.parametrize("kind", dryrun.KINDS)
def test_response_loss_leaves_durable_unknown_and_never_retries_same_path(tmp_path, kind):
    values = setup(tmp_path)
    api = DryRunAPI(values[0])
    api.response_loss_kind = kind
    with pytest.raises(OSError, match="response loss"):
        run(values, api)
    status = verify(values)
    assert status["unknown_dry_run_outcome"] is True
    assert status["last_phase"] == "DryRunIntent"
    if kind == "Secret":
        assert status["secret_payload_request_may_have_been_issued"] is True
        assert status["secret_payload_request_issued_verified"] is False
    assert api.dryrun_calls.count(kind) == 1
    before = len(api.calls)
    with pytest.raises(ValueError, match="OutputExists"):
        run(values, api)
    assert len(api.calls) == before


@pytest.mark.parametrize(
    "fault,kind,message",
    [
        ("response_mismatch_kind", "Secret", "ResponseMismatch"),
        ("persist_kind", "NetworkPolicy", "ObjectPersisted"),
        ("drift_kind", "Pod", "TargetChanged"),
    ],
)
def test_response_persistence_and_target_faults_fail_closed(tmp_path, fault, kind, message):
    values = setup(tmp_path)
    api = DryRunAPI(values[0])
    setattr(api, fault, kind)
    with pytest.raises(ValueError, match=message):
        run(values, api)
    status = verify(values)
    assert status["server_dry_run_complete"] is False
    assert status["unknown_dry_run_outcome"] is True
    assert api.dryrun_calls.count(kind) == 1


@pytest.mark.parametrize("fault", ["subject", "access", "name"])
def test_current_subject_access_or_name_failure_stops_before_intent(tmp_path, fault):
    values = setup(tmp_path)
    api = DryRunAPI(values[0])
    if fault == "subject":
        api.subject = "changed-subject"
    elif fault == "access":
        api.allowed = False
    else:
        item = json.loads((values[2] / "01-ca.json").read_text())
        api.objects[dryrun._path(item)] = item
    with pytest.raises((ValueError, KubernetesError)):
        run(values, api)
    status = verify(values)
    assert status["accepted_count"] == 0
    assert status["unknown_dry_run_outcome"] is False
    assert not api.dryrun_calls


def test_plan_change_expiry_and_existing_output_fail_before_api_contact(tmp_path):
    values = setup(tmp_path)
    api = DryRunAPI(values[0])
    pod = values[2] / "04-pod.json"
    pod.write_bytes(pod.read_bytes() + b" ")
    with pytest.raises(ValueError, match="SecureImport"):
        run(values, api)
    assert api.calls == []
    assert not values[-1].exists()

    values = setup(tmp_path / "expired")
    api = DryRunAPI(values[0])
    with pytest.raises(ValueError, match="SecureImport"):
        dryrun.run_dryrun(
            values[-1],
            values[2],
            values[1],
            values[-2],
            SUBJECT,
            ca_file=str(values[3]),
            token_file=str(values[4]),
            now=NOW + timedelta(minutes=11),
            transport_factory=factory(api),
        )
    assert api.calls == []


def test_external_target_change_is_rejected_before_api_contact(tmp_path):
    values = setup(tmp_path)
    api = DryRunAPI(values[0])
    changed = json.loads(values[1].read_text())
    changed["boot_id"] = "00000000-0000-4000-8000-000000000001"
    values[1].write_text(json.dumps(changed))
    values[1].chmod(0o600)
    with pytest.raises(ValueError, match="PlanInvalid"):
        run(values, api)
    assert api.calls == []
    assert not values[-1].exists()


def test_receipt_tamper_extra_file_binding_and_noncanonical_event_are_rejected(tmp_path):
    values = setup(tmp_path)
    api = DryRunAPI(values[0])
    run(values, api)
    first = values[-1] / "01-prepared.json"
    first.write_text(json.dumps(json.loads(first.read_text()), indent=2))
    with pytest.raises(ValueError, match="ReceiptInvalid"):
        verify(values)

    values = setup(tmp_path / "extra")
    run(values, DryRunAPI(values[0]))
    extra = values[-1] / "extra"
    extra.write_bytes(b"x")
    extra.chmod(0o600)
    with pytest.raises(ValueError, match="DirectoryInvalid"):
        verify(values)

    values = setup(tmp_path / "binding")
    run(values, DryRunAPI(values[0]))
    with pytest.raises(ValueError, match="ReceiptInvalid"):
        dryrun.verify_receipt(values[-1], values[2], values[1], str(uuid4()), SUBJECT)


def test_competing_receipt_directory_has_one_winner(tmp_path):
    values = setup(tmp_path)
    header = dryrun._header(values[2], values[1], values[-2], SUBJECT)
    first = dryrun.SecureImportDryRunJournal(values[-1], header)
    assert first.sequence == 1
    with pytest.raises(ValueError, match="OutputExists"):
        dryrun.SecureImportDryRunJournal(values[-1], header)
    assert verify(values)["last_phase"] == "Prepared"


def test_offline_verify_cli_is_secret_free(tmp_path):
    values = setup(tmp_path)
    expected = run(values, DryRunAPI(values[0]))
    result = subprocess.run(
        [
            sys.executable,
            "scripts/nri_s1_secure_import_dryrun.py",
            "verify",
            "--receipt-directory",
            str(values[-1]),
            "--plan-directory",
            str(values[2]),
            "--target",
            str(values[1]),
            "--attempt-id",
            values[-2],
            "--expected-subject",
            SUBJECT,
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    assert json.loads(result.stdout) == expected
    secret = "a" * 64
    assert secret not in result.stdout + result.stderr
    assert base64.b64encode(secret.encode()).decode() not in result.stdout + result.stderr
