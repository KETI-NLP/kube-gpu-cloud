"""Original FD import output -> positive SAME void release; not whole return."""

from collections import Counter

from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_rm_dma_map_trace import RMDMAMapTrace, _rows
from gpu_platform_agent.runtime_rm_os_block_trace import RMOSBlockTrace
from gpu_platform_agent.runtime_target_driver_trace import instructions


class RMDMABufImportTrace(RMDMAMapTrace):
    THREAD_VALUE_BYTES = 32

    def __init__(self, current, group_id, level):
        super().__init__(current, group_id, level)
        self.CREATE_FUNCTION = b"nv_dma_import_from_fd\0"
        self.DESTROY_FUNCTION = b"nv_dma_release_dma_buf\0"
        self.scope_pin = self._scope()

    def instructions(self, kind):
        return instructions(
            self.map_fd,
            self.threads_fd,
            self.objects_fd,
            self.group_id,
            self.level,
            kind,
            rm=True,
            rm_dmabuf_import=True,
        )

    def sample_for_import(self, imported):
        from gpu_platform_agent.runtime_rm_dmabuf_import import OwnDMABufImport

        check(type(imported) is OwnDMABufImport and imported.created)
        check(imported.current is self.current and imported.owner == self.owner)
        imported._fresh()
        return self._sample_identity(imported.fd, imported.owner)

    def sample_for_recipient(self, recipient):
        from gpu_platform_agent.runtime_rm_dmabuf_recipient import OwnDMABufRecipient

        check(type(recipient) is OwnDMABufRecipient and recipient.held)
        check(recipient.current is self.current and recipient.owner == self.owner)
        recipient._fresh()
        check(recipient.import_packet is not None and recipient.import_identity is not None)
        pid, tid, fd = recipient.import_identity
        check(pid == recipient.child.pid and tid == pid)
        return self._sample_identity(fd, (pid, tid))

    def _sample_identity(self, fd, creator):
        before = RMOSBlockTrace.sample(self)
        check(before["errors"] == 0 and before["created_entries"] == before["created_returns"])
        rows = _rows(self)
        check(before == RMOSBlockTrace.sample(self) and len(rows) == before["captured_blocks"])
        phases = Counter(row[0] for row in rows.values())
        check(set(phases) <= {1, 2, 3})
        check(
            phases[3] == before["destroy_returns"]
            and phases[2] == before["destroy_entries"] - before["destroy_returns"]
        )
        expected_creator = creator[0] << 32 | creator[1]
        check(
            all(row[1] > 0 and row[2] == fd and row[3] == expected_creator for row in rows.values())
        )
        return {
            **before,
            "profile": "runtime-target-DMA-BUF-import-lifecycle/v1",
            "original_FD_and_creator_matches": len(rows),
            "positive_same_import_release_returns": phases[3],
            "exporter_or_peer_or_whole_return_verified": False,
        }
