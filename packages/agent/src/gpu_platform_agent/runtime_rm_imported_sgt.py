"""Observe original public import -> SGT registration generations.

nv_register_sgt output and import_priv arguments are opaque identities. Only
the public output slot is read, never driver structures. A live original import
stamp is captured at registration ENTRY and rechecked at RETURN. No late join,
preexisting adoption, DMA/exporter/pool completeness or accounting authority.
This explicit composite is not installed in V4/S1 or the central release path.
"""

from contextlib import ExitStack

from gpu_platform_evidence import runtime_rm_imported_sgt as wire

from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_rm_resource_graph import _SGT, _Import
from gpu_platform_agent.runtime_rm_resource_report import resource
from gpu_platform_agent.runtime_target_driver_trace import instructions


def assemble(snapshots):
    check(type(snapshots) in {list, tuple} and len(snapshots) == 2)
    imported, registered = snapshots
    rows = [resource("rm_dmabuf_import", imported), resource("rm_imported_sgt", registered)]
    edges = complete = unknown = 0
    for row in registered[1].values():
        if row[7] == 0:
            unknown += 1
            continue
        check(row[7] == 3)
        original = imported[1].get(row[6] >> 4)
        check(original is not None and original[:2] == (row[5], row[6]))
        edges += 1
        complete += row[2] == original[2] == 27
    result = dict(
        profile=wire.PROFILE,
        resources=rows,
        prospective_import_SGT_edges=edges,
        positive_unregister_and_import_release=complete,
        unresolved_SGT_inputs=unknown,
        **{k: False for k in wire.FALSE.split()},
    )
    wire.validate(result)
    return result


class RMImportedSGTGraphTrace:
    """Single start, original owned maps, sticky failure and explicit close."""

    def __init__(self, current, group_id, level, *, thread_bound=False):
        check(type(thread_bound) is bool)
        instructions(0, 1, 2, group_id, level, "create-entry", rm=True)
        self.current, self.group_id, self.level = current, group_id, level
        self.thread_bound = thread_bound
        self.scope = (current, group_id, level, thread_bound)
        self.stack, self.traces = ExitStack(), []
        self.trace_pins = None
        self.started = self.failed = self.closed = False

    def __enter__(self):
        check(not self.started and not self.closed)
        self.started = True
        try:
            for cls in (_Import, _SGT):
                trace = cls(
                    self.current,
                    self.group_id,
                    self.level,
                    thread_bound=self.thread_bound,
                    imported=self.traces[0] if cls is _SGT else None,
                )
                self.traces.append(trace)
                self.stack.callback(trace.close)
                self.stack.enter_context(trace)
            self.trace_pins = tuple(self.traces)
        except BaseException:
            self.failed = True
            self.close()
            raise
        return self

    def close(self):
        try:
            self.stack.close()
        finally:
            self.closed = True

    def __exit__(self, *_):
        self.close()

    def coverage(self):
        check(self.started and not self.failed and not self.closed)
        try:
            check(self.scope == (self.current, self.group_id, self.level, self.thread_bound))
            check(tuple(self.traces) == self.trace_pins and len(self.traces) == 2)
            rows = []
            for trace in self.traces:
                coverage = trace.coverage()
                check(coverage == trace.baseline_coverage)
                rows.extend(coverage)
            check(len(rows) == len({r["link_id"] for r in rows}) == 8)
            check(len({r["program_id"] for r in rows}) == 8)
            return rows
        except BaseException:
            self.failed = True
            raise

    def sample(self):
        try:
            before = self.coverage()
            snapshots = [t._history() for t in self.traces]
            result = assemble(snapshots)
            check(snapshots == [t._history() for t in self.traces])
            check(before == self.coverage())
            return result
        except BaseException:
            self.failed = True
            raise
