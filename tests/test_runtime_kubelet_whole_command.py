"""Actual CLI custody/borrowed FD preflight; lifecycle ports remain TEST."""

import os
import socket
from dataclasses import asdict

import pytest
import test_runtime_kubelet_command as legacy
from gpu_platform_agent import runtime_kubelet_command as module
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity

target = legacy.target
declaration = legacy.declaration
coordinator = legacy.coordinator
bridge_binary = legacy.bridge_binary
prepared = legacy.prepared
envelope = legacy.envelope


@pytest.fixture
def whole(envelope):
    value, write = envelope
    left, right = socket.socketpair(socket.AF_UNIX, socket.SOCK_STREAM)
    handle = KernelProcessHandle(ShimIdentity.inspect_kernel(os.getpid()))
    try:
        left.setblocking(False)  # TEST caller prepares, product only borrows.
        info = os.fstat(left.fileno())
        value["profile"] = module.WHOLE_PROFILE
        value["primary"] = dict(
            fd=left.fileno(),
            peer_fd=handle.fd,
            identity=asdict(handle.original),
            descriptor_pin=dict(device=info.st_dev, inode=info.st_ino, mode=info.st_mode),
        )
        yield value, write, left, handle
    finally:
        left.close()
        right.close()
        handle.close()


@pytest.mark.parametrize(
    "failure",
    [
        None,
        "constructor",
        "runtime.start",
        "prepare",
        "frontend.construct",
        "frontend.start",
        "frontend.stop",
    ],
)
def test_whole_official_preflight_and_existing_supervision_failure_drain_not_new_authority(
    whole, prepared, monkeypatch, capfd, failure
):
    value, write, left, handle = whole
    legacy.test_official_supervision_prepares_never_eagerly_executes_and_drains_originals(
        (value, write), prepared, monkeypatch, capfd, failure
    )
    left.getpeername()
    assert handle.inspect() == handle.original


@pytest.mark.parametrize(
    "change", ["fd", "peer-fd", "identity", "pin", "blocking", "alias", "kind", "extra"]
)
def test_whole_original_primary_rejected_before_writable_S1_borrowed_handles_survive(
    whole, prepared, monkeypatch, capfd, change
):
    value, write, left, handle = whole
    p = value["primary"]
    if change == "fd":
        p["fd"] = 900000
    elif change == "peer-fd":
        p["peer_fd"] = 900000
    elif change == "identity":
        p["identity"]["start_ticks"] += 1
    elif change == "pin":
        p["descriptor_pin"]["inode"] += 1
    elif change == "blocking":
        left.setblocking(True)
    elif change == "alias":
        p["peer_fd"] = p["fd"]
    elif change == "kind":
        p["fd"] = prepared["values"]["listener"].fileno()
    else:
        p["provider"] = "TEST-disallowed"
    monkeypatch.setattr(module, "_configured", lambda *_a, **_kw: pytest.fail("writable S1"))
    assert module.run("--serve-kubelet", write(value)) == 1
    assert capfd.readouterr().err == "RuntimeOriginalKubeletStartupRejected\n"
    os.fstat(left.fileno())
    assert handle.inspect() == handle.original
