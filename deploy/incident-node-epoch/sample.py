"""Inspect an enrolled physical GPU via NVML without creating a CUDA context."""

import ctypes as c
import json
import os
import time
from pathlib import Path


def read_devices(devices, identified):
    result = {uid: {"status": "unavailable", "uptime_seconds": None} for uid in devices}
    try:
        lib = c.CDLL("libnvidia-ml.so.1")
    except OSError:
        return result
    if lib.nvmlInit_v2():
        return result
    try:

        class Uptime(c.Structure):
            _fields_ = [("uptime", c.c_uint)]

        query = getattr(lib, "nvmlDeviceGetGpuUptime_v1", None)
        for uid in devices:
            handle = c.c_void_p()
            if lib.nvmlDeviceGetHandleByUUID(uid.encode(), c.byref(handle)):
                continue
            actual = c.create_string_buffer(96)
            if lib.nvmlDeviceGetUUID(handle, actual, len(actual)) or actual.value.decode() != uid:
                continue
            identified.append(uid)
            v = Uptime()
            rc = query(handle, c.byref(v)) if query else 3
            if rc == 0:
                result[uid] = dict(status="measured", uptime_seconds=v.uptime)
            elif rc == 3:
                result[uid]["status"] = "unsupported"
    finally:
        lib.nvmlShutdown()
    return result


def collect(scope, witness):
    from cgroup_review import sample

    boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    if boot != scope["boot_id"]:
        raise ValueError("NodeBootChanged")
    root = Path("/records/kubepods.slice")
    pods = scope["pod_uids"]

    def read_cgroups():
        try:
            return {pod: sample(root, pod, witness) for pod in pods}
        except (ValueError, OSError):
            return dict.fromkeys(pods, "unavailable")

    started_ns = time.monotonic_ns()
    before = read_cgroups()
    identified = []
    devices = read_devices(scope["device_uuids"], identified)
    after = read_cgroups()
    result = dict(
        boot_id=boot,
        started_ns=started_ns,
        witness_pod_uid=witness,
        pod_cgroups={p: before[p] if before[p] == after[p] else "unavailable" for p in pods},
        devices=devices,
        monotonic_ns=time.monotonic_ns(),
        boottime_ns=time.clock_gettime_ns(time.CLOCK_BOOTTIME),
    )

    if Path("/sample/module.json").is_file():
        result["module_init"] = {
            **json.loads(Path("/sample/module.json").read_bytes()),
            "identified_devices": sorted(identified),
        }
    return result


if __name__ == "__main__":
    import sys

    sys.path.insert(0, "/app")
    scope = json.loads(os.environ["SCOPE"])
    Path("/sample/result.json").write_text(json.dumps(collect(scope, os.environ["POD_UID"])))
