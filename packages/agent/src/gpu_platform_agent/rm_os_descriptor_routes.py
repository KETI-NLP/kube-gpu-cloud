"""Exact public R580 NVOS02/0x71 request route, NOT backing identity.

RmIoctl(0x27/56) -> RmAllocOsDescriptor -> RmCreateOsDescriptor pins a
virtual address (or uses its IO-memory fallback). The NVOS02 wrapper FD is
not this route's DMA-BUF selector. Never infer pin/physical/deferred closure
from this classification, a missing import callback, or native success.
"""

from dataclasses import dataclass, field

from gpu_platform_agent import rm_allocation_inventory as allocation
from gpu_platform_agent.gsp_free_diagnostic import DiagnosticError


def check(value):
    if not value:
        raise DiagnosticError("rm-os-descriptor-route")


@dataclass(frozen=True, repr=False)
class Route:
    invocation: tuple[str, int]
    reference_generation: tuple[str, int] | None
    route: str
    pointer_present: bool
    wrapper_fd_state: str
    unresolved: tuple[str, ...]
    backing_identity_verified: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


def classify(native):
    """Only THIS decoded original allocation descriptor/native generation.

    Unknown allocation ABIs retain the old import obligation. A contradictory
    known successful route is a Gap, not a silently reclassified import.
    """
    check(type(native) is allocation.Inventory)
    descriptors = {d.invocation: d for d in native.descriptors}
    check(len(descriptors) == len(native.descriptors))
    routes = []
    for call in native.native.calls:
        if not (
            call.successful
            and call.kind == 4
            and call.command == 0x27
            and call.parameter_bytes == 56
            and call.before[3] == call.after[3] == 0x71
        ):
            continue
        descriptor = descriptors.get(call.token)
        check(descriptor is not None)
        assert descriptor is not None
        check(
            descriptor.class_id == 0x71
            and descriptor.reference_generation in {None, call.token}
            and descriptor.before == descriptor.after
            and descriptor.before.flags == call.before[4] == call.after[4]
        )
        flags = descriptor.before.flags
        check((flags >> 8) & 15 == 0)  # NVOS02 LOCATION_PCI
        check((flags >> 30) & 3 == 1)  # NVOS02 MAPPING_NO_MAP
        check((flags >> 12) & 15 in {0, 1, 5})  # UNCACHED/CACHED/WRITE_BACK
        unresolved = tuple(
            sorted(
                {
                    *descriptor.unresolved,
                    *(
                        ("reference-not-established",)
                        if descriptor.reference_generation is None
                        else ()
                    ),
                    "virtual-address-backing-identity-unresolved",
                    "pinned-pages-or-IO-fallback-unresolved",
                    "backing-release-and-deferred-completion-unresolved",
                }
            )
        )
        routes.append(
            Route(
                call.token,
                descriptor.reference_generation,
                "legacy-NVOS02-virtual-registration-request",
                descriptor.before.pointer_present,
                descriptor.before.fd_state,
                unresolved,
            )
        )
    return tuple(routes)
