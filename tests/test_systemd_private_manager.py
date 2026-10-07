"""Actual OS codec/socket FD tests; explicitly synthetic PID1/unit positives.

No real manager admission, unit/cgroup changes, native permission or GPU proof.
"""

import ctypes as c
import hashlib
import os
import select
import signal
import socket
import struct
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path
from threading import Event, Thread
from types import SimpleNamespace

import pytest
import test_runtime_cri as cri
import test_scoped_runtime_guard as fixture
from gpu_platform_agent import systemd_private_manager as m
from gpu_platform_agent.runtime_cri_peer import ShimIdentity
from gpu_platform_agent.runtime_sandbox_execution import SandboxExecutionTarget
from gpu_platform_agent.runtime_sandbox_member import SandboxMemberTarget
from gpu_platform_agent.systemd_deadline import DeadlineError, SystemdDeadlineReader, typed
from gpu_platform_evidence import canonical
from test_runtime_sandbox_deadline_install import os_fixture
from test_workload_compiler import NOW

target = fixture.target


@pytest.fixture
def case(target):
    s = os_fixture(target)
    s["active"].update(s["paths"])
    original = ShimIdentity(
        1, 0, 100, target.scope.boot_id, 0, 0, "a" * 64, "/", ((1, 2), (3, 4), (5, 6))
    )
    policy = m.PrivateManagerPolicy(original, "a" * 64, "/approved/libsystemd.so", "b" * 64)
    return SimpleNamespace(**s, original=original, policy=policy)


@pytest.fixture
def installed(case, tmp_path, monkeypatch):
    """TEST-only original manager/UID0/path/kernel; no product positive knobs."""
    s = case
    state = dict(
        peer=s.original,
        creds=(1, 0, 0),
        stream=socket.SOCK_STREAM,
        closed=[],
        calls=[],
        hooks=[lambda: None],
        sockets=[],
        peerfds=[],
    )
    original_stat, original_fstat = os.stat, os.fstat
    (tmp_path / "private").touch()

    def info(value, *, socket_leaf=False):
        return SimpleNamespace(
            st_uid=0,
            st_gid=0,
            st_mode=0o140700 if socket_leaf else 0o40755,
            st_dev=value.st_dev,
            st_ino=value.st_ino,
            st_nlink=value.st_nlink,
            st_size=value.st_size,
            st_mtime_ns=value.st_mtime_ns,
            st_ctime_ns=value.st_ctime_ns,
        )

    @contextmanager
    def opened(_path, *, directory):
        assert _path == "/run/systemd" and directory
        fd = os.open(tmp_path, os.O_RDONLY | os.O_DIRECTORY)
        state["parent"] = fd
        try:
            yield fd
        finally:
            os.close(fd)

    def fstat(fd):
        value = original_fstat(fd)
        return info(value) if fd == state.get("parent") else value

    def stat(path, **kwargs):
        if path == "private" and "dir_fd" in kwargs:
            return info(original_stat(path, **kwargs), socket_leaf=True)
        return original_stat(path, **kwargs)

    class Channel:
        family = socket.AF_UNIX

        def __init__(self, *_args):
            self.closed = False
            state["sockets"].append(self)

        def settimeout(self, value):
            assert value == 5

        def connect(self, path):
            assert path == f"/proc/self/fd/{state['parent']}/private"

        def getsockopt(self, _level, option, *_args):
            if option == socket.SO_TYPE:
                return state["stream"]
            if option == socket.SO_PEERCRED:
                return struct.pack("3i", *state["creds"])
            assert option == 77
            fd = os.open("/dev/null", os.O_RDONLY | os.O_CLOEXEC)
            state["peerfds"].append(fd)
            return fd

        def close(self):
            self.closed = True
            state["closed"].append("socket")

    class Peer:
        def __init__(self, original, *, kernel_fd):
            assert original == s.original
            original_fstat(kernel_fd)
            self.closed = False

        def inspect(self):
            assert not self.closed
            return state["peer"]

        def close(self):
            self.closed = True
            state["closed"].append("peer")

    class Bus:
        def __init__(self, lib, channel):
            assert lib == "TEST-OS-codec" and channel is state["sockets"][-1]
            self.closed = False

        def call(self, path, interface, method, arguments, signature, *, variant):
            assert not self.closed
            state["calls"].append((path, interface, method, arguments, signature, variant))
            if method == "GetUnit":
                result = dict(type="o", data=[s.paths[arguments[0]]])
            else:
                result = s.values[path, arguments[0].split(".")[-1], arguments[1]]
            state["hooks"][0]()
            return canonical(result)

        def close(self):
            self.closed = True
            state["closed"].append("bus")

    monkeypatch.setattr(m, "opened", opened)
    monkeypatch.setattr(m.os, "fstat", fstat)
    monkeypatch.setattr(m.os, "stat", stat)
    monkeypatch.setattr(m.socket, "socket", Channel)
    monkeypatch.setattr(m, "KernelProcessHandle", Peer)
    monkeypatch.setattr(m.ShimIdentity, "inspect_kernel", lambda _pid: s.original)
    monkeypatch.setattr(m, "_library", lambda _policy: "TEST-OS-codec")
    monkeypatch.setattr(m, "_Bus", Bus)
    s.state = state
    return s


