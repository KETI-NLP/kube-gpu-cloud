"""Real local leases/SQLite/files; immutable ioctls are TEST, never GPU authority."""

import copy
import errno
import fcntl
import json
import os
import signal
import sqlite3
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

import pytest
from gpu_platform_agent import incident_native_retirement as retirement
from gpu_platform_agent import incident_s1_write_fence as module
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_evidence import canonical
from test_incident_native_retirement import prepared as prepared


@pytest.fixture
def case(prepared, monkeypatch):
    s = prepared
    retirement.retire(s.writer, s.remote, s.ready)
    s.writer.close()  # Native read lease MUST reject a still-open writer.
    s.calls.clear()
    model = SimpleNamespace(flags=0x80000, enables=[], denied=[])

    def enable(fd, previous):
        assert previous == model.flags and not previous & module.IMMUTABLE
        model.enables.append(fd)
        model.flags |= module.IMMUTABLE

    def denied(parent):
        assert model.flags & module.IMMUTABLE
        model.denied.append(parent)
        return errno.EPERM

    monkeypatch.setattr(module, "flags", lambda fd: model.flags)
    monkeypatch.setattr(module, "enable", enable)
    monkeypatch.setattr(module, "_writer_denied", denied)
    monkeypatch.setattr(module, "filesystem_type", lambda fd: module.EXT4)
    return SimpleNamespace(original=s, journal=s.original.reader, model=model)


def apply(case):
    return module.seal(case.journal, case.original.remote, case.original.ready)


def intact(case):
    assert (case.original.directory / "s1-install.sqlite").read_bytes() == case.original.raw
    assert case.journal.host_read()["operations"] == {}


def test_same_original_intent_and_result_are_durable_replay_not_return_authority(case):
    first = apply(case)
    assert first["created"] and first["receipt"]["kernel_S1_writes_denied"]
    assert all(first[k] is False for k in module.pending_authority())
    assert all(first["receipt"][k] is False for k in module.pending_authority())
    assert len(case.model.enables) == 1 and len(case.original.calls) == 3
    for name in (module.INTENT, module.RESULT):
        path = case.original.directory / name
        assert path.stat().st_mode == 0o100600
        assert canonical(json.loads(path.read_bytes())) == path.read_bytes()
    assert apply(case) == first | dict(created=False)
    assert len(case.model.enables) == 1 and len(case.original.calls) == 6
    intact(case)


@pytest.mark.parametrize("kind", ["plain-fd", "sqlite-no-transaction"])
def test_real_kernel_read_lease_excludes_legacy_writer_even_before_SQLite_intent(case, kind):
    path = case.original.directory / "s1-install.sqlite"
    if kind == "plain-fd":
        writer = os.open(path, os.O_RDWR | os.O_CLOEXEC)
    else:
        writer = sqlite3.connect(path.as_uri() + "?mode=rw", uri=True)
        writer.execute("SELECT * FROM scope").fetchall()
    try:
        with pytest.raises(ValueError, match="IncidentS1WritableHandlePresent"):
            apply(case)
    finally:
        os.close(writer) if kind == "plain-fd" else writer.close()
    assert not case.model.enables and not (case.original.directory / module.INTENT).exists()
    intact(case)
    assert apply(case)["created"]


def test_real_kernel_lease_break_on_competing_writer_aborts_before_effect(case, monkeypatch):
    s = case.original
    n = 0
    previous = signal.getsignal(signal.SIGIO)

    def current():
        nonlocal n
        n += 1
        if n == 2:
            with pytest.raises(BlockingIOError):
                os.open(s.directory / "s1-install.sqlite", os.O_WRONLY | os.O_NONBLOCK)
        return copy.deepcopy(s.view)

    monkeypatch.setattr(s.remote, "view", current)
    with pytest.raises(ValueError, match="IncidentS1WriteLeaseBroken"):
        apply(case)
    assert signal.getsignal(signal.SIGIO) == previous
    assert not case.model.enables and not (s.directory / module.INTENT).exists()
    intact(case)


@pytest.mark.parametrize("phase", [1, 2, 3])
def test_revocation_never_clears_the_native_flag_and_exact_resume_reauthenticates(
    case, monkeypatch, phase
):
    s = case.original
    n = 0

    def current():
        nonlocal n
        n += 1
        if n == phase:
            raise RuntimeError("TEST operator revoked")
        return copy.deepcopy(s.view)

    monkeypatch.setattr(s.remote, "view", current)
    with pytest.raises(RuntimeError, match="TEST operator revoked"):
        apply(case)
    assert bool(case.model.flags & module.IMMUTABLE) is (phase == 3)
    assert not (s.directory / module.RESULT).exists()
    intact(case)
    monkeypatch.setattr(s.remote, "view", lambda: copy.deepcopy(s.view))
    assert apply(case)["created"] is (phase != 3)
    assert len(case.model.enables) == 1


