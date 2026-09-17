# ruff: noqa: F811
import copy
import json
import time
from uuid import UUID, uuid4

import pytest
from gpu_platform.adapters.agent_runtime import RoutedRuntime
from gpu_platform.application.investigations import quarantine
from gpu_platform.application.worker import Worker
from gpu_platform_agent.cpu_journal import CpuJournal
from gpu_platform_agent.group_observer import collect_group
from gpu_platform_agent.journal import ProtocolError, iso
from gpu_platform_agent.kubernetes_http import KubernetesError
from gpu_platform_evidence import digest, generate, verify
from test_agent_transport import drive
from test_cpu_jobs import cpu, enroll  # noqa: F401
from test_credit_corrections import approver
from test_credit_management import headers
from test_ddp_jobs import DDP, ddp, ddp_cmd, ddp_spec  # noqa: F401
from test_quota_accounting import query
from test_release_recovery import approve, issuer, upload


@pytest.mark.parametrize(
    "fault",
    [
        None,
        "running",
        "missing-job",
        "missing-pod",
        "job-uid",
        "pod-uid",
        "service-uid",
        "service-spec",
        "node",
        "image",
        "scope",
        "identity",
        "expired",
    ],
)
@pytest.mark.parametrize("reporting", [False, True])
def test_full_group_observer_fail_closed_and_read_only(ddp, fault, reporting):
    directory, _, cfg, now, api, backend = ddp
    attempt = uuid4()
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        journal.apply(ddp_cmd(ddp, attempt))
        authorize = ddp_cmd(ddp, attempt, "Authorize")
        if reporting:
            authorize["body"]["payload"]["report_profile"] = "pod-log-v1"
            authorize["body_hash"] = digest(authorize["body"])
        journal.apply(authorize)
        state = json.loads(journal.c.execute("SELECT state FROM executions").fetchone()[0])
    for a in api.apis:
        a.finish()
        a.username = f"system:serviceaccount:{cfg['namespace']}:recovery-observer"
    now[0] += 2000
    body = {
        "schema_version": 2,
        "backend": "kubernetes-ddp-v1",
        "kind": "ddp-smoke",
        "attempt_id": str(attempt),
        "generation": 2,
        "remaining_ms": 60000,
        "resources": DDP,
        "allocations": state["allocations"],
        "created_at": iso(now[0] - 1),
        "expires_at": iso(now[0] + 600000),
        **{k: cfg[k] for k in ("cluster_uid", "namespace", "namespace_uid")},
        "node_uid": cfg["ranks"][0]["node_uid"],
        "group": backend.reference(state),
    }
    if fault == "scope":
        body["group"]["scope"]["namespace_uid"] = str(uuid4())
    if fault == "expired":
        body["expires_at"] = iso(now[0])
    challenge = {"body": body, "body_hash": digest(body)}
    a = api.apis[1]
    if fault == "running":
        a.job["status"] = {"active": 1}
    if fault == "missing-job":
        a.job = None
    if fault == "missing-pod":
        a.pods = []
    if fault == "job-uid":
        a.job["metadata"]["uid"] = str(uuid4())
    if fault == "pod-uid":
        a.pods[0]["metadata"]["uid"] = str(uuid4())
    if fault == "service-uid":
        api.service["metadata"]["uid"] = str(uuid4())
    if fault == "service-spec":
        api.service["spec"]["selector"] = {}
    if fault == "node":
        a.ready = False
    if fault == "image":
        a.pods[0]["spec"]["containers"][0]["image"] = "untrusted"
    if fault == "identity":
        api.apis[0].username = f"system:serviceaccount:{cfg['namespace']}:agent-execution"
    before = copy.deepcopy(([a.job for a in api.apis], [a.pods for a in api.apis], api.service))
    api.calls = []
    private, public = generate()
    if fault:
        with pytest.raises((ProtocolError, KubernetesError)):
            collect_group(api, cfg, challenge, private, lambda: now[0])
    else:
        evidence, snapshots = collect_group(api, cfg, challenge, private, lambda: now[0])
        verify(public, evidence["body"], evidence["signature"])
        assert len(evidence["body"]["allocations"]) == 2
        assert evidence["body"]["group"] == body["group"]
        assert evidence["body"]["snapshot_sha256"] == digest(snapshots)
    assert before == ([a.job for a in api.apis], [a.pods for a in api.apis], api.service)
    assert all(m == "GET" or p.endswith("/selfsubjectreviews") for m, p, _ in api.calls)


