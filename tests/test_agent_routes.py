"""Explicit CPU selection, immutable bindings and coexistence with legacy trial runtimes."""

import copy
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

import psycopg
import pytest
from gpu_platform.adapters.agent_runtime import RoutedRuntime
from gpu_platform.application.worker import Worker
from gpu_platform_agent.cpu_journal import CpuJournal
from gpu_platform_agent.journal import ProtocolError, digest, initialize
from gpu_platform_agent.user_cpu_jobs import UserCpuConfig, UserCpuJobs
from test_agent_transport import Http, ready
from test_user_cpu_execution import UserApi, cpu_spec, drive_user, start, status
from test_user_cpu_execution import user_cpu as user_cpu
from test_user_submissions import create, spec, sql


def registration(h, identity, cfg, directory, routing):
    token = (directory / "agent.token").read_text()
    return {
        "id": identity["agent_id"],
        "source_id": identity["source_id"],
        "project_id": h.project,
        "cluster_uid": cfg["cluster_uid"],
        "namespace": cfg["namespace"],
        "runtime": identity["runtime"],
        "token_digest": hashlib.sha256(token.encode()).hexdigest(),
        "routing": routing,
        "reason": "route test fixture",
    }


def post(h, body, key=None, token=None):
    return h.client.post(
        "/api/v1/agents",
        json=body,
        headers={
            "Authorization": "Bearer " + (token or h.operator),
            "Idempotency-Key": key or body["id"],
        },
    )


def make_route(h, tmp_path, user_cpu, *, changes=None, register=True):
    bundle, _ = user_cpu
    directory = tmp_path / uuid4().hex
    identity = initialize(directory, UserCpuJobs.runtime)
    cfg = UserCpuConfig(
        {
            **bundle[2].values,
            "namespace": "gpu-platform-dev-p-route-" + uuid4().hex[:10],
            "namespace_uid": str(uuid4()),
            "scope_id": str(uuid4()),
        }
    )
    route = {
        "contract": "user-cpu-route-v1",
        "pool_id": cfg["pool_id"],
        "scope_id": cfg["scope_id"],
        "namespace_uid": cfg["namespace_uid"],
        "configuration_sha256": digest(cfg.values),
        "architecture": cfg["architecture"],
        "valid_until": (datetime.now(UTC) + timedelta(hours=1)).isoformat(),
        "storage_grants": [],
        "secret_grants": [],
        **(changes or {}),
    }
    body = registration(h, identity, cfg, directory, route)
    if register:
        result = post(h, body)
        assert result.status_code == 201, result.text
    api = UserApi(cfg, bundle[3][0])
    backend = UserCpuJobs(api, cfg)
    http = Http(h, identity, (directory / "agent.token").read_text())
    return SimpleNamespace(
        directory=directory,
        identity=identity,
        cfg=cfg,
        now=bundle[3],
        api=api,
        backend=backend,
        http=http,
        body=body,
        route=route,
    )


def test_routed_agent_executes_without_sending_to_legacy_agent(h, tmp_path, user_cpu):
    r = make_route(h, tmp_path, user_cpu)
    # An ineligible second route must not make the eligible candidate ambiguous.
    make_route(h, tmp_path, user_cpu, changes={"pool_id": str(uuid4())})
    row = create(h, cpu_spec(h)).json()
    result = start(h, row)
    assert result.status_code == 200, result.text
    assert result.json()["execution"]["agent_id"] == r.identity["agent_id"]
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    with CpuJournal(r.directory, r.backend, clock=lambda: r.now[0]) as journal:
        drive_user(h, worker, journal, r.http, row, "Running")
        # Newly registered matching routes cannot steal an already bound attempt.
        make_route(h, tmp_path, user_cpu)
        r.api.finish()
        r.now[0] += 2000
        final = drive_user(h, worker, journal, r.http, row, "Finished")
        assert final["execution"]["release_state"] == "ReleaseVerified"
        journal.cleanup(final["execution"]["attempt_id"])
    assert not user_cpu[1].request("/commands")["items"]
    assert sql(h, "SELECT DISTINCT agent_id::text FROM control.agent_commands") == [
        (r.identity["agent_id"],)
    ]
    assert not sql(h, "SELECT * FROM fake_runtime.executions")


