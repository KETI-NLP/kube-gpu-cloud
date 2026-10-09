"""Real archive/pins/staging; synthetic ELF headers/TEST compilation, no GPU."""

import copy
import hashlib
import json
import os
import struct
import subprocess
import sys
import threading
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
import test_runtime_kubelet_ingress as ingress_f
import test_runtime_pilot_inputs as prepare_f
import test_runtime_pilot_install as install_f
from gpu_platform_evidence import canonical
from test_runtime_daemon_overlay import upstream as upstream
from test_runtime_kubelet_frontend import bridge_binary as original_bridge_binary
from test_runtime_kubelet_frontend import coordinator as coordinator
from test_runtime_kubelet_frontend import declaration as declaration
from test_runtime_kubelet_frontend import prepared as prepared
from test_runtime_kubelet_frontend import target as target
from test_runtime_pilot_content_install import content

from scripts import build_runtime_daemon_overlay as build_module
from scripts import install_runtime_pilot_inputs as install_module
from scripts import prepare_runtime_pilot_inputs as module


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def elf(architecture):
    raw = bytearray(64)
    raw[:7] = b"\x7fELF\x02\x01\x01"
    struct.pack_into("<HHI", raw, 16, 2, {"amd64": 62, "arm64": 183}[architecture], 1)
    return bytes(raw) + b"TEST header fixture, not an executable/native grant"


@pytest.fixture
def source(tmp_path):
    value = prepare_f.inputs.__wrapped__(tmp_path)
    root = value["kwargs"]["project_root"]
    agent = root / "packages/p0/src/gpu_platform_agent"
    for name in install_module.FRONTEND_MODULES:
        (agent / name.rsplit("/", 1)[1]).write_bytes(b"# Explicit TEST frontend source\n")
    with zipfile.ZipFile(value["kwargs"]["wheel_dir"] / "p0.whl", "w") as archive:
        for p in sorted(agent.iterdir()):
            archive.writestr("gpu_platform_agent/" + p.name, p.read_bytes())
    native = root / "packages/agent/native/internal/kubeletbridge"
    native.mkdir(parents=True)
    (native / "main.go").write_bytes(b"// Explicit TEST native source\n")
    (native.parent.parent / "go.mod").write_bytes(b"// TEST module, never built\n")
    for path in value["binaries"]:
        path.write_bytes(elf("amd64"))
    binary = tmp_path / (install_module.FRONTEND_BINARY + "-linux-amd64")
    binary.write_bytes(elf("amd64"))
    value["binaries"].append(binary)
    pair = dict(
        profile="gpu-platform-original-runtime-build-pair/v2",
        os="linux",
        architecture="amd64",
        offline_same_overlay_build=True,
        kubelet_frontend_inputs_sha256=build_module.frontend_inventory(root),
        artifacts=[
            dict(
                name=p.name.removesuffix("-linux-amd64"),
                architecture="amd64",
                bytes=p.stat().st_size,
                sha256=sha(p.read_bytes()),
            )
            for p in value["binaries"]
        ],
    )
    value["pair"] = pair

    def save():
        value["kwargs"]["pair_manifest"].write_bytes(canonical(pair))
        value["kwargs"]["pair_sha256"] = sha(canonical(pair))

    value["save_pair"] = save
    save()
    content(value)
    value["kwargs"]["profile"] = install_module.FRONTEND_PROFILE
    return value


def test_new_frontend_capsule_reuses_content_prefix_and_existing_exclusive_staging(
    source, tmp_path
):
    result = prepare_f.build(source)
    value = json.loads((source["kwargs"]["output_dir"] / "manifest.json").read_bytes())
    assert result["contract"] == value["contract"] == install_module.FRONTEND_PROFILE
    assert set(value["kubelet_frontend"]["python_sha256"]) == set(install_module.FRONTEND_MODULES)
    assert value["files"]["bin/" + install_module.FRONTEND_BINARY]["sha256"] == sha(
        source["binaries"][-1].read_bytes()
    )
    fixture = dict(
        capsule=source["kwargs"]["output_dir"] / "inputs.tar",
        pin=result["capsule_sha256"],
        destination=tmp_path / "installed",
    )
    installed = install_f.install(fixture)
    assert installed == value
    assert not installed["daemon_started"] and installed["credentials_and_keys_included"] == 0
    assert (fixture["destination"] / "bin" / install_module.FRONTEND_BINARY).read_bytes() == source[
        "binaries"
    ][-1].read_bytes()
    with pytest.raises(install_module.InstallationError):
        install_f.install(fixture)
    assert not result["execution_allocation_fence_GPU_authority"]


