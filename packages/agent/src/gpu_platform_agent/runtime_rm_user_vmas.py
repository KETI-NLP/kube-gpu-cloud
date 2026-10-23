"""Original NVFP file observations alongside a user Root/backing view.

NEVER join NVFP ordinals to DMA-BUF file ordinals or allocation obligations.
Matching Root file lineage is diagnostic, not a mapping-to-backing identity.
"""

from dataclasses import dataclass, field

from gpu_platform_agent import rm_mapping_context_custody_decode as context
from gpu_platform_agent import rm_mapping_context_decode as mapping
from gpu_platform_agent import rm_vma_custody_decode as vma
from gpu_platform_agent import rm_vma_joint_decode as joint
from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_rm_user_backings import ResourceLink


@dataclass(frozen=True, repr=False)
class Observation:
    kind: str
    original: object = field(repr=False)
    original_file: object = field(repr=False)
    root_observations: tuple = field(repr=False)
    selected_root_observations: tuple = field(repr=False)
    unresolved: tuple[str, ...]
    mapping_backing_identity_verified: bool = field(default=False, init=False)
    complete_FD_VMA_history: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


@dataclass(frozen=True, repr=False, eq=False)
class MappingAncestry:
    """An observed attempt's original context ancestry, NOT a live child/backing.

    Pending/null dup, close and public VMA free retain ancestry without proving
    installation, resource ownership, complete backing lifetime or GPU release.
    Original observations/uncertainties and cut-sensitive resource links stay
    separate objects; no ordinal/file matching can replace a missing parent.
    """

    original_observation: Observation = field(repr=False)
    original_mapping_link: mapping.MappingLink | None = field(repr=False)
    original_resource_observation: ResourceLink | None = field(repr=False)
    unresolved: tuple[str, ...]
    mapping_backing_identity_verified: bool = field(default=False, init=False)
    complete_FD_VMA_history: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


def mapping_ancestry(observed, observations, resources):
    """After derive(), connect SAME-call observations and original resource view.

    Follow exact decoder object references only, never compare independent
    mmap/context/joint clocks. Scratch state is bounded to this pure call and
    cannot authenticate Raw/COMMIT, survive restart or authorize settlement.
    """
    check(type(observed) is context.Inventory)
    check(observed.joint.original is observed.mmaps)
    check(observed.mapping.original_mmaps is observed.mmaps)
    originals = observed.mapping.original_contexts.original_graph.resources
    check(type(resources) is tuple and len(resources) == len(originals))
    by_resource = {}
    for row, original in zip(resources, originals, strict=True):
        check(type(row) is ResourceLink and row.original is original)
        check(id(original) not in by_resource)
        by_resource[id(original)] = row

    lanes = (
        ("mmap", observed.mmaps.attempts),
        ("callback", observed.joint.callbacks),
        ("dup", observed.joint.duplications),
        ("free", observed.joint.retirements),
    )
    nodes = tuple((kind, row) for kind, rows in lanes for row in rows)
    owned = {id(row): row for _, row in nodes}
    check(len(owned) == len(nodes) <= 4 * 64)
    origins = {
        id(row): ("open" if kind == "callback" else kind, index)
        for kind, rows in lanes
        for index, row in enumerate(rows, 1)
        if kind != "free"
    }
    check(type(observations) is tuple and len(observations) == len(nodes))
    resolved: dict[int, mapping.MappingLink | None] = {}
    check(len(observed.mapping.links) == len(observed.mmaps.attempts))
    for row, link in zip(observed.mmaps.attempts, observed.mapping.links, strict=True):
        check(type(link) is mapping.MappingLink and link.original_mmap is row)
        resolved[id(row)] = link
    parents = {}
    for kind, row in nodes:
        if kind == "mmap":
            continue
        check(
            type(row)
            is {"callback": joint.Callback, "dup": joint.Duplication, "free": joint.Retirement}[
                kind
            ]
        )
        parent = row.original_parent if kind == "dup" else row.original
        check(parent is not None or kind == "callback")
        if parent is not None:
            check(id(parent) in owned and owned[id(parent)] is parent)
            check(type(parent) is not joint.Retirement)
            check(parent.original_file is row.original_file)
            check(type(parent) is not joint.Callback or parent.event == "open")
            origin = row.parent_origin if kind == "dup" else row.origin
            check(origin == origins[id(parent)])
        parents[id(row)] = parent
        secondary = (
            row.opened_by
            if kind == "callback"
            else row.parent_open
            if kind == "dup"
            else row.original_close
        )
        if secondary is not None:
            check(type(secondary) is joint.Callback)
            check(owned.get(id(secondary)) is secondary)
            check(secondary.original_file is row.original_file)
            check(secondary.event == ("close" if kind == "free" else "open"))
            check(secondary is parent or secondary.original is parent)

    result = []
    for observation, (kind, original) in zip(observations, nodes, strict=True):
        check(type(observation) is Observation and observation.kind == kind)
        check(
            observation.original is original and observation.original_file is original.original_file
        )
        node = original
        path: set[int] = set()
        while id(node) not in resolved:
            key = id(node)
            check(key in owned and key not in path)
            path.add(key)
            parent = parents[key]
            if parent is None:
                link = None
                break
            node = parent
        else:
            link = resolved[id(node)]
        for key in path:
            resolved[key] = link
        resource = None
        issues = []
        if link is None:
            issues.append("original-mmap-ancestry-unobserved")
        elif link.original_context is None:
            issues.append("original-mapping-context-unobserved")
        else:
            if not link.mapping_context_link_observed:
                issues.append("original-mmap-return-not-successful-or-unobserved")
            original_resource = link.original_context.original_resource
            if original_resource is None:
                issues.append("mapping-context-resource-unobserved")
            else:
                check(id(original_resource) in by_resource)
                resource = by_resource[id(original_resource)]
                check(resource.original is original_resource)
        result.append(MappingAncestry(observation, link, resource, tuple(issues)))
    return tuple(result)


