"""Temporary PostgreSQL + fault Kubernetes fixtures; no live cluster mutations."""

# ruff: noqa: F811
import json
from types import SimpleNamespace
from urllib.error import URLError
from uuid import uuid4

import psycopg
import pytest
from conftest import query
from gpu_platform_agent.cpu_journal import CpuJournal
from gpu_platform_agent.journal import ProtocolError, digest
from test_cpu_jobs import cpu, enroll  # noqa: F401
from test_failure_boundaries import inventory_api


def headers(h, key="inventory", revision=None, token=None):
    result = {"Authorization": "Bearer " + (token or h.operator), "Idempotency-Key": key}
    if revision is not None:
        result["If-Match"] = f'"{revision}"'
    return result


def show(h, m, token=None):
    return h.client.get(
        "/api/v1/inventory-scopes/" + m.identity["agent_id"], headers=headers(h, token=token)
    )


def review(h, m, **kwargs):
    scope = show(h, m).json()
    return h.client.post(
        "/api/v1/inventory-scopes/" + m.identity["agent_id"] + "/reviews",
        json={
            "reason": "reviewed clean namespace",
            "scan_digest": kwargs.get("digest", scope["scan_digest"]),
        },
        headers=headers(
            h,
            kwargs.get("key", "review"),
            kwargs.get("revision", scope["revision"]),
            kwargs.get("token"),
        ),
    )


@pytest.fixture
def managed(h, cpu):
    directory, identity, cfg, now, api, backend = cpu
    http = enroll(h, cpu)
    extra = inventory_api(api)
    with CpuJournal(directory, backend, clock=lambda: now[0], inventory=True) as journal:
        manager = journal.inventory_control
        manager.enable()
        r = h.client.post(
            "/api/v1/inventory-scopes/" + identity["agent_id"],
            json={"namespace_uid": cfg["namespace_uid"], "reason": "managed test"},
            headers=headers(h, "bind"),
        )
        assert r.status_code == 200, r.text
        journal.inventory()
        manager.sync(http)
        yield SimpleNamespace(
            journal=journal,
            manager=manager,
            identity=identity,
            cfg=cfg,
            http=http,
            extra=extra,
            cpu=cpu,
        )


def unchanged(h):
    return {
        t: query(h, f"SELECT * FROM control.{t} ORDER BY 1")
        for t in ("reservations", "usage_intervals", "ledger", "credit_holds", "investigations")
    }


def test_review_apply_replay_events_and_accounting_isolation(h, managed):
    m = managed
    before = unchanged(h)
    assert show(h, m, token=h.token).status_code == 200
    assert show(h, m, token=h.bob).status_code == 404
    assert show(h, m).json()["state"] == "Quarantined"
    with pytest.raises(ProtocolError):
        m.journal.check_create()
    with pytest.raises(ProtocolError, match="local clear"):
        m.journal.clear_quarantine(digest(m.journal.scope_status()), "local bypass")
    r = review(h, m)
    assert r.status_code == 200, r.text
    assert r.json()["state"] == "ClearRequested"
    original = r.json()
    replay = review(h, m, revision=original["revision"] - 1)
    assert replay.status_code == 200 and replay.json() == original
    m.manager.sync(m.http)
    m.journal.check_create()
    assert not m.journal.scope_status()["quarantined"]
    assert show(h, m).json()["state"] == "Clear"
    assert unchanged(h) == before
    m.journal.inventory()
    m.manager.sync(m.http)
    m.journal.check_create()
    endpoint = "/api/v1/inventory-scopes/" + m.identity["agent_id"] + "/events"
    page = h.client.get(endpoint, params={"limit": 2}, headers=h.headers).json()
    assert len(page["items"]) == 2 and page["next_after_revision"] == 2
    rest = h.client.get(endpoint, params={"after_revision": 2}, headers=h.headers).json()["items"]
    assert any(e["kind"] == "ClearCommitted" for e in rest)
    assert len(query(h, "SELECT * FROM control.inventory_clear_requests")) == 1
    with pytest.raises(psycopg.errors.RaiseException), psycopg.connect(h.dsn) as c:
        c.execute("DELETE FROM control.inventory_decisions")


