"""Same-Raw user/reference links, never ownership, backing identity or release.

Keep the existing obligation and ALL its observed aliases, even when their
invoker/client is foreign or before the user cut. Failed/unbound native work
remains unresolved; filtering cannot manufacture complete GPU inventory.
"""

from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING

from gpu_platform_agent import rm_allocation_inventory as allocation
from gpu_platform_agent import rm_buffer_custody_decode as buffer
from gpu_platform_agent import rm_file_custody_decode as file_custody
from gpu_platform_agent import rm_native_graph_decode as graph
from gpu_platform_agent import rm_task_file_decode as combined
from gpu_platform_agent.rm_native_graph_program import KINDS
from gpu_platform_agent.rm_root_free_decode import RootObservation
from gpu_platform_agent.runtime_rm_cleanup_probe import check

if TYPE_CHECKING:
    from gpu_platform_agent.rm_client_storage_decode import Storage


@dataclass(frozen=True, repr=False)
class Reference:
    original: tuple[int, int, int, int, int, int, int | None]
    invoking_task_generation: tuple[str, int]
    client_Root: RootObservation | None = field(repr=False)
    invocation_selected: bool
    created_before_cut: bool
    client_created_before_cut: bool


@dataclass(frozen=True, repr=False)
class FileLifetime:
    birth: combined.Birth = field(repr=False)
    file: file_custody.File = field(repr=False)
    exporter: buffer.Buffer = field(repr=False)
    complete_FD_VMA_history: bool = field(default=False, init=False)
    delegation_closed: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


@dataclass(frozen=True, repr=False)
class ImportLink:
    original: combined.Import = field(repr=False)
    lookup: buffer.Import = field(repr=False)
    lifetime: FileLifetime | None = field(repr=False)
    native_invocation_selected: bool
    backing_origin: tuple[str, int] | None
    backing_selected: bool
    unresolved: tuple[str, ...]
    complete_FD_VMA_history: bool = field(default=False, init=False)
    delegation_closed: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


@dataclass(frozen=True, repr=False)
class Backing:
    obligation: allocation.BackingObligation = field(repr=False)
    references: tuple[Reference, ...] = field(repr=False)
    resources: tuple[graph.TaskResource, ...] = field(default=(), repr=False)
    import_observations: tuple[ImportLink, ...] = field(default=(), repr=False)
    complete_alias_history: bool = field(default=False, init=False)
    backing_identity_verified: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


@dataclass(frozen=True, repr=False)
class ReferenceStorage:
    reference: Reference = field(repr=False)
    storage: "Storage | None" = field(repr=False)
    unresolved: tuple[str, ...]
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