@pytest.mark.parametrize("code", [errno.EPERM, errno.EIO, errno.ENOTTY])
def test_unknown_setter_failure_keeps_intent_and_never_reissues_it(case, monkeypatch, code):
    calls = []

    def rejected(*args):
        calls.append(args)
        raise OSError(code, "TEST setter failed")

    monkeypatch.setattr(module, "enable", rejected)
    with pytest.raises(OSError):
        apply(case)
    assert (case.original.directory / module.INTENT).is_file()
    with pytest.raises(ValueError, match="IncidentS1WriteFenceOutcomeUnknown"):
        apply(case)
    assert len(calls) == 1 and not (case.original.directory / module.RESULT).exists()
    intact(case)


@pytest.mark.parametrize("kind", ["file-fsync", "result-parent-fsync", "short-write"])
def test_publication_failure_preserves_native_denial_and_raw_without_false_completion(
    case, monkeypatch, kind
):
    fsync, write = os.fsync, os.write

    def sync(fd):
        target = os.readlink(f"/proc/self/fd/{fd}")
        if case.model.flags & module.IMMUTABLE:
            if kind == "file-fsync" and target.endswith("s1-install.sqlite"):
                raise OSError("TEST S1 fsync failed")
            if kind == "result-parent-fsync" and (case.original.directory / module.RESULT).exists():
                if target == str(case.original.directory):
                    raise OSError("TEST result parent fsync failed")
        return fsync(fd)

    if kind == "short-write":
        monkeypatch.setattr(module.os, "write", lambda fd, raw: write(fd, raw[:7]))
        assert apply(case)["created"]
    else:
        monkeypatch.setattr(module.os, "fsync", sync)
        with pytest.raises(OSError):
            apply(case)
        assert case.model.flags & module.IMMUTABLE and len(case.model.enables) == 1
        monkeypatch.setattr(module.os, "fsync", fsync)
        assert not apply(case)["created"] and len(case.model.enables) == 1
    intact(case)


@pytest.mark.parametrize("name", [module.INTENT, module.RESULT])
@pytest.mark.parametrize(
    "kind", ["empty", "partial", "foreign", "symlink", "hardlink", "directory"]
)
def test_partial_foreign_or_nonregular_evidence_is_preserved_not_adopted(
    case, tmp_path, name, kind
):
    path = case.original.directory / name
    other = tmp_path / "TEST-unrelated"
    other.write_bytes(b"TEST preserved")
    if kind == "symlink":
        path.symlink_to(other)
    elif kind == "hardlink":
        os.link(other, path)
    elif kind == "directory":
        path.mkdir()
    else:
        path.write_bytes({"empty": b"", "partial": b"{", "foreign": b"{}"}[kind])
        path.chmod(0o600)
    with pytest.raises((ValueError, KeyError, OSError, ProtocolError)):
        apply(case)
    assert other.read_bytes() == b"TEST preserved" and not case.model.enables
    if kind == "directory":
        # mkdir changes the original parent's nlink. Its original read-view
        # correctly rejects that identity change; do not weaken production pins.
        assert (case.original.directory / "s1-install.sqlite").read_bytes() == case.original.raw
        with pytest.raises(ValueError, match="S1InstallReadViewChanged"):
            case.journal.host_read()
    else:
        intact(case)


@pytest.mark.parametrize(
    "kind", ["source-cut", "replaced-S1", "foreign-immutable", "filesystem", "missing-marker"]
)
def test_stale_or_foreign_original_rejected_before_new_flags(case, monkeypatch, kind):
    s = case.original
    if kind == "source-cut":
        s.view["custody"]["target_snapshot_current"] = False
    elif kind == "replaced-S1":
        (s.directory / "s1-install.sqlite").rename(s.directory / "TEST-original-kept.sqlite")
        (s.directory / "s1-install.sqlite").write_bytes(s.raw)
        (s.directory / "s1-install.sqlite").chmod(0o600)
    elif kind == "foreign-immutable":
        case.model.flags |= module.IMMUTABLE
    elif kind == "filesystem":
        monkeypatch.setattr(module, "filesystem_type", lambda fd: 0x01021994)
    else:
        (s.directory / retirement.NAME).unlink()
    with pytest.raises((ValueError, FileNotFoundError)):
        apply(case)
    assert not case.model.enables and not (s.directory / module.INTENT).exists()
    assert (s.directory / "s1-install.sqlite").read_bytes() == s.raw


