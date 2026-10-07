"""Real file/hash/archive/CAS checks; binaries/wheels are explicit TEST inputs.

No compiled daemon, Pod, creator, allocation, OS, fence or install claim here.
The actual material is separately checked using the real paired ELF/wheels.
"""

import hashlib
import json
import os
import stat
import subprocess
import sys
import tarfile
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
import test_runtime_image as image_f
from gpu_platform_evidence import canonical

from scripts import prepare_runtime_pilot_inputs as module
from scripts.verify_release_install import MODULES


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


@pytest.mark.parametrize("invocation", ["direct", "module"])
def test_cli_help_without_development_pythonpath(invocation, tmp_path):
    script = Path(module.__file__).resolve()
    command = (
        [str(script)] if invocation == "direct" else ["-m", "scripts.prepare_runtime_pilot_inputs"]
    )
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    result = subprocess.run(
        [sys.executable, *command, "--help"],
        cwd=tmp_path if invocation == "direct" else script.parent.parent,
        env=env,
        capture_output=True,
        timeout=20,
        check=False,
    )
    assert result.returncode == 0 and b"--pair-sha256" in result.stdout
    assert not list(tmp_path.iterdir())


@pytest.fixture
def inputs(tmp_path):
    image, reference, *_ = image_f.make_archive(tmp_path)
    project, wheels, deps = (tmp_path / n for n in ["project", "wheels", "deps"])
    wheels.mkdir()
    deps.mkdir()
    source = []
    for rank, name in enumerate(MODULES.values()):
        directory = project / "packages" / ("p" + str(rank)) / "src" / name
        directory.mkdir(parents=True)
        path = directory / "__init__.py"
        path.write_bytes(b'"""TEST package, no execution authority."""\n')
        source.append(path)
        with zipfile.ZipFile(wheels / ("p" + str(rank) + ".whl"), "w") as archive:
            archive.writestr(name + "/__init__.py", path.read_bytes())
    dep = deps / "fixturedep-1.0-py3-none-any.whl"
    dep.write_bytes(b"explicit TEST dependency bytes, not an installable wheel")
    dep.chmod(0o600)  # Preserve the existing owner/non-group-writable dependency contract.
    requirements = tmp_path / "requirements.txt"
    requirements.write_text("fixturedep==1.0 --hash=sha256:" + sha(dep.read_bytes()) + "\n")
    artifacts, binaries = [], []
    for name in ["containerd", "containerd-shim-gpu-platform-v1"]:
        path = tmp_path / (name + "-linux-amd64")
        path.write_bytes(b"TEST opaque build input, never executed: " + name.encode())
        binaries.append(path)
        artifacts.append(
            dict(
                name=name,
                architecture="amd64",
                bytes=path.stat().st_size,
                sha256=sha(path.read_bytes()),
            )
        )
    pair = tmp_path / "pair.json"
    pair.write_bytes(
        canonical(
            dict(
                profile="gpu-platform-original-runtime-build-pair/v1",
                os="linux",
                architecture="amd64",
                offline_same_overlay_build=True,
                artifacts=artifacts,
            )
        )
    )
    prefix = module.PREFIX
    config = tmp_path / "runtime.toml"
    text = f'''version = 3
root = "{prefix}/root"
state = "{prefix}/state"
disabled_plugins = ["io.containerd.nri.v1.nri"]
[grpc]
address = "{prefix}/state/containerd.sock"
[plugins."io.containerd.cri.v1.images"]
snapshotter = "native"
[plugins."io.containerd.cri.v1.images".pinned_images]
sandbox = "{reference}"
[plugins."io.containerd.cri.v1.runtime"]
netns_mounts_under_state_dir = true
[plugins."io.containerd.cri.v1.runtime".cni]
bin_dirs = ["{prefix}/cni/bin"]
conf_dir = "{prefix}/cni/conf"
[plugins."io.containerd.cri.v1.runtime".containerd]
default_runtime_name = "gpu-platform"
'''
    for handler in ["gpu-platform", "runc"]:
        table = 'plugins."io.containerd.cri.v1.runtime".containerd.runtimes.' + handler
        text += f'''[{table}]
runtime_type = "{module.RUNTIME}"
runtime_path = "{prefix}/bin/containerd-shim-gpu-platform-v1"
sandboxer = "podsandbox"
snapshotter = "native"
[{table}.options]
BinaryName = "{prefix}/python/bin/gpu-platform-runtime-cri"
Root = "{prefix}/native"
SystemdCgroup = false
NoNewKeyring = true
NoPivotRoot = true
IoUid = 0
IoGid = 0
'''
    config.write_text(text)
    uv = tmp_path / "uv"
    uv.write_bytes(b"TEST uv input, never executed")
    kwargs = dict(
        project_root=project,
        pair_manifest=pair,
        pair_sha256=sha(pair.read_bytes()),
        wheel_dir=wheels,
        dependency_requirements=requirements,
        dependency_wheelhouse=deps,
        image_archive=Path(image),
        image_reference=reference,
        runtime_config=config,
        uv_binary=uv,
        output_dir=tmp_path / "output",
    )
    return dict(kwargs=kwargs, sources=source, binaries=binaries, dep=dep, config=config)