@pytest.mark.parametrize("fault", ["stale-revision", "digest", "user", "missing-match"])
def test_review_cas_and_current_permissions(h, managed, fault):
    m = managed
    if fault == "missing-match":
        response = h.client.post(
            "/api/v1/inventory-scopes/" + m.identity["agent_id"] + "/reviews",
            json={"reason": "review", "scan_digest": show(h, m).json()["scan_digest"]},
            headers=headers(h),
        )
        assert response.status_code == 428
    else:
        opts = (
            {"revision": 999}
            if fault == "stale-revision"
            else {"digest": "f" * 64}
            if fault == "digest"
            else {"token": h.token}
        )
        response = review(h, m, **opts)
        assert response.status_code == (403 if fault == "user" else 409), response.text
    assert not query(h, "SELECT * FROM control.inventory_clear_requests")


@pytest.mark.parametrize(
    "fault", ["source", "namespace", "seq", "same-seq-content", "user-token", "disabled-agent"]
)
def test_scan_identity_order_and_auth(h, managed, fault):
    m = managed
    before = show(h, m).json()
    body = {
        **m.manager.evidence(),
        "source_id": m.identity["source_id"],
        "seq": m.manager.read("seq") + 1,
    }
    if fault == "source":
        body["source_id"] = str(uuid4())
    if fault == "namespace":
        body["namespace_uid"] = str(uuid4())
    if fault == "seq":
        body["seq"] += 1
    if fault == "same-seq-content":
        body["seq"] -= 1
        body["quarantined"] = False
    if fault == "disabled-agent":
        with psycopg.connect(h.dsn) as c:
            c.execute(
                "UPDATE control.agents SET disabled=true WHERE id=%s", (m.identity["agent_id"],)
            )
    token = h.token if fault == "user-token" else m.http.credential
    r = h.client.post(
        "/api/v1/agents/" + m.identity["agent_id"] + "/inventory/scans",
        json=body,
        headers={"Authorization": "Bearer " + token},
    )
    assert r.status_code == (401 if fault in {"user-token", "disabled-agent"} else 409), r.text
    assert show(h, m).json() == before


@pytest.mark.parametrize("fault", ["role-revoked", "disabled", "revision-changed", "stale-scan"])
def test_approval_cannot_survive_authority_change_or_staleness(h, managed, fault):
    m = managed
    assert review(h, m).status_code == 200
    with psycopg.connect(h.dsn) as c:
        if fault == "stale-scan":
            c.execute(
                "UPDATE control.inventory_scopes SET scanned_at=clock_timestamp()-interval '61 seconds'"
            )
        else:
            value = {
                "role-revoked": "policy_admin=false",
                "disabled": "disabled=true",
                "revision-changed": "revision=revision+1",
            }[fault]
            c.execute("UPDATE control.principals SET " + value + " WHERE subject='local-operator'")
    reply = m.http.request("/inventory/control")
    assert not reply["permit"] and reply["command"] is None
    assert reply["scope"]["state"] == "Quarantined"
    with pytest.raises(ProtocolError):
        m.journal.check_create()
    assert (
        query(h, "SELECT receipt FROM control.inventory_decisions")[0]["receipt"]["outcome"]
        == "Rejected"
    )


def test_changed_inventory_invalidates_review_and_never_adopts_or_deletes(h, managed):
    m = managed
    assert review(h, m).status_code == 200
    orphan = {"metadata": {"name": "orphan", "uid": str(uuid4())}}
    m.extra["jobs"] = [orphan]
    m.journal.inventory()
    m.manager.sync(m.http)
    assert show(h, m).json()["state"] == "Quarantined"
    assert m.extra["jobs"] == [orphan]
    with pytest.raises(ProtocolError):
        m.journal.check_create()
    assert review(h, m, key="unsafe").status_code == 409
    m.extra["jobs"] = []
    m.journal.inventory()
    m.manager.sync(m.http)
    assert review(h, m, key="resolved").status_code == 200
    m.manager.sync(m.http)
    m.journal.check_create()


