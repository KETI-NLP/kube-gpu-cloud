"""Original NVFP file observations alongside a user Root/backing view.

NEVER join NVFP ordinals to DMA-BUF file ordinals or allocation obligations.
Matching Root file lineage is diagnostic, not a mapping-to-backing identity.
"""

from dataclasses import dataclass, field

from gpu_platform_agent import rm_mapping_context_custody_decode as context
from gpu_platform_agent import rm_mapping_context_decode as mapping
from gpu_platform_agent import rm_vma_custody_decode as vma
from gpu_platform_agent.runtime_rm_cleanup_probe import check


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
