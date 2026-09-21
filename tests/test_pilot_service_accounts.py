import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

import pytest
from gpu_platform.entrypoints.deployment import (
    remove_service_bundle,
    verify_service_bundle,
)
from gpu_platform.entrypoints.deployment_accounts import (
    ACCOUNT_CONTRACT,
    ISOLATED_BUNDLE_CONTRACT,
    isolated_service_bundle,
    service_account_plan,
)
from gpu_platform.entrypoints.deployment_store import (
    activate_release,
    initialize_install_root,
    install_release,
    install_status,
    recover_install_root,
    remove_release,
)
from test_pilot_deployment import ROOT, deployment, private

ACCOUNTS = {
    "api": "gpu_platform_api",
    "worker": "gpu_platform_worker",
    "user-serving-worker": "gpu_platform_serving",
    "serving-scope-worker": "gpu_platform_scope",
}


def inputs(tmp_path, accounts=None):
    config, value = deployment(tmp_path)
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    for name in (
        "gpu-platform-server",
        "gpu-platform-deploy",
        "gpu-platform-bootstrap",
    ):
        executable = bin_dir / name
        executable.write_text("#!/bin/sh\nexit 0\n")
        executable.chmod(0o755)
    account_file = private(
        tmp_path / "accounts.json",
        json.dumps(
            {
                "contract": ACCOUNT_CONTRACT,
                "accounts": accounts or ACCOUNTS,
            }
        ),
    )
    return config, value, bin_dir, account_file


def render(tmp_path, name="isolated", accounts=None):
    config, value, bin_dir, account_file = inputs(tmp_path, accounts)
    output = tmp_path / name
    result = isolated_service_bundle(config, bin_dir, output, account_file)
    return config, value, bin_dir, account_file, output, result


