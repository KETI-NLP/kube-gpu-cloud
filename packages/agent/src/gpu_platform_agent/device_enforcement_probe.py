"""Bounded system-manager CPU/device diagnostic, NEVER allocation or release.

One unique transient unit, unprivileged CPU child, exact original PID/unit/group
pins, null-only then deny-all MULTI programs. No direct host-file edits, runtime config,
GPU computation, context revocation, source key, DB or accounting. Run only on
the explicitly approved isolated node; this function is not a runtime provider.
"""

import ctypes
import errno
import hashlib
import os
import re
import signal
import stat
import struct
import subprocess
import time
from dataclasses import asdict
from uuid import uuid4

from gpu_platform_agent.cgroup_devices import BpfDeviceKernel, CharacterRule, DevicePolicy

CHILD = """import errno,os,signal
signal.signal(signal.SIGUSR1,lambda *_:None)
signal.pause()
def denied(path,flags):
 try:fd=os.open(path,flags)
 except OSError as e:assert e.errno==errno.EPERM
 else:os.close(fd);raise AssertionError("DeviceAccessNotDenied")
for flags in [os.O_RDONLY,os.O_WRONLY,os.O_RDWR]:
 fd=os.open("/dev/null",flags);os.close(fd)
 denied("/dev/zero",flags)
 denied("/dev/nvidia0",flags)
os.kill(os.getpid(),signal.SIGSTOP)
for path in ["/dev/null","/dev/zero","/dev/nvidia0"]:
 for flags in [os.O_RDONLY,os.O_WRONLY,os.O_RDWR]:denied(path,flags)
"""
PROPERTIES = (
    "Id",
    "LoadState",
    "InvocationID",
    "MainPID",
    "ExecMainPID",
    "ControlGroup",
    "ExecMainStatus",
    "Result",
    "ActiveState",
    "User",
    "Group",
    "NoNewPrivileges",
    "CapabilityBoundingSet",
    "AmbientCapabilities",
)


def check(value):
    if not value:
        raise ValueError("DeviceEnforcementProbeRejected")


def command(args):
    result = subprocess.run(
        args,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        timeout=4,
        check=False,
        env={"PATH": "/usr/bin:/bin", "LANG": "C"},
    )
    check(result.returncode == 0 and len(result.stdout) <= 32768)
    return result.stdout


def show(unit):
    check(unit.startswith("gp-device-probe-") and unit.endswith(".service"))
    raw = command(
        [
            "/usr/bin/systemctl",
            "--system",
            "--no-pager",
            "--no-ask-password",
            "show",
            unit,
            *["--property=" + p for p in PROPERTIES],
        ]
    )
    lines = raw.decode().splitlines()
    fields = dict(line.split("=", 1) for line in lines)
    check(len(lines) == len(fields) == len(PROPERTIES) and set(fields) == set(PROPERTIES))
    return fields


def boot():
    value = open("/proc/sys/kernel/random/boot_id", encoding="ascii").read().strip()
    check(len(value) == 36)
    return value


def process(pid):
    raw = open("/proc/" + str(pid) + "/stat", encoding="ascii").read()
    fields = raw[raw.rfind(")") + 2 :].split()
    status = dict(
        line.split(":", 1)
        for line in open("/proc/" + str(pid) + "/status", encoding="ascii")
        if ":" in line
    )
    check(all(status[k].strip() == "0" * 16 for k in ["CapEff", "CapPrm", "CapBnd", "CapAmb"]))
    check(status["NoNewPrivs"].strip() == "1")
    check(status["Uid"].split() == ["65534"] * 4 and status["Gid"].split() == ["65534"] * 4)
    executable = os.stat("/proc/" + str(pid) + "/exe")
    membership = open("/proc/" + str(pid) + "/cgroup", encoding="ascii").read().splitlines()
    check(len(membership) == 1 and membership[0].startswith("0::/system.slice/gp-device-probe-"))
    return {
        "start": int(fields[19]),
        "state": fields[0],
        "exe_device": executable.st_dev,
        "exe_inode": executable.st_ino,
        "group": membership[0][3:],
        "SIGUSR1_caught": bool(int(status["SigCgt"], 16) & (1 << (signal.SIGUSR1 - 1))),
    }


