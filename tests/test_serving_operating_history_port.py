"""The application repository port must preserve original transaction ownership."""

from types import SimpleNamespace

import pytest
from gpu_platform.adapters.postgres import runtime_operating_review
from gpu_platform.adapters.postgres.serving_metering import ServingMetering
from gpu_platform.domain.models import Problem


def test_operating_history_port_reuses_exact_connection_and_group(monkeypatch):
    connection = object()
    group = {"id": "same-locked-group"}
    histories = [{"rank": 0}, {"rank": 1}]
    calls = []

    def current(actual_connection, actual_group):
        assert actual_connection is connection
        assert actual_group is group
        calls.append((actual_connection, actual_group))
        return histories

    monkeypatch.setattr(runtime_operating_review, "current", current)
    repository = ServingMetering(connection)
    assert not calls
    assert repository.operating_histories_current(group) is histories
    assert calls == [(connection, group)]
    assert group == {"id": "same-locked-group"}


@pytest.mark.parametrize(
    "error",
    [
        ValueError("changed"),
        KeyError("missing"),
        TypeError("invalid"),
        Problem("Denied", 409, "denied"),
    ],
)
def test_operating_history_port_preserves_original_rejection(monkeypatch, error):
    connection = object()
    group = {"id": "same-locked-group"}

    def current(actual_connection, actual_group):
        assert actual_connection is connection and actual_group is group
        raise error

    monkeypatch.setattr(runtime_operating_review, "current", current)
    with pytest.raises(type(error)) as rejected:
        ServingMetering(connection).operating_histories_current(group)
    assert rejected.value is error


def test_operating_retention_port_preserves_exact_unit_and_arguments(monkeypatch):
    connection, actor = object(), object()
    group, query, result = {"id": "locked-group"}, {"mode": "pin"}, {"sequence": 1}
    repository = ServingMetering(connection)
    unit = SimpleNamespace(conn=connection, serving_metering=repository)
    calls = []

    def retain(actual_unit, actual_actor, actual_group, actual_query):
        assert actual_unit is unit and actual_actor is actor
        assert actual_group is group and actual_query is query
        calls.append(True)
        return result

    monkeypatch.setattr(runtime_operating_review, "retain", retain)
    assert repository.retain_operating_history(unit, actor, group, query) is result
    assert calls == [True]


@pytest.mark.parametrize("changed", ["connection", "repository"])
def test_operating_retention_port_rejects_foreign_transaction_before_IO(monkeypatch, changed):
    connection = object()
    repository = ServingMetering(connection)
    unit = SimpleNamespace(conn=connection, serving_metering=repository)
    if changed == "connection":
        unit.conn = object()
    else:
        unit.serving_metering = ServingMetering(connection)

    def forbidden(*args):
        pytest.fail("foreign transaction must not reach original history retention")

    monkeypatch.setattr(runtime_operating_review, "retain", forbidden)
    with pytest.raises(Problem, match="OperatingHistoryTransactionMismatch"):
        repository.retain_operating_history(unit, object(), {}, {})


@pytest.mark.parametrize(
    "error",
    [
        ValueError("changed"),
        KeyError("missing"),
        TypeError("invalid"),
        Problem("Denied", 409, "denied"),
    ],
)
def test_operating_retention_port_preserves_original_rejection(monkeypatch, error):
    connection = object()
    repository = ServingMetering(connection)
    unit = SimpleNamespace(conn=connection, serving_metering=repository)

    def retain(actual_unit, *args):
        assert actual_unit is unit
        raise error

    monkeypatch.setattr(runtime_operating_review, "retain", retain)
    with pytest.raises(type(error)) as rejected:
        repository.retain_operating_history(unit, object(), {}, {})
    assert rejected.value is error
