"""Fixed original target trace objects in EXISTING private bpffs custody.

No mount, new observer/source/key/journal, object discovery, attach, map update,
unlink, current authority or accounting. The trusted installer must retain the
declaration/intent in its existing signed S1 BEFORE pin, and the full receipt
BEFORE recovery. This low-level port is not yet an official startup option.
"""

import ctypes as c
import os
import struct
import threading
from dataclasses import asdict
from pathlib import Path

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import sha, shape, uuid

from gpu_platform_agent.cgroup_device_link import BpfCgroupDeviceLink
from gpu_platform_agent.cgroup_device_link_pin import LinkFilePin, OriginalLinkPinPort
from gpu_platform_agent.runtime_target_driver_trace import TargetTrace
from gpu_platform_agent.runtime_uvm_release_trace import TargetUVMReleaseTrace
from gpu_platform_agent.scoped_runc import DirectoryPin
from gpu_platform_agent.strict_json import decode_json

PROFILE = "runtime-original-target-trace-pins/v1"
FALSE = dict(
    allocation_authority_verified=False,
    physical_release_verified=False,
    settlement_authorized=False,
    execution_enabled=False,
)


def check(value):
    if not value:
        raise ValueError("OriginalTargetTracePinsRejected")


def _roles(release):
    kinds = ["destroy-return", "destroy-entry"]
    if release:
        kinds += ["deferred-return", "deferred-entry"]
    kinds += ["create-return", "create-entry"]
    return ["map-state", "map-threads", "map-objects"] + [
        category + "-" + kind for kind in kinds for category in ("program", "link")
    ]


def _validate(declaration):
    shape(declaration, "profile boot_id namespace cgroup_id ancestor_level release objects")
    check(declaration["profile"] == PROFILE and type(declaration["release"]) is bool)
    uuid(declaration["boot_id"])
    for key in ("namespace", "cgroup_id", "ancestor_level"):
        check(type(declaration[key]) is int and 0 < declaration[key] < 2**63)
    check(declaration["ancestor_level"] <= 32)
    objects = declaration["objects"]
    expected = [
        scope + "/" + role
        for scope in ("RM", "UVM")
        for role in _roles(scope == "UVM" and declaration["release"])
    ]
    check(
        type(objects) is list
        and all(type(row) is dict for row in objects)
        and [row.get("role") for row in objects] == expected
    )
    ids = {"map": set(), "program": set(), "link": set()}
    for row in objects:
        shape(row, "role object")
        info = row["object"]
        category = row["role"].split("/")[1].split("-")[0]
        shape(
            info,
            {
                "map": "kind id type key_size value_size max_entries flags",
                "program": "kind id type tag uid map_ids recursion_missed",
                "link": "kind id type program_id probe_type name cookie probe_missed",
            }[category],
        )
        check(info["kind"] == category and type(info["id"]) is int and 0 < info["id"] < 2**32)
        check(info["id"] not in ids[category])
        ids[category].add(info["id"])
        check(type(info["type"]) is int)
        if category == "map":
            check(info["type"] in {1, 2} and info["flags"] == 0)
            check(
                all(
                    type(info[k]) is int and 0 < info[k] <= 1024
                    for k in ("key_size", "value_size", "max_entries")
                )
            )
        elif category == "program":
            check(
                info["type"] == 2 and info["uid"] == os.getuid() and info["recursion_missed"] == 0
            )
            check(
                type(info["tag"]) is str
                and len(info["tag"]) == 16
                and all(x in "0123456789abcdef" for x in info["tag"])
            )
            check(
                type(info["map_ids"]) is list
                and 1 <= len(info["map_ids"]) <= 3
                and info["map_ids"] == sorted(set(info["map_ids"]))
            )
        else:
            check(info["type"] == 7 and info["probe_missed"] == 0 and info["probe_type"] in {3, 4})
            check(type(info["cookie"]) is int and 1 <= info["cookie"] <= 6)
            check(
                info["name"]
                in {
                    "os_alloc_mem",
                    "os_free_mem",
                    "uvm_va_space_create",
                    "uvm_va_space_destroy",
                    "uvm_release_deferred",
                }
            )
    for scope in ("RM", "UVM"):
        rows = {
            r["role"].split("/", 1)[1]: r["object"]
            for r in objects
            if r["role"].startswith(scope + "/")
        }
        maps = {rows[k]["id"] for k in ("map-state", "map-threads", "map-objects")}
        extended = scope == "UVM" and declaration["release"]
        for role, expected in {
            "map-state": (2, 4, 88 if extended else 64, 1),
            "map-threads": (1, 16 if extended else 8, 16, 64),
            "map-objects": (1, 8, 40 if extended else 8, 1024),
        }.items():
            info = rows[role]
            check(
                tuple(info[k] for k in ("type", "key_size", "value_size", "max_entries"))
                == expected
            )
            check(type(info["flags"]) is int and info["flags"] == 0)
        for role, info in rows.items():
            if role.startswith("program-"):
                check(all(type(x) is int and 0 < x < 2**32 for x in info["map_ids"]))
                check(
                    {rows["map-state"]["id"], rows["map-threads"]["id"]}
                    <= set(info["map_ids"])
                    <= maps
                )
                check(type(info["uid"]) is int and type(info["recursion_missed"]) is int)
            if role.startswith("link-"):
                check(info["program_id"] == rows[role.replace("link-", "program-", 1)]["id"])
                check(type(info["program_id"]) is int and type(info["probe_missed"]) is int)
                operation, phase = role.removeprefix("link-").split("-")
                name = (
                    {"create": "os_alloc_mem", "destroy": "os_free_mem"}
                    if scope == "RM"
                    else {
                        "create": "uvm_va_space_create",
                        "destroy": "uvm_va_space_destroy",
                        "deferred": "uvm_release_deferred",
                    }
                )[operation]
                check(
                    info["name"] == name and info["probe_type"] == (4 if phase == "return" else 3)
                )
    return declaration