@pytest.mark.parametrize(
    "fault", ["pool", "architecture", "storage", "secret", "disabled", "short-window"]
)
def test_ineligible_route_cannot_reserve_or_fall_back(h, tmp_path, user_cpu, fault):
    changes = {}
    if fault == "pool":
        changes["pool_id"] = str(uuid4())
    if fault == "architecture":
        changes["architecture"] = "arm64"
    if fault == "short-window":
        changes["valid_until"] = (datetime.now(UTC) + timedelta(seconds=10)).isoformat()
    r = make_route(h, tmp_path, user_cpu, changes=changes)
    body = cpu_spec(h)
    if fault == "storage":
        body["storage_refs"] = spec(h)["storage_refs"]
    if fault == "secret":
        body["secret_refs"] = [
            {
                "secret_id": "55555555-5555-4555-8555-555555555555",
                "key": "token",
                "environment_name": "TOKEN",
            }
        ]
    if fault == "disabled":
        result = h.client.patch(
            "/api/v1/agents/" + r.identity["agent_id"],
            json={"disabled": True, "reason": "maintenance"},
            headers={
                "Authorization": "Bearer " + h.operator,
                "Idempotency-Key": "disable",
                "If-Match": '"1"',
            },
        )
        assert result.status_code == 200, result.text
    row = create(h, body).json()
    result = start(h, row)
    assert result.status_code == 409, result.text
    assert not sql(h, "SELECT * FROM control.workloads")
    assert not sql(h, "SELECT * FROM control.outbox")


def test_ambiguous_routes_require_operator_resolution(h, tmp_path, user_cpu):
    make_route(h, tmp_path, user_cpu)
    make_route(h, tmp_path, user_cpu)
    row = create(h, cpu_spec(h)).json()
    result = start(h, row)
    assert (
        result.status_code == 409
        and result.json()["error"]["code"] == "UserExecutionRouteAmbiguous"
    )
    assert not sql(h, "SELECT * FROM control.workloads")


@pytest.mark.parametrize("field", ["configuration_sha256", "scope_id", "namespace_uid"])
def test_agent_rejects_operator_metadata_that_does_not_match_local_configuration(
    h, tmp_path, user_cpu, field
):
    value = "f" * 64 if field == "configuration_sha256" else str(uuid4())
    r = make_route(h, tmp_path, user_cpu, changes={field: value})
    row = create(h, cpu_spec(h)).json()
    assert start(h, row).status_code == 200
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    worker.once()
    with CpuJournal(r.directory, r.backend, clock=lambda: r.now[0]) as journal:
        with pytest.raises(ProtocolError, match="route/configuration mismatch"):
            journal.record_intent(r.http.request("/commands")["items"][0])
    assert r.api.job is r.api.net is None
    assert status(h, row)["reservation_active"]


@pytest.mark.parametrize(
    "column,value",
    [
        ("routing", None),
        ("namespace", "changed"),
        ("cluster_uid", "changed"),
        ("runtime", "local-simulated"),
    ],
)
def test_registered_route_identity_is_database_immutable(h, tmp_path, user_cpu, column, value):
    r = make_route(h, tmp_path, user_cpu)
    from psycopg import sql as q

    with pytest.raises(psycopg.Error):
        with psycopg.connect(h.dsn) as c:
            c.execute(
                q.SQL("UPDATE control.agents SET {}=%s WHERE id=%s").format(q.Identifier(column)),
                (value, r.identity["agent_id"]),
            )


def test_bound_attempt_cannot_be_reassigned(h, tmp_path, user_cpu):
    r = make_route(h, tmp_path, user_cpu)
    row = create(h, cpu_spec(h)).json()
    result = start(h, row).json()
    other = make_route(h, tmp_path, user_cpu)
    with pytest.raises(psycopg.Error, match="binding is immutable"):
        sql(
            h,
            "UPDATE control.attempts SET agent_id=%s WHERE id=%s",
            (other.identity["agent_id"], result["execution"]["attempt_id"]),
        )
    assert sql(h, "SELECT agent_id::text FROM control.attempts") == [(r.identity["agent_id"],)]


