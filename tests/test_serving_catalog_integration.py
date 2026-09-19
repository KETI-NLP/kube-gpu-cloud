"""Real temporary PostgreSQL/TLS with disposable signed fixtures, never GPU acceptance."""

from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from gpu_platform.adapters.serving_catalog import FileBackendCatalog
from gpu_platform.application.serving_backends import ServingBackendService
from gpu_platform.application.serving_invocations import ServingInvocationService
from gpu_platform.domain.models import Problem
from gpu_platform.transport.api import create_app
from test_quota_accounting import query
from test_reader_provider_https import tls as _tls
from test_serving_backends import complete, issue, register, snapshot
from test_serving_catalog import material, save_config, seal, write_private
from test_serving_groups import group_row, prepared_group, worker
from test_serving_invocations import Engine, answer

tls = _tls


@pytest.fixture
def accepted(h, tls, tmp_path):
    row, binding, _ = prepared_group(h)
    w, _ = worker(h, binding)
    assert w.once()
    f = material(tmp_path, tls, group_row(h, row))
    engine = Engine()
    catalog = FileBackendCatalog(f.path, lambda c, g: engine.witness(g))
    tls.snapshot = lambda path: answer()
    app = create_app(
        h.service,
        h.db.run,
        "acceptance-catalog-test-secret-over-32-bytes",
        completion_catalog=catalog,
    )
    try:
        with TestClient(app) as client:
            yield SimpleNamespace(
                row=row,
                catalog=SimpleNamespace(profile_id=f.profile_id),
                actual=catalog,
                material=f,
                engine=engine,
                client=client,
                service=ServingBackendService(h.db.uow, catalog),
            )
    finally:
        catalog.close()


def test_signed_catalog_registration_scoped_token_tls_and_replay(h, tls, accepted):
    f = accepted
    before = snapshot(h)
    registered = register(h, f)
    assert registered.status_code == 200, registered.text
    token = issue(h, f).json()["token"]
    response = complete(h, f, token)
    assert response.status_code == 200 and response.json()["state"] == "Succeeded", response.text
    assert complete(h, f, token).json() == response.json()
    assert len(tls.calls) == 1 and token not in repr(tls.calls)
    assert snapshot(h) == before
    assert "fixture-dedicated-reader-secret" not in repr(query(h, "SELECT * FROM control.audit"))
    f.actual.close()
    restarted = FileBackendCatalog(f.material.path, lambda c, g: f.engine.witness(g))
    try:
        manager = ServingInvocationService(h.db.uow, catalog=restarted)
        assert manager.get(token, f.row["id"], response.json()["id"]) == response.json()
    finally:
        restarted.close()


@pytest.mark.parametrize("fault", ["artifact", "token", "approval", "signature"])
def test_drift_before_registration_or_new_intent_leaves_no_work(h, tls, accepted, fault):
    f = accepted
    if fault in {"artifact", "token"}:
        assert register(h, f).status_code == 200
    m = f.material
    if fault == "artifact":
        Path(m.profile["artifacts"]["completion"]).write_text("private corrupt artifact")
    elif fault == "token":
        tls.token.write_text("private rotated engine secret")
    elif fault == "approval":
        m.config["authority"]["epoch"] = str(uuid4())
        save_config(m)
    else:
        Path(m.profile["bundle_file"]).write_text("private corrupt bundle")
    before = snapshot(h)
    result = complete(h, f) if fault in {"artifact", "token"} else register(h, f)
    assert result.status_code == 503, result.text
    assert "private" not in result.text and "corrupt" not in result.text
    assert not tls.calls and not query(h, "SELECT * FROM control.serving_invocations")
    assert snapshot(h) == before


@pytest.mark.parametrize("stage", ["register-witness", "call-witness", "after-send"])
def test_artifact_changes_during_witness_or_send_fail_closed(h, tls, accepted, stage):
    f = accepted
    path = Path(f.material.profile["artifacts"]["worker_recovery"])
    original = path.read_bytes()
    if stage != "register-witness":
        assert register(h, f).status_code == 200
    before = snapshot(h)

    def corrupt(value):
        path.write_text("changed while request in progress")
        return value

    if stage == "after-send":
        tls.snapshot = lambda path: corrupt(answer())
    else:
        f.engine.proof = corrupt
    response = register(h, f) if stage == "register-witness" else complete(h, f)
    rows = query(h, "SELECT * FROM control.serving_invocations")
    if stage == "after-send":
        assert response.status_code == 200, response.text
        assert response.json()["state"] == "Unknown" and response.json()["response"] is None
        assert rows[0]["state"] == "Unknown" and len(tls.calls) == 1
        # Repairing artifacts/restarting catalog cannot erase the durable uncertain slot.
        write_private(path, original)
        tls.snapshot = lambda path: answer()
        assert complete(h, f).json() == response.json()
        assert complete(h, f, key="another").status_code == 409
        assert len(tls.calls) == 1
    else:
        assert response.status_code == 503, response.text
        assert not rows and not tls.calls
        if stage == "register-witness":
            assert not query(h, "SELECT * FROM control.serving_backends")
    assert snapshot(h) == before


def test_new_review_after_restart_requires_new_registry_generation(h, tls, accepted):
    f = accepted
    assert register(h, f).status_code == 200
    m = f.material
    m.configuration["credential_epoch"] = str(uuid4())
    from gpu_platform_evidence import digest

    m.body["configuration_sha256"] = digest(m.configuration)
    m.body["acceptance_id"] = str(uuid4())
    seal(m)
    replacement = FileBackendCatalog(m.path, lambda c, g: f.engine.witness(g))
    try:
        manager = ServingInvocationService(h.db.uow, catalog=replacement)
        with pytest.raises(Problem, match="ServingBackendChanged"):
            manager.complete(h.token, f.row["id"], {"prompt": "test"}, "before-registration")
        service = ServingBackendService(h.db.uow, replacement)
        registration = service.register(
            h.operator,
            f.row["id"],
            {"profile_id": m.profile_id, "revision": 1, "reason": "new synthetic review"},
            "replace-approved",
        )
        assert registration["revision"] == 3
        assert (
            manager.complete(h.token, f.row["id"], {"prompt": "test"}, "after-registration")[
                "state"
            ]
            == "Succeeded"
        )
        assert len(tls.calls) == 1
    finally:
        replacement.close()
