"""Host account resolution and crash-recoverable unit/credential materialization."""

import json
import stat
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from gpu_platform.entrypoints.deployment_accounts import (
    ACCOUNT_CONTRACT,
    isolated_service_bundle,
)
from gpu_platform.entrypoints.deployment_host import (
    apply_host_release,
    host_install_plan,
    host_install_status,
    initialize_host_install_root,
    recover_host_install,
)
from test_pilot_deployment import ROOT, private
from test_pilot_service_accounts import ACCOUNTS
from test_pilot_service_accounts import render as render_service_bundle


def render(path, *args, **kwargs):
    path.mkdir(parents=True, exist_ok=True)
    return render_service_bundle(path, *args, **kwargs)


def host_root(tmp_path, accounts=None):
    accounts = accounts or ACCOUNTS
    root = tmp_path / "host-root"
    root.mkdir(parents=True, mode=0o700)
    units = root / "etc/systemd/system"
    units.mkdir(parents=True, mode=0o755)
    credentials = root / "etc/credstore"
    credentials.mkdir(mode=0o700)
    state_parent = root / "var/lib/gpu-platform"
    state_parent.mkdir(parents=True, mode=0o700)
    passwd = []
    groups = []
    for index, name in enumerate(accounts.values(), 1):
        uid = 2100 + index
        gid = 2200 + index
        passwd.append(f"{name}:x:{uid}:{gid}::/nonexistent:/usr/sbin/nologin")
        groups.append(f"{name}:x:{gid}:")
    (root / "etc/passwd").write_text("\n".join(passwd) + "\n")
    (root / "etc/group").write_text("\n".join(groups) + "\n")
    (root / "etc/passwd").chmod(0o644)
    (root / "etc/group").chmod(0o644)
    return root


def deployment_id(directory):
    return json.loads((directory / "bundle.json").read_text())["deployment_id"]


def initialize(root, bundle):
    return initialize_host_install_root(root, deployment_id(bundle), execute=True)


def apply(root, bundle, digest, expected, *, operation_id=None, fail_after=None):
    return apply_host_release(
        root,
        bundle,
        digest,
        expected,
        operation_id or str(uuid4()),
        execute=True,
        fail_after=fail_after,
    )


def test_plan_resolves_distinct_locked_accounts_without_mutation(tmp_path):
    _, _, _, _, bundle, result = render(tmp_path / "bundle")
    root = host_root(tmp_path)
    plan = host_install_plan(bundle, result["bundle_sha256"], root)
    assert plan["accounts_resolved"] is True
    assert len({row["uid"] for row in plan["accounts"].values()}) == 4
    assert len({row["gid"] for row in plan["accounts"].values()}) == 4
    assert plan["materialization_ready"] is True
    assert plan["host_changed"] is False
    assert plan["service_manager_contacted"] is False
    assert not (root / "var/lib/gpu-platform/host-install").exists()
    (root / "nested").mkdir()
    with pytest.raises(ValueError, match="canonical host target root"):
        host_install_plan(bundle, result["bundle_sha256"], root / "nested/..")


def test_apply_materializes_exact_units_and_credentials_without_starting_services(tmp_path):
    _, _, _, _, bundle, result = render(tmp_path / "bundle")
    root = host_root(tmp_path)
    with pytest.raises(ValueError, match="explicit"):
        initialize_host_install_root(root, deployment_id(bundle), execute=False)
    initialize(root, bundle)
    applied = apply(root, bundle, result["bundle_sha256"], None)
    assert applied["accounts_resolved"] is True
    assert applied["credentials_materialized"] is True
    assert applied["units_materialized"] is True
    assert applied["service_manager_contacted"] is False
    assert applied["services_started"] is False
    assert applied["health_validated"] is False
    assert set(path.name for path in (root / "etc/systemd/system").iterdir()) == set(
        applied["units"]
    )
    assert set(path.name for path in (root / "etc/credstore").iterdir()) == set(
        applied["credentials"]
    )
    for name, item in applied["units"].items():
        path = root / "etc/systemd/system" / name
        assert stat.S_IMODE(path.stat().st_mode) == 0o644
        assert item["mode"] == "0644"
    for name, item in applied["credentials"].items():
        path = root / "etc/credstore" / name
        assert stat.S_IMODE(path.stat().st_mode) == 0o600
        assert item["mode"] == "0600"
    status = host_install_status(root)
    assert status["current_bundle_sha256"] == result["bundle_sha256"]
    assert status["pending_transaction"] is False


