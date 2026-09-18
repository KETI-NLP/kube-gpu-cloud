# ruff: noqa: F811
import copy
import json
import time
from uuid import UUID, uuid4

import psycopg
import pytest
from conftest import query
from gpu_platform.adapters.agent_runtime import RoutedRuntime
from gpu_platform.application.worker import Worker
from gpu_platform_agent.checkpoint_collector import collect
from gpu_platform_agent.checkpoint_jobs import binding
from gpu_platform_agent.cpu_journal import CpuJournal
from gpu_platform_agent.ddp_jobs import DdpConfig, DdpJobs
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_sdk.checkpoint_v1 import FORMAT, MARKER, CheckpointStore, digest
from test_agent_transport import drive
from test_cpu_jobs import cpu, enroll  # noqa: F401
from test_ddp_jobs import ddp, ddp_spec  # noqa: F401
from test_pod_reports import LogAPI


def manifests(tmp_path):
    aid = str(uuid4())
    roots = [tmp_path / str(i) for i in range(2)]
    for root in roots:
        root.mkdir()
    stores = [CheckpointStore(root, aid) for root in roots]
    body = {
        "format": FORMAT,
        "source_attempt": aid,
        "binding_digest": "a" * 64,
        "step": 2,
        "world_size": 2,
        "shards": [
            s.shard(i, str(uuid4()), b"bounded-archive" + bytes([i])) for i, s in enumerate(stores)
        ],
    }
    return stores, body


@pytest.mark.parametrize(
    "fault",
    [
        "missing",
        "changed",
        "manifest",
        "symlink",
        "partial",
        "wrong-rank",
        "wrong-step",
        "wrong-world",
    ],
)
def test_checkpoint_objects_fail_closed(tmp_path, fault):
    stores, body = manifests(tmp_path)
    stores[0].commit(body, 0)
    if fault == "missing":
        (stores[0].path / "rank-0.bin").unlink()
    if fault == "changed":
        (stores[0].path / "rank-0.bin").write_bytes(b"changed")
    if fault == "manifest":
        (stores[0].path / "manifest.json").write_text("{}")
    if fault == "symlink":
        (stores[0].path / "rank-0.bin").unlink()
        (stores[0].path / "rank-0.bin").symlink_to(stores[1].path / "rank-1.bin")
    if fault == "partial":
        (stores[0].path / "manifest.json").unlink()
        (stores[0].path / "staging-incomplete").write_bytes(b"partial")
    if fault == "wrong-rank":
        body["shards"][0]["rank"] = 1
    if fault == "wrong-step":
        body["step"] = 3
    if fault == "wrong-world":
        body["world_size"] = 1
    with pytest.raises((ValueError, OSError)):
        stores[0].restore(body, 0)


def test_immutable_publish_restart_and_manifest_last(tmp_path):
    stores, body = manifests(tmp_path)
    with pytest.raises(FileNotFoundError):
        stores[0].restore(body, 0)
    for rank, store in enumerate(stores):
        hashed = store.commit(body, rank)
        assert hashed == digest(body)
        reopened = CheckpointStore(store.path.parent, body["source_attempt"])
        assert reopened.restore(body, rank) == b"bounded-archive" + bytes([rank])
        assert reopened.commit(body, rank) == hashed
        with pytest.raises(ValueError, match="immutable"):
            reopened.publish(f"rank-{rank}.bin", b"conflict")
        with pytest.raises(ValueError):
            reopened.publish("../escape", b"bad")
        with pytest.raises(ValueError):
            reopened.publish("rank-0.bin", b"x" * 1048577)


class StorageAPI(LogAPI):
    def __init__(self, api, config):
        super().__init__(api)
        self.objects = {}
        for row in config["checkpoint_storage"]["ranks"]:
            self.objects[
                f"/api/v1/namespaces/{config['namespace']}/persistentvolumeclaims/{row['claim_name']}"
            ] = {
                "metadata": {"uid": row["claim_uid"]},
                "spec": {"volumeName": row["volume_name"], "accessModes": ["ReadWriteOnce"]},
                "status": {"phase": "Bound"},
            }
            self.objects["/api/v1/persistentvolumes/" + row["volume_name"]] = {
                "metadata": {"uid": row["volume_uid"]},
                "spec": {
                    "claimRef": {"uid": row["claim_uid"], "namespace": config["namespace"]},
                    "csi": {"driver": "driver.longhorn.io"},
                },
            }

    def request(self, method, path, body=None, *, patch=False):
        if path in self.objects:
            assert method == "GET"
            return copy.deepcopy(self.objects[path])
        return super().request(method, path, body, patch=patch)


