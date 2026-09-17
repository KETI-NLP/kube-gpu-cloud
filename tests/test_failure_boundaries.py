"""Injected API faults: these tests do not claim physical node partition safety."""

# ruff: noqa: F811

import copy
import json
import urllib.error
from uuid import uuid4

import pytest
from gpu_platform_agent.cpu_journal import CpuJournal
from gpu_platform_agent.journal import ProtocolError, SpoolFull, digest
from gpu_platform_agent.kubernetes_http import KubernetesError
from gpu_platform_agent.main import run_cycle
from test_checkpoints import checkpoint_run  # noqa: F401
from test_cpu_jobs import cmd, cpu  # noqa: F401
from test_ddp_jobs import ddp, ddp_cmd, saved  # noqa: F401


def inventory_api(api):
    """Add namespace-wide collection reads to the existing fault API."""
    original = api.request
    extra = {"jobs": [], "pods": [], "services": []}

    def request(method, path, body=None, *, patch=False):
        for kind in extra:
            if method == "GET" and f"/{kind}?" in path:
                if hasattr(api, "apis"):
                    items = (
                        [a.job for a in api.apis if a.job]
                        if kind == "jobs"
                        else [p for a in api.apis for p in a.pods]
                        if kind == "pods"
                        else [api.service]
                        if api.service
                        else []
                    )
                else:
                    items = (
                        [api.job]
                        if kind == "jobs" and api.job
                        else api.pods
                        if kind == "pods"
                        else []
                    )
                return {"items": copy.deepcopy(items + extra[kind]), "metadata": {}}
        return original(method, path, body, patch=patch)

    api.request = request
    return extra


def load(journal, attempt):
    return json.loads(
        journal.c.execute(
            "SELECT state FROM executions WHERE attempt_id=?", (str(attempt),)
        ).fetchone()[0]
    )


def creates(api):
    return [c for c in api.calls if c[0] == "POST" and c[1].endswith("/jobs")]


@pytest.mark.parametrize("stage", ["get", "post", "pods"])
def test_remote_io_crossing_deadline_stops_in_same_iteration(cpu, stage):
    directory, _, _, now, api, backend = cpu
    attempt = uuid4()
    original = api.request

    def delayed(method, path, body=None, *, patch=False):
        result = original(method, path, body, patch=patch)
        if (
            (stage == "get" and method == "GET" and "/jobs/" in path)
            or (stage == "post" and method == "POST" and path.endswith("/jobs"))
            or (stage == "pods" and "/pods?" in path)
        ):
            now[0] += 61000
        return result

    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        journal.apply(cmd(cpu, attempt))
        deadline = now[0] + 60000
        if stage == "post":
            api.request = delayed
            journal.apply(cmd(cpu, attempt, "Authorize"))
        else:
            journal.apply(cmd(cpu, attempt, "Authorize"))
            api.request = delayed
            journal.refresh()
        state = load(journal, attempt)
        assert state["deadline_ms"] == deadline
        assert api.job["spec"]["activeDeadlineSeconds"] == 1
        assert not state["release_verified"] and state["allocations"][0]["ended_at"] is None


def test_slow_preflight_expires_without_create(cpu):
    directory, _, _, now, api, backend = cpu
    attempt = uuid4()
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        journal.apply(cmd(cpu, attempt))
        original = backend.preflight

        def slow():
            original()
            now[0] += 31000

        backend.preflight = slow
        result = journal.apply(cmd(cpu, attempt, "Authorize"))["result"]
        assert not creates(api)
        assert result["release_verified"] and result["stop_reason"] == "StartWindowExpired"