def build(s):
    return module.prepare_runtime_pilot_inputs(**s["kwargs"])


def fresh(s):
    raw = s["config"].read_text().replace(module.PREFIX, module.FRESH_PREFIX)
    raw = raw.replace("[grpc]\n", "[grpc]\nuid = 0\ngid = 0\n")
    raw += (
        f'\n[ttrpc]\naddress = "{module.FRESH_PREFIX}/state/containerd.ttrpc"\nuid = 0\ngid = 0\n'
    )
    s["config"].write_text(raw)
    s["kwargs"]["profile"] = module.FRESH_PROFILE
    return s


def test_fresh_capsule_fixed_prefix_and_legacy_payload_preserved(inputs):
    result = build(fresh(inputs))
    manifest = json.loads((inputs["kwargs"]["output_dir"] / "manifest.json").read_bytes())
    assert result["contract"] == manifest["contract"] == module.FRESH_PROFILE
    assert manifest["installation_prefix"] == module.FRESH_PREFIX
    assert manifest["package_payload"]
    assert not manifest["pilot_installed"] and not manifest["daemon_started"]
    assert manifest["credentials_and_keys_included"] == 0


@pytest.mark.parametrize("bad", ["unknown-profile", "legacy-config", "legacy-profile", "foreign"])
def test_fresh_capsule_profile_config_mismatch_no_output(inputs, bad):
    s = fresh(inputs)
    if bad == "unknown-profile":
        s["kwargs"]["profile"] = module.FRESH_PROFILE + "/arbitrary"
    elif bad == "legacy-profile":
        s["kwargs"]["profile"] = module.PROFILE
    else:
        replacement = module.PREFIX if bad == "legacy-config" else "/var/lib/containerd"
        s["config"].write_text(s["config"].read_text().replace(module.FRESH_PREFIX, replacement))
    with pytest.raises(module.InputCapsuleError):
        build(s)
    assert not s["kwargs"]["output_dir"].exists()


@pytest.mark.parametrize("bad", ["foreign-ttrpc", "boolean-owner"])
def test_fresh_listener_path_and_owner_closed_before_output(inputs, bad):
    s = fresh(inputs)
    raw = s["config"].read_text()
    raw = (
        raw.replace(
            module.FRESH_PREFIX + "/state/containerd.ttrpc", "/run/containerd/containerd.ttrpc"
        )
        if bad == "foreign-ttrpc"
        else raw.replace("uid = 0", "uid = false")
    )
    s["config"].write_text(raw)
    with pytest.raises(module.InputCapsuleError):
        build(s)
    assert not s["kwargs"]["output_dir"].exists()


def test_original_bytes_inventory_private_output_and_no_grant(inputs):
    s = inputs
    result = build(s)
    directory = s["kwargs"]["output_dir"]
    assert stat.S_IMODE(directory.stat().st_mode) == 0o700
    assert stat.S_IMODE((directory / "inputs.tar").stat().st_mode) == 0o600
    manifest = json.loads((directory / "manifest.json").read_bytes())
    assert result["regular_files"] == len(manifest["files"]) + 1 == 15
    assert not manifest["pilot_installed"] and not manifest["daemon_started"]
    assert manifest["metadata_is_not_execution_authority"]
    assert manifest["credentials_and_keys_included"] == 0
    assert manifest["pending_required_original_inputs"] == list(module.PENDING)
    with tarfile.open(directory / "inputs.tar") as archive:
        assert len(archive.getmembers()) == result["regular_files"]
        for name, value in manifest["files"].items():
            raw = archive.extractfile(name).read()
            assert sha(raw) == value["sha256"] and len(raw) == value["bytes"]
            assert archive.getmember(name).isfile()
    assert result["capsule_bytes"] == (directory / "inputs.tar").stat().st_size
    assert result["capsule_sha256"] == sha((directory / "inputs.tar").read_bytes())