@pytest.mark.parametrize("stage", ["scan", "decision"])
def test_lost_ack_replays_after_journal_restart(h, managed, stage):
    m = managed
    if stage == "decision":
        assert review(h, m).status_code == 200

    class Lose:
        lost = False

        def request(self, path, body=None):
            result = m.http.request(path, body)
            if not self.lost and (
                path.endswith("/scans") if stage == "scan" else path.endswith(":ack")
            ):
                self.lost = True
                raise URLError("lost response after commit")
            return result

    with pytest.raises(URLError):
        m.manager.sync(Lose())
    with pytest.raises(ProtocolError):
        m.journal.check_create()
    m.journal.__exit__(None, None, None)
    directory, _, _, now, _, backend = m.cpu
    with CpuJournal(directory, backend, clock=lambda: now[0]) as reopened:
        assert reopened.inventory_control.enabled and reopened.inventory_enabled
        with pytest.raises(ProtocolError):
            reopened.clear_quarantine(digest(reopened.scope_status()), "bypass")
        reopened.inventory()
        reopened.inventory_control.sync(m.http)
        if stage == "decision":
            reopened.check_create()
        else:
            with pytest.raises(ProtocolError):
                reopened.check_create()
    # Managed fixture already closed explicitly; __exit__ is harmless for sqlite/lock.


def test_audit_failure_rolls_back_review_and_idempotency(h, managed):
    m = managed
    before = show(h, m).json()
    with psycopg.connect(h.dsn) as c:
        c.execute(
            "CREATE FUNCTION control.fail_inventory_audit() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'injected'; END $$"
        )
        c.execute(
            "CREATE TRIGGER fail_inventory_audit BEFORE INSERT ON control.audit FOR EACH ROW EXECUTE FUNCTION control.fail_inventory_audit()"
        )
    assert review(h, m).status_code == 503
    assert show(h, m).json() == before
    assert not query(h, "SELECT * FROM control.inventory_clear_requests")


def test_competing_reviews_have_one_effect_and_fresh_scan_keeps_revision(h, managed):
    from concurrent.futures import ThreadPoolExecutor

    m = managed
    scope = show(h, m).json()
    m.journal.inventory()
    m.manager.sync(m.http)
    assert show(h, m).json()["revision"] == scope["revision"]
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(
            pool.map(lambda key: review(h, m, key=key, revision=scope["revision"]), ["one", "two"])
        )
    assert sorted(r.status_code for r in results) == [200, 409]
    assert len(query(h, "SELECT * FROM control.inventory_clear_requests")) == 1


def test_revocation_between_poll_and_ack_keeps_gate_closed(h, managed):
    m = managed
    assert review(h, m).status_code == 200

    class Revoke:
        def request(self, path, body=None):
            if path.endswith(":ack"):
                with psycopg.connect(h.dsn) as c:
                    c.execute(
                        "UPDATE control.principals SET policy_admin=false,revision=revision+1 WHERE subject='local-operator'"
                    )
            return m.http.request(path, body)

    m.manager.sync(Revoke())
    with pytest.raises(ProtocolError):
        m.journal.check_create()
    receipt = query(h, "SELECT receipt FROM control.inventory_decisions")[0]["receipt"]
    assert receipt["outcome"] == "Rejected"
    assert m.journal.scope_status()["quarantined"]


def test_committed_clear_with_lost_ack_cannot_reopen_after_revocation(h, managed):
    m = managed
    assert review(h, m).status_code == 200

    class Lose:
        def request(self, path, body=None):
            result = m.http.request(path, body)
            if path.endswith(":ack"):
                raise URLError("commit response lost")
            return result

    with pytest.raises(URLError):
        m.manager.sync(Lose())
    with psycopg.connect(h.dsn) as c:
        c.execute(
            "UPDATE control.principals SET disabled=true,revision=revision+1 WHERE subject='local-operator'"
        )
    result = m.manager.sync(m.http)
    assert result["receipt"]["outcome"] == "Accepted" and not result["permit"]
    assert result["scope"]["state"] == "Quarantined"
    with pytest.raises(ProtocolError):
        m.journal.check_create()