def test_account_plan_and_bundle_isolate_process_credentials(tmp_path):
    config, value, bin_dir, account_file, output, result = render(tmp_path)
    plan = service_account_plan(config, bin_dir, account_file)
    assert plan["accounts"] == ACCOUNTS
    assert plan["accounts_resolved"] is False
    assert plan["service_manager_contacted"] is False
    assert plan["host_accounts_contacted"] is False
    assert plan["credential_sources"] > 8
    encoded = json.dumps(plan)
    assert "private-password" not in encoded
    assert str(config) not in encoded

    verified = verify_service_bundle(output, result["bundle_sha256"])
    assert verified["contract"] == ISOLATED_BUNDLE_CONTRACT
    assert verified["units_verified"] == 4
    assert verified["credential_sources_verified"] == plan["credential_sources"]
    assert verified["accounts_resolved"] is False

    sources = json.loads((output / "credential-sources.json").read_text())
    seen_source_ids = []
    for unit, credentials in sources["units"].items():
        process = unit.removeprefix("gpu-platform-").removesuffix(".service")
        expected = {
            "api": ACCOUNTS["api"],
            "worker": ACCOUNTS["worker"],
            "user-serving-worker": ACCOUNTS["user-serving-worker"],
            "serving-scope-worker": ACCOUNTS["serving-scope-worker"],
        }[process]
        text = (output / unit).read_text()
        assert f"User={expected}" in text
        assert f"--config /run/credentials/{unit}/pilot-config" in text
        assert "LoadCredential=pilot-config:" in text
        assert "Environment=" not in text
        assert "private-password" not in text
        assert not any(path in text for path in value["database"]["dsn_files"].values())
        seen_source_ids.extend(credentials.values())
    assert len(seen_source_ids) == len(set(seen_source_ids))
    projected = b"".join(
        path.read_bytes()
        for path in output.glob("credential-*.json")
        if path.name != "credential-sources.json"
    ).decode()
    private_paths = [
        *value["database"]["dsn_files"].values(),
        value["cursor_secret_file"],
        value["api_tls"]["private_key_file"],
        value["user_serving_catalog"],
        value["serving_scope_provisioner"],
    ]
    private_paths.extend(
        cluster["token_file"]
        for cluster in json.loads(Path(value["user_serving_catalog"]).read_text())["clusters"]
    )
    private_paths.append(
        json.loads(Path(value["serving_scope_provisioner"]).read_text())["token_file"]
    )
    assert not any(path in projected for path in private_paths)
    checked = subprocess.run(
        ["systemd-analyze", "verify", *[str(output / name) for name in result_units(output)]],
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert checked.returncode == 0, checked.stderr


def result_units(output):
    manifest = json.loads((output / "bundle.json").read_text())
    return sorted(manifest["units"])


@pytest.mark.parametrize(
    "change,match",
    [
        (lambda value: value["accounts"].update({"worker": value["accounts"]["api"]}), "distinct"),
        (lambda value: value["accounts"].update({"api": "root"}), "unprivileged"),
        (lambda value: value.update({"unexpected": True}), "contract"),
    ],
)
def test_account_contract_faults_fail_closed(tmp_path, change, match):
    config, _, bin_dir, account_file = inputs(tmp_path)
    value = json.loads(account_file.read_text())
    change(value)
    account_file.write_text(json.dumps(value))
    account_file.chmod(0o600)
    with pytest.raises(ValueError, match=match):
        service_account_plan(config, bin_dir, account_file)


def test_bundle_source_projection_and_unit_tamper_fail_closed(tmp_path):
    _, value, _, _, output, result = render(tmp_path)
    digest = result["bundle_sha256"]
    source = value["database"]["dsn_files"]["api"]
    path = output / "credential-api-pilot-config.json"
    original = path.read_bytes()
    path.write_bytes(original + b"changed")
    with pytest.raises(ValueError, match="file changed"):
        verify_service_bundle(output, digest)
    path.write_bytes(original)
    path.chmod(0o600)

    dsn = os.stat(source)
    with open(source, "a") as stream:
        stream.write(" ")
    os.chmod(source, dsn.st_mode)
    with pytest.raises(ValueError, match="credential source changed"):
        verify_service_bundle(output, digest)


def test_unresolved_shared_archive_ownership_is_rejected(tmp_path):
    config, value, bin_dir, account_file = inputs(tmp_path)
    value["observation_archive"] = {
        "root": str(tmp_path / "archive"),
        "store_id": str(uuid4()),
    }
    config.write_text(json.dumps(value))
    config.chmod(0o600)
    with pytest.raises(ValueError, match="archive account and storage ownership"):
        service_account_plan(config, bin_dir, account_file)


def test_concurrent_generation_has_one_winner_and_verified_remove_preserves_data(tmp_path):
    config, _, bin_dir, account_file = inputs(tmp_path)
    output = tmp_path / "race"

    def attempt(_):
        try:
            return isolated_service_bundle(config, bin_dir, output, account_file)
        except FileExistsError:
            return None

    with ThreadPoolExecutor(max_workers=8) as executor:
        values = list(executor.map(attempt, range(8)))
    winners = [value for value in values if value is not None]
    assert len(winners) == 1
    sentinel = tmp_path / "user-data"
    sentinel.write_text("preserve")
    removed = remove_service_bundle(output, winners[0]["bundle_sha256"])
    assert removed["data_removed"] is False
    assert removed["removed_files"] > 5
    assert sentinel.read_text() == "preserve"


def test_v2_bundle_uses_existing_durable_install_root(tmp_path):
    config, _, bin_dir, account_file, first_dir, first = render(tmp_path, "first")
    second_accounts = {key: value + "2" for key, value in ACCOUNTS.items()}
    second_file = private(
        tmp_path / "accounts-second.json",
        json.dumps({"contract": ACCOUNT_CONTRACT, "accounts": second_accounts}),
    )
    second_dir = tmp_path / "second"
    second = isolated_service_bundle(config, bin_dir, second_dir, second_file)

    root = tmp_path / "install-root"
    initialize_install_root(root, first_dir, first["bundle_sha256"])
    with pytest.raises(RuntimeError, match="during install copy"):
        install_release(
            root,
            first_dir,
            first["bundle_sha256"],
            str(uuid4()),
            fail_after="partial-copy",
        )
    recovered = recover_install_root(root)
    assert recovered["installed_bundle_sha256"] == [first["bundle_sha256"]]
    activate_release(root, first["bundle_sha256"], None, str(uuid4()))
    install_release(root, second_dir, second["bundle_sha256"], str(uuid4()))
    activate_release(
        root,
        second["bundle_sha256"],
        first["bundle_sha256"],
        str(uuid4()),
    )
    with pytest.raises(RuntimeError, match="after release deletion"):
        remove_release(
            root,
            first["bundle_sha256"],
            str(uuid4()),
            fail_after="delete",
        )
    removed = recover_install_root(root)
    assert removed["installed_bundle_sha256"] == [second["bundle_sha256"]]
    assert install_status(root)["active_bundle_sha256"] == second["bundle_sha256"]


def test_cli_plan_and_bundle_output_do_not_emit_secret_sources(tmp_path):
    config, value, bin_dir, account_file = inputs(tmp_path)
    output = tmp_path / "cli-bundle"

    def command(*arguments):
        return subprocess.run(
            [sys.executable, "-m", "gpu_platform.entrypoints.deployment", *arguments],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=20,
        )

    plan = command(
        "service-account-plan",
        "--config",
        str(config),
        "--bin-dir",
        str(bin_dir),
        "--accounts",
        str(account_file),
    )
    assert plan.returncode == 0, plan.stderr
    bundle = command(
        "isolated-service-bundle",
        "--config",
        str(config),
        "--bin-dir",
        str(bin_dir),
        "--accounts",
        str(account_file),
        "--output",
        str(output),
    )
    assert bundle.returncode == 0, bundle.stderr
    combined = plan.stdout + plan.stderr + bundle.stdout + bundle.stderr
    assert "private-password" not in combined
    assert str(config) not in combined
    assert not any(path in combined for path in value["database"]["dsn_files"].values())
