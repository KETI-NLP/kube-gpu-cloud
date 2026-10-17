"""Prospective page/import -> SGT -> DMA graph over ORIGINAL owned maps.

No late pointer association, private structure reads, source reconstruction,
whole-target qualification or accounting. V4 remains unchanged and cannot
decode the explicit SGT DMA kind. Five trace snapshots must match twice.
"""

from contextlib import ExitStack

from gpu_platform_evidence import runtime_rm_imported_resource_graph as wire

from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_rm_imported_sgt import assemble as import_sgt
from gpu_platform_agent.runtime_rm_resource_graph import _DMA, _SGT, _Contiguous, _Import, _System
from gpu_platform_agent.runtime_rm_resource_report import resource
from gpu_platform_agent.runtime_target_driver_trace import instructions


def assemble(snapshots):
    check(type(snapshots) in {list, tuple} and len(snapshots) == 5)
    resources = [resource(mode, snap) for mode, snap in zip(wire.MODES, snapshots, strict=True)]
    bridge = import_sgt([snapshots[3], snapshots[4]])
    page = page_done = sgt = sgt_done = unknown = chain = 0
    for row in snapshots[2][1].values():
        kind = row[7]
        if kind == 0:
            unknown += 1
            continue
        check(kind in {1, 2, 3})
        index = kind - 1 if kind in {1, 2} else 4
        backing = snapshots[index][1].get(row[6] >> 4)
        check(backing is not None and backing[:2] == (row[5], row[6]))
        complete = row[2] == backing[2] == 27
        if kind in {1, 2}:
            page += 1
            page_done += complete
        else:
            sgt += 1
            sgt_done += complete
            if backing[7] == 3:
                imported = snapshots[3][1].get(backing[6] >> 4)
                check(imported is not None and imported[:2] == (backing[5], backing[6]))
                chain += complete and imported[2] == 27
    result = dict(
        profile=wire.PROFILE,
        resources=resources,
        prospective_page_DMA_edges=page,
        positive_unmap_and_same_generation_page_free=page_done,
        prospective_SGT_DMA_edges=sgt,
        positive_unmap_and_same_generation_unregister=sgt_done,
        unresolved_or_preexisting_DMA_inputs=unknown,
        prospective_import_SGT_edges=bridge["prospective_import_SGT_edges"],
        positive_unregister_and_import_release=bridge["positive_unregister_and_import_release"],
        unresolved_SGT_inputs=bridge["unresolved_SGT_inputs"],
        positive_complete_import_SGT_DMA_chains=chain,
        **{k: False for k in wire.FALSE.split()},
    )
    wire.validate(result)
    return result


class RMImportedResourceGraphTrace:
    """Closed five-node order, reverse close, original current/zero-miss."""

    baseline_coverage: list[dict]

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
            for cls in (_System, _Contiguous, _Import, _SGT, _DMA):
                trace = cls(
                    self.current,
                    self.group_id,
                    self.level,
                    thread_bound=self.thread_bound,
                    pages=tuple(self.traces[:2]) if cls is _DMA else None,
                    imported=self.traces[2] if cls is _SGT else None,
                    registered=self.traces[3] if cls is _DMA else None,
                )
                self.traces.append(trace)
                self.stack.callback(trace.close)
                self.stack.enter_context(trace)
            # Public/custody order retains V4's first four slots; SGT is explicit fifth.
            built = self.traces
            self.traces = [built[0], built[1], built[4], built[2], built[3]]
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
        check(self.started and not self.closed and not self.failed)
        try:
            check(self.scope == (self.current, self.group_id, self.level, self.thread_bound))
            check(tuple(self.traces) == self.trace_pins and len(self.traces) == 5)
            rows = []
            for trace in self.traces:
                current = trace.coverage()
                check(current == trace.baseline_coverage)
                rows.extend(current)
            check(len(rows) == len({r["link_id"] for r in rows}) == 20)
            check(len({r["program_id"] for r in rows}) == 20)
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

    def state(self):
        return self.sample()