@dataclass(frozen=True, repr=False)
class BackingStorage:
    backing: Backing = field(repr=False)
    references: tuple[ReferenceStorage, ...] = field(repr=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


def storage_lifetimes(inventory, root_inventory, backings):
    """Keep ALL alias Roots, not just Roots selected by the invoking user.

    Only exact objects of this one decoded graph can link. Native reference
    retirement and client storage free are separate observations, neither a
    physical/backing/delegation/firmware completion witness. Missing Roots or
    storage remain explicit; another decode or a matching label cannot fill it.
    """
    from gpu_platform_agent import rm_client_storage_decode as storage
    from gpu_platform_agent import rm_root_free_decode as roots

    check(type(inventory) is storage.Inventory and type(root_inventory) is roots.Inventory)
    check(inventory.original.original is root_inventory)
    check(type(root_inventory.roots) is type(inventory.storage) is tuple)
    check(type(inventory.unobserved_roots) is type(backings) is tuple)
    originals = {id(r): r for r in root_inventory.roots}
    check(len(originals) == len(root_inventory.roots))
    check(all(type(r) is roots.RootObservation for r in originals.values()))
    observed = {}
    for row in inventory.storage:
        check(type(row) is storage.Storage)
        key = id(row.original_Root)
        check(key in originals and key not in observed)
        observed[key] = row
    missing = {id(r) for r in inventory.unobserved_roots}
    check(len(missing) == len(inventory.unobserved_roots))
    check(not missing.intersection(observed) and missing | observed.keys() == originals.keys())
    check(all(type(b) is Backing for b in backings))
    origins = [b.obligation.origin_generation for b in backings]
    check(len(origins) == len(set(origins)))
    result = []
    references = set()
    for backing in backings:
        check(type(backing.references) is tuple)
        linked = []
        for ref in backing.references:
            check(type(ref) is Reference and id(ref) not in references)
            references.add(id(ref))
            root = ref.client_Root
            row = None
            if root is None:
                issues = ("native-client-root-unobserved",)
            else:
                check(id(root) in originals)
                check(root.invocation == (backing.obligation.origin_generation[0], ref.original[1]))
                row = observed.get(id(root))
                issues = ("client-storage-birth-unobserved",) if row is None else row.unresolved
            linked.append(ReferenceStorage(ref, row, issues))
        result.append(BackingStorage(backing, tuple(linked)))
    return tuple(result)


@dataclass(frozen=True, repr=False)
class ResourceLink:
    original: graph.TaskResource = field(repr=False)
    invoking_task_generation: tuple[str, int] | None
    native_invocation_selected: bool | None
    backing_origin: tuple[str, int] | None
    backing_selected: bool
    unresolved: tuple[str, ...]
    complete_FD_VMA_history: bool = field(default=False, init=False)
    backing_identity_verified: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


def _resources(inventory, allocations, selected, backings):
    """Use only the graph INSIDE this original decoded task/file lineage.

    Native-created resources and their typed children retain the same original
    reference origin, including foreign aliases. Task-only/preexisting/failed
    work remains in the full view; never fill missing native edges by task/PID.
    """
    observed = inventory.files.buffers.graph
    check(type(observed) is graph.RoutedInventory)
    check(observed.allocations is inventory.tasks.allocations)
    check(observed.allocations.native is allocations.native)
    owned = allocations.references
    epoch = owned.capture_epoch
    bindings = {i.invocation: i.task_generation for i in inventory.tasks.invocations}
    tasks = {t.generation for t in inventory.tasks.tasks}
    origins = {b.origin_generation for b in allocations.backing_obligations}
    references = {(epoch, r[0]): (epoch, r[3]) for r in owned.references}
    chosen = {b.obligation.origin_generation for b in backings}
    parents: dict[tuple[str, tuple[str, int]], graph.TaskResource] = {}
    links = []
    for row in observed.resources:
        check(type(row) is graph.TaskResource and row.kind in KINDS)
        check(row.generation[0] == epoch and 1 <= row.generation[1] <= 1024)
        check(type(row.native_release_observed) is bool)
        key = row.kind, row.generation
        check(key not in parents)
        if row.parent_kind is None:
            check(row.parent_generation is None)
            if row.kind in {"SGT", "DMA"}:
                check(row.invocation is row.task_generation is None)
        else:
            allowed = {"SGT": {"import"}, "DMA": {"system-pages", "contiguous-pages", "SGT"}}
            check(row.parent_kind in allowed.get(row.kind, set()))
            parent = parents.get((row.parent_kind, row.parent_generation))
            check(parent is not None)
            assert parent is not None
            check(
                row.invocation == parent.invocation
                and row.task_generation == parent.task_generation
            )
        parents[key] = row
        origin = None
        extra = []
        if row.invocation is None:
            check(row.task_generation is None or row.task_generation in tasks)
            task, picked = row.task_generation, None
            extra.append("resource-has-no-original-native-invocation")
        else:
            check(row.invocation in bindings and row.task_generation is None)
            task, picked = bindings[row.invocation], row.invocation in selected
            reference_origin = references.get(row.invocation)
            if reference_origin is None:
                extra.append("resource-has-no-established-native-reference")
            elif reference_origin not in origins:
                extra.append("native-reference-has-no-classified-backing-obligation")
            else:
                origin = reference_origin
        links.append(
            ResourceLink(row, task, picked, origin, origin in chosen, (*row.unresolved, *extra))
        )
    # Empty/missing callbacks never retire or discharge an original obligation.
    result = tuple(
        replace(
            b,
            resources=tuple(
                link.original
                for link in links
                if link.backing_origin == b.obligation.origin_generation
            ),
        )
        for b in backings
    )
    return result, tuple(links)


def _imports(inventory, allocations, selected, backings, resources):
    """All original lookups, NOT just the user's calls or guessed late births.

    One captured file generation can be shared by multiple native origins.
    Reuse its lifetime node, but never merge those backing obligations or
    infer complete FD/VMA/delegation closure from either final callback.
    """
    epoch = allocations.references.capture_epoch
    bindings = {i.invocation: i.task_generation for i in inventory.tasks.invocations}
    tasks = {t.generation for t in inventory.tasks.tasks}
    files = {r.generation: r for r in inventory.files.files}
    buffers = {r.generation: r for r in inventory.files.buffers.buffers}
    births = {r.buffer_generation: r for r in inventory.births}
    check(len(files) == len(inventory.files.files))
    check(len(buffers) == len(inventory.files.buffers.buffers))
    check(len(births) == len(inventory.births) and files.keys() == buffers.keys() == births.keys())
    lifetimes: dict[tuple[str, int], FileLifetime] = {}
    for generation, row in files.items():
        born, exported = births[generation], buffers[generation]
        check(type(row) is file_custody.File and type(exported) is buffer.Buffer)
        check(
            type(born) is combined.Birth
            and generation[0] == epoch
            and born.task_generation in tasks
        )
        check(
            type(row.file_release_callback_returned) is bool
            and type(exported.release_callback_returned) is bool
        )
        check(not exported.release_callback_returned or row.file_release_callback_returned)
        lifetimes[generation] = FileLifetime(born, row, exported)
    getters = {r.invocation: r for r in inventory.files.buffers.imports}
    check(len(getters) == len(inventory.files.buffers.imports))
    imports = {r.invocation: r for r in inventory.imports}
    check(len(imports) == len(inventory.imports) and imports.keys() == getters.keys())
    origins = {b.origin_generation for b in allocations.backing_obligations}
    references = {(epoch, r[0]): (epoch, r[3]) for r in allocations.references.references}
    chosen = {b.obligation.origin_generation for b in backings}
    links = []
    for row in inventory.imports:
        check(type(row) is combined.Import and row.invocation in bindings)
        getter = getters[row.invocation]
        check(type(getter) is buffer.Import and row.buffer_generation == getter.buffer_generation)
        check(
            row.task_generation == bindings[row.invocation] and type(row.same_creator_task) is bool
        )
        generation = row.buffer_generation
        lifetime = None
        if generation is not None:
            check(generation in lifetimes)
            lifetime = lifetimes[generation]
        check(
            row.same_creator_task
            == (lifetime is not None and lifetime.birth.task_generation == row.task_generation)
        )
        origin = references.get(row.invocation)
        issues = list(getter.unresolved)
        if origin is None:
            issues.append("import-has-no-established-native-reference")
        elif origin not in origins:
            origin = None
            issues.append("native-reference-has-no-classified-backing-obligation")
        links.append(
            ImportLink(
                row,
                getter,
                lifetime,
                row.invocation in selected,
                origin,
                origin in chosen,
                tuple(issues),
            )
        )
    by_call = {link.original.invocation: link for link in links}
    for resource in resources:
        if resource.original.kind == "import":
            check(resource.original.invocation in by_call)
            check(resource.backing_origin == by_call[resource.original.invocation].backing_origin)
    result = tuple(
        replace(
            b,
            import_observations=tuple(
                link for link in links if link.backing_origin == b.obligation.origin_generation
            ),
        )
        for b in backings
    )
    return result, tuple(links)


def derive(inventory, allocations, roots, selected, count):
    """Internal: caller already checked the original Root/lineage graph identity.

    Use its copied-policy refined replay, not the legacy compatibility replay
    or a separately decoded batch. Never query a PID/handle or rebuild a source.
    """
    check(type(allocations) is allocation.Inventory)
    check(allocations.native is inventory.tasks.allocations.native)
    owned = allocations.references
    epoch = owned.capture_epoch
    bindings = {i.invocation: i.task_generation for i in inventory.tasks.invocations}
    check(len(bindings) == len(allocations.native.calls))
    check(set(bindings) == {c.token for c in allocations.native.calls})
    check(selected <= bindings.keys())
    root_map = {r.invocation: r for r in roots}
    check(len(root_map) == len(roots))
    clients = {(epoch, c[0]) for c in owned.clients}
    selected_clients = clients & selected & root_map.keys()
    refs = owned.references
    check(len({r[0] for r in refs}) == len(refs))
    seeds = {r[3] for r in refs if (epoch, r[0]) in selected or (epoch, r[1]) in selected_clients}
    check(
        len({b.origin_generation for b in allocations.backing_obligations})
        == len(allocations.backing_obligations)
    )
    result = []
    for obligation in allocations.backing_obligations:
        check(obligation.origin_generation[0] == epoch)
        aliases = tuple(r for r in refs if r[3] == obligation.origin_generation[1])
        check(tuple((r[0], r[5], r[6]) for r in aliases) == obligation.reference_intervals)
        check(all(r[4] == obligation.class_id for r in aliases))
        if obligation.origin_generation[1] not in seeds:
            continue
        linked = []
        for ref in aliases:
            token = (epoch, ref[0])
            client = (epoch, ref[1])
            check(token in bindings and client in clients)
            linked.append(
                Reference(
                    ref,
                    bindings[token],
                    root_map.get(client),
                    token in selected,
                    ref[0] <= count,
                    ref[1] <= count,
                )
            )
        result.append(Backing(obligation, tuple(linked)))
    attempts = tuple(d for d in allocations.descriptors if d.invocation in selected)
    # Keep the WHOLE native unresolved list. A failed/unbound invocation may
    # have no reference/origin; absence of an obligation is not clean release.
    backings, resources = _resources(inventory, allocations, selected, result)
    backings, imports = _imports(inventory, allocations, selected, backings, resources)
    return backings, attempts, owned.unresolved, resources, imports
