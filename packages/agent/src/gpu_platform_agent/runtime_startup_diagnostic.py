"""Bounded product-code failure locations, never exception text or authority."""


def _locations(error, codes, *, census=False):
    """Exact code identity only; do not invoke exception attribute overrides."""
    seen = set()
    result = []
    for _ in range(16):
        if not isinstance(error, BaseException) or id(error) in seen:
            break
        seen.add(id(error))
        kind = "product-check-or-other"
        for cls, label in (
            (FileNotFoundError, "missing-entry"),
            (PermissionError, "permission-denied"),
            (OSError, "os-error"),
        ):
            if type(error) is cls:
                kind = label
                break
        tb = BaseException.__dict__["__traceback__"].__get__(error)
        for _ in range(32):
            if tb is None:
                break
            kept = codes.get(id(tb.tb_frame.f_code))
            if kept is not None and kept[0] is tb.tb_frame.f_code:
                row = {"component": kept[1], "line": tb.tb_lineno}
                if census:
                    row["error_kind"] = kind
                if row not in result:
                    result.append(row)
                if len(result) == 8:
                    return result
            tb = tb.tb_next
        error = BaseException.__dict__["__context__"].__get__(error)
    return result


def failure_locations(error):
    """Only fixed product code objects; no locals, args, filenames or caller code.

    Wrapped deny checks intentionally hide exception messages. Their original
    context still identifies the product check that failed. This is diagnostic
    metadata only, not a positive current/ownership or recovery provider.
    """
    try:
        from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
        from gpu_platform_agent.runtime_creator_lease import OriginalDaemonCreator
        from gpu_platform_agent.runtime_cri_peer import (
            KernelProcessHandle,
            ProcessHandle,
            ShimIdentity,
        )
        from gpu_platform_agent.runtime_daemon_process import OriginalDaemonProcess
        from gpu_platform_agent.runtime_gpu_host_admission import OriginalGPUHostAdmission
        from gpu_platform_agent.runtime_gpu_host_install import OriginalGPUHostInstaller
        from gpu_platform_agent.runtime_gpu_host_runtime import OriginalGPUHostRuntime
        from gpu_platform_agent.runtime_sandbox_kernel import CgroupHandle, CgroupIdentity
        from gpu_platform_agent.systemd_private_manager import PrivateSystemdManager

        selected = (
            (OriginalGPUHostRuntime, "_local _state _admission current start", "runtime"),
            (OriginalGPUHostInstaller, "_current _metadata inspect_known _path", "host"),
            (OriginalGPUHostAdmission, "__init__ current", "admission"),
            (OriginalDaemonCreator, "__init__ _current current bind_host_admission", "creator"),
            (OriginalDaemonProcess, "_creator _same_child current", "daemon"),
            (PrivateSystemdManager, "_current _boot __call__", "manager"),
            (S1InstallJournal, "host_read host_status", "S1"),
            (ProcessHandle, "inspect", "process"),
            (KernelProcessHandle, "_read_identity", "kernel-process"),
            (ShimIdentity, "_inspect", "kernel-identity"),
            (CgroupHandle, "inspect", "cgroup"),
            (CgroupIdentity, "read", "cgroup-identity"),
        )
        codes = {}
        for cls, names, label in selected:
            for name in names.split():
                fn = cls.__dict__[name]
                if isinstance(fn, classmethod):
                    fn = fn.__func__
                codes[id(fn.__code__)] = (fn.__code__, label + ":" + name)
        return _locations(error, codes)
    except Exception:
        # Fault diagnostics must never obstruct the existing Owned abort.
        return []


def census_failure_locations(error):
    """Closed failure kinds from the existing FD/VMA/task census, not its data.

    Preserve the legacy location schema. This separate optional diagnostic
    reports neither PID/FD/path nor exception text, errno, arguments or locals.
    In particular a missing FD entry is NOT classified as a proven task exit,
    non-GPU descriptor, physical return or permission to retry the operation.
    """
    try:
        from inspect import unwrap
        from types import CodeType

        from gpu_platform_agent import runtime_gpu_kernel_custody as custody
        from gpu_platform_agent import runtime_gpu_mappings as mappings
        from gpu_platform_agent import runtime_host_metadata as host
        from gpu_platform_agent import runtime_task_file_census as tables
        from gpu_platform_agent import runtime_task_observation as tasks
        from gpu_platform_agent.runtime_host_task_handle import HostTaskHandle

        selected = (
            (custody.preflight_host_fds, "census:preflight"),
            (custody._foreign_fds, "census:foreign-fds"),
            (mappings.host_task_inventory, "census:task-inventory"),
            (mappings._device_descriptors, "census:FD-reader"),
            (mappings.device_mappings, "census:VMA-reader"),
            (tables.process_descriptors, "census:process-tables"),
            (tables.host_process_descriptors, "census:host-process-tables"),
            (HostTaskHandle.inspect, "census:host-task-handle"),
            (tables._process_descriptors, "census:table-cuts"),
            (tables._tables, "census:table-sharing"),
            (tables._original_threads, "census:original-threads"),
            (tasks.decode_tasks, "census:kernel-tasks"),
            (host.HostMetadataObservation.__init__, "census:global-open"),
            (host.HostMetadataObservation.collect, "census:global-tables"),
            (host.HostMetadataObservation.finish, "census:global-bookend"),
            (host.HostMetadataObservation.current, "census:global-current"),
            (host.HostMetadataObservation._capture, "census:global-capture"),
            (host.HostMetadataObservation._cut, "census:global-cut"),
            (host.assemble_cut, "census:global-coverage-join"),
            (host._opening_mm_gap, "census:mm-opening-gap"),
            (host._closing_mm_gap, "census:mm-closing-gap"),
            (host._leader_mm_gap, "census:mm-leader-gap"),
            (host._shared_mm_gap, "census:mm-shared-gap"),
            (host._private_mm_gap, "census:mm-private-gap"),
            (host._null_mm_gap, "census:mm-null-gap"),
            (host.late_processes, "census:late-cohort-plan"),
            (host.merge_tables, "census:late-cohort-merge"),
            (
                unwrap(host.HostMetadataObservation._process_target),
                "census:late-cohort-open",
            ),
            (host.HostMetadataObservation._target_current, "census:late-cohort-current"),
            (host._rows, "census:global-framing"),
            (host.decode_tasks, "census:global-tasks"),
            (host.decode_tables, "census:global-decode"),
        )
        codes = {}
        for fn, label in selected:
            codes[id(fn.__code__)] = (fn.__code__, label)
        for value in mappings._device_descriptors.__code__.co_consts:
            if type(value) is CodeType and value.co_name == "read":
                codes[id(value)] = (value, "census:FD-cut")
        return _locations(error, codes, census=True)
    except Exception:
        return []
