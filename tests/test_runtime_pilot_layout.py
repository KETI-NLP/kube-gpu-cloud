"""Real exclusive directories/pins; capsule ELF/wheels are explicit TEST.

No host/creator/daemon/GPU/allocation/fence/accounting authority is tested here.
"""

import hashlib
import json
import os
import stat
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path

import pytest
import test_runtime_pilot_content_install as content
import test_runtime_pilot_install as installer

from scripts import install_runtime_pilot_inputs as module


@pytest.fixture
def installed(tmp_path):
    value = content.inputs.__wrapped__(tmp_path)
    manifest = installer.install(value)
    root = value["destination"]
    info = root.stat()
    return dict(
        root=root,
        prefix=str(module.installation_prefix(manifest)),
        sha=hashlib.sha256((root / "manifest.json").read_bytes()).hexdigest(),
        pin=dict(device=info.st_dev, inode=info.st_ino, owner=info.st_uid, mode=info.st_mode),
    )


def prepare(value):
    return module.prepare_layout(
        value["prefix"], value["sha"], value["pin"], destination=value["root"]
    )


def inventory(root):
    return {
        str(p.relative_to(root)): (
            p.lstat().st_ino,
            p.lstat().st_mode,
            hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None,
        )
        for p in root.rglob("*")
    }


def test_fixed_empty_tree_actual_pins_original_files_untouched(installed):
    before = inventory(installed["root"])
    result = prepare(installed)
    assert result["layout_prepared"] and len(result["directory_pins"]) == 29
    assert (
        not result["daemon_started"] and not result["source_native_allocation_fence_rights_created"]
    )
    assert result["credentials_or_keys_created"] == 0
    after = inventory(installed["root"])
    assert all(after[n] == v for n, v in before.items())
    for path, pin in result["directory_pins"].items():
        info = Path(path).lstat()
        assert pin == dict(
            device=info.st_dev, inode=info.st_ino, owner=info.st_uid, mode=info.st_mode
        )
        assert info.st_mode == stat.S_IFDIR | 0o700
    assert all(
        p.is_dir()
        for p in installed["root"].rglob("*")
        if str(p.relative_to(installed["root"])) not in before
    )
    retained = inventory(installed["root"])
    with pytest.raises(module.InstallationError):
        prepare(installed)
    assert inventory(installed["root"]) == retained


@pytest.mark.parametrize("bad", ["prefix", "hash", "missing-pin", "inode", "owner", "mode", "bool"])
def test_bad_declared_metadata_no_writes(installed, bad):
    value = deepcopy(installed)
    if bad == "prefix":
        value["prefix"] = "/unapproved"
    elif bad == "hash":
        value["sha"] = "f" * 64
    elif bad == "missing-pin":
        del value["pin"]["inode"]
    else:
        key, replacement = {
            "inode": ("inode", 0),
            "owner": ("owner", os.getuid() + 1),
            "mode": ("mode", stat.S_IFDIR | 0o755),
            "bool": ("device", True),
        }[bad]
        value["pin"][key] = replacement
    before = inventory(value["root"])
    with pytest.raises(module.InstallationError):
        prepare(value)
    assert inventory(value["root"]) == before


@pytest.mark.parametrize("name", ["state", "root", "native", "cni"])
@pytest.mark.parametrize("kind", ["directory", "file", "symlink"])
def test_existing_or_partial_leaf_no_adoption_or_other_writes(installed, name, kind):
    path = installed["root"] / name
    if kind == "directory":
        path.mkdir(mode=0o700)
    elif kind == "file":
        path.write_bytes(b"TEST retained original")
    else:
        path.symlink_to(installed["root"] / "images", target_is_directory=True)
    before = inventory(installed["root"])
    with pytest.raises(module.InstallationError):
        prepare(installed)
    assert inventory(installed["root"]) == before

    # A fresh isolated interpreter has no retained descriptors or retry state.
    code = """
import json,runpy,sys
m=runpy.run_path(sys.argv[1]);v=json.loads(sys.argv[2])
try:m['prepare_layout'](v['prefix'],v['sha'],v['pin'],destination=v['root'])
except m['InstallationError']:raise SystemExit(0)
raise SystemExit(1)
"""
    value = {**installed, "root": str(installed["root"])}
    restarted = subprocess.run(
        [sys.executable, "-I", "-B", "-c", code, module.__file__, json.dumps(value)],
        capture_output=True,
        timeout=15,
    )
    assert restarted.returncode == 0 and restarted.stdout == restarted.stderr == b""
    assert inventory(installed["root"]) == before