@pytest.mark.parametrize(
    "bad",
    [
        "legacy-pair",
        "legacy-profile",
        "missing",
        "duplicate",
        "architecture",
        "elf",
        "python",
        "native",
        "source",
        "marker",
    ],
)
def test_new_pair_capsule_rejects_mixed_release_or_wrong_inputs_before_output(source, bad):
    pair = source["pair"]
    if bad == "legacy-pair":
        pair["profile"] = "gpu-platform-original-runtime-build-pair/v1"
    elif bad == "legacy-profile":
        source["kwargs"]["profile"] = install_module.CONTENT_PROFILE
    elif bad == "missing":
        pair["artifacts"].pop()
    elif bad == "duplicate":
        pair["artifacts"][-1] = copy.deepcopy(pair["artifacts"][0])
    elif bad == "architecture":
        pair["artifacts"][-1]["architecture"] = "arm64"
    elif bad == "elf":
        raw = elf("arm64")
        source["binaries"][-1].write_bytes(raw)
        pair["artifacts"][-1].update(bytes=len(raw), sha256=sha(raw))
    elif bad == "python":
        pair["kubelet_frontend_inputs_sha256"]["python_sha256"][
            install_module.FRONTEND_MODULES[0]
        ] = "0" * 64
    elif bad == "native":
        pair["kubelet_frontend_inputs_sha256"]["native_sha256"][
            "packages/agent/native/internal/kubeletbridge/main.go"
        ] = "0" * 64
    elif bad == "source":
        (
            source["kwargs"]["project_root"]
            / "packages/agent/native/internal/kubeletbridge/main.go"
        ).write_bytes(b"changed native source")
    else:
        del pair["kubelet_frontend_inputs_sha256"]
    source["save_pair"]()
    with pytest.raises(module.InputCapsuleError):
        prepare_f.build(source)
    assert not source["kwargs"]["output_dir"].exists()


@pytest.mark.parametrize("bad", ["binary", "python", "source", "extra", "downgrade", "elf"])
def test_frontend_archive_contract_tamper_rejected_before_install(source, tmp_path, bad):
    result = prepare_f.build(source)
    fixture = dict(
        capsule=source["kwargs"]["output_dir"] / "inputs.tar",
        pin=result["capsule_sha256"],
        destination=tmp_path / "installed",
    )

    def mutate(entries):
        manifest = next(e for e in entries if e[0].name == "manifest.json")
        body = json.loads(manifest[1])
        frontend = body["kubelet_frontend"]
        if bad == "binary":
            name = "bin/" + install_module.FRONTEND_BINARY
            entries[:] = [e for e in entries if e[0].name != name]
            del body["files"][name]
        elif bad == "python":
            frontend["python_sha256"][install_module.FRONTEND_MODULES[0]] = "0" * 64
        elif bad == "source":
            frontend["source_sha256"] = True
        elif bad == "extra":
            frontend["authority"] = True
        elif bad == "downgrade":
            body["contract"] = install_module.CONTENT_PROFILE
        else:
            name = "bin/" + install_module.FRONTEND_BINARY
            entry = next(e for e in entries if e[0].name == name)
            entry[1] = elf("arm64")
            body["files"][name].update(bytes=len(entry[1]), sha256=sha(entry[1]))
        manifest[1] = canonical(body)

    install_f.rewrite(fixture, mutate)
    with pytest.raises(install_module.InstallationError):
        install_f.install(fixture)
    assert not fixture["destination"].exists()


def test_original_native_source_drift_during_copy_retains_partial_capsule_no_retry(
    source, monkeypatch
):
    original = module.tarfile.TarFile.addfile
    changed = []

    def copy_entry(archive, info, reader=None):
        result = original(archive, info, reader)
        if not changed and info.name == "bin/" + install_module.FRONTEND_BINARY:
            changed.append(True)
            (
                source["kwargs"]["project_root"]
                / "packages/agent/native/internal/kubeletbridge/main.go"
            ).write_bytes(b"TEST concurrent source change")
        return result

    monkeypatch.setattr(module.tarfile.TarFile, "addfile", copy_entry)
    with pytest.raises(module.InputCapsuleError):
        prepare_f.build(source)
    directory = source["kwargs"]["output_dir"]
    original_manifest = (directory / "manifest.json").read_bytes()
    assert (directory / "inputs.tar").exists()
    with pytest.raises(module.InputCapsuleError):
        prepare_f.build(source)
    assert (directory / "manifest.json").read_bytes() == original_manifest


