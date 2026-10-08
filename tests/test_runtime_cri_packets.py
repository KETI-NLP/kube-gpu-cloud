"""Bounded framing only, no source/native/permission grants."""

import array
import os
import socket
import time
from concurrent.futures import ThreadPoolExecutor

import pytest
from gpu_platform_agent.runtime_kubelet_packet import receive, send
from gpu_platform_evidence import runtime_cri_packets as wire
from gpu_platform_evidence.runtime_cri_wire import method_descriptor

NONCE = b"TEST-correlation"


def test_frozen_whole_methods_exact_sorted_paths_not_effect_decoder():
    assert len(wire.METHODS) == len(set(wire.METHODS)) == 35
    assert wire.METHODS == tuple(sorted(wire.METHODS))
    assert all(method_descriptor(m).name == m.rsplit("/", 1)[1] for m in wire.METHODS)


@pytest.mark.parametrize("size", [0, 1, wire.CHUNK, wire.CHUNK + 1, wire.MAX_PRIMARY_WIRE])
def test_actual_seqpacket_empty_chunk_boundary_and_full_limit_first_bytes_preserved(size):
    left, right = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
    with left, right, ThreadPoolExecutor(max_workers=1) as pool:
        raw = b"x" * size
        pending = pool.submit(receive, right, time.monotonic() + 5)
        send(left, NONCE, 7, raw, time.monotonic() + 5)
        assert pending.result(5) == (NONCE, 7, raw)


@pytest.mark.parametrize("change", ["magic", "nonce", "code", "total", "offset", "short"])
def test_reordered_duplicate_or_mixed_chunks_rejected(change):
    left, right = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
    with left, right:
        total = wire.CHUNK + 1
        first = wire.encode(NONCE, 7, total, 0, b"x" * wire.CHUNK)
        last = bytearray(wire.encode(NONCE, 7, total, wire.CHUNK, b"x"))
        index = {"magic": 0, "nonce": 8, "code": 24, "total": 28, "offset": 32, "short": 33}[change]
        if change == "short":
            last.pop()
        else:
            last[index] ^= 1
        left.send(first)
        left.send(last)
        with pytest.raises(ValueError):
            receive(right, time.monotonic() + 1)


def test_expired_absolute_deadline_never_receives_or_sends():
    left, right = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
    with left, right:
        with pytest.raises(ValueError):
            receive(right, time.monotonic() - 1)
        with pytest.raises(ValueError):
            send(left, NONCE, 7, b"", time.monotonic() - 1)


def test_unsolicited_rights_closed_before_any_request_is_returned():
    left, right = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
    original = os.open("/dev/null", os.O_RDONLY)
    try:
        with left, right:
            before = len(os.listdir("/proc/self/fd"))
            left.sendmsg(
                [wire.encode(NONCE, 7, 0, 0, b"")],
                [(socket.SOL_SOCKET, socket.SCM_RIGHTS, array.array("i", [original]))],
            )
            with pytest.raises(ValueError):
                receive(right, time.monotonic() + 1)
            assert len(os.listdir("/proc/self/fd")) == before
            os.fstat(original)  # Caller-owned original survives rejection.
    finally:
        os.close(original)


def test_partial_message_EOF_never_returns_prefix_or_replays():
    left, right = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
    with left, right:
        left.send(wire.encode(NONCE, 7, wire.CHUNK + 1, 0, b"x" * wire.CHUNK))
        left.shutdown(socket.SHUT_WR)
        with pytest.raises(ValueError):
            receive(right, time.monotonic() + 1)


def test_oversized_or_invalid_packet_rejected_before_write():
    with pytest.raises(ValueError):
        wire.encode(NONCE, 7, wire.MAX_PRIMARY_WIRE + 1, 0, b"x" * wire.CHUNK)
    with pytest.raises(ValueError):
        wire.decode(b"x" * (wire.HEADER + wire.CHUNK + 1))
