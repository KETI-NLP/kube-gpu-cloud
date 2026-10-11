"""Pinned original OCI producer tests; no cluster/native/GPU authority."""

import hashlib
import json
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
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


def test_original_application_projection_precedes_runtime_spec(upstream):
    raw = (upstream / "internal/cri/server/container_create.go").read_bytes()
    result = module.transform_application_namespaces(raw)
    assert hashlib.sha256(raw).hexdigest() == module.APPLICATION_PIN
    assert result.count(b"originalApplicationNamespaces(") == 1
    assert result.index(b"originalNamespaces, err :=") < result.index(b"return c.runtimeSpec(")
    assert b"specOpts = append(specOpts, originalNamespaces...)" in result
    assert b"netNSPath, config, sandboxConfig)" in result
    assert raw == (upstream / "internal/cri/server/container_create.go").read_bytes()


@pytest.mark.parametrize("change", ["bytes", "space", "marker", "type", "empty"])
def test_unknown_application_source_denied_without_mutation(upstream, change):
    raw = (upstream / "internal/cri/server/container_create.go").read_bytes()
    mutated = {
        "bytes": raw + b"x",
        "space": b" " + raw,
        "marker": raw.replace(b"return c.runtimeSpec", b"return foreignSpec"),
        "type": raw.decode(),
        "empty": b"",
    }[change]
    with pytest.raises(module.OverlayError):
        module.transform_application_namespaces(mutated)
    assert hashlib.sha256(raw).hexdigest() == module.APPLICATION_PIN


def test_independent_concurrent_projection_is_detached(upstream):
    raw = (upstream / "internal/cri/server/container_create.go").read_bytes()
    with ThreadPoolExecutor(max_workers=8) as pool:
        values = list(pool.map(module.transform_application_namespaces, [raw] * 32))
    assert len({hashlib.sha256(v).hexdigest() for v in values}) == 1
    assert module.sha(raw) == module.APPLICATION_PIN


def test_creator_overlay_pins_both_original_application_inputs(upstream, tmp_path):
    repo = Path(__file__).resolve().parents[1]
    output = tmp_path / "generated"
    result = module.generate(
        upstream,
        output,
        repo / ".local/serving-v045/research/go/bin/go",
        sandbox_producer=True,
        creator_custody=True,
    )
    replacement = json.loads((output / "overlay.json").read_bytes())["Replace"]
    for name, key in [
        ("container_create.go", "transformed_application_sha256"),
        ("original_application_namespaces.go", "application_namespaces_sha256"),
    ]:
        assert module.sha((output / name).read_bytes()) == result[key]
        assert replacement[str(upstream / "internal/cri/server" / name)] == str(output / name)
    assert result["original_application_sha256"] == module.APPLICATION_PIN
    assert not (upstream / "internal/cri/server/original_application_namespaces.go").exists()


@pytest.mark.parametrize(
    "change",
    [
        "container_create.go",
        "original_application_namespaces.go",
        "transformed_application_sha256",
        "application_namespaces_sha256",
        "original_application_sha256",
        "original_application_namespaces_template_sha256",
        "drop-extension",
    ],
)
def test_mixed_or_mutated_namespace_build_denied_before_binary(
    upstream, tmp_path, monkeypatch, change
):
    repo = Path(__file__).resolve().parents[1]
    go = repo / ".local/serving-v045/research/go/bin/go"
    output = tmp_path / "generated"
    manifest = module.generate(upstream, output, go, sandbox_producer=True, creator_custody=True)
    if change.endswith(".go"):
        (output / change).write_bytes((output / change).read_bytes() + b"\n// mutation\n")
    else:
        fields = [
            "transformed_application_sha256",
            "application_namespaces_sha256",
            "original_application_sha256",
            "original_application_namespaces_template_sha256",
        ]
        for field in fields if change == "drop-extension" else [change]:
            del manifest[field]
        (output / "manifest.json").write_text(json.dumps(manifest))
    calls = []
    monkeypatch.setattr(module.subprocess, "run", lambda *args, **kwargs: calls.append(args))
    with pytest.raises(module.OverlayError):
        module.build_pair(output, go, "amd64")
    assert not calls and not (output / "containerd-linux-amd64").exists()


def test_prior_immutable_creator_overlay_can_still_compile_without_projection(
    upstream, tmp_path, monkeypatch
):
    repo = Path(__file__).resolve().parents[1]
    go = repo / ".local/serving-v045/research/go/bin/go"
    output = tmp_path / "generated"
    manifest = module.generate(upstream, output, go, sandbox_producer=True, creator_custody=True)
    for field in [
        "transformed_application_sha256",
        "application_namespaces_sha256",
        "original_application_sha256",
        "original_application_namespaces_template_sha256",
    ]:
        del manifest[field]
    for name in ["container_create.go", "original_application_namespaces.go"]:
        (output / name).unlink()
    # Reconstruct the OLD overlay layout in this local TEST fixture only.
    overlay = json.loads((output / "overlay.json").read_bytes())
    for original in list(overlay["Replace"]):
        if Path(original).name in {"container_create.go", "original_application_namespaces.go"}:
            del overlay["Replace"][original]
    (output / "overlay.json").write_text(json.dumps(overlay))
    manifest["overlay_sha256"] = module.sha((output / "overlay.json").read_bytes())
    (output / "manifest.json").write_text(json.dumps(manifest))
    calls = []

    def compile_artifact(argv, **kwargs):
        calls.append(argv)
        Path(argv[argv.index("-o") + 1]).write_bytes(b"TEST build artifact")

    monkeypatch.setattr(module.subprocess, "run", compile_artifact)
    result = module.build_pair(output, go, "amd64")
    assert len(calls) == len(result["artifacts"]) == 2


@pytest.mark.parametrize("run", ["first", "new-process"])
def test_real_go_namespace_opts_offline_new_process(upstream, tmp_path, run):
    repo = Path(__file__).resolve().parents[1]
    go = repo / ".local/serving-v045/research/go/bin/go"
    output = tmp_path / "generated"
    module.generate(upstream, output, go, sandbox_producer=True, creator_custody=True)
    test = output / "original_application_namespaces_test.go"
    test.write_bytes(
        (repo / "scripts/runtime-daemon/application_namespaces_test.go.tmpl").read_bytes()
    )
    env = dict(os.environ, GOPROXY="off", GOSUMDB="off", GOTOOLCHAIN="local", CGO_ENABLED="0")
    env["GOMODCACHE"] = str(upstream.parents[3])
    env["GOCACHE"] = os.environ.get(
        "GPU_PLATFORM_NATIVE_GO_BUILD_CACHE", str(tmp_path / "go-cache")
    )
    result = subprocess.run(
        [
            str(go),
            "test",
            "-count=1",
            "-json",
            "-modfile=" + str(output / "build.mod"),
            str(output / "original_application_namespaces.go"),
            str(test),
        ],
        cwd=repo / "packages/agent/native",
        env=env,
        capture_output=True,
        timeout=240,
    )
    (tmp_path / (run + "-go-output.jsonl")).write_bytes(result.stdout + result.stderr)
    assert result.returncode == 0, result.stderr.decode() + result.stdout.decode()
    rows = [json.loads(line) for line in result.stdout.splitlines()]
    assert len([v for v in rows if v.get("Action") == "pass" and v.get("Test")]) == 27
