"""LOCAL actual TLS/CLI exec/SIGKILL/API/PG; native/OCI/GPU inputs are TEST.

One SAME held-user41 S1 goes through Raw COMMIT and keyless relay death/restart.
Fresh CLI children never inherit source signing keys, actor or held-user custody.
This cannot recover a live observer, prove GPU return or settle usage.
"""

# ruff: noqa: F401,F811
from copy import deepcopy

import pytest
import test_mapping_context_process_restart as restart
from gpu_platform_agent import runtime_rm_history_capture as history
from gpu_platform_agent import runtime_rm_user_tasks as users
from gpu_platform_evidence import runtime_gsp_diagnostic as wire
from test_mapping_context_child_s1_delivery import assert_ancestry, child_tables
from test_observation_remote import tls_origin
from test_runtime_user_task_window import (
    elf,
    gpu_setup,
    handler_setup,
    head,
    image_native,
    inputs,
    installed,
    linked,
    native_os,
    native_setup,
    prepared,
    setup,
    target,
    window,
)

pytestmark = [
    pytest.mark.parametrize("window", [wire.CLIENT_STORAGE_MODE], indirect=True),
    pytest.mark.parametrize("installed", [False, True], indirect=True),
]


@pytest.fixture
def storage_window(window, child_tables, monkeypatch):
    capture = window["history"]
    sample = history._ClientStorageCapture.sample
    boundary = history._ClientStorageCapture.boundary
    sampled = []

    def read(trace):
        raw, links = sample(trace)
        assert "raw" not in capture.recorder._entry(capture.MODE)
        assert raw["mode"] == wire.CLIENT_STORAGE_MODE and len(raw["frames"]) == 41
        # Newly generated synthetic child lane BEFORE Read's Raw COMMIT; the
        # original mapping-context/storage suffix stays in this SAME sample.
        raw = dict(raw, frames=(*raw["frames"][:33], *child_tables["child"], *raw["frames"][37:]))
        assert tuple(map(len, raw["frames"])) == wire.frame_sizes(wire.CLIENT_STORAGE_MODE)
        sampled.append(deepcopy(raw))
        return raw, links

    def checked(original_capture, view, duplications):
        assert original_capture is capture
        assert type(view) is users.ClientStorageUserView
        assert_ancestry(capture, view, duplications, expected_view_type=users.ClientStorageUserView)
        storage = capture.last_client_storage
        assert storage.original is capture.last_vma_custody
        assert storage.original.original is capture.last_root_free
        assert view.client_storage and view.client_storage[0] is storage.storage[0]
        assert view.client_storage[0].original_Root is view.root_observations[0]
        entry = capture.recorder._entry(capture.MODE)
        assert wire.decode_frames(capture.MODE, entry["raw"]["frames"]) == sampled[0]["frames"]
        assert not storage.physical_authority and not storage.accounting_eligible
        assert not any(
            row.native_references_retired
            or row.firmware_completion_verified
            or row.physical_authority
            or row.accounting_eligible
            for row in view.client_storage
        )

    monkeypatch.setattr(history._ClientStorageCapture, "sample", read)
    monkeypatch.setattr(
        history._ClientStorageCapture,
        "boundary",
        lambda trace, **kw: boundary(trace, **kw) | dict(native_calls=0, native_clock=0),
    )
    monkeypatch.setattr(restart, "assert_ancestry", checked)
    return window


@pytest.mark.parametrize("recovery", ["two-relays", "revoked", "bad-CA", "archive-unavailable"])
def test_same_held_user41_middle_COMMIT_actual_relay_death_keyless_TLS_recovery(
    storage_window, h, submit, tmp_path, tls_origin, recovery, monkeypatch
):
    restart.test_S1_middle_fragment_COMMIT_process_death_keyless_TLS_restart(
        storage_window, h, submit, tmp_path, tls_origin, recovery, monkeypatch
    )