@pytest.fixture
def checkpoint_run(h, submit, ddp, request):
    directory, identity, old, now, base, _ = ddp
    storage = {
        "profile": "rank-pvc-v1",
        "ranks": [
            {
                "claim_name": f"cp-r{i}",
                "claim_uid": str(uuid4()),
                "volume_name": f"pv-r{i}",
                "volume_uid": str(uuid4()),
            }
            for i in range(2)
        ],
    }
    version = getattr(request, "param", 3)
    if version == "volcano":
        from test_volcano_control import credit

        credit(h)
        from gpu_platform_agent.journal import initialize
        from gpu_platform_agent.volcano_jobs import VolcanoConfig, VolcanoJobs
        from test_volcano_jobs import VolcanoAPI
        from test_volcano_jobs import spec as volcano_spec

        cfg = VolcanoConfig(
            {
                **old.values,
                "checkpoint_storage": storage,
                "volcano_queue": {"name": "training", "uid": str(uuid4())},
            }
        )
        directory = directory.parent / "volcano-checkpoint"
        identity = initialize(
            directory, VolcanoJobs.runtime, volcano_checkpoint_profile="rank-pvc-report-v1"
        )
        base = VolcanoAPI(cfg, now[0])
        api = StorageAPI(base, cfg)
        backend = VolcanoJobs(api, cfg)
        spec = volcano_spec(h)
        spec["template"]["version"] = 3
    else:
        cfg = DdpConfig({**old.values, "checkpoint_storage": storage})
        api = StorageAPI(base, cfg)
        backend = DdpJobs(api, cfg)
        spec = ddp_spec(h)
        spec["template"]["version"] = version
    http = enroll(h, (directory, identity, cfg, now, base, backend))
    spec["checkpoint"] = {"mode": "save"}
    response = submit(body=spec)
    assert response.status_code == 202, response.text
    wid = response.json()["workload_id"]
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    now[0] = time.time_ns() // 1000000
    for a in base.apis:
        a.now = now[0]
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        running = drive(h, worker, journal, http, wid, "Running")
    body = {
        "format": FORMAT,
        "source_attempt": str(running["attempt_id"]),
        "binding_digest": binding(cfg),
        "step": 2,
        "world_size": 2,
        "shards": [
            {
                "rank": i,
                "pod_uid": a.pods[0]["metadata"]["uid"],
                "file": f"rank-{i}.bin",
                "size": 123,
                "sha256": str(i + 1) * 64,
            }
            for i, a in enumerate(base.apis)
        ],
    }
    for rank, a in enumerate(base.apis):
        pod = a.pods[0]
        pod["metadata"]["labels"] = copy.deepcopy(a.job["spec"]["template"]["metadata"]["labels"])
        pod["metadata"]["ownerReferences"][0]["kind"] = "Job"
        api.text[pod["metadata"]["name"]] = MARKER + json.dumps(
            {
                "rank": rank,
                "pod_uid": pod["metadata"]["uid"],
                "manifest": body,
                "manifest_digest": digest(body),
            }
        )
        a.finish()
        pod["status"]["phase"] = "Succeeded"
    now[0] += 2000
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        view = drive(h, worker, journal, http, wid, "Finished")
    return directory, cfg, api, http, view, body


def publish(h, run):
    directory, cfg, api, http, view, _ = run
    body = collect(directory, cfg, api, str(view["attempt_id"]))
    r = http.raw(f"/checkpoints/{view['attempt_id']}:commit", body)
    assert r.status_code == 200, r.text
    return body, r.json()


def resume(h, view, checkpoint_id, *, key="resume-1", token=None, revision=None):
    return h.client.post(
        f"/api/v1/workloads/{view['id']}:resume",
        json={"checkpoint_id": str(checkpoint_id), "reason": "test restore"},
        headers={
            "Authorization": "Bearer " + (token or h.token),
            "If-Match": f'"{revision or view["revision"]}"',
            "Idempotency-Key": key,
        },
    )


