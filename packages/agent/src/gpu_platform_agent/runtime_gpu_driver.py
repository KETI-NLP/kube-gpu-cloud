"""Original creator's explicit NVML ALL or RM USER-client profile.

Only init/shutdown and fixed read APIs. Never combine partial compute/graphics
lists, adopt a replacement library/creator, reset a GPU or emit caller facts.
No automatic fallback or global kernel-idle claim. Closing this metadata handle
does not release a GPU claim or physical resource.
"""

import ctypes
import hashlib
import json
import os
import re
import stat
from dataclasses import asdict

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import runtime_gpu_driver as contract
from gpu_platform_evidence import runtime_rm_driver as rm_contract

from gpu_platform_agent import runtime_rm_client_probe as rm_probe
from gpu_platform_agent.gpu_device_spec import DeviceNode, GPUMap
from gpu_platform_agent.runtime_creator_lease import OriginalDaemonCreator
from gpu_platform_agent.runtime_gpu_host_admission import OriginalGPUHostAdmission
from gpu_platform_agent.runtime_gpu_infrastructure import OriginalGPUInfrastructure
from gpu_platform_agent.runtime_gpu_mappings import observer_idle
from gpu_platform_agent.scoped_runc import file_identity, opened
from gpu_platform_agent.systemd_private_manager import thread_namespaces

U = ctypes.c_uint
H = ctypes.c_void_p
P = ctypes.POINTER


class _Process(ctypes.Structure):
    _fields_ = [
        ("pid", U),
        ("used", ctypes.c_ulonglong),
        ("gi", U),
        ("ci", U),
        ("protected", ctypes.c_ulonglong),
    ]


class _Detail(ctypes.Structure):
    _fields_ = [("version", U), ("mode", U), ("count", U), ("processes", P(_Process))]


class GPUDriverError(ValueError):
    def __init__(self):
        super().__init__("OriginalGPUDriverInventoryRejected")


def check(value):
    if not value:
        raise GPUDriverError()


def _library_sha256(fd):
    before = os.fstat(fd)
    check(stat.S_ISREG(before.st_mode) and before.st_uid == 0)
    check(before.st_nlink == 1 and not before.st_mode & 0o6022)
    check(0 < before.st_size <= 128 * 1024**2)
    # Shared libraries need not be executable or private mode 0600. Complete
    # root-owned non-writable ELF hashing, bounded to two 64KiB chunks.
    total, prefix, hashed = 0, b"", hashlib.sha256()
    while total <= before.st_size:
        part = os.read(fd, min(65536, before.st_size + 1 - total))
        if not part:
            break
        if total == 0:
            prefix = part[:4]
        total += len(part)
        hashed.update(part)
    check(total == before.st_size and prefix == b"\x7fELF")
    check(file_identity(os.fstat(fd)) == file_identity(before))
    return hashed.hexdigest()


def _probe_sha256(fd):
    before = os.fstat(fd)
    check(stat.S_ISREG(before.st_mode) and before.st_uid == 0)
    check(before.st_nlink == 1 and not before.st_mode & 0o6022)
    check(0 < before.st_size <= 65536)
    raw = os.read(fd, before.st_size + 1)
    check(len(raw) == before.st_size)
    check(file_identity(os.fstat(fd)) == file_identity(before))
    return hashlib.sha256(raw).hexdigest()