@pytest.mark.parametrize("cancel", [False, True])
def test_lost_create_invisible_then_late_recovery_never_reposts(cpu, cancel):
    directory, _, _, now, api, backend = cpu
    attempt = uuid4()
    auth = cmd(cpu, attempt, "Authorize")
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        journal.apply(cmd(cpu, attempt))
        api.create_lost = True
        with pytest.raises(TimeoutError):
            journal.apply(auth)
        job, pods = api.job, api.pods
        api.job, api.pods = None, []
        now[0] += 31000
        if cancel:
            journal.apply_batch([cmd(cpu, attempt, "Stop", 2), auth])
        else:
            journal.refresh(tolerate_errors=True)
        assert not load(journal, attempt)["release_verified"]
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        api.job, api.pods = job, pods
        journal.apply_batch([auth, auth])
        state = load(journal, attempt)
        assert len(creates(api)) == 1 and state["job_uid"] == job["metadata"]["uid"]
        assert state["late_create"] and api.job["spec"]["activeDeadlineSeconds"] == 1
        assert state["allocations"][0]["ended_at"] is None
        assert not journal.c.execute("SELECT * FROM meta WHERE key LIKE 'fault:%'").fetchall()


@pytest.mark.parametrize("order", ["authorize-stop", "stop-authorize"])
def test_batch_stop_intent_precedes_any_external_create(cpu, order):
    directory, _, _, now, api, backend = cpu
    attempt = uuid4()
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        journal.apply(cmd(cpu, attempt))
        commands = [cmd(cpu, attempt, "Authorize"), cmd(cpu, attempt, "Stop", 2)]
        journal.apply_batch(commands if order == "authorize-stop" else commands[::-1])
        state = load(journal, attempt)
        assert state["desired"] == "Cancel" and state["release_verified"]
        assert not creates(api)


@pytest.mark.parametrize(
    "error", [ProtocolError("secret"), KubernetesError(503), TimeoutError("secret")]
)
def test_one_execution_fault_does_not_starve_another(cpu, error):
    directory, _, _, now, _, backend = cpu
    attempts = sorted([str(uuid4()), str(uuid4())])
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        for attempt in attempts:
            journal.apply(cmd(cpu, attempt))
        original = journal.reconcile
        seen = []

        def reconcile(attempt):
            seen.append(attempt)
            if attempt == attempts[0]:
                raise error
            return original(attempt)

        journal.reconcile = reconcile
        journal.refresh(tolerate_errors=True)
        assert seen == attempts
        value = journal.c.execute(
            "SELECT value FROM meta WHERE key=?", ("fault:" + attempts[0],)
        ).fetchone()[0]
        assert "secret" not in value
        journal.reconcile = original
        journal.refresh(tolerate_errors=True)
        assert not journal.c.execute("SELECT * FROM meta WHERE key LIKE 'fault:%'").fetchall()


def test_spool_and_invalid_command_are_not_swallowed(cpu):
    directory, _, _, now, _, backend = cpu
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        command = cmd(cpu, uuid4())
        command["body_hash"] = "invalid"
        with pytest.raises(ProtocolError, match="hash"):
            journal.apply_batch([command])
        attempt = uuid4()
        journal.apply(cmd(cpu, attempt))
        journal.max_spool_bytes = 1
        with pytest.raises(SpoolFull):
            journal.refresh(tolerate_errors=True)


@pytest.mark.parametrize(
    "error", [TimeoutError(), ConnectionResetError(), urllib.error.URLError("offline")]
)
def test_central_disconnect_keeps_deadline_and_spool(cpu, error):
    directory, _, _, now, api, backend = cpu
    attempt = uuid4()

    class Offline:
        def request(self, *args):
            raise error

    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        journal.apply(cmd(cpu, attempt))
        journal.apply(cmd(cpu, attempt, "Authorize"))
        pending = journal.pending()
        now[0] += 61000
        assert not run_cycle(journal, Offline())
        assert journal.pending()[: len(pending)] == pending
        assert api.job["spec"]["activeDeadlineSeconds"] == 1
        assert not load(journal, attempt)["release_verified"]
        with pytest.raises(ProtocolError, match="inventory"):
            journal.check_create()


