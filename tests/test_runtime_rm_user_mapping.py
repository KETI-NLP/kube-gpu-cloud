"""Synthetic ioctl/VMA ports only. Never native/physical/S1/GPU acceptance."""

import ctypes as c
import errno
import json
import os
import stat
import threading
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_rm_client_probe as client
from gpu_platform_agent import runtime_rm_user_mapping as m

GPU = "GPU-217a6f07-bd96-2280-dd89-46bf9f274bab"
TOKEN = 0x12345000  # Synthetic RM token, NOT a userspace VMA address.


@pytest.fixture
def owned(monkeypatch):
    s = SimpleNamespace(fault=None, opened=[], closed=[], calls=[], maps=[], events=[], checks=0)

    def current():
        s.checks += 1
        if s.fault == "current" or s.fault == "current-after-context" and 0x4E in s.calls:
            raise PermissionError
        if s.fault == "current-after-mmap" and s.maps:
            raise PermissionError
        if s.fault == "root-drift" and 0x4E in s.calls:
            obj.session.root = 0xDEAD
        if s.fault == "FD-field-drift" and 0x4E in s.calls:
            obj.control_fd = 99
        if s.fault == "unmap-intent-drift" and obj._unmap is not None:
            obj._unmap.root = 0xDEAD
        if s.fault == "reentrant-initial-close":
            obj.close()

    obj = m.OwnRMUserMapping(GPU, current)

    def open_(path, flags):
        assert flags == os.O_RDWR | os.O_NOFOLLOW | os.O_CLOEXEC
        index = len(s.opened)
        if s.fault == "open-" + str(index):
            raise OSError
        assert path == ("/dev/nvidia0" if index == 1 else "/dev/nvidiactl")
        fd = 17 + index
        s.opened.append(fd)
        return fd

    def fstat(fd):
        if fd in s.closed:
            raise OSError
        bad = s.fault == "metadata-" + str(fd)
        return SimpleNamespace(
            st_mode=stat.S_IFREG if bad else stat.S_IFCHR,
            st_uid=0,
            st_dev=9,
            st_ino=10 if s.fault != "identity-replaced" else 11,
            st_rdev=os.makedev(195, 0 if fd == 18 else 255),
        )

    def close(fd):
        assert fd not in s.closed
        s.closed.append(fd)
        s.events.append(("close", fd))
        if s.fault == "close-" + str(fd):
            raise OSError

    monkeypatch.setattr(
        m,
        "os",
        SimpleNamespace(
            getpid=os.getpid,
            open=open_,
            fstat=fstat,
            major=os.major,
            minor=os.minor,
            close=close,
            O_RDWR=os.O_RDWR,
            O_NOFOLLOW=os.O_NOFOLLOW,
            O_CLOEXEC=os.O_CLOEXEC,
        ),
    )

    def ioctl(fd, number, value):
        assert fd == 17
        if isinstance(value, client.Alloc):
            assert number == 0x2B and value.klass in (0x41, 0x80, 0x2080)
            if value.klass == 0x41:
                value.new = 0x9000
            elif value.klass == 0x80:
                assert c.cast(value.params, c.POINTER(client.Device)).contents.va_mode == 2
            if s.fault == "alloc-" + str(value.klass):
                raise OSError
            value.status = 0
            if s.fault == "root-response-fields" and value.klass == 0x41:
                value.parent = 1
        elif isinstance(value, client.Control):
            cmd = value.cmd
            if cmd == 0x201:
                body = c.cast(value.params, c.POINTER(client.Attached)).contents
                body.ids[0] = 0
                if s.fault == "multiple-GPUs":
                    body.ids[1] = 1
            elif cmd == 0x205:
                body = c.cast(value.params, c.POINTER(client.IdInfo)).contents
                if s.fault == "device-id":
                    body.device = 1
            elif cmd == 0x2080014A:
                body = c.cast(value.params, c.POINTER(client.Gid)).contents
                raw = (
                    GPU if s.fault != "GPU-UUID" else "GPU-00000000-0000-0000-0000-000000000000"
                ).encode()
                body.length = len(raw)
                body.data[: len(raw)] = raw
            else:
                assert cmd == 0x20800102
                body = c.cast(value.params, c.POINTER(client.Infos)).contents
                body.rows[0].data = 1 if s.fault == "MIG" else 2
            value.status = 0
        else:
            assert number == 0x29 and isinstance(value, client.Free)
            assert (value.root, value.parent, value.object) == (0x9000, 0, 0x9000)
            assert obj._root is None and obj.session.root == 0
            s.calls.append(number)
            s.events.append(("free", value.root))
            if s.fault == "free-loss":
                raise OSError
            value.status = 0

    monkeypatch.setattr(client, "_ioctl", ioctl)
    monkeypatch.setattr(m, "_ioctl", ioctl)

    def allocate(fd, root, callback):
        assert (fd, root) == (18, 0x9000)
        callback()
        if s.fault == "allocation-loss":
            raise OSError
        callback()

    def register(fd, control, callback):
        assert (fd, control) == (18, 17)
        callback()
        callback()

    monkeypatch.setattr(m, "_allocate", allocate)
    monkeypatch.setattr(m, "_register_fd", register)

    def map_ioctl(fd, request, value):
        assert fd == 17
        number = request & 255
        assert request == (3 << 30) | (c.sizeof(value) << 16) | (ord("F") << 8) | number
        s.calls.append(number)
        s.events.append(("ioctl", number))
        if number == 0x4E:
            assert type(value) is m.MapFD
            p = value.params
            assert (
                p.root,
                p.device,
                p.memory,
                p.offset,
                p.length,
                p.address,
                p.status,
                p.flags,
                value.fd,
            ) == (0x9000, 0x1001, 0x1003, 0, m.BYTES, 0, m.BAD, 0, 19)
            if s.fault == "map-loss":
                raise OSError
            p.address, p.status, p.flags = TOKEN, 0, m.SYSMEM_MAP_FLAGS
            if s.fault == "copyout-loss":
                raise OSError
            if s.fault in {
                "map-root",
                "map-device",
                "map-memory",
                "map-offset",
                "map-length",
                "map-status",
                "map-flags",
            }:
                key = s.fault[4:]
                setattr(p, key, getattr(p, key) + 1)
            if s.fault == "map-fd":
                value.fd = 99
            if s.fault and s.fault.startswith("map-output-bit-"):
                p.flags ^= 1 << int(s.fault.removeprefix("map-output-bit-"))
        else:
            assert number == 0x4F and type(value) is m.Unmap
            assert (value.root, value.device, value.memory, value.address, value.flags) == (
                0x9000,
                0x1001,
                0x1003,
                TOKEN,
                m.SYSMEM_MAP_FLAGS,
            )
            assert obj._unmap is None
            if s.fault == "unmap-loss":
                raise OSError
            value.status = 1 if s.fault == "unmap-status" else 0
            if s.fault == "unmap-fields":
                value.address += 1
        return -1 if s.fault == "ioctl-return" else 0

    monkeypatch.setattr(
        m,
        "fcntl",
        SimpleNamespace(
            ioctl=map_ioctl,
            fcntl=lambda fd, op: 0 if s.fault == "CLOEXEC" else 1,
            F_GETFD=1,
            FD_CLOEXEC=1,
        ),
    )

    class Mapping:
        def __len__(self):
            return m.BYTES + (1 if s.fault == "mapping-length" else 0)

        def __getitem__(self, key):
            raise AssertionError("No data read")

        def __setitem__(self, key, value):
            raise AssertionError("No data write")

        def close(self):
            s.events.append(("munmap", 1))
            assert obj._mapping is None and obj.closed
            if s.fault == "munmap-loss":
                raise OSError
            obj.close()  # Reentrant cleanup must not repeat an effect.

    def map_(fd, length, *, flags, prot, offset):
        assert (fd, length, flags, prot, offset) == (19, m.BYTES, 1, 1, 0)
        if not obj.context_attempted:
            assert obj.unprepared_attempted and not obj.unprepared_rejected and not s.calls
            s.events.append(("unprepared-mmap", fd))
            if s.fault == "unprepared-unexpected-success":
                value = Mapping()
                s.maps.append(value)
                return value
            raise OSError(errno.EIO if s.fault == "unprepared-loss" else errno.EINVAL, "TEST")
        assert obj.context_verified and s.calls == [0x4E]
        if s.fault == "mmap-failure":
            raise OSError
        value = Mapping()
        s.maps.append(value)
        return value

    monkeypatch.setattr(m, "mmap", SimpleNamespace(mmap=map_, MAP_SHARED=1, PROT_READ=1))
    return obj, s


