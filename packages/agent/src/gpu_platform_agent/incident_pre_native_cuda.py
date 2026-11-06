"""Fixed own-context CUDA child for the distinct same-boot pre-native profile."""

import ctypes as c
import os
import sys
import threading
import time

from gpu_platform_evidence import canonical
from gpu_platform_evidence import incident_pre_native as contract
from gpu_platform_evidence.node_observation import require

from gpu_platform_agent import incident_maintenance as host
from gpu_platform_agent.incident_cuda_probe import arm_parent_death, exercise
from gpu_platform_agent.runtime_gpu_driver import _library_sha256
from gpu_platform_agent.strict_json import decode_json


def worker(fd, binding):
    contract.scope(binding)
    require(os.getuid() == os.getgid() == 0)
    require(host.snapshot_devices(binding["device_uuids"]) == binding["host"])
    os.lseek(fd, 0, os.SEEK_SET)
    require(_library_sha256(fd) == binding["library_sha256"])
    owner, deadline = (os.getpid(), threading.get_native_id()), time.monotonic() + 40

    def current():
        require(owner == (os.getpid(), threading.get_native_id()) and time.monotonic() < deadline)
        require(
            host._read("/proc/sys/kernel/random/boot_id", 64).decode().strip() == binding["boot_id"]
        )

    current()
    library = c.CDLL(f"/proc/self/fd/{fd}", mode=os.RTLD_NOW | os.RTLD_LOCAL)
    require(type(library) is c.CDLL)
    value = exercise(library, contract.driver_binding(binding), current)
    require(host.snapshot_devices(binding["device_uuids"]) == binding["host"])
    os.lseek(fd, 0, os.SEEK_SET)
    require(_library_sha256(fd) == binding["library_sha256"])
    current()
    return contract.driver.result(value, contract.driver_binding(binding))


def main():
    require(len(sys.argv) == 2 and sys.argv[1].isascii() and sys.argv[1].isdigit())
    raw = sys.stdin.buffer.read(contract.MAX_BYTES + 1)
    require(len(raw) <= contract.MAX_BYTES)
    body = decode_json(raw, "pre-native CUDA child")
    arm_parent_death(body["parent_pid"])
    sys.stdout.buffer.write(canonical(worker(int(sys.argv[1]), body["binding"])))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        sys.stderr.write("IncidentPreNativeProbeFailed\n")
        raise SystemExit(1) from None
