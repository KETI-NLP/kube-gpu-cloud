"""Temporary DB and real loopback Kubernetes/engine TLS; runtime signatures remain synthetic."""

from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from gpu_platform.adapters.lws_runtime import LwsHTTPS, LwsRuntime
from gpu_platform.adapters.serving_catalog import FileBackendCatalog
from gpu_platform.adapters.serving_graph import ServingGraphReader
from gpu_platform.transport.api import create_app
from test_quota_accounting import query
from test_reader_provider_https import tls as _tls
from test_serving_backends import complete, issue, register, snapshot
from test_serving_catalog import material, write_private
from test_serving_groups import group_row, prepared_group, worker
from test_serving_invocations import answer
from test_serving_witness import graph_material, witness_material

tls = _tls


@pytest.fixture
def accepted(h, tls, tmp_path):
    row, binding, _ = prepared_group(h)
    w, _ = worker(h, binding)
    assert w.once()
    g = group_row(h, row)
    m = material(tmp_path, tls, g)
    f = witness_material(tmp_path, graph_material(g, m.configuration))
    v = tls.values
    api = LwsHTTPS(v["server"], v["ca_file"], v["ca_sha256"], v["token_file"])
    f.witness.graph = ServingGraphReader(LwsRuntime(api))
    f.after_send = lambda: None

    def response(path):
        if path == "/v1/completions":
            f.after_send()
            return answer()
        return f.objects[path]

    tls.snapshot_all = response
    catalog = FileBackendCatalog(m.path, f.witness)
    app = create_app(
        h.service,
        h.db.run,
        "witness-integration-fixture-secret-over-32",
        completion_catalog=catalog,
    )
    try:
        with TestClient(app) as client:
            yield SimpleNamespace(
                row=row, catalog=SimpleNamespace(profile_id=m.profile_id), client=client, witness=f
            )
    finally:
        catalog.close()
        api.close()


def test_independent_graph_registration_call_and_no_resend(h, accepted, tls):
    f = accepted
    before = snapshot(h)
    registered = register(h, f)
    assert registered.status_code == 200, registered.text
    token = issue(h, f).json()["token"]
    result = complete(h, f, token)
    assert result.status_code == 200 and result.json()["state"] == "Succeeded", result.text
    sent = list(tls.calls)
    assert complete(h, f, token).json() == result.json()
    assert tls.calls == sent
    assert sum(path == "/v1/completions" for _, path, _ in tls.calls) == 1
    assert all(method == "GET" for method, path, _ in tls.calls if path != "/v1/completions")
    assert token not in repr(tls.calls)
    assert snapshot(h) == before


@pytest.mark.parametrize("stage", ["registration", "before-call", "after-send"])
def test_revoked_observer_blocks_new_work_and_preserves_uncertain_slot(h, accepted, tls, stage):
    f, w = accepted, accepted.witness
    raw = w.path.read_bytes()
    if stage != "registration":
        assert register(h, f).status_code == 200
    before = snapshot(h)
    if stage == "after-send":
        w.after_send = w.path.unlink
    else:
        w.path.unlink()
    response = register(h, f) if stage == "registration" else complete(h, f)
    sent = [p for _, p, _ in tls.calls if p == "/v1/completions"]
    if stage == "after-send":
        assert response.status_code == 200 and response.json()["state"] == "Unknown", response.text
        assert response.json()["response"] is None and len(sent) == 1
        write_private(w.path, raw)
        assert complete(h, f).json() == response.json()
        assert complete(h, f, key="new-request").status_code == 409
        assert sum(p == "/v1/completions" for _, p, _ in tls.calls) == 1
    else:
        assert response.status_code == 503, response.text
        assert not sent and not query(h, "SELECT * FROM control.serving_invocations")
        if stage == "registration":
            assert not query(h, "SELECT * FROM control.serving_backends")
    assert snapshot(h) == before


@pytest.mark.parametrize("fault", ["image", "loaded-model", "generation-race"])
def test_ready_pods_and_valid_catalog_do_not_override_failed_measurement(h, accepted, tls, fault):
    f, w = accepted, accepted.witness
    assert register(h, f).status_code == 200
    before = snapshot(h)
    if fault == "image":
        w.pods[1]["status"]["containerStatuses"][0]["imageID"] = "sha256:" + "0" * 64
    elif fault == "loaded-model":
        w.mutate = lambda body: body["ranks"][1].update(model_sha256="0" * 64)
    else:
        w.after = lambda: w.pods[1]["status"]["containerStatuses"][0].update(restartCount=1)
    response = complete(h, f)
    assert response.status_code == 503, response.text
    assert not query(h, "SELECT * FROM control.serving_invocations")
    assert all(p != "/v1/completions" for _, p, _ in tls.calls)
    assert snapshot(h) == before