def test_commit_resume_lineage_time_and_replay(h, checkpoint_run):
    assert (
        h.client.get("/api/v1/capabilities", headers=h.headers).json()["checkpoint_restore"]
        == "experimental-ddp-template-v3-rank-pvc-tested"
    )
    _, _, _, http, view, _ = checkpoint_run
    old = {
        t: query(h, f"SELECT * FROM control.{t}")
        for t in ["ledger", "reservations", "credit_holds"]
    }
    assert (
        h.client.get(f"/api/v1/workloads/{view['id']}/checkpoints", headers=h.headers).json()[
            "items"
        ][0]["state"]
        == "Unverified"
    )
    assert resume(h, view, view["attempt_id"]).status_code == 409
    body, completed = publish(h, checkpoint_run)
    assert completed["state"] == "Complete"
    assert http.raw(f"/checkpoints/{view['attempt_id']}:commit", body).json() == completed
    assert all(query(h, f"SELECT * FROM control.{t}") == rows for t, rows in old.items())
    r = resume(h, view, completed["id"])
    assert r.status_code == 202, r.text
    assert resume(h, view, completed["id"]).json() == r.json()
    assert resume(h, view, completed["id"], key="other").status_code == 409
    child = h.service.workload(h.token, UUID(r.json()["workload_id"]))
    assert child["attempt_id"] != view["attempt_id"] and child["spec"]["checkpoint"] == {
        "mode": "restore",
        "checkpoint_id": completed["id"],
    }
    assert child["spec"]["limits"]["max_allocated_ms"] == 59000
    assert query(h, "SELECT baseline_step,remaining_ms FROM control.checkpoint_resumes") == [
        {"baseline_step": 2, "remaining_ms": 59000}
    ]
    assert not query(
        h, "SELECT * FROM control.credit_holds WHERE attempt_id=%s", (child["attempt_id"],)
    )


@pytest.mark.parametrize(
    "fault",
    ["volume", "claim", "pod", "missing-receipt", "other-rank", "different-manifest", "partial"],
)
def test_collector_rejects_incomplete_or_replaced_source(h, checkpoint_run, fault):
    directory, cfg, api, _, view, manifest = checkpoint_run
    before = (directory / "journal.sqlite3").read_bytes()
    if fault in {"volume", "claim"}:
        key = next(
            k
            for k in api.objects
            if ("persistentvolumes/" if fault == "volume" else "persistentvolumeclaims/") in k
        )
        api.objects[key]["metadata"]["uid"] = str(uuid4())
    if fault == "pod":
        api.replace_after = True
    name = api.api.apis[1].pods[0]["metadata"]["name"]
    if fault == "missing-receipt":
        api.text[name] = ""
    if fault == "other-rank":
        api.text[name] = api.text[name].replace('"rank": 1', '"rank": 0')
    if fault == "different-manifest":
        api.text[name] = api.text[name].replace(manifest["binding_digest"], "f" * 64)
    if fault == "partial":
        api.text[name] = MARKER + '{"rank":'
    with pytest.raises((ProtocolError, ValueError)):
        collect(directory, cfg, api, str(view["attempt_id"]))
    assert (directory / "journal.sqlite3").read_bytes() == before
    assert query(h, "SELECT state FROM control.checkpoints") == [{"state": "Requested"}]


@pytest.mark.parametrize(
    "fault", ["foreign", "missing-rank", "binding", "receipt", "changed-complete"]
)
def test_central_commit_checks_all_pins_and_immutable_manifest(h, checkpoint_run, fault):
    directory, cfg, api, http, view, _ = checkpoint_run
    body = collect(directory, cfg, api, str(view["attempt_id"]))
    if fault == "changed-complete":
        publish(h, checkpoint_run)
    if fault == "foreign":
        body["manifest"]["shards"][1]["pod_uid"] = str(uuid4())
    if fault == "missing-rank":
        body["receipts"].pop()
    if fault == "binding":
        body["manifest"]["binding_digest"] = "f" * 64
    if fault == "receipt":
        body["receipts"][1]["rank"] = 0
    if fault == "changed-complete":
        body["manifest"]["shards"][0]["sha256"] = "c" * 64
        for r in body["receipts"]:
            r["manifest_digest"] = digest(body["manifest"])
    r = http.raw(f"/checkpoints/{view['attempt_id']}:commit", body)
    assert r.status_code in {409, 422}, r.text


def test_checkpoint_acl_current_permissions_and_rollback(h, checkpoint_run):
    _, _, _, http, view, _ = checkpoint_run
    body, cp = publish(h, checkpoint_run)
    assert (
        h.client.get(
            f"/api/v1/workloads/{view['id']}/checkpoints",
            headers={"Authorization": "Bearer " + h.bob},
        ).status_code
        == 404
    )
    assert resume(h, view, cp["id"], token=h.bob).status_code == 404
    assert resume(h, view, cp["id"], revision=999).status_code == 412
    path = f"/api/v1/agents/{http.identity['agent_id']}/checkpoints/{view['attempt_id']}:commit"
    assert h.client.post(path, json=body, headers=h.headers).status_code == 401
    # Force final audit failure: derived workload, operation and lineage must all roll back.
    with psycopg.connect(h.dsn) as c:
        c.execute(
            "CREATE FUNCTION control.reject_cp_audit() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN IF NEW.action='checkpoint.resume' THEN RAISE EXCEPTION 'injected'; END IF; RETURN NEW; END $$"
        )
        c.execute(
            "CREATE TRIGGER reject_cp_audit BEFORE INSERT ON control.audit FOR EACH ROW EXECUTE FUNCTION control.reject_cp_audit()"
        )
    assert resume(h, view, cp["id"]).status_code == 503
    assert len(query(h, "SELECT * FROM control.workloads")) == 1
    assert not query(h, "SELECT * FROM control.checkpoint_resumes")


