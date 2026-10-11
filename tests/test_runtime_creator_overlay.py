"""Pinned build contract only; not actual creator/native/GPU acceptance."""

import hashlib
import json
import os
from pathlib import Path

import pytest

from scripts import build_runtime_daemon_overlay as module


@pytest.fixture
def upstream():
    repo = Path(__file__).resolve().parents[1]
    cache = Path(
        os.environ.get("GPU_PLATFORM_NATIVE_GO_MODCACHE", repo / ".local/runtime-native-go-mod")
    )
    return cache / "github.com/containerd/containerd/v2@v2.2.3"


def test_original_creator_server_guards_ingress_before_plugins(upstream):
    raw = (upstream / "cmd/containerd/server/server.go").read_bytes()
    body = module.transform_creator_server(raw)
    assert hashlib.sha256(raw).hexdigest() == module.SERVER_PIN
    assert body.index(b"creatorport.FromEnvironment()") < body.index(b"LoadPlugins(ctx, config)")
    assert body.index(b"creatorport.Unary,") < body.index(b"unaryNamespaceInterceptor,")
    assert body.index(b"creatorport.Stream,") < body.index(b"streamNamespaceInterceptor,")
    assert body.count(b"s.originalCreator.Listener(l)") == 2
    assert b"defer s.originalCreator.Close()" in body
    assert b"if !creatorInstalled { originalCreator.Close() }" in body
    assert b"creatorInstalled = true\n\treturn s, nil" in body
    assert module.transform_creator_server(raw) == body


@pytest.mark.parametrize("change", ["byte", "already", "text"])
def test_modified_original_server_rejected(upstream, change):
    raw = (upstream / "cmd/containerd/server/server.go").read_bytes()
    raw = (
        raw + b"\n"
        if change == "byte"
        else module.transform_creator_server(raw)
        if change == "already"
        else raw.decode()
    )
    with pytest.raises(module.OverlayError, match="^RuntimeDaemonOverlayRejected$"):
        module.transform_creator_server(raw)


@pytest.mark.parametrize("producer,creator", [(False, True), (True, 1), (1, True)])
def test_creator_requires_explicit_original_producer_before_output(
    upstream, tmp_path, producer, creator
):
    repo = Path(__file__).resolve().parents[1]
    output = tmp_path / "candidate"
    with pytest.raises(module.OverlayError):
        module.generate(
            upstream,
            output,
            repo / ".local/serving-v045/research/go/bin/go",
            sandbox_producer=producer,
            creator_custody=creator,
        )
    assert not output.exists()


def test_closed_creator_profile_records_pinned_inputs_without_default_grant(upstream, tmp_path):
    repo = Path(__file__).resolve().parents[1]
    original = (upstream / "cmd/containerd/server/server.go").read_bytes()
    output = tmp_path / "closed-creator"
    receipt = module.generate(
        upstream,
        output,
        repo / ".local/serving-v045/research/go/bin/go",
        sandbox_producer=True,
        creator_custody=True,
    )
    assert receipt["profile"] == module.CREATOR_PROFILE
    assert receipt["inherited_original_creator_pidfd_required"]
    assert receipt["GRPC_and_TTRPC_unix_ingress_guarded"]
    assert receipt["TCP_debug_metrics_ingress_disabled"]
    assert not receipt["creator_exit_is_physical_release_or_fence"]
    assert not receipt["new_journal_key_or_accountant"]
    assert not receipt["actual_CRI_or_sole_creator_installation_accepted"]
    assert not receipt["actual_installation_or_GPU_accepted"]
    assert (upstream / "cmd/containerd/server/server.go").read_bytes() == original
    replaces = json.loads((output / "overlay.json").read_bytes())["Replace"]
    assert len(replaces) == 10
    assert replaces[str(upstream / "cmd/containerd/server/server.go")] == str(output / "server.go")
    assert (
        hashlib.sha256(
            (repo / "packages/agent/native/creatorport/custody_linux.go").read_bytes()
        ).hexdigest()
        == receipt["creator_source_sha256"]
    )


def test_build_checks_creator_source_drift_before_any_binary(upstream, tmp_path, monkeypatch):
    repo = Path(__file__).resolve().parents[1]
    output = tmp_path / "closed-creator"
    go = repo / ".local/serving-v045/research/go/bin/go"
    module.generate(upstream, output, go, sandbox_producer=True, creator_custody=True)
    original_sha = module.sha
    original = (repo / "packages/agent/native/creatorport/custody_linux.go").read_bytes()
    monkeypatch.setattr(
        module, "sha", lambda raw: "0" * 64 if raw == original else original_sha(raw)
    )
    calls = []
    monkeypatch.setattr(module.subprocess, "run", lambda *args, **kwargs: calls.append(args))
    with pytest.raises(module.OverlayError):
        module.build_pair(output, go, "amd64")
    assert not calls
    assert not (output / "containerd-linux-amd64").exists()
