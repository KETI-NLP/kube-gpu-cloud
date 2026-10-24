"""Closed, CPU-only installed declarations; NEVER source or GPU authority.

No capture/actor construction, host/GPU/DB IO, arm, read, recovery or grants.
The SAME current release import probe binds these modules to installed wheels.
"""

import json
from dataclasses import fields
from types import SimpleNamespace
from typing import cast

PROFILE = "release-storage-diagnostic-declarations/v1"
MODE = "rm-native-client-storage-context-candidate-1024"
CAPTURE_PROFILE = "runtime-original-rm-client-storage-context-candidate-1024/v1"
REJECTED_MODE = "rm-native-client-retirement-context-candidate-1024"


def expected():
    """Fresh closed receipt, not persisted execution/physical state."""
    return dict(
        profile=PROFILE,
        mode=MODE,
        capture_profile=CAPTURE_PROFILE,
        window_profile="original-task-process-window/v4",
        declared_frame_count=41,
        declared_frame_bytes=361104,
        declared_links=64,
        declared_storage_rows=64,
        declared_storage_row_bytes=32,
        legacy_frame_counts=[35, 37, 39],
        rejected_mode=REJECTED_MODE,
        capture_profile_registered=True,
        window_registered=True,
        original_source_authenticated=False,
        sensor_started=False,
        native_invoked=False,
        host_GPU_or_DB_IO=False,
        physical_authority=False,
        accounting_eligible=False,
    )


def _check(value):
    if not value:
        raise ValueError("installed storage diagnostic declarations changed")


def validate(value):
    # JSON identity distinguishes bool from int (False != 0 on the wire),
    # rejects extras/non-finite values, and never accepts an old missing receipt.
    try:
        same = type(value) is dict and json.dumps(
            value, sort_keys=True, allow_nan=False, separators=(",", ":")
        ) == json.dumps(expected(), sort_keys=True, separators=(",", ":"))
    except (TypeError, ValueError):
        same = False
    _check(same)


def inspect():
    from gpu_platform_agent import rm_client_storage_capture as capture
    from gpu_platform_agent import rm_client_storage_decode as decode
    from gpu_platform_agent import rm_client_storage_program as program
    from gpu_platform_agent import rm_client_storage_trace as trace
    from gpu_platform_agent import runtime_rm_history_capture as history
    from gpu_platform_agent import runtime_rm_user_tasks as users
    from gpu_platform_evidence import runtime_gsp_diagnostic as wire
    from gpu_platform_evidence import runtime_task_process_window as window

    _check(MODE == wire.CLIENT_STORAGE_MODE == decode.MODE == capture._ClientStorageCapture.MODE)
    sizes = wire.frame_sizes(MODE)
    _check(sizes == decode.FRAME_SIZES and len(sizes) == 41 and sum(sizes) == 361104)
    _check(sizes[-2:] == (64, 2048))
    _check(program.LIMIT == 64 and program.ROW_BYTES == 32 and len(program.SHAPES) == 6)
    _check(program.KINDS == ("free-return", "free-entry"))
    _check(trace.program is program and trace._ClientStorageTrace.STATE_BYTES == 32)
    _check(history.CLIENT_STORAGE_PROFILE == CAPTURE_PROFILE)
    _check(history.PROFILES.get(CAPTURE_PROFILE) == MODE and MODE not in history.PROFILES)
    # Only the fixed factory declaration is selected. This stub has no owner,
    # authority, source, actor or methods and is NEVER passed to start()/retain().
    selection = cast(history.OriginalRMHistoryCapture, SimpleNamespace(MODE=MODE))
    _check(
        history.OriginalRMHistoryCapture._trace_factory(selection) is capture._ClientStorageCapture
    )
    _check(window.WINDOW_PROFILES.get(MODE) == "original-task-process-window/v4")
    _check(MODE in window.DERIVED_MODES and MODE in window.DESCENDANT_MODES)
    _check(issubclass(users.ClientStorageUserView, users.MappingContextUserView))
    _check(
        [
            len(wire.frame_sizes(mode))
            for mode in (wire.VMA_CUSTODY_MODE, wire.VMA_JOINT_MODE, wire.VMA_CONTEXT_MODE)
        ]
        == [35, 37, 39]
    )
    _check(REJECTED_MODE not in history.PROFILES.values())
    try:
        wire.frame_sizes(REJECTED_MODE)
    except ValueError:
        pass
    else:
        _check(False)
    for model, names in (
        (
            decode.Storage,
            (
                "native_references_retired",
                "firmware_completion_verified",
                "physical_authority",
                "accounting_eligible",
            ),
        ),
        (
            decode.Inventory,
            (
                "product_S1_profile_integrated",
                "original_source_authenticated",
                "complete_backing_lifetime",
                "physical_authority",
                "accounting_eligible",
            ),
        ),
        (
            users.ClientStorageUserView,
            (
                "complete_FD_VMA_history",
                "delegation_closed",
                "physical_authority",
                "accounting_eligible",
            ),
        ),
    ):
        definitions = {item.name: item for item in fields(model)}
        _check(
            all(
                name in definitions
                and definitions[name].default is False
                and definitions[name].init is False
                for name in names
            )
        )
    result = expected()
    validate(result)
    return result