def test_existing_reader_original_manager_reopen_and_false_authority_ceilings(installed):
    s = installed
    for _ in range(2):
        with m.PrivateSystemdManager(s.plan, s.policy) as manager:
            reader = manager.reader()
            assert type(reader) is SystemdDeadlineReader and reader.run is manager
            result = reader.inspect("01" * 16, "02" * 16, now=NOW)
            assert result["native_metadata_matches"]
            assert all(result[k] is False for k in result if k.endswith(("verified", "authorized")))
            assert s.unit_calls == []
        with pytest.raises(m.PrivateManagerError):
            reader.boot()
    assert s.state["closed"] == ["bus", "peer", "socket"] * 2
    for fd in s.state["peerfds"]:
        with pytest.raises(OSError):
            os.fstat(fd)


def test_CPU_original_plan_anchor_readback_without_allocation_or_native_grant(installed, target):
    s = installed
    app = cri.class_target(target)
    member = SandboxMemberTarget(
        app.binding,
        app.group_id,
        app.generation,
        app.rank,
        app.boot_id,
        app.pod_uid,
        app.start_before,
    )
    cpu = SandboxExecutionTarget(member, "a" * 64, "b" * 64, "c" * 64, "d" * 64)
    s.__dict__.update(os_fixture(cpu))
    s.active.update(s.paths)
    with m.PrivateSystemdManager(s.plan, s.policy) as manager:
        reader = manager.reader()
        assert reader.anchor_process("01" * 16) == {
            "pid": 100,
            "cgroup": "/system.slice/" + s.plan.service,
            "boot_id": cpu.scope.boot_id,
        }
        result = reader.inspect("01" * 16, "02" * 16, now=NOW)
        assert result["target_sha256"] == cpu.sha256
        assert not result["independent_deadline_verified"]
        assert not result["allocation_authority_verified"]
        assert s.unit_calls == []


@pytest.mark.parametrize(
    "field",
    ["pid", "start_ticks", "boot_id", "uid", "gid", "executable_sha256", "cgroup", "namespaces"],
)
def test_peer_replacement_denies_without_lookup_or_reconnect(installed, field):
    s = installed
    changes = dict(
        pid=2,
        start_ticks=101,
        boot_id="aaaaaaaa-aaaa-4aaa-aaaa-aaaaaaaaaaaa",
        uid=1,
        gid=1,
        executable_sha256="f" * 64,
        cgroup="/foreign",
        namespaces=((1, 2), (3, 4), (5, 7)),
    )
    with m.PrivateSystemdManager(s.plan, s.policy) as manager:
        s.state["peer"] = replace(s.original, **{field: changes[field]})
        with pytest.raises(m.PrivateManagerError, match="^SystemdPrivateManagerRejected$"):
            manager.reader()
    assert s.state["calls"] == [] and len(s.state["sockets"]) == 1


@pytest.mark.parametrize("creds", [(2, 0, 0), (1, 1000, 0), (1, 0, 1000)])
def test_wrong_socket_peer_denied_before_codec(installed, creds):
    s = installed
    s.state["creds"] = creds
    with pytest.raises(m.PrivateManagerError):
        m.PrivateSystemdManager(s.plan, s.policy)
    assert s.state["calls"] == [] and s.state["peerfds"] == []
    assert s.state["closed"] == ["socket"]


@pytest.mark.parametrize("kind", [socket.SOCK_SEQPACKET, socket.SOCK_DGRAM])
def test_non_stream_is_not_the_approved_private_channel(installed, kind):
    installed.state["stream"] = kind
    with pytest.raises(m.PrivateManagerError):
        m.PrivateSystemdManager(installed.plan, installed.policy)
    assert installed.state["calls"] == []


def test_revocation_during_read_discards_reply_and_closes_same_channel(installed):
    s = installed
    with m.PrivateSystemdManager(s.plan, s.policy) as manager:
        reader = manager.reader()
        s.state["hooks"][0] = lambda: s.state.update(peer=replace(s.original, start_ticks=101))
        with pytest.raises(m.PrivateManagerError):
            reader._path(s.plan.service)
        assert len(s.state["calls"]) == 1 and manager.paths == {}
        with pytest.raises(m.PrivateManagerError):
            reader._path(s.plan.service)
        assert len(s.state["calls"]) == 1