@pytest.mark.parametrize(
    "change,match",
    [
        (lambda lines: lines.__setitem__(0, lines[0].replace("nologin", "bash")), "locked"),
        (lambda lines: lines.__setitem__(1, lines[1].replace(":2102:", ":2101:")), "distinct"),
    ],
)
def test_account_drift_or_unmanaged_unit_collision_fails_closed(tmp_path, change, match):
    _, _, _, _, bundle, result = render(tmp_path / "bundle")
    root = host_root(tmp_path)
    passwd = root / "etc/passwd"
    lines = passwd.read_text().splitlines()
    change(lines)
    passwd.write_text("\n".join(lines) + "\n")
    passwd.chmod(0o644)
    with pytest.raises(ValueError, match=match):
        host_install_plan(bundle, result["bundle_sha256"], root)

    root = host_root(tmp_path / "collision")
    initialize(root, bundle)
    collision = root / "etc/systemd/system/gpu-platform-api.service"
    collision.write_text("unmanaged")
    collision.chmod(0o644)
    with pytest.raises(ValueError, match="unmanaged host unit collision"):
        apply(root, bundle, result["bundle_sha256"], None)
    assert collision.read_text() == "unmanaged"


@pytest.mark.parametrize("failure", ["intent", "partial-copy", "files", "receipt"])
def test_interrupted_materialization_recovers_forward_without_service_contact(tmp_path, failure):
    _, _, _, _, bundle, result = render(tmp_path / "bundle")
    root = host_root(tmp_path)
    initialize(root, bundle)
    with pytest.raises(RuntimeError, match="injected failure"):
        apply(root, bundle, result["bundle_sha256"], None, fail_after=failure)
    assert host_install_status(root)["pending_transaction"] is True
    recovered = recover_host_install(root, execute=True)
    assert recovered["current_bundle_sha256"] == result["bundle_sha256"]
    assert recovered["pending_transaction"] is False
    assert recovered["service_manager_contacted"] is False
    assert recovered["services_started"] is False


def test_interrupted_preparation_is_discarded_before_operation_retry(tmp_path):
    _, _, _, _, bundle, result = render(tmp_path / "bundle")
    root = host_root(tmp_path)
    initialize(root, bundle)
    operation_id = str(uuid4())
    with pytest.raises(RuntimeError, match="injected failure"):
        apply(
            root,
            bundle,
            result["bundle_sha256"],
            None,
            operation_id=operation_id,
            fail_after="preparation",
        )
    assert host_install_status(root)["pending_transaction"] is True
    recovered = recover_host_install(root, execute=True)
    assert recovered["current_bundle_sha256"] is None
    assert recovered["pending_transaction"] is False
    retried = apply(
        root,
        bundle,
        result["bundle_sha256"],
        None,
        operation_id=operation_id,
    )
    assert retried["bundle_sha256"] == result["bundle_sha256"]


@pytest.mark.parametrize(
    "change,match",
    [
        ("extra-field", "invalid host install intent"),
        ("request-binding", "request binding changed"),
        ("account-shape", "service account receipt"),
        ("duplicate-remove", "removal intent"),
        ("missing-stage", "exact staged"),
    ],
)
def test_recovery_rejects_changed_durable_intent(tmp_path, change, match):
    _, _, _, _, bundle, result = render(tmp_path / "bundle")
    root = host_root(tmp_path)
    initialize(root, bundle)
    with pytest.raises(RuntimeError, match="injected failure"):
        apply(root, bundle, result["bundle_sha256"], None, fail_after="intent")
    transaction = next((root / "var/lib/gpu-platform/host-install/transactions").iterdir())
    intent_path = transaction / "intent.json"
    intent = json.loads(intent_path.read_text())
    if change == "extra-field":
        intent["unexpected"] = True
    elif change == "request-binding":
        intent["expected_current"] = "0" * 64
    elif change == "account-shape":
        intent["accounts"] = []
    elif change == "duplicate-remove":
        intent["remove"]["units"] = [
            "gpu-platform-api.service",
            "gpu-platform-api.service",
        ]
    else:
        next((transaction / "units").iterdir()).unlink()
    if change != "missing-stage":
        private(intent_path, json.dumps(intent))
    with pytest.raises(ValueError, match=match):
        recover_host_install(root, execute=True)


