"""Explicit opt-in file identity profile, original actor/process/native seal."""

from gpu_platform_agent import rm_file_custody_program as program
from gpu_platform_agent.rm_buffer_custody_capture import _BufferCapture
from gpu_platform_agent.rm_buffer_custody_trace import _BufferTrace
from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_rm_export_private import _public_layout


class _FileTrace(_BufferTrace):
    SHAPES = (*_BufferTrace.SHAPES, (1, 8, 8, 1024, 0), (2, 4, 4, 1025, 0))
    PROGRAM = program
    SYMBOLS = dict(_BufferTrace.SYMBOLS, **{"file-release": b"dma_buf_file_release\0"})


class _FileCapture(_BufferCapture):
    MODE = program.MODE
    EVENTS = (*_BufferCapture.EVENTS, "file-release")

    def _trace_type(self):
        return _FileTrace

    def _prepare(self):
        check(_public_layout(self._current, file_identity=True) == (232, 8, 184))
