"""Actual padded Python ELF/proc/pidfd, not a real kubelet or GPU/source grant."""

import hashlib
import select
import subprocess
from pathlib import Path

import pytest
from gpu_platform_agent.runtime_cri_peer import (
    CRIPeerError,
    KernelProcessHandle,
    ProcessHandle,
    ShimIdentity,
)


@pytest.fixture
def original_program(tmp_path, request):
    # Valid harmless ELF with a sparse unused trailer. This tests the observed
    # actual node kubelet byte count, NOT kubelet role/argv/code provenance.
    program = tmp_path / "original-python"
    program.write_bytes(Path("/usr/bin/python3").read_bytes())
    with program.open("ab") as stream:
        stream.truncate(request.param)
    program.chmod(0o755)
    child = subprocess.Popen(
        [
            str(program),
            "-I",
            "-S",
            "-B",
            "-u",
            "-c",
            "import sys;print('ready',flush=True);sys.stdin.readline()",
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    try:
        assert select.select([child.stdout], [], [], 10)[0]
        assert child.stdout.readline() == b"ready\n"
        yield program, child
    finally:
        if child.poll() is None:
            child.stdin.write(b"close\n")
            child.stdin.flush()
        child.wait(timeout=10)
        for pipe in (child.stdin, child.stdout, child.stderr):
            pipe.close()


@pytest.mark.parametrize("original_program", [84279520], indirect=True)
def test_observed_node_sized_ELF_has_exact_kernel_pidfd_identity_but_no_source_admission(
    original_program,
):
    program, child = original_program
    assert program.stat().st_size == 84279520
    original = ShimIdentity.inspect_kernel(child.pid)
    assert original.executable_sha256 == hashlib.sha256(program.read_bytes()).hexdigest()
    with KernelProcessHandle(original) as handle:
        assert handle.inspect() == original
        with pytest.raises(CRIPeerError):
            ShimIdentity.inspect(child.pid)
        with pytest.raises(CRIPeerError):
            ProcessHandle(original)
        assert handle.inspect() == original and child.poll() is None
    assert child.poll() is None  # Closing metadata pidfd must not stop the actor.


@pytest.mark.parametrize("original_program", [128 * 1024**2 + 1], indirect=True)
def test_fixed_transport_bound_still_rejects_larger_ELF_without_numeric_PID_fallback(
    original_program,
):
    program, child = original_program
    assert program.stat().st_size == 128 * 1024**2 + 1
    with pytest.raises(CRIPeerError):
        ShimIdentity.inspect_kernel(child.pid)
    assert child.poll() is None


def test_transport_bound_is_fixed_and_source_default_is_not_reconfigured(monkeypatch):
    calls = []

    def read(cls, pid, boot_reader, **options):
        calls.append((pid, options))
        return "TEST inspector result only"

    monkeypatch.setattr(ShimIdentity, "_inspect", classmethod(read))
    assert ShimIdentity.inspect_kernel(7) == "TEST inspector result only"
    assert ShimIdentity.inspect(7) == "TEST inspector result only"
    assert calls == [(7, dict(maximum_executable=128 * 1024**2)), (7, {})]