@pytest.mark.parametrize(
    "bad",
    [
        "pair-pin",
        "pair-duplicate",
        "artifact-bytes",
        "artifact-symlink",
        "source-drift",
        "extra-wheel",
        "dependency-hash",
        "image-symlink",
        "ordinary-runc",
        "alias-netns",
        "foreign-root",
        "boolean-IoUid",
        "pair-symlink",
        "uv-fifo",
        "relative-input",
    ],
)
def test_unapproved_unsafe_or_changed_inputs_reject_before_output(inputs, bad, tmp_path):
    s, kwargs = inputs, inputs["kwargs"]
    if bad == "pair-pin":
        kwargs["pair_sha256"] = "0" * 64
    elif bad == "pair-duplicate":
        raw = kwargs["pair_manifest"].read_bytes()
        kwargs["pair_manifest"].write_bytes(b'{"os":"foreign",' + raw[1:])
        kwargs["pair_sha256"] = sha(kwargs["pair_manifest"].read_bytes())
    elif bad == "artifact-bytes":
        s["binaries"][0].write_bytes(b"changed artifact")
    elif bad in {"artifact-symlink", "image-symlink", "pair-symlink"}:
        path = (
            s["binaries"][0]
            if bad == "artifact-symlink"
            else kwargs["image_archive"]
            if bad == "image-symlink"
            else kwargs["pair_manifest"]
        )
        original = tmp_path / "retained-input"
        path.rename(original)
        path.symlink_to(original)
    elif bad == "source-drift":
        s["sources"][0].write_bytes(b"changed source")
    elif bad == "extra-wheel":
        (kwargs["wheel_dir"] / "extra.whl").write_bytes(b"extra")
    elif bad == "dependency-hash":
        s["dep"].write_bytes(b"changed dependency")
    elif bad == "uv-fifo":
        kwargs["uv_binary"].unlink()
        os.mkfifo(kwargs["uv_binary"])
    elif bad == "relative-input":
        kwargs["wheel_dir"] = "relative"
    else:
        text = s["config"].read_text()
        change = {
            "ordinary-runc": (module.RUNTIME, "io.containerd.runc.v2"),
            "alias-netns": (
                "netns_mounts_under_state_dir = true",
                "netns_mounts_under_state_dir = false",
            ),
            "foreign-root": (module.PREFIX + "/root", "/var/lib/containerd"),
            "boolean-IoUid": ("IoUid = 0", "IoUid = false"),
        }[bad]
        s["config"].write_text(text.replace(*change))
    with pytest.raises(module.InputCapsuleError, match="^RuntimePilotOfflineInputsRejected$"):
        build(s)
    assert not kwargs["output_dir"].exists()


def test_32_same_output_contenders_one_immutable_capsule(inputs):
    def attempt(_):
        try:
            return build(inputs)
        except module.InputCapsuleError:
            return None

    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(attempt, range(32)))
    assert len([r for r in results if r is not None]) == 1
    original = (inputs["kwargs"]["output_dir"] / "inputs.tar").read_bytes()
    with pytest.raises(module.InputCapsuleError):
        build(inputs)  # Restart does not adopt or overwrite an existing output.
    assert (inputs["kwargs"]["output_dir"] / "inputs.tar").read_bytes() == original


def test_partial_fsync_failure_retained_and_restart_never_overwrites(inputs, monkeypatch):
    original = module.os.fsync

    def failed(_):
        raise OSError("TEST fsync failure")

    monkeypatch.setattr(module.os, "fsync", failed)
    with pytest.raises(module.InputCapsuleError):
        build(inputs)
    directory = inputs["kwargs"]["output_dir"]
    raw = (directory / "manifest.json").read_bytes()
    monkeypatch.setattr(module.os, "fsync", original)
    with pytest.raises(module.InputCapsuleError):
        build(inputs)
    assert (directory / "manifest.json").read_bytes() == raw


def test_input_mutation_during_copy_keeps_failed_output_not_a_receipt(inputs, monkeypatch):
    original = module.tarfile.TarFile.addfile

    def changed(archive, member, fileobj=None):
        value = original(archive, member, fileobj)
        if member.name == "bin/containerd":
            inputs["binaries"][0].write_bytes(b"changed while copying original FD")
        return value

    monkeypatch.setattr(module.tarfile.TarFile, "addfile", changed)
    with pytest.raises(module.InputCapsuleError):
        build(inputs)
    directory = inputs["kwargs"]["output_dir"]
    assert (directory / "manifest.json").is_file() and (directory / "inputs.tar").is_file()
    raw = (directory / "manifest.json").read_bytes()
    with pytest.raises(module.InputCapsuleError):
        build(inputs)
    assert (directory / "manifest.json").read_bytes() == raw


def test_hardlinked_readonly_installer_input_is_not_an_authority_grant(inputs, tmp_path):
    os.link(inputs["kwargs"]["uv_binary"], tmp_path / "retained-uv")
    assert build(inputs)["execution_allocation_fence_GPU_authority"] is False


def test_shared_development_cache_is_readable_not_runtime_custody(inputs, tmp_path):
    cache = tmp_path / "shared-cache"
    cache.mkdir()
    cache.chmod(0o775)
    original = inputs["kwargs"]["uv_binary"]
    original.rename(cache / "uv")
    inputs["kwargs"]["uv_binary"] = cache / "uv"
    assert build(inputs)["execution_allocation_fence_GPU_authority"] is False
    assert stat.S_IMODE(cache.stat().st_mode) == 0o775


def test_symlink_ancestor_is_never_followed_even_in_a_build_cache(inputs, tmp_path):
    cache = tmp_path / "aliased-cache"
    cache.symlink_to(tmp_path, target_is_directory=True)
    inputs["kwargs"]["uv_binary"] = cache / "uv"
    with pytest.raises(module.InputCapsuleError):
        build(inputs)
    assert not inputs["kwargs"]["output_dir"].exists()
