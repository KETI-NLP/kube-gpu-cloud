"""Current pilot credentials are materialized privately without token output."""

import copy
import hashlib
import json
import stat

import pytest
from test_probe_nri_s1_pilot_target import Runner, s1_scope_scenario

from scripts import materialize_nri_s1_pilot_credentials as credentials


def inputs(tmp_path):
    kubeconfig, target_file, target, responses = s1_scope_scenario(tmp_path)
    config = copy.deepcopy(responses[0])
    config["users"][0]["user"]["token"] = "synthetic-secret-token"
    responses[0] = copy.deepcopy(config)
    responses.extend(
        [
            config,
            {
                "apiVersion": "authentication.k8s.io/v1",
                "kind": "SelfSubjectReview",
                "status": {"userInfo": {"username": "user-fixture"}},
            },
        ]
    )
    return kubeconfig, target_file, target, responses


def test_materialize_after_live_identity_and_subject_without_secret_output(tmp_path):
    kubeconfig, target_file, target, responses = inputs(tmp_path)
    runner = Runner(responses)
    output = tmp_path / "credential"
    summary = credentials.materialize(kubeconfig, target_file, output, runner=runner)

    assert len(runner.calls) == 11
    assert runner.calls[-1][-4:] == ["auth", "whoami", "-o", "json"]
    assert summary["expected_subject"] == "user-fixture"
    assert summary["cluster_uid"] == target["cluster_uid"]
    assert summary["credential_expiry_verified"] is False
    assert summary["cluster_mutation_performed"] is False
    assert "synthetic-secret-token" not in json.dumps(summary)
    assert hashlib.sha256(b"synthetic-secret-token\n").hexdigest() not in json.dumps(summary)
    assert stat.S_IMODE(output.stat().st_mode) == 0o700
    assert all(stat.S_IMODE(row.stat().st_mode) == 0o600 for row in output.iterdir())
    assert (output / "token").read_bytes() == b"synthetic-secret-token\n"
    assert credentials.verify_directory(output, target_file) == summary


def test_existing_output_is_rejected_before_commands(tmp_path):
    kubeconfig, target_file, _target, responses = inputs(tmp_path)
    output = tmp_path / "credential"
    output.mkdir(mode=0o700)
    runner = Runner(responses)
    with pytest.raises(ValueError, match="OutputExists"):
        credentials.materialize(kubeconfig, target_file, output, runner=runner)
    assert runner.calls == []


def test_target_change_after_live_probe_is_rejected_before_output(tmp_path, monkeypatch):
    kubeconfig, target_file, target, responses = inputs(tmp_path)

    def changed_target(*_args, **_kwargs):
        target["cluster_uid"] = "00000000-0000-0000-0000-000000000001"
        target_file.write_text(json.dumps(target))
        target_file.chmod(0o600)
        return {"identity": "stale"}

    monkeypatch.setattr(credentials, "probe", changed_target)
    output = tmp_path / "credential"
    with pytest.raises(ValueError, match="TargetChanged"):
        credentials.materialize(
            kubeconfig,
            target_file,
            output,
            runner=Runner(responses),
        )
    assert not output.exists()


@pytest.mark.parametrize("change", ["subject", "token"])
def test_invalid_subject_or_token_leaves_no_output(tmp_path, change):
    kubeconfig, target_file, _target, responses = inputs(tmp_path)
    if change == "subject":
        responses[-1]["status"]["userInfo"]["username"] = " bad "
        message = "SubjectInvalid"
    else:
        responses[0]["users"][0]["user"]["token"] = "has whitespace"
        responses[-2]["users"][0]["user"]["token"] = "has whitespace"
        message = "MaterialInvalid"
    output = tmp_path / "credential"
    with pytest.raises(ValueError, match=message):
        credentials.materialize(
            kubeconfig,
            target_file,
            output,
            runner=Runner(responses),
        )
    assert not output.exists()


@pytest.mark.parametrize("name", ["cluster-ca.pem", "token", "receipt.json"])
def test_tamper_and_unprivate_directory_are_rejected(tmp_path, name):
    kubeconfig, target_file, _target, responses = inputs(tmp_path)
    output = tmp_path / "credential"
    credentials.materialize(kubeconfig, target_file, output, runner=Runner(responses))
    path = output / name
    path.write_bytes(path.read_bytes() + b"x")
    with pytest.raises(ValueError, match="PilotCredential"):
        credentials.verify_directory(output, target_file)
    output.chmod(0o750)
    with pytest.raises(ValueError, match="DirectoryInvalid"):
        credentials.verify_directory(output, target_file)
