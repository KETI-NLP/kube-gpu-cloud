"""Original NVFP file observations alongside a user Root/backing view.

NEVER join NVFP ordinals to DMA-BUF file ordinals or allocation obligations.
Matching Root file lineage is diagnostic, not a mapping-to-backing identity.
"""

from dataclasses import dataclass, field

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
    check(type(observed) is vma.Inventory and observed.original is root)
    check(observed.callbacks.original is observed.mmaps)
    check(observed.mmaps.files is root.original.original.files)
    check(type(selected) is tuple and all(any(s is r for r in root.roots) for s in selected))
    result = []
    for kind, values in (
        ("mmap", observed.mmaps.attempts),
        ("callback", observed.callbacks.callbacks),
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