def test_receipt_commit_failure_retries_original_intent(h, managed):
    import sqlite3

    m = managed
    assert review(h, m).status_code == 200
    m.journal.c.execute(
        "CREATE TRIGGER local_fail BEFORE INSERT ON meta WHEN NEW.key='inventory_control:accepted' BEGIN SELECT RAISE(ABORT,'local commit failed'); END"
    )
    with pytest.raises(sqlite3.IntegrityError):
        m.manager.sync(m.http)
    assert m.manager.read("decision") is not None and m.journal.scope_status()["quarantined"]
    m.journal.c.execute("DROP TRIGGER local_fail")
    m.manager.sync(m.http)
    m.journal.check_create()
    assert len(query(h, "SELECT * FROM control.inventory_decisions")) == 1


def test_wrong_receipt_is_not_permission(h, managed):
    m = managed
    assert review(h, m).status_code == 200

    class WrongScope:
        def request(self, path, body=None):
            result = m.http.request(path, body)
            if path.endswith("/control"):
                result["scope"]["cluster_uid"] = str(uuid4())
            return result

    with pytest.raises(ProtocolError, match="scope mismatch"):
        m.manager.sync(WrongScope())
    with pytest.raises(ProtocolError):
        m.journal.check_create()

    class Wrong:
        def request(self, path, body=None):
            result = m.http.request(path, body)
            if path.endswith(":ack"):
                result["receipt"]["agent_id"] = str(uuid4())
            return result

    with pytest.raises(ProtocolError, match="receipt"):
        m.manager.sync(Wrong())
    assert m.manager.read("decision") is not None
    with pytest.raises(ProtocolError):
        m.journal.check_create()
    m.manager.sync(m.http)
    m.journal.check_create()


def test_oversized_inventory_is_bounded_and_not_complete(h, managed):
    m = managed
    issue = {"kind": "Pod", "name": "x" * 253, "uid": "u" * 128, "reason": "UnjournaledOwner"}
    m.journal._save_scope(
        {**m.journal.scope_status(), "issues": [issue] * 300, "quarantined": True}
    )
    m.manager.sync(m.http)
    scope = show(h, m).json()
    assert not scope["scan"]["scan_complete"]
    assert len(json.dumps(scope["scan"])) < 62000 and len(scope["scan"]["issues"]) < 200
    assert len(m.journal.scope_status()["issues"]) == 300
    assert review(h, m).status_code == 409


def test_binding_is_explicit_immutable_and_agent_cannot_administer(h, cpu):
    directory, identity, cfg, now, api, backend = cpu
    http = enroll(h, cpu)
    inventory_api(api)
    with CpuJournal(directory, backend, clock=lambda: now[0], inventory=True) as journal:
        assert not journal.inventory_control.enabled
        journal.inventory()
        journal.check_create()
        assert http.raw("/inventory/control").status_code == 404
        journal.inventory_control.enable()
        with pytest.raises(ProtocolError):
            journal.check_create()
        path = "/api/v1/inventory-scopes/" + identity["agent_id"]
        body = {"namespace_uid": cfg["namespace_uid"], "reason": "explicit opt in"}
        assert (
            h.client.post(path, json=body, headers=headers(h, token=http.credential)).status_code
            == 401
        )
        first = h.client.post(path, json=body, headers=headers(h, "bind"))
        assert first.status_code == 200
        assert h.client.post(path, json=body, headers=headers(h, "bind")).json() == first.json()
        assert (
            h.client.post(
                path, json={**body, "namespace_uid": str(uuid4())}, headers=headers(h, "other")
            ).status_code
            == 409
        )


