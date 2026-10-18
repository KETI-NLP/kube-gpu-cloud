"""Synthetic contract replay of CUDA lifecycle cases, NOT actual GPU evidence.

Actual Spark fixture evidence is recorded separately. No CUDA call, device
access or adoption of that fixture as the original runtime source occurs here.
"""

from copy import deepcopy

import pytest
from gpu_platform_evidence import digest
from gpu_platform_evidence import runtime_gpu_driver as physical
from gpu_platform_evidence import runtime_rm_driver as diagnostic
from test_runtime_original_rm_driver import installed  # noqa: F401
from test_runtime_rm_client_probe import backend as ioctl_backend  # noqa: F401


def observed(installed, identity, memory):  # noqa: F811
    driver, state, owner, *_ = installed
    value = deepcopy(driver.inventory())
    rows = value["observation"]["user_clients"]
    pid = (
        value["observer_pid"]
        if identity == "observer"
        else owner.gpu_infrastructure.TEST_declaration["participants"][0]["process"]["pid"]
    )
    row = next(r for r in rows if r["pid"] == pid)
    row["memory"] = list(memory)
    assert row["start_ticks"] > 0
    return value, owner, state


@pytest.mark.parametrize("identity", ["observer", "infrastructure"])
@pytest.mark.parametrize(
    "phase,memory,clear",
    [
        ("context", [65536, 65536, 0, 0, 0, 0], False),
        ("allocated", [65536, 81920, 0, 0, 0, 0], False),
        ("explicit_free_returned_zero", [65536, 65536, 0, 0, 0, 0], False),
        ("context_closed_PID_still_present", [0, 0, 0, 0, 0, 0], True),
    ],
)
def test_memory_not_PID_disappearance_controls_USER_diagnostic_clear(
    installed,  # noqa: F811
    identity,
    phase,
    memory,
    clear,
):
    value, owner, state = observed(installed, identity, memory)
    before = deepcopy(value)
    calls = len(state["calls"])
    diagnostic.inventory(value)  # Nonzero rows are valid retained diagnostics.
    args = dict(creator_sha256=owner.creator_identity.sha256)
    participants = owner.gpu_infrastructure.declaration()
    if clear:
        assert diagnostic.user_clients_clear(value, participants, **args) == digest(value)
        # Zero-memory metadata clients may remain visible. Neither PID exit
        # nor removing that original participant is required by this codec.
        assert len(value["observation"]["user_clients"]) == 2
    else:
        with pytest.raises(ValueError):
            diagnostic.user_clients_clear(value, participants, **args)
    # A successful SDK free/context destroy label is not even a codec input.
    # No phase, including USER-clear, can promote this diagnostic profile.
    with pytest.raises(ValueError):
        physical.physical_declaration(value["declaration"])
    with pytest.raises(ValueError):
        physical.inventory(value)
    assert value == before and len(state["calls"]) == calls
    assert value["observation"]["physical_or_execution_or_accounting_authority"] is False
    assert not hasattr(owner, "gpu_claims") and phase


@pytest.mark.parametrize("identity", ["observer", "infrastructure"])
@pytest.mark.parametrize("field", range(6))
def test_all_six_memory_fields_remain_nonzero_denials_not_just_framebuffer(
    installed,  # noqa: F811
    identity,
    field,
):
    memory = [0] * 6
    memory[field] = 16384
    value, owner, state = observed(installed, identity, memory)
    calls = len(state["calls"])
    diagnostic.inventory(value)
    with pytest.raises(ValueError):
        diagnostic.user_clients_clear(
            value,
            owner.gpu_infrastructure.declaration(),
            creator_sha256=owner.creator_identity.sha256,
        )
    with pytest.raises(ValueError):
        physical.physical_declaration(value["declaration"])
    assert len(state["calls"]) == calls


@pytest.mark.parametrize("sender_identity", ["observer", "infrastructure"])
@pytest.mark.parametrize(
    "phase,sender_memory,receiver_memory,clear",
    [
        # Synthetic values, NOT the actual Spark measurements. A retained
        # imported mapping is busy even if the original owner's stats are 0.
        ("owner_zero_import_still_retained", [0] * 6, [0, 0, 2097152, 0, 0, 0], False),
        ("import_closed_owner_still_retained", [0, 2097152, 0, 0, 0, 0], [0] * 6, False),
        (
            "SDK_free_returned_contexts_alive",
            [65536, 65536, 0, 0, 0, 0],
            [65536, 65536, 0, 0, 0, 0],
            False,
        ),
        ("both_USER_stats_zero_not_physical", [0] * 6, [0] * 6, True),
    ],
)
def test_retained_IPC_import_is_not_hidden_by_owner_cleanup_or_counted_twice(
    installed,  # noqa: F811
    sender_identity,
    phase,
    sender_memory,
    receiver_memory,
    clear,
):
    value, owner, state = observed(installed, sender_identity, sender_memory)
    sender_pid = (
        value["observer_pid"]
        if sender_identity == "observer"
        else owner.gpu_infrastructure.TEST_declaration["participants"][0]["process"]["pid"]
    )
    rows = value["observation"]["user_clients"]
    assert len(rows) == 2
    receiver = next(r for r in rows if r["pid"] != sender_pid)
    receiver["memory"] = list(receiver_memory)
    before = deepcopy(value)
    calls = len(state["calls"])
    diagnostic.inventory(value)
    participants = owner.gpu_infrastructure.declaration()
    args = dict(creator_sha256=owner.creator_identity.sha256)
    if clear:
        assert diagnostic.user_clients_clear(value, participants, **args) == digest(value)
    else:
        with pytest.raises(ValueError):
            diagnostic.user_clients_clear(value, participants, **args)
    # No sum of SharedOwned/SharedDuped is a new usage or release authority.
    with pytest.raises(ValueError):
        physical.physical_declaration(value["declaration"])
    with pytest.raises(ValueError):
        physical.inventory(value)
    assert value == before and len(state["calls"]) == calls
    assert value["observation"]["physical_or_execution_or_accounting_authority"] is False
    assert not hasattr(owner, "gpu_claims") and phase
