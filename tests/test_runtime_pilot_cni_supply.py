"""Real byte/pin supply; ELF/config/custody are explicit TEST, no CNI execution."""

import hashlib
import json
import struct
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path

import pytest
import test_runtime_pilot_layout as layout

from scripts import install_runtime_pilot_inputs as module

installed = layout.installed


def metadata(path, original):
    i = path.stat()
    return dict(
        path=original,
        device=i.st_dev,
        inode=i.st_ino,
        owner=i.st_uid,
        mode=i.st_mode,
        bytes=i.st_size,
        sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
    )


@pytest.fixture
def inputs(installed, tmp_path):
    value = deepcopy(installed)
    prepared = layout.prepare(value)
    value["directory_pins"] = {
        n: p
        for n, p in prepared["directory_pins"].items()
        if n in {str(value["root"] / p) for p in ("cni", "cni/bin", "cni/conf")}
    }
    original = tmp_path / "original"
    original.mkdir(mode=0o700)
    conf = original / "etc/cni/net.d"
    bins = original / "opt/cni/bin"
    conf.mkdir(parents=True, mode=0o700)
    bins.mkdir(parents=True, mode=0o700)
    for directory in original.rglob("*"):
        if directory.is_dir():
            directory.chmod(0o700)
    key = conf / "calico-kubeconfig"
    key.write_bytes(b"TEST protected credential NEVER copied")
    key.chmod(0o600)
    config = conf / "10-canal.conflist"
    config.write_text(
        json.dumps(
            dict(
                name="k8s-pod-network",
                cniVersion="0.3.1",
                plugins=[
                    dict(
                        type="calico",
                        datastore_type="kubernetes",
                        ipam=dict(type="host-local"),
                        kubernetes=dict(kubeconfig="/etc/cni/net.d/calico-kubeconfig"),
                    ),
                    dict(type="portmap"),
                    dict(type="bandwidth"),
                ],
            )
        )
    )
    config.chmod(0o600)
    elf = bytearray(64)
    elf[:7] = b"\x7fELF\x02\x01\x01"
    struct.pack_into("<HHI", elf, 16, 2, 62, 1)
    binary_pins = {}
    for name in ("loopback", "calico", "host-local", "portmap", "bandwidth"):
        path = bins / name
        path.write_bytes(bytes(elf) + b"TEST not executable authority")
        path.chmod(0o755)
        binary_pins[name] = metadata(path, "/opt/cni/bin/" + name)
    value["original_root"] = original
    value["inputs"] = dict(
        profile="gpu-platform-original-canal-cni-inputs/v1",
        config=metadata(config, "/etc/cni/net.d/10-canal.conflist"),
        credential=metadata(key, "/etc/cni/net.d/calico-kubeconfig"),
        binaries=binary_pins,
    )
    return value


def prepare(value):
    return module.prepare_cni(
        value["prefix"],
        value["sha"],
        value["pin"],
        value["directory_pins"],
        value["inputs"],
        destination=value["root"],
        original_root=value["original_root"],
    )


def test_exact_original_bytes_no_credential_copy_no_execution(inputs):
    old = layout.inventory(inputs["root"])
    originals = layout.inventory(inputs["original_root"])
    result = prepare(inputs)
    assert len(result["copied_files"]) == 6 and not result["credential_copied"]
    assert not result["CNI_executed"] and not result["daemon_started"]
    assert (
        result["host_network_changes"] == 0
        and not result["source_native_allocation_fence_rights_created"]
    )
    now = layout.inventory(inputs["root"])
    assert all(now[n] == v for n, v in old.items())
    assert layout.inventory(inputs["original_root"]) == originals
    for name, want in result["original_file_sha256"].items():
        assert hashlib.sha256((inputs["root"] / name).read_bytes()).hexdigest() == want
    assert not any(
        b"TEST protected credential" in p.read_bytes()
        for p in inputs["root"].rglob("*")
        if p.is_file()
    )
    with pytest.raises(module.InstallationError):
        prepare(inputs)
    assert layout.inventory(inputs["root"]) == now


@pytest.mark.parametrize(
    "bad",
    [
        "prefix",
        "manifest",
        "directory-pin",
        "bool",
        "config-hash",
        "credential-hash",
        "binary-path",
        "profile",
        "extra-binary",
        "missing-binary",
    ],
)
def test_bad_inputs_before_writes(inputs, bad):
    v = deepcopy(inputs)
    if bad == "prefix":
        v["prefix"] = "/unapproved"
    elif bad == "manifest":
        v["sha"] = "f" * 64
    elif bad == "directory-pin":
        next(iter(v["directory_pins"].values()))["inode"] += 1
    elif bad == "bool":
        v["pin"]["device"] = True
    elif bad == "config-hash":
        v["inputs"]["config"]["sha256"] = "f" * 64
    elif bad == "credential-hash":
        v["inputs"]["credential"]["sha256"] = "f" * 64
    elif bad == "binary-path":
        v["inputs"]["binaries"]["calico"]["path"] = "/unapproved"
    elif bad == "profile":
        v["inputs"]["profile"] += "-unapproved"
    elif bad == "extra-binary":
        v["inputs"]["binaries"]["calico-ipam"] = v["inputs"]["binaries"]["calico"]
    else:
        del v["inputs"]["binaries"]["host-local"]
    before = layout.inventory(v["root"])
    with pytest.raises(module.InstallationError):
        prepare(v)
    assert layout.inventory(v["root"]) == before


