"""Real immutable archive/pins and bundled local IO; TEST authority/ELF fixtures."""

import json
import os
import subprocess
import sys
import threading
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
import test_runtime_kubelet_artifacts as legacy
import test_runtime_kubelet_events as stream
import test_runtime_pilot_inputs as prepare_f
import test_runtime_pilot_install as install_f
from gpu_platform_evidence import canonical

from scripts import build_runtime_daemon_overlay as builder
from scripts import install_runtime_pilot_inputs as installer
from scripts import prepare_runtime_pilot_inputs as packer
from scripts.verify_release_install import MODULES, _runtime_payload

upstream = legacy.upstream
target = stream.target
declaration = stream.declaration
coordinator = stream.coordinator
daemon = stream.daemon
prepared = stream.prepared
routed = stream.routed


@pytest.fixture(scope="module")
def bridge_binary(tmp_path_factory):
    path = os.environ.get("GPU_PLATFORM_KUBELET_PAIR_MANIFEST")
    if path is not None:
        assert json.loads(Path(path).read_bytes())["profile"] == installer.WHOLE_PAIR_PROFILE
    return legacy.bridge_binary.__wrapped__(tmp_path_factory)


@pytest.fixture
def source(tmp_path):
    value = legacy.source.__wrapped__(tmp_path)
    root = value["kwargs"]["project_root"]
    old_prefix = str(
        installer.content_prefix(legacy.sha(canonical(installer.source_payload(root))))
    )
    for name in installer.WHOLE_REQUIRED_PAYLOAD:
        module, leaf = name.split("/", 1)
        package = next((root / "packages").glob("*/src/" + module))
        path = package / leaf
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"# TEST source, no runtime permission\n")
    for name in installer.WHOLE_NATIVE_INPUTS:
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"// TEST source, never compiled as an authority\n")
    for index, module in enumerate(MODULES.values()):
        package = next((root / "packages").glob("*/src/" + module))
        with zipfile.ZipFile(
            value["kwargs"]["wheel_dir"] / ("p" + str(index) + ".whl"), "w"
        ) as archive:
            for path in sorted(package.rglob("*")):
                if path.is_file():
                    archive.writestr(path.relative_to(package.parent).as_posix(), path.read_bytes())
    prefix = str(installer.content_prefix(legacy.sha(canonical(installer.source_payload(root)))))
    value["config"].write_text(value["config"].read_text().replace(old_prefix, prefix))
    value["pair"]["profile"] = installer.WHOLE_PAIR_PROFILE
    value["pair"]["kubelet_frontend_inputs_sha256"] = builder.frontend_inventory(root, whole=True)
    value["save_pair"]()
    value["kwargs"]["profile"] = installer.WHOLE_FRONTEND_PROFILE
    # Explicit TEST ELF header, not a runnable or native authority substitute.
    value["kwargs"]["uv_binary"].write_bytes(legacy.elf("amd64"))
    return value


def test_whole_contract_covers_existing_full_payload_and_legacy_stays_eight(source, tmp_path):
    assert set(installer.PACKAGE_MODULES) == set(MODULES.values())
    assert len(installer.FRONTEND_MODULES) == 8
    root = source["kwargs"]["project_root"]
    original = builder.frontend_inventory(root)
    whole = builder.frontend_inventory(root, whole=True)
    assert set(original["python_sha256"]) == set(installer.FRONTEND_MODULES)
    assert whole["package_payload_sha256"] == _runtime_payload(source["kwargs"]["wheel_dir"], root)
    assert set(whole["native_sha256"]) == set(installer.WHOLE_NATIVE_INPUTS)
    result = prepare_f.build(source)
    fixture = dict(
        capsule=source["kwargs"]["output_dir"] / "inputs.tar",
        pin=result["capsule_sha256"],
        destination=tmp_path / "installed",
    )
    manifest = install_f.install(fixture)
    assert manifest["contract"] == installer.WHOLE_FRONTEND_PROFILE
    assert manifest["kubelet_frontend"]["inputs_sha256"] == whole
    assert manifest["kubelet_frontend"]["source_sha256"] == installer.whole_frontend_inputs(whole)
    assert manifest["kubelet_frontend"]["protocol"] == "GPCRID05"
    assert not manifest["daemon_started"] and manifest["credentials_and_keys_included"] == 0
    before = (fixture["destination"] / "manifest.json").read_bytes()
    with pytest.raises(installer.InstallationError):
        install_f.install(fixture)
    assert (fixture["destination"] / "manifest.json").read_bytes() == before