@pytest.mark.parametrize(
    "edit",
    [
        "destination",
        "method",
        "unit",
        "prefix",
        "path",
        "property",
        "interface",
        "timer-service",
        "extra",
        "tuple",
    ],
)
def test_closed_surface_never_sends_foreign_or_mutating_queries(installed, edit):
    s = installed
    with m.PrivateSystemdManager(s.plan, s.policy) as manager:
        reader = manager.reader()
        path = reader._path(s.plan.service)
        timer = reader._path(s.plan.timer)
        args = [*reader.args, "get-property", m.DEST, path, m.IFACE + "Unit", "Id"]
        if edit == "destination":
            args[5] = "org.foreign"
        if edit == "method":
            args = [
                *reader.args,
                "call",
                m.DEST,
                m.BASE,
                m.IFACE + "Manager",
                "StopUnit",
                "s",
                s.plan.service,
            ]
        if edit == "unit":
            args = [
                *reader.args,
                "call",
                m.DEST,
                m.BASE,
                m.IFACE + "Manager",
                "GetUnit",
                "s",
                "foreign.service",
            ]
        if edit == "prefix":
            args[1] = "--address=unix:path=/foreign"
        if edit == "path":
            args[6] = "/org/freedesktop/systemd1/unit/foreign"
        if edit == "property":
            args[-1] = "Environment"
        if edit == "interface":
            args[-2] = "org.foreign.Unit"
        if edit == "timer-service":
            args[-3:] = [timer, m.IFACE + "Service", "MainPID"]
        if edit == "extra":
            args.append("extra")
        if edit == "tuple":
            args = tuple(args)
        count = len(s.state["calls"])
        with pytest.raises(m.PrivateManagerError):
            manager(args)
        assert len(s.state["calls"]) == count


def test_path_change_and_alias_cannot_rebase_original_plan(installed):
    s = installed
    with m.PrivateSystemdManager(s.plan, s.policy) as manager:
        reader = manager.reader()
        path = reader._path(s.plan.service)
        s.paths[s.plan.timer] = path
        with pytest.raises(m.PrivateManagerError):
            reader._path(s.plan.timer)
        assert manager.paths == {s.plan.service: path}


@pytest.mark.parametrize("component", ["channel", "peer", "bus", "policy", "owner_pid"])
def test_installation_component_or_process_substitution_is_rejected(installed, component):
    s = installed
    manager = m.PrivateSystemdManager(s.plan, s.policy)
    original = getattr(manager, component)
    try:
        setattr(manager, component, manager.owner_pid + 1 if component == "owner_pid" else object())
        with pytest.raises(m.PrivateManagerError):
            manager.reader()
    finally:
        setattr(manager, component, original)
        manager.close()
    assert s.state["calls"] == []


def test_concurrent_existing_reader_queries_are_serialized(installed):
    s = installed
    with m.PrivateSystemdManager(s.plan, s.policy) as manager:
        reader = manager.reader()
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(lambda _: reader.identity(s.plan.service), range(32)))
        assert results == ["01" * 16] * 32
        assert len(s.state["sockets"]) == 1 and len(s.state["calls"]) == 96


@pytest.mark.parametrize("condition", ["diagnostic", "boot", "namespace"])
def test_foreign_or_user_manager_installation_is_rejected_before_connect(
    installed, monkeypatch, condition
):
    s = installed
    plan, policy = s.plan, s.policy
    if condition == "diagnostic":
        plan = replace(plan, diagnostic=True)
    if condition == "boot":
        policy = replace(
            policy, original=replace(s.original, boot_id="aaaaaaaa-aaaa-4aaa-aaaa-aaaaaaaaaaaa")
        )
    if condition == "namespace":
        monkeypatch.setattr(
            m.ShimIdentity,
            "inspect_kernel",
            lambda _pid: replace(s.original, namespaces=((1, 2), (3, 4), (5, 7))),
        )
    with pytest.raises(m.PrivateManagerError):
        m.PrivateSystemdManager(plan, policy)
    assert s.state["sockets"] == [] and s.state["calls"] == []


def test_stream_peer_pidfd_unsupported_fails_closed_without_fallback(installed, monkeypatch):
    s = installed
    with m.PrivateSystemdManager(s.plan, s.policy) as first:
        channel_type = type(first.channel)
    original = channel_type.getsockopt

    def denied(self, level, option, *args):
        if option == 77:
            raise OSError("TEST peer pidfd unsupported")
        return original(self, level, option, *args)

    monkeypatch.setattr(channel_type, "getsockopt", denied)
    with pytest.raises(m.PrivateManagerError):
        m.PrivateSystemdManager(s.plan, s.policy)
    assert s.state["calls"] == [] and s.state["sockets"][-1].closed


@pytest.mark.parametrize(
    "field,value",
    [
        ("manager_sha256", "f" * 64),
        ("library", "relative"),
        ("library_sha256", "invalid"),
        ("original", None),
    ],
)
def test_explicit_policy_is_not_discovery_or_UID_alone(case, field, value):
    with pytest.raises(ValueError):
        replace(case.policy, **{field: value})


