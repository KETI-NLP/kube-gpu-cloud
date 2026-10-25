"""After-cut calls of an originally held process, not a PID snapshot adoption."""

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from gpu_platform_evidence.runtime_gsp_diagnostic import (
    CLIENT_STORAGE_MODE,
    ROOT_FREE_MODE,
    VMA_CONTEXT_MODE,
    VMA_CUSTODY_MODE,
    VMA_JOINT_MODE,
)
from gpu_platform_evidence.runtime_task_process_window import (
    DERIVED_LINEAGE_PROFILE,
    LARGE_LINEAGE_PROFILE,
    LINEAGE_PROFILE,
    window,
)

from gpu_platform_agent import rm_task_file_decode as combined
from gpu_platform_agent import rm_task_lineage_decode as lineage
from gpu_platform_agent.runtime_rm_cleanup_probe import check

if TYPE_CHECKING:
    from gpu_platform_agent.rm_allocation_inventory import Descriptor
    from gpu_platform_agent.rm_root_free_decode import RootObservation
    from gpu_platform_agent.runtime_rm_user_backings import (
        Backing,
        BackingStorage,
        ImportLink,
        ResourceLink,
    )


@dataclass(frozen=True, repr=False)
class ImportLifetime:
    """Same captured generation, NOT FD absence, ownership or delegation closure."""

    invocation: tuple[str, int]
    buffer_generation: tuple[str, int] | None
    file_release_callback_returned: bool | None
    exporter_release_callback_returned: bool | None


@dataclass(frozen=True, repr=False)
class UserView:
    process_sha256: str
    invocations: tuple[tuple[str, int], ...]
    task_generations: tuple[tuple[str, int], ...]
    imports: tuple[combined.Import, ...] = field(repr=False)
    import_lifetimes: tuple[ImportLifetime, ...] = field(default=(), repr=False)
    complete_FD_VMA_history: bool = field(default=False, init=False)
    delegation_closed: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


@dataclass(frozen=True, repr=False)
class RootUserView(UserView):
    """Observed after-cut Root calls, NOT live-client or resource ownership."""

    root_observations: tuple["RootObservation", ...] = field(default=(), repr=False)
    backing_observations: tuple["Backing", ...] = field(default=(), repr=False)
    allocation_attempts: tuple["Descriptor", ...] = field(default=(), repr=False)
    native_unresolved: tuple[tuple[int, str], ...] = field(default=(), repr=False)
    resource_observations: tuple["ResourceLink", ...] = field(default=(), repr=False)
    import_observations: tuple["ImportLink", ...] = field(default=(), repr=False)


@dataclass(frozen=True, repr=False)
class VMAUserView(RootUserView):
    vma_observations: tuple = field(default=(), repr=False)
    # Keep the two ORIGINAL decoder domains, including evidence with no
    # observation row (e.g. missing mmap) or no selected user Root. Their
    # ordinal/clock spaces are distinct; never flatten, filter or join them.
    vma_mmap_unresolved: tuple = field(default=(), repr=False)
    vma_callback_unresolved: tuple = field(default=(), repr=False)


@dataclass(frozen=True, repr=False)
class JointVMAUserView(RootUserView):
    vma_observations: tuple = field(default=(), repr=False)
    mmap_unresolved: tuple = field(default=(), repr=False)
    joint_unresolved: tuple = field(default=(), repr=False)


@dataclass(frozen=True, repr=False)
class MappingContextUserView(JointVMAUserView):
    mapping_contexts: tuple = field(default=(), repr=False)
    mapping_links: tuple = field(default=(), repr=False)
    context_unresolved: tuple = field(default=(), repr=False)
    mapping_ancestry: tuple = field(default=(), repr=False)


@dataclass(frozen=True, repr=False)
class ClientStorageUserView(MappingContextUserView):
    # Exact original objects, selected only through their held-user Root.
    # Missing storage does not establish retirement or a complete resource set.
    client_storage: tuple = field(default=(), repr=False)
    storage_unobserved_roots: tuple = field(default=(), repr=False)
    # Full backing aliases may belong to foreign/pre-cut Roots. Keep their
    # original storage as well; filtering user Roots cannot discharge an alias.
    backing_storage: tuple["BackingStorage", ...] = field(default=(), repr=False)


