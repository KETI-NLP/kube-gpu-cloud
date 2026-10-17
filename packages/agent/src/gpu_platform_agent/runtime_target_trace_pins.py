"""Fixed original target trace objects in EXISTING private bpffs custody.

No mount, new observer/source/key/journal, object discovery, attach, map update,
unlink, current authority or accounting. The trusted installer must retain the
declaration/intent in its existing signed S1 BEFORE pin, and the full receipt
BEFORE recovery. This low-level port is not yet an official startup option.
"""

import ctypes as c
import errno
import os
import struct
import threading
from dataclasses import asdict
from pathlib import Path

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import sha, shape, uuid
from gpu_platform_evidence.runtime_target_trace_pins import (
    EXPORTED_SCOPES,
    IMPORTED_SCOPES,
    RESOURCE_SCOPES,
    byte_limit,
)

from gpu_platform_agent.cgroup_device_link import BpfCgroupDeviceLink
from gpu_platform_agent.cgroup_device_link_pin import LinkFilePin, OriginalLinkPinPort
from gpu_platform_agent.runtime_target_driver_trace import TargetTrace
from gpu_platform_agent.runtime_uvm_release_trace import TargetUVMReleaseTrace
from gpu_platform_agent.scoped_runc import DirectoryPin
from gpu_platform_agent.strict_json import decode_json

PROFILE = "runtime-original-target-trace-pins/v1"
GENERATIONS = "runtime-original-target-trace-pins/v2"
RESOURCES = "runtime-original-target-trace-pins/v3"
IMPORTED = "runtime-original-target-trace-pins/v4"
EXPORTED = "runtime-original-target-trace-pins/v5"
FALSE = dict(
    allocation_authority_verified=False,
    physical_release_verified=False,
    settlement_authorized=False,
    execution_enabled=False,
)


def check(value):
    if not value:
        raise ValueError("OriginalTargetTracePinsRejected")


