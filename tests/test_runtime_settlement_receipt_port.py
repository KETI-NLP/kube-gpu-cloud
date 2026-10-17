"""The receipt repository delegates once on the caller's original connection."""

from uuid import uuid4

import pytest
from gpu_platform.adapters.postgres import runtime_settlement_receipt as existing
from gpu_platform.adapters.postgres.serving_metering import ServingMetering
from gpu_platform.domain.models import Problem


def test_same_connection_original_argument_and_result_identity(monkeypatch):
    connection = object()
    repository = ServingMetering(connection)
    group, settlement_id, reference = {"id": uuid4()}, uuid4(), {"rank": 0}
    result, calls = ({"snapshot": "TEST"}, {"rank": 0}), []

    def current(c, g, s, r):
        assert c is connection and g is group and s is settlement_id and r is reference
        calls.append((c, g, s, r))
        return result

    monkeypatch.setattr(existing, "current_receipt", current)
    assert repository.current_receipt(group, settlement_id, reference) is result
    assert len(calls) == 1 and repository.c is connection


@pytest.mark.parametrize(
    "error",
    [
        ValueError("TEST invalid"),
        Problem("TESTDenied", 409, "TEST denial"),
        KeyboardInterrupt("TEST"),
    ],
    ids=["invalid", "domain-denial", "control"],
)
def test_existing_validator_denial_propagates_same_object_once(monkeypatch, error):
    connection = object()
    repository, calls = ServingMetering(connection), []

    def denied(c, group, settlement, reference):
        assert c is connection
        calls.append(c)
        raise error

    monkeypatch.setattr(existing, "current_receipt", denied)
    with pytest.raises(type(error)) as caught:
        repository.current_receipt({}, uuid4(), {"rank": 1})
    assert caught.value is error and calls == [connection]
