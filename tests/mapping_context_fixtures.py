"""Prospective synthetic39 only; no old Raw rewrite or physical acceptance."""

from gpu_platform_agent import rm_root_free_decode as roots
from test_rm_mapping_context_custody import raw39
from test_rm_root_free_decode import material as parent
from test_rm_task_page_origins import tracescope


def material(scope=None, *, pending=False):
    scope = scope or tracescope()
    root = roots.decode(parent(scope), scope, current=lambda: scope)
    lineage = root.original.original.original.original.original.lineage.original
    return raw39(
        (scope, lineage.files.buffers.graph, lineage.tasks, root.original.original.files),
        pending=pending,
    )