@pytest.mark.parametrize(
    "bad", ["inline-credential", "other-network", "other-ipam", "order", "architecture", "link"]
)
def test_source_hash_alone_not_closed_profile_or_ELF_or_regular_file(inputs, bad):
    config = inputs["original_root"] / "etc/cni/net.d/10-canal.conflist"
    raw = json.loads(config.read_bytes())
    if bad == "inline-credential":
        raw["plugins"][0]["kubernetes"]["token"] = "TEST secret"
    elif bad == "other-network":
        raw["name"] = "TEST foreign"
    elif bad == "other-ipam":
        raw["plugins"][0]["ipam"]["type"] = "calico-ipam"
    elif bad == "order":
        raw["plugins"].reverse()
    if bad in {"architecture", "link"}:
        binary = inputs["original_root"] / "opt/cni/bin/calico"
        if bad == "link":
            binary.rename(binary.with_name("retained"))
            binary.symlink_to(binary.with_name("retained"))
        else:
            data = bytearray(binary.read_bytes())
            struct.pack_into("<H", data, 18, 183)
            binary.write_bytes(data)
        inputs["inputs"]["binaries"]["calico"] = metadata(binary, "/opt/cni/bin/calico")
    else:
        config.write_text(json.dumps(raw))
        inputs["inputs"]["config"] = metadata(config, "/etc/cni/net.d/10-canal.conflist")
    before = layout.inventory(inputs["root"])
    with pytest.raises(module.InstallationError):
        prepare(inputs)
    assert layout.inventory(inputs["root"]) == before


def test_32_competitors_one_winner(inputs):
    def attempt(_):
        try:
            return prepare(inputs)
        except module.InstallationError:
            return None

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(attempt, range(32)))
    assert sum(v is not None for v in results) == 1


def test_partial_write_preserved_fresh_process_never_adopts(inputs, monkeypatch):
    original = module.write
    calls = []

    def fail(*args):
        calls.append(True)
        if len(calls) == 2:
            raise OSError("TEST interrupted supply")
        return original(*args)

    monkeypatch.setattr(module, "write", fail)
    with pytest.raises(module.InstallationError):
        prepare(inputs)
    monkeypatch.setattr(module, "write", original)
    assert (inputs["root"] / "cni/bin/loopback").is_file()
    before = layout.inventory(inputs["root"])
    value = dict(inputs)
    value.update(root=str(value["root"]), original_root=str(value["original_root"]))
    code = """
import json,runpy,sys
m=runpy.run_path(sys.argv[1]);v=json.loads(sys.argv[2])
try:m['prepare_cni'](v['prefix'],v['sha'],v['pin'],v['directory_pins'],v['inputs'],destination=v['root'],original_root=v['original_root'])
except m['InstallationError']:raise SystemExit(0)
raise SystemExit(1)
"""
    restarted = subprocess.run(
        [sys.executable, "-I", "-B", "-c", code, module.__file__, json.dumps(value)],
        capture_output=True,
        timeout=15,
    )
    assert restarted.returncode == 0 and restarted.stdout == restarted.stderr == b""
    assert layout.inventory(inputs["root"]) == before


def test_directory_replaced_after_first_write_no_recapture(inputs, monkeypatch):
    original = module.write
    root = inputs["root"] / "cni/bin"

    def swap(*args):
        original(*args)
        root.rename(root.with_name("retained-bin"))
        root.mkdir(mode=0o700)

    monkeypatch.setattr(module, "write", swap)
    with pytest.raises(module.InstallationError):
        prepare(inputs)
    assert not list(root.iterdir()) and (root.with_name("retained-bin") / "loopback").is_file()


@pytest.mark.parametrize("changed", ["config", "credential", "binary", "copied"])
def test_original_or_copied_bytes_change_after_first_write_retained(inputs, monkeypatch, changed):
    original = module.write
    calls = []

    def mutate(*args):
        original(*args)
        calls.append(True)
        if len(calls) == 1:
            names = {
                "config": inputs["original_root"] / "etc/cni/net.d/10-canal.conflist",
                "credential": inputs["original_root"] / "etc/cni/net.d/calico-kubeconfig",
                "binary": inputs["original_root"] / "opt/cni/bin/calico",
                "copied": inputs["root"] / "cni/bin/loopback",
            }
            path = names[changed]
            path.write_bytes(path.read_bytes() + b"TEST drift")

    monkeypatch.setattr(module, "write", mutate)
    with pytest.raises(module.InstallationError):
        prepare(inputs)
    assert calls == [True]
    assert (inputs["root"] / "cni/bin/loopback").is_file()
    assert not list((inputs["root"] / "cni/conf").iterdir())


def test_standalone_CLI_no_staging_override_or_dependency(tmp_path):
    script = Path(module.__file__).resolve()
    r = subprocess.run(
        [sys.executable, "-I", "-B", str(script), "prepare-cni", "--help"],
        cwd=tmp_path,
        capture_output=True,
        timeout=15,
    )
    assert r.returncode == 0 and b"--directory-pins-json" in r.stdout
    assert b"--destination" not in r.stdout and b"--original-root" not in r.stdout
    assert not list(tmp_path.iterdir())