def test_32_concurrent_preparers_one_winner_never_adopt(installed):
    def attempt(_):
        try:
            return prepare(installed)
        except module.InstallationError:
            return None

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(attempt, range(32)))
    assert sum(r is not None for r in results) == 1
    assert len(next(r for r in results if r is not None)["directory_pins"]) == 29


@pytest.mark.parametrize("effect", ["mkdir", "fsync"])
def test_partial_failure_retained_restart_denied(installed, monkeypatch, effect):
    original = getattr(module.os, effect)
    calls = []

    def fail(*args, **kwargs):
        calls.append(True)
        if len(calls) == 2:
            raise OSError("TEST response lost")
        return original(*args, **kwargs)

    monkeypatch.setattr(module.os, effect, fail)
    with pytest.raises(module.InstallationError):
        prepare(installed)
    monkeypatch.setattr(module.os, effect, original)
    assert (installed["root"] / "state").is_dir()
    before = inventory(installed["root"])
    with pytest.raises(module.InstallationError):
        prepare(installed)
    assert inventory(installed["root"]) == before


def test_prefix_replacement_after_first_write_no_recapture(installed, monkeypatch):
    original = module.os.mkdir
    root = installed["root"]
    retained = root.with_name("retained")

    def replace(path, *args, **kwargs):
        result = original(path, *args, **kwargs)
        if path == "state":
            root.rename(retained)
            original(root, mode=0o700)
        return result

    monkeypatch.setattr(module.os, "mkdir", replace)
    with pytest.raises(module.InstallationError):
        prepare(installed)
    assert not list(root.iterdir()) and (retained / "state").is_dir()


@pytest.mark.parametrize("mode", ["regular", "symlink", "writable"])
def test_original_manifest_change_before_write_denied(installed, mode):
    path = installed["root"] / "manifest.json"
    if mode == "regular":
        path.write_bytes(path.read_bytes() + b" ")
    elif mode == "symlink":
        saved = path.with_name("retained-manifest")
        path.rename(saved)
        path.symlink_to(saved)
    else:
        path.chmod(0o666)
    before = inventory(installed["root"])
    with pytest.raises(module.InstallationError):
        prepare(installed)
    assert inventory(installed["root"]) == before


@pytest.mark.parametrize("invocation", ["direct", "module"])
def test_standalone_layout_help_no_developer_dependency_or_writes(tmp_path, invocation):
    script = Path(module.__file__).resolve()
    args = (
        [str(script)] if invocation == "direct" else ["-m", "scripts.install_runtime_pilot_inputs"]
    )
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    result = subprocess.run(
        [
            sys.executable,
            "-I" if invocation == "direct" else "-B",
            *args,
            "prepare-layout",
            "--help",
        ],
        cwd=tmp_path if invocation == "direct" else script.parent.parent,
        env=env,
        capture_output=True,
        timeout=15,
    )
    assert result.returncode == 0 and b"--prefix-pin-json" in result.stdout
    assert not list(tmp_path.iterdir())


def test_CLI_no_destination_override_or_secret_output(installed, capsys):
    with pytest.raises(SystemExit) as e:
        module.main(
            [
                "prepare-layout",
                "--prefix",
                installed["prefix"],
                "--manifest-sha256",
                installed["sha"],
                "--prefix-pin-json",
                json.dumps(installed["pin"]),
                "--destination",
                str(installed["root"]),
            ]
        )
    assert e.value.code == 2
    assert not (installed["root"] / "state").exists()
    assert "TEST retained" not in capsys.readouterr().err