def test_competing_sealer_flock_is_not_mistaken_for_a_legacy_writer_fence(case):
    code = "import fcntl,os,sys;f=os.open(sys.argv[1],os.O_RDONLY);fcntl.flock(f,fcntl.LOCK_EX);print('locked',flush=True);sys.stdin.read(1);os.close(f)"
    child = subprocess.Popen(
        [
            sys.executable,
            "-I",
            "-B",
            "-c",
            code,
            str(case.original.directory / "s1-install.sqlite"),
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    try:
        assert child.stdout.readline() == b"locked\n"
        with pytest.raises(ValueError, match="IncidentS1WriteFenceBusy"):
            apply(case)
    finally:
        child.communicate(b"x", timeout=10)
    assert child.returncode == 0 and not case.model.enables
    assert apply(case)["created"]


def test_real_lease_is_released_and_signal_handler_restored_even_on_failure(tmp_path):
    path = tmp_path / "TEST-data"
    path.write_bytes(b"TEST")
    before = signal.getsignal(signal.SIGIO)
    with module.opened(str(path), directory=False) as fd:
        with pytest.raises(RuntimeError):
            with module.read_lease(fd) as current:
                current()
                assert fcntl.fcntl(fd, fcntl.F_GETLEASE) == fcntl.F_RDLCK
                raise RuntimeError("TEST failure")
        assert fcntl.fcntl(fd, fcntl.F_GETLEASE) == fcntl.F_UNLCK
    assert signal.getsignal(signal.SIGIO) == before


def test_foreign_thread_cannot_replace_signal_handler_or_set_flag(case):
    with ThreadPoolExecutor(max_workers=1) as pool:
        with pytest.raises(ValueError):
            pool.submit(apply, case).result()
    assert not case.model.enables and not (case.original.directory / module.INTENT).exists()


def test_official_module_help_exposes_exact_original_inputs_no_generic_setter():
    result = subprocess.run(
        [sys.executable, "-B", "-m", "gpu_platform_agent.incident_s1_write_fence", "--help"],
        capture_output=True,
        timeout=20,
    )
    assert result.returncode == 0
    assert b"--startup-file" in result.stdout and b"--original-ready" in result.stdout
    assert b"--deployment-id" in result.stdout and b"--output" in result.stdout
    assert b"--clear" not in result.stdout and b"--flags" not in result.stdout


def test_linux_ioctl_ABI_only_enables_immutable_and_preserves_other_bits(monkeypatch):
    calls = []

    def ioctl(fd, command, value, mutate):
        assert value.itemsize == 8 and mutate is True
        calls.append((fd, command, list(value)))
        if command == 0x80086601:
            value[0] = 0x80000
        return 0

    monkeypatch.setattr(module.fcntl, "ioctl", ioctl)
    original = module.flags(123)
    module.enable(123, original)
    assert calls == [(123, 0x80086601, [0]), (123, 0x40086602, [0x80010])]


@pytest.mark.parametrize("code", [errno.EPERM, errno.EACCES, errno.EAGAIN, errno.EROFS])
def test_write_open_only_exact_EPERM_is_accepted_not_permission_or_readonly_mount(
    monkeypatch, code
):
    def rejected(name, flags, *, dir_fd):
        assert name == "s1-install.sqlite" and dir_fd == 123
        assert flags & os.O_NONBLOCK and not flags & (os.O_TRUNC | os.O_CREAT)
        raise OSError(code, "TEST writer open")

    monkeypatch.setattr(module.os, "open", rejected)
    if code == errno.EPERM:
        assert module._writer_denied(123) == errno.EPERM
    else:
        with pytest.raises(ValueError, match="IncidentS1WriteOpenNotImmutablyDenied"):
            module._writer_denied(123)


def test_successful_writer_open_is_closed_without_writing_not_a_fence(tmp_path):
    path = tmp_path / "s1-install.sqlite"
    path.write_bytes(b"TEST unchanged")
    with module.opened(str(tmp_path), directory=True) as parent:
        with pytest.raises(ValueError, match="IncidentS1WriteOpenNotDenied"):
            module._writer_denied(parent)
    assert path.read_bytes() == b"TEST unchanged"


def test_replay_rechecks_original_marker_and_ready_not_cached_receipt(case):
    first = apply(case)
    marker = case.original.directory / retirement.NAME
    original = marker.read_bytes()
    marker.write_bytes(b"TEST incomplete marker")
    with pytest.raises((ValueError, ProtocolError)):
        apply(case)
    assert case.model.flags & module.IMMUTABLE and len(case.model.enables) == 1
    marker.write_bytes(original)  # TEST repair only, never a production option.
    with pytest.raises(ValueError):
        module.seal(case.journal, case.original.remote, b"{}")
    assert first == apply(case) | dict(created=True)
    intact(case)
