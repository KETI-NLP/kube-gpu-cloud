"""Kernel-enforced retirement of ONE original pre-native S1 file.

A real read lease excludes pre-existing writable file descriptions; the ext4
immutable bit then rejects future writer opens, including older S1 code which
does not understand the deny marker. No writer is killed, bytes are never
changed, and immutable is NEVER cleared. This is not GPU termination, device
reacceptance, historical measurement, or permission to release a reservation.
"""

import array
import errno
import fcntl
import os
import signal
import stat
import threading
from contextlib import contextmanager
from pathlib import Path

from gpu_platform_contracts.serving_incidents import pending_authority
from gpu_platform_evidence import canonical, digest

from gpu_platform_agent import incident_native_retirement as retirement
from gpu_platform_agent.incident_reboot import filesystem_type
from gpu_platform_agent.node_journal import write_new
from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
from gpu_platform_agent.scoped_runc import DirectoryPin, file_identity, opened
from gpu_platform_agent.strict_json import decode_json

PROFILE = "incident-original-S1-write-fence/v1"
INTENT = "incident-s1-write-fence-intent.json"
RESULT = "incident-s1-write-fence-result.json"
IMMUTABLE = 0x10
EXT4 = 0xEF53


def check(value, code="IncidentS1WriteFenceRejected"):
    if not value:
        raise ValueError(code)


def flags(fd):
    # Linux UAPI uses _IOR('f',1,long), but copies a 32-bit flag word.
    value = array.array("L", [0])
    check(value.itemsize == 8)
    fcntl.ioctl(fd, 0x80086601, value, True)
    check(0 <= value[0] < 2**32)
    return value[0]


def enable(fd, previous):
    # No generic setter and no clearing path. Preserve every other inode flag.
    value = array.array("L", [previous | IMMUTABLE])
    check(value.itemsize == 8)
    fcntl.ioctl(fd, 0x40086602, value, True)


@contextmanager
def read_lease(fd):
    """Actual kernel exclusion, not flock, a directory census or a callback."""
    check(threading.current_thread() is threading.main_thread())
    owner = os.getpid(), threading.get_ident()
    previous = signal.getsignal(signal.SIGIO)
    check(previous in {signal.SIG_DFL, signal.SIG_IGN})
    broken = False

    def interrupted(_number, _frame):
        nonlocal broken
        broken = True

    def current():
        check(owner == (os.getpid(), threading.get_ident()))
        check(
            not broken and fcntl.fcntl(fd, fcntl.F_GETLEASE) == fcntl.F_RDLCK,
            "IncidentS1WriteLeaseBroken",
        )

    try:
        # Only serializes competing sealers. The read lease below, NOT flock,
        # excludes legacy SQLite writers which do not know this protocol.
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        raise ValueError("IncidentS1WriteFenceBusy") from None
    signal.signal(signal.SIGIO, interrupted)
    acquired = False
    try:
        fcntl.fcntl(fd, fcntl.F_SETOWN, os.getpid())
        try:
            fcntl.fcntl(fd, fcntl.F_SETLEASE, fcntl.F_RDLCK)
        except OSError as error:
            if error.errno in {errno.EAGAIN, errno.EACCES}:
                raise ValueError("IncidentS1WritableHandlePresent") from None
            raise
        acquired = True
        current()
        yield current
        current()
    finally:
        try:
            if acquired:
                fcntl.fcntl(fd, fcntl.F_SETLEASE, fcntl.F_UNLCK)
        finally:
            signal.signal(signal.SIGIO, previous)
            fcntl.flock(fd, fcntl.LOCK_UN)


def _pin(info):
    return {
        key: getattr(info, "st_" + key) for key in ("dev", "ino", "uid", "gid", "mode", "nlink")
    }


