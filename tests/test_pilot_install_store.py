import json
import os
import pwd
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from gpu_platform.entrypoints.deployment import service_bundle
from gpu_platform.entrypoints.deployment_store import (
    activate_release,
    initialize_install_root,
    install_release,
    install_status,
    recover_install_root,
    remove_release,
)
from test_pilot_deployment import ROOT, deployment


def release(tmp_path, name, marker):
    directory = tmp_path / ("bin-" + name)
    directory.mkdir()
    for executable_name in (
        "gpu-platform-server",
        "gpu-platform-deploy",
        "gpu-platform-bootstrap",
    ):
        executable = directory / executable_name
        executable.write_text(f"#!/bin/sh\n# {marker}\nexit 0\n")
        executable.chmod(0o755)
    output = tmp_path / ("bundle-" + name)
    rendered = service_bundle(
        tmp_path / "pilot.json",
        directory,
        output,
        pwd.getpwuid(os.geteuid()).pw_name,
    )
    return output, rendered["bundle_sha256"]


@pytest.fixture
def store(tmp_path):
    deployment(tmp_path)
    first = release(tmp_path, "first", "release-one")
    second = release(tmp_path, "second", "release-two")
    root = tmp_path / "install-root"
    initialized = initialize_install_root(root, *first)
    assert initialized["event_count"] == 1 and initialized["active_bundle_sha256"] is None
    return root, first, second


def install(root, bundle):
    return install_release(root, bundle[0], bundle[1], str(uuid4()))


def activate(root, bundle, expected, *, rollback=False, operation_id=None):
    return activate_release(
        root,
        bundle[1],
        expected,
        operation_id or str(uuid4()),
        rollback=rollback,
    )


def test_install_activate_replay_cas_and_rollback_are_durable(store):
    root, first, second = store
    installed = install(root, first)
    assert installed["installed_bundle_sha256"] == [first[1]]
    operation_id = str(uuid4())
    active = activate(root, first, None, operation_id=operation_id)
    assert active["active_bundle_sha256"] == first[1]
    assert activate(root, first, None, operation_id=operation_id)["replay"] is True
    with pytest.raises(ValueError, match="replay conflict"):
        activate_release(root, first[1], first[1], operation_id)

    install(root, second)
    with pytest.raises(ValueError, match="previously active"):
        activate(root, second, first[1], rollback=True)
    changed = activate(root, second, first[1])
    assert changed["active_bundle_sha256"] == second[1]
    with pytest.raises(ValueError, match="compare-and-swap"):
        activate(root, first, first[1], rollback=True)
    rolled_back = activate(root, first, second[1], rollback=True)
    assert rolled_back["active_bundle_sha256"] == first[1]

    restarted = install_status(root)
    assert restarted["active_bundle_sha256"] == first[1]
    assert restarted["installed_bundle_sha256"] == sorted([first[1], second[1]])
    assert restarted["service_manager_contacted"] is False


def test_concurrent_activation_has_one_cas_winner(store):
    root, first, second = store
    install(root, first)
    activate(root, first, None)
    install(root, second)

    def attempt(_):
        try:
            return activate(root, second, first[1])
        except ValueError as error:
            return str(error)

    with ThreadPoolExecutor(max_workers=8) as executor:
        values = list(executor.map(attempt, range(8)))
    successes = [value for value in values if isinstance(value, dict)]
    failures = [value for value in values if isinstance(value, str)]
    assert len(successes) == 1
    assert failures == ["active release compare-and-swap failed"] * 7
    assert install_status(root)["active_bundle_sha256"] == second[1]


@pytest.mark.parametrize("failure", ["intent", "partial-copy", "copy"])
def test_install_crash_recovers_from_immutable_intent(store, failure):
    root, first, _ = store
    operation_id = str(uuid4())
    with pytest.raises(RuntimeError, match="injected failure"):
        install_release(root, first[0], first[1], operation_id, fail_after=failure)
    pending = install_status(root)
    assert pending["pending_install_bundle_sha256"] == [first[1]]
    assert pending["active_bundle_sha256"] is None
    if failure == "partial-copy":
        assert (root / "releases" / f".install-{first[1]}").is_dir()
    recovered = recover_install_root(root)
    assert recovered["pending_install_bundle_sha256"] == []
    assert recovered["installed_bundle_sha256"] == [first[1]]
    assert not (root / "releases" / f".install-{first[1]}").exists()
    replay = install_release(root, first[0], first[1], operation_id)
    assert replay["replay"] is True


@pytest.mark.parametrize("failure", ["intent", "delete"])
def test_inactive_removal_crash_recovers_without_touching_data(store, failure, tmp_path):
    root, first, second = store
    install(root, first)
    activate(root, first, None)
    install(root, second)
    with pytest.raises(ValueError, match="active release"):
        remove_release(root, first[1], str(uuid4()))
    sentinel = tmp_path / "user-data"
    sentinel.write_text("preserve")
    operation_id = str(uuid4())
    with pytest.raises(RuntimeError, match="injected failure"):
        remove_release(root, second[1], operation_id, fail_after=failure)
    pending = install_status(root)
    assert pending["pending_removal_bundle_sha256"] == [second[1]]
    recovered = recover_install_root(root)
    assert recovered["pending_removal_bundle_sha256"] == []
    assert recovered["installed_bundle_sha256"] == [first[1]]
    assert recovered["active_bundle_sha256"] == first[1]
    assert sentinel.read_text() == "preserve"
    assert remove_release(root, second[1], operation_id)["replay"] is True


