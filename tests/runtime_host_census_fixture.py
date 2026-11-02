"""Explicit synthetic kernel metadata port for legacy synthetic proc fixtures.

Keep running the real strict/admission FD contracts on their fake proc tree;
never create pidfds/BPF for invented PIDs. Actual kernel ports have own tests.
"""

from gpu_platform_agent import runtime_gpu_kernel_custody as custody
from gpu_platform_agent import runtime_task_file_census as metadata


def synthetic_host_tables(monkeypatch):
    def tables(pid, inventory, protected, *, remaining):
        return {
            tid: custody.device_descriptors(p, tid, protected, remaining=remaining)
            for p, tid in inventory
            if p == pid
        }

    monkeypatch.setattr(metadata, "host_process_descriptors", tables)