@pytest.mark.parametrize("architecture", ["amd64", "arm64"])
def test_same_creator_overlay_frontend_build_three_targets_and_release_pins(
    upstream, tmp_path, monkeypatch, architecture
):
    go = Path(build_module.__file__).resolve().parents[1] / ".local/serving-v045/research/go/bin/go"
    output = tmp_path / "overlay"
    build_module.generate(upstream, output, go, sandbox_producer=True, creator_custody=True)
    calls = []

    def compile(argv, **kwargs):
        calls.append((argv, kwargs))
        Path(argv[argv.index("-o") + 1]).write_bytes(elf(architecture))

    monkeypatch.setattr(build_module.subprocess, "run", compile)
    result = build_module.build_pair(output, go, architecture, kubelet_frontend=True)
    assert result["profile"] == "gpu-platform-original-runtime-build-pair/v2"
    assert len(calls) == len(result["artifacts"]) == 3
    assert calls[-1][0][-1] == "./internal/kubeletbridge"
    assert result["kubelet_frontend_inputs_sha256"] == build_module.frontend_inventory(
        Path(build_module.__file__).resolve().parents[1]
    )
    assert not result["actual_installation_or_GPU_accepted"]
    for argv, kwargs in calls:
        assert "-modfile=" + str(output / "build.mod") in argv
        assert "-overlay=" + str(output / "overlay.json") in argv
        assert kwargs["env"]["GOPROXY"] == kwargs["env"]["GOSUMDB"] == "off"
    with pytest.raises(build_module.OverlayError):
        build_module.build_pair(output, go, architecture, kubelet_frontend=True)
    assert len(calls) == 3


def test_competing_build_attempt_never_overwrites_original_elf(upstream, tmp_path, monkeypatch):
    go = Path(build_module.__file__).resolve().parents[1] / ".local/serving-v045/research/go/bin/go"
    output = tmp_path / "overlay"
    build_module.generate(upstream, output, go, sandbox_producer=True, creator_custody=True)
    entered, release = threading.Event(), threading.Event()
    calls = []

    def compile(argv, **kwargs):
        calls.append(argv)
        if len(calls) == 1:
            entered.set()
            assert release.wait(10)
        Path(argv[argv.index("-o") + 1]).write_bytes(elf("amd64"))

    monkeypatch.setattr(build_module.subprocess, "run", compile)
    with ThreadPoolExecutor(max_workers=1) as pool:
        winner = pool.submit(build_module.build_pair, output, go, "amd64", kubelet_frontend=True)
        assert entered.wait(5)
        try:
            with pytest.raises(build_module.OverlayError):
                build_module.build_pair(output, go, "amd64", kubelet_frontend=True)
        finally:
            release.set()
        assert len(winner.result(10)["artifacts"]) == 3
    assert len(calls) == 3


@pytest.mark.parametrize("invocation", ["direct", "module"])
def test_builder_help_standalone_and_existing_manifest_imports_stdlib_only(tmp_path, invocation):
    script = Path(build_module.__file__).resolve()
    command = (
        [str(script)] if invocation == "direct" else ["-m", "scripts.build_runtime_daemon_overlay"]
    )
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    result = subprocess.run(
        [sys.executable, "-I", *command, "--help"]
        if invocation == "direct"
        else [sys.executable, *command, "--help"],
        cwd=tmp_path if invocation == "direct" else script.parent.parent,
        env=env,
        capture_output=True,
        timeout=20,
    )
    assert result.returncode == 0 and b"--kubelet-frontend" in result.stdout
    assert not list(tmp_path.iterdir())


@pytest.fixture(scope="module")
def bridge_binary(tmp_path_factory):
    manifest = os.environ.get("GPU_PLATFORM_KUBELET_PAIR_MANIFEST")
    if manifest is None:
        assert "GPU_PLATFORM_KUBELET_PAIR_SHA256" not in os.environ
        return original_bridge_binary.__wrapped__(tmp_path_factory)
    path = Path(manifest)
    assert path.is_absolute() and not path.is_symlink()
    raw = path.read_bytes()
    assert sha(raw) == os.environ["GPU_PLATFORM_KUBELET_PAIR_SHA256"]
    pair = json.loads(raw)
    assert pair["profile"] in {
        "gpu-platform-original-runtime-build-pair/v2",
        install_module.WHOLE_PAIR_PROFILE,
    }
    repo = Path(build_module.__file__).resolve().parents[1]
    whole = pair["profile"] == install_module.WHOLE_PAIR_PROFILE
    assert pair["kubelet_frontend_inputs_sha256"] == (
        build_module.frontend_inventory(repo, whole=True)
        if whole
        else build_module.frontend_inventory(repo)
    )
    artifact = next(a for a in pair["artifacts"] if a["name"] == install_module.FRONTEND_BINARY)
    path = path.parent / (artifact["name"] + "-linux-" + pair["architecture"])
    assert path.is_file() and not path.is_symlink()
    assert path.stat().st_size == artifact["bytes"] and sha(path.read_bytes()) == artifact["sha256"]
    install_module.frontend_elf(path.read_bytes(), pair["architecture"])
    return path


