"""Pinned build artifact checks, not actual daemon/node/allocation acceptance."""

import hashlib
import json
import os
from pathlib import Path

import pytest

from scripts import build_runtime_daemon_overlay as module
from scripts.build_runtime_daemon_overlay import (
    PIN,
    RUNC_MANAGER_PIN,
    SHIM_MANAGER_PIN,
    OverlayError,
    generate,
    transform,
    transform_runc_manager,
    transform_shim_manager,
)


@pytest.fixture
def upstream():
    repo = Path(__file__).resolve().parents[1]
    cache = Path(
        os.environ.get("GPU_PLATFORM_NATIVE_GO_MODCACHE", repo / ".local/runtime-native-go-mod")
    )
    return cache / "github.com/containerd/containerd/v2@v2.2.3"


def test_transform_requires_the_exact_original_source_and_generation_order(upstream):
    raw = (upstream / "core/runtime/v2/task_manager.go").read_bytes()
    result = transform(raw)
    assert hashlib.sha256(raw).hexdigest() == PIN
    assert b"return installOriginalDaemonSource(&TaskManager{" in result
    create = result[
        result.index(b"func (m *TaskManager) Create(") : result.index(b"// Get a specific task")
    ]
    positions = [
        create.index(s)
        for s in [
            b"m.beginOriginalCreate(",
            b"NewBundle(",
            b"m.mounts.Activate(",
            b"opts.Rootfs = ai.System",
            b"m.manager.Start(",
            b"m.validateRuntimeFeatures(",
            b"original.PrepareOriginal(",
            b"shimTask.Create(ctx, opts)",
        ]
    ]
    assert positions == sorted(positions)
    assert b"retErr != nil && original == nil" in create
    assert b"!errdefs.IsNotImplemented(err) || original != nil" in create
    assert create.index(b"if original != nil {\n\t\t\t// Retain original") < create.index(
        b"m.manager.shims.Delete("
    )
    assert create.index(b"original.Finish(ctx, retErr)") < create.index(b"NewBundle(")
    assert (
        result[result.index(b"// Get a specific task") :]
        == raw[raw.index(b"// Get a specific task") :]
    )
    assert transform(raw) == result


@pytest.mark.parametrize("change", ["byte", "version", "already-patched", "type"])
def test_unknown_or_modified_upstream_is_never_patched(upstream, change):
    raw = (upstream / "core/runtime/v2/task_manager.go").read_bytes()
    if change == "byte":
        raw += b"\n"
    elif change == "version":
        raw = raw.replace(b"TaskManager", b"OtherVersion")
    elif change == "already-patched":
        raw = transform(raw)
    else:
        raw = raw.decode()
    with pytest.raises(OverlayError, match="^RuntimeDaemonOverlayRejected$"):
        transform(raw)


def test_generation_keeps_original_cache_bytes_and_records_no_actual_acceptance(upstream, tmp_path):
    repo = Path(__file__).resolve().parents[1]
    original = upstream / "core/runtime/v2/task_manager.go"
    before = original.read_bytes()
    output = tmp_path / "new-overlay"
    go = repo / ".local/serving-v045/research/go/bin/go"
    manifest = generate(upstream, output, go)
    overlay = json.loads((output / "overlay.json").read_bytes())["Replace"]
    assert len(overlay) == 4 and original.read_bytes() == before
    assert manifest["profile"] == "gpu-platform-original-daemon-supply-overlay/v3"
    assert manifest["paired_daemon_and_shim_must_use_same_overlay"]
    assert manifest["dedicated_GPU_app_does_not_reuse_sandbox_bootstrap_address"]
    assert manifest["dedicated_GPU_shim_groups_by_actual_CID_not_OCI_annotation"]
    assert manifest["sandbox_pause_not_approved_by_GPU_source"]
    assert manifest["original_store_role_selects_independent_CPU_sandbox_source"]
    assert manifest["CPU_sandbox_requires_explicit_installer_role_and_pinned_transport"]
    assert not manifest["CPU_sandbox_provider_auto_installed"]
    for relative, pin, key in (
        ("core/runtime/v2/shim_manager.go", SHIM_MANAGER_PIN, "shim_manager"),
        ("cmd/containerd-shim-runc-v2/manager/manager_linux.go", RUNC_MANAGER_PIN, "runc_manager"),
    ):
        path = upstream / relative
        assert hashlib.sha256(path.read_bytes()).hexdigest() == pin
        assert (
            hashlib.sha256(Path(overlay[str(path)]).read_bytes()).hexdigest()
            == manifest["transformed_" + key + "_sha256"]
        )
    assert not manifest["actual_installation_or_GPU_accepted"]
    assert manifest["plugin_initialization_installs_fixed_root_pinned_LocalSource"]
    assert manifest["installer_enrolled_members_still_required"]
    assert not manifest["source_is_allocation_fence_or_physical_release"]
    assert not manifest["dedicated_runtime_version_downgrade_retry"]
    assert output.stat().st_mode & 0o777 == 0o700
    assert (
        hashlib.sha256((output / "task_manager.go").read_bytes()).hexdigest()
        == manifest["transformed_task_manager_sha256"]
    )
    assert (
        hashlib.sha256((output / "task_manager_supply.go").read_bytes()).hexdigest()
        == manifest["bridge_sha256"]
    )
    assert not (upstream / "core/runtime/v2/task_manager_supply.go").exists()
    assert (output / "build.sum").read_bytes() == (
        repo / "packages/agent/native/daemonport/build.sum"
    ).read_bytes()
    assert (
        hashlib.sha256((output / "build.mod").read_bytes()).hexdigest()
        == manifest["generated_build_mod_sha256"]
    )


