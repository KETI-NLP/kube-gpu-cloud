"""Own 16KiB NO_MAP sysmem duplication: last-reference component, NOT return.

Fixed NVIDIA580 ABI; own roots/device metadata plus one bounded system-memory
allocation/dup. Explicit opt-ins add own RM or Linux DMA-BUF export references.
No GPU VA/channel/mmap, GPU kernel, reset or setter.
Both roots/FDs and transient BPF links are owned here, never discovered/adopted.
NVOS02/NVOS55: NVIDIA open-gpu-kernel-modules580.178.04 nvos.h and Unix wrappers.
This experiment cannot publish a fact, clear a claim, enable execution or settle.
"""

import ctypes as c
import fcntl
import os
import stat
from contextlib import ExitStack
from pathlib import Path
from typing import TYPE_CHECKING, cast
from uuid import UUID

from gpu_platform_agent.runtime_rm_cleanup_probe import _context, check
from gpu_platform_agent.runtime_rm_client_probe import (
    BAD,
    Attached,
    Device,
    Free,
    Gid,
    IdInfo,
    Infos,
    Root,
    Subdevice,
    _ioctl,
    _Session,
)
from gpu_platform_agent.runtime_rm_os_block_trace import RMOSBlockTrace
from gpu_platform_agent.runtime_rm_root_lifecycle_probe import _compiled_profile, _loaded_profile
from gpu_platform_agent.runtime_target_driver_trace import TargetTrace

if TYPE_CHECKING:
    from gpu_platform_agent.runtime_rm_dma_map_trace import RMDMAMapTrace
    from gpu_platform_agent.runtime_rm_dmabuf_import import OwnDMABufImport
    from gpu_platform_agent.runtime_rm_dmabuf_import_trace import RMDMABufImportTrace
    from gpu_platform_agent.runtime_rm_dmabuf_references import OwnDMABufReferences
    from gpu_platform_agent.runtime_rm_export_references import OwnExportReferences
    from gpu_platform_agent.runtime_rm_generation_trace import RMGenerationTrace
    from gpu_platform_agent.runtime_rm_system_pages_trace import RMSystemPagesTrace

    _BlockFactory = type[RMOSBlockTrace] | type[RMGenerationTrace]

U, Q = c.c_uint32, c.c_uint64
BYTES = 16384
FLAGS = 0x40001010  # NONCONTIGUOUS/CACHED/NO_MAP, no GPU VA or user mmap.
CONTIGUOUS_FLAGS = 0x40001000  # Same bounded request; public PHYSICALITY bits7:4=0.


class RMSharedProbeIncomplete(ValueError):
    def __init__(self, report):
        super().__init__("RMSharedProbeIncomplete")
        self.report = report  # Bounded own counters, never pointers or a release fact.


class Memory(c.Structure):
    _fields_ = [
        ("root", U),
        ("parent", U),
        ("new", U),
        ("klass", U),
        ("flags", U),
        ("memory", Q),
        ("limit", Q),
        ("status", U),
    ]


class MemoryFD(c.Structure):
    _fields_ = [("params", Memory), ("fd", c.c_int)]


class Duplicate(c.Structure):
    _fields_ = [
        ("root", U),
        ("parent", U),
        ("new", U),
        ("source", U),
        ("object", U),
        ("flags", U),
        ("status", U),
    ]


def abi():
    check(c.sizeof(c.c_int) == 4)
    check(c.sizeof(Memory) == 48 and Memory.memory.offset == 24 and Memory.status.offset == 40)
    check(c.sizeof(MemoryFD) == 56 and MemoryFD.fd.offset == 48)
    check(c.sizeof(Duplicate) == 28 and Duplicate.status.offset == 24)
    return dict(RegisterFD=4, Memory=48, MemoryFD=56, Duplicate=28, bytes=BYTES, flags=FLAGS)


def _register_fd(fd, control_fd, current):
    # Normal vendor security relationship, not FD adoption or permission bypass.
    # Once registered it lasts until THIS GPU FD closes; never retry ambiguity.
    check(all(type(v) is int and 0 <= v < 2**31 for v in (fd, control_fd)))
    check(fd != control_fd)
    current()
    value = c.c_int(control_fd)
    result = fcntl.ioctl(fd, (3 << 30) | (4 << 16) | (ord("F") << 8) | 201, value)
    check(result == 0 and value.value == control_fd)
    current()


