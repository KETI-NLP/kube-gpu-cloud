"""Actual local file/OCI planning; synthetic layers are NOT native/GPU authority."""

import hashlib
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
import test_runtime_image as image_f
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_contracts.planning import DraftError
from gpu_platform_contracts.user_serving import serving_plan
from gpu_platform_evidence import canonical

from scripts import prepare_user_serving_images as module

NOW = datetime(2026, 10, 11, tzinfo=UTC)
ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def case(tmp_path):
    draft = json.loads((ROOT / "examples/user-workloads/serving-draft.json").read_bytes())
    policy = json.loads((ROOT / "examples/user-workloads/policy.json").read_bytes())
    draft["spec"].update(secret_refs=[], storage_refs=[], environment=[], working_directory="/tmp")
    policy.update(
        expires_at=(NOW + timedelta(hours=1)).isoformat(), allowed_registries=["local.test"]
    )
    archives, refs = {}, []
    for architecture in ("amd64", "arm64"):
        path = tmp_path / architecture
        path.mkdir(mode=0o700)
        archive, reference, *_ = image_f.make_archive(path, architecture=architecture)
        archives[architecture] = Path(archive)
        refs.append({"architecture": architecture, "reference": reference})
    draft["spec"]["images"] = refs
    draft["spec"]["argv"] = ["python3", "-c", "private-code $(TOKEN) $$ ${HOME}"]
    draft["options"]["worker_argv"] = ["python3", "-c", "private-worker"]
    draft_file, policy_file = tmp_path / "draft.json", tmp_path / "policy.json"
    for path, value in ((draft_file, draft), (policy_file, policy)):
        path.write_bytes(json.dumps(value, indent=2).encode() + b"\n")
        path.chmod(0o600)
    return dict(
        draft=draft,
        policy=policy,
        draft_file=draft_file,
        policy_file=policy_file,
        archives=archives,
        output=tmp_path / "output",
    )


def run(case):
    return module.prepare(
        case["output"], case["draft_file"], case["policy_file"], case["archives"], now=NOW
    )


def rewrite(case, name):
    case[name + "_file"].write_bytes(canonical(case[name]))


