"""Explicit synthetic kernel metadata port for legacy synthetic proc fixtures.

Keep running the real strict/admission FD contracts on their fake proc tree;
never create pidfds/BPF for invented PIDs. Actual kernel ports have own tests.
"""

from contextlib import contextmanager

from gpu_platform_agent import runtime_gpu_kernel_custody as custody
from gpu_platform_agent import runtime_host_metadata as global_metadata
from gpu_platform_agent import runtime_task_file_census as metadata


def synthetic_host_tables(monkeypatch):
    def tables(pid, inventory, protected, *, remaining):
        return {
            tid: custody.device_descriptors(p, tid, protected, remaining=remaining)
            for p, tid in inventory
            if p == pid
        }

    monkeypatch.setattr(metadata, "host_process_descriptors", tables)

    class SyntheticObservation:
        """TEST-only proc contract adapter, never a kernel/physical witness."""

        def __init__(self, protected):
            self.protected = protected
            self.inventory = custody.host_task_inventory()

        def collect(self):
            result = {}
            for pid, tid in self.inventory:
                try:
                    fds, count = custody.device_descriptors(
                        pid, tid, self.protected, remaining=1048576
                    )
                    vmas, mapped = custody.device_mappings(
                        pid, tid, self.protected, remaining=1048576
                    )
                except FileNotFoundError:
                    custody.check(False)
                result[pid, tid] = global_metadata.Metadata(tuple(fds), tuple(vmas), count, mapped)
            return result

        def finish(self):
            after = custody.host_task_inventory()
            custody.check(
                {k: v[0] for k, v in self.inventory.items()} == {k: v[0] for k, v in after.items()}
            )

        def current(self):
            pass  # Explicit synthetic current port, not a host assertion.

        def _capture(self, _kind):
            raise AssertionError("TEST adapter must not access a kernel iterator")

        def _cut(self):
            raise AssertionError("TEST adapter must not access a kernel table cut")

        @contextmanager
        def _process_target(self, _original):
            raise AssertionError("TEST adapter must not open an original kernel target")
            yield

        def _target_current(self, _target):
            raise AssertionError("TEST adapter must not inspect an original kernel target")

        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

    monkeypatch.setattr(global_metadata, "HostMetadataObservation", SyntheticObservation)
    return SyntheticObservation