def _validate(declaration):
    from gpu_platform_evidence.runtime_target_trace_pins import _validate as validate

    validate(declaration)
    check(
        all(
            r["object"]["uid"] == os.getuid()
            for r in declaration["objects"]
            if r["object"]["kind"] == "program"
        )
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

    def _info(self, fd, category, *, max_maps=3):
        self._local()
        check(type(max_maps) is int and max_maps in {3, 7, 8})
        data = c.create_string_buffer(
            216 if category == "program" else 80 if category == "map" else 64
        )
        names = c.create_string_buffer(64)
        maps = (c.c_uint32 * max_maps)()
        if category == "program":
            struct.pack_into("=IQ", data, 52, max_maps, c.addressof(maps))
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
            check(1 <= count <= max_maps)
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

    def _read_state(self, fd, size, *, captured=False, resource=False):
        self._local()
        check(type(captured) is type(resource) is bool)
        check(not resource or captured and size == 64)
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
        if resource:
            check(counts[0] == 0 and counts[5] <= counts[4] <= counts[1] <= counts[3] <= counts[2])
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
        if captured:
            result["captured_blocks"] = counts[1]
        # Pointers/selected addresses/TGID in other slots NEVER escape.
        check(all(0 <= x <= 1024 for x in result.values()))
        return result

    def _read_element(self, fd, key, size):
        self._local()
        check(type(fd) is int and fd >= 0 and type(key) in {c.c_uint32, c.c_uint64})
        check(type(size) is int and size in {8, 24, 72})
        value = c.create_string_buffer(size)
        raw = struct.pack("=IIQQQ", fd, 0, c.addressof(key), c.addressof(value), 0)
        data = c.create_string_buffer(raw, len(raw))
        kernel = self.link_port.kernel
        check(
            kernel.libc.syscall(
                c.c_long(kernel.number), c.c_int(1), c.byref(data), c.c_uint(len(raw))
            )
            == 0
        )
        return struct.unpack("=" + "Q" * (size // 8), value.raw)

    def _next_key(self, fd, previous):
        self._local()
        check(type(fd) is int and fd >= 0)
        check(previous is None or type(previous) is int and 0 < previous < 2**64)
        key, following = c.c_uint64(previous or 0), c.c_uint64(0)
        raw = struct.pack(
            "=IIQQQ", fd, 0, 0 if previous is None else c.addressof(key), c.addressof(following), 0
        )
        data = c.create_string_buffer(raw, len(raw))
        kernel = self.link_port.kernel
        c.set_errno(0)
        result = kernel.libc.syscall(
            c.c_long(kernel.number), c.c_int(4), c.byref(data), c.c_uint(len(raw))
        )
        if result < 0:
            check(c.get_errno() == errno.ENOENT)
            return None
        check(result == 0 and following.value != 0)
        return following.value  # private key, never serialized in recovery output

    def _original(self, traces):
        check(type(traces) is tuple and len(traces) in {2, 3, 4, 5})
        rm, uvm = traces[:2]
        check(type(rm) is TargetTrace and rm.rm is True)
        check((type(uvm) is TargetTrace and uvm.rm is False) or type(uvm) is TargetUVMReleaseTrace)
        check((rm.group_id, rm.level) == (uvm.group_id, uvm.level))
        scopes = [("RM", rm), ("UVM", uvm)]
        exported = len(traces) == 5
        resources = len(traces) >= 4
        generations = len(traces) >= 3
        if generations:
            from gpu_platform_agent.runtime_rm_retirement_trace import (
                RMRetirementTrace,
                _RetirementOS,
                _RetirementRW,
            )

            pack = traces[2]
            check(type(pack) is RMRetirementTrace and type(uvm) is TargetUVMReleaseTrace)
            check(type(pack.os_blocks) is _RetirementOS and type(pack.locks) is _RetirementRW)
            check(pack.coverage() == pack.baseline_coverage)
            for trace in (pack.os_blocks, pack.locks):
                check((trace.group_id, trace.level) == (rm.group_id, rm.level))
            scopes += [("OS", pack.os_blocks), ("RW", pack.locks)]
        if resources:
            from gpu_platform_agent.runtime_rm_imported_resource_graph import (
                RMImportedResourceGraphTrace,
            )
            from gpu_platform_agent.runtime_rm_resource_graph import (
                _DMA,
                _SGT,
                RMResourceGraphTrace,
                _Contiguous,
                _Import,
                _System,
            )

            graph = traces[3]
            imported = type(graph) is RMImportedResourceGraphTrace
            check(imported or type(graph) is RMResourceGraphTrace)
            # The generation pack retains current on its owned OS/RW traces, not itself.
            check(graph.current == pack.os_blocks.current == pack.locks.current)
            check((graph.group_id, graph.level) == (rm.group_id, rm.level))
            check(graph.coverage() == graph.baseline_coverage)
            check(
                tuple(graph.traces) == graph.trace_pins
                and len(graph.traces) == (5 if imported else 4)
            )
            check(
                tuple(type(t) for t in graph.traces)
                == (_System, _Contiguous, _DMA, _Import) + ((_SGT,) if imported else ())
            )
            check(graph.traces[2].pages == tuple(graph.traces[:2]))
            if imported:
                check(graph.traces[2].registered is graph.traces[4])
                check(graph.traces[4].imported is graph.traces[3])
            scopes += list(
                zip(IMPORTED_SCOPES if imported else RESOURCE_SCOPES, graph.traces, strict=True)
            )
        if exported:
            from gpu_platform_agent.runtime_rm_resource_graph import _Export

            export = traces[4]
            check(imported and type(export) is _Export)
            check(export.source_current == graph.current)
            check((export.group_id, export.level) == (rm.group_id, rm.level))
            scopes.append(("EXPORT", export))
        fds: dict[str, int]
        rows, fds = [], {}
        for scope, trace in scopes:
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
            if scope == "OS":
                values += [
                    ("map-counter", trace.link_pin[0]),
                    ("map-history", trace.link_pin[2]),
                    ("map-RW-threads", trace.link_pin[3]),
                    ("map-errors", trace.failure_fd),
                ]
            elif scope == "RW":
                values = [("map-state", trace.map_fd)]  # borrowed maps have ONE original role
            elif scope in EXPORTED_SCOPES:
                values += [("map-counter", trace.counter_fd), ("map-history", trace.history_fd)]
            for program, link, kind, _cookie in trace.links:
                values += [("program-" + kind, program), ("link-" + kind, link)]
            for role, fd in values:
                check(type(fd) is int and fd in trace.fds)
                role = scope + "/" + role
                check(fd not in fds.values())
                fds[role] = fd
                rows.append(dict(role=role, object=self._object_info(fd, role)))
            trace._fresh()
        value = dict(
            profile=EXPORTED
            if exported
            else IMPORTED
            if resources and imported
            else RESOURCES
            if resources
            else GENERATIONS
            if generations
            else PROFILE,
            boot_id=self.boot_id,
            namespace=self.namespace,
            cgroup_id=rm.group_id,
            ancestor_level=rm.level,
            release=type(uvm) is TargetUVMReleaseTrace,
            objects=rows,
        )
        return _validate(value), fds

    def _object_info(self, fd, role):
        category = role.split("/")[1].split("-")[0]
        if category == "program" and role.split("/")[0] in {"OS", "RW", *EXPORTED_SCOPES}:
            return self._info(fd, category, max_maps=8 if role.startswith("DMA/") else 7)
        return self._info(fd, category)

    def describe(self, traces):
        self._local()
        return self._original(traces)[0]  # Persist this in ORIGINAL S1 before pin().

    def pin_objects(self, traces, declaration, *, before_effect):
        self._local()
        check(callable(before_effect))
        check(
            type(declaration) is dict
            and len(canonical(declaration)) <= byte_limit(declaration.get("profile"))
        )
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
                profile=declaration["profile"],
                directory=self.directory,
                directory_pin=asdict(self.directory_pin),
                token=self.token,
                declaration=declaration,
                declaration_sha256=digest(declaration),
                pins=pins,
                **FALSE,
            )
            check(len(canonical(receipt)) <= byte_limit(receipt["profile"]))
            with self.restore(receipt, before_read=current):
                pass
            current()
            return (
                receipt  # Caller commits the COMPLETE receipt in ORIGINAL S1 before grant/recovery.
            )

    def restore(self, receipt, *, before_read):
        self._local()
        check(callable(before_read))
        check(
            type(receipt) is dict and len(canonical(receipt)) <= byte_limit(receipt.get("profile"))
        )
        receipt = decode_json(canonical(receipt), "retained original trace pins")
        shape(
            receipt,
            "profile directory directory_pin token declaration declaration_sha256 pins "
            + " ".join(FALSE),
        )
        check(
            type(receipt["profile"]) is str
            and receipt["profile"] in {PROFILE, GENERATIONS, RESOURCES, IMPORTED, EXPORTED}
            and all(receipt[k] is False for k in FALSE)
        )
        check(
            (receipt["directory"], receipt["directory_pin"], receipt["token"])
            == (self.directory, asdict(self.directory_pin), self.token)
        )
        declaration = _validate(receipt["declaration"])
        check(receipt["profile"] == declaration["profile"])
        check(declaration["boot_id"] == self.boot_id and declaration["namespace"] == self.namespace)
        check(
            receipt["declaration_sha256"] == digest(declaration)
            and len(canonical(receipt)) <= byte_limit(receipt["profile"])
        )
        check(
            type(receipt["pins"]) is list
            and all(type(row) is dict for row in receipt["pins"])
            and [r.get("role") for r in receipt["pins"]]
            == [r["role"] for r in declaration["objects"]]
        )
        return RetainedTargetTracePins(self, receipt, before_read)


class RetainedTargetTracePins:
    """Own candidates; explicit authorized planned retirement is NOT release."""

    def __init__(self, owner, receipt, before_read):
        self.owner, self.receipt, self.before_read = owner, receipt, before_read
        self.pid, self.closed, self._fds, self._ports = os.getpid(), False, {}, {}
        self._identities, self.cleanup_failed = {}, False
        self.retirement_attempted = False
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
            check(not self.retirement_attempted)
            self._guard()
            for row in self.receipt["declaration"]["objects"]:
                role = row["role"]
                port, pin = self._ports[role]
                self._guard()
                port.current(pin)
                check(self.owner._object_info(self._fds[role], role) == row["object"])
                self._guard()
                port.current(pin)

    @staticmethod
    def _stable(info):
        # Our rename changes ctime. Identity/type/owner/mode/link/size must not.
        return (info.st_dev, info.st_ino, info.st_uid, info.st_mode, info.st_nlink, info.st_size)

    def retire(self, *, before_remove):
        """Remove ONLY complete Known pins after an explicit planned stop.

        Caller proves original signed terminal intent/current delete permission
        and holds original S1 writer exclusion. This low-level IO never supplies
        that authority, GPU return, continuity, facts or accounting. Candidate
        FDs are closed separately; no link-detach/map-update command is issued.
        A partial/lost response is not retried or adopted from an absent path.
        """
        from gpu_platform_agent.runtime_kubelet_route import move

        check(self.pid == os.getpid() and callable(before_remove))
        with self.lock:
            self.current()  # Full original object/zero-miss set BEFORE any removal.
            check(not self.retirement_attempted)
            self.retirement_attempted = True
            removed = []
            for row in reversed(self.receipt["pins"]):
                role = row["role"]
                port, pin = self._ports[role]
                held = None
                try:
                    with port.lock, port._directory() as directory:
                        self._guard()
                        before_remove()
                        self._guard()
                        port.current(pin)
                        with port._file(directory, pin) as (fd, _):
                            held = os.dup(fd)
                            identity = self._stable(os.fstat(held))
                        # Deterministic no-replace quarantine: a raced foreign
                        # original is retained, NEVER unlinked on identity loss.
                        quarantine = "retired_" + port.leaf
                        before_remove()
                        self._guard()
                        port.current(pin)
                        move(directory, port.leaf, directory, quarantine)
                        before_remove()
                        self._guard()
                        info = os.stat(quarantine, dir_fd=directory, follow_symlinks=False)
                        check(self._stable(info) == identity == self._stable(os.fstat(held)))
                        port.directory_pin.matches(directory)
                        before_remove()
                        self._guard()
                        info = os.stat(quarantine, dir_fd=directory, follow_symlinks=False)
                        check(self._stable(info) == identity == self._stable(os.fstat(held)))
                        os.unlink(quarantine, dir_fd=directory)
                        check(os.fstat(held).st_nlink == 0)
                        before_remove()
                        self._guard()
                        for name in (port.leaf, quarantine):
                            try:
                                os.stat(name, dir_fd=directory, follow_symlinks=False)
                            except FileNotFoundError:
                                continue
                            check(False)
                        removed.append(role)
                finally:
                    if held is not None:
                        os.close(held)
            before_remove()
            self._guard()
            return dict(
                profile="runtime-original-target-trace-retirement/v1",
                receipt_sha256=digest(self.receipt),
                removed_roles=removed,
                planned_observation_stop=True,
                continuity_verified=False,
                accounting_eligible=False,
                all_target_GPU_resources_proven=False,
                **FALSE,
            )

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

    def _generation_snapshot(self):
        from gpu_platform_agent.runtime_rm_retained_history import snapshot, verify

        check(self.receipt["profile"] in {GENERATIONS, RESOURCES, IMPORTED, EXPORTED})
        self.current()
        objects = {r["role"]: r["object"] for r in self.receipt["declaration"]["objects"]}

        def guarded(role, action):
            self._guard()
            port, pin = self._ports[role]
            port.current(pin)
            check(self.owner._object_info(self._fds[role], role) == objects[role])
            value = action()
            self._guard()
            port.current(pin)
            return value

        roles = ("OS/map-counter", "OS/map-objects", "OS/map-history", "OS/map-RW-threads")
        link = tuple(self._fds[role] for role in roles)
        byfd = dict(zip(link, roles, strict=True))

        def read(fd, key, size):
            check(fd in byfd and byfd[fd] != "OS/map-RW-threads")
            return guarded(byfd[fd], lambda: self.owner._read_element(fd, key, size))

        def os_state():
            return guarded(
                "OS/map-state",
                lambda: self.owner._read_state(self._fds["OS/map-state"], 64, captured=True),
            )

        def rw_state():
            return guarded(
                "RW/map-state",
                lambda: self.owner._read_state(self._fds["RW/map-state"], 64, captured=True),
            )

        def next_key(previous):
            return guarded("OS/map-objects", lambda: self.owner._next_key(link[1], previous))

        before = os_state()
        history = verify(os_state, rw_state, read, next_key, link)
        check(before == os_state())
        self.current()
        return snapshot(before, history)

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
                profile=self.receipt["profile"],
                declaration_sha256=self.receipt["declaration_sha256"],
                counts=counts,
                **(
                    {"RM_generations": self._generation_snapshot()}
                    if self.receipt["profile"] in {GENERATIONS, RESOURCES, IMPORTED, EXPORTED}
                    else {}
                ),
                **(
                    self._resource_snapshot()
                    if self.receipt["profile"] == EXPORTED
                    else {"RM_resources": self._resource_snapshot()}
                    if self.receipt["profile"] in {RESOURCES, IMPORTED}
                    else {}
                ),
                **FALSE,
            )

    def _resource_snapshot(self):
        """Read only signed ORIGINAL pins, with current checks per kernel I/O.

        No attachment, late pointer join, history mutation or owner re-creation.
        A full second private snapshot catches changes across all original scopes.
        """
        from gpu_platform_agent.runtime_rm_resource_history import verify

        exported = self.receipt["profile"] == EXPORTED
        imported = self.receipt["profile"] in {IMPORTED, EXPORTED}
        if imported:
            from gpu_platform_agent.runtime_rm_imported_resource_graph import assemble
        else:
            from gpu_platform_agent.runtime_rm_resource_report import assemble

        check(self.receipt["profile"] in {RESOURCES, IMPORTED, EXPORTED})
        self.current()
        objects = {r["role"]: r["object"] for r in self.receipt["declaration"]["objects"]}

        def guarded(role, action):
            self._guard()
            port, pin = self._ports[role]
            port.current(pin)
            check(self.owner._object_info(self._fds[role], role) == objects[role])
            value = action()
            self._guard()
            port.current(pin)
            check(self.owner._object_info(self._fds[role], role) == objects[role])
            self._guard()
            return value

        def snapshot(scope):
            roles = tuple(scope + "/map-" + name for name in ("counter", "objects", "history"))
            pin = tuple(self._fds[role] for role in roles)
            byfd = dict(zip(pin, roles, strict=True))

            def state():
                role = scope + "/map-state"
                return guarded(
                    role,
                    lambda: self.owner._read_state(
                        self._fds[role], 64, captured=True, resource=True
                    ),
                ) | dict(
                    physical_release_verified=False,
                    accounting_or_execution_authority=False,
                    pending_blocks=0,
                )

            def sample():
                value = state()
                value["pending_blocks"] = value["captured_blocks"] - value["destroy_returns"]
                return value

            return verify(
                sample,
                lambda fd, key, size: guarded(
                    byfd[fd], lambda: self.owner._read_element(fd, key, size)
                ),
                lambda previous: guarded(roles[1], lambda: self.owner._next_key(pin[1], previous)),
                pin,
                "rm_dma"
                if scope == "DMA"
                else "rm_dmabuf_import"
                if scope == "IMPORT"
                else "rm_imported_sgt"
                if scope == "SGT"
                else "rm_exported_private"
                if scope == "EXPORT"
                else "rm_system_pages",
                imported_dma=imported and scope == "DMA",
            )

        scopes = EXPORTED_SCOPES if exported else IMPORTED_SCOPES if imported else RESOURCE_SCOPES
        before = [snapshot(scope) for scope in scopes]
        if exported:
            from gpu_platform_agent.runtime_rm_export_private import report

            result = dict(RM_resources=assemble(before[:5]), RM_exports=report(before[5]))
        else:
            result = assemble(before)
        check(before == [snapshot(scope) for scope in scopes])
        self.current()
        return result

    def __enter__(self):
        try:
            self.current()
            return self
        except BaseException:
            self.close()
            raise

    def __exit__(self, *_):
        self.close()
