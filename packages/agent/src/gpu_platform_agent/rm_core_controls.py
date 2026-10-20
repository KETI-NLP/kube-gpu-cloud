"""Closed R580 Core semantics, NEVER a whole-Unix-ioctl read whitelist.

Successful resource queries can retain a device-FD reference in escape.c.
Core 0x215 validates IDs; Unix 0xd4 does the actual FD device attachment.
The closed entries take RmGetDeviceFd's default skip-device-ref branch. This
does not cover existing FD/registered links or other attachment ioctls.
Only an already observed live resource generation can select a Core entry.
No payload, cached ProcID, GPU ID, FD or external absence is inferred here.
"""

from dataclasses import dataclass, field

from gpu_platform_agent.rm_dispatch_window_decode import Call
from gpu_platform_agent.runtime_rm_cleanup_probe import check

# (resource class, control, exact native payload size, Core-only meaning).
# Native ARM64 sizeof values and handler/callee bodies are vendor-qualified.
SPECS = (
    (0x41, 0x1F0, 4, "core-resource-query"),
    (0x41, 0x214, 384, "core-resource-query"),
    (0x41, 0xA04, 2244, "core-resource-query"),
    (0x41, 0x215, 132, "core-ID-validation"),
    (0x41, 0x288, 3076, "core-resource-query"),
    (0x41, 0x202, 40, "core-resource-query"),
    (0x80, 0x801402, 3, "core-resource-query"),
    (0x80, 0x800292, 804, "core-resource-query"),
    (0x80, 0x800280, 4, "core-resource-query"),
    (0x80, 0x800289, 8, "core-resource-query"),
    (0x80, 0x801307, 3, "core-resource-query"),
    (0x80, 0x80170D, 24, "core-resource-query"),
    (0x2080, 0x20801303, 1028, "core-resource-query"),
    (0x2080, 0x2080014A, 268, "core-resource-query"),
    (0x2080, 0x20800102, 564, "core-resource-query"),
    (0x2080, 0x20801701, 16, "core-resource-query"),
    (0x2080, 0x20801801, 16, "core-resource-query"),
    (0x2080, 0x20801803, 200, "core-resource-query"),
    (0xCB33, 0xCB330101, 6, "core-resource-query"),
)


@dataclass(frozen=True, repr=False)
class Control:
    invocation: tuple[str, int]
    resource_generation: tuple[str, int]
    class_id: int
    control: int
    payload_bytes: int
    meaning: str
    public_wrapper_route: str
    unresolved: tuple[str, ...]
    complete_Unix_FD_lifetime: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


def classify(call, class_id, resource_generation):
    check(type(call) is Call)
    if (
        type(class_id) is not int
        or type(call.kind) is not int
        or call.kind != 6
        or type(call.command) is not int
        or call.command != 0x2A
        or type(call.parameter_bytes) is not int
        or call.parameter_bytes != 32
        or len(call.before) != 8
        or len(call.after) != 8
        or not all(type(n) is int and 0 <= n < 2**32 for n in (*call.before, *call.after))
        or not call.successful
        or call.before[:6] != call.after[:6]
        or call.before[3] != 0
        or call.before[5] != 0
        or not call.before[0]
        or not call.before[1]
        or (call.before[0] == call.before[1]) != (class_id == 0x41)
    ):
        return None
    meaning = next(
        (
            meaning
            for cls, control, size, meaning in SPECS
            if (cls, control, size) == (class_id, call.before[2], call.before[4])
        ),
        None,
    )
    if meaning is None:
        return None
    check(
        type(resource_generation) is tuple
        and len(resource_generation) == 2
        and resource_generation[0] == call.token[0]
        and type(resource_generation[1]) is int
        and 0 < resource_generation[1] <= 1024
    )
    unresolved: tuple[str, ...] = ("unix-FD-lifetime-and-registered-links-unobserved",)
    if meaning == "core-ID-validation":
        unresolved += ("unix-device-attachment-and-rollback-unobserved",)
    if class_id == 0x80:
        # Core resource-reference semantics, NOT a claim of kernel-wide no-op.
        # Classlist may initialize a suppression cache. Channel lookup may
        # return invalid IDs with NV_OK; neither payload is observed here.
        unresolved += ("query-output-and-whole-GPU-inventory-not-observed",)
        if call.before[2] == 0x801402:
            # SOC uses sizeof(pointer), not sizeof(*params). No assumption
            # about the selected HAL, backing-buffer extent or output safety.
            unresolved += ("host-HAL-selection-and-SOC-pointer-width-clear-unobserved",)
        if call.before[2] == 0x800292:
            unresolved += ("class-suppression-cache-lifetime-unobserved",)
        if call.before[2] == 0x80170D:
            unresolved += ("channel-handle-results-and-completeness-unobserved",)
    if class_id == 0x2080:
        # This is host Core reference classification only. Payload selectors,
        # outputs and selected HAL/firmware execution are not captured here.
        # In particular BUS_GET_INFO_V2 (0x20801823) also accepts CLEAR
        # selectors: NEVER add it merely because its name says GET.
        unresolved += ("query-output-and-whole-GPU-inventory-not-observed",)
        if call.before[2] in {0x20801303, 0x20800102}:
            unresolved += ("query-selectors-HAL-and-firmware-output-unobserved",)
        if call.before[2] == 0x2080014A:
            unresolved += ("GID-cache-initialization-and-selected-HAL-unobserved",)
        if call.before[2] in {0x20801801, 0x20801803}:
            unresolved += ("PCI-metadata-not-device-availability-or-return",)
    return Control(
        call.token,
        resource_generation,
        class_id,
        call.before[2],
        call.before[4],
        meaning,
        "RmGetDeviceFd-default-skip-device-ref",
        unresolved,
    )
