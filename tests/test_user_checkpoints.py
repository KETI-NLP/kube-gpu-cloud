"""User checkpoint SDK→retained Pods→central commits→new child admission/restore."""

import copy
import io
import json
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from gpu_platform.adapters.agent_runtime import RoutedRuntime
from gpu_platform.application.worker import Worker
from gpu_platform_agent.cpu_journal import CpuJournal
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.user_checkpoint_collector import collect, submit
from gpu_platform_agent.user_training_collector import UserTrainingCollector
from gpu_platform_agent.user_training_config import UserTrainingConfig
from gpu_platform_sdk.user_checkpoint import restore, save
from gpu_platform_sdk.user_reporting import Reporter
from test_pod_reports import Control, LogAPI
from test_training_references import inject_references, with_references
from test_user_checkpoint_sdk import environment
from test_user_cpu_execution import drive_user, start
from test_user_submissions import create, sql
from test_user_training_execution import prepare_training
from test_user_training_jobs import training as training
from test_user_training_reporting import send_factory, tables


@pytest.fixture
def checkpoint(h, training, tmp_path, monkeypatch):
    fixture, _ = with_references(training)
    bundle, spec, policy = fixture
    directory, ident, cfg, now, api, backend = bundle
    values = {
        **cfg.values,
        "report_profile": "user-training-report-v1",
        "checkpoint_profile": "user-checkpoint-v1",
    }
    spec["storage_refs"][1]["purpose"] = "checkpoint"
    spec["reporting"] = {"mode": "sdk-v1"}
    spec["checkpoint"] = {"mode": "sdk-v1", "storage_id": spec["storage_refs"][1]["storage_id"]}
    r = prepare_training(
        h, ((directory, ident, UserTrainingConfig(values), now, api, backend), spec, policy)
    )
    r.objects = inject_references(r.api, r.cfg)
    r.logs = LogAPI(r.api)
    r.row = create(h, r.spec).json()
    response = start(h, r.row)
    assert response.status_code == 200, response.text
    r.worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    with CpuJournal(r.directory, r.backend, clock=lambda: r.now[0], inventory=True) as journal:
        active = drive_user(h, r.worker, journal, r.http, r.row, "Running")
    r.attempt = active["execution"]["attempt_id"]
    r.control = Control(r.http)
    r.manifests = []
    r.roots = []
    for rank, a in enumerate(r.api.apis):
        root = tmp_path / f"volume-{rank}"
        root.mkdir()
        r.roots.append(root)
        pod = a.pods[0]["metadata"]["uid"]
        stream = io.StringIO()
        reporter = Reporter(r.attempt, rank, pod, stream=stream)
        report = reporter.report(2, 10, phase="fit")
        environment(monkeypatch, root, r.attempt, rank, pod, r.spec["checkpoint"]["storage_id"])
        r.manifests.append(
            save(f"model-state-{rank}".encode(), "custom-model-v1", report, stream=stream)
        )
        reporter.close()
        r.logs.text[a.pods[0]["metadata"]["name"]] = stream.getvalue()
    with UserTrainingCollector(r.directory, r.cfg, r.logs) as collector:
        collector.collect()
        assert collector.deliver(r.control, send_factory(h)) == 0
    return r


def finish(h, r):
    for a in r.api.apis:
        a.finish(True)
    r.now[0] += 3000
    with CpuJournal(r.directory, r.backend, clock=lambda: r.now[0]) as journal:
        return drive_user(h, r.worker, journal, r.http, r.row, "Finished")


def cpview(h, r):
    response = h.client.get(f"/api/v1/user-workloads/{r.row['id']}/checkpoints", headers=h.headers)
    assert response.status_code == 200, response.text
    return response.json()


def restore_request(h, r, key="restore", revision=2):
    return h.client.post(
        f"/api/v1/user-workloads/{r.row['id']}:restore",
        json={"reason": "continue model"},
        headers={**h.headers, "Idempotency-Key": key, "If-Match": f'"{revision}"'},
    )


