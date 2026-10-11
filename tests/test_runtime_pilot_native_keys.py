"""Real private key files/current FDs; capsule fixtures are TEST, not authority."""

import hashlib
import json
import os
import stat
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from gpu_platform_agent.runtime_bootstrap import key_at
from test_runtime_pilot_layout import installed as installed
from test_runtime_pilot_layout import inventory

from scripts import install_runtime_pilot_inputs as module


def prepare(value):
    return module.prepare_native_keys(
        value["prefix"], value["sha"], value["pin"], destination=value["root"]
    )


def test_two_independent_native_keys_original_capsule_unchanged_no_raw_output(installed):
    before = inventory(installed["root"])
    result = prepare(installed)
    assert result["native_journal_keys_created"] == 2
    assert result["journals_or_source_credentials_created"] == 0
    assert not result["native_allocation_fence_or_accounting_authority"]
    after = inventory(installed["root"])
    assert all(after[n] == v for n, v in before.items())
    assert set(after) - set(before) == {"keys", "keys/sandbox.key", "keys/gpu.key"}
    assert (installed["root"] / "keys").stat().st_mode == stat.S_IFDIR | 0o700
    bodies = []
    for role in ("sandbox", "gpu"):
        path = installed["root"] / "keys" / (role + ".key")
        raw = path.read_bytes()
        bodies.append(raw)
        assert len(raw) == 32 and path.stat().st_mode == stat.S_IFREG | 0o600
        assert key_at(str(path)) == raw.hex()
        # Compatibility with existing Ed25519 native journal input, NOT signing
        # any source/native/current/fence/return receipt.
        Ed25519PrivateKey.from_private_bytes(raw)
        row = result["keys"][role]
        assert row["sha256"] == hashlib.sha256(raw).hexdigest()
        assert row["inode"] == path.stat().st_ino and row["bytes"] == 32
        public = json.dumps(result).encode()
        assert raw not in public and raw.hex().encode() not in public
    assert bodies[0] != bodies[1]
    retained = inventory(installed["root"])
    with pytest.raises(module.InstallationError):
        prepare(installed)
    assert inventory(installed["root"]) == retained


@pytest.mark.parametrize(
    "bad", ["prefix", "sha", "inode", "owner", "mode", "bool", "missing", "extra"]
)
def test_bad_original_input_rejected_before_new_directory(installed, bad):
    value = deepcopy(installed)
    if bad == "prefix":
        value["prefix"] = "/not-approved"
    elif bad == "sha":
        value["sha"] = "a" * 64
    elif bad == "missing":
        del value["pin"]["inode"]
    elif bad == "extra":
        value["pin"]["future"] = 0
    else:
        field, replacement = {
            "inode": ("inode", value["pin"]["inode"] + 1),
            "owner": ("owner", os.getuid() + 1),
            "mode": ("mode", stat.S_IFDIR | 0o755),
            "bool": ("device", True),
        }[bad]
        value["pin"][field] = replacement
    before = inventory(value["root"])
    with pytest.raises(module.InstallationError):
        prepare(value)
    assert inventory(value["root"]) == before


@pytest.mark.parametrize("kind", ["directory", "file", "symlink", "fifo", "partial"])
def test_existing_or_partial_keys_preserved_and_new_process_rejects(installed, kind):
    root = installed["root"]
    keys = root / "keys"
    if kind in {"directory", "partial"}:
        keys.mkdir(mode=0o700)
        if kind == "partial":
            (keys / "sandbox.key").write_bytes(b"TEST retained seed".ljust(32, b"!"))
            (keys / "sandbox.key").chmod(0o600)
    elif kind == "file":
        keys.write_bytes(b"TEST original")
    elif kind == "symlink":
        keys.symlink_to(root / "images", target_is_directory=True)
    else:
        os.mkfifo(keys, 0o600)
    # inventory reads regular fixtures only; FIFO must not be opened.
    before = {p.name: (p.lstat().st_ino, p.lstat().st_mode) for p in root.iterdir()}
    with pytest.raises(module.InstallationError):
        prepare(installed)
    code = """
import json,sys
from scripts.install_runtime_pilot_inputs import prepare_native_keys,InstallationError
v=json.loads(sys.argv[1])
try:prepare_native_keys(v['prefix'],v['sha'],v['pin'],destination=v['root'])
except InstallationError:raise SystemExit(1)
raise SystemExit(9)
"""
    value = {k: str(v) if k == "root" else v for k, v in installed.items()}
    proc = subprocess.run(
        [sys.executable, "-B", "-c", code, json.dumps(value)], capture_output=True
    )
    assert proc.returncode == 1 and not proc.stdout
    assert {p.name: (p.lstat().st_ino, p.lstat().st_mode) for p in root.iterdir()} == before