def test_exact_unix_ABI_sizes_offsets_and_escape_numbers():
    assert m.CACHE_DEFAULT == 0x03000000 and m.SYSMEM_MAP_FLAGS == 0x03008000
    assert m.abi() == dict(
        Map=48, MapFD=56, Unmap=32, map_ioctl=0x4E, unmap_ioctl=0x4F, bytes=16384
    )
    assert [
        getattr(m.Map, n).offset
        for n in ("root", "device", "memory", "offset", "length", "address", "status", "flags")
    ] == [0, 4, 8, 16, 24, 32, 40, 44]
    assert [
        getattr(m.Unmap, n).offset
        for n in ("root", "device", "memory", "address", "status", "flags")
    ] == [0, 4, 8, 16, 24, 28]


def test_new_own_FDs_one_context_readonly_VMA_and_original_cleanup(owned):
    obj, s = owned
    with obj:
        assert obj.mapped and obj.context_verified
        with pytest.raises(ValueError):
            obj.report()
    obj.close()
    assert s.closed == [19, 18, 17] and s.calls == [0x4E, 0x4F, 0x29]
    assert s.events == [
        ("unprepared-mmap", 19),
        ("ioctl", 0x4E),
        ("munmap", 1),
        ("ioctl", 0x4F),
        ("close", 19),
        ("free", 0x9000),
        ("close", 18),
        ("close", 17),
    ]
    report = obj.report()
    assert report["owned_VMA_RM_context_root_FDs_closed"]
    assert report["whole_return_or_fence_or_accounting_authority"] is False
    assert report["GPU_VA_or_channel_or_compute"] is False
    assert str(TOKEN) not in json.dumps(report) and str(TOKEN) not in repr(obj)
    with pytest.raises(ValueError):
        obj.__enter__()


