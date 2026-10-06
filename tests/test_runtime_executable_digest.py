"""Real fresh file/kernel checks; digest alone is not runtime/GPU authority."""

import ctypes
import fcntl
import hashlib
import os
import stat
import tracemalloc
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager

import pytest
from gpu_platform_agent import runtime_cri_peer as peer
from gpu_platform_agent import scoped_runc as module


def original(fd, maximum):
    raw = module.file_bytes(fd, maximum, executable=True, sealed_executable=True)
    module.require(raw.startswith(b"\x7fELF"))
    return hashlib.sha256(raw).hexdigest()


@pytest.fixture
def blob(tmp_path):
    path = tmp_path / "TEST-ELF"
    raw = b"\x7fELF" + bytes(range(256)) * 769
    path.write_bytes(raw)  # Own generated fixture, never a deployed ELF.
    path.chmod(0o500)
    return path, raw


@contextmanager
def descriptor(path):
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC)
    try:
        yield fd
    finally:
        os.close(fd)


@pytest.mark.parametrize("size", [4, 65535, 65536, 65537, 196615])
def test_full_digest_matches_original_across_chunk_edges(tmp_path, size):
    raw = b"\x7fELF" + b"a" * (size - 4)
    path = tmp_path / "TEST-ELF"
    path.write_bytes(raw)
    path.chmod(0o500)
    with descriptor(path) as first, descriptor(path) as second:
        assert original(first, size) == module.executable_sha256(second, size)
        assert os.lseek(second, 0, os.SEEK_CUR) == size


@pytest.mark.parametrize("chunk", [1, 2, 3, 7])
def test_legal_partial_reads_preserve_full_ELF_prefix(tmp_path, monkeypatch, chunk):
    path = tmp_path / "TEST-short-reads"
    raw = b"\x7fELF" + b"remaining-complete-body"
    path.write_bytes(raw)
    path.chmod(0o500)
    read = os.read
    monkeypatch.setattr(module.os, "read", lambda fd, n: read(fd, min(n, chunk)))
    with descriptor(path) as fd:
        assert module.executable_sha256(fd, len(raw)) == hashlib.sha256(raw).hexdigest()


@pytest.mark.parametrize("reader", [original, module.executable_sha256])
@pytest.mark.parametrize(
    "bad",
    [
        "empty",
        "non-ELF",
        "mode",
        "setuid",
        "setgid",
        "no-exec",
        "link",
        "deleted",
        "large",
        "offset",
        "directory",
    ],
)
def test_same_file_policy_rejects_without_hash_grant(blob, reader, bad):
    path, raw = blob
    maximum = len(raw)
    if bad in {"empty", "non-ELF"}:
        path.chmod(0o700)
        path.write_bytes(b"" if bad == "empty" else b"not-ELF")
    elif bad == "mode":
        path.chmod(0o520)
    elif bad == "setuid":
        path.chmod(0o4500)
    elif bad == "setgid":
        path.chmod(0o2500)
    elif bad == "no-exec":
        path.chmod(0o400)
    elif bad == "link":
        os.link(path, path.with_name("TEST-second-link"))
    elif bad == "large":
        maximum -= 1
    elif bad == "directory":
        path = path.parent
    with descriptor(path) as fd:
        if bad == "deleted":
            path.unlink()  # Own TEST file only; ordinary deleted ELF never accepted.
        elif bad == "offset":
            os.lseek(fd, 1, os.SEEK_SET)
        rejection = (
            (module.NativeTransportError, OSError)
            if bad == "deleted"
            else module.NativeTransportError
        )
        with pytest.raises(rejection):
            reader(fd, maximum)


@pytest.mark.parametrize("reader", [original, module.executable_sha256])
@pytest.mark.parametrize("changed", ["owner", "body", "grow", "short-EOF"])
def test_metadata_or_full_read_race_is_rejected(blob, monkeypatch, reader, changed):
    path, raw = blob
    fstat, read = os.fstat, os.read
    if changed == "owner":

        def foreign(fd):
            values = list(fstat(fd))
            values[4] = os.getuid() + 100001
            return os.stat_result(values)

        monkeypatch.setattr(module.os, "fstat", foreign)  # Negative metadata only.
    else:
        calls = []

        def drift(fd, n):
            if changed == "short-EOF" and calls:
                return b""
            part = read(fd, n)
            if not calls and changed != "short-EOF":
                path.chmod(0o700)
                path.write_bytes(raw[:-1] + b"x" if changed == "body" else raw + b"x")
            calls.append(True)
            return part

        monkeypatch.setattr(module.os, "read", drift)
    with descriptor(path) as fd:
        with pytest.raises(module.NativeTransportError):
            reader(fd, len(raw))