def _allocate(fd, root, current, *, contiguous=False):
    check(type(contiguous) is bool)
    flags = CONTIGUOUS_FLAGS if contiguous else FLAGS
    current()
    value = MemoryFD(Memory(root, 0x1001, 0x1003, 0x3E, flags, 0, BYTES - 1, BAD), -1)
    fcntl.ioctl(fd, (3 << 30) | (56 << 16) | (ord("F") << 8) | 0x27, value)
    p = value.params
    if p.status != 0:
        raise ValueError(f"RMSharedProbeStatusRejected:allocate:{p.status:08x}")
    check(
        p.status == 0
        and (p.root, p.parent, p.new, p.klass, p.flags, p.memory, p.limit, value.fd)
        == (root, 0x1001, 0x1003, 0x3E, flags, 0, BYTES - 1, -1)
    )
    current()


def _duplicate(fd, source, destination, current):
    current()
    value = Duplicate(destination, 0x1001, 0x1003, source, 0x1003, 0, BAD)
    fcntl.ioctl(fd, (3 << 30) | (28 << 16) | (ord("F") << 8) | 0x34, value)
    if value.status != 0:
        raise ValueError(f"RMSharedProbeStatusRejected:duplicate:{value.status:08x}")
    check(
        (value.root, value.parent, value.new, value.source, value.object, value.flags, value.status)
        == (destination, 0x1001, 0x1003, source, 0x1003, 0, 0)
    )
    current()


def _close_once(session):
    root, session.root = (
        session.root,
        0,
    )  # Consume before I/O, including response loss/cleanup errors.
    if root:
        value = Free(root, 0, root, BAD)
        _ioctl(session.fd, 0x29, value)
        check((value.root, value.parent, value.object) == (root, 0, root))


def _fixed_workload(gpu_uuid, fresh):
    """Fixed two-Root/16KiB self workload, without installing any observer.

    The caller owns the original observed child and current checks. Cleanup
    consumes each obligation before IO, without reauthorization or retry.
    This function creates no source, journal or physical/accounting fact.
    """
    fd = gpu_fd = None
    sessions: list[_Session] = []
    errors = []
    try:
        fresh()
        fd = _device("/dev/nvidiactl", 255)
        source, destination = _Session(fd, fresh), _Session(fd, fresh)
        sessions.extend((source, destination))
        fresh()
        gpu_fd = _device("/dev/nvidia0", 0)
        _register_fd(gpu_fd, fd, fresh)
        for session in sessions:
            session.alloc(0, 0, 0x41, Root())
            session.alloc(session.root, 0x1001, 0x80, Device(0, va_mode=2))
            session.alloc(0x1001, 0x1002, 0x2080, Subdevice(0))
            gid = Gid()
            session.get(0x1002, 0x2080014A, gid)
            check(gid.index == gid.flags == 0 and 0 < gid.length <= 256)
            check(bytes(gid.data[: gid.length]).rstrip(b"\0").decode("ascii") == gpu_uuid)
        _allocate(gpu_fd, source.root, fresh)
        _duplicate(fd, source.root, destination.root, fresh)
        fresh()
    finally:
        for session in sessions:
            try:
                _close_once(session)
            except BaseException as error:
                errors.append(error)
        for owned in (gpu_fd, fd):
            if owned is not None:
                try:
                    os.close(owned)
                except BaseException as error:
                    errors.append(error)
        if errors:
            raise ValueError("OwnAllocationCleanupFailed") from None


