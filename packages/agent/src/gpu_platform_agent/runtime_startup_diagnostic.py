"""Bounded product-code failure locations, never exception text or authority."""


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
        seen = set()
        result = []
        for _ in range(16):
            if not isinstance(error, BaseException) or id(error) in seen:
                break
            seen.add(id(error))
            tb = BaseException.__dict__["__traceback__"].__get__(error)
            for _ in range(32):
                if tb is None:
                    break
                kept = codes.get(id(tb.tb_frame.f_code))
                if kept is not None and kept[0] is tb.tb_frame.f_code:
                    row = {"component": kept[1], "line": tb.tb_lineno}
                    if row not in result:
                        result.append(row)
                    if len(result) == 8:
                        return result
                tb = tb.tb_next
            error = BaseException.__dict__["__context__"].__get__(error)
        return result
    except Exception:
        # Fault diagnostics must never obstruct the existing Owned abort.
        return []
