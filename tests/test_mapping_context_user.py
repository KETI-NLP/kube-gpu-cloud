"""Same decoded object graph, not source or physical allocation authority."""

from copy import deepcopy
from dataclasses import replace

import pytest
from gpu_platform_agent import rm_mapping_context_custody_decode as decode
from gpu_platform_agent import runtime_rm_user_tasks as users
from gpu_platform_evidence.runtime_gsp_diagnostic import VMA_CONTEXT_MODE
from test_rm_mapping_context_custody import raw39
from test_rm_mapping_context_decode import components as components
from test_user_root_selection import cut


def selected(observed, count=0):
    root = observed.original
    lineage = root.original.original.original.original.original.lineage
    return users.select(
        lineage,
        cut(count) | dict(mode=VMA_CONTEXT_MODE),
        dict(pid=200),
        "a" * 64,
        root_inventory=root,
        vma_inventory=observed,
    )


@pytest.mark.parametrize("pending", [False, True])
@pytest.mark.parametrize("count", [0, 4])
def test_original_context_domains_remain_diagnostic_even_with_empty_user_cut(
    components, pending, count
):
    observed = decode.decode(
        raw39(components, pending=pending), components[0], current=lambda: components[0]
    )
    view = selected(observed, count)
    assert type(view) is users.MappingContextUserView
    assert view.mapping_contexts is observed.mapping.original_contexts.attempts
    assert view.mapping_links is observed.mapping.links
    assert view.context_unresolved is observed.mapping.original_contexts.unresolved
    assert view.mmap_unresolved is observed.mmaps.unresolved
    assert view.joint_unresolved is observed.joint.joint_unresolved
    assert view.mapping_links[0].original_mmap is view.vma_observations[0].original
    assert view.mapping_links[0].mapping_context_link_observed is (not pending)
    assert not view.physical_authority and not view.accounting_eligible


@pytest.mark.parametrize(
    "which", ["graph", "task", "files", "attempt", "context-link", "mmap-link"]
)
def test_equal_foreign_context_component_cannot_replace_enclosing_original(components, which):
    observed = decode.decode(raw39(components), components[0], current=lambda: components[0])
    mapping = observed.mapping
    contexts = mapping.original_contexts
    if which in {"graph", "task", "files"}:
        field = {"graph": "original_graph", "task": "original_tasks", "files": "original_files"}[
            which
        ]
        contexts = replace(contexts, **{field: deepcopy(getattr(contexts, field))})
    elif which == "attempt":
        contexts = replace(
            contexts,
            attempts=(
                replace(
                    contexts.attempts[0], original_task=deepcopy(contexts.attempts[0].original_task)
                ),
            ),
        )
    else:
        field = "original_context" if which == "context-link" else "original_mmap"
        link = mapping.links[0]
        mapping = replace(
            mapping, links=(replace(link, **{field: deepcopy(getattr(link, field))}),)
        )
    changed = replace(observed, mapping=replace(mapping, original_contexts=contexts))
    with pytest.raises(ValueError):
        selected(changed)