@pytest.mark.parametrize("kind", ["jobs", "pods"])
def test_orphan_latches_creation_gate_and_requires_fresh_review(cpu, kind):
    directory, _, _, now, api, backend = cpu
    extra = inventory_api(api)
    extra[kind] = [{"metadata": {"name": "unknown", "uid": str(uuid4())}}]
    with CpuJournal(directory, backend, clock=lambda: now[0], inventory=True) as journal:
        report = journal.inventory()
        assert report["quarantined"] and report["issues"][0]["name"] == "unknown"
        assert all(c[0] not in {"PATCH", "DELETE"} for c in api.calls)
        attempt = uuid4()
        journal.apply(cmd(cpu, attempt))
        journal.apply_batch([cmd(cpu, attempt, "Authorize")])
        assert not creates(api)
        assert not load(journal, attempt)["release_verified"]
    with CpuJournal(directory, backend, clock=lambda: now[0], inventory=True) as journal:
        with pytest.raises(ProtocolError):
            journal.check_create()
        with pytest.raises(ProtocolError, match="changed"):
            journal.clear_quarantine("stale", "review")
        with pytest.raises(ProtocolError, match="unresolved"):
            journal.clear_quarantine(digest(journal.scope_status()), "review")
        extra[kind] = []
        report = journal.inventory()
        assert report["quarantined"] and not report["issues"]
        journal.clear_quarantine(
            digest(report), "external owner resolved; fresh inventory reviewed"
        )
        journal.refresh()
        assert len(creates(api)) == 1
        review = journal.scope_status()["review"]
        journal.inventory()
        assert journal.scope_status()["review"] == review


def test_quarantine_does_not_prevent_existing_execution_stop(cpu):
    directory, _, _, now, api, backend = cpu
    extra = inventory_api(api)
    with CpuJournal(directory, backend, clock=lambda: now[0], inventory=True) as journal:
        journal.inventory()
        attempt = uuid4()
        journal.apply(cmd(cpu, attempt))
        journal.apply(cmd(cpu, attempt, "Authorize"))
        extra["pods"] = [{"metadata": {"name": "foreign", "uid": str(uuid4())}}]
        journal.inventory()
        journal.apply_batch([cmd(cpu, attempt, "Stop", 2)])
        assert api.job["spec"]["activeDeadlineSeconds"] == 1
        assert not load(journal, attempt)["release_verified"]
        api.finish(False)
        now[0] += 2000
        journal.refresh(tolerate_errors=True)
        assert load(journal, attempt)["release_verified"]
        assert journal.scope_status()["quarantined"]


def test_partial_inventory_closes_gate_and_cannot_clear(cpu):
    directory, _, _, now, api, backend = cpu
    inventory_api(api)
    with CpuJournal(directory, backend, clock=lambda: now[0], inventory=True) as journal:
        journal.inventory()
        original = api.request

        def fail(method, path, body=None, *, patch=False):
            if "/pods?" in path:
                raise KubernetesError(503)
            return original(method, path, body, patch=patch)

        api.request = fail
        with pytest.raises(KubernetesError):
            journal.inventory()
        with pytest.raises(ProtocolError):
            journal.check_create()
        assert not journal.scope_status()["scan_complete"]
        api.request = original
        journal.inventory()
        journal.check_create()


@pytest.mark.parametrize(
    "mutation",
    ["uid", "spec", "missing", "missing-pod", "pod-injection", "job-deadline", "late-pod"],
)
def test_inventory_detects_identity_and_evidence_conflicts(cpu, mutation):
    directory, _, _, now, api, backend = cpu
    inventory_api(api)
    with CpuJournal(directory, backend, clock=lambda: now[0], inventory=True) as journal:
        journal.inventory()
        attempt = uuid4()
        journal.apply(cmd(cpu, attempt))
        journal.apply(cmd(cpu, attempt, "Authorize"))
        assert not journal.inventory()["issues"]
        if mutation == "uid":
            api.job["metadata"]["uid"] = str(uuid4())
        elif mutation == "spec":
            api.job["spec"]["template"]["spec"]["hostNetwork"] = True
            api.job["metadata"]["annotations"] = {}
        elif mutation == "missing":
            api.job, api.pods = None, []
        elif mutation == "missing-pod":
            api.pods = []
        elif mutation == "pod-injection":
            api.pods[0]["spec"]["hostNetwork"] = True
        elif mutation == "job-deadline":
            api.job["spec"]["activeDeadlineSeconds"] = 3600
        else:
            api.finish()
            now[0] += 2000
            journal.refresh()
            api.pods[0]["metadata"]["uid"] = str(uuid4())
        assert journal.inventory()["quarantined"]