@pytest.mark.parametrize(
    "fault",
    [
        "current",
        "root-response-fields",
        "ioctl-return",
        "unprepared-loss",
        "unprepared-unexpected-success",
        "open-0",
        "open-1",
        "open-2",
        "metadata-17",
        "metadata-18",
        "metadata-19",
        "CLOEXEC",
        "alloc-65",
        "alloc-128",
        "alloc-8320",
        "allocation-loss",
        "multiple-GPUs",
        "device-id",
        "GPU-UUID",
        "MIG",
        "map-loss",
        "copyout-loss",
        "map-root",
        "map-device",
        "map-memory",
        "map-offset",
        "map-length",
        "map-status",
        "map-flags",
        "map-fd",
        "mmap-failure",
        "mapping-length",
        "current-after-context",
        "current-after-mmap",
        "root-drift",
        "FD-field-drift",
        "unmap-intent-drift",
        "reentrant-initial-close",
    ],
)
def test_failure_or_current_loss_never_retries_or_adopts_handles(owned, fault):
    obj, s = owned
    s.fault = fault
    with pytest.raises((ValueError, OSError, PermissionError, RuntimeError)):
        obj.__enter__()
    previous = list(s.events)
    obj.close()
    assert s.events == previous
    assert obj.closed and s.calls.count(0x4E) <= 1 and s.calls.count(0x4F) <= 1
    assert s.calls.count(0x29) <= 1 and 99 not in s.closed
    assert len(s.closed) == len(set(s.closed))
    assert all(event[1] == 0x9000 for event in s.events if event[0] == "free")
    with pytest.raises(ValueError):
        obj.__enter__()
    with pytest.raises(ValueError):
        obj.report()


@pytest.mark.parametrize(
    "field", ["root", "device", "memory", "offset", "length", "status", "flags", "fd"]
)
def test_map_readback_diagnostic_is_bounded_public_fields_and_keeps_rejection(owned, field):
    obj, s = owned
    s.fault = "map-" + field
    with pytest.raises(ValueError) as error:
        obj.__enter__()
    status = 1 if field == "status" else 0
    flags = m.SYSMEM_MAP_FLAGS + (field == "flags")
    message = f"OwnRMMapReadbackRejected:status={status:08x}:flags={flags:08x}:fields={field}"
    assert error.value.args == (message,)
    assert str(error.value) == message and vars(error.value) == {}
    assert not any(str(private) in message for private in (TOKEN, 0x9000, 0x1001, 0x1003))
    assert obj.closed and not obj.cleanup_failed
    assert not obj.context_verified and not obj.mapped and not s.maps
    assert s.calls == [0x4E, 0x29] and s.closed == [19, 18, 17]
    previous = list(s.events)
    obj.close()
    assert s.events == previous
    with pytest.raises(ValueError):
        obj.report()