@pytest.fixture(scope="module")
def codec():
    # TEST explicitly approves this pre-existing host OS ELF for codec-only IO.
    # Its bytes are not evidence of native permission or actual PID1 ownership.
    paths = [
        Path("/usr/lib/x86_64-linux-gnu/libsystemd.so.0"),
        Path("/usr/lib/aarch64-linux-gnu/libsystemd.so.0"),
    ]
    library = next(p.resolve(strict=True) for p in paths if p.exists())
    lib = c.CDLL(str(library))
    m._configure_library(lib)
    for name, args in {
        "sd_bus_message_open_container": [c.c_void_p, c.c_char, c.c_char_p],
        "sd_bus_message_close_container": [c.c_void_p],
        "sd_bus_message_seal": [c.c_void_p, c.c_uint64, c.c_uint64],
        "sd_bus_message_rewind": [c.c_void_p, c.c_int],
        "sd_bus_process": [c.c_void_p, c.POINTER(c.c_void_p)],
        "sd_bus_wait": [c.c_void_p, c.c_uint64],
        "sd_bus_message_new_method_return": [c.c_void_p, c.POINTER(c.c_void_p)],
        "sd_bus_send": [c.c_void_p, c.c_void_p, c.c_void_p],
    }.items():
        getattr(lib, name).argtypes, getattr(lib, name).restype = args, c.c_int
    for name in [
        "sd_bus_message_get_member",
        "sd_bus_message_get_interface",
        "sd_bus_message_get_path",
    ]:
        getattr(lib, name).argtypes, getattr(lib, name).restype = [c.c_void_p], c.c_char_p
    return lib


def append(lib, message, kind, value):
    numeric = {"b": c.c_int, "i": c.c_int32, "u": c.c_uint32, "t": c.c_uint64, "y": c.c_uint8}
    pointer = c.c_char_p(value.encode()) if kind in {"s", "o"} else c.byref(numeric[kind](value))
    assert lib.sd_bus_message_append_basic(message, kind.encode(), pointer) >= 0


@contextmanager
def message(lib, signature, value):
    left, right = socket.socketpair(socket.AF_UNIX, socket.SOCK_STREAM)
    transport = m._Bus(lib, left)  # Real fd-bound client, not an unconnected sd_bus_new object.
    bus, msg = transport.bus, c.c_void_p()
    try:
        assert (
            lib.sd_bus_message_new_method_call(
                bus,
                c.byref(msg),
                m.DEST.encode(),
                m.BASE.encode(),
                (m.IFACE + "Manager").encode(),
                b"TEST",
            )
            >= 0
        )
        if signature in {"s", "o", "b", "i", "u", "t"}:
            append(lib, msg, signature, value)
        elif signature == "ay":
            assert lib.sd_bus_message_open_container(msg, b"a", b"y") >= 0
            for v in value:
                append(lib, msg, "y", v)
            assert lib.sd_bus_message_close_container(msg) >= 0
        else:
            contents = signature[2:-1]
            assert (
                lib.sd_bus_message_open_container(msg, b"a", ("(" + contents + ")").encode()) >= 0
            )
            for row in value:
                assert lib.sd_bus_message_open_container(msg, b"r", contents.encode()) >= 0
                append(lib, msg, "s", row[0])
                if signature == "a(sst)":
                    append(lib, msg, "s", row[1])
                    append(lib, msg, "t", row[2])
                else:
                    assert lib.sd_bus_message_open_container(msg, b"a", b"s") >= 0
                    for arg in row[1]:
                        append(lib, msg, "s", arg)
                    assert lib.sd_bus_message_close_container(msg) >= 0
                    for kind, v in zip("bttttuii", row[2:], strict=True):
                        append(lib, msg, kind, v)
                assert lib.sd_bus_message_close_container(msg) >= 0
            assert lib.sd_bus_message_close_container(msg) >= 0
        assert lib.sd_bus_message_seal(msg, 1, 5_000_000) >= 0
        assert lib.sd_bus_message_rewind(msg, 1) >= 0
        yield msg
    finally:
        if msg.value is not None:
            lib.sd_bus_message_unref(msg)
        transport.close()
        left.close()
        right.close()


@pytest.mark.parametrize(
    "signature,value",
    [
        ("s", "active"),
        ("o", "/org/freedesktop/systemd1/unit/root"),
        ("b", True),
        ("b", False),
        ("i", -9),
        ("u", 2**32 - 1),
        ("t", 2**64 - 1),
        ("ay", list(range(16))),
        ("a(sst)", [["OnCalendar", "2026-10-06 12:00:00 UTC", 123]]),
        (
            "a(sasbttttuii)",
            [["/usr/bin/env", ["/usr/bin/env", "-i"], False, 0, 1, 2, 3, 4, -5, -6]],
        ),
    ],
)
def test_real_OS_codec_closed_signatures_without_PID1_grant(codec, signature, value):
    decoder = object.__new__(m._Bus)
    decoder.lib = codec
    with message(codec, signature, value) as msg:
        decoded = decoder._value(msg, signature)
        expected = [value] if signature == "o" else value
        assert decoded == expected and type(decoded) is type(expected)
        assert codec.sd_bus_message_at_end(msg, 1) > 0
        assert typed(canonical(dict(type=signature, data=decoded)), signature) == expected