def test_ddp_lost_service_response_after_stop_must_recover_service_uid(ddp):  # noqa: F811
    directory, _, _, now, api, backend = ddp
    original = api.request

    def lost(method, path, body=None, *, patch=False):
        result = original(method, path, body, patch=patch)
        if method == "POST" and path.endswith("/services"):
            raise TimeoutError()
        return result

    api.request = lost
    attempt = uuid4()
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        journal.apply(ddp_cmd(ddp, attempt))
        with pytest.raises(TimeoutError):
            journal.apply(ddp_cmd(ddp, attempt, "Authorize"))
        assert saved(journal)["service_attempted"] and not saved(journal).get("service_uid")
        service = api.service
        api.service = None
        now[0] += 31000
        journal.apply_batch([ddp_cmd(ddp, attempt, "Stop", 2)])
        assert not saved(journal)["release_verified"]
        api.service = service
        journal.refresh()
        assert saved(journal)["service_uid"] == service["metadata"]["uid"]
        assert saved(journal)["release_verified"] and not creates(api)
        journal.cleanup(str(attempt))
        assert api.service is None


def test_ddp_inventory_recognizes_all_rank_owners_and_service(ddp):  # noqa: F811
    directory, _, _, now, api, backend = ddp
    extra = inventory_api(api)
    with CpuJournal(directory, backend, clock=lambda: now[0], inventory=True) as journal:
        journal.inventory()
        attempt = uuid4()
        journal.apply(ddp_cmd(ddp, attempt))
        journal.apply(ddp_cmd(ddp, attempt, "Authorize"))
        assert not journal.inventory()["issues"]
        extra["services"] = [{"metadata": {"name": "foreign", "uid": str(uuid4())}}]
        report = journal.inventory()
        assert report["quarantined"] and report["issues"][0]["kind"] == "Service"


def test_quarantine_disconnect_preserves_credit_until_all_ranks_end(h, ddp, submit):
    from uuid import UUID

    from conftest import query
    from gpu_platform.adapters.agent_runtime import RoutedRuntime
    from gpu_platform.application.worker import Worker
    from gpu_platform_agent.main import cycle
    from test_agent_transport import drive
    from test_cpu_jobs import enroll
    from test_credit_execution import balance, hold, setup
    from test_credit_management import headers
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
                "reason": "failure boundary fixture",
            },
            headers=headers(h, "failure-binding"),
        ).status_code
        == 200
    )
    http = enroll(h, ddp)
    item = submit(body=ddp_spec(h)).json()
    w = UUID(item["workload_id"])
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    directory, _, _, now, api, backend = ddp
    extra = inventory_api(api)
    with CpuJournal(directory, backend, clock=lambda: now[0], inventory=True) as journal:
        drive(h, worker, journal, http, str(w), "Running")
        extra["services"] = [{"metadata": {"name": "unknown", "uid": str(uuid4())}}]
        cycle(journal, http)
        assert journal.scope_status()["quarantined"]
        h.service.cancel(h.token, w, "stop known ranks", 1, "cancel-fault")
        drive(h, worker, journal, http, str(w), "Stopping")
        assert all(a.job["spec"]["activeDeadlineSeconds"] == 1 for a in api.apis)
        assert h.service.usage(h.token, UUID(h.project))["reserved_gpu_units"] == 2
        assert hold(h)["state"] != "Released"
        assert query(h, "SELECT count(*) n FROM control.ledger")[0]["n"] == 0
        original = api.request

        def disconnected(method, path, body=None, *, patch=False):
            if method == "GET":
                raise KubernetesError(503)
            return original(method, path, body, patch=patch)

        api.request = disconnected
        cycle(journal, http)
        worker.cycle()
        assert hold(h)["state"] != "Released"
        assert not saved(journal)["release_verified"]
        api.request = original
        for a in api.apis:
            a.finish(False)
        now[0] += 2000
        view = drive(h, worker, journal, http, str(w), "Finished")
        assert view["outcome"] == "Cancelled" and view["release_state"] == "ReleaseVerified"
        assert hold(h)["state"] == "Released" and hold(h)["finalized_microcredits"] == 2000
        assert balance(h)["available_microcredits"] == "1998000"
        assert query(h, "SELECT count(*) n FROM control.ledger")[0]["n"] == 2
        assert journal.scope_status()["quarantined"]
        assert h.service.usage(h.token, UUID(h.project))["reserved_gpu_units"] == 0


