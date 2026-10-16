"""One renderer for validated ORIGINAL live/readonly resource snapshots.

Caller must compare the entire private snapshots and original zero-miss
coverage before/after. This renderer has no I/O/authority or pointer output.
"""

from gpu_platform_evidence import runtime_rm_resource_graph as wire

from gpu_platform_agent.runtime_rm_cleanup_probe import check


def resource(mode, snapshot):
    before, rows, latest = snapshot
    value = {
        **before,
        "profile": wire.RESOURCE,
        "resource_kind": mode,
        "retained_generations": len(rows),
        "reused_generations": len(rows) - len(latest),
        "positive_free_returns": before["destroy_returns"],
        "whole_GPU_return_verified": False,
    }
    wire.validate_resource(value, mode)
    return value


def assemble(snapshots):
    check(type(snapshots) in {list, tuple} and len(snapshots) == 4)
    resources = [
        resource(mode, snapshot) for mode, snapshot in zip(wire.MODES, snapshots, strict=True)
    ]
    pages = [sample[1] for sample in snapshots[:2]]
    edges = complete = unknown = 0
    for row in snapshots[2][1].values():
        if row[7] == 0:
            unknown += 1
            continue
        check(row[7] in {1, 2})
        backing = pages[row[7] - 1].get(row[6] >> 4)
        check(backing is not None and backing[:2] == (row[5], row[6]))
        edges += 1
        complete += row[2] == backing[2] == 27
    result = dict(
        profile=wire.PROFILE,
        resources=resources,
        prospective_page_DMA_edges=edges,
        positive_unmap_and_same_generation_page_free=complete,
        unresolved_or_preexisting_DMA_inputs=unknown,
        **{key: False for key in wire.FALSE.split()},
    )
    wire.validate(result)
    return result
