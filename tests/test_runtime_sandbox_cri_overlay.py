"""Pinned real CRI call-site artifact; build fixture is not pilot/authority."""

import hashlib
import json
import os
import shutil
from pathlib import Path

import pytest

from scripts import build_runtime_daemon_overlay as module


@pytest.fixture
def upstream():
    repo = Path(__file__).resolve().parents[1]
    return (
        Path(
            os.environ.get("GPU_PLATFORM_NATIVE_GO_MODCACHE", repo / ".local/runtime-native-go-mod")
        )
        / "github.com/containerd/containerd/v2@v2.2.3"
    )


def test_actual_CRI_hook_order_original_options_and_retained_outer_uncertainty(upstream):
    controller = module.transform_sandbox_controller(
        (upstream / "internal/cri/server/podsandbox/sandbox_run.go").read_bytes()
    )
    positions = [
        controller.index(n)
        for n in [
            b"originalSandboxSpec(",
            b"c.os.MkdirAll(",
            b"customopts.WithNewSnapshot(",
            b"opts = append(opts, originalSandboxOCI)",
            b"c.client.NewContainer(",
            b"container.NewTask(",
        ]
    ]
    assert positions == sorted(positions)
    assert controller.count(b"&& originalSandboxOCI == nil {") == 5
    assert b'CleanupErr{errors.New("RuntimeOriginalSandboxRetained")}' in controller
    assert (
        b"if originalSandboxOCI == nil { opts = append(opts, containerd.WithSpec(spec, specOpts...)) }"
        in controller
    )
    assert b"config.GetMetadata().GetUid()" in controller
    assert b"config.Annotations[" not in controller
    outer = module.transform_sandbox_run(
        (upstream / "internal/cri/server/sandbox_run.go").read_bytes()
    )
    assert outer.count(b"&& !originalSandboxAttempt {") == 6
    assert b'originalSandboxAttempt = ociRuntime.Type == "io.containerd.gpu-platform.v1"' in outer
    assert outer.index(b'cleanupErr = errors.New("RuntimeOriginalSandboxRetained")') < outer.index(
        b"netns.NewNetNS("
    )
    assert b"if retErr != nil && cleanupErr != nil" in outer


@pytest.mark.parametrize("part", ["controller", "outer"])
@pytest.mark.parametrize("bad", ["byte", "already", "type"])
def test_unknown_CRI_source_never_overlays_or_adopts_observed_input(upstream, part, bad):
    relative, fn = (
        ("internal/cri/server/podsandbox/sandbox_run.go", module.transform_sandbox_controller)
        if part == "controller"
        else ("internal/cri/server/sandbox_run.go", module.transform_sandbox_run)
    )
    raw = (upstream / relative).read_bytes()
    value = raw + b"\n" if bad == "byte" else fn(raw) if bad == "already" else raw.decode()
    with pytest.raises(module.OverlayError):
        fn(value)


def test_explicit_official_CRI_overlay_keeps_original_cache_and_pins_all_inputs(upstream, tmp_path):
    repo = Path(__file__).resolve().parents[1]
    go = repo / ".local/serving-v045/research/go/bin/go"
    before = {
        n: hashlib.sha256((upstream / n).read_bytes()).hexdigest()
        for n in [
            "internal/cri/server/podsandbox/sandbox_run.go",
            "internal/cri/server/sandbox_run.go",
        ]
    }
    dest = tmp_path / "overlay"
    manifest = module.generate(upstream, dest, go, sandbox_producer=True)
    assert manifest["profile"] == module.SANDBOX_PROFILE
    assert len(json.loads((dest / "overlay.json").read_bytes())["Replace"]) == 7
    assert not manifest["actual_CRI_or_sole_creator_installation_accepted"]
    assert all(
        hashlib.sha256((upstream / n).read_bytes()).hexdigest() == h for n, h in before.items()
    )
    expected_sum = sorted(
        set(
            (repo / "packages/agent/native/ociproducer/build.sum").read_bytes().splitlines()
            + (upstream / "go.sum").read_bytes().splitlines()
        )
    )
    assert (dest / "build.sum").read_bytes().splitlines() == expected_sum
    assert manifest["original_upstream_mod_sha256"] == module.UPSTREAM_MOD_PIN
    assert manifest["original_upstream_sum_sha256"] == module.UPSTREAM_SUM_PIN
    assert b"config.Annotations" not in (dest / "sandbox_producer.go").read_bytes()


@pytest.mark.parametrize("name", ["go.mod", "go.sum"])
def test_unpinned_original_dependency_view_is_rejected_before_output(upstream, tmp_path, name):
    source = tmp_path / "source" / "v2@v2.2.3"
    for relative in [
        "core/runtime/v2/task_manager.go",
        "core/runtime/v2/shim_manager.go",
        "cmd/containerd-shim-runc-v2/manager/manager_linux.go",
        "internal/cri/server/podsandbox/sandbox_run.go",
        "internal/cri/server/sandbox_run.go",
        "go.mod",
        "go.sum",
    ]:
        target = source / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(upstream / relative, target)
    (source / name).chmod(0o600)  # Own TEST copy only; original module cache stays read-only.
    (source / name).write_bytes((source / name).read_bytes() + b"\n")
    repo = Path(__file__).resolve().parents[1]
    output = tmp_path / "rejected-output"
    with pytest.raises(module.OverlayError):
        module.generate(
            source,
            output,
            repo / ".local/serving-v045/research/go/bin/go",
            sandbox_producer=True,
        )
    assert not output.exists()