@pytest.mark.parametrize("fault", ["repeat-token", "oversize"])
def test_inventory_never_treats_incomplete_list_as_empty(cpu, fault):
    directory, _, _, now, api, backend = cpu
    original = api.request
    calls = []

    def page(method, path, body=None, *, patch=False):
        if "/jobs?" in path:
            calls.append(path)
            return {
                "items": [{}] * 101 if fault == "oversize" else [],
                "metadata": {"continue": "same"},
            }
        return original(method, path, body, patch=patch)

    api.request = page
    with CpuJournal(directory, backend, clock=lambda: now[0], inventory=True) as journal:
        with pytest.raises(ProtocolError):
            journal.inventory()
        assert not journal.scope_status()["scan_complete"]
        assert len(calls) <= 10
        with pytest.raises(ProtocolError):
            journal.check_create()


def test_inventory_cli_status_and_digest_review(cpu, monkeypatch, capsys, tmp_path):
    import sys

    from gpu_platform_agent import kubernetes_http, main

    directory, _, cfg, _, api, _ = cpu
    extra = inventory_api(api)
    path = tmp_path / "config.json"
    path.write_text(json.dumps(cfg.values))
    monkeypatch.setattr(kubernetes_http, "KubernetesHTTPS", lambda config: api)

    def invoke(action, *args):
        monkeypatch.setattr(
            sys,
            "argv",
            [
                "agent",
                action,
                "--directory",
                str(directory),
                "--kubernetes-config",
                str(path),
                *args,
            ],
        )
        main.main()
        return json.loads(capsys.readouterr().out)

    extra["jobs"] = [{"metadata": {"name": "orphan", "uid": str(uuid4())}}]
    report = invoke("inventory")
    assert report["inventory"]["quarantined"]
    old_calls = len(api.calls)
    assert invoke("status") == report and len(api.calls) == old_calls
    extra["jobs"] = []
    report = invoke(
        "clear-quarantine",
        "--inventory-digest",
        report["digest"],
        "--reason",
        "reviewed owned fixture removal",
    )
    assert not report["inventory"]["quarantined"]
    assert invoke("inventory")["inventory"]["review"] == report["inventory"]["review"]
    with pytest.raises(SystemExit) as exit:
        invoke("clear-quarantine", "--inventory-digest", "stale", "--reason", "stale")
    assert exit.value.code == 2


@pytest.mark.parametrize("checkpoint_run", [3, 4, 5], indirect=True)
def test_inventory_accepts_frozen_checkpoint_and_reporting_pods(checkpoint_run):
    from gpu_platform_agent.ddp_jobs import DdpJobs

    directory, cfg, api, _, _, _ = checkpoint_run
    inventory_api(api.api)
    with CpuJournal(directory, DdpJobs(api, cfg), inventory=True) as journal:
        report = journal.inventory()
        assert report["counts"] == {"jobs": 2, "pods": 2, "services": 1}
        assert not report["quarantined"] and not report["issues"]