def until(read, accepted, seconds=5):
    end = time.monotonic() + seconds
    while True:
        value = read()
        if accepted(value):
            return value
        check(time.monotonic() < end)
        time.sleep(0.01)


def probe(expected_boot, *, nonce=None):
    check(os.getuid() == 0 and boot() == expected_boot)
    # Every attempted GPU open below must be kernel-denied, never ENOENT.
    for path, major, minor in [("/dev/null", 1, 3), ("/dev/zero", 1, 5), ("/dev/nvidia0", 195, 0)]:
        info = os.stat(path, follow_symlinks=False)
        check(
            stat.S_ISCHR(info.st_mode)
            and (os.major(info.st_rdev), os.minor(info.st_rdev)) == (major, minor)
        )
    nonce = uuid4().hex if nonce is None else nonce
    check(type(nonce) is str and re.fullmatch("[a-f0-9]{32}", nonce))
    unit = "gp-device-probe-" + nonce + ".service"
    check(show(unit)["LoadState"] == "not-found")
    kernel = BpfDeviceKernel()
    root_fd = os.open("/sys/fs/cgroup", os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    root_before = kernel.query(root_fd)
    pinned = None
    group_fd = pid_fd = None
    programs = []
    result = {
        "profile": "gpu-platform-device-enforcement-diagnostic/v1",
        "unit": unit,
        "expected_boot": expected_boot,
        "child_sha256": hashlib.sha256(CHILD.encode()).hexdigest(),
        "allocation_fence_GPU_return_or_settlement_accepted": False,
    }
    try:
        args = [
            "/usr/bin/systemd-run",
            "--system",
            "--quiet",
            "--unit=" + unit,
            "--service-type=exec",
            "--property=User=65534",
            "--property=Group=65534",
            "--property=NoNewPrivileges=yes",
            "--property=CapabilityBoundingSet=",
            "--property=AmbientCapabilities=",
            "--property=RuntimeMaxSec=20s",
            "--property=RemainAfterExit=yes",
            "--property=TimeoutStopSec=3s",
            "--property=KillMode=control-group",
            "--property=StandardInput=null",
            "--property=StandardOutput=null",
            "--property=StandardError=null",
            "/usr/bin/python3",
            "-I",
            "-S",
            "-B",
            "-c",
            CHILD,
        ]
        command(args)
        owner = show(unit)
        check(
            owner["Id"] == unit
            and owner["LoadState"] == "loaded"
            and owner["ActiveState"] == "active"
        )
        check(len(owner["InvocationID"]) == 32 and int(owner["MainPID"]) > 1)
        check(owner["User"] == owner["Group"] == "65534" and owner["NoNewPrivileges"] == "yes")
        check(owner["CapabilityBoundingSet"] == owner["AmbientCapabilities"] == "")
        check(owner["ControlGroup"] == "/system.slice/" + unit)
        pinned = {
            "invocation_id": owner["InvocationID"],
            "pid": int(owner["MainPID"]),
            "group": owner["ControlGroup"],
        }
        result["original_unit"] = pinned
        original = until(lambda: process(pinned["pid"]), lambda p: p["SIGUSR1_caught"])
        check(original["group"] == pinned["group"])

        def current():
            check(boot() == expected_boot)
            now = show(unit)
            check(
                now["InvocationID"] == pinned["invocation_id"]
                and int(now["MainPID"]) == pinned["pid"]
            )
            p = process(pinned["pid"])
            check(
                {k: v for k, v in p.items() if k != "state"}
                == {k: v for k, v in original.items() if k != "state"}
            )

        current()
        pid_fd = os.pidfd_open(pinned["pid"])
        group_fd = os.open(
            "/sys/fs/cgroup" + pinned["group"], os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
        )
        group = kernel.group(group_fd)
        before = kernel.query(group_fd)

        def before_effect():
            current()
            check(kernel.group(group_fd) == group)
            fd = os.open(
                "/sys/fs/cgroup" + pinned["group"], os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
            )
            try:
                check(kernel.group(fd) == group)
            finally:
                os.close(fd)

        policies = [DevicePolicy((CharacterRule(1, 3, "rwm"),)), DevicePolicy(())]
        for i, policy in enumerate(policies):
            with kernel.loaded(policy) as (fd, pin):
                kernel.attach(group_fd, fd, before_effect=before_effect)
                programs.append({"pin": asdict(pin), "policy_sha256": policy.sha256})
                kernel.current(group_fd, pin)
                before_effect()
                signal.pidfd_send_signal(pid_fd, signal.SIGCONT if i else signal.SIGUSR1)
                if not i:
                    stopped = until(lambda: process(pinned["pid"]), lambda p: p["state"] == "T")
                    result["null_r_w_rw_allowed_zero_and_GPU_r_w_rw_EPERM"] = True
                    result["stopped_original_process"] = stopped
                    kernel.current(group_fd, pin)
        ended = until(lambda: show(unit), lambda u: u["MainPID"] == "0")
        check(
            ended["InvocationID"] == pinned["invocation_id"]
            and ended["ExecMainPID"] == str(pinned["pid"])
        )
        check(ended["Result"] == "success" and ended["ExecMainStatus"] == "0")
        result["deny_all_null_zero_GPU_r_w_rw_EPERM"] = True
        result["programs"] = programs
        result["original_group_before"] = before
        result["CPU_child_exit_code"] = 0
    finally:
        if group_fd is not None:
            os.close(group_fd)
        if pid_fd is not None:
            os.close(pid_fd)
        # Never stop or adopt an unpinned invocation after unknown creation.
        if pinned is not None:
            now = show(unit)
            check(now["InvocationID"] == pinned["invocation_id"])
            command(["/usr/bin/systemctl", "--system", "--no-ask-password", "stop", unit])
            # Stop permits GC; only this already pinned failed unit is reset.
            if show(unit)["LoadState"] != "not-found":
                command(["/usr/bin/systemctl", "--system", "reset-failed", unit])
            result["owned_unit_not_found"] = (
                until(lambda: show(unit), lambda u: u["LoadState"] == "not-found")["LoadState"]
                == "not-found"
            )
        root_after = kernel.query(root_fd)
        os.close(root_fd)
        check(root_before == root_after)
        result["root_before"] = root_before
        result["root_after"] = root_after
    # Original IDs only; generic lookup errors must not mean reclaimed.
    for p in programs:
        raw = ctypes.create_string_buffer(struct.pack("=III", p["pin"]["program_id"], 0, 0))
        end = time.monotonic() + 3
        while True:
            fd = kernel.libc.syscall(
                ctypes.c_long(kernel.number), ctypes.c_int(13), ctypes.byref(raw), ctypes.c_uint(12)
            )
            error = ctypes.get_errno()
            if fd >= 0:
                os.close(fd)
            if fd < 0 and error == errno.ENOENT:
                break
            check(fd >= 0 and time.monotonic() < end)
            time.sleep(0.01)
        p["original_ID_after_owned_group_retirement_ENOENT"] = True
    result.update(
        {
            "GPU_computation": 0,
            "direct_host_file_or_global_runtime_config_changes": 0,
            "source_Secret_DB_or_accounting_changes": 0,
            "successful_policy_attaches": 2,
            "persistent_active_programs_left": 0,
            "boot_after": boot(),
        }
    )
    check(result["boot_after"] == expected_boot)
    return result
