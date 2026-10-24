"""Same original41 Root objects and held-user cut; never retirement authority."""

from copy import deepcopy
from dataclasses import replace

import pytest
from client_storage_fixtures import material
from gpu_platform_agent import rm_client_storage_decode as storage
from gpu_platform_agent import runtime_rm_user_tasks as users
from gpu_platform_evidence.runtime_gsp_diagnostic import VMA_CONTEXT_MODE
from test_rm_task_page_origins import tracescope
from test_user_root_selection import cut


def selected(observed, count=0, **overrides):
    mapping = observed.original
    root = mapping.original
    lineage = root.original.original.original.original.original.lineage
    return users.select(
        lineage,
        cut(count) | dict(mode=storage.MODE),
        dict(pid=200),
        "a" * 64,
        **(
            dict(root_inventory=root, vma_inventory=mapping, storage_inventory=observed) | overrides
        ),
    )


@pytest.mark.parametrize("phase", [0, 1, 3, 7])
@pytest.mark.parametrize("count", [0, 4])
def test_same_Root_storage_objects_selected_after_cut_without_completion_inference(phase, count):
    scope = tracescope()
    observed = storage.decode(material(scope, phase=phase), scope, current=lambda: scope)
    view = selected(observed, count)
    assert type(view) is users.ClientStorageUserView
    assert view.mapping_contexts is observed.original.mapping.original_contexts.attempts
    assert view.mapping_links is observed.original.mapping.links
    assert view.client_storage == (observed.storage if count == 0 else ())
    assert view.storage_unobserved_roots == (observed.unobserved_roots if count == 0 else ())
    assert all(
        any(r.original_Root is original for original in view.root_observations)
        for r in view.client_storage
    )
    assert not view.physical_authority and not view.accounting_eligible
    assert not view.complete_FD_VMA_history and not view.delegation_closed
    assert all(
        not r.native_references_retired
        and not r.firmware_completion_verified
        and not r.physical_authority
        and not r.accounting_eligible
        for r in view.client_storage
    )


@pytest.mark.parametrize("fault", ["missing", "foreign-mapping", "foreign-root", "foreign-storage"])
def test_no_equal_second_decode_or_missing_storage_can_enter_original_graph(fault):
    scope = tracescope()
    observed = storage.decode(material(scope), scope, current=lambda: scope)
    if fault == "missing":
        changed = None
    elif fault == "foreign-mapping":
        changed = replace(observed, original=deepcopy(observed.original))
    elif fault == "foreign-root":
        changed = replace(
            observed,
            storage=(
                replace(
                    observed.storage[0], original_Root=deepcopy(observed.storage[0].original_Root)
                ),
            ),
        )
    else:
        changed = storage.decode(material(scope), scope, current=lambda: scope)
    with pytest.raises(ValueError):
        selected(observed, storage_inventory=changed)


def test_old39_cannot_gain_storage_by_receiving_new_inventory():
    scope = tracescope()
    observed = storage.decode(material(scope), scope, current=lambda: scope)
    from test_mapping_context_user import selected as old_selected

    assert type(old_selected(observed.original)) is users.MappingContextUserView
    root = observed.original.original
    lineage = root.original.original.original.original.original.lineage
    with pytest.raises(ValueError):
        users.select(
            lineage,
            cut(0) | dict(mode=VMA_CONTEXT_MODE),
            dict(pid=200),
            "a" * 64,
            root_inventory=root,
            vma_inventory=observed.original,
            storage_inventory=observed,
        )