@pytest.mark.parametrize(
    "bad",
    [
        "pair-v2",
        "capsule-v5",
        "native-hash",
        "payload-hash",
        "native-missing",
        "native-extra",
        "payload-missing",
        "marker",
        "source-helper",
        "source-data",
    ],
)
def test_whole_pair_or_current_inputs_mismatch_has_no_output(source, bad):
    pair = source["pair"]
    inputs = pair["kubelet_frontend_inputs_sha256"]
    if bad == "pair-v2":
        pair["profile"] = "gpu-platform-original-runtime-build-pair/v2"
    elif bad == "capsule-v5":
        source["kwargs"]["profile"] = installer.FRONTEND_PROFILE
    elif bad == "native-hash":
        inputs["native_sha256"]["packages/agent/native/internal/kubeletbridge/events.go"] = "0" * 64
    elif bad == "payload-hash":
        inputs["package_payload_sha256"]["gpu_platform_evidence/runtime_cri_events.py"] = "0" * 64
    elif bad == "native-missing":
        del inputs["native_sha256"]["packages/agent/native/internal/kubeletbridge/events.go"]
    elif bad == "native-extra":
        inputs["native_sha256"]["packages/agent/native/unissued.go"] = "0" * 64
    elif bad == "payload-missing":
        del inputs["package_payload_sha256"]["gpu_platform_agent/runtime_kubelet_packet.py"]
    elif bad == "marker":
        del pair["kubelet_frontend_inputs_sha256"]
    else:
        name = "runtime_cri_events.py" if bad == "source-helper" else "proto/cri/api.pb"
        evidence = next(
            (source["kwargs"]["project_root"] / "packages").glob("*/src/gpu_platform_evidence")
        )
        (evidence / name).write_bytes(b"changed TEST source")
    source["save_pair"]()
    with pytest.raises(packer.InputCapsuleError):
        prepare_f.build(source)
    assert not source["kwargs"]["output_dir"].exists()


@pytest.mark.parametrize(
    "bad",
    [
        "hash",
        "native-missing",
        "native-extra",
        "payload-missing",
        "payload-difference",
        "protocol",
        "protocol-type",
        "old-shape",
        "extra",
        "downgrade",
        "path",
        "boolean-hash",
        "module-missing",
    ],
)
def test_whole_manifest_tamper_even_rehashed_never_consumes_destination(source, tmp_path, bad):
    result = prepare_f.build(source)
    fixture = dict(
        capsule=source["kwargs"]["output_dir"] / "inputs.tar",
        pin=result["capsule_sha256"],
        destination=tmp_path / "installed",
    )

    def mutate(entries):
        row = next(e for e in entries if e[0].name == "manifest.json")
        body = json.loads(row[1])
        front = body["kubelet_frontend"]
        inputs = front["inputs_sha256"]
        if bad == "hash":
            front["source_sha256"] = "0" * 64
        elif bad == "native-missing":
            del inputs["native_sha256"]["packages/agent/native/internal/kubeletbridge/events.go"]
        elif bad == "native-extra":
            inputs["native_sha256"]["packages/agent/native/unissued.go"] = "0" * 64
        elif bad == "payload-missing":
            del inputs["package_payload_sha256"]["gpu_platform_evidence/runtime_cri_events.py"]
        elif bad == "payload-difference":
            inputs["package_payload_sha256"]["gpu_platform_evidence/runtime_cri_events.py"] = (
                "0" * 64
            )
        elif bad.startswith("protocol"):
            front["protocol"] = True if bad == "protocol-type" else "GPCRID04"
        elif bad == "old-shape":
            del front["inputs_sha256"]
            front["python_sha256"] = {}
        elif bad == "extra":
            front["authority"] = True
        elif bad == "downgrade":
            body["contract"] = installer.FRONTEND_PROFILE
        elif bad == "path":
            inputs["package_payload_sha256"]["gpu_platform_evidence/../escape"] = "0" * 64
        elif bad == "boolean-hash":
            inputs["package_payload_sha256"]["gpu_platform_evidence/runtime_cri_events.py"] = True
        else:
            inputs["package_payload_sha256"] = {
                n: h
                for n, h in inputs["package_payload_sha256"].items()
                if not n.startswith("gpu_platform_sdk/")
            }
        if bad not in {"hash", "old-shape"}:
            front["source_sha256"] = legacy.sha(canonical(inputs))
        row[1] = canonical(body)

    install_f.rewrite(fixture, mutate)
    with pytest.raises(installer.InstallationError):
        install_f.install(fixture)
    assert not fixture["destination"].exists()


