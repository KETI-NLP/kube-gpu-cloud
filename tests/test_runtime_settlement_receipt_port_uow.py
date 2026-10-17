"""New local PG UoW and central TEST authority; never actual GPU acceptance."""

import pytest
import test_runtime_settlement_receipt as receipt_fixtures
from gpu_platform.adapters.postgres import runtime_settlement_receipt as existing
from gpu_platform.adapters.postgres.serving_metering import ServingMetering
from gpu_platform.application.runtime_permissions import RuntimePermissionService
from gpu_platform.domain.models import Problem
from gpu_platform_evidence import runtime_permissions as permissions
from gpu_platform_evidence import runtime_settlement_receipt as contract
from test_administration import OPERATOR
from test_quota_accounting import query

metered_user = receipt_fixtures.metered_user
observed = receipt_fixtures.observed
settled = receipt_fixtures.settled
unchanged = receipt_fixtures.unchanged
receipt_request = receipt_fixtures.request


def port_only_uow(h):
    entered = []

    class PortOnlyUow:
        def __enter__(self):
            self.original = h.db.uow()
            self.inner = self.original.__enter__()
            assert self.inner.serving_metering.c is self.inner.conn
            entered.append(self)
            return self

        def __getattr__(self, name):
            assert name != "conn", "application bypassed repository port for raw connection"
            return getattr(self.inner, name)

        def __exit__(self, *args):
            return self.original.__exit__(*args)

    return PortOnlyUow, entered


def test_authenticated_receipt_uses_existing_port_same_connection_and_no_writes(
    h, settled, monkeypatch
):
    factory, entered = port_only_uow(h)
    original, calls = ServingMetering.current_receipt, []

    def port(repository, group, settlement_id, reference):
        assert repository.c is entered[-1].inner.conn
        calls.append((group["id"], settlement_id, reference["rank"]))
        return original(repository, group, settlement_id, reference)

    monkeypatch.setattr(ServingMetering, "current_receipt", port)
    before = unchanged(h)
    for rank in (0, 1):
        request = receipt_request(settled, h, rank)
        result = RuntimePermissionService(factory).settlement_receipt(h.operator, request)
        contract.response(result, request)
        assert result["snapshot"]["credit_charge_microcredits"] > 0
        assert all(result[k] is False for k in permissions.CEILING)
    assert len(entered) == len(calls) == 2 and [row[2] for row in calls] == [0, 1]
    assert unchanged(h) == before


@pytest.mark.parametrize("fault", ["current-operator-revoked", "existing-validator-denied"])
def test_existing_denials_keep_read_only_transaction_and_no_reaccount(
    h, settled, monkeypatch, fault
):
    factory, entered = port_only_uow(h)
    request = receipt_request(settled, h)
    calls = []

    def denied(connection, group, settlement_id, reference):
        assert connection is entered[-1].inner.conn
        calls.append(connection)
        raise ValueError("TEST current existing reconciliation denied")

    monkeypatch.setattr(existing, "current_receipt", denied)
    if fault == "current-operator-revoked":
        query(h, "UPDATE control.principals SET disabled=true WHERE id=%s", (OPERATOR,))
    before = unchanged(h)
    with pytest.raises(Problem) as caught:
        RuntimePermissionService(factory).settlement_receipt(h.operator, request)
    if fault == "current-operator-revoked":
        assert caught.value.status in (401, 403) and calls == []
    else:
        assert caught.value.code == "RuntimeSettlementReceiptUnavailable"
        assert caught.value.status == 409 and len(calls) == 1
    assert len(entered) == 1 and unchanged(h) == before
