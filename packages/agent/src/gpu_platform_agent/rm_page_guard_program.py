"""Opt-in typed page guard sites; original rejection/admission cleanup unchanged.

No pointer export, status forgiveness, replacement allocation or accounting.
The shared OS compiler owns the bounded reasons and public status-only OR.
"""

from gpu_platform_agent.rm_native_graph_program import _GraphResource
from gpu_platform_agent.runtime_rm_os_error_program import _ErrorProgram


class _PageGuardProgram(_GraphResource, _ErrorProgram):
    # Extra fixed site blocks, not an unbounded or caller-selected budget.
    INSTRUCTION_LIMIT = 1024
    branch = _ErrorProgram.branch
    failure = _ErrorProgram.failure
    finish = _ErrorProgram.finish

    def __init__(self, binding, fd, kind, objects_fd):
        _GraphResource.__init__(self, binding)
        self.configure_errors(fd, kind, objects_fd)