def test_legacy_removal_intent_without_file_set_recovers(store, monkeypatch):
    import gpu_platform.entrypoints.deployment_store as deployment_store

    root, first, second = store
    install(root, first)
    activate(root, first, None)
    install(root, second)
    append = deployment_store._append

    def legacy_append(root, marker, events, kind, operation_id, request_sha256, data):
        if kind == "RemovalRequested":
            data = {"bundle_sha256": data["bundle_sha256"]}
        return append(root, marker, events, kind, operation_id, request_sha256, data)

    monkeypatch.setattr(deployment_store, "_append", legacy_append)
    with pytest.raises(RuntimeError, match="injected failure"):
        remove_release(root, second[1], str(uuid4()), fail_after="intent")
    recovered = recover_install_root(root)
    assert recovered["pending_removal_bundle_sha256"] == []
    assert recovered["installed_bundle_sha256"] == [first[1]]


def test_event_or_release_tamper_fails_closed(store):
    root, first, _ = store
    install(root, first)
    activate(root, first, None)
    event = sorted((root / "events").iterdir())[-1]
    original_event = event.read_bytes()
    event.write_bytes(original_event + b"changed")
    with pytest.raises(ValueError, match="event digest"):
        install_status(root)
    event.write_bytes(original_event)
    event.chmod(0o600)

    unit = root / "releases" / first[1] / "gpu-platform-worker.service"
    original_unit = unit.read_bytes()
    unit.write_bytes(original_unit + b"# changed\n")
    unit.chmod(0o600)
    with pytest.raises(ValueError, match="service unit changed"):
        install_status(root)
    unit.write_bytes(original_unit)
    unit.chmod(0o600)
    assert install_status(root)["active_bundle_sha256"] == first[1]


def test_initialization_refuses_existing_directory_without_mutation(store, tmp_path):
    _, first, _ = store
    existing = tmp_path / "existing"
    existing.mkdir()
    sentinel = existing / "events"
    sentinel.mkdir()
    private = sentinel / "private"
    private.write_text("preserve")

    with pytest.raises(FileExistsError):
        initialize_install_root(existing, *first)
    assert private.read_text() == "preserve"


def run_cli(*arguments):
    return subprocess.run(
        [sys.executable, "-m", "gpu_platform.entrypoints.deployment", *arguments],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=15,
    )


def test_cli_lifecycle_recovery_and_output_hygiene(store, tmp_path):
    root, first, _ = store
    operation_id = str(uuid4())
    with pytest.raises(RuntimeError):
        install_release(root, first[0], first[1], operation_id, fail_after="intent")
    recovered = run_cli(
        "recover-install-root",
        "--root",
        str(root),
    )
    assert recovered.returncode == 0, recovered.stderr
    result = json.loads(recovered.stdout)
    assert result["pending_install_bundle_sha256"] == []
    assert str(first[0]) not in recovered.stdout + recovered.stderr
    assert "private-password" not in recovered.stdout + recovered.stderr

    status = run_cli("install-status", "--root", str(root))
    assert status.returncode == 0
    assert json.loads(status.stdout)["installed_bundle_sha256"] == [first[1]]

    cli_root = tmp_path / "cli-root"
    initialized = run_cli(
        "init-install-root",
        "--root",
        str(cli_root),
        "--directory",
        str(first[0]),
        "--bundle-sha256",
        first[1],
    )
    assert initialized.returncode == 0, initialized.stderr
    installed = run_cli(
        "install-release",
        "--root",
        str(cli_root),
        "--directory",
        str(first[0]),
        "--bundle-sha256",
        first[1],
        "--operation-id",
        str(uuid4()),
    )
    assert installed.returncode == 0, installed.stderr
    activated = run_cli(
        "activate-release",
        "--root",
        str(cli_root),
        "--bundle-sha256",
        first[1],
        "--expected-current",
        "none",
        "--operation-id",
        str(uuid4()),
    )
    assert activated.returncode == 0, activated.stderr
    rolled_back = run_cli(
        "rollback-release",
        "--root",
        str(cli_root),
        "--bundle-sha256",
        first[1],
        "--expected-current",
        first[1],
        "--operation-id",
        str(uuid4()),
    )
    assert rolled_back.returncode == 0, rolled_back.stderr
    refused = run_cli(
        "remove-release",
        "--root",
        str(cli_root),
        "--bundle-sha256",
        first[1],
        "--operation-id",
        str(uuid4()),
    )
    assert refused.returncode == 2
    combined = "".join(
        result.stdout + result.stderr
        for result in (initialized, installed, activated, rolled_back, refused)
    )
    assert str(first[0]) not in combined
    assert "private-password" not in combined