@pytest.mark.parametrize(
    "name",
    [
        "gpu_platform_agent/runtime_kubelet_events.py",
        "gpu_platform_evidence/runtime_cri_packets.py",
        "gpu_platform_evidence/proto/cri/api.pb",
        "gpu_platform/__init__.py",
    ],
)
def test_every_package_helper_or_data_change_during_copy_retains_failed_attempt(
    source, monkeypatch, name
):
    old = packer.tarfile.TarFile.addfile
    changed = []

    def copy_entry(archive, info, reader=None):
        result = old(archive, info, reader)
        if not changed and info.name == "bin/" + installer.FRONTEND_BINARY:
            changed.append(True)
            module, leaf = name.split("/", 1)
            root = source["kwargs"]["project_root"]
            (next((root / "packages").glob("*/src/" + module)) / leaf).write_bytes(
                b"TEST concurrent change"
            )
        return result

    monkeypatch.setattr(packer.tarfile.TarFile, "addfile", copy_entry)
    with pytest.raises(packer.InputCapsuleError):
        prepare_f.build(source)
    output = source["kwargs"]["output_dir"]
    before = {p.name: p.read_bytes() for p in output.iterdir()}
    assert "inputs.tar" in before
    with pytest.raises(packer.InputCapsuleError):
        prepare_f.build(source)
    assert before == {p.name: p.read_bytes() for p in output.iterdir()}


@pytest.mark.parametrize("architecture", ["amd64", "arm64"])
def test_whole_offline_three_target_build_binds_full_package_and_native(
    upstream, tmp_path, monkeypatch, architecture
):
    repo = Path(builder.__file__).resolve().parents[1]
    go = repo / ".local/serving-v045/research/go/bin/go"
    output = tmp_path / "overlay"
    builder.generate(upstream, output, go, sandbox_producer=True, creator_custody=True)
    calls = []

    def compile(argv, **kwargs):
        calls.append(argv)
        Path(argv[argv.index("-o") + 1]).write_bytes(legacy.elf(architecture))

    monkeypatch.setattr(builder.subprocess, "run", compile)
    result = builder.build_pair(
        output, go, architecture, kubelet_frontend=True, whole_frontend=True
    )
    assert result["profile"] == installer.WHOLE_PAIR_PROFILE
    assert result["kubelet_frontend_inputs_sha256"] == builder.frontend_inventory(repo, whole=True)
    assert len(calls) == 3 and not result["actual_installation_or_GPU_accepted"]


def test_whole_build_full_payload_drift_stops_before_next_ELF(upstream, tmp_path, monkeypatch):
    repo = Path(builder.__file__).resolve().parents[1]
    go = repo / ".local/serving-v045/research/go/bin/go"
    output = tmp_path / "overlay"
    builder.generate(upstream, output, go, sandbox_producer=True, creator_custody=True)
    old, calls = builder.frontend_inventory, []

    def inventory(root, **kwargs):
        result = old(root, **kwargs)
        if calls:
            result["package_payload_sha256"]["gpu_platform_evidence/runtime_cri_events.py"] = (
                "0" * 64
            )
        return result

    def compile(argv, **kwargs):
        calls.append(argv)
        Path(argv[argv.index("-o") + 1]).write_bytes(legacy.elf("amd64"))

    monkeypatch.setattr(builder, "frontend_inventory", inventory)
    monkeypatch.setattr(builder.subprocess, "run", compile)
    with pytest.raises(builder.OverlayError):
        builder.build_pair(output, go, "amd64", kubelet_frontend=True, whole_frontend=True)
    assert len(calls) == 1 and not (output / "pair-linux-amd64.json").exists()