def test_raw_intent_complete_two_archives_and_no_execution_authority(case):
    value = run(case)
    assert value == json.loads((case["output"] / "manifest.json").read_bytes())
    assert value["state"] == "OfflineImagesVerifiedNotAdmitted"
    for name in (
        "execution_enabled",
        "reservation_created",
        "current_policy_verified",
        "native_authority_verified",
    ):
        assert value[name] is False
    for name in ("draft", "policy"):
        assert (case["output"] / (name + ".json")).read_bytes() == case[name + "_file"].read_bytes()
    assert (
        value["revision_sha256"]
        == serving_plan(case["draft"], case["policy"], now=NOW)["revision_sha256"]
    )
    for name, pin in value["files"].items():
        path = case["output"] / name
        assert path.stat().st_mode & 0o777 == 0o600
        assert path.stat().st_size == pin["bytes"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == pin["sha256"]
    assert case["output"].stat().st_mode & 0o777 == 0o700
    assert [i["architecture"] for i in value["images"]] == ["amd64", "arm64"]


@pytest.mark.parametrize(
    "fault",
    [
        "expired",
        "registry",
        "architecture",
        "gpu",
        "network",
        "time",
        "project",
        "pool",
        "argv",
        "field",
        "duplicate-json",
    ],
)
def test_invalid_document_or_policy_never_creates_output(case, fault):
    if fault == "expired":
        case["policy"]["expires_at"] = NOW.isoformat()
    elif fault == "registry":
        case["policy"]["allowed_registries"] = ["other.test"]
    elif fault == "architecture":
        case["policy"]["allowed_architectures"] = ["amd64"]
    elif fault == "gpu":
        case["policy"]["ceiling"]["gpu"] = 0
    elif fault == "network":
        case["policy"]["allowed_network_profiles"] = ["other"]
    elif fault == "time":
        case["policy"]["ceiling"]["max_allocated_seconds"] = 60
    elif fault == "project":
        case["policy"]["project_id"] = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
    elif fault == "pool":
        case["policy"]["pool_id"] = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
    elif fault == "argv":
        case["draft"]["spec"]["argv"] = [""]
    elif fault == "field":
        case["draft"]["authority"] = True
    for name in ("draft", "policy"):
        rewrite(case, name)
    if fault == "duplicate-json":
        case["draft_file"].write_bytes(b'{"name":"a","name":"b"}')
    with pytest.raises((ValueError, DraftError, ProtocolError)):
        run(case)
    assert not case["output"].exists()


@pytest.mark.parametrize(
    "fault",
    [
        "missing",
        "extra",
        "wrong-arch",
        "wrong-digest",
        "layer",
        "shared",
        "symlink",
        "hardlink",
        "ancestor",
    ],
)
def test_images_must_match_declared_original_bytes_and_private_paths(case, fault):
    archive = case["archives"]["amd64"]
    if fault == "missing":
        del case["archives"]["arm64"]
    elif fault == "extra":
        case["archives"]["other"] = archive
    elif fault == "wrong-arch":
        case["archives"]["arm64"] = archive
    elif fault == "wrong-digest":
        case["draft"]["spec"]["images"][0]["reference"] = "local.test/approved@sha256:" + "a" * 64
        rewrite(case, "draft")
    elif fault == "layer":
        archive.write_bytes(b"invalid private archive")
    elif fault == "shared":
        archive.chmod(0o644)
    elif fault == "symlink":
        archive.rename(archive.with_name("retained.tar"))
        archive.symlink_to("retained.tar")
    elif fault == "hardlink":
        os.link(archive, archive.with_name("alias.tar"))
    else:
        archive.parent.rename(archive.parent.with_name("original"))
        archive.parent.symlink_to("original", target_is_directory=True)
    with pytest.raises((ValueError, OSError)):
        run(case)
    assert not case["output"].exists()


@pytest.mark.parametrize(
    "fault", ["source-bytes", "source-inode", "source-mode", "output-document", "copy-fsync"]
)
def test_late_change_or_io_failure_keeps_partial_output_never_completes(case, fault, monkeypatch):
    original = module._copy

    def changed(source, destination, maximum):
        result = original(source, destination, maximum)
        source_path = case["archives"]["amd64"]
        if fault == "source-bytes":
            source_path.write_bytes(source_path.read_bytes() + b"\0")
        elif fault == "source-inode":
            source_path.rename(source_path.with_name("retained.tar"))
            source_path.write_bytes(source_path.with_name("retained.tar").read_bytes())
            source_path.chmod(0o600)
        elif fault == "source-mode":
            source_path.chmod(0o644)
        elif fault == "output-document":
            (case["output"] / "draft.json").write_bytes(b"changed")
        else:
            raise OSError("TEST uncertain fsync; preserve partial")
        return result

    monkeypatch.setattr(module, "_copy", changed)
    with pytest.raises((ValueError, OSError)):
        run(case)
    assert case["output"].is_dir() and not (case["output"] / "manifest.json").exists()
    before = {p.name: p.read_bytes() for p in case["output"].iterdir()}
    monkeypatch.setattr(module, "_copy", original)
    with pytest.raises((ValueError, OSError)):
        run(case)
    assert before == {p.name: p.read_bytes() for p in case["output"].iterdir()}


def test_restart_and_sixteen_same_output_contenders_never_overwrite(case):
    def attempt(_):
        try:
            return run(case)
        except FileExistsError:
            return None

    with ThreadPoolExecutor(max_workers=16) as pool:
        values = list(pool.map(attempt, range(16)))
    assert sum(v is not None for v in values) == 1
    before = {p.name: p.read_bytes() for p in case["output"].iterdir()}
    with pytest.raises(FileExistsError):
        run(case)
    assert before == {p.name: p.read_bytes() for p in case["output"].iterdir()}


def _cli_args(case, *, expires_at=None):
    # Pure planner tests keep fixed NOW; the real CLI subprocess uses UTC now.
    # Refresh BEFORE fault injection so expiration cannot mask another denial.
    case["policy"]["expires_at"] = (
        (datetime.now(UTC) + timedelta(hours=1)).isoformat() if expires_at is None else expires_at
    )
    rewrite(case, "policy")
    args = [
        sys.executable,
        "-B",
        str(Path(module.__file__).resolve()),
        "--draft",
        str(case["draft_file"]),
        "--policy",
        str(case["policy_file"]),
        "--output",
        str(case["output"]),
    ]
    for architecture, archive in case["archives"].items():
        args += ["--image", architecture + "=" + str(archive)]
    return args


@pytest.mark.parametrize(
    "fault", ["shared-document", "duplicate-image", "invalid-image", "private-error"]
)
def test_cli_errors_never_print_raw_private_program_or_traceback(case, fault):
    args = _cli_args(case)
    if fault == "shared-document":
        case["draft_file"].chmod(0o644)
    elif fault == "duplicate-image":
        args += ["--image", "amd64=" + str(case["archives"]["amd64"])]
    elif fault == "invalid-image":
        args += ["--image", "private-invalid-value"]
    else:
        case["draft"]["options"]["worker_argv"] = [""]
        rewrite(case, "draft")
    result = subprocess.run(args, capture_output=True, timeout=20)
    assert result.returncode != 0 and b"UserServingOfflineImagesRejected" in result.stderr
    assert b"private-" not in result.stdout + result.stderr and b"Traceback" not in result.stderr
    assert not case["output"].exists()


def test_cli_success_prints_only_non_authoritative_summary(case):
    args = _cli_args(case)
    result = subprocess.run(args, capture_output=True, timeout=20)
    assert result.returncode == 0
    value = json.loads(result.stdout)
    assert value["images_verified"] == 2 and value["execution_enabled"] is False
    assert b"private-" not in result.stdout + result.stderr


@pytest.mark.parametrize("expiry", ["past", "now"])
def test_cli_expired_policy_is_rejected_without_output_or_private_data(case, expiry):
    instant = datetime.now(UTC)
    if expiry == "past":
        instant -= timedelta(days=1)
    args = _cli_args(case, expires_at=instant.isoformat())
    result = subprocess.run(args, capture_output=True, timeout=20)
    assert result.returncode == 1 and b"UserServingOfflineImagesRejected" in result.stderr
    assert (
        not result.stdout and b"private-" not in result.stderr and b"Traceback" not in result.stderr
    )
    assert not case["output"].exists()


def test_output_parent_symlink_is_not_followed(case):
    alias = case["output"].parent / "alias"
    alias.symlink_to(case["output"].parent, target_is_directory=True)
    case["output"] = alias / "new"
    with pytest.raises(OSError):
        run(case)
    assert not (alias / "new").exists()


def test_two_same_architecture_nodes_need_only_the_declared_image(case):
    case["draft"]["spec"]["images"] = case["draft"]["spec"]["images"][:1]
    del case["archives"]["arm64"]
    rewrite(case, "draft")
    assert len(run(case)["images"]) == 1


def test_direct_help_without_development_pythonpath(case):
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    result = subprocess.run(
        [sys.executable, "-B", str(Path(module.__file__).resolve()), "--help"],
        cwd=case["output"].parent,
        env=env,
        capture_output=True,
        timeout=20,
    )
    assert result.returncode == 0 and b"--image" in result.stdout
    assert not case["output"].exists()