class OriginalTargetTracePins:
    """Same original objects only. No positive default or caller-selected FDs."""

    def __init__(self, link_port, directory, directory_pin, token, boot_id):
        check(type(link_port) is BpfCgroupDeviceLink and type(directory_pin) is DirectoryPin)
        sha(token)
        uuid(boot_id)
        self.link_port, self.directory, self.directory_pin = link_port, directory, directory_pin
        self.token, self.boot_id, self.pid = token, boot_id, os.getpid()
        self.namespace = os.stat("/proc/thread-self/ns/cgroup").st_ino
        self.lock, self.attempted = threading.RLock(), False
        self.pin = (
            link_port,
            directory,
            directory_pin,
            token,
            boot_id,
            self.pid,
            self.namespace,
            self.lock,
        )
        self._local()

    def _local(self):
        check(
            os.getpid() == self.pid
            and self.pin
            == (
                self.link_port,
                self.directory,
                self.directory_pin,
                self.token,
                self.boot_id,
                self.pid,
                self.namespace,
                self.lock,
            )
        )
        check(self.link_port.kernel is self.link_port.kernel_pin)
        check(Path("/proc/sys/kernel/random/boot_id").read_text().strip() == self.boot_id)
        check(os.stat("/proc/thread-self/ns/cgroup").st_ino == self.namespace)

    def _port(self, role):
        self._local()
        return OriginalLinkPinPort(
            self.link_port,
            self.directory,
            self.directory_pin,
            digest(dict(token=self.token, role=role)),
        )

    def _info(self, fd, category):
        self._local()
        data = c.create_string_buffer(
            216 if category == "program" else 80 if category == "map" else 64
        )
        names = c.create_string_buffer(64)
        maps = (c.c_uint32 * 3)()
        if category == "program":
            struct.pack_into("=IQ", data, 52, 3, c.addressof(maps))
        if category == "link":
            struct.pack_into("=QI", data, 24, c.addressof(names), 64)
        raw = struct.pack("=IIQ", fd, len(data), c.addressof(data))
        attr = c.create_string_buffer(raw, len(raw))
        kernel = self.link_port.kernel
        result = kernel.libc.syscall(
            c.c_long(kernel.number), c.c_int(15), c.byref(attr), c.c_uint(len(raw))
        )
        check(result == 0 and struct.unpack_from("=I", attr.raw, 4)[0] >= len(data))
        raw = data.raw
        kind, identity = struct.unpack_from("=II", raw)
        base = dict(kind=category, id=identity, type=kind)
        if category == "map":
            return base | dict(
                zip(
                    ("key_size", "value_size", "max_entries", "flags"),
                    struct.unpack_from("=4I", raw, 8),
                    strict=True,
                )
            )
        if category == "program":
            count = struct.unpack_from("=I", raw, 52)[0]
            check(1 <= count <= 3)
            return base | dict(
                tag=raw[8:16].hex(),
                uid=struct.unpack_from("=I", raw, 48)[0],
                map_ids=sorted(maps[:count]),
                recursion_missed=struct.unpack_from("=Q", raw, 208)[0],
            )
        check(
            struct.unpack_from("=I", raw, 36)[0] == 0
        )  # Fixed named symbol, never address/offset.
        return base | dict(
            program_id=struct.unpack_from("=I", raw, 8)[0],
            probe_type=struct.unpack_from("=I", raw, 16)[0],
            name=names.value.decode("ascii"),
            cookie=struct.unpack_from("=Q", raw, 56)[0],
            probe_missed=struct.unpack_from("=Q", raw, 48)[0],
        )

    def _read_state(self, fd, size):
        self._local()
        check(type(fd) is int and fd >= 0 and type(size) is int and size in {64, 88})
        key, value = c.c_uint32(0), c.create_string_buffer(size)
        raw = struct.pack("=IIQQQ", fd, 0, c.addressof(key), c.addressof(value), 0)
        attr = c.create_string_buffer(raw, len(raw))
        kernel = self.link_port.kernel
        check(
            kernel.libc.syscall(
                c.c_long(kernel.number), c.c_int(1), c.byref(attr), c.c_uint(len(raw))
            )
            == 0
        )
        counts = struct.unpack("=" + "Q" * (size // 8), value.raw)
        result = dict(
            zip(
                (
                    "created_entries",
                    "created_returns",
                    "destroy_entries",
                    "destroy_returns",
                    "errors",
                ),
                counts[2:7],
                strict=True,
            )
        )
        if size == 88:
            result.update(
                zip(
                    ("deferred_entries", "deferred_returns", "retired_objects"),
                    counts[8:11],
                    strict=True,
                )
            )
        # Pointers/selected addresses/TGID in other slots NEVER escape.
        check(all(0 <= x <= 1024 for x in result.values()))
        return result

    def _original(self, traces):
        check(type(traces) is tuple and len(traces) == 2)
        rm, uvm = traces
        check(type(rm) is TargetTrace and rm.rm is True)
        check((type(uvm) is TargetTrace and uvm.rm is False) or type(uvm) is TargetUVMReleaseTrace)
        check((rm.group_id, rm.level) == (uvm.group_id, uvm.level))
        rows, fds = [], {}
        for scope, trace in zip(("RM", "UVM"), traces, strict=True):
            trace._fresh()
            check(trace.coverage() == trace.baseline_coverage)
            values = [
                ("map-" + name, getattr(trace, field))
                for name, field in (
                    ("state", "map_fd"),
                    ("threads", "threads_fd"),
                    ("objects", "objects_fd"),
                )
            ]
            for program, link, kind, _cookie in trace.links:
                values += [("program-" + kind, program), ("link-" + kind, link)]
            for role, fd in values:
                check(type(fd) is int and fd in trace.fds)
                role = scope + "/" + role
                check(fd not in fds.values())
                fds[role] = fd
                rows.append(
                    dict(role=role, object=self._info(fd, role.split("/")[1].split("-")[0]))
                )
            trace._fresh()
        value = dict(
            profile=PROFILE,
            boot_id=self.boot_id,
            namespace=self.namespace,
            cgroup_id=rm.group_id,
            ancestor_level=rm.level,
            release=type(uvm) is TargetUVMReleaseTrace,
            objects=rows,
        )
        return _validate(value), fds

    def describe(self, traces):
        self._local()
        return self._original(traces)[0]  # Persist this in ORIGINAL S1 before pin().

    def pin_objects(self, traces, declaration, *, before_effect):
        self._local()
        check(callable(before_effect))
        check(type(declaration) is dict and len(canonical(declaration)) <= 32768)
        declaration = decode_json(canonical(declaration), "original trace pin intent")
        _validate(declaration)
        with self.lock:
            check(not self.attempted)
            self.attempted = True  # Never reset after permission/effect/receipt uncertainty.
            expected, fds = self._original(traces)
            check(declaration == expected)
            ports = {role: self._port(role) for role in fds}
            # A fresh instance cannot skip partial/old pins to finish a new set.
            for port in ports.values():
                with port._directory() as directory:
                    try:
                        os.stat(port.leaf, dir_fd=directory, follow_symlinks=False)
                    except FileNotFoundError:
                        continue
                    check(False)

            def current():
                self._local()
                before_effect()
                check(self._original(traces)[0] == declaration)

            current()
            pins = []
            for role, fd in fds.items():
                pin = ports[role]._pin_fd(fd, before_effect=current)
                pins.append(dict(role=role, file=asdict(pin)))
                current()
            receipt = dict(
                profile=PROFILE,
                directory=self.directory,
                directory_pin=asdict(self.directory_pin),
                token=self.token,
                declaration=declaration,
                declaration_sha256=digest(declaration),
                pins=pins,
                **FALSE,
            )
            check(len(canonical(receipt)) <= 32768)
            with self.restore(receipt, before_read=current):
                pass
            current()
            return (
                receipt  # Caller commits the COMPLETE receipt in ORIGINAL S1 before grant/recovery.
            )

    def restore(self, receipt, *, before_read):
        self._local()
        check(callable(before_read))
        check(type(receipt) is dict and len(canonical(receipt)) <= 32768)
        receipt = decode_json(canonical(receipt), "retained original trace pins")
        shape(
            receipt,
            "profile directory directory_pin token declaration declaration_sha256 pins "
            + " ".join(FALSE),
        )
        check(receipt["profile"] == PROFILE and all(receipt[k] is False for k in FALSE))
        check(
            (receipt["directory"], receipt["directory_pin"], receipt["token"])
            == (self.directory, asdict(self.directory_pin), self.token)
        )
        declaration = _validate(receipt["declaration"])
        check(declaration["boot_id"] == self.boot_id and declaration["namespace"] == self.namespace)
        check(
            receipt["declaration_sha256"] == digest(declaration)
            and len(canonical(receipt)) <= 32768
        )
        check(
            type(receipt["pins"]) is list
            and all(type(row) is dict for row in receipt["pins"])
            and [r.get("role") for r in receipt["pins"]]
            == [r["role"] for r in declaration["objects"]]
        )
        return RetainedTargetTracePins(self, receipt, before_read)


class RetainedTargetTracePins:
    """Own reopened FDs only. Never close/unpin originals or write map state."""

    def __init__(self, owner, receipt, before_read):
        self.owner, self.receipt, self.before_read = owner, receipt, before_read
        self.pid, self.closed, self._fds, self._ports = os.getpid(), False, {}, {}
        self._identities, self.cleanup_failed = {}, False
        self.lock = threading.RLock()
        self.local_pin = owner, before_read, self.pid, self.lock
        self.policy = canonical(receipt)
        try:
            for row in receipt["pins"]:
                shape(row, "role file")
                port = owner._port(row["role"])
                pin = LinkFilePin(**row["file"])
                self._ports[row["role"]] = (port, pin)
                with port._directory() as directory, port._file(directory, pin) as (path_fd, _):
                    self._guard()
                    port._same(directory, pin)
                    fd = port._object(
                        7,
                        f"/proc/self/fd/{path_fd}",
                        read_only=row["role"].split("/")[1].startswith("map-"),
                    )
                    self._fds[row["role"]] = fd
                    info = os.fstat(fd)
                    self._identities[fd] = (info.st_dev, info.st_ino, info.st_mode)
                    self._guard()
                    port._same(directory, pin)
            self.current()
        except BaseException:
            self.close()
            raise

    def _guard(self):
        check(
            self.pid == os.getpid() and not self.closed and canonical(self.receipt) == self.policy
        )
        self.owner._local()
        check(self.local_pin == (self.owner, self.before_read, self.pid, self.lock))
        self.before_read()
        self.owner._local()
        check(
            canonical(self.receipt) == self.policy
            and self.local_pin == (self.owner, self.before_read, self.pid, self.lock)
        )

    def current(self):
        check(self.pid == os.getpid())
        with self.lock:
            self._guard()
            for row in self.receipt["declaration"]["objects"]:
                role = row["role"]
                port, pin = self._ports[role]
                self._guard()
                port.current(pin)
                check(
                    self.owner._info(self._fds[role], role.split("/")[1].split("-")[0])
                    == row["object"]
                )
                self._guard()
                port.current(pin)

    def close(self):
        check(self.pid == os.getpid())
        with self.lock:
            if not self.closed:
                self.closed = True
                for fd in reversed(list(self._fds.values())):
                    try:
                        info = os.fstat(fd)
                        check((info.st_dev, info.st_ino, info.st_mode) == self._identities[fd])
                        os.close(fd)
                    except Exception:
                        self.cleanup_failed = True
            check(not self.cleanup_failed)

    def sample(self):
        check(self.pid == os.getpid())
        with self.lock:
            self.current()
            counts = {}
            for scope in ("RM", "UVM"):
                self.current()
                size = 88 if scope == "UVM" and self.receipt["declaration"]["release"] else 64
                counts[scope] = self.owner._read_state(self._fds[scope + "/map-state"], size)
                self.current()
            return dict(
                profile=PROFILE,
                declaration_sha256=self.receipt["declaration_sha256"],
                counts=counts,
                **FALSE,
            )

    def __enter__(self):
        try:
            self.current()
            return self
        except BaseException:
            self.close()
            raise

    def __exit__(self, *_):
        self.close()