def test_scope_control_outage_does_not_block_existing_stop(h, managed, submit):
    from uuid import UUID

    from gpu_platform.adapters.agent_runtime import RoutedRuntime
    from gpu_platform.application.worker import Worker
    from gpu_platform_agent.main import run_cycle
    from test_agent_transport import drive, ready
    from test_cpu_jobs import cpu_spec

    m = managed
    item = submit(body=cpu_spec(h)).json()
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    for _ in range(3):
        ready(h)
        worker.cycle()
        run_cycle(m.journal, m.http)
    assert m.cpu[4].job is None
    assert (
        query(h, "SELECT error FROM control.outbox WHERE action='Authorize'")[0]["error"]
        == "InventoryQuarantined"
    )
    assert review(h, m).status_code == 200
    m.manager.sync(m.http)
    drive(h, worker, m.journal, m.http, item["workload_id"], "Running")
    workload = UUID(item["workload_id"])
    h.service.cancel(h.token, workload, "stop during control outage", 1, "cancel")
    ready(h)
    worker.cycle()

    class Down:
        def request(self, path, body=None):
            if path.startswith("/inventory/"):
                assert m.cpu[4].job["spec"]["activeDeadlineSeconds"] == 1
                raise URLError("control down")
            return m.http.request(path, body)

    assert run_cycle(m.journal, Down()) is False
    assert m.cpu[4].job["spec"]["activeDeadlineSeconds"] == 1
    assert m.manager.status()["last_error"] == "InventoryControlUnavailable"
    assert h.service.usage(h.token, UUID(h.project))["reserved_cpu_millicores"] == 250
    with pytest.raises(ProtocolError):
        m.journal.check_create()


def test_scope_listing_and_review_replay_recheck_current_access(h, managed):
    m = managed
    path = "/api/v1/inventory-scopes"
    r = h.client.get(path, params={"project_id": h.project, "limit": 1}, headers=h.headers)
    assert r.status_code == 200 and r.json()["items"][0]["agent_id"] == m.identity["agent_id"]
    assert (
        h.client.get(path, params={"project_id": h.other_project}, headers=h.headers).status_code
        == 404
    )
    assert review(h, m).status_code == 200
    with psycopg.connect(h.dsn) as c:
        c.execute(
            "UPDATE control.principals SET policy_admin=false,revision=revision+1 WHERE subject='local-operator'"
        )
    assert review(h, m, revision=show(h, m).json()["revision"] - 1).status_code == 403


def test_fresh_scan_cannot_extend_pending_review_deadline(h, managed):
    m = managed
    with psycopg.connect(h.dsn) as c:
        c.execute(
            "CREATE FUNCTION control.old_review() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN NEW.created_at=clock_timestamp()-interval '61 seconds'; RETURN NEW; END $$"
        )
        c.execute(
            "CREATE TRIGGER old_review BEFORE INSERT ON control.inventory_clear_requests FOR EACH ROW EXECUTE FUNCTION control.old_review()"
        )
    assert review(h, m).status_code == 200
    m.journal.inventory()
    m.manager.sync(m.http)
    assert show(h, m).json()["state"] == "Quarantined"
    with pytest.raises(ProtocolError):
        m.journal.check_create()