def test_process_crash_before_manifest_is_not_complete(tmp_path):
    import subprocess
    import sys

    stores, manifest = manifests(tmp_path)
    store = stores[0]
    process = subprocess.run(
        [
            sys.executable,
            "-c",
            "import os,sys; from gpu_platform_sdk.checkpoint_v1 import CheckpointStore; s=CheckpointStore(sys.argv[1],sys.argv[2]); s.publish('rank-0.bin',b'bounded-archive\\x00'); os._exit(73)",
            str(store.path.parent),
            manifest["source_attempt"],
        ],
        capture_output=True,
        timeout=10,
    )
    assert process.returncode == 73, process.stderr
    with pytest.raises(FileNotFoundError):
        CheckpointStore(store.path.parent, manifest["source_attempt"], create=False).restore(
            manifest, 0
        )


def test_concurrent_resume_creates_only_one_child(h, checkpoint_run):
    from concurrent.futures import ThreadPoolExecutor

    _, _, _, _, view, _ = checkpoint_run
    _, cp = publish(h, checkpoint_run)
    with ThreadPoolExecutor(max_workers=4) as pool:
        replies = list(
            pool.map(lambda i: resume(h, view, cp["id"], key=f"concurrent-{i}"), range(4))
        )
    assert sorted(r.status_code for r in replies) == [202, 409, 409, 409]
    assert len(query(h, "SELECT * FROM control.checkpoint_resumes")) == 1
    assert len(query(h, "SELECT * FROM control.workloads")) == 2


def test_time_exhausted_rejects_resume(h, checkpoint_run):
    _, _, _, _, view, _ = checkpoint_run
    _, cp = publish(h, checkpoint_run)
    with psycopg.connect(h.dsn) as c:
        c.execute(
            "UPDATE control.workloads SET spec=jsonb_set(spec,'{limits,max_allocated_ms}','1000') WHERE id=%s",
            (view["id"],),
        )
    r = resume(h, view, cp["id"])
    assert r.status_code == 409 and r.json()["error"]["code"] == "CheckpointBudgetExhausted"
    assert not query(h, "SELECT * FROM control.checkpoint_resumes")


@pytest.mark.parametrize("checkpoint_run", [3, 4, 5], indirect=True)
def test_independent_group_observer_reconstructs_storage_and_program(h, checkpoint_run):
    from gpu_platform_agent.group_observer import collect_group
    from gpu_platform_agent.journal import iso
    from gpu_platform_evidence import generate, verify

    directory, cfg, api, _, view, _ = checkpoint_run
    import sqlite3

    with sqlite3.connect(directory / "journal.sqlite3") as c:
        state = json.loads(c.execute("SELECT state FROM executions").fetchone()[0])
    now = state["observed_ms"] + 2000
    for part in api.api.apis:
        part.username = f"system:serviceaccount:{cfg['namespace']}:recovery-observer"
    body = {
        "schema_version": 2,
        "backend": "kubernetes-ddp-v1",
        "kind": "ddp-smoke",
        "attempt_id": str(view["attempt_id"]),
        "generation": 2,
        "remaining_ms": 60000,
        "resources": view["spec"]["resources"],
        "allocations": state["allocations"],
        "created_at": iso(now - 1),
        "expires_at": iso(now + 600000),
        **{k: cfg[k] for k in ("cluster_uid", "namespace", "namespace_uid")},
        "node_uid": cfg["ranks"][0]["node_uid"],
        "group": DdpJobs(api, cfg).reference(state),
    }
    private, public = generate()
    proof, snapshots = collect_group(
        api, cfg, {"body": body, "body_hash": digest(body)}, private, lambda: now
    )
    verify(public, proof["body"], proof["signature"])
    assert len(proof["body"]["allocations"]) == 2
    assert proof["body"]["group"]["scope"]["checkpoint_execution"] == {"mode": "save"}
    assert proof["body"]["snapshot_sha256"] == digest(snapshots)
