"""Central authorization/quota/Credit/identity and CLI for Volcano training."""

# ruff: noqa: F811
import copy
import json
import socket
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from uuid import UUID, uuid4

import httpx
import pytest
from gpu_platform.adapters.agent_runtime import RoutedRuntime
from gpu_platform.adapters.postgres.bootstrap import ALICE
from gpu_platform.application.scheduler import Scheduler
from gpu_platform.application.worker import Worker
from gpu_platform.domain.models import Problem
from gpu_platform_agent.cpu_journal import CpuJournal
from gpu_platform_agent.main import cycle
from test_agent_transport import drive, ready
from test_cpu_jobs import cpu, enroll  # noqa: F401
from test_credit_execution import balance, setup
from test_credit_management import headers
from test_ddp_jobs import ddp  # noqa: F401
from test_quota_accounting import query
from test_volcano_jobs import POOL, posts, spec, volcano  # noqa: F401


def credit(h, **kwargs):
    setup(h, **kwargs)
    version = str(query(h, "SELECT id FROM control.rate_versions")[0]["id"])
    r = h.client.put(
        f"/api/v1/credit/rate-bindings/{h.project}/ddp-volcano-smoke",
        json={
            "version_id": version,
            "tier": "test",
            "classes": {"gpu": "gpu", "cpu": "cpu", "memory": "memory"},
            "cleanup_margin_ms": 30000,
            "reason": "Volcano admission",
        },
        headers=headers(h, "volcano-binding"),
    )
    assert r.status_code == 200, r.text


def prepare(h, submit, worker, journal, http, key):
    response = submit(key=key, body=spec(h))
    assert response.status_code == 202, response.text
    wid = UUID(response.json()["workload_id"])
    for _ in range(5):
        ready(h)
        worker.once()  # Deliver/accept Prepare without scheduler admission.
        cycle(journal, http)
        view = h.service.workload(h.token, wid)
        if view["phase"] == "Preparing":
            return view
    raise AssertionError(view)


@pytest.mark.parametrize("failure", ["budget", "wallet", "missing-rate", "quota", "revoked"])
def test_atomic_admission_denial_no_hold_or_gpu_effects(h, volcano, submit, failure):
    credit(
        h,
        amount="1" if failure == "wallet" else "2000000",
        principal="1" if failure == "budget" else "10000000",
    )
    http = enroll(h, volcano)
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    directory, _, _, now, api, backend = volcano
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        candidate = prepare(h, submit, worker, journal, http, "deny")
        if failure == "quota":
            query(
                h,
                "UPDATE control.quota_buckets SET gpu_cap=1 WHERE scope_type='physical' AND scope_id=(SELECT physical_id FROM control.pools WHERE id=%s)",
                (POOL,),
            )
        elif failure == "revoked":
            query(
                h,
                "UPDATE control.principals SET disabled=true,revision=revision+1 WHERE id=%s",
                (ALICE,),
            )
        elif failure == "missing-rate":
            query(h, "DELETE FROM control.credit_rate_bindings WHERE kind='ddp-volcano-smoke'")
        scheduler = Scheduler(h.db.uow, worker.runtime)
        if failure in {"quota", "revoked"}:
            with pytest.raises(Problem):
                scheduler.admit(candidate)
        else:
            assert not scheduler.admit(candidate)
        for table in ("credit_holds", "credit_snapshots", "reservations", "grants"):
            assert not query(h, f"SELECT * FROM control.{table}")
        assert not posts(api, "/jobs") and not posts(api, "/podgroups")


def test_concurrent_admission_and_duplicate_retries_share_physical_budget(h, volcano, submit):
    credit(h, amount="240000")  # Exactly one startup + runtime + cleanup reservation.
    http = enroll(h, volcano)
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    directory, _, _, now, api, backend = volcano
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        candidates = [prepare(h, submit, worker, journal, http, str(i)) for i in range(8)]
    scheduler = Scheduler(h.db.uow, worker.runtime)
    with ThreadPoolExecutor(max_workers=8) as pool:
        accepted = list(pool.map(scheduler.admit, candidates))
    assert sum(accepted) == 1
    with ThreadPoolExecutor(max_workers=8) as pool:
        assert not any(pool.map(scheduler.admit, [candidates[accepted.index(True)]] * 8))
    for table in ("credit_holds", "reservations", "grants"):
        assert query(h, f"SELECT count(*) n FROM control.{table}")[0]["n"] == 1
    assert balance(h)["available_microcredits"] == "0"
    aliases = query(
        h,
        "SELECT p.id,p.physical_id,q.reserved_gpu FROM control.pools p JOIN control.quota_buckets q ON q.scope_id=p.physical_id AND q.scope_type='physical' WHERE p.id IN (%s,%s,%s)",
        (POOL, "33333333-3333-4333-8333-333333333338", "33333333-3333-4333-8333-333333333340"),
    )
    assert len(aliases) == 3 and len({a["physical_id"] for a in aliases}) == 1
    assert all(a["reserved_gpu"] == 2 for a in aliases)
    assert not posts(api, "/jobs")