def test_real_http_cli_inventory_review_and_agent_receipt(h, managed, tmp_path):
    import socket
    import subprocess
    import sys
    import time

    import httpx
    from gpu_platform_agent.main import Transport

    m = managed
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    cfg = tmp_path / "server.json"
    cfg.write_text(
        json.dumps(
            {
                "profile": "local",
                "database_url": h.dsn,
                "cursor_secret": "inventory-cli-loopback-secret-at-least-32",
            }
        )
    )
    token = tmp_path / "operator.token"
    token.write_text(h.operator)
    token.chmod(0o600)
    url = f"http://127.0.0.1:{port}"
    server = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "gpu_platform.entrypoints.main",
            "api",
            "--config",
            str(cfg),
            "--port",
            str(port),
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    def cli(*args):
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "gpu_platform_cli.main",
                "--url",
                url,
                "--token-file",
                str(token),
                "agent",
                *args,
            ],
            capture_output=True,
            text=True,
            timeout=15,
        )
        assert result.returncode == 0, result.stderr
        return json.loads(result.stdout)

    try:
        for _ in range(100):
            try:
                if (
                    httpx.get(
                        url + "/api/v1/capabilities", headers=h.headers, timeout=0.2
                    ).status_code
                    == 200
                ):
                    break
            except httpx.HTTPError:
                pass
            time.sleep(0.05)
        else:
            raise AssertionError("HTTP server not ready")
        agent = m.identity["agent_id"]
        assert (
            cli(
                "inventory-bind",
                agent,
                m.cfg["namespace_uid"],
                "--reason",
                "managed test",
                "--key",
                "bind",
            )["state"]
            == "Quarantined"
        )
        assert cli("inventory-list", h.project)["items"][0]["agent_id"] == agent
        scope = cli("inventory-show", agent)
        result = cli(
            "inventory-review",
            agent,
            scope["scan_digest"],
            "--revision",
            str(scope["revision"]),
            "--key",
            "cli-review",
            "--reason",
            "reviewed fixture scope",
        )
        assert result["state"] == "ClearRequested"
        m.manager.sync(Transport(url, agent, m.http.credential))
        m.journal.check_create()
        assert cli("inventory-show", agent)["state"] == "Clear"
        assert cli("inventory-events", agent)["items"][-1]["kind"] == "ClearCommitted"
    finally:
        server.terminate()
        server.wait(timeout=10)


def test_local_manage_cli_persists_mode_and_rejects_local_clear(cpu, monkeypatch, capsys, tmp_path):
    import sys

    from gpu_platform_agent.main import main

    directory, _, cfg, _, api, _ = cpu
    inventory_api(api)
    path = tmp_path / "config.json"
    path.write_text(json.dumps(cfg.values))
    monkeypatch.setattr("gpu_platform_agent.kubernetes_http.KubernetesHTTPS", lambda config: api)

    def invoke(command, *args):
        monkeypatch.setattr(
            sys,
            "argv",
            [
                "agent",
                command,
                "--directory",
                str(directory),
                "--kubernetes-config",
                str(path),
                *args,
            ],
        )
        main()
        return json.loads(capsys.readouterr().out)

    assert invoke("manage-inventory")["mode"] == "central"
    status = invoke("status")
    assert status["inventory_control"]["mode"] == "central" and status["inventory"]["quarantined"]
    with pytest.raises(SystemExit) as error:
        invoke(
            "clear-quarantine", "--inventory-digest", status["digest"], "--reason", "cannot bypass"
        )
    assert error.value.code == 2


from test_ddp_jobs import ddp  # noqa: E402,F401


