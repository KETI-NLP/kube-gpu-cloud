"""A real PostgreSQL dump/restore keeps withdrawal, erasure, and duplicate-send protection."""

import pytest
from gpu_platform.application.serving_invocation_disposition import ServingInvocationDisposition
from gpu_platform.application.serving_invocations import ServingInvocationService
from test_observation_archive_outbox import restored_db as _restored_db
from test_serving_invocations import invocation as _invocation
from test_serving_invocations import send

invocation = _invocation
restored_db = _restored_db


@pytest.mark.parametrize("erase", [False, True])
def test_dump_restore_preserves_disposition_and_never_replays_engine(
    h, invocation, restored_db, erase
):
    value = send(h, invocation).json()
    dep = invocation[0]["id"]
    expected = ServingInvocationDisposition(h.db.uow).change(h.token, dep, value["id"], erase=erase)
    restored = restored_db()
    assert ServingInvocationDisposition(restored.uow).get(h.token, dep, value["id"]) == expected
    assert (
        ServingInvocationDisposition(restored.uow).change(h.token, dep, value["id"], erase=erase)
        == expected
    )
    disabled = ServingInvocationService(restored.uow)
    replay = disabled.complete(h.token, dep, {"prompt": "private prompt"}, "completion-1")
    assert replay["state"] == "Withheld" and replay["response"] is None
    assert replay["reason"] == ("ResponseErased" if erase else "CallerWithdrawn")
    assert disabled.get(h.token, dep, value["id"]) == replay
    assert len(invocation[1].calls) == 1