@pytest.mark.parametrize(
    "bad",
    ["exists", "symlink", "relative-upstream", "relative-output", "relative-go", "changed-source"],
)
def test_invalid_output_or_source_rejected_before_writes(upstream, tmp_path, bad):
    repo = Path(__file__).resolve().parents[1]
    output = tmp_path / "overlay"
    go = repo / ".local/serving-v045/research/go/bin/go"
    supplied = upstream
    if bad == "exists":
        output.mkdir()
        (output / "retained").write_bytes(b"original")
    elif bad == "symlink":
        target = tmp_path / "retained"
        target.mkdir()
        output.symlink_to(target, target_is_directory=True)
    elif bad == "relative-upstream":
        supplied = Path("v2@v2.2.3")
    elif bad == "relative-output":
        output = Path("not-authorized-output")
    elif bad == "relative-go":
        go = Path("go")
    else:
        supplied = tmp_path / "v2@v2.2.3"
        original = supplied / "core/runtime/v2/task_manager.go"
        original.parent.mkdir(parents=True)
        original.write_bytes(b"not the pinned original")
    with pytest.raises(OverlayError):
        generate(supplied, output, go)
    if bad == "exists":
        assert (output / "retained").read_bytes() == b"original"
        assert sorted(p.name for p in output.iterdir()) == ["retained"]
    elif bad == "symlink":
        assert not list(output.iterdir())
    else:
        assert not output.exists()


@pytest.mark.parametrize("part", ["daemon", "shim"])
def test_dedicated_grouping_uses_actual_CID_and_preserves_other_runtime_code(upstream, part):
    if part == "daemon":
        raw = (upstream / "core/runtime/v2/shim_manager.go").read_bytes()
        value = transform_shim_manager(raw)
        assert b'shouldInvokeShimBinary := opts.Runtime == "io.containerd.gpu-platform.v1"' in value
        assert (
            b'if opts.SandboxID != "" && opts.Runtime != "io.containerd.gpu-platform.v1" {' in value
        )
        assert value.count(b"opts.SandboxID") == raw.count(b"opts.SandboxID")
        assert (
            value[value.index(b"func (m *ShimManager) startShim") :]
            == raw[raw.index(b"func (m *ShimManager) startShim") :]
        )
    else:
        raw = (upstream / "cmd/containerd-shim-runc-v2/manager/manager_linux.go").read_bytes()
        value = transform_runc_manager(raw)
        assert b"grouping := originalRuntimeGrouping(m.name, id, spec.Annotations)" in value
        assert b'if runtimeName == "io.containerd.gpu-platform.v1" {\n\t\treturn id' in value
        assert b"for _, group := range groupLabels" in value
        assert (
            value[
                value.index(b"func (manager) Stop") : value.index(b"// Original runtime grouping")
            ]
            == raw[raw.index(b"func (manager) Stop") :] + b"\n"
        )


@pytest.mark.parametrize("part", ["daemon", "shim"])
@pytest.mark.parametrize("change", ["byte", "already-patched", "type"])
def test_unknown_grouping_source_never_generates_a_partial_overlay(upstream, part, change):
    relative, fn = (
        ("core/runtime/v2/shim_manager.go", transform_shim_manager)
        if part == "daemon"
        else ("cmd/containerd-shim-runc-v2/manager/manager_linux.go", transform_runc_manager)
    )
    raw = (upstream / relative).read_bytes()
    value = (
        raw + b"\n"
        if change == "byte"
        else fn(raw)
        if change == "already-patched"
        else raw.decode()
    )
    with pytest.raises(OverlayError):
        fn(value)