@pytest.mark.parametrize(
    "stage", ["mkdir-fsync", "first-write", "second-write", "second-random", "duplicate-random"]
)
def test_partial_failure_retains_one_attempt_and_never_retries(installed, monkeypatch, stage):
    original_write, original_sync, original_random = module.write, os.fsync, os.urandom
    calls = []

    def write(fd, name, raw, mode):
        calls.append(name)
        if stage == "first-write" or stage == "second-write" and len(calls) == 2:
            raise OSError("TEST write failure")
        return original_write(fd, name, raw, mode)

    count = 0

    def random(size):
        nonlocal count
        count += 1
        if stage == "second-random" and count == 2:
            raise OSError("TEST entropy failure")
        return b"TEST".ljust(32, b"!") if stage == "duplicate-random" else original_random(size)

    monkeypatch.setattr(module, "write", write)
    monkeypatch.setattr(module.os, "urandom", random)
    if stage == "mkdir-fsync":
        monkeypatch.setattr(
            module.os, "fsync", lambda _fd: (_ for _ in ()).throw(OSError("TEST fsync"))
        )
    with pytest.raises(module.InstallationError):
        prepare(installed)
    keys = installed["root"] / "keys"
    assert keys.is_dir()
    before = inventory(installed["root"])
    monkeypatch.setattr(module, "write", original_write)
    monkeypatch.setattr(module.os, "fsync", original_sync)
    monkeypatch.setattr(module.os, "urandom", original_random)
    with pytest.raises(module.InstallationError):
        prepare(installed)
    assert inventory(installed["root"]) == before


def test_32_competing_installers_exactly_one_key_pair(installed):
    def run(_):
        try:
            return prepare(installed)
        except module.InstallationError:
            return None

    with ThreadPoolExecutor(max_workers=32) as pool:
        results = list(pool.map(run, range(32)))
    assert len([v for v in results if v is not None]) == 1
    assert {p.name for p in (installed["root"] / "keys").iterdir()} == {"sandbox.key", "gpu.key"}


@pytest.mark.parametrize("change", ["prefix", "manifest", "keys"])
def test_original_directory_or_manifest_drift_no_second_key_adoption(
    installed, monkeypatch, change
):
    original = module.write
    calls = []

    def write(fd, name, raw, mode):
        original(fd, name, raw, mode)
        calls.append(name)
        if len(calls) != 1:
            return
        root = installed["root"]
        if change == "manifest":
            path = root / "manifest.json"
            path.write_bytes(path.read_bytes() + b"\n")
        elif change == "keys":
            (root / "keys").rename(root / "original-keys")
            (root / "keys").mkdir(mode=0o700)
        else:
            root.rename(root.with_name("original-prefix"))
            root.mkdir(mode=0o700)

    monkeypatch.setattr(module, "write", write)
    with pytest.raises(module.InstallationError):
        prepare(installed)
    assert calls == ["sandbox.key"]


def test_explicit_CLI_uses_existing_function_and_outputs_only_metadata(monkeypatch, capsys):
    seen = []
    monkeypatch.setattr(
        module,
        "prepare_native_keys",
        lambda *a: seen.append(a) or {"native_journal_keys_created": 2},
    )
    module.main(
        [
            "prepare-native-keys",
            "--prefix",
            "/TEST",
            "--manifest-sha256",
            "a" * 64,
            "--prefix-pin-json",
            '{"device":1}',
        ]
    )
    assert seen == [("/TEST", "a" * 64, {"device": 1})]
    assert json.loads(capsys.readouterr().out) == {"native_journal_keys_created": 2}


@pytest.mark.parametrize("change", ["capsule-bytes", "capsule-inode", "capsule-mode", "first-key"])
def test_current_original_capsule_and_both_keys_checked_before_success(
    installed, monkeypatch, change
):
    original = module.write
    names = []
    manifest = json.loads((installed["root"] / "manifest.json").read_bytes())
    capsule = installed["root"] / next(iter(manifest["files"]))

    def write(fd, name, raw, mode):
        original(fd, name, raw, mode)
        names.append(name)
        if change == "first-key":
            if len(names) == 2:
                (installed["root"] / "keys/sandbox.key").write_bytes(
                    b"TEST replaced".ljust(32, b"!")
                )
        elif len(names) == 1:
            if change == "capsule-bytes":
                capsule.write_bytes(capsule.read_bytes() + b"TEST drift")
            elif change == "capsule-mode":
                capsule.chmod(0o777)
            else:
                body, mode = capsule.read_bytes(), stat.S_IMODE(capsule.stat().st_mode)
                capsule.rename(capsule.with_name(capsule.name + ".retained"))
                capsule.write_bytes(body)
                capsule.chmod(mode)

    monkeypatch.setattr(module, "write", write)
    with pytest.raises(module.InstallationError):
        prepare(installed)
    assert len(names) == (2 if change == "first-key" else 1)
    before = inventory(installed["root"])
    with pytest.raises(module.InstallationError):
        prepare(installed)
    assert inventory(installed["root"]) == before