def test_managed_ddp_quarantine_and_review_preserve_live_credit(h, ddp, submit):
    from uuid import UUID

    from gpu_platform.adapters.agent_runtime import RoutedRuntime
    from gpu_platform.application.worker import Worker
    from test_agent_transport import drive
    from test_credit_execution import balance, hold, setup
    from test_credit_management import headers as credit_headers
    from test_ddp_jobs import ddp_spec

    setup(h)
    version = str(query(h, "SELECT id FROM control.rate_versions")[0]["id"])
    assert (
        h.client.put(
            f"/api/v1/credit/rate-bindings/{h.project}/ddp-smoke",
            json={
                "version_id": version,
                "tier": "test",
                "classes": {"gpu": "gpu", "cpu": "cpu", "memory": "memory"},
                "cleanup_margin_ms": 30000,
                "reason": "scope control isolation",
            },
            headers=credit_headers(h, "scope-binding"),
        ).status_code
        == 200
    )
    http = enroll(h, ddp)
    item = submit(body=ddp_spec(h)).json()
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    directory, identity, cfg, now, api, backend = ddp
    extra = inventory_api(api)
    with CpuJournal(directory, backend, clock=lambda: now[0], inventory=True) as journal:
        drive(h, worker, journal, http, item["workload_id"], "Running")
        assert hold(h)["initial_microcredits"] == 240000  # Two GPUs: startup + runtime + cleanup.
        before = unchanged(h)
        credit_before = balance(h)
        journal.inventory_control.enable()
        r = h.client.post(
            "/api/v1/inventory-scopes/" + identity["agent_id"],
            json={"namespace_uid": cfg["namespace_uid"], "reason": "adopt control of existing run"},
            headers=headers(h, "bind"),
        )
        assert r.status_code == 200, r.text
        extra["services"] = [{"metadata": {"name": "orphan", "uid": str(uuid4())}}]
        journal.inventory()
        journal.inventory_control.sync(http)
        m = SimpleNamespace(identity=identity)
        assert review(h, m).status_code == 409
        scope = show(h, m).json()
        attempt = h.service.workload(h.token, UUID(item["workload_id"]))["attempt_id"]
        linked = h.client.post(
            "/api/v1/inventory-scopes/" + identity["agent_id"] + "/attempt-links",
            json={
                "attempt_id": str(attempt),
                "source_id": identity["source_id"],
                "namespace_uid": cfg["namespace_uid"],
                "scan_digest": scope["scan_digest"],
                "reason": "running DDP is contextual evidence, not orphan ownership",
            },
            headers=headers(h, "link-running-ddp", scope["revision"]),
        )
        assert linked.status_code == 200, linked.text
        assert unchanged(h) == before
        extra["services"] = []
        journal.inventory()
        journal.inventory_control.sync(http)
        assert review(h, m).status_code == 200
        journal.inventory_control.sync(http)
        journal.check_create()
        assert unchanged(h) == before
        assert {k: v for k, v in balance(h).items() if k != "as_of"} == {
            k: v for k, v in credit_before.items() if k != "as_of"
        }
        assert h.service.usage(h.token, UUID(h.project))["reserved_gpu_units"] == 2
        assert hold(h)["state"] != "Released"
        # Access approval/revocation cannot settle a running allocation or clear inventory.
        from test_access_leases import change as lease_change
        from test_access_leases import create as lease_create

        before_scope = show(h, m).json()
        lease = lease_create(h, m).json()
        approved = lease_change(h, lease, "approve").json()
        assert approved["state"] == "Approved"
        objects = h.client.get(
            f"/api/v1/cluster-access-leases/{approved['id']}/attempts/{attempt}/objects",
            headers=h.headers,
        )
        assert objects.status_code == 200, objects.text
        assert len(objects.json()["items"]) == 4
        assert {e["rank"] for e in objects.json()["items"]} == {0, 1}
        assert unchanged(h) == before
        from secrets import token_bytes

        from gpu_platform.adapters.access_signer import AUDIENCE, LocalAccessSigner
        from gpu_platform.application.access_credentials import AccessCredentialService
        from gpu_platform.domain.models import Problem

        signer = LocalAccessSigner(uuid4(), uuid4(), token_bytes(32))
        issuer = AccessCredentialService(h.db.uow, signer)
        issuer.activate(h.operator, 0, "DDP accounting isolation", "issuer-ddp")
        issued = issuer.issue(h.token, UUID(approved["id"]), AUDIENCE)
        assert (
            str(issuer.authorize(issued["token"], lambda grant: grant.lease_id)) == approved["id"]
        )
        revoked = lease_change(h, approved, "revoke").json()
        with pytest.raises(Problem):
            issuer.authorize(issued["token"], lambda _: pytest.fail("revoked consumer reached"))
        assert revoked["state"] == "Revoked"
        assert unchanged(h) == before
        assert show(h, m).json() == before_scope
        assert {k: v for k, v in balance(h).items() if k != "as_of"} == {
            k: v for k, v in credit_before.items() if k != "as_of"
        }
        assert h.service.workload(h.token, UUID(item["workload_id"]))["phase"] == "Running"
