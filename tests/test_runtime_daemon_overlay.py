"""Pinned build artifact checks, not actual daemon/node/allocation acceptance."""

import hashlib
import json
import os
from pathlib import Path

import pytest

from scripts.build_runtime_daemon_overlay import PIN, OverlayError, generate, transform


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
    assert len(overlay) == 2 and original.read_bytes() == before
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