@pytest.mark.parametrize(
    "relative",
    ["core/runtime/v2/shim_manager.go", "cmd/containerd-shim-runc-v2/manager/manager_linux.go"],
)
def test_all_grouping_pins_are_checked_before_any_generation_write(upstream, tmp_path, relative):
    copy = tmp_path / "v2@v2.2.3"
    for path in (
        "core/runtime/v2/task_manager.go",
        "core/runtime/v2/shim_manager.go",
        "cmd/containerd-shim-runc-v2/manager/manager_linux.go",
    ):
        dest = copy / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes((upstream / path).read_bytes())
    (copy / relative).write_bytes((copy / relative).read_bytes() + b"changed")
    output = tmp_path / "new-overlay"
    go = Path(__file__).resolve().parents[1] / ".local/serving-v045/research/go/bin/go"
    with pytest.raises(OverlayError):
        generate(copy, output, go)
    assert not output.exists()


@pytest.mark.parametrize("architecture", ["amd64", "arm64"])
def test_official_pair_build_uses_same_offline_view_and_never_reexecutes_or_overwrites(
    upstream, tmp_path, monkeypatch, architecture
):
    go = Path(__file__).resolve().parents[1] / ".local/serving-v045/research/go/bin/go"
    output = tmp_path / "overlay"
    generate(upstream, output, go)
    calls = []

    def compile(argv, **kwargs):
        calls.append((argv, kwargs))
        dest = Path(argv[argv.index("-o") + 1])
        dest.write_bytes(b"TEST compile output, NOT an actual ELF/GPU artifact")

    monkeypatch.setattr(module.subprocess, "run", compile)
    result = module.build_pair(output, go, architecture)
    assert len(calls) == 2 and len(result["artifacts"]) == 2
    assert not result["actual_installation_or_GPU_accepted"]
    assert result["offline_same_overlay_build"]
    for argv, kwargs in calls:
        assert "-modfile=" + str(output / "build.mod") in argv
        assert "-overlay=" + str(output / "overlay.json") in argv
        assert kwargs["env"]["GOPROXY"] == kwargs["env"]["GOSUMDB"] == "off"
        assert kwargs["env"]["GOOS"] == "linux" and kwargs["env"]["GOARCH"] == architecture
    assert calls[0][0][-1] == "github.com/containerd/containerd/v2/cmd/containerd"
    assert calls[1][0][-1] == "./cmd/containerd-shim-gpu-platform-v1"
    before = {path: path.read_bytes() for path in output.glob("*-linux-" + architecture)}
    with pytest.raises(OverlayError):
        module.build_pair(output, go, architecture)
    assert len(calls) == 2 and all(path.read_bytes() == raw for path, raw in before.items())


@pytest.mark.parametrize(
    "bad",
    [
        "profile",
        "hash",
        "existing-artifact",
        "partial-failure",
        "changed-during-build",
        "architecture",
    ],
)
def test_pair_build_failure_preserves_original_inputs_and_partial_artifacts_without_retry(
    upstream, tmp_path, monkeypatch, bad
):
    go = Path(__file__).resolve().parents[1] / ".local/serving-v045/research/go/bin/go"
    output = tmp_path / "overlay"
    generate(upstream, output, go)
    if bad == "profile":
        path = output / "manifest.json"
        body = json.loads(path.read_bytes())
        path.write_text(
            json.dumps(body | {"profile": "gpu-platform-original-daemon-supply-overlay/v1"})
        )
    elif bad == "hash":
        (output / "runc_manager_linux.go").write_bytes(b"changed generated grouping")
    elif bad == "existing-artifact":
        (output / "containerd-linux-amd64").write_bytes(b"retained original artifact")
    calls = []

    def compile(argv, **kwargs):
        calls.append(argv)
        Path(argv[argv.index("-o") + 1]).write_bytes(b"TEST partial compile artifact")
        if bad == "partial-failure":
            raise module.subprocess.CalledProcessError(1, argv)
        if bad == "changed-during-build":
            (output / "task_manager.go").write_bytes(b"changed during build")

    monkeypatch.setattr(module.subprocess, "run", compile)
    with pytest.raises((OverlayError, module.subprocess.CalledProcessError)):
        module.build_pair(output, go, "foreign" if bad == "architecture" else "amd64")
    assert not (output / "pair-linux-amd64.json").exists()
    if bad in {"partial-failure", "changed-during-build"}:
        assert len(calls) == 1
        assert (output / "containerd-linux-amd64").read_bytes() == b"TEST partial compile artifact"
        with pytest.raises(OverlayError):
            module.build_pair(output, go, "amd64")
        assert len(calls) == 1
    else:
        assert not calls
        if bad == "existing-artifact":
            assert (output / "containerd-linux-amd64").read_bytes() == b"retained original artifact"