def test_end_to_end_checkpoint_restore_new_admission_and_opaque_bytes(h, checkpoint, monkeypatch):
    r = checkpoint
    assert cpview(h, r)["state"] == "Requested"
    with pytest.raises(ProtocolError):
        collect(r.directory, r.cfg, r.logs, r.attempt)
    finish(h, r)
    before = tables(h)
    result = submit(r.directory, r.cfg, r.logs, r.control, r.attempt)
    assert [v["state"] for v in result["receipts"]] == ["Preparing", "Restorable"]
    assert cpview(h, r)["state"] == "Restorable"
    assert tables(h) == before
    replay = submit(r.directory, r.cfg, None, r.control, r.attempt)
    assert replay["receipts"][0]["state"] == "Restorable"
    response = restore_request(h, r)
    assert response.status_code == 200, response.text
    assert restore_request(h, r).json() == response.json()
    child = response.json()["submission"]
    assert response.json()["remaining_ms"] < 60000 and not response.json()["execution_started"]
    assert restore_request(h, r, key="other").status_code == 409
    assert tables(h) == before
    with CpuJournal(r.directory, r.backend, clock=lambda: r.now[0]) as journal:
        journal.cleanup(r.attempt)
    started = start(h, child, key="child-start")
    assert started.status_code == 200, started.text
    assert len(sql(h, "SELECT * FROM control.credit_holds")) == 2
    with CpuJournal(r.directory, r.backend, clock=lambda: r.now[0]) as journal:
        active = drive_user(h, r.worker, journal, r.http, child, "Running")
        assert active["execution"]["attempt_id"] != r.attempt
        for rank, a in enumerate(r.api.apis):
            env = a.job["spec"]["template"]["spec"]["containers"][0]["env"]
            for entry in env:
                if "value" in entry:
                    monkeypatch.setenv(entry["name"], entry["value"])
            monkeypatch.setenv("LOCAL_RANK", "0")
            monkeypatch.setenv("GPU_PLATFORM_CHECKPOINT_ROOT", str(r.roots[rank]))
            assert json.loads(osenv("GPU_PLATFORM_RESTORE_MANIFEST")) == r.manifests[rank]
            assert restore("custom-model-v1") == f"model-state-{rank}".encode()
            assert a.job["spec"]["activeDeadlineSeconds"] <= response.json()["remaining_ms"] // 1000
        for a in r.api.apis:
            a.finish(True)
        r.now[0] += 2000
        done = drive_user(h, r.worker, journal, r.http, child, "Finished")
        assert done["execution"]["release_state"] == "ReleaseVerified"
    assert sql(h, "SELECT count(*) FROM control.credit_holds WHERE state='Released'") == [(2,)]
    assert sql(h, "SELECT count(*) FROM control.user_checkpoint_restores") == [(1,)]


def osenv(name):
    import os

    return os.environ[name]


@pytest.mark.parametrize(
    "fault", ["pod", "rank", "storage", "producer", "progress", "format", "size", "path"]
)
def test_checkpoint_commit_rejects_foreign_or_inconsistent_rank(h, checkpoint, fault):
    r = checkpoint
    finish(h, r)
    body = copy.deepcopy(r.manifests[0])
    if fault in ("pod", "storage", "producer"):
        body[{"pod": "pod_uid", "storage": "storage_id", "producer": "producer_id"}[fault]] = str(
            uuid4()
        )
    elif fault == "rank":
        body["rank"] = 1
    elif fault == "progress":
        body["progress"]["completed"] = 3
    elif fault == "format":
        body["contract"] = "legacy-v3"
    elif fault == "size":
        body["artifact"]["size"] = 67108865
    else:
        body["artifact"]["file"] = "../state.bin"
    before = tables(h)
    response = r.http.raw(f"/user-checkpoints/{r.attempt}:commit", {"manifest": body})
    assert response.status_code in (409, 422), response.text
    assert not sql(h, "SELECT * FROM control.user_checkpoint_groups")
    assert tables(h) == before


