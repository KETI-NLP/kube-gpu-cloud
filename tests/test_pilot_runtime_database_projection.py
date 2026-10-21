"""Synthetic credential projection in private /tmp roots; no Docker/DB/cluster required.

The pinned image's UID10001/tmpfs checks are separate installed-materializer
evidence, not a new dependency of ordinary unit test collection or execution.
"""

import re
import stat
import subprocess
from pathlib import Path

import pytest
from gpu_platform.entrypoints.deployment_config import PROCESS_ROLES, load
from test_pilot_deployment import deployment
from test_release_pilot_kubernetes_bundle import (
    arguments,
)
from test_release_pilot_kubernetes_bundle import load as read_bundle
from test_release_pilot_kubernetes_bundle import manifest as source_manifest

from scripts import release_pilot_kubernetes_bundle as bundle


@pytest.fixture
def manifest(tmp_path):
    return source_manifest.__wrapped__(tmp_path)


def materialize(tmp_path, command, expected_roles):
    """Only substitute fixed roots of our trusted, generated shell command."""
    source, runtime = tmp_path / "src", tmp_path / "dst"
    source.mkdir(mode=0o700)
    runtime.mkdir(mode=0o700)
    assert command[:2] == ["/bin/sh", "-ec"] and len(command) == 3
    assert all(re.fullmatch(r"[A-Za-z0-9/_.-]+", str(p)) for p in (source, runtime))
    script = (
        command[2].replace("/input/", str(source) + "/").replace("/runtime/", str(runtime) + "/")
    )
    assert "/input/" not in script and "/runtime/" not in script
    names = (
        "config.json",
        "release.json",
        "db-ca.pem",
        "cluster-ca.pem",
        "oidc-ca.pem",
        "api.crt",
        "api.key",
        *(role + ".dsn" for role in PROCESS_ROLES),
    )
    for name in names:
        (source / name).write_text("synthetic-fixture:" + name)
        (source / name).chmod(0o440)
    before = {p.name: p.read_bytes() for p in source.iterdir()}
    if len(expected_roles) == 1:
        role = next(iter(expected_roles))
        foreign = runtime / "migration.dsn"
        foreign.write_text("synthetic-unmanaged-owner-credential")
        untouched = foreign.read_bytes()
        rejected = subprocess.run([*command[:2], script], capture_output=True, check=False)
        assert rejected.returncode != 0 and foreign.read_bytes() == untouched
        assert {p.name for p in runtime.iterdir()} == {"migration.dsn"}
        foreign.unlink()  # Reset only this synthetic fixture, never production materialization.
        piece = f'{source}/{role}.dsn) cp --no-preserve=mode "$pilot_input" {runtime}/ ;;'
        assert script.count(piece) == 1
        partial = script.replace(piece, piece[:-2] + "; exit 42 ;;", 1)
    else:
        role = "migration"
        piece = f"cp --no-preserve=mode {source}/* {runtime}/; "
        assert script.count(piece) == 1
        partial = script.replace(
            piece, f"cp --no-preserve=mode {source}/migration.dsn {runtime}/; exit 42; ", 1
        )
    interrupted = subprocess.run([*command[:2], partial], capture_output=True, check=False)
    assert interrupted.returncode == 42
    assert stat.S_IMODE((runtime / (role + ".dsn")).stat().st_mode) == 0o600
    for _ in range(2):
        subprocess.run([*command[:2], script], capture_output=True, check=True)
    assert {p.name for p in runtime.glob("*.dsn")} == {role + ".dsn" for role in expected_roles}
    assert {p.name: p.read_bytes() for p in source.iterdir()} == before
    for path in runtime.iterdir():
        if path.name.endswith(".dsn") or path.name in {"config.json", "api.key", "route.token"}:
            assert stat.S_IMODE(path.stat().st_mode) == 0o600
    for name in ("release.json", "db-ca.pem", "cluster-ca.pem", "oidc-ca.pem", "api.crt"):
        assert stat.S_IMODE((runtime / name).stat().st_mode) == 0o644
    assert (runtime / "route.token").read_bytes() == b""


@pytest.mark.parametrize("role", PROCESS_ROLES[1:])
def test_runtime_materializer_only_copies_own_DSN_and_resumes(tmp_path, manifest, role):
    bundle.render(arguments(tmp_path, manifest))
    objects = read_bundle(tmp_path / "bundle/50-runtime.json")["items"]
    deployment = next(
        item
        for item in objects
        if item["kind"] == "Deployment" and item["metadata"]["name"] == "gpu-platform-" + role
    )
    command = deployment["spec"]["template"]["spec"]["initContainers"][0]["command"]
    materialize(tmp_path, command, {role})


@pytest.mark.parametrize("phase", ["20-migrate.json", "30-bootstrap.json", "40-check.json"])
def test_administrative_materializer_preserves_five_roles_and_resumes(tmp_path, manifest, phase):
    bundle.render(arguments(tmp_path, manifest))
    objects = read_bundle(tmp_path / ("bundle/" + phase))["items"]
    job = next(item for item in objects if item["kind"] == "Job")
    command = job["spec"]["template"]["spec"]["initContainers"][0]["command"]
    materialize(tmp_path, command, set(PROCESS_ROLES))


@pytest.mark.parametrize("role", PROCESS_ROLES[1:])
def test_process_loads_only_own_DSN_and_admin_check_rejects_missing_roles(tmp_path, role):
    config, value = deployment(tmp_path)
    for other, path in value["database"]["dsn_files"].items():
        if other != role:
            Path(path).unlink()
    checked = load(config, role)
    assert checked["database_role"] == role and set(checked["database_principals"]) == {role}
    with pytest.raises(ValueError):
        load(config, "check")


@pytest.mark.parametrize("role", ["migration", "", "api; echo invalid", 1])
def test_foreign_or_unbounded_database_role_is_rejected_before_copy(role):
    with pytest.raises(ValueError):
        bundle._volume_materializer("image:fixture", "fixture", database_role=role)


def test_declared_database_role_must_match_runtime_command():
    with pytest.raises(ValueError):
        bundle._product_pod_spec(
            "image:fixture", "fixture", ["gpu-platform-server", "worker"], database_role="api"
        )