def test_managed_inventory_podgroup_scan_and_ack(h, volcano):
    from types import SimpleNamespace

    from test_inventory_control import headers as inventory_headers
    from test_inventory_control import review, show

    directory, identity, config, now, _, backend = volcano
    http = enroll(h, volcano)
    with CpuJournal(directory, backend, clock=lambda: now[0], inventory=True) as journal:
        manager = journal.inventory_control
        manager.enable()
        r = h.client.post(
            "/api/v1/inventory-scopes/" + identity["agent_id"],
            json={
                "namespace_uid": config["namespace_uid"],
                "reason": "Volcano inventory",
            },
            headers=inventory_headers(h, "bind"),
        )
        assert r.status_code == 200, r.text
        journal.inventory()
        manager.sync(http)
        context = SimpleNamespace(identity=identity)
        assert show(h, context).json()["scan"]["counts"]["podgroups"] == 0
        assert review(h, context).status_code == 200
        manager.sync(http)
        journal.check_create()
        assert show(h, context).json()["state"] == "Clear"


@pytest.mark.parametrize(
    "mutation",
    [
        "missing-root",
        "changed-root",
        "queue",
        "legacy-runtime",
        "duplicate",
        "foreign-allocation",
        "report",
    ],
)
def test_central_group_identity_conflicts_do_not_commit(h, volcano, submit, mutation):
    http = enroll(h, volcano)
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    directory, _, _, now, _, backend = volcano
    wid = submit(body=spec(h)).json()["workload_id"]
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        drive(h, worker, journal, http, wid, "Running")
        row = query(h, "SELECT * FROM control.agent_observations ORDER BY seq DESC LIMIT 1")[0]
        result = copy.deepcopy(row["result"])
        if mutation == "missing-root":
            result["group"].pop("podgroup_uid")
        elif mutation == "changed-root":
            result["group"]["podgroup_uid"] = str(uuid4())
        elif mutation == "queue":
            result["group"]["scope"]["volcano"]["queue_uid"] = str(uuid4())
        elif mutation == "legacy-runtime":
            result["evidence"] = "kubernetes-ddp-experimental"
        elif mutation == "duplicate":
            result["group"]["podgroup_uid"] = result["group"]["service_uid"]
        elif mutation == "foreign-allocation":
            result["allocations"][0]["id"] = str(uuid4())
        else:
            result["group"]["scope"]["report_profile"] = "pod-log-v1"
        before = query(h, "SELECT count(*) n FROM control.agent_observations")[0]["n"]
        response = http.raw(
            "/observations",
            {
                "schema_version": 1,
                "source_id": journal.identity["source_id"],
                "seq": row["seq"] + 1,
                "command_id": str(row["command_id"]),
                "result": result,
            },
        )
        assert response.status_code == 409, response.text
        assert query(h, "SELECT count(*) n FROM control.agent_observations")[0]["n"] == before
        assert query(h, "SELECT state FROM control.reservations")[0]["state"] != "Released"


def test_cli_submit_replay_status_cancel_over_local_http(h, volcano, tmp_path):
    enroll(h, volcano)
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    config = tmp_path / "server.json"
    config.write_text(
        json.dumps(
            {
                "profile": "local",
                "database_url": h.dsn,
                "cursor_secret": "volcano-cli-test-at-least-32-characters",
            }
        )
    )
    token = tmp_path / "token"
    token.write_text(h.token)
    body = tmp_path / "workload.json"
    body.write_text(json.dumps(spec(h)))
    server = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "gpu_platform.entrypoints.main",
            "api",
            "--config",
            str(config),
            "--port",
            str(port),
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    def cli(*args):
        r = subprocess.run(
            [
                sys.executable,
                "-m",
                "gpu_platform_cli.main",
                "--url",
                url,
                "--token-file",
                str(token),
                "workload",
                *args,
            ],
            capture_output=True,
            text=True,
            timeout=15,
        )
        assert r.returncode == 0, r.stderr
        return json.loads(r.stdout)

    try:
        deadline = time.monotonic() + 10
        while True:
            try:
                if httpx.get(url + "/health/live", timeout=0.25).status_code == 200:
                    break
            except httpx.HTTPError:
                pass
            assert time.monotonic() < deadline and server.poll() is None
            time.sleep(0.05)
        result = cli("submit", str(body), "--key", "volcano-cli")
        assert cli("submit", str(body), "--key", "volcano-cli") == result
        assert result["execution_mode"] == "kubernetes-ddp-volcano-experimental"
        status = cli("status", result["workload_id"])
        assert status["spec"]["kind"] == "ddp-volcano-smoke"
        cli(
            "cancel",
            result["workload_id"],
            "--reason",
            "before admission",
            "--revision",
            "1",
            "--key",
            "cancel",
        )
        assert not query(h, "SELECT * FROM control.reservations")
        assert not posts(volcano[4], "/podgroups")
    finally:
        server.terminate()
        server.wait(timeout=10)