def test_partial_commit_conflict_and_lost_ack_recover_from_durable_intent(h, checkpoint):
    r = checkpoint
    finish(h, r)
    original = r.control.request

    def lost(path, body=None):
        original(path, body)
        raise OSError("lost ACK after central commit")

    r.control.request = lost
    with pytest.raises(OSError):
        submit(r.directory, r.cfg, r.logs, r.control, r.attempt)
    assert cpview(h, r)["state"] == "Preparing"
    assert restore_request(h, r).status_code == 409
    r.control.request = original
    assert (
        submit(r.directory, r.cfg, None, r.control, r.attempt)["receipts"][-1]["state"]
        == "Restorable"
    )
    changed = copy.deepcopy(r.manifests[0])
    changed["artifact"]["sha256"] = "a" * 64
    response = r.http.raw(f"/user-checkpoints/{r.attempt}:commit", {"manifest": changed})
    assert response.status_code == 409
    assert len(sql(h, "SELECT * FROM control.user_checkpoint_ranks")) == 2


def test_concurrent_restore_has_one_child_and_current_permission(h, checkpoint):
    r = checkpoint
    finish(h, r)
    submit(r.directory, r.cfg, r.logs, r.control, r.attempt)
    with ThreadPoolExecutor(max_workers=2) as pool:
        replies = list(pool.map(lambda key: restore_request(h, r, key=key), ["one", "two"]))
    assert sorted(x.status_code for x in replies) == [200, 409]
    child = next(x.json()["submission"] for x in replies if x.status_code == 200)
    assert sql(h, "SELECT count(*) FROM control.user_workload_submissions") == [(2,)]
    from test_user_submissions import policy, publish

    values = policy(h, revision=2)
    values["policy"]["storage_grants"] = []
    response = publish(h, values, revision=1, key="remove-storage")
    assert response.status_code in (200, 201), response.text
    assert start(h, child, key="denied-child").status_code in (409, 422)
    assert sql(h, "SELECT count(*) FROM control.credit_holds") == [(1,)]


@pytest.mark.parametrize("block", ["quota", "budget"])
def test_restore_child_start_rechecks_current_quota_credit_atomically(h, checkpoint, block):
    r = checkpoint
    finish(h, r)
    submit(r.directory, r.cfg, r.logs, r.control, r.attempt)
    child = restore_request(h, r).json()["submission"]
    if block == "quota":
        sql(h, "UPDATE control.quota_buckets SET reserved_gpu=gpu_cap WHERE scope_type='physical'")
    else:
        from test_credit_execution import budget

        budget(h, "principal", "11111111-1111-4111-8111-111111111112", limit="1", revision=1)
    before = tables(h)
    denied = start(h, child, key="deny-restored-child")
    assert denied.status_code in (409, 422), denied.text
    assert tables(h) == before
    assert sql(h, "SELECT count(*) FROM control.user_workload_executions") == [(1,)]


@pytest.mark.parametrize("fault", ["progress", "compatibility", "missing-progress"])
def test_rank_barrier_rejects_mixed_checkpoint_and_unreported_progress(h, checkpoint, fault):
    r = checkpoint
    finish(h, r)
    assert (
        r.http.raw(
            f"/user-checkpoints/{r.attempt}:commit", {"manifest": r.manifests[0]}
        ).status_code
        == 200
    )
    body = copy.deepcopy(r.manifests[1])
    if fault == "progress":
        body["progress"]["completed"] += 1
    elif fault == "compatibility":
        body["compatibility"] = "other-v2"
    else:
        body["report_seq"] = 64
    assert (
        r.http.raw(f"/user-checkpoints/{r.attempt}:commit", {"manifest": body}).status_code == 409
    )
    assert cpview(h, r)["state"] == "Preparing"
    assert restore_request(h, r).status_code == 409
    assert sql(h, "SELECT count(*) FROM control.user_checkpoint_ranks") == [(1,)]