def _device(path, minor):
    fd = os.open(path, os.O_RDWR | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        info = os.fstat(fd)
        check(
            stat.S_ISCHR(info.st_mode)
            and info.st_uid == 0
            and os.major(info.st_rdev) == 195
            and os.minor(info.st_rdev) == minor
        )
        return fd
    except BaseException:
        os.close(fd)
        raise


def probe(
    *,
    boot_id,
    gpu_uuid,
    current,
    observe_system_pages=False,
    contiguous=False,
    observe_dma=False,
    export_references=False,
    dmabuf_references=False,
    import_dmabuf=False,
    importer_last=False,
    recipient_exit=None,
    recipient_import_sources=None,
    observe_os_failures=False,
    observe_rw_generation=False,
    correct_rw_lifecycle=False,
):
    check(
        type(observe_system_pages)
        is type(contiguous)
        is type(observe_dma)
        is type(export_references)
        is type(dmabuf_references)
        is type(import_dmabuf)
        is type(importer_last)
        is type(observe_os_failures)
        is type(observe_rw_generation)
        is type(correct_rw_lifecycle)
        is bool
    )
    check(not (contiguous or observe_dma) or observe_system_pages)
    check(not observe_rw_generation or observe_os_failures)
    check(not correct_rw_lifecycle or observe_os_failures and not observe_rw_generation)
    check(not export_references or observe_dma)
    check(not dmabuf_references or observe_dma and not export_references)
    check(not import_dmabuf or dmabuf_references)
    check(not importer_last or import_dmabuf)
    check(
        recipient_exit is None
        or type(recipient_exit) is str
        and recipient_exit in {"normal", "kill"}
    )
    check(recipient_exit is None or dmabuf_references and not import_dmabuf)
    if recipient_import_sources is not None:
        from gpu_platform_agent.runtime_rm_dmabuf_recipient import _sources

        check(recipient_exit is not None)
        recipient_import_sources, _ = _sources(recipient_import_sources)
    abi()
    check(type(gpu_uuid) is str and gpu_uuid.startswith("GPU-"))
    check(str(UUID(gpu_uuid[4:])) == gpu_uuid[4:])
    original, _, _ = _context(boot_id, current, driver=True)
    compiled = _compiled_profile(original)

    def base_fresh():
        original()
        _loaded_profile(original)

    groups = Path("/proc/self/cgroup").read_text().splitlines()
    check(len(groups) == 1 and groups[0].startswith("0::/"))
    group = groups[0][3:]
    level = len(group.split("/")) - 1
    info = os.stat("/sys/fs/cgroup" + group, follow_symlinks=False)
    check(stat.S_ISDIR(info.st_mode) and info.st_uid == 0 and level > 0)
    group_pin = (info.st_dev, info.st_ino)

    def fresh():
        base_fresh()
        check(Path("/proc/self/cgroup").read_text().splitlines() == groups)
        now = os.stat("/sys/fs/cgroup" + group, follow_symlinks=False)
        check((now.st_dev, now.st_ino) == group_pin and stat.S_ISDIR(now.st_mode))

    fresh()
    fd = _device("/dev/nvidiactl", 255)
    source, destination = _Session(fd, fresh), _Session(fd, fresh)
    gpu_fd = None
    try:
        gpu_fd = _device("/dev/nvidia0", 0)
        _register_fd(gpu_fd, fd, fresh)
        destination.alloc(0, 0, 0x41, Root())
        attached = Attached()
        attached.ids[:] = [BAD] * 32
        destination.get(destination.root, 0x201, attached)
        check(attached.ids[0] != BAD and list(attached.ids[1:]) == [BAD] * 31)
        idinfo = IdInfo(attached.ids[0])
        destination.get(destination.root, 0x205, idinfo)
        check(idinfo.device == idinfo.subdevice == idinfo.instance == 0)
        destination.alloc(destination.root, 0x1001, 0x80, Device(0, va_mode=2))
        destination.alloc(0x1001, 0x1002, 0x2080, Subdevice(0))
        gid = Gid()
        destination.get(0x1002, 0x2080014A, gid)
        check(gid.index == gid.flags == 0 and 0 < gid.length <= 256)
        check(bytes(gid.data[: gid.length]).rstrip(b"\0").decode("ascii") == gpu_uuid)
        mode = Infos()
        mode.count, mode.rows[0].index, mode.rows[0].data = 1, 0x2A, BAD
        destination.get(0x1002, 0x20800102, mode)
        check(mode.count == 1 and mode.rows[0].index == 0x2A and mode.rows[0].data in (0, 2))
        page_samples = []
        dma_samples = []
        reference_samples = []
        import_samples = []
        refs = None
        imported = import_trace = None
        recipient = None
        with ExitStack() as stack:
            roots = stack.enter_context(TargetTrace(fresh, info.st_ino, level, rm=True))
            block_factory: _BlockFactory = RMOSBlockTrace
            if observe_os_failures:
                from gpu_platform_agent.runtime_rm_os_error_trace import RMOSErrorTrace

                block_factory = RMOSErrorTrace
            if observe_rw_generation:
                from gpu_platform_agent.runtime_rm_generation_trace import RMGenerationTrace

                block_factory = RMGenerationTrace
            if correct_rw_lifecycle:
                from gpu_platform_agent.runtime_rm_retirement_trace import RMRetirementTrace

                block_factory = RMRetirementTrace
            blocks = stack.enter_context(block_factory(fresh, info.st_ino, level))
            pages = None
            dma = None
            if observe_system_pages:
                from gpu_platform_agent.runtime_rm_system_pages_trace import (
                    RMContiguousPagesTrace,
                    RMSystemPagesTrace,
                )

                factory = RMContiguousPagesTrace if contiguous else RMSystemPagesTrace
                pages = stack.enter_context(factory(fresh, info.st_ino, level))
            if observe_dma:
                from gpu_platform_agent.runtime_rm_dma_map_trace import RMDMAMapTrace, linked_sample

                dma = stack.enter_context(RMDMAMapTrace(fresh, info.st_ino, level))
            if import_dmabuf or recipient_import_sources is not None:
                from gpu_platform_agent.runtime_rm_dmabuf_import import OwnDMABufImport
                from gpu_platform_agent.runtime_rm_dmabuf_import_trace import RMDMABufImportTrace

                import_trace = stack.enter_context(RMDMABufImportTrace(fresh, info.st_ino, level))

            def page_sample():
                if pages is not None:
                    page_samples.append(pages.sample())
                if dma is not None:
                    dma_samples.append(
                        dict(mapping=dma.sample(), backing_link=linked_sample(pages, dma))
                    )
                if import_trace is not None:
                    import_samples.append(
                        import_trace.sample_for_import(imported)
                        if import_dmabuf
                        else import_trace.sample_for_recipient(recipient)
                    )

            source.alloc(0, 0, 0x41, Root())
            source.alloc(source.root, 0x1001, 0x80, Device(0, va_mode=2))
            if contiguous:
                _allocate(gpu_fd, source.root, fresh, contiguous=True)
            else:
                _allocate(gpu_fd, source.root, fresh)
            if dmabuf_references:
                from gpu_platform_agent.runtime_rm_dmabuf_references import OwnDMABufReferences

                refs = stack.enter_context(OwnDMABufReferences(source, destination, gpu_fd))
                if import_dmabuf:
                    imported = OwnDMABufImport(refs)
                    imported.create_once()
                else:
                    _duplicate(fd, source.root, destination.root, fresh)
                if recipient_exit is not None:
                    from gpu_platform_agent.runtime_rm_dmabuf_recipient import OwnDMABufRecipient

                    kw = (
                        {}
                        if recipient_import_sources is None
                        else dict(import_sources=recipient_import_sources, gpu_uuid=gpu_uuid)
                    )
                    recipient = stack.enter_context(OwnDMABufRecipient(refs, boot_id=boot_id, **kw))
            elif export_references:
                from gpu_platform_agent.runtime_rm_export_references import OwnExportReferences

                refs = stack.enter_context(OwnExportReferences(source, destination, gpu_fd))
                refs.import_once()
            else:
                _duplicate(fd, source.root, destination.root, fresh)
            before = blocks.sample()
            before_root = roots.state()
            page_sample()
            _close_once(source)
            shared = blocks.sample()
            shared_root = roots.state()
            page_sample()

            def close_references():
                for label, close in [
                    (
                        "export_original_close",
                        cast("OwnExportReferences | OwnDMABufReferences", refs).close_original,
                    ),
                    (
                        "export_duplicate_final_close",
                        cast("OwnExportReferences | OwnDMABufReferences", refs).close_duplicate,
                    ),
                ]:
                    fresh()
                    close()
                    page_sample()
                    counts = blocks.sample()
                    reference_samples.append(dict(stage=label, OS=counts, root=roots.state()))
                return counts

            if importer_last:
                close_references()
            _close_once(destination)
            after = blocks.sample()
            after_root = roots.state()
            page_sample()
            # Root free is not the end of its GPU/control-file references.
            # Consume each original FD BEFORE close, including close ambiguity.
            owned, gpu_fd = gpu_fd, None
            os.close(owned)
            owned, fd = fd, None
            os.close(owned)
            after_fds = blocks.sample()
            after_fds_root = roots.state()
            page_sample()
            final_counts = after_fds
            if refs is not None and not importer_last:
                final_counts = close_references()
            if recipient is not None:
                fresh()
                recipient.finish(recipient_exit)
                page_sample()
                final_counts = blocks.sample()
                reference_samples.append(
                    dict(stage="recipient_exit", OS=final_counts, root=roots.state())
                )
            coverage = dict(root=roots.coverage(), blocks=blocks.coverage())
            if pages is not None:
                coverage["system_pages"] = pages.coverage()
            if dma is not None:
                coverage["DMA"] = dma.coverage()
            if import_trace is not None:
                coverage["DMA_BUF_import"] = import_trace.coverage()
            os_failures = blocks.failures() if observe_os_failures else None
            if correct_rw_lifecycle:
                check(cast(dict, os_failures)["generation_history_verified"])
            check(all(s["errors"] == 0 for s in (before, shared, after, after_fds)))
            check(all(row["OS"]["errors"] == 0 for row in reference_samples))
            check(before["captured_blocks"] > 0 and shared["pending_blocks"] > 0)
        fresh()
    finally:
        try:
            _close_once(source)
        finally:
            try:
                _close_once(destination)
            finally:
                try:
                    if gpu_fd is not None:
                        owned, gpu_fd = gpu_fd, None
                        os.close(owned)
                finally:
                    if fd is not None:
                        owned, fd = fd, None
                        os.close(owned)
    complete = (
        final_counts["pending_blocks"] == 0
        and final_counts["created_entries"]
        == final_counts["created_returns"]
        == final_counts["destroy_entries"]
        == final_counts["destroy_returns"]
    )
    report = dict(
        profile="own-rm-shared-sysmem-lifecycle/v1",
        compiled=compiled,
        ABI=abi(),
        before=before,
        after_source_root_free=shared,
        after_last_root_free=after,
        after_last_FD_close=after_fds,
        component_balanced=complete,
        root_counts=[before_root, shared_root, after_root, after_fds_root],
        coverage=coverage,
        owned_trace_FDs_closed=roots.closed and blocks.closed,
        GPU_compute=False,
        GPU_VA_or_mmap=False,
        whole_physical_release_verified=False,
        accounting_or_execution_authority=False,
    )
    if observe_system_pages:
        report["system_pages"] = dict(
            samples=page_samples,
            owned_trace_FDs_closed=cast("RMSystemPagesTrace", pages).closed,
            stages=["shared", "source_root_free", "last_root_free", "last_FD_close"],
            whole_physical_release_verified=False,
        )
        if contiguous:
            report["system_pages"]["contiguous"] = True
            report["ABI"]["flags"] = CONTIGUOUS_FLAGS
        if export_references or dmabuf_references:
            labels = ["export_original_close", "export_duplicate_final_close"]
            if importer_last:
                report["system_pages"]["stages"][2:2] = labels
            else:
                report["system_pages"]["stages"].extend(labels)
        if recipient_exit is not None:
            report["system_pages"]["stages"].append("recipient_exit")
    if observe_dma:
        report["DMA"] = dict(
            samples=dma_samples,
            owned_trace_FDs_closed=cast("RMDMAMapTrace", dma).closed,
            whole_DMA_return_verified=False,
        )
    if export_references:
        report["export_references"] = dict(
            ownership=cast("OwnExportReferences", refs).report(),
            samples=reference_samples,
            final_OS=final_counts,
        )
    if dmabuf_references:
        report["DMA_BUF_references"] = dict(
            ownership=cast("OwnDMABufReferences", refs).report(),
            samples=reference_samples,
            final_OS=final_counts,
        )
    if import_dmabuf:
        report["DMA_BUF_import"] = dict(
            ownership=cast("OwnDMABufImport", imported).report(),
            samples=import_samples,
            owned_trace_FDs_closed=cast("RMDMABufImportTrace", import_trace).closed,
            importer_last=importer_last,
            whole_return_or_accounting_or_execution_authority=False,
        )
    if recipient is not None:
        report["DMA_BUF_recipient"] = recipient.report()
    if observe_os_failures:
        report["OS_error_sites"] = os_failures
    if recipient_import_sources is not None:
        report["DMA_BUF_child_import"] = dict(
            samples=import_samples,
            owned_trace_FDs_closed=cast("RMDMABufImportTrace", import_trace).closed,
            whole_return_or_accounting_or_execution_authority=False,
        )
    if not complete:
        raise RMSharedProbeIncomplete(report)
    return report
