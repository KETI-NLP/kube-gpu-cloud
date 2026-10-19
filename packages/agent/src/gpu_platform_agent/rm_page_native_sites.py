"""Closed v2 page-native guard counter ABI. No pointer or authority fields."""

import struct

from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_rm_os_error_program import KINDS, REASONS, VALUE_BYTES

NATIVE_REASONS = (
    "native_epoch_mismatch",
    "native_scope_mismatch",
    "native_not_armed",
    "native_return_worker_changed",
    "native_active_missing",
    "native_ordinal_zero",
    "native_generation_zero",
    "native_ordinal_changed",
    "native_generation_changed",
    "native_ordinal_out_of_range",
    "native_row_missing",
    "native_row_not_entered",
    "native_row_returned",
    "native_class_mismatch",
    "native_row_worker_mismatch",
    "native_reserved",
)
SITE_REASONS = (*REASONS, *NATIVE_REASONS)
ENTRIES = 128
PROFILE = "runtime-typed-page-native-guard-sites/v2"


def decode_site(slot, raw):
    check(
        type(slot) is int and 0 <= slot < ENTRIES and type(raw) is bytes and len(raw) == VALUE_BYTES
    )
    phase, reason = divmod(slot, 32)
    if reason < 16:
        from gpu_platform_agent.runtime_rm_os_error_trace import decode_site as original

        return original(phase * 16 + reason, raw)
    count, status, mask = struct.unpack("<3Q", raw)
    check(count < 2**63 and status == mask == 0 and (reason != 31 or count == 0))
    return count, False, dict(phase=KINDS[phase], reason=SITE_REASONS[reason], count=count)