def test_official_bundle_ELF_inherited_launcher_serves_same_original_local_member(prepared):
    owner = prepared["frontend"]
    owner.start()
    for method, request in zip(
        ingress_f.module.METHODS[:3], ingress_f.requests(prepared["frame"]), strict=True
    ):
        assert "raw" in prepared["query"](method, request)
    owner.current()
    owner.stop()
    owner.close()
    assert not prepared["frame"].closed
    assert not prepared["frame"].status()["execution_authority_verified"]


def test_failed_frontend_compile_retains_two_original_ELFs_and_no_retry(
    upstream, tmp_path, monkeypatch
):
    go = Path(build_module.__file__).resolve().parents[1] / ".local/serving-v045/research/go/bin/go"
    output = tmp_path / "overlay"
    build_module.generate(upstream, output, go, sandbox_producer=True, creator_custody=True)
    calls = []

    def compile(argv, **kwargs):
        calls.append(argv)
        Path(argv[argv.index("-o") + 1]).write_bytes(elf("amd64"))
        if argv[-1] == "./internal/kubeletbridge":
            raise subprocess.CalledProcessError(1, argv)

    monkeypatch.setattr(build_module.subprocess, "run", compile)
    with pytest.raises(subprocess.CalledProcessError):
        build_module.build_pair(output, go, "amd64", kubelet_frontend=True)
    originals = {p: p.read_bytes() for p in output.glob("*-linux-amd64")}
    assert len(originals) == 3 and not (output / "pair-linux-amd64.json").exists()
    with pytest.raises(build_module.OverlayError):
        build_module.build_pair(output, go, "amd64", kubelet_frontend=True)
    assert len(calls) == 3 and all(p.read_bytes() == raw for p, raw in originals.items())


def test_frontend_source_drift_after_first_ELF_prevents_next_compile(
    upstream, tmp_path, monkeypatch
):
    go = Path(build_module.__file__).resolve().parents[1] / ".local/serving-v045/research/go/bin/go"
    output = tmp_path / "overlay"
    build_module.generate(upstream, output, go, sandbox_producer=True, creator_custody=True)
    original = build_module.frontend_inventory
    calls = []

    def inventory(root):
        result = original(root)
        if calls:
            result["python_sha256"][install_module.FRONTEND_MODULES[0]] = "0" * 64
        return result  # Explicit TEST changed observation; repository bytes untouched.

    def compile(argv, **kwargs):
        calls.append(argv)
        Path(argv[argv.index("-o") + 1]).write_bytes(elf("amd64"))

    monkeypatch.setattr(build_module, "frontend_inventory", inventory)
    monkeypatch.setattr(build_module.subprocess, "run", compile)
    with pytest.raises(build_module.OverlayError):
        build_module.build_pair(output, go, "amd64", kubelet_frontend=True)
    assert len(calls) == 1 and not (output / "pair-linux-amd64.json").exists()


def test_frontend_requires_original_creator_overlay_before_attempt(upstream, tmp_path, monkeypatch):
    go = Path(build_module.__file__).resolve().parents[1] / ".local/serving-v045/research/go/bin/go"
    output = tmp_path / "overlay"
    build_module.generate(upstream, output, go)
    monkeypatch.setattr(build_module.subprocess, "run", lambda *_a, **_kw: pytest.fail("compiler"))
    with pytest.raises(build_module.OverlayError):
        build_module.build_pair(output, go, "amd64", kubelet_frontend=True)
    assert not list(output.glob("kubelet-build-*"))


@pytest.mark.parametrize("bad", ["header", "machine", "version", "kind", "short"])
def test_frontend_ELF_target_validation_is_closed_not_label_based(bad):
    raw = bytearray(elf("amd64"))
    if bad == "header":
        raw[5] = 2
    elif bad == "machine":
        struct.pack_into("<H", raw, 18, 183)
    elif bad == "version":
        struct.pack_into("<I", raw, 20, 0)
    elif bad == "kind":
        struct.pack_into("<H", raw, 16, 1)
    else:
        raw = raw[:63]
    with pytest.raises(install_module.InstallationError):
        install_module.frontend_elf(bytes(raw), "amd64")
