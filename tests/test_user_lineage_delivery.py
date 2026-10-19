"""Real LOCAL TLS/API/archive/recovery for the original signed lineage cut."""

# ruff: noqa: F811
import pytest
import test_user_task_window_delivery as prior
from test_user_task_window_delivery import (  # noqa: F401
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
    window,
)

pytestmark = pytest.mark.parametrize("window", [True], indirect=True)


@pytest.mark.parametrize("installed", [False, True], indirect=True)
def test_same_original_seed_copy_reply_loss_no_new_sampling(delivery, monkeypatch):
    prior.test_same_signed_window_survives_Copy_response_loss_and_no_new_sampling(
        delivery, monkeypatch
    )


def test_API_ACK_loss_archive_keyless_restart_preserves_Credit(
    delivery, h, tmp_path, monkeypatch, submit
):
    prior.test_actual_local_API_ACK_loss_archive_and_keyless_outbox_keep_Credit(
        delivery, h, tmp_path, monkeypatch, submit
    )
