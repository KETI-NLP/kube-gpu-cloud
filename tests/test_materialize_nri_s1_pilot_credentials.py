"""Current pilot credentials are materialized privately without token output."""

import copy
import hashlib
import json
import os
import stat
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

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


@pytest.mark.parametrize("step", range(1, 12))
@pytest.mark.parametrize("change", ["bytes", "inode", "mode"])
def test_original_kubeconfig_change_during_each_review_denies_before_output(tmp_path, step, change):
    kubeconfig, target_file, _target, responses = inputs(tmp_path)
    base = Runner(responses)
    original = kubeconfig.read_bytes()

    def runner(*args, **kwargs):
        result = base(*args, **kwargs)
        if len(base.calls) == step:
            if change == "bytes":
                kubeconfig.write_bytes(original + b"changed")
            elif change == "inode":
                replacement = tmp_path / "replacement"
                replacement.write_bytes(original)
                replacement.chmod(0o600)
                os.replace(replacement, kubeconfig)
            else:
                kubeconfig.chmod(0o400)
        return result

    output = tmp_path / "credential"
    with pytest.raises(ValueError, match="PilotCredentialInputChanged"):
        credentials.materialize(kubeconfig, target_file, output, runner=runner)
    assert not output.exists() and len(base.calls) == step


def test_same_descriptor_reads_do_not_reject_read_atime(tmp_path):
    kubeconfig, target_file, target, _responses = inputs(tmp_path)
    with credentials._original_input(kubeconfig, target_file, target) as (fd, current):
        for _ in range(32):
            assert os.pread(fd, 1024, 0) == kubeconfig.read_bytes()
            current()


@pytest.mark.parametrize("step", [1, 9, 10, 11])
def test_target_drift_during_review_denies_before_output(tmp_path, step):
    kubeconfig, target_file, target, responses = inputs(tmp_path)
    base = Runner(responses)

    def runner(*args, **kwargs):
        result = base(*args, **kwargs)
        if len(base.calls) == step:
            target["boot_id"] = "changed-boot"
            target_file.write_text(json.dumps(target))
        return result

    output = tmp_path / "credential"
    with pytest.raises(ValueError, match="TargetChanged"):
        credentials.materialize(kubeconfig, target_file, output, runner=runner)
    assert not output.exists()


@pytest.mark.parametrize("step", [1, 2, 3])
def test_source_drift_during_write_preserves_partial_and_denies_new_process_restart(
    tmp_path, monkeypatch, step
):
    kubeconfig, target_file, _target, responses = inputs(tmp_path)
    original = credentials._write_new
    output = tmp_path / "credential"
    writes = []

    def changed(path, raw, **kwargs):
        original(path, raw, **kwargs)
        writes.append(path.name)
        if len(writes) == step:
            kubeconfig.write_bytes(kubeconfig.read_bytes() + b"changed")

    monkeypatch.setattr(credentials, "_write_new", changed)
    with pytest.raises(ValueError, match="InputChanged"):
        credentials.materialize(kubeconfig, target_file, output, runner=Runner(responses))
    preserved = {p.name: p.read_bytes() for p in output.iterdir()}
    assert sorted(preserved) == sorted(credentials.FILES[:step])
    code = """import sys
from scripts.materialize_nri_s1_pilot_credentials import materialize
try:
    materialize(*sys.argv[1:], runner=lambda *_a, **_k: (_ for _ in ()).throw(AssertionError('network')))
except ValueError as error:
    assert str(error) == 'PilotCredentialOutputExists'
else:
    raise AssertionError('adopted partial')
"""
    result = subprocess.run(
        [sys.executable, "-B", "-c", code, str(kubeconfig), str(target_file), str(output)],
        capture_output=True,
        timeout=15,
    )
    assert result.returncode == 0, result.stderr
    assert preserved == {p.name: p.read_bytes() for p in output.iterdir()}


@pytest.mark.parametrize("step", [1, 2])
def test_output_directory_replacement_does_not_redirect_credentials(tmp_path, monkeypatch, step):
    kubeconfig, target_file, _target, responses = inputs(tmp_path)
    original = credentials._write_new
    output, preserved = tmp_path / "credential", tmp_path / "preserved"
    writes = []

    def replaced(path, raw, **kwargs):
        original(path, raw, **kwargs)
        writes.append(path.name)
        if len(writes) == step:
            output.rename(preserved)
            output.mkdir(mode=0o700)

    monkeypatch.setattr(credentials, "_write_new", replaced)
    with pytest.raises(ValueError, match="OutputChanged"):
        credentials.materialize(kubeconfig, target_file, output, runner=Runner(responses))
    assert not list(output.iterdir())
    assert sorted(p.name for p in preserved.iterdir()) == sorted(credentials.FILES[:step])


def test_32_concurrent_materializations_have_one_exclusive_winner(tmp_path):
    kubeconfig, target_file, _target, responses = inputs(tmp_path)
    output = tmp_path / "credential"

    def attempt(_):
        try:
            return credentials.materialize(
                kubeconfig, target_file, output, runner=Runner(copy.deepcopy(responses))
            )
        except ValueError:
            return None

    with ThreadPoolExecutor(max_workers=32) as pool:
        results = list(pool.map(attempt, range(32)))
    winners = [value for value in results if value is not None]
    assert len(winners) == 1
    assert credentials.verify_directory(output, target_file) == winners[0]


def test_runner_exception_closes_original_descriptor_without_output(tmp_path, monkeypatch):
    kubeconfig, target_file, _target, _responses = inputs(tmp_path)
    original = credentials._private_regular
    descriptors = []

    def opened(path):
        fd = original(path)
        descriptors.append(fd)
        return fd

    monkeypatch.setattr(credentials, "_private_regular", opened)

    def runner(*_args, **_kwargs):
        raise subprocess.TimeoutExpired("synthetic-command", 15)

    with pytest.raises(ValueError, match="ReadOnlyRequestFailed"):
        credentials.materialize(kubeconfig, target_file, tmp_path / "credential", runner=runner)
    for fd in descriptors:
        with pytest.raises(OSError):
            os.fstat(fd)
    assert not (tmp_path / "credential").exists()
