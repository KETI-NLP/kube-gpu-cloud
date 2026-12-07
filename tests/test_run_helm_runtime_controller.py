import hashlib
import os
import sys
from pathlib import Path

import pytest

from scripts import run_helm_runtime_controller, run_original_native_operator
from scripts.run_helm_runtime_controller import stage_inputs


@pytest.fixture
def projection(tmp_path):
    source = tmp_path / "input"
    source.mkdir()
    snapshot = source / "..revision1"
    snapshot.mkdir()
    (source / "..data").symlink_to(snapshot.name)
    config = b'{"test":"controller config"}'
    (snapshot / "controller.json").write_bytes(config)
    (snapshot / "operator.token").write_bytes(b"fixture")
    return source, tmp_path / "private", hashlib.sha256(config).hexdigest()


def test_projected_secret_is_copied_into_owner_private_regular_files(projection):
    previous = os.umask(0o077)
    try:
        staged = stage_inputs(*projection)
    finally:
        os.umask(previous)
    assert staged.parent.stat().st_mode & 0o777 == 0o700
    assert staged.stat().st_mode & 0o777 == 0o600
    assert not staged.is_symlink() and staged.stat().st_nlink == 1
    assert (staged.parent / "operator.token").read_bytes() == b"fixture"


@pytest.mark.parametrize("fault", ["configuration", "linked-secret", "escaped-projection"])
def test_bad_projection_cannot_prepare_controller(projection, tmp_path, fault):
    source, private, sha = projection
    if fault == "configuration":
        sha = "0" * 64
    elif fault == "linked-secret":
        (source / "..revision1" / "linked.token").symlink_to("/dev/null")
    else:
        (source / "..data").unlink()
        (source / "..data").symlink_to(tmp_path)
    with pytest.raises(ValueError):
        stage_inputs(source, private, sha)


def test_cluster_controller_uses_service_https_with_pinned_ca(monkeypatch):
    context = object()
    monkeypatch.setattr(run_original_native_operator, "pinned_context", lambda *a: context)
    monkeypatch.setattr(run_original_native_operator, "Client", lambda *a, **kw: (a, kw))
    config = dict(origin="https://api.example:8443", ca_file="/etc/test-ca", ca_sha256="0" * 64)
    args, options = run_original_native_operator.client(config, "fixture", cluster_network=True)
    assert args == (config["origin"], "fixture")
    assert options == dict(verify=context, strict_response_limit=1048576)
    config["origin"] = "https://api.example:8443/path"
    with pytest.raises(ValueError):
        run_original_native_operator.client(config, "fixture", cluster_network=True)


def test_replacement_pod_cannot_reopen_attempt_on_same_evidence_volume(
    projection, tmp_path, monkeypatch
):
    source, private, sha = projection
    evidence = tmp_path / "evidence"
    evidence.mkdir()
    patched = Path(run_helm_runtime_controller.__file__).with_name("runtime_first_serving.py")
    source_sha = hashlib.sha256(patched.read_bytes()).hexdigest()
    attempt = "00000000-0000-0000-0000-000000000001"
    calls = []
    monkeypatch.setattr(os, "execv", lambda binary, arguments: calls.append((binary, arguments)))

    def launch(directory):
        monkeypatch.setattr(
            sys,
            "argv",
            [
                "controller",
                "--input",
                str(source),
                "--private",
                str(directory),
                "--evidence-root",
                str(evidence),
                "--attempt",
                attempt,
                "--config-sha256",
                sha,
                "--source-sha256",
                source_sha,
            ],
        )
        previous = os.umask(0o077)
        try:
            run_helm_runtime_controller.main()
        finally:
            os.umask(previous)

    launch(private)
    assert (evidence / attempt).stat().st_mode & 0o777 == 0o700
    assert calls[0][1][-1] == str(evidence / attempt / "evidence")
    with pytest.raises(SystemExit, match="RuntimeControllerStartupRejected"):
        launch(tmp_path / "replacement-private")
    assert len(calls) == 1


def test_private_staging_directory_on_setgid_volume(tmp_path):
    import stat

    from scripts.run_helm_runtime_controller import create_private_directory

    tmp_path.chmod(0o2700)
    child = tmp_path / "private"
    create_private_directory(child)
    assert stat.S_IMODE(child.stat().st_mode) == 0o700
    child.chmod(0o750)
    with pytest.raises(FileExistsError):
        create_private_directory(child)
    assert stat.S_IMODE(child.stat().st_mode) == 0o750
