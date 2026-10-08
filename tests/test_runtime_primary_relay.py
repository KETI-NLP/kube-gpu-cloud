"""Whole original CRI transport; actual local Go/kernel IO, TEST domains only."""

import json
import os
import struct
import subprocess
from pathlib import Path

import pytest


def environment(tmp_path):
    return dict(
        os.environ,
        GOPROXY="off",
        GOSUMDB="off",
        GOTOOLCHAIN="local",
        GOMODCACHE=os.environ.get("GPU_PLATFORM_NATIVE_GO_MODCACHE", "/tmp/gp313.SOURCE/go-mod"),
        GOCACHE=os.environ.get("GPU_PLATFORM_NATIVE_GO_BUILD_CACHE", str(tmp_path / "go-cache")),
        GOMAXPROCS="2",
        CGO_ENABLED="1",
        TMPDIR="/tmp",  # Go TEST Unix paths include long function names; no DB is started.
    )


def test_whole_primary_go_race_and_original_creator_regression(tmp_path):
    repo = Path(__file__).resolve().parents[1]
    p = subprocess.run(
        [
            str(repo / ".local/serving-v045/research/go/bin/go"),
            "test",
            "-mod=readonly",
            "-count=1",
            "-timeout=60s",
            "-race",
            "-json",
            "./internal/kubeletbridge",
            "./creatorport",
        ],
        cwd=repo / "packages/agent/native",
        env=environment(tmp_path),
        capture_output=True,
        timeout=180,
    )
    output = tmp_path / "primary-go.jsonl"
    output.write_bytes(p.stdout)
    output.chmod(0o600)
    assert p.returncode == 0, p.stdout.decode() + p.stderr.decode()
    events = [json.loads(line) for line in p.stdout.splitlines()]
    assert not any(e["Action"] in {"fail", "skip"} for e in events)
    packages = {e["Package"] for e in events if e["Action"] == "pass" and "Test" not in e}
    assert packages == {
        "gpu-platform-runtime-native/internal/kubeletbridge",
        "gpu-platform-runtime-native/creatorport",
    }
    passed = [e for e in events if e["Action"] == "pass" and "Test" in e]
    whole = [e for e in passed if e["Test"].startswith("TestPrimaryWholeSurfaceRawHeaders")]
    assert len(whole) == 36  # One top-level and every frozen CRI method separately.
    assert any(
        e["Test"] == "TestPrimaryRefusedHTTP2StreamNeverTransparentlyReplaysEmptyRequest"
        for e in passed
    )


@pytest.mark.parametrize("architecture,machine", [("amd64", 62), ("arm64", 183)])
def test_same_primary_component_builds_offline_both_architectures(tmp_path, architecture, machine):
    repo = Path(__file__).resolve().parents[1]
    binary = tmp_path / "kubeletbridge"
    subprocess.run(
        [
            str(repo / ".local/serving-v045/research/go/bin/go"),
            "build",
            "-mod=readonly",
            "-o",
            str(binary),
            "./internal/kubeletbridge",
        ],
        cwd=repo / "packages/agent/native",
        env=environment(tmp_path) | {"GOARCH": architecture, "GOOS": "linux", "CGO_ENABLED": "0"},
        capture_output=True,
        check=True,
        timeout=180,
    )
    # Offline architecture/build compatibility only, not actual node execution.
    with binary.open("rb") as handle:
        header = handle.read(20)
    assert header[:6] == b"\x7fELF\x02\x01" and struct.unpack_from("<H", header, 18)[0] == machine