@pytest.mark.parametrize(
    "signature,value",
    [
        ("ay", [1] * 17),
        ("s", "x" * 4097),
        ("a(sst)", [["OnCalendar", "UTC", 1]] * 5),
        ("a(sasbttttuii)", [["/usr/bin/env", ["x"] * 33, False, 0, 0, 0, 0, 0, 0, 0]]),
    ],
)
def test_real_OS_codec_does_not_accept_unbounded_arrays_or_strings(codec, signature, value):
    decoder = object.__new__(m._Bus)
    decoder.lib = codec
    with message(codec, signature, value) as msg, pytest.raises(m.PrivateManagerError):
        decoder._value(msg, signature)


@pytest.mark.parametrize("variable", ["LD_PRELOAD", "LD_LIBRARY_PATH", "LD_AUDIT"])
def test_loader_override_rejected_before_library_or_socket_access(case, monkeypatch, variable):
    monkeypatch.setenv(variable, "/TEST-untrusted")
    with pytest.raises(m.PrivateManagerError):
        m._library(case.policy)


def test_actual_non_PID1_stream_is_not_accepted_as_original_manager():
    manager = object.__new__(m.PrivateSystemdManager)
    with _pair() as channels:
        manager.channel = channels[0]
        assert manager._credentials() == (os.getpid(), os.getuid(), os.getgid())
        assert manager._credentials() != (1, 0, 0)


