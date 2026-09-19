"""End-to-end registry and invocation with three TLS origins and disposable PostgreSQL."""

from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from gpu_platform.adapters.serving_catalog import FileBackendCatalog
from gpu_platform.transport.api import create_app
from test_quota_accounting import query
from test_serving_backends import complete, issue, register, snapshot
from test_serving_catalog import material
from test_serving_groups import group_row, prepared_group, worker
from test_serving_provider import network as _network
from test_serving_provider import provider_material

network = _network


@pytest.fixture
def accepted(h, network, tmp_path):
    row, binding, _ = prepared_group(h)
    w, _ = worker(h, binding)
    assert w.once()
    group = group_row(h, row)
    m = material(
        tmp_path,
        SimpleNamespace(
            values=network.endpoints["engine"],
            token=Path(network.endpoints["engine"]["token_file"]),
        ),
        group,
    )
    f = provider_material(tmp_path, network, group, m.configuration)
    catalog = FileBackendCatalog(m.path, f.provider)
    app = create_app(
        h.service,
        h.db.run,
        "provider-integration-fixture-secret-over-32",
        completion_catalog=catalog,
    )
    try:
        with TestClient(app) as client:
            yield SimpleNamespace(
                row=row, client=client, catalog=SimpleNamespace(profile_id=m.profile_id), runtime=f
            )
    finally:
        catalog.close()
        f.provider.close()


def test_registration_scoped_invocation_and_replay_use_separate_credentials(h, network, accepted):
    f = accepted
    before = snapshot(h)
    result = register(h, f)
    assert result.status_code == 200, result.text
    token = issue(h, f).json()["token"]
    result = complete(h, f, token)
    assert result.status_code == 200 and result.json()["state"] == "Succeeded", result.text
    calls = list(network.calls)
    assert complete(h, f, token).json() == result.json()
    assert calls == network.calls and sum(role == "engine" for role, *_ in calls) == 1
    assert all(
        token not in auth and auth == "Bearer fixture-" + role + "-dedicated-secret"
        for role, _, _, auth in calls
    )
    assert snapshot(h) == before


@pytest.mark.parametrize("stage", ["registration", "before-send", "after-send"])
def test_reader_revocation_never_creates_or_resends_uncertain_work(h, network, accepted, stage):
    f = accepted
    runtime = f.runtime
    if stage != "registration":
        response = register(h, f)
        assert response.status_code == 200, response.text
    before = snapshot(h)
    if stage == "after-send":

        def revoke(role, path):
            if role == "engine":
                runtime.permission_fault = "missing"

        network.after = revoke
    else:
        runtime.permission_fault = "excess"
    result = register(h, f) if stage == "registration" else complete(h, f)
    if stage == "after-send":
        assert result.status_code == 200 and result.json()["state"] == "Unknown", result.text
        assert result.json()["response"] is None
        runtime.permission_fault = None
        assert complete(h, f).json() == result.json()
        assert complete(h, f, key="another").status_code == 409
        assert sum(role == "engine" for role, *_ in network.calls) == 1
    else:
        assert result.status_code == 503, result.text
        assert not query(h, "SELECT * FROM control.serving_invocations")
        assert not any(role == "engine" for role, *_ in network.calls)
    assert snapshot(h) == before


def test_database_locks_are_not_held_during_network_witness(h, accepted):
    f = accepted
    original = f.runtime.attest
    from gpu_platform.adapters.postgres.bootstrap import TENANT

    def probe(body):
        # A second transaction can take the same tenant lock while the observer is running.
        with h.db.uow() as u:
            u.conn.execute("SET LOCAL lock_timeout = '500ms'")
            u.conn.execute("SELECT id FROM control.tenants WHERE id=%s FOR UPDATE", (TENANT,))
        return original(body)

    f.runtime.attest = probe
    result = register(h, f)
    assert result.status_code == 200, result.text