def _file(fd, journal, marker):
    retirement._local(journal)
    info = os.fstat(fd)
    check(stat.S_ISREG(info.st_mode) and info.st_uid == os.geteuid() and info.st_nlink == 1)
    check(info.st_mode & 0o077 == 0 and info.st_size == marker["S1_metadata_bytes"])
    check(
        file_identity(os.stat(journal.directory / "s1-install.sqlite", follow_symlinks=False))
        == file_identity(info)
    )
    check(filesystem_type(fd) == EXT4, "IncidentS1WriteFenceFilesystemUnsupported")
    check(
        retirement._raw_s1(journal) == (marker["S1_metadata_bytes"], marker["S1_metadata_sha256"])
    )
    check(Path("/proc/sys/kernel/random/boot_id").read_text().strip() == marker["boot_id"])
    return _pin(info)


def _stored(parent, name):
    try:
        fd = os.open(
            name, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent
        )
    except FileNotFoundError:
        return None
    try:
        info = os.fstat(fd)
        check(stat.S_ISREG(info.st_mode) and info.st_uid == os.geteuid() and info.st_nlink == 1)
        check(info.st_mode & 0o077 == 0 and 0 < info.st_size <= 32768)
        raw = os.read(fd, 32769)
        check(len(raw) == info.st_size)
        value = decode_json(raw, "S1 write fence")
        check(canonical(value) == raw)
        check(file_identity(os.fstat(fd)) == file_identity(info))
        check(
            file_identity(os.stat(name, dir_fd=parent, follow_symlinks=False))
            == file_identity(info)
        )
        return value
    finally:
        os.close(fd)


def _put(journal, parent, name, value):
    # Existing/partial/foreign bytes are never repaired, replaced or adopted.
    stored = _stored(parent, name)
    if stored is None:
        raw = canonical(value)
        check(len(raw) <= 32768)
        fd = os.open(
            name,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_CLOEXEC | os.O_NOFOLLOW,
            0o600,
            dir_fd=parent,
        )
        try:
            offset = 0
            while offset < len(raw):
                size = os.write(fd, raw[offset:])
                check(type(size) is int and size > 0)
                offset += size
            os.fsync(fd)
            check(
                file_identity(os.fstat(fd))
                == file_identity(os.stat(name, dir_fd=parent, follow_symlinks=False))
            )
        finally:
            os.close(fd)
    else:
        check(stored == value, "IncidentS1WriteFenceConflict")
    os.fsync(parent)
    check(_stored(parent, name) == value)


def _writer_denied(parent):
    # O_NONBLOCK cannot wait for or outlive a lease break. Never truncate/write.
    try:
        fd = os.open(
            "s1-install.sqlite",
            os.O_WRONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC,
            dir_fd=parent,
        )
    except OSError as error:
        check(error.errno == errno.EPERM, "IncidentS1WriteOpenNotImmutablyDenied")
        return errno.EPERM
    else:
        os.close(fd)
        raise ValueError("IncidentS1WriteOpenNotDenied")


