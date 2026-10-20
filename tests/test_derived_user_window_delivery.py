"""LOCAL real API/archive/outbox, synthetic native IO; no GPU authority."""

# ruff: noqa: F401
import pytest
from gpu_platform_evidence.runtime_gsp_diagnostic import (
    CLOSE_SPAN_MODE,
    CONTROL_QUEUE_COMPACT_MODE,
    CONTROL_QUEUE_MODE,
    OUTER_CLOSE_MODE,
    TASK_PAGE_MODE,
)
from test_user_task_window_delivery import (
    delivery,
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
    test_actual_local_API_ACK_loss_archive_and_keyless_outbox_keep_Credit,
    test_same_signed_window_survives_Copy_response_loss_and_no_new_sampling,
    window,
)

pytestmark = pytest.mark.parametrize(
    "window",
    [
        TASK_PAGE_MODE,
        CONTROL_QUEUE_MODE,
        CONTROL_QUEUE_COMPACT_MODE,
        CLOSE_SPAN_MODE,
        OUTER_CLOSE_MODE,
    ],
    indirect=True,
)
