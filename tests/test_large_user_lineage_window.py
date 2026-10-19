"""LOCAL original custody/S1 cut in the large lane; OCI/kernel remain TEST."""

# ruff: noqa: F401, F811
import pytest
import test_runtime_user_task_window as prior
from gpu_platform_evidence.runtime_task_process_window import LARGE_LINEAGE_PROFILE
from test_user_lineage_window import (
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
    test_claimed_lineage_mode_cannot_drop_its_origin_cut,
    test_Create_or_seed_commit_loss_never_reexecutes_native_Create,
    test_exit_after_Raw_read_keeps_bytes_and_no_new_view,
    test_Start_cannot_reopen_or_substitute_the_original_seed,
    window,
)

pytestmark = pytest.mark.parametrize("window", ["large"], indirect=True)


@pytest.mark.parametrize("installed", [False, True], indirect=True)
def test_original_cut_v3_precedes_Start_and_survives_only_exact_Raw_commit(window):
    prior.test_original_callback_cut_before_Start_and_only_post_cut_user_calls(window)
    state = window["history"].recorder.journal.state()
    assert state["gpu_driver_process"]["task_window"]["profile"] == LARGE_LINEAGE_PROFILE