class OriginalGPUDriverInventory:
    def __init__(self, owner, mapping, declaration):
        self.fd = None
        self.closed = self.bound = False
        self.session_uncertain = False
        try:
            check(type(owner) is OriginalDaemonCreator and type(mapping) is GPUMap)
            contract.declaration(declaration)
            check(mapping.scope == owner.scope and declaration["scope"] == asdict(owner.scope))
            check(os.getuid() == os.getgid() == 0)
            check(
                ctypes.sizeof(H) == 8
                and ctypes.sizeof(_Process) == 32
                and ctypes.sizeof(_Detail) == 24
            )
            self.owner, self.mapping, self.pid = owner, mapping, os.getpid()
            self.admission = owner.gpu_host_admission
            check(
                type(self.admission) is OriginalGPUHostAdmission and self.admission.owner is owner
            )
            self.admission.observer_current()
            self.raw = canonical(declaration)
            self.is_rm = declaration["profile"] == rm_contract.PROFILE
            self.mapping_raw = canonical(mapping.record())
            self.infrastructure = owner.gpu_infrastructure
            check(
                type(self.infrastructure) is OriginalGPUInfrastructure
                and self.infrastructure.owner is owner
            )
            owner.current()
            self.infrastructure.current()
            check(thread_namespaces() == owner.creator_identity.namespaces)
            if self.is_rm:
                self._prepare_rm(declaration)
                return
            with owner.metadata:
                check(owner.gpu_driver_inventory is None)
                with opened(declaration["library"], directory=False) as source:
                    info = os.fstat(source)
                    check(
                        stat.S_ISREG(info.st_mode) and info.st_uid == 0 and not info.st_mode & 0o022
                    )
                    check(_library_sha256(source) == declaration["library_sha256"])
                    self.fd, self.identity = os.dup(source), file_identity(info)
                self.library = ctypes.CDLL(
                    f"/proc/self/fd/{self.fd}", mode=os.RTLD_LOCAL | os.RTLD_NOW
                )
                check(type(self.library) is ctypes.CDLL)
                signatures = [
                    ("nvmlInit_v2", ()),
                    ("nvmlShutdown", ()),
                    ("nvmlSystemGetDriverVersion", (ctypes.c_char_p, U)),
                    ("nvmlDeviceGetCount_v2", (P(U),)),
                    ("nvmlDeviceGetHandleByIndex_v2", (U, P(H))),
                    ("nvmlDeviceGetUUID", (H, ctypes.c_char_p, U)),
                    ("nvmlDeviceGetMinorNumber", (H, P(U))),
                    ("nvmlDeviceGetArchitecture", (H, P(U))),
                    ("nvmlDeviceGetRunningProcessDetailList", (H, P(_Detail))),
                ]
                self.functions = {}
                for name, args in signatures:
                    function = getattr(self.library, name)
                    function.restype, function.argtypes = ctypes.c_int, list(args)
                    check(isinstance(function, ctypes._CFuncPtr))  # type: ignore[attr-defined]
                    self.functions[name] = function
                self.functions_pin = tuple(
                    (name, self.functions[name], args) for name, args in signatures
                )
                self.pin = self._policy()
                self._local()
                owner.gpu_driver_inventory, self.bound = self, True
            self.current()
        except Exception:
            self.close()
            raise GPUDriverError() from None

    def __repr__(self):
        return "OriginalGPUDriverInventory()"

    def _rm_implementation(self):
        # Same installed implementation, not an incoming callback/provider.
        return (
            rm_probe.probe,
            rm_probe.abi,
            rm_probe._birth,
            rm_probe._ioctl,
            rm_probe.check,
            rm_probe._Session,
            rm_probe._Session.__init__,
            rm_probe._Session.alloc,
            rm_probe._Session.get,
            rm_probe._Session.pids,
            rm_probe._Session.close,
        )

    def _prepare_rm(self, declaration):
        check(self.mapping.gpus == ((declaration["gpu_uuid"], 0),))
        with self.owner.metadata:
            check(self.owner.gpu_driver_inventory is None)
            self.probe_path = rm_probe.__file__
            with opened(self.probe_path, directory=False) as source:
                info = os.fstat(source)
                check(_probe_sha256(source) == declaration["probe_sha256"])
                self.fd, self.identity = os.dup(source), file_identity(info)
            self.implementation = self._rm_implementation()
            self.pin = self._policy()
            self._local()
            self.owner.gpu_driver_inventory, self.bound = self, True
        self.current()

    def _policy(self):
        if self.is_rm:
            return (
                self.owner,
                self.mapping,
                self.mapping_raw,
                self.raw,
                self.pid,
                self.infrastructure,
                self.admission,
                self.fd,
                self.identity,
                self.probe_path,
                self.implementation,
            )
        return (
            self.owner,
            self.mapping,
            self.mapping_raw,
            self.raw,
            self.pid,
            self.infrastructure,
            self.admission,
            self.fd,
            self.identity,
            self.library,
            self.functions_pin,
        )

    def _local(self):
        check(self.pid == os.getpid() and not self.closed and self.fd is not None)
        assert self.fd is not None
        check(type(self) is OriginalGPUDriverInventory and self.pin == self._policy())
        check(
            self.owner.gpu_driver_inventory is self
            if self.bound
            else self.owner.gpu_driver_inventory is None
        )
        check(self.owner.gpu_infrastructure is self.infrastructure)
        check(self.owner.gpu_host_admission is self.admission and not self.session_uncertain)
        self.admission.observer_current()
        check(canonical(self.mapping.record()) == self.mapping_raw)
        original_nodes = tuple(n for n in self.mapping.nodes if n.path.startswith("/dev/nvidia"))
        check(tuple(DeviceNode.capture(n.path) for n in original_nodes) == original_nodes)
        check(thread_namespaces() == self.owner.creator_identity.namespaces)
        check(file_identity(os.fstat(self.fd)) == self.identity)
        path = self.probe_path if self.is_rm else json.loads(self.raw)["library"]
        with opened(path, directory=False) as fd:
            check(file_identity(os.fstat(fd)) == self.identity)
        if self.is_rm:
            check(self.implementation == self._rm_implementation())
            return
        check(len(self.functions) == len(self.functions_pin))
        with open("/proc/self/maps", "rb") as stream:
            maps = stream.read(4 * 1024**2 + 1)
        check(len(maps) <= 4 * 1024**2)
        for name, function, args in self.functions_pin:
            check(self.functions[name] is function and getattr(self.library, name) is function)
            check(function.restype is ctypes.c_int and tuple(function.argtypes) == args)
            # dlopen may cache a reused /proc/self/fd/N name from a different
            # inode. Check the function's executable mapping, not its alias.
            address = ctypes.cast(function, H).value
            check(address is not None)
            assert address is not None
            matches = []
            for line in maps.splitlines():
                fields = line.split(None, 5)
                check(len(fields) >= 5)
                span = fields[0].split(b"-")
                check(len(span) == 2 and all(re.fullmatch(b"[0-9a-f]+", p) for p in span))
                if int(span[0], 16) <= address < int(span[1], 16):
                    dev = fields[3].split(b":")
                    check(len(dev) == 2 and b"x" in fields[1])
                    matches.append((os.makedev(int(dev[0], 16), int(dev[1], 16)), int(fields[4])))
            check(matches == [self.identity[:2]])

    def current(self):
        check(self.pid == os.getpid())  # Never acquire an inherited creator lock.
        with self.owner.metadata:
            self._local()
            self.infrastructure.current()
            self._idle()
            self._local()

    def _idle(self):
        observer_idle(
            self.owner.creator_identity,
            {n.major for n in self.mapping.nodes if n.path.startswith("/dev/nvidia")},
        )

    def _call(self, name, *args):
        self._local()
        result = self.functions[name](*args)
        self._local()
        return result

    def inventory(self):
        check(self.pid == os.getpid())  # Before an inherited creator lock.
        with self.owner.metadata:
            if self.is_rm:
                return self._rm_inventory()
            initialized = False
            shutdown = None
            try:
                self.current()
                # Capture ORIGINAL native cleanup before any session I/O. A
                # failed post-init current check must still shut this session
                # down, never use a replaced dictionary callback or reconnect.
                init = self.functions["nvmlInit_v2"]
                shutdown = self.functions["nvmlShutdown"]
                initialized = True
                result = init()
                self._local()
                check(result == 0)
                declared = json.loads(self.raw)
                version = ctypes.create_string_buffer(96)
                check(self._call("nvmlSystemGetDriverVersion", version, 96) == 0)
                check(version.value.decode("ascii") == declared["driver_version"])
                count = U()
                check(self._call("nvmlDeviceGetCount_v2", ctypes.byref(count)) == 0)
                check(0 < count.value == len(self.mapping.gpus) <= 64)
                devices = []
                for index in range(count.value):
                    handle, identity, minor = H(), ctypes.create_string_buffer(96), U()
                    check(
                        self._call("nvmlDeviceGetHandleByIndex_v2", index, ctypes.byref(handle))
                        == 0
                        and handle.value
                    )
                    check(self._call("nvmlDeviceGetUUID", handle, identity, 96) == 0)
                    check(self._call("nvmlDeviceGetMinorNumber", handle, ctypes.byref(minor)) == 0)
                    architecture = U(2**32 - 1)
                    check(
                        self._call("nvmlDeviceGetArchitecture", handle, ctypes.byref(architecture))
                        == 0
                    )
                    contract.physical_architecture(architecture.value)
                    processes = self._processes(handle)
                    after_architecture = U(2**32 - 1)
                    check(
                        self._call(
                            "nvmlDeviceGetArchitecture", handle, ctypes.byref(after_architecture)
                        )
                        == 0
                    )
                    contract.physical_architecture(after_architecture.value)
                    check(after_architecture.value == architecture.value)
                    devices.append(
                        dict(
                            uuid=identity.value.decode("ascii"),
                            major=next(
                                n.major
                                for n in self.mapping.nodes
                                if n.path == "/dev/nvidia" + str(minor.value)
                            ),
                            minor=minor.value,
                            processes=processes,
                        )
                    )
                check(tuple(sorted((d["uuid"], d["minor"]) for d in devices)) == self.mapping.gpus)
                after = U()
                check(
                    self._call("nvmlDeviceGetCount_v2", ctypes.byref(after)) == 0
                    and after.value == count.value
                )
                record = dict(
                    profile=contract.INVENTORY,
                    declaration=declared,
                    mapping_sha256=digest(self.mapping.record()),
                    observer_pid=self.pid,
                    observer_sha256=self.owner.creator_identity.sha256,
                    mode=3,
                    devices=sorted(devices, key=lambda d: d["uuid"]),
                )
                contract.inventory(record)
                self._local()
                result = shutdown()
                if result == 0:
                    initialized = False
                else:
                    self.session_uncertain = True
                self._local()
                check(result == 0)
                try:
                    self._idle()
                except Exception:
                    self.session_uncertain = True
                    raise
                self.current()  # Complete source/Pod/PID1 current checks after device I/O.
                return record
            except Exception:
                # An incomplete or unsupported observation never returns a
                # success/empty flag or clears the original claim.
                raise GPUDriverError() from None
            finally:
                if initialized:
                    # Cleanup the SAME native session even if permission or
                    # identity was lost. Never reconnect, reset or regrant.
                    if shutdown is not None:
                        try:
                            if shutdown() != 0:
                                self.session_uncertain = True
                            self._idle()
                        except Exception:
                            self.session_uncertain = True
                            raise GPUDriverError() from None

    def _rm_inventory(self):
        try:
            self.current()
            declared = json.loads(self.raw)
            result = rm_probe.probe(
                boot_id=self.owner.scope.boot_id,
                driver_version=declared["driver_version"],
                gpu_uuid=declared["gpu_uuid"],
                current=self._rm_current,
            )
            check(result["observer_pid"] == self.pid)
            birth = next(r["start_ticks"] for r in result["user_clients"] if r["pid"] == self.pid)
            check(birth == self.owner.creator_identity.start_ticks)
            record = dict(
                profile=rm_contract.INVENTORY,
                declaration=declared,
                mapping_sha256=digest(self.mapping.record()),
                observer_pid=self.pid,
                observer_sha256=self.owner.creator_identity.sha256,
                observation=result,
                devices=[dict(uuid=declared["gpu_uuid"], major=195, minor=0)],
            )
            rm_contract.inventory(record)
            self.current()  # Own metadata FD/VMA must be gone before kernel end readback.
            return record
        except Exception:
            # No reconnect/adoption after ambiguous metadata failure. Original
            # claim, source and journal remain retained, never refunded here.
            self.session_uncertain = True
            raise GPUDriverError() from None

    def _rm_current(self):
        # The query temporarily owns GPU FDs; observer_idle runs before/after,
        # not while those SAME temporary metadata handles are intentionally open.
        self._local()
        self.infrastructure.current()
        self._local()

    def _processes(self, handle):
        # Fixed bounded array avoids a NULL/count-only "empty" conclusion and
        # allocation races. Insufficient size is failure, not partial success.
        array = (_Process * 4096)()
        for process in array:
            # Unwritten native output is unknown, never Python's default zero.
            process.used = process.protected = 2**64 - 1
        body = _Detail(ctypes.sizeof(_Detail) | (1 << 24), 3, 4096, array)
        check(self._call("nvmlDeviceGetRunningProcessDetailList", handle, ctypes.byref(body)) == 0)
        check(
            body.version == ctypes.sizeof(_Detail) | (1 << 24)
            and body.mode == 3
            and body.count <= 4096
        )
        check(ctypes.addressof(body.processes.contents) == ctypes.addressof(array))
        rows = [
            dict(
                pid=p.pid,
                used_memory=p.used,
                gpu_instance=p.gi,
                compute_instance=p.ci,
                protected_memory=p.protected,
            )
            for p in array[: body.count]
        ]
        return sorted(rows, key=lambda r: r["pid"])

    def quiescent(self):
        check(self.pid == os.getpid())
        with self.owner.metadata:
            check(not self.is_rm)  # Subdevice USER census is NOT complete return proof.
            record = self.inventory()
            self.current()
            contract.quiescent(
                record,
                self.infrastructure.declaration(),
                creator_sha256=self.owner.creator_identity.sha256,
            )
            self.current()
            return record

    def retain_observation(self, node):
        """Existing S1 only, under original claim/current lease. NOT a release fact.

        Provider-only call: never accepts incoming raw, time, path or booleans.
        Replaying retained observation does not rerun RM or enable execution.
        """
        from gpu_platform_agent.runtime_gpu_allocation import OriginalGPUAllocationIssuer
        from gpu_platform_agent.runtime_gpu_node import GPUNode
        from gpu_platform_agent.scoped_runtime_guard import aware, validate_current

        check(self.pid == os.getpid() and self.is_rm and type(node) is GPUNode)
        for name in (
            "inventory",
            "current",
            "_local",
            "_rm_inventory",
            "_rm_current",
            "_rm_implementation",
        ):
            check(
                getattr(getattr(self, name), "__func__", None)
                is getattr(OriginalGPUDriverInventory, name)
            )
        authority, target = node.handler.authority, node.handler.native.target
        issuer = authority.gpu_allocation_issuer
        check(type(issuer) is OriginalGPUAllocationIssuer and issuer.node is node)
        check(issuer.creation_lease.owner is self.owner)
        check(node.handler.native.gpu_spec.mapping == self.mapping)
        with self.owner.metadata, authority.lease(target, "state") as lease:
            node._binding(target.sha256, node.custody_sha256)
            issuer._binding()
            issuer._claimed()
            validate_current(lease.current(), target, launch=False, now=aware(node.handler.clock()))
            value = dict(
                profile=rm_contract.RECORD,
                target_sha256=target.sha256,
                inventory=self.inventory(),
                accounting_eligible=False,
                release_verified=False,
                settlement_authorized=False,
                execution_enabled=False,
                physical_release_verified=False,
            )
            self.current()
            issuer._binding()
            issuer._claimed()
            validate_current(lease.current(), target, launch=False, now=aware(node.handler.clock()))
            rm_contract.validate_record(
                value,
                authority.journal.binding,
                authority.journal.state().get("gpu_allocation_open"),
            )
            # Content identity is idempotent. An old identical row is retained
            # history, never a fresh currentness/ACK or physical witness.
            rows = authority.journal.state().get("gpu_driver_observations", [])
            if not any(canonical(row) == canonical(value) for row in rows):
                authority.journal.append(
                    "GPUDriverObservation",
                    rm_contract.record_id(authority.journal.binding, value),
                    value,
                )
            return dict(
                profile=rm_contract.RECORD,
                inventory_sha256=digest(value["inventory"]),
                retained=len(authority.journal.state()["gpu_driver_observations"]),
                physical_release_verified=False,
                settlement_authorized=False,
                execution_enabled=False,
            )

    def close(self):
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None
        self.closed = True  # Original creator slot intentionally remains latched.
