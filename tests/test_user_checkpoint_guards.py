"""Current authority, dependency identity and lineage guards for user restore."""

import copy
import json
import sqlite3
from uuid import uuid4

import pytest
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.user_checkpoint_collector import collect, submit
from gpu_platform_agent.user_training_config import UserTrainingConfig
from gpu_platform_contracts.planning import DraftError
from gpu_platform_contracts.workload_bindings import WorkloadBinding
from gpu_platform_contracts.workloads import WorkloadSpec
from test_user_checkpoints import checkpoint as checkpoint
from test_user_checkpoints import cpview, finish, restore_request
from test_user_submissions import sql
from test_user_training_jobs import training as training
from test_user_training_reporting import tables


@pytest.mark.parametrize("fault", ["pvc", "pod", "config", "log", "missing", "divergent"])
def test_collector_rejects_replaced_or_incomplete_source(h, checkpoint, fault):
    from gpu_platform_sdk.user_checkpoint import MARKER, canonical

    r = checkpoint
    finish(h, r)
    if fault == "pvc":
        ref = next(
            v
            for v in r.cfg["references"]["storage"]
            if v["storage_id"] == r.spec["checkpoint"]["storage_id"]
        )
        path = (
            f"/api/v1/namespaces/{r.cfg['namespace']}/persistentvolumeclaims/{ref['claim']['name']}"
        )
        r.objects[path]["metadata"]["uid"] = str(uuid4())
    elif fault == "pod":
        r.api.apis[0].pods[0]["metadata"]["uid"] = str(uuid4())
    elif fault == "config":
        r.cfg = UserTrainingConfig({**r.cfg.values, "checkpoint_profile": None})
    else:
        name = r.api.apis[0].pods[0]["metadata"]["name"]
        if fault == "log":
            r.logs.text[name] += "x" * 262144
        elif fault == "missing":
            r.logs.text[name] = "no checkpoint receipt"
        else:
            m = copy.deepcopy(r.manifests[0])
            m["artifact"]["sha256"] = "a" * 64
            r.logs.text[name] += MARKER + canonical(m).decode() + "\n"
    before = tables(h)
    with pytest.raises((ProtocolError, ValueError)):
        collect(r.directory, r.cfg, r.logs, r.attempt)
    assert not sql(h, "SELECT * FROM control.user_checkpoint_groups")
    assert tables(h) == before


def test_revoked_owner_cannot_read_or_restore_retained_checkpoint(h, checkpoint):
    r = checkpoint
    finish(h, r)
    submit(r.directory, r.cfg, r.logs, r.control, r.attempt)
    assert cpview(h, r)["state"] == "Restorable"
    sql(
        h,
        "UPDATE control.memberships SET active=false WHERE principal_id=(SELECT id FROM control.principals WHERE subject='alice')",
    )
    assert (
        h.client.get(
            f"/api/v1/user-workloads/{r.row['id']}/checkpoints", headers=h.headers
        ).status_code
        == 404
    )
    assert restore_request(h, r).status_code in (403, 404)
    assert sql(h, "SELECT count(*) FROM control.user_checkpoint_restores") == [(0,)]


def test_restore_compiler_refuses_replaced_storage_binding(h, checkpoint):
    from gpu_platform_agent.user_checkpoints import checkpoint_environment

    r = checkpoint
    finish(h, r)
    submit(r.directory, r.cfg, r.logs, r.control, r.attempt)
    group = sql(h, "SELECT body FROM control.user_checkpoint_groups")[0][0]
    with sqlite3.connect((r.directory / "journal.sqlite3").as_uri() + "?mode=ro", uri=True) as db:
        saved = db.execute(
            "SELECT state FROM executions WHERE attempt_id=?", (r.attempt,)
        ).fetchone()
    bound = json.loads(saved[0])["binding"]
    bound["attempt_id"] = str(uuid4())
    bound["checkpoint_restore"] = group
    spec = WorkloadSpec.model_validate(r.spec)
    binding = WorkloadBinding.model_validate(bound)
    assert len(checkpoint_environment(spec, binding, 0)) == 5
    bound["checkpoint_restore"]["storage"][0]["claim"]["uid"] = str(uuid4())
    with pytest.raises(DraftError, match="CheckpointRestoreMismatch"):
        checkpoint_environment(spec, WorkloadBinding.model_validate(bound), 0)


@pytest.mark.parametrize("consumed_ms,expected", [(59300, None), (58500, 1000)])
def test_restore_budget_uses_real_union_and_whole_second_floor(
    h, checkpoint, consumed_ms, expected
):
    from gpu_platform_agent.cpu_journal import CpuJournal
    from test_cpu_jobs import iso
    from test_user_cpu_execution import drive_user

    r = checkpoint
    for a in r.api.apis:
        a.finish(True)
        a.pods[0]["status"]["containerStatuses"][0]["state"]["terminated"]["finishedAt"] = iso(
            a.now + consumed_ms
        )
    r.now[0] += consumed_ms
    with CpuJournal(r.directory, r.backend, clock=lambda: r.now[0]) as journal:
        done = drive_user(h, r.worker, journal, r.http, r.row, "Finished")
    assert done["execution"]["outcome"] == "Succeeded"
    submit(r.directory, r.cfg, r.logs, r.control, r.attempt)
    before = tables(h)
    response = restore_request(h, r)
    if expected is None:
        assert response.status_code == 409, response.text
        assert sql(h, "SELECT count(*) FROM control.user_checkpoint_restores") == [(0,)]
    else:
        assert response.status_code == 200, response.text
        assert response.json()["remaining_ms"] == expected
    assert tables(h) == before