def pending_group(h, submit, ddp):
    directory, identity, cfg, now, api, backend = ddp
    http = enroll(h, ddp)
    approver(h)
    item = submit(body=ddp_spec(h)).json()
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    now[0] = time.time_ns() // 1000000
    for a in api.apis:
        a.now = now[0]
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        drive(h, worker, journal, http, item["workload_id"], "Running")
    wid = UUID(item["workload_id"])
    h.service.cancel(h.token, wid, "lost terminal group ACK", 1, "cancel")
    for a in api.apis:
        a.finish(False)
    response = h.client.patch(
        f"/api/v1/agents/{identity['agent_id']}",
        json={"disabled": True, "reason": "fence lost agent"},
        headers=headers(h, "disable", 1),
    )
    assert response.status_code == 200, response.text
    workload = h.service.workload(h.token, wid)
    quarantine(h.db.uow, workload, "InvalidRuntimeObservation")
    # Register a new independent key with the same two-rank scope observed by the server.
    single, key = issuer(h, backend="kubernetes-job-v1", config=cfg.rank_configs[0])
    values = {
        k: single[k]
        for k in (
            "project_id",
            "owner_id",
            "public_key",
            "cluster_uid",
            "namespace",
            "namespace_uid",
            "node_uid",
        )
    }
    scope = {
        "namespace_uid": cfg["namespace_uid"],
        "ranks": cfg["ranks"],
        "hold_seconds": cfg.values.get("hold_seconds", 0),
    }
    response = h.client.post(
        "/api/v1/recovery/issuers",
        json={
            **values,
            "id": str(uuid4()),
            "backend": "kubernetes-ddp-v1",
            "group_scope": scope,
            "reason": "full group",
        },
        headers=headers(h, "group-key", 0),
    )
    assert response.status_code == 200, response.text
    registered = response.json()
    response = h.client.post(
        f"/api/v1/workloads/{wid}/recovery",
        json={"issuer_id": registered["id"], "reason": "both ranks retained"},
        headers=headers(h, "challenge", 2),
    )
    assert response.status_code == 200, response.text
    challenge = response.json()
    remaining = (now[0] + 1001 - time.time_ns() // 1000000) / 1000
    if remaining > 0:
        time.sleep(remaining)
    for a in api.apis:
        a.username = f"system:serviceaccount:{cfg['namespace']}:recovery-observer"
    evidence, _ = collect_group(api, cfg, challenge, key, lambda: time.time_ns() // 1000000)
    return workload, challenge, evidence, key


@pytest.mark.parametrize("fault", [None, "single-rank", "wrong-node", "replacement", "downgrade"])
def test_group_api_recovery_is_atomic_and_requires_all_rank_pins(h, submit, ddp, fault):
    workload, challenge, evidence, key = pending_group(h, submit, ddp)
    proof = evidence["body"]
    if fault == "single-rank":
        proof["allocations"] = proof["allocations"][:1]
    if fault == "wrong-node":
        proof["group"]["scope"]["ranks"][1]["node_uid"] = str(uuid4())
    if fault == "replacement":
        proof["group"]["ranks"][1]["job_uid"] = str(uuid4())
    if fault == "downgrade":
        proof.pop("group")
        proof["schema_version"] = 1
    response = upload(h, challenge, proof, key)
    if fault:
        assert response.status_code in (409, 422), response.text
        assert not query(h, "SELECT * FROM control.ledger")
        assert query(h, "SELECT state FROM control.reservations")[0]["state"] == "Unknown"
        return
    assert response.status_code == 200, response.text
    assert approve(h, challenge).status_code == 200
    assert approve(h, challenge).status_code == 200
    assert len(query(h, "SELECT * FROM control.ledger")) == 2
    assert query(h, "SELECT state FROM control.reservations")[0]["state"] == "Released"
    assert h.service.workload(h.token, workload["id"])["release_state"] == "ReleaseVerified"
