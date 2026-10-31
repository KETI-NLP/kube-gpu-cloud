"""Offline operator CLI inputs, races and restart; no actual cluster authority."""

import base64
import copy
import json
import os
import stat
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from gpu_platform_evidence import canonical
from test_pilot_gateway_bundle import prepared as prepared

from scripts import release_pilot_serving_gateway as gateway


@pytest.fixture
def inputs(prepared, monkeypatch):
    root = prepared.tmp / "prepare-source"
    root.mkdir(mode=0o700)

    def retain(name, raw):
        path = root / name
        path.write_bytes(raw)
        path.chmod(0o600)
        return path

    secret = {
        "apiVersion": "v1",
        "kind": "Secret",
        "metadata": {
            "name": "gpu-platform-private-inputs",
            "namespace": prepared.plan["product_namespace"]["name"],
        },
        "type": "Opaque",
        "data": prepared.original_data,
    }
    values = dict(
        plan_file=retain("plan.json", canonical(prepared.plan)),
        original_bundle=retain(
            "original.json", canonical({"apiVersion": "v1", "kind": "List", "items": [secret]})
        ),
        release_manifest=retain("release.json", prepared.release_raw),
        output=root / "output",
    )
    for role in ("api", "engine"):
        directory = root / role
        directory.mkdir(mode=0o700)
        values[role + "_tls"] = directory
        for name, raw in getattr(prepared, role + "_tls").items():
            path = directory / name
            path.write_bytes(raw)
            path.chmod(0o600)
    # Preparation and verification must never open live control/DB paths.
    monkeypatch.setattr(gateway, "Remote", lambda *a, **k: pytest.fail("cluster IO"))
    monkeypatch.setattr(
        gateway.install, "Installer", lambda *a, **k: pytest.fail("install journal IO")
    )
    return values


def test_offline_prepare_roundtrips_existing_bundle_without_new_authority(inputs, prepared):
    before = {p: p.read_bytes() for p in inputs["plan_file"].parent.rglob("*") if p.is_file()}
    result = gateway.prepare_bundle(**inputs)
    value = gateway.load_bundle(inputs["output"], result["bundle_sha256"])
    assert value["initial"] == prepared.objects
    assert value["configuration"] == prepared.config
    assert value["role_inputs"] == {
        r: {n: base64.b64encode(v).decode() for n, v in fs.items()}
        for r, fs in prepared.inputs.items()
    }
    assert {p.name for p in inputs["output"].iterdir()} == {"bundle.json", "preparation.json"}
    assert stat.S_IMODE(inputs["output"].stat().st_mode) == 0o700
    assert all(stat.S_IMODE(p.stat().st_mode) == 0o600 for p in inputs["output"].iterdir())
    assert all(p.read_bytes() == raw for p, raw in before.items())
    assert gateway.verify_prepared(inputs["output"], result["preparation_sha256"]) == result
    assert (
        not result["cluster_mutation_performed"]
        and not result["current_authorization_verified"]
        and not result["reservation_or_accounting_authority"]
    )


@pytest.mark.parametrize("direct", [False, True])
def test_offline_original_bundle_selects_exact_single_secret(inputs, direct):
    path = inputs["original_bundle"]
    value = json.loads(path.read_bytes())
    if direct:
        value = value["items"][0]
    else:
        value["items"].append(
            {"apiVersion": "v1", "kind": "ConfigMap", "metadata": {"name": "unrelated"}}
        )
    path.write_bytes(canonical(value))
    assert gateway.prepare_bundle(**inputs)["namespace"]


@pytest.mark.parametrize(
    "fault",
    [
        "duplicate-secret",
        "namespace",
        "schema",
        "local-profile",
        "base64",
        "duplicate-json",
        "tls-key",
        "tls-ca",
        "source-symlink",
        "source-hardlink",
        "source-mode",
        "parent-mode",
    ],
)
def test_bad_inputs_fail_before_creating_output(inputs, fault):
    path = inputs["original_bundle"]
    value = json.loads(path.read_bytes())
    secret = value["items"][0]
    if fault == "duplicate-secret":
        value["items"].append(copy.deepcopy(secret))
    elif fault == "namespace":
        secret["metadata"]["namespace"] = "gpu-platform-other"
    elif fault in {"schema", "local-profile"}:
        config = json.loads(base64.b64decode(secret["data"]["config.json"]))
        config["schema_version" if fault == "schema" else "profile"] = (
            65 if fault == "schema" else "local"
        )
        secret["data"]["config.json"] = base64.b64encode(canonical(config)).decode()
    elif fault == "base64":
        secret["data"]["config.json"] = "invalid TEST-private-password"
    path.write_bytes(canonical(value))
    if fault == "duplicate-json":
        inputs["plan_file"].write_bytes(
            b'{"contract":"TEST-private-password","contract":"duplicate"}'
        )
    elif fault == "tls-key":
        (inputs["api_tls"] / "tls.key").write_bytes((inputs["engine_tls"] / "tls.key").read_bytes())
    elif fault == "tls-ca":
        (inputs["api_tls"] / "ca.crt").write_bytes(b"TEST-private-password invalid CA")
    elif fault == "source-symlink":
        target = path.with_name("retained-original.json")
        path.rename(target)
        path.symlink_to(target)
    elif fault == "source-hardlink":
        os.link(path, path.with_name("second-original.json"))
    elif fault == "source-mode":
        path.chmod(0o644)
    elif fault == "parent-mode":
        path.parent.chmod(0o755)
    with pytest.raises((ValueError, OSError)):
        gateway.prepare_bundle(**inputs)
    assert not inputs["output"].exists()