def test_status_rejects_changed_materialization_receipt(tmp_path):
    _, _, _, _, bundle, result = render(tmp_path / "bundle")
    root = host_root(tmp_path)
    initialize(root, bundle)
    apply(root, bundle, result["bundle_sha256"], None)
    receipt_path = root / "var/lib/gpu-platform/host-install/applied.json"
    receipt = json.loads(receipt_path.read_text())
    receipt["accounts"] = []
    private(receipt_path, json.dumps(receipt))
    with pytest.raises(ValueError, match="materialization receipt"):
        host_install_status(root)


def test_cas_replay_concurrency_and_rollback_to_reviewed_bundle(tmp_path):
    config, _, bin_dir, _, first_bundle, first = render(tmp_path / "bundle")
    second_accounts = {key: value + "2" for key, value in ACCOUNTS.items()}
    account_file = private(
        tmp_path / "bundle/accounts-second.json",
        json.dumps({"contract": ACCOUNT_CONTRACT, "accounts": second_accounts}),
    )
    second_bundle = tmp_path / "bundle/second"
    second = isolated_service_bundle(config, bin_dir, second_bundle, account_file)
    root = host_root(
        tmp_path,
        {**ACCOUNTS, **{f"second-{key}": value for key, value in second_accounts.items()}},
    )
    initialize(root, first_bundle)
    first_applied = apply(root, first_bundle, first["bundle_sha256"], None)
    operation_id = str(uuid4())

    def switch(_):
        try:
            return apply(
                root,
                second_bundle,
                second["bundle_sha256"],
                first["bundle_sha256"],
            )
        except ValueError as error:
            return str(error)

    with ThreadPoolExecutor(max_workers=8) as executor:
        values = list(executor.map(switch, range(8)))
    assert len([value for value in values if isinstance(value, dict)]) == 1
    assert [value for value in values if isinstance(value, str)] == [
        "host install current compare-and-swap failed"
    ] * 7
    rolled_back = apply(
        root,
        first_bundle,
        first["bundle_sha256"],
        second["bundle_sha256"],
        operation_id=operation_id,
    )
    assert rolled_back["bundle_sha256"] == first_applied["bundle_sha256"]
    replay = apply(
        root,
        first_bundle,
        first["bundle_sha256"],
        second["bundle_sha256"],
        operation_id=operation_id,
    )
    assert replay["replay"] is True


def test_cli_requires_execute_and_redacts_target_and_credential_sources(tmp_path):
    _, value, _, _, bundle, result = render(tmp_path / "bundle")
    root = host_root(tmp_path)

    def command(*arguments):
        return subprocess.run(
            [sys.executable, "-m", "gpu_platform.entrypoints.deployment", *arguments],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=30,
        )

    plan = command(
        "host-install-plan",
        "--directory",
        str(bundle),
        "--bundle-sha256",
        result["bundle_sha256"],
        "--target-root",
        str(root),
    )
    assert plan.returncode == 0, plan.stderr
    refused = command(
        "init-host-install-root",
        "--target-root",
        str(root),
        "--deployment-id",
        deployment_id(bundle),
    )
    assert refused.returncode == 2
    initialized = command(
        "init-host-install-root",
        "--target-root",
        str(root),
        "--deployment-id",
        deployment_id(bundle),
        "--execute",
    )
    assert initialized.returncode == 0, initialized.stderr
    operation_id = str(uuid4())
    apply_refused = command(
        "apply-host-release",
        "--target-root",
        str(root),
        "--directory",
        str(bundle),
        "--bundle-sha256",
        result["bundle_sha256"],
        "--expected-current",
        "none",
        "--operation-id",
        operation_id,
    )
    assert apply_refused.returncode == 2
    applied = command(
        "apply-host-release",
        "--target-root",
        str(root),
        "--directory",
        str(bundle),
        "--bundle-sha256",
        result["bundle_sha256"],
        "--expected-current",
        "none",
        "--operation-id",
        operation_id,
        "--execute",
    )
    assert applied.returncode == 0, applied.stderr
    combined = "".join(
        item.stdout + item.stderr for item in (plan, refused, initialized, apply_refused, applied)
    )
    assert str(root) not in combined
    assert str(bundle) not in combined
    assert "private-password" not in combined
    assert not any(path in combined for path in value["database"]["dsn_files"].values())