def test_running_source_has_no_checkpoint_admission(h, checkpoint):
    r = checkpoint
    before = tables(h)
    assert (
        r.http.raw(
            f"/user-checkpoints/{r.attempt}:commit", {"manifest": r.manifests[0]}
        ).status_code
        == 409
    )
    assert restore_request(h, r).status_code == 409
    assert tables(h) == before


def test_checkpoint_history_and_storage_pins_are_append_only(h, checkpoint):
    import psycopg

    r = checkpoint
    finish(h, r)
    submit(r.directory, r.cfg, r.logs, r.control, r.attempt)
    assert restore_request(h, r).status_code == 200
    for table in ("user_checkpoint_ranks", "user_checkpoint_groups", "user_checkpoint_restores"):
        with pytest.raises(psycopg.Error):
            sql(h, f"DELETE FROM control.{table}")
    with pytest.raises(psycopg.Error):
        sql(h, "UPDATE control.user_training_pins SET body=body-'checkpoint_storage'")
    assert sql(h, "SELECT count(*) FROM control.user_checkpoint_ranks") == [(2,)]


def test_failed_source_never_becomes_restorable(h, checkpoint):
    r = checkpoint
    for a in r.api.apis:
        a.finish(False)
    r.now[0] += 3000
    with CpuJournal(r.directory, r.backend, clock=lambda: r.now[0]) as journal:
        done = drive_user(h, r.worker, journal, r.http, r.row, "Finished")
    assert done["execution"]["outcome"] != "Succeeded"
    with pytest.raises(ProtocolError):
        collect(r.directory, r.cfg, r.logs, r.attempt)
    assert (
        r.http.raw(
            f"/user-checkpoints/{r.attempt}:commit", {"manifest": r.manifests[0]}
        ).status_code
        == 409
    )
    assert restore_request(h, r).status_code == 409
    assert cpview(h, r)["state"] == "Unverified"


def test_checkpoint_cli_over_local_http(h, checkpoint, tmp_path):
    import socket
    import subprocess
    import sys
    import time

    import httpx

    r = checkpoint
    finish(h, r)
    submit(r.directory, r.cfg, r.logs, r.control, r.attempt)
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    config = tmp_path / "http-config.json"
    config.write_text(
        json.dumps(
            {
                "profile": "local",
                "database_url": h.dsn,
                "cursor_secret": "checkpoint-process-test-secret-at-least32",
            }
        )
    )
    token = tmp_path / "actor.token"
    token.write_text(h.token)
    url = f"http://127.0.0.1:{port}"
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
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "gpu_platform_cli.main",
                "--url",
                url,
                "--token-file",
                str(token),
                "user-workload",
                *args,
            ],
            capture_output=True,
            text=True,
            timeout=20,
        )
        assert result.returncode == 0, result.stderr
        return json.loads(result.stdout)

    try:
        with httpx.Client(base_url=url, trust_env=False) as http:
            for _ in range(100):
                try:
                    if http.get("/api/v1/capabilities", headers=h.headers).status_code == 200:
                        break
                except httpx.HTTPError:
                    pass
                time.sleep(0.05)
            else:
                pytest.fail("local API did not start")
        assert cli("checkpoints", r.row["id"])["state"] == "Restorable"
        args = (
            "restore",
            r.row["id"],
            "--revision",
            "2",
            "--reason",
            "continue",
            "--key",
            "cli-restore",
        )
        reply = cli(*args)
        assert cli(*args) == reply
        child = reply["submission"]["id"]
        assert cli("checkpoints", child)["restored_from"]["parent_submission_id"] == r.row["id"]
        assert not reply["execution_started"]
    finally:
        server.terminate()
        server.wait(timeout=10)