@pytest.mark.parametrize("seals", [0, 1, 2, 4, 8, 0xE, 0xF])
def test_only_fully_sealed_original_memfd_can_be_read(blob, seals):
    _, raw = blob
    create = ctypes.CDLL(None, use_errno=True).memfd_create
    create.argtypes, create.restype = [ctypes.c_char_p, ctypes.c_uint], ctypes.c_int
    fd = create(b"TEST-original-ELF", 0x0001 | 0x0002)
    assert fd >= 0
    try:
        assert os.write(fd, raw) == len(raw)
        os.fchmod(fd, 0o500)
        if seals:
            fcntl.fcntl(fd, 1033, seals)
        assert os.fstat(fd).st_nlink == 0
        os.lseek(fd, 0, os.SEEK_SET)
        if seals == 0xF:
            assert module.executable_sha256(fd, len(raw)) == hashlib.sha256(raw).hexdigest()
        else:
            with pytest.raises(module.NativeTransportError):
                module.executable_sha256(fd, len(raw))
    finally:
        os.close(fd)


def test_each_fresh_inspection_rehashes_changed_bytes_and_32_readers(blob, monkeypatch):
    path, raw = blob
    read = os.read
    calls = []

    def observed(fd, n):
        calls.append(n)
        assert n <= 65536
        return read(fd, n)

    monkeypatch.setattr(module.os, "read", observed)

    def inspect(_):
        with descriptor(path) as fd:
            return module.executable_sha256(fd, len(raw))

    with ThreadPoolExecutor(max_workers=8) as pool:
        assert set(pool.map(inspect, range(32))) == {hashlib.sha256(raw).hexdigest()}
    assert len(calls) >= 32 * 4  # Every full body + EOF, never a digest cache.
    path.chmod(0o700)
    changed = raw[:-1] + b"x"
    path.write_bytes(changed)
    assert inspect(None) == hashlib.sha256(changed).hexdigest() != hashlib.sha256(raw).hexdigest()


def test_actual_kernel_identity_uses_fresh_digest_without_whole_ELF_buffer(monkeypatch):
    old = module.file_bytes
    with descriptor(f"/proc/{os.getpid()}/exe") as fd:
        expected = hashlib.sha256(
            old(fd, 64 * 1024 * 1024, executable=True, sealed_executable=True)
        ).hexdigest()
    digest = peer.executable_sha256
    calls = []

    def observed(fd, maximum):
        assert stat.S_ISREG(os.fstat(fd).st_mode)
        value = digest(fd, maximum)
        calls.append(value)
        return value

    monkeypatch.setattr(peer, "executable_sha256", observed)

    def forbidden(*_args, **_kwargs):
        raise AssertionError("TEST whole ELF buffer must not be used")

    monkeypatch.setattr(module, "file_bytes", forbidden)
    first = peer.ShimIdentity.inspect_kernel(os.getpid())
    second = peer.ShimIdentity.inspect_kernel(os.getpid())
    assert first == second and first.executable_sha256 == expected
    assert calls == [expected, expected]


def test_actual_kernel_inspection_has_bounded_temporary_memory():
    # Actual self proc/exe, no sampled bytes or positive identity callback.
    tracemalloc.start()
    try:
        value = peer.ShimIdentity.inspect_kernel(os.getpid())
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    assert value.pid == os.getpid()
    assert peak < 1024 * 1024, peak  # Chunk/proc bookkeeping, not two complete ELFs.


def test_default_private_file_bytes_does_not_become_an_ELF_only_reader(tmp_path):
    path = tmp_path / "TEST-private-data"
    raw = b"ordinary private data, not executable ELF"
    path.write_bytes(raw)
    path.chmod(0o600)
    with descriptor(path) as fd:
        assert module.file_bytes(fd, len(raw)) == raw
    with descriptor(path) as fd:
        with pytest.raises(module.NativeTransportError):
            module.executable_sha256(fd, len(raw))


@pytest.mark.parametrize("flags", [{}, {"executable": True}, {"sealed_executable": True}])
def test_default_or_half_selected_file_bytes_never_accepts_sealed_memfd(blob, flags):
    path, raw = blob
    with module.sealed_binary(str(path), hashlib.sha256(raw).hexdigest()) as fd:
        with pytest.raises(module.NativeTransportError):
            module.file_bytes(fd, len(raw), **flags)