def derive(observed, root, selected):
    check(
        type(observed) in {vma.Inventory, vma.JointInventory, context.Inventory}
        and observed.original is root
    )
    lanes: tuple[tuple[str, tuple], ...]
    if type(observed) is vma.Inventory:
        check(observed.callbacks.original is observed.mmaps)
        lanes = (("callback", observed.callbacks.callbacks),)
    else:
        check(observed.joint.original is observed.mmaps)
        check(observed.joint.mmap_unresolved is observed.mmaps.unresolved)
        lanes = (
            ("callback", observed.joint.callbacks),
            ("dup", observed.joint.duplications),
            ("free", observed.joint.retirements),
        )
    check(observed.mmaps.files is root.original.original.files)
    if type(observed) is context.Inventory:
        # Keep every reference in this SAME enclosing decode. A second equal
        # context batch cannot replace the original task/resource/file graph.
        mapped = observed.mapping
        check(type(mapped) is mapping.MappingInventory)
        contexts = mapped.original_contexts
        check(type(contexts) is mapping.Inventory)
        lineage = root.original.original.original.original.original.lineage.original
        check(contexts.original_graph is lineage.files.buffers.graph)
        check(contexts.original_tasks is lineage.tasks)
        check(contexts.original_files is observed.mmaps.files)
        check(type(contexts.attempts) is tuple and type(mapped.links) is tuple)
        check(len(mapped.links) == len(observed.mmaps.attempts))
        for attempt in contexts.attempts:
            check(type(attempt) is mapping.Attempt)
            check(any(attempt.original_task is t for t in contexts.original_tasks.tasks))
            check(
                attempt.original_resource is None
                or any(attempt.original_resource is r for r in contexts.original_graph.resources)
            )
            check(
                attempt.original_file is None
                or any(attempt.original_file is f for f in contexts.original_files)
            )
        for link, mmap_attempt in zip(mapped.links, observed.mmaps.attempts, strict=True):
            check(type(link) is mapping.MappingLink and link.original_mmap is mmap_attempt)
            check(
                link.original_context is None
                or any(link.original_context is a for a in contexts.attempts)
            )
            check(
                link.original_context is None
                or link.original_context.original_file is mmap_attempt.original_file
            )
    check(type(selected) is tuple and all(any(s is r for r in root.roots) for s in selected))
    result = []
    for kind, values in (
        ("mmap", observed.mmaps.attempts),
        *lanes,
    ):
        for row in values:
            check(any(row.original_file is f for f in observed.mmaps.files))
            generation = row.original_file.generation
            roots = tuple(
                r
                for r in root.roots
                if generation in {r.source_private_generation, r.client_private_generation}
            )
            picked = tuple(r for r in roots if any(r is s for s in selected))
            result.append(
                Observation(
                    kind,
                    row,
                    row.original_file,
                    roots,
                    picked,
                    (
                        "Root-NVFP-file-link-is-not-mapping-backing-identity",
                        "external-clone-delegation-and-complete-FD-VMA-unresolved",
                    ),
                )
            )
    return tuple(result)