@pytest.mark.parametrize("bit", range(32))
def test_sysmem_DIRECT_response_requires_every_bit_not_an_allowlist_mask(owned, bit):
    obj, s = owned
    s.fault = "map-output-bit-" + str(bit)
    with pytest.raises(ValueError, match="OwnRMMapReadbackRejected:.*fields=flags$"):
        obj.__enter__()
    assert obj.closed and not obj.cleanup_failed and not obj.mapped
    assert s.calls == [0x4E, 0x29] and not s.maps and s.closed == [19, 18, 17]
    before = list(s.events)
    obj.close()
    assert s.events == before
    with pytest.raises(ValueError):
        obj.report()


@pytest.mark.parametrize(
    "fault",
    [
        "munmap-loss",
        "unmap-loss",
        "unmap-status",
        "unmap-fields",
        "free-loss",
        "close-17",
        "close-18",
        "close-19",
    ],
)
def test_ambiguous_cleanup_continues_other_owned_cleanup_and_never_retries(owned, fault):
    obj, s = owned
    obj.__enter__()
    s.fault = fault
    with pytest.raises(RuntimeError, match="CleanupIncomplete"):
        obj.close()
    assert s.closed == [19, 18, 17] and s.calls == [0x4E, 0x4F, 0x29]
    events = list(s.events)
    obj.close()
    assert s.events == events and obj.cleanup_failed
    with pytest.raises(ValueError):
        obj.report()


def test_replaced_FD_identity_is_not_closed_or_reused_for_RM_cleanup(owned):
    obj, s = owned
    obj.__enter__()
    s.fault = "identity-replaced"
    with pytest.raises(RuntimeError, match="CleanupIncomplete"):
        obj.close()
    assert s.closed == [] and s.calls == [0x4E]  # No ioctl/close through replacement FDs.
    assert obj.cleanup_failed


def test_foreign_thread_cannot_create_map_or_close_original_resources(owned):
    obj, s = owned
    obj.__enter__()
    events = list(s.events)
    failures = []

    def other():
        for method in (obj.__enter__, obj.close, obj.report):
            try:
                method()
            except ValueError:
                failures.append(1)

    child = threading.Thread(target=other)
    child.start()
    child.join(timeout=5)
    assert not child.is_alive() and len(failures) == 3 and s.events == events
    obj.close()


def test_closed_or_partial_report_cannot_restart_or_adopt_a_previous_attempt(owned):
    obj, s = owned
    obj.close()
    assert not s.events
    with pytest.raises(ValueError):
        obj.__enter__()
    with pytest.raises(ValueError):
        obj.report()


@pytest.mark.parametrize("fd", [-1, True, 2**31, None])
def test_invalid_syscall_FD_rejected_before_IO(owned, fd):
    _, s = owned
    with pytest.raises(ValueError):
        m._call(fd, 0x4E, m.MapFD())
    assert not s.calls


@pytest.mark.parametrize(
    "number,kind", [(0x21, m.MapFD), (0x22, m.Unmap), (0x4E, m.Unmap), (0x4F, m.MapFD)]
)
def test_RM_function_numbers_and_wrong_Unix_wrapper_rejected(owned, number, kind):
    _, s = owned
    with pytest.raises(ValueError):
        m._call(17, number, kind())
    assert not s.calls


def test_tampered_cleanup_intent_never_targets_foreign_RM_root(owned):
    obj, s = owned
    obj.__enter__()
    obj._unmap.root = 0xDEAD
    with pytest.raises(RuntimeError, match="CleanupIncomplete"):
        obj.close()
    assert s.calls == [0x4E, 0x29] and s.closed == [19, 18, 17]
    assert ("free", 0x9000) in s.events


def test_process_identity_change_never_acts_on_inherited_resources(owned, monkeypatch):
    obj, s = owned
    obj.__enter__()
    pid = obj.owner[0]
    monkeypatch.setattr(m.os, "getpid", lambda: pid + 1)
    before = list(s.events)
    for action in (obj.__enter__, obj.close, obj.report):
        with pytest.raises(ValueError):
            action()
    assert s.events == before
    monkeypatch.setattr(m.os, "getpid", lambda: pid)
    obj.close()


@pytest.mark.parametrize(
    "value",
    [
        None,
        1,
        "GPU-bad",
        "GPU-00000000-0000-0000-0000-00000000000A",
        "00000000-0000-0000-0000-000000000000",
    ],
)
def test_invalid_GPU_input_rejected_without_open(value):
    with pytest.raises((ValueError, TypeError)):
        m.OwnRMUserMapping(value, lambda: None)