def _roots(inventory, selected, root_inventory):
    from gpu_platform_agent import rm_root_free_decode as roots

    check(type(root_inventory) is roots.Inventory)
    # An equal second decode (even of identical bytes) is not the original
    # typed lineage passed through this retain. Equal epoch/ordinal/PID labels
    # alone cannot adopt another decode into this original graph.
    context = root_inventory.original
    policy = context.original.original.original
    check(policy.original.lineage is inventory)
    check(type(root_inventory.roots) is tuple)
    check(all(type(r) is roots.RootObservation for r in root_inventory.roots))
    original_roots = {r.invocation: r for r in context.roots}
    expected = set(original_roots)
    check(len(expected) == len(context.roots) == len(root_inventory.roots))
    check({r.invocation for r in root_inventory.roots} == expected)
    bindings = {i.invocation: i.task_generation for i in inventory.tasks.invocations}
    result = []
    for root in root_inventory.roots:
        check(type(root) is roots.RootObservation and type(root.lineage) is roots.RootLineage)
        check(root.lineage.invoking_task_generation == bindings[root.invocation])
        original = original_roots[root.invocation]
        check(root.source_private_generation == original.source_private_generation)
        check(root.client_private_generation == original.clientOSInfo_private_generation)
        check(
            root.lineage.invoking_task_start_boottime_ns == original.invoking_task_start_boottime_ns
        )
        if root.invocation in selected:
            # Keep the original observation object, including missing/failed
            # retirement and every unresolved reason. Never manufacture a Root
            # from an imported file, cached ProcID or a matching Root handle.
            result.append(root)
    return tuple(result)


def _import_lifetimes(inventory, imports):
    # Do not join by numeric FD/inode/ordinal alone or by the importing task.
    # A selected user may import another task's observed original file. Missing
    # birth remains unresolved, and the two final callbacks remain distinct.
    files = {row.generation: row for row in inventory.files.files}
    buffers = {row.generation: row for row in inventory.files.buffers.buffers}
    check(len(files) == len(inventory.files.files))
    check(len(buffers) == len(inventory.files.buffers.buffers) and files.keys() == buffers.keys())
    result = []
    for imported in imports:
        generation = imported.buffer_generation
        if generation is None:
            result.append(ImportLifetime(imported.invocation, None, None, None))
            continue
        check(generation in files and generation in buffers)
        file = files[generation].file_release_callback_returned
        exporter = buffers[generation].release_callback_returned
        check(type(file) is bool and type(exporter) is bool)
        check(not exporter or file)
        result.append(ImportLifetime(imported.invocation, generation, file, exporter))
    return tuple(result)