def test_disabling_selected_agent_never_reroutes_authorize_or_stop(h, tmp_path, user_cpu):
    r = make_route(h, tmp_path, user_cpu)
    row = create(h, cpu_spec(h)).json()
    result = start(h, row).json()
    other = make_route(h, tmp_path, user_cpu)
    response = h.client.patch(
        "/api/v1/agents/" + r.identity["agent_id"],
        json={"disabled": True, "reason": "fence route"},
        headers={
            "Authorization": "Bearer " + h.operator,
            "Idempotency-Key": "disable",
            "If-Match": '"1"',
        },
    )
    assert response.status_code == 200, response.text
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    for _ in range(3):
        ready(h)
        worker.cycle()
    current = status(h, row)
    assert current["execution"]["desired"] == "Cancel" and current["reservation_active"]
    assert current["execution"]["agent_id"] == result["execution"]["agent_id"]
    assert not other.http.request("/commands")["items"]
    assert not sql(h, "SELECT * FROM control.agent_commands")


def test_concurrent_start_pins_one_attempt_and_one_route(h, tmp_path, user_cpu):
    r = make_route(h, tmp_path, user_cpu)
    row = create(h, cpu_spec(h)).json()
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: start(h, row), range(2)))
    assert [v.status_code for v in results] == [200, 200]
    assert results[0].json() == results[1].json()
    assert sql(h, "SELECT agent_id::text FROM control.attempts") == [(r.identity["agent_id"],)]


def test_registration_permissions_replay_expiry_and_namespace_collision(h, tmp_path, user_cpu):
    r = make_route(h, tmp_path, user_cpu, register=False)
    assert post(h, r.body, token=h.token).status_code == 403
    first = post(h, r.body)
    assert first.status_code == 201, first.text
    assert post(h, r.body).json() == first.json()
    replacement = copy.deepcopy(r.body)
    replacement["routing"]["architecture"] = "arm64"
    assert post(h, replacement).status_code == 409
    replacement = copy.deepcopy(r.body)
    replacement["id"] = str(uuid4())
    replacement["token_digest"] = "f" * 64
    assert post(h, replacement).status_code == 409
    expired = make_route(
        h,
        tmp_path,
        user_cpu,
        register=False,
        changes={"valid_until": (datetime.now(UTC) - timedelta(seconds=1)).isoformat()},
    )
    assert post(h, expired.body).status_code == 422
    wrong = make_route(h, tmp_path, user_cpu, register=False)
    wrong.body["runtime"] = "kubernetes-ddp-volcano-experimental"
    assert post(h, wrong.body).status_code == 422


def test_cli_register_sends_validated_routing_file(h, tmp_path, user_cpu, monkeypatch):
    from contextlib import contextmanager

    import gpu_platform_cli.main as cli
    from gpu_platform_cli.main import app
    from typer.testing import CliRunner

    r = make_route(h, tmp_path, user_cpu, register=False)
    file = tmp_path / "routing.json"
    file.write_text(json.dumps(r.route))

    class Client:
        def register_agent(self, values, key):
            response = post(h, values, key)
            assert response.status_code == 201, response.text
            return response.json()

    @contextmanager
    def connection(ctx):
        yield Client()

    monkeypatch.setattr(cli, "connection", connection)
    result = CliRunner().invoke(
        app,
        [
            "agent",
            "register",
            str(r.directory),
            "--project",
            h.project,
            "--cluster-uid",
            r.cfg["cluster_uid"],
            "--namespace",
            r.cfg["namespace"],
            "--key",
            "cli-route",
            "--reason",
            "operator route",
            "--routing",
            str(file),
        ],
    )
    assert result.exit_code == 0, result.output
    from gpu_platform_contracts.agent_routes import AgentRoute

    assert AgentRoute.model_validate(
        json.loads(result.output)["routing"]
    ) == AgentRoute.model_validate(r.route)
