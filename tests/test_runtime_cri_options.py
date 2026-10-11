"""Independent TEST serialization/real upstream Go equality, not GPU authority."""

import base64
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from gpu_platform_agent.runtime_cri import CRINativeOptions
from gpu_platform_agent.runtime_cri_options import native_options
from gpu_platform_agent.runtime_daemon_process import runtime_handler_options

PREFIX = "/var/lib/gpu-platform/TEST-independent"
BINARY = PREFIX + "/python/bin/gpu-platform-runtime-cri"


def config(handler="TEST-independent"):
    block = """runtime_type = "io.containerd.gpu-platform.v1"
runtime_path = "{prefix}/bin/containerd-shim-gpu-platform-v1"
sandboxer = "podsandbox"
snapshotter = "native"
[plugins."io.containerd.cri.v1.runtime".containerd.runtimes.{name}.options]
BinaryName = "{prefix}/python/bin/gpu-platform-runtime-cri"
Root = "{prefix}/native"
SystemdCgroup = false
NoNewKeyring = true
NoPivotRoot = true
IoUid = 0
IoGid = 0
"""
    raw = '[plugins."io.containerd.cri.v1.runtime".containerd]\ndefault_runtime_name = "gpu-platform"\n'
    for name in ("gpu-platform", handler):
        raw += '[plugins."io.containerd.cri.v1.runtime".containerd.runtimes.' + name + "]\n"
        raw += block.format(prefix=PREFIX, name=name)
    return raw.encode()


def test_pure_config_and_options_preserve_existing_flags_without_IO(monkeypatch):
    raw = config()
    cri = CRINativeOptions(PREFIX + "/native", no_pivot=True, no_new_keyring=True)
    before = cri.record()
    monkeypatch.setattr(os, "open", lambda *_a, **_k: pytest.fail("IO"))
    monkeypatch.setattr(subprocess, "run", lambda *_a, **_k: pytest.fail("RPC"))
    assert runtime_handler_options(raw, PREFIX, "TEST-independent") == native_options(BINARY, cri)
    assert cri.record() == before and raw == config()


@pytest.mark.parametrize(
    "binary",
    [None, 1, True, "", "runc", "/", "/bad/../runc", "/bad//runc", "/runc\0", "/" + "x" * 32768],
)
def test_binary_path_and_size_rejections(binary):
    with pytest.raises(ValueError, match="RuntimeIndependentNativeOptionsRejected"):
        native_options(binary, CRINativeOptions(PREFIX + "/native"))


@pytest.mark.parametrize("bad", [None, {}, "incoming", "root", "flag", "surrogate"])
def test_declared_cri_revalidation_no_adoption(bad):
    cri = CRINativeOptions(PREFIX + "/native")
    if bad == "root":
        object.__setattr__(cri, "shim_root", "/")
    elif bad == "flag":
        object.__setattr__(cri, "no_pivot", "false")
    elif bad == "surrogate":
        object.__setattr__(cri, "shim_root", "/bad/\ud800")
    else:
        cri = bad
    with pytest.raises(ValueError, match="RuntimeIndependentNativeOptionsRejected"):
        native_options(BINARY, cri)


@pytest.mark.parametrize(
    "old,new",
    [
        ("SystemdCgroup = false", "SystemdCgroup = true"),
        ("IoUid = 0", "IoUid = 1"),
        ("NoPivotRoot = true", "NoPivotRoot = false"),
        ("NoNewKeyring = true", "NoNewKeyring = false"),
        ('snapshotter = "native"', 'snapshotter = "overlayfs"'),
        ('BinaryName = "' + BINARY + '"', 'BinaryName = "/usr/bin/runc"'),
        ("IoGid = 0", "IoGid = 0\nUnknown = true"),
    ],
)
def test_existing_exact_handler_rejection_preserved(old, new):
    with pytest.raises(ValueError):
        runtime_handler_options(
            config().replace(old.encode(), new.encode(), 1), PREFIX, "TEST-independent"
        )


def test_no_shared_cache_and_two_fresh_processes_same_options():
    cri = CRINativeOptions(PREFIX + "/native", no_pivot=True, no_new_keyring=True)
    expected = native_options(BINARY, cri)
    with ThreadPoolExecutor(max_workers=8) as pool:
        assert set(pool.map(lambda _: native_options(BINARY, cri), range(32))) == {expected}
    code = "from gpu_platform_agent.runtime_cri import CRINativeOptions;from gpu_platform_agent.runtime_cri_options import native_options;import sys;sys.stdout.buffer.write(native_options(sys.argv[1],CRINativeOptions(sys.argv[2],no_pivot=True,no_new_keyring=True)))"
    for _ in range(2):
        assert (
            subprocess.check_output([sys.executable, "-c", code, BINARY, cri.shim_root]) == expected
        )
    # No default caching after an independent policy changes.
    assert native_options(BINARY + "-other", cri) != expected


@pytest.mark.parametrize(
    "delete,kill", [(False, False), (False, True), (True, False), (True, True)]
)
def test_delete_kill_routing_flags_not_native_Options_fields(delete, kill):
    cri = CRINativeOptions(PREFIX + "/native", delete_force=delete, kill_all=kill)
    assert native_options(BINARY, cri) == native_options(BINARY, CRINativeOptions(cri.shim_root))
    assert (cri.delete_force, cri.kill_all) == (delete, kill)


@pytest.mark.parametrize("bad", [None, b"", b"\xff", b"incoming task/Create", "handler", "prefix"])
def test_writer_uses_existing_closed_config_gate(bad):
    raw, prefix, handler = config(), PREFIX, "TEST-independent"
    if bad == "handler":
        handler = "missing"
    elif bad == "prefix":
        prefix += "-other"
    else:
        raw = bad
    with pytest.raises(ValueError):
        runtime_handler_options(raw, prefix, handler)


def test_actual_generated_upstream_options_and_existing_CPU_GPU_validator(tmp_path):
    rows = []
    for pivot in (False, True):
        for keyring in (False, True):
            cri = CRINativeOptions(PREFIX + "/native", no_pivot=pivot, no_new_keyring=keyring)
            rows.append(
                dict(
                    Raw=base64.b64encode(native_options(BINARY, cri)).decode(),
                    Binary=BINARY,
                    Root=cri.shim_root,
                    NoPivot=pivot,
                    NoNewKeyring=keyring,
                )
            )
    repo = Path(__file__).resolve().parents[1]
    env = os.environ | {
        "GOTOOLCHAIN": "local",
        "GOPROXY": "off",
        "GOSUMDB": "off",
        "GOWORK": "off",
        "GOFLAGS": "-mod=readonly",
        "GOMODCACHE": os.environ.get("GPU_PLATFORM_NATIVE_GO_MODCACHE", "/tmp/gp313.SOURCE/go-mod"),
        "GOCACHE": os.environ.get("GPU_PLATFORM_NATIVE_GO_BUILD_CACHE", str(tmp_path / "go-cache")),
    }
    result = subprocess.run(
        [
            str(repo / ".local/serving-v045/research/go/bin/go"),
            "run",
            str(repo / "tests/runtime_runc_options_fixture.go"),
        ],
        cwd=repo / "packages/agent/native",
        env=env,
        input=json.dumps(rows).encode(),
        capture_output=True,
        timeout=180,
    )
    assert result.returncode == 0, result.stderr.decode()
    assert json.loads(result.stdout) == dict(verified=4, native_effects=0)