def test_current_input_replacement_rejected_before_output_even_for_same_bytes(inputs, monkeypatch):
    original = gateway.initial

    def racing(*args):
        result = original(*args)
        path = inputs["plan_file"]
        replacement = path.with_name("new-plan.json")
        replacement.write_bytes(path.read_bytes())
        replacement.chmod(0o600)
        replacement.replace(path)
        return result

    monkeypatch.setattr(gateway, "initial", racing)
    with pytest.raises(ValueError):
        gateway.prepare_bundle(**inputs)
    assert not inputs["output"].exists()


def test_partial_write_failure_cannot_be_resumed_or_overwritten(inputs, monkeypatch):
    original = gateway._preparation_write

    def interrupted(fd, name, raw):
        if name == "preparation.json":
            raise OSError("TEST-private-password: interruption")
        original(fd, name, raw)

    monkeypatch.setattr(gateway, "_preparation_write", interrupted)
    with pytest.raises(OSError):
        gateway.prepare_bundle(**inputs)
    partial = (inputs["output"] / "bundle.json").read_bytes()
    with pytest.raises((OSError, ValueError)):
        gateway.prepare_bundle(**inputs)
    assert (inputs["output"] / "bundle.json").read_bytes() == partial
    with pytest.raises(ValueError):
        gateway.verify_prepared(inputs["output"], "0" * 64)


def test_two_preparers_have_one_original_exclusive_output(inputs):
    def once(_):
        try:
            return gateway.prepare_bundle(**inputs)
        except FileExistsError:
            return None

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(once, range(2)))
    successful = [result for result in results if result is not None]
    assert len(successful) == 1
    assert (
        gateway.verify_prepared(inputs["output"], successful[0]["preparation_sha256"])
        == successful[0]
    )


@pytest.mark.parametrize("private", [False, True])
def test_only_private_inputs_require_operator_ownership(tmp_path, monkeypatch, private):
    directory = tmp_path / "operator-inputs"
    directory.mkdir(mode=0o700)
    path = directory / "input"
    path.write_bytes(b"already trusted public module or private input")
    path.chmod(0o600)
    owner = path.stat().st_uid
    # Metadata-policy model, not an OS identity/permission escalation.
    monkeypatch.setattr(gateway.os, "geteuid", lambda: owner + 1)
    if private:
        with pytest.raises(ValueError):
            gateway._preparation_read(path, 1024)
    else:
        raw, stamp = gateway._preparation_read(path, 1024, private=False)
        assert raw == path.read_bytes() and stamp[2] == owner


def test_public_code_still_rejects_world_writable_bytes(tmp_path):
    path = tmp_path / "startup.py"
    path.write_bytes(b"untrusted world-writable code")
    path.chmod(0o666)
    with pytest.raises(ValueError):
        gateway._preparation_read(path, 1024, private=False)


@pytest.mark.parametrize("fault", ["output-directory", "input-file", "receipt-symlink"])
def test_write_boundary_rechecks_original_paths_and_never_follows_replacement(
    inputs, monkeypatch, fault
):
    original = gateway._preparation_write
    output = inputs["output"]
    retained = output.with_name("retained-output")
    sentinel = inputs["plan_file"].parent / "sentinel"
    sentinel.write_bytes(b"TEST-private-password must not be overwritten")
    sentinel.chmod(0o600)
    before = sentinel.read_bytes()

    def racing(fd, name, raw):
        original(fd, name, raw)
        if name != "bundle.json":
            return
        if fault == "output-directory":
            output.rename(retained)
            output.mkdir(mode=0o700)
        elif fault == "input-file":
            inputs["plan_file"].write_bytes(inputs["plan_file"].read_bytes() + b" ")
        else:
            (output / "preparation.json").symlink_to(sentinel)

    monkeypatch.setattr(gateway, "_preparation_write", racing)
    with pytest.raises((ValueError, OSError)):
        gateway.prepare_bundle(**inputs)
    assert sentinel.read_bytes() == before
    if fault == "output-directory":
        assert list(output.iterdir()) == []
        assert {p.name for p in retained.iterdir()} == {"bundle.json"}
    else:
        assert (output / "bundle.json").is_file()
        assert not (output / "preparation.json").is_file() or fault == "receipt-symlink"