def seal(journal, remote, original_ready):
    check(type(journal) is S1InstallJournal and journal.read_only)
    check(type(remote) is retirement.RetirementRemote)
    retirement._local(journal)
    view = remote.view()
    marker = retirement._body(journal.header, view, original_ready)
    interrupted = retirement.interrupted_reference(view, marker)
    if interrupted is not None:
        from gpu_platform_agent.incident_interrupted_session import verify_reference

        verify_reference(journal, original_ready, marker, interrupted)
    shown = retirement.status(journal)
    check(shown["marker"] == marker)
    with opened(str(journal.directory), directory=True) as parent:
        pin = DirectoryPin(**marker["original_directory_pin"])
        pin.matches(parent)
        with opened(str(journal.directory / "s1-install.sqlite"), directory=False) as fd:
            identity = _file(fd, journal, marker)
            with read_lease(fd) as lease_current:
                # A read lease rejects any existing SQLite writer FD, including
                # one which has not yet acquired its transaction lock.
                lease_current()
                state = journal.host_read()
                check(retirement.state_matches(state, marker, interrupted=interrupted is not None))
                before = flags(fd)
                intent = _stored(parent, INTENT)
                stored_result = _stored(parent, RESULT)
                if intent is None:
                    check(stored_result is None, "IncidentS1ForeignWriteFenceResult")
                    check(not before & IMMUTABLE, "IncidentS1ForeignImmutableFile")
                    intent = dict(
                        profile=PROFILE,
                        marker_sha256=digest(marker),
                        original_file=identity,
                        filesystem=EXT4,
                        previous_flags=before,
                        desired_flags=before | IMMUTABLE,
                    )
                    created = True
                else:
                    created = False
                    check(
                        type(intent["previous_flags"]) is int
                        and 0 <= intent["previous_flags"] < 2**32
                    )
                    check(not intent["previous_flags"] & IMMUTABLE)
                    check(
                        intent
                        == dict(
                            profile=PROFILE,
                            marker_sha256=digest(marker),
                            original_file=identity,
                            filesystem=EXT4,
                            previous_flags=intent["previous_flags"],
                            desired_flags=intent["previous_flags"] | IMMUTABLE,
                        )
                    )
                    check(before == intent["desired_flags"], "IncidentS1WriteFenceOutcomeUnknown")
                check(remote.view() == view)
                lease_current()
                check(_file(fd, journal, marker) == identity)
                _put(journal, parent, INTENT, intent)
                if created:
                    lease_current()
                    enable(fd, before)  # Intent is durable BEFORE the one setter.
                os.fsync(fd)
                lease_current()
                check(flags(fd) == intent["desired_flags"])
                denied = _writer_denied(parent)
                lease_current()
                check(remote.view() == view)
                check(_file(fd, journal, marker) == identity and journal.host_read() == state)
                check(retirement.status(journal)["marker"] == marker)
                pin.matches(parent)
                result = dict(
                    **intent,
                    write_open_errno=denied,
                    read_lease_verified=True,
                    kernel_S1_writes_denied=True,
                    original_S1_bytes_and_history_preserved=True,
                    **pending_authority(),
                )
                lease_current()
                _put(journal, parent, RESULT, result)
                lease_current()
                check(
                    flags(fd) == intent["desired_flags"] and _file(fd, journal, marker) == identity
                )
    return dict(
        receipt=result, receipt_sha256=digest(result), created=created, **pending_authority()
    )


def main():
    import argparse

    from gpu_platform_agent.authority_relay import AuthorityRemote, _read, read_token
    from gpu_platform_agent.runtime_gpu_host_runtime import _journal_inputs, _startup_inputs

    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("startup-file", "original-ready", "token-file", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    for name in ("server", "deployment-id", "ca-file", "ca-sha256", "connect-address"):
        parser.add_argument("--" + name, required=name in {"server", "deployment-id"})
    args = parser.parse_args()
    check(os.geteuid() == 0 and args.output.is_absolute())
    startup, _ = _startup_inputs(
        decode_json(_read(args.startup_file, 2 * 1024**2), "original startup")
    )
    values = _journal_inputs(startup)
    check(Path(values["directory"]).is_relative_to("/var/lib/gpu-platform"))
    journal = S1InstallJournal(**values, read_only=True)
    try:
        remote = retirement.RetirementRemote(
            AuthorityRemote(
                "release",
                args.server,
                read_token(args.token_file),
                ca_file=args.ca_file,
                ca_sha256=args.ca_sha256,
                connect_address=args.connect_address,
            ),
            args.deployment_id,
        )
        result = seal(journal, remote, _read(args.original_ready, 2 * 1024**2))
        write_new(args.output, canonical(result))
        print(
            canonical(
                dict(
                    profile=PROFILE,
                    receipt_sha256=result["receipt_sha256"],
                    kernel_S1_writes_denied=True,
                    **pending_authority(),
                )
            ).decode()
        )
    finally:
        journal.close()


if __name__ == "__main__":
    main()