def test_whole_competing_build_and_interrupted_restart_never_overwrite(
    upstream, tmp_path, monkeypatch
):
    repo = Path(builder.__file__).resolve().parents[1]
    go = repo / ".local/serving-v045/research/go/bin/go"
    output = tmp_path / "overlay"
    builder.generate(upstream, output, go, sandbox_producer=True, creator_custody=True)
    entered, release = threading.Event(), threading.Event()
    calls = []

    def compile(argv, **kwargs):
        calls.append(argv)
        Path(argv[argv.index("-o") + 1]).write_bytes(legacy.elf("amd64"))
        entered.set()
        assert release.wait(5)
        raise subprocess.CalledProcessError(1, argv)

    monkeypatch.setattr(builder.subprocess, "run", compile)
    with ThreadPoolExecutor(max_workers=1) as pool:
        attempt = pool.submit(
            builder.build_pair, output, go, "amd64", kubelet_frontend=True, whole_frontend=True
        )
        assert entered.wait(5)
        try:
            with pytest.raises(builder.OverlayError):
                builder.build_pair(output, go, "amd64", kubelet_frontend=True, whole_frontend=True)
        finally:
            release.set()
        with pytest.raises(subprocess.CalledProcessError):
            attempt.result(5)
    before = {p.name: p.read_bytes() for p in output.glob("*-linux-amd64")}
    with pytest.raises(builder.OverlayError):
        builder.build_pair(output, go, "amd64", kubelet_frontend=True, whole_frontend=True)
    assert (
        before == {p.name: p.read_bytes() for p in output.glob("*-linux-amd64")} and len(calls) == 1
    )


@pytest.mark.parametrize("invocation", ["direct", "module"])
def test_whole_build_flag_is_explicit_and_stdlib_help(invocation, tmp_path):
    repo = Path(builder.__file__).resolve().parents[1]
    script = repo / "scripts/build_runtime_daemon_overlay.py"
    args = (
        [sys.executable, "-I", str(script)]
        if invocation == "direct"
        else [sys.executable, "-m", "scripts.build_runtime_daemon_overlay"]
    )
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    result = subprocess.run(
        [*args, "--help"],
        cwd=tmp_path if invocation == "direct" else repo,
        env=env,
        capture_output=True,
        timeout=20,
    )
    assert result.returncode == 0 and b"--whole-frontend" in result.stdout
    assert not list(tmp_path.iterdir())


def test_whole_without_explicit_frontend_is_rejected_before_output(tmp_path):
    with pytest.raises(builder.OverlayError):
        builder.build_pair(tmp_path, Path(sys.executable), "amd64", whole_frontend=True)
    assert not list(tmp_path.iterdir())


def test_bundled_whole_ELF_two_feeds_restart_and_concurrent_unary(routed, monkeypatch):
    stream.test_two_original_native_feeds_idle_primary_scope_order_restart_and_concurrent_stop(
        routed, monkeypatch
    )


def test_bundled_whole_ELF_preserves_full16MiB_original_event(routed):
    stream.test_actual_event_control_phase_keeps_complete_ordinary_16MiB_raw(routed)


def test_release_verifier_direct_from_foreign_cwd_uses_shared_stdlib_helper(tmp_path):
    repo = Path(builder.__file__).resolve().parents[1]
    result = subprocess.run(
        [sys.executable, "-I", "-B", str(repo / "scripts/verify_release_install.py"), "--help"],
        cwd=tmp_path,
        capture_output=True,
        timeout=20,
    )
    assert result.returncode == 0 and b"--wheel-dir" in result.stdout
    assert not list(tmp_path.iterdir())


def test_isolated_release_help_never_imports_development_packaging(tmp_path):
    repo = Path(builder.__file__).resolve().parents[1]
    command = (
        "import runpy,sys\n"
        "def deny(event,args):\n"
        " if event == 'import' and args[0].split('.')[0] == 'packaging':\n"
        "  raise ImportError('TEST development metadata dependency must not load for help')\n"
        "sys.addaudithook(deny)\n"
        "sys.argv=[sys.argv[1],'--help']\n"
        "runpy.run_path(sys.argv[0],run_name='__main__')\n"
    )
    result = subprocess.run(
        [
            sys.executable,
            "-I",
            "-B",
            "-c",
            command,
            str(repo / "scripts/verify_release_install.py"),
        ],
        cwd=tmp_path,
        capture_output=True,
        timeout=20,
    )
    assert result.returncode == 0 and b"--wheel-dir" in result.stdout
    assert result.stderr == b"" and not list(tmp_path.iterdir())