def test_verify_rechecks_original_bundle_inode_even_if_same_bytes(inputs, monkeypatch):
    result = gateway.prepare_bundle(**inputs)
    original = gateway.load_bundle

    def racing(*args):
        value = original(*args)
        path = inputs["output"] / "bundle.json"
        replacement = path.with_name("replacement.json")
        replacement.write_bytes(path.read_bytes())
        replacement.chmod(0o600)
        replacement.replace(path)
        return value

    monkeypatch.setattr(gateway, "load_bundle", racing)
    with pytest.raises(ValueError):
        gateway.verify_prepared(inputs["output"], result["preparation_sha256"])


@pytest.mark.parametrize(
    "fault", ["receipt-hash", "receipt", "bundle", "bundle-symlink", "receipt-mode"]
)
def test_verification_never_adopts_tampered_or_other_artifacts(inputs, fault):
    result = gateway.prepare_bundle(**inputs)
    receipt = inputs["output"] / "preparation.json"
    bundle = inputs["output"] / "bundle.json"
    expected = result["preparation_sha256"]
    if fault == "receipt-hash":
        expected = "0" * 64
    elif fault == "receipt":
        receipt.write_bytes(receipt.read_bytes() + b" ")
    elif fault == "bundle":
        bundle.write_bytes(bundle.read_bytes() + b" ")
    elif fault == "bundle-symlink":
        saved = bundle.with_name("saved.json")
        bundle.rename(saved)
        bundle.symlink_to(saved)
    else:
        receipt.chmod(0o644)
    with pytest.raises((OSError, ValueError)):
        gateway.verify_prepared(inputs["output"], expected)


def test_cli_prepare_verify_and_failure_do_not_echo_secret_or_install(inputs, capsys):
    arguments = [
        "prepare",
        "--plan",
        str(inputs["plan_file"]),
        "--original-bundle",
        str(inputs["original_bundle"]),
        "--release-manifest",
        str(inputs["release_manifest"]),
        "--api-tls-directory",
        str(inputs["api_tls"]),
        "--engine-tls-directory",
        str(inputs["engine_tls"]),
        "--output-directory",
        str(inputs["output"]),
    ]
    gateway.preparation_main(arguments)
    result = json.loads(capsys.readouterr().out)
    gateway.preparation_main(
        [
            "verify-prepared",
            "--bundle",
            str(inputs["output"]),
            "--preparation-sha256",
            result["preparation_sha256"],
        ]
    )
    assert json.loads(capsys.readouterr().out) == result
    with pytest.raises(SystemExit) as failure:
        gateway.preparation_main(arguments)
    assert failure.value.code == 1
    output = capsys.readouterr()
    assert not output.out and "private-password" not in output.err and "BEGIN" not in output.err
    assert "preserve original private output" in output.err


def test_actual_python_cli_dispatch_is_offline_and_redacts_failure(inputs):
    script = Path(gateway.__file__)
    command = [sys.executable, "-B", str(script)]
    good = subprocess.run(command + ["prepare", "--help"], capture_output=True, text=True)
    assert good.returncode == 0 and "--original-bundle" in good.stdout
    success = subprocess.run(
        command
        + [
            "prepare",
            "--plan",
            str(inputs["plan_file"]),
            "--original-bundle",
            str(inputs["original_bundle"]),
            "--release-manifest",
            str(inputs["release_manifest"]),
            "--api-tls-directory",
            str(inputs["api_tls"]),
            "--engine-tls-directory",
            str(inputs["engine_tls"]),
            "--output-directory",
            str(inputs["output"]),
        ],
        capture_output=True,
        text=True,
    )
    assert success.returncode == 0, success.stderr
    result = json.loads(success.stdout)
    verified = subprocess.run(
        command
        + [
            "verify-prepared",
            "--bundle",
            str(inputs["output"]),
            "--preparation-sha256",
            result["preparation_sha256"],
        ],
        capture_output=True,
        text=True,
    )
    assert verified.returncode == 0 and json.loads(verified.stdout) == result
    failed = subprocess.run(
        command
        + [
            "verify-prepared",
            "--bundle",
            str(inputs["output"]),
            "--preparation-sha256",
            "TEST-private-password",
        ],
        capture_output=True,
        text=True,
    )
    assert (
        failed.returncode == 1
        and not failed.stdout
        and "TEST-private-password" not in failed.stderr
    )
    legacy = subprocess.run(command + ["--help"], capture_output=True, text=True)
    assert (
        legacy.returncode == 0
        and "--phase" in legacy.stdout
        and "--activation-sha256" in legacy.stdout
    )