@contextmanager
def _pair():
    left, right = socket.socketpair(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        yield left, right
    finally:
        left.close()
        right.close()


class ID128(c.Structure):
    _fields_ = [("bytes", c.c_uint8 * 16)]


@contextmanager
def live_codec_pair(lib, *, signature="s", value="active", variant=True, drop=False, error=None):
    """Actual peer sd-bus protocol, NOT a PID1/privileged manager fixture."""
    lib.sd_bus_set_server.argtypes, lib.sd_bus_set_server.restype = (
        [c.c_void_p, c.c_int, ID128],
        c.c_int,
    )
    lib.sd_bus_message_new_method_error.argtypes = [
        c.c_void_p,
        c.POINTER(c.c_void_p),
        c.POINTER(m._BusError),
    ]
    lib.sd_bus_message_new_method_error.restype = c.c_int
    left, right = socket.socketpair(socket.AF_UNIX, socket.SOCK_STREAM)
    server = c.c_void_p()
    assert lib.sd_bus_new(c.byref(server)) >= 0
    duplicate = os.dup(right.fileno())
    assert lib.sd_bus_set_fd(server, duplicate, duplicate) >= 0
    assert lib.sd_bus_set_server(server, 1, ID128((c.c_uint8 * 16)(*[1] * 16))) >= 0
    assert lib.sd_bus_start(server) >= 0
    finished, calls, failures = Event(), [], []

    def serve():
        try:
            while not finished.is_set():
                msg = c.c_void_p()
                processed = lib.sd_bus_process(server, c.byref(msg))
                assert processed >= 0
                if msg.value is not None:
                    try:
                        calls.append(
                            (
                                c.string_at(lib.sd_bus_message_get_path(msg)),
                                lib.sd_bus_message_get_interface(msg),
                                lib.sd_bus_message_get_member(msg),
                            )
                        )
                        if drop:
                            lib.sd_bus_close_unref(server)
                            server.value = None
                            return
                        reply = c.c_void_p()
                        if error is None:
                            assert lib.sd_bus_message_new_method_return(msg, c.byref(reply)) >= 0
                        else:
                            detail = m._BusError(
                                error.encode(), b"TEST private error not exported", 0
                            )
                            assert (
                                lib.sd_bus_message_new_method_error(
                                    msg, c.byref(reply), c.byref(detail)
                                )
                                >= 0
                            )
                        try:
                            if variant and error is None:
                                assert (
                                    lib.sd_bus_message_open_container(
                                        reply, b"v", signature.encode()
                                    )
                                    >= 0
                                )
                            if error is None and signature:
                                append(lib, reply, signature, value)
                            if variant and error is None:
                                assert lib.sd_bus_message_close_container(reply) >= 0
                            assert lib.sd_bus_send(server, reply, None) >= 0
                        finally:
                            lib.sd_bus_message_unref(reply)
                    finally:
                        lib.sd_bus_message_unref(msg)
                elif processed == 0:
                    assert lib.sd_bus_wait(server, 10_000) >= 0
        except Exception as exc:
            failures.append(type(exc).__name__)

    thread = Thread(target=serve, name="TEST-sd-bus-codec", daemon=True)
    thread.start()
    client = None
    try:
        client = m._Bus(lib, left)
        yield client, calls
    finally:
        finished.set()
        thread.join(timeout=1)
        assert not thread.is_alive() and failures == []
        if client is not None:
            client.close()
        if server.value is not None:
            lib.sd_bus_close_unref(server)
        left.close()
        right.close()


@pytest.mark.parametrize(
    "signature,value,variant",
    [
        ("s", "active", True),
        ("b", True, True),
        ("t", 2**64 - 1, True),
        ("o", "/org/freedesktop/systemd1/unit/root", False),
    ],
)
def test_real_connected_OS_codec_query_on_same_stream(codec, signature, value, variant):
    with live_codec_pair(codec, signature=signature, value=value, variant=variant) as (
        client,
        calls,
    ):
        method = "Get" if variant else "GetUnit"
        interface = "org.freedesktop.DBus.Properties" if variant else m.IFACE + "Manager"
        args = [m.IFACE + "Unit", "TEST"] if variant else ["TEST.service"]
        raw = client.call(m.BASE, interface, method, args, signature, variant=variant)
        assert typed(raw, signature) == ([value] if signature == "o" else value)
        assert calls == [(m.BASE.encode(), interface.encode(), method.encode())]


def test_real_connected_reply_loss_and_signature_substitution_fail_closed(codec):
    with live_codec_pair(codec, drop=True) as (client, calls):
        with pytest.raises(m.PrivateManagerError):
            client.call(
                m.BASE, m.IFACE + "Manager", "GetUnit", ["TEST.service"], "o", variant=False
            )
        assert len(calls) == 1
    with live_codec_pair(codec, signature="s", value="wrong") as (client, calls):
        with pytest.raises(m.PrivateManagerError):
            client.call(
                m.BASE,
                "org.freedesktop.DBus.Properties",
                "Get",
                [m.IFACE + "Unit", "TEST"],
                "t",
                variant=True,
            )
        assert len(calls) == 1


def test_actual_OS_bus_owns_duplicate_not_original_socket_fd(codec):
    codec.sd_bus_get_fd.argtypes, codec.sd_bus_get_fd.restype = [c.c_void_p], c.c_int
    with _pair() as (left, _right):
        before = os.fstat(left.fileno())
        client = m._Bus(codec, left)
        duplicate = codec.sd_bus_get_fd(client.bus)
        assert duplicate >= 0 and duplicate != left.fileno()
        assert os.fstat(duplicate).st_ino == before.st_ino
        assert not os.get_inheritable(duplicate)
        client.close()
        client.close()
        with pytest.raises(OSError):
            os.fstat(duplicate)
        assert os.fstat(left.fileno()).st_ino == before.st_ino


def test_real_approved_library_is_pinned_once_and_never_executes_commands(case, codec, monkeypatch):
    # Explicit codec-only TEST environment. Production requires a clean approved
    # installer process; removing a variable here does not attest loaded deps.
    for name in ("LD_PRELOAD", "LD_LIBRARY_PATH", "LD_AUDIT"):
        monkeypatch.delenv(name, raising=False)
    library = Path(codec._name).resolve(strict=True)
    policy = replace(
        case.policy,
        library=str(library),
        library_sha256=hashlib.sha256(library.read_bytes()).hexdigest(),
    )
    approved = m._library(policy)
    pin = m._LIBRARY
    assert pin[0] == policy.library_sha256 and pin[1] is approved
    assert not os.get_inheritable(pin[2])
    assert m._library(policy) is approved and m._LIBRARY is pin
    with pytest.raises(m.PrivateManagerError):
        m._library(replace(policy, library_sha256="f" * 64))


def test_existing_stop_helper_read_contract_remains_available_without_return_grant(installed):
    s = installed
    with m.PrivateSystemdManager(s.plan, s.policy) as manager:
        reader = manager.reader()
        helper = reader._path(s.plan.stop_service)
        assert reader._get(helper, "Service", "Result", "s") == "success"
        assert reader._get(helper, "Service", "ExecMainStatus", "i") == 0
        assert reader._get(helper, "Service", "ExecMainExitTimestamp", "t") > 0
        assert s.unit_calls == []


@pytest.mark.parametrize("revoked", [False, True])
def test_missing_original_unit_preserves_other_owned_reads_and_pins(
    installed, monkeypatch, revoked
):
    s = installed
    with m.PrivateSystemdManager(s.plan, s.policy) as manager:
        reader = manager.reader()
        path = reader._path(s.plan.service)
        original_call = manager.bus.call

        def missing(path, interface, method, arguments, signature, *, variant):
            if method == "GetUnit" and arguments == [s.plan.service]:
                if revoked:
                    s.state["peer"] = replace(s.original, start_ticks=101)
                raise m._MissingUnit()
            return original_call(path, interface, method, arguments, signature, variant=variant)

        monkeypatch.setattr(manager.bus, "call", missing)
        with pytest.raises(m.PrivateManagerError) as error:
            reader._path(s.plan.service)
        assert type(error.value) is (m.PrivateManagerError if revoked else m._MissingUnit)
        assert manager.paths == {s.plan.service: path}
        if revoked:
            assert manager.bus is None and manager.channel is None
        else:
            assert reader.identity(s.plan.timer) == "02" * 16
            assert manager.channel is s.state["sockets"][0]
            assert len(s.state["sockets"]) == 1 and s.state["closed"] == []


@pytest.mark.parametrize(
    "name,expected",
    [
        ("org.freedesktop.systemd1.NoSuchUnit", m._MissingUnit),
        ("org.freedesktop.systemd1.UnitExists", m.PrivateManagerError),
    ],
)
def test_real_connected_error_contract_is_closed_and_does_not_export_message(codec, name, expected):
    with live_codec_pair(codec, error=name) as (client, calls):
        with pytest.raises(expected) as result:
            client.call(
                m.BASE, m.IFACE + "Manager", "GetUnit", ["TEST.service"], "o", variant=False
            )
        assert (
            type(result.value) is expected and str(result.value) == "SystemdPrivateManagerRejected"
        )
        assert len(calls) == 1


def explicit_controller(s, monkeypatch):
    controller = replace(
        s.original,
        pid=os.getpid(),
        parent_pid=2,
        namespaces=((1, 99), *s.original.namespaces[1:]),
    )
    state = {"controller": controller, "thread": controller.namespaces}
    monkeypatch.setattr(m.ShimIdentity, "inspect_kernel", lambda _pid: state["controller"])
    monkeypatch.setattr(m, "thread_namespaces", lambda: state["thread"])
    return controller, state


def test_explicit_worker_and_controller_views_share_only_original_authenticated_stream(
    installed, monkeypatch
):
    s = installed
    controller, state = explicit_controller(s, monkeypatch)
    worker = replace(controller, pid=controller.pid + 1, namespaces=s.original.namespaces)
    state["thread"] = worker.namespaces
    with m.PrivateSystemdManager(s.plan, s.policy, controller=controller, worker=worker) as manager:
        reader = manager.reader()
        assert reader.identity(s.plan.service) == "01" * 16
        state["thread"] = controller.namespaces
        assert reader.identity(s.plan.timer) == "02" * 16
        assert len(s.state["sockets"]) == 1
        assert manager.worker == worker  # No discovery/replacement on either view.
        state["thread"] = ((1, 777), *controller.namespaces[1:])
        with pytest.raises(DeadlineError):
            reader.identity(s.plan.service)
        assert manager.channel is None and len(s.state["sockets"]) == 1


@pytest.mark.parametrize("bad", ["controller-omitted", "boot", "pid-ns", "user-ns"])
def test_worker_input_must_share_original_boot_pid_user_before_any_connection(
    installed, monkeypatch, bad
):
    s = installed
    controller, state = explicit_controller(s, monkeypatch)
    worker = replace(controller, pid=controller.pid + 1, namespaces=s.original.namespaces)
    if bad == "controller-omitted":
        controller = None
    elif bad == "boot":
        worker = replace(worker, boot_id="aaaaaaaa-aaaa-4aaa-aaaa-aaaaaaaaaaaa")
    else:
        ns = list(worker.namespaces)
        ns[1 if bad == "pid-ns" else 2] = (1, 888)
        worker = replace(worker, namespaces=tuple(ns))
    state["thread"] = worker.namespaces
    with pytest.raises(m.PrivateManagerError):
        m.PrivateSystemdManager(s.plan, s.policy, controller=controller, worker=worker)
    assert s.state["sockets"] == []


@pytest.mark.parametrize("missing", [False, True])
def test_switch_even_between_approved_views_across_OS_response_loses_original_bus(
    installed, monkeypatch, missing
):
    s = installed
    controller, state = explicit_controller(s, monkeypatch)
    worker = replace(controller, pid=controller.pid + 1, namespaces=s.original.namespaces)
    state["thread"] = worker.namespaces
    with m.PrivateSystemdManager(s.plan, s.policy, controller=controller, worker=worker) as manager:
        reader = manager.reader()
        if missing:

            def response(*_args, **_kwargs):
                state["thread"] = controller.namespaces
                raise m._MissingUnit()

            monkeypatch.setattr(manager.bus, "call", response)
        else:
            s.state["hooks"][0] = lambda: state.update(thread=controller.namespaces)
        with pytest.raises(m.PrivateManagerError) as result:
            manager(
                reader.args
                + ["call", m.DEST, m.BASE, m.IFACE + "Manager", "GetUnit", "s", s.plan.service]
            )
        assert type(result.value) is m.PrivateManagerError
        assert manager.channel is None and len(s.state["sockets"]) == 1


def test_worker_input_replacement_loses_pinned_manager_before_OS_io(installed, monkeypatch):
    s = installed
    controller, state = explicit_controller(s, monkeypatch)
    worker = replace(controller, pid=controller.pid + 1, namespaces=s.original.namespaces)
    state["thread"] = worker.namespaces
    with m.PrivateSystemdManager(s.plan, s.policy, controller=controller, worker=worker) as manager:
        reader = manager.reader()
        manager.worker = replace(worker, start_ticks=worker.start_ticks + 1)
        with pytest.raises(m.PrivateManagerError):
            manager(
                reader.args
                + ["call", m.DEST, m.BASE, m.IFACE + "Manager", "GetUnit", "s", s.plan.service]
            )
        assert not s.state["calls"] and manager.channel is None


def test_explicit_original_controller_mount_view_need_not_equal_PID1(installed, monkeypatch):
    s = installed
    controller, state = explicit_controller(s, monkeypatch)
    assert controller.namespaces[0] != s.original.namespaces[0]
    with m.PrivateSystemdManager(s.plan, s.policy, controller=controller) as manager:
        reader = manager.reader()
        assert reader.identity(s.plan.service) == "01" * 16
        assert len(s.state["sockets"]) == 1
        state["thread"] = s.original.namespaces  # Even PID1's view is NOT the approved view.
        with pytest.raises(DeadlineError):
            reader.identity(s.plan.service)
        assert manager.channel is None  # No reconnect or mount adoption.


@pytest.mark.parametrize("loss", ["pid", "uid", "boot", "pid-ns", "user-ns", "mnt", "thread"])
def test_original_controller_scope_mismatch_is_denied_before_socket(installed, monkeypatch, loss):
    s = installed
    controller, state = explicit_controller(s, monkeypatch)
    if loss == "pid":
        controller = replace(controller, pid=controller.pid + 1)
    elif loss == "uid":
        controller = replace(controller, uid=1000)
    elif loss == "boot":
        controller = replace(controller, boot_id="aaaaaaaa-aaaa-4aaa-aaaa-aaaaaaaaaaaa")
    elif loss in {"pid-ns", "user-ns"}:
        values = list(controller.namespaces)
        values[1 if loss == "pid-ns" else 2] = (1, 777)
        controller = replace(controller, namespaces=tuple(values))
        state["controller"] = controller
    elif loss == "mnt":
        state["controller"] = replace(controller, namespaces=((1, 888), *controller.namespaces[1:]))
    else:
        state["thread"] = s.original.namespaces
    with pytest.raises(m.PrivateManagerError):
        m.PrivateSystemdManager(s.plan, s.policy, controller=controller)
    assert not s.state["sockets"]


@pytest.mark.parametrize("loss", ["controller", "thread-before", "thread-after", "policy-pin"])
def test_original_controller_is_checked_before_and_after_OS_IO(installed, monkeypatch, loss):
    s = installed
    controller, state = explicit_controller(s, monkeypatch)
    with m.PrivateSystemdManager(s.plan, s.policy, controller=controller) as manager:
        reader = manager.reader()
        if loss == "controller":
            state["controller"] = replace(controller, start_ticks=controller.start_ticks + 1)
        elif loss == "thread-before":
            state["thread"] = s.original.namespaces
        elif loss == "thread-after":
            s.state["hooks"][0] = lambda: state.update(thread=s.original.namespaces)
        else:
            manager.controller = replace(controller, namespaces=s.original.namespaces)
        with pytest.raises(m.PrivateManagerError):
            manager(
                reader.args
                + ["call", m.DEST, m.BASE, m.IFACE + "Manager", "GetUnit", "s", s.plan.service]
            )
        assert len(s.state["calls"]) == (1 if loss == "thread-after" else 0)
        assert manager.channel is None


@pytest.mark.parametrize("method", ["reader", "_boot", "call", "enter", "close"])
def test_fork_cannot_wait_on_parent_thread_lock_or_use_parent_manager(installed, method):
    s = installed
    manager = m.PrivateSystemdManager(s.plan, s.policy)
    held, released = Event(), Event()

    def hold():
        with manager.lock:
            held.set()
            assert released.wait(5)

    thread = Thread(target=hold)
    thread.start()
    assert held.wait(2)
    readfd, writefd = os.pipe()
    pid = os.fork()
    if pid == 0:
        os.close(readfd)
        try:
            invoke = {
                "reader": manager.reader,
                "_boot": manager._boot,
                "call": lambda: manager([]),
                "enter": manager.__enter__,
                "close": manager.close,
            }[method]
            try:
                invoke()
            except m.PrivateManagerError:
                os.write(writefd, b"rejected")
            else:
                os.write(writefd, b"UNEXPECTED")
        finally:
            os._exit(0)
    os.close(writefd)
    try:
        ready, _, _ = select.select([readfd], [], [], 2)
        if not ready:
            os.kill(pid, signal.SIGKILL)
        assert ready and os.read(readfd, 64) == b"rejected"
    finally:
        os.waitpid(pid, 0)
        os.close(readfd)
        released.set()
        thread.join(2)
        manager.close()
