"""Replay retained page guard bytes, never forgive a typed chain's Gap.

This diagnostic is deliberately NOT a product profile, allocation witness or
settlement input. Both raw tables and the original native frames must first
be retained by the caller. No private pointers or observed FD numbers enter it.
"""

import hashlib
import struct

from gpu_platform_evidence.runtime_gsp_diagnostic import TASK_LINEAGE_LARGE_MODE, frame_sizes

from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_rm_os_error_program import ENTRIES, VALUE_BYTES
from gpu_platform_agent.runtime_rm_os_error_trace import decode_site

PROFILE = "runtime-typed-page-guard-sites/v1"


def diagnose(raw, guards, scope, *, current):
    return _diagnose(raw, guards, scope, current=current, native=False)


def diagnose_native(raw, guards, scope, *, current):
    return _diagnose(raw, guards, scope, current=current, native=True)


def _diagnose(raw, guards, scope, *, current, native):
    from gpu_platform_agent import rm_page_native_sites as native_sites

    entries, decoder, profile = (
        (native_sites.ENTRIES, native_sites.decode_site, native_sites.PROFILE)
        if native
        else (ENTRIES, decode_site, PROFILE)
    )
    check(current() == scope)
    check(type(raw) is dict and set(raw) == {"mode", "frames", "status"})
    check(raw["mode"] == TASK_LINEAGE_LARGE_MODE)
    frames = raw["frames"]
    check(type(frames) is tuple and all(type(f) is bytes for f in frames))
    check(tuple(map(len, frames)) == frame_sizes(TASK_LINEAGE_LARGE_MODE))
    check(
        type(raw["status"]) is dict
        and raw["status"].get("stable") is True
        and raw["status"].get("sealed") is True
        and raw["status"].get("scope_matches") is True
    )
    # The native scalar projection has no scope stamp; its original capture
    # supplies scope_matches. This pure report cannot authenticate provenance.
    check(type(guards) is tuple and len(guards) == 2)
    result = []
    for role, header, table in zip(
        ("system-pages", "contiguous-pages"), frames[3:5], guards, strict=True
    ):
        check(type(table) is bytes and len(table) == entries * VALUE_BYTES)
        check(header[:64] == header[64:])
        total, sites = 0, []
        for slot in range(entries):
            count, _, row = decoder(slot, table[slot * VALUE_BYTES : (slot + 1) * VALUE_BYTES])
            total += count
            if count:
                sites.append(row)
        errors = struct.unpack_from("<Q", header, 48)[0]
        check(errors < 2**63 and errors == total)
        result.append(
            dict(resource=role, original_errors=errors, errors_accounted=total, sites=sites)
        )
    check(current() == scope)
    return dict(
        profile=profile,
        resources=result,
        original_frames_sha256=[hashlib.sha256(f).hexdigest() for f in frames],
        guard_tables_sha256=[hashlib.sha256(f).hexdigest() for f in guards],
        typed_chain_rejection_preserved=True,
        physical_release_or_accounting_or_execution_authority=False,
    )