def select(
    inventory,
    cut,
    process,
    process_sha256,
    *,
    root_inventory=None,
    vma_inventory=None,
    storage_inventory=None,
):
    """Internal pure derivation; caller MUST hold original pidfd throughout read."""
    check(type(inventory) in {combined.Inventory, lineage.Inventory, lineage.LargeInventory})
    window(cut)
    check(cut["mode"] == CLIENT_STORAGE_MODE or storage_inventory is None)
    descendant_mode = cut["profile"] in {
        LINEAGE_PROFILE,
        LARGE_LINEAGE_PROFILE,
        DERIVED_LINEAGE_PROFILE,
    }
    check(
        (cut["profile"], type(inventory))
        in {
            (LINEAGE_PROFILE, lineage.Inventory),
            (LARGE_LINEAGE_PROFILE, lineage.LargeInventory),
            (DERIVED_LINEAGE_PROFILE, lineage.LargeInventory),
            ("original-task-process-window/v1", combined.Inventory),
        }
    )
    check(type(process) is dict and type(process["pid"]) is int and process["pid"] > 1)
    check(inventory.files.buffers.worker == cut["observer_worker"])
    check(inventory.files.buffers.worker_start_ticks == cut["observer_start_ticks"])
    check(len(inventory.tasks.tasks) >= cut["task_count"])
    calls = inventory.tasks.allocations.native.calls
    count = cut["native_calls"]
    check(len(calls) >= count)
    check(all(c.end <= cut["native_clock"] for c in calls[:count]))
    check(all(c.begin > cut["native_clock"] for c in calls[count:]))
    if descendant_mode:
        origin = cut["origin_task"]
        check(origin["worker"] == process["pid"] << 32 | process["pid"])
        task = inventory.tasks.tasks[origin["ordinal"] - 1]
        check(
            (task.worker, task.start_boottime_ns) == (origin["worker"], origin["start_boottime_ns"])
        )
        owned = {origin["ordinal"]}
        for ordinal, parent in enumerate(inventory.initiators, 1):
            if parent in owned:
                owned.add(ordinal)
        tokens = {
            i.invocation for i in inventory.tasks.invocations if i.task_generation[1] in owned
        }
        selected = {c.token for c in calls[count:] if c.token in tokens}
    else:
        selected = {c.token for c in calls[count:] if c.worker >> 32 == process["pid"]}
    bindings = tuple(i for i in inventory.tasks.invocations if i.invocation in selected)
    check(len(bindings) == len(selected))
    imports = tuple(i for i in inventory.imports if i.invocation in selected)
    values = (
        process_sha256,
        tuple(i.invocation for i in bindings),
        tuple(sorted({i.task_generation for i in bindings})),
        imports,
        _import_lifetimes(inventory, imports),
    )
    if cut["mode"] in {
        ROOT_FREE_MODE,
        VMA_CUSTODY_MODE,
        VMA_JOINT_MODE,
        VMA_CONTEXT_MODE,
        CLIENT_STORAGE_MODE,
    }:
        # The explicitly declared Root mode cannot silently drop its original
        # typed provenance or accept an independently reconstructed lineage.
        roots = _roots(inventory, selected, root_inventory)
        from gpu_platform_agent.runtime_rm_user_backings import derive

        policy = root_inventory.original.original.original.original
        backings, attempts, unresolved, resources, observed_imports = derive(
            inventory, policy.allocations, root_inventory.roots, selected, count
        )
        all_values = (*values, roots, backings, attempts, unresolved, resources, observed_imports)
        if cut["mode"] in {VMA_CUSTODY_MODE, VMA_JOINT_MODE, VMA_CONTEXT_MODE, CLIENT_STORAGE_MODE}:
            from gpu_platform_agent import rm_mapping_context_custody_decode as context
            from gpu_platform_agent import rm_vma_custody_decode as vma
            from gpu_platform_agent.runtime_rm_user_vmas import derive as vma_derive
            from gpu_platform_agent.runtime_rm_user_vmas import mapping_ancestry

            expected = (
                context.Inventory
                if cut["mode"] in {VMA_CONTEXT_MODE, CLIENT_STORAGE_MODE}
                else vma.JointInventory
                if cut["mode"] == VMA_JOINT_MODE
                else vma.Inventory
            )
            check(type(vma_inventory) is expected)
            observations = vma_derive(vma_inventory, root_inventory, roots)
            if cut["mode"] in {VMA_CONTEXT_MODE, CLIENT_STORAGE_MODE}:
                mapping_values = (
                    *all_values,
                    observations,
                    vma_inventory.mmaps.unresolved,
                    vma_inventory.joint.joint_unresolved,
                    vma_inventory.mapping.original_contexts.attempts,
                    vma_inventory.mapping.links,
                    vma_inventory.mapping.original_contexts.unresolved,
                    mapping_ancestry(vma_inventory, observations, resources),
                )
                if cut["mode"] == CLIENT_STORAGE_MODE:
                    from gpu_platform_agent import rm_client_storage_decode as storage
                    from gpu_platform_agent.runtime_rm_user_backings import storage_lifetimes

                    check(type(storage_inventory) is storage.Inventory)
                    check(storage_inventory.original is vma_inventory)
                    check(type(storage_inventory.storage) is tuple)
                    check(type(storage_inventory.unobserved_roots) is tuple)
                    root_ids = {id(r) for r in root_inventory.roots}
                    check(all(type(r) is storage.Storage for r in storage_inventory.storage))
                    check(all(id(r.original_Root) in root_ids for r in storage_inventory.storage))
                    check(all(id(r) in root_ids for r in storage_inventory.unobserved_roots))
                    selected_ids = {id(r) for r in roots}
                    return ClientStorageUserView(
                        *mapping_values,
                        tuple(
                            r
                            for r in storage_inventory.storage
                            if id(r.original_Root) in selected_ids
                        ),
                        tuple(
                            r for r in storage_inventory.unobserved_roots if id(r) in selected_ids
                        ),
                        storage_lifetimes(storage_inventory, root_inventory, backings),
                    )
                return MappingContextUserView(*mapping_values)
            if cut["mode"] == VMA_JOINT_MODE:
                return JointVMAUserView(
                    *all_values,
                    observations,
                    vma_inventory.mmaps.unresolved,
                    vma_inventory.joint.joint_unresolved,
                )
            return VMAUserView(
                *all_values,
                observations,
                vma_inventory.mmaps.unresolved,
                vma_inventory.callbacks.unresolved,
            )
        check(vma_inventory is None)
        return RootUserView(*all_values)
    check(root_inventory is vma_inventory is None)
    return UserView(*values)
