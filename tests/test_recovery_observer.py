"""Independent Kubernetes observer trust and completeness boundaries."""

import copy
import hashlib
import json
import subprocess
from pathlib import Path
from uuid import uuid4

import pytest
from gpu_platform_agent.cpu_journal import CpuJournal
from gpu_platform_agent.journal import ProtocolError, iso
from gpu_platform_agent.kubernetes_http import KubernetesError
from gpu_platform_agent.recovery_observer import collect
from gpu_platform_evidence import digest, generate, verify
from test_cpu_jobs import CPU, cmd, cpu  # noqa: F401
from test_gpu_jobs import GPU, gpu, gpu_cmd  # noqa: F401


@pytest.mark.parametrize("profile", ["cpu", "gpu"])
@pytest.mark.parametrize(
    "fault",
    [
        None,
        "missing-pod",
        "running",
        "node",
        "scope",
        "expired",
        "identity",
        "tamper",
        "missing-job",
    ],
)
def test_independent_observer_never_mutates_or_signs_incomplete_evidence(request, profile, fault):
    fixture = request.getfixturevalue(profile)
    directory, _, cfg, now, api, backend = fixture
    attempt = uuid4()
    build = cmd if profile == "cpu" else gpu_cmd
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        journal.apply(build(fixture, attempt))
        journal.apply(build(fixture, attempt, "Authorize"))
        state = json.loads(journal.c.execute("SELECT state FROM executions").fetchone()[0])
    api.finish()
    now[0] += 2000
    api.username = f"system:serviceaccount:{cfg['namespace']}:recovery-observer"
    body = {
        "backend": "kubernetes-job-v1",
        "kind": profile + "-smoke",
        "attempt_id": str(attempt),
        "generation": 2,
        "remaining_ms": 60000,
        "resources": CPU if profile == "cpu" else GPU,
        "allocations": state["allocations"],
        "created_at": iso(now[0] - 1),
        "expires_at": iso(now[0] + 600000),
        **{k: cfg[k] for k in ("cluster_uid", "namespace", "namespace_uid", "node_uid")},
    }
    if fault == "scope":
        body["namespace_uid"] = str(uuid4())
    if fault == "expired":
        body["expires_at"] = iso(now[0])
    challenge = {"body": body, "body_hash": digest(body)}
    if fault == "tamper":
        challenge["body_hash"] = "0" * 64
    if fault == "missing-pod":
        api.pods = []
    if fault == "missing-job":
        api.job = None
    if fault == "running":
        api.job["status"] = {"active": 1}
    if fault == "node":
        api.ready = False
    if fault == "identity":
        api.username = f"system:serviceaccount:{cfg['namespace']}:agent-execution"
    api.calls = []
    private, public = generate()
    before = copy.deepcopy((api.job, api.pods))
    if fault:
        with pytest.raises((ProtocolError, KubernetesError)):
            collect(api, cfg, challenge, private, clock=lambda: now[0])
    else:
        evidence, snapshots = collect(api, cfg, challenge, private, clock=lambda: now[0])
        verify(public, evidence["body"], evidence["signature"])
        assert evidence["body"]["snapshot_sha256"] == digest(snapshots)
        assert evidence["body"]["job_uid"] == api.job["metadata"]["uid"]
        assert evidence["body"]["allocations"][0]["ended_at"]
    assert (api.job, api.pods) == before
    assert all(
        method == "GET" or path.endswith("/selfsubjectreviews") for method, path, _ in api.calls
    )


def test_observer_cli_keygen_never_overwrites_or_prints_private_key(tmp_path):
    key = tmp_path / "observer.key"
    command = [
        str(Path(".venv/bin/gpu-platform-observer").resolve()),
        "keygen",
        "--key-file",
        str(key),
    ]
    first = subprocess.run(command, capture_output=True, text=True)
    assert first.returncode == 0, first.stderr
    assert len(json.loads(first.stdout)["public_key"]) == 64
    private = key.read_text().strip()
    assert private not in first.stdout + first.stderr and key.stat().st_mode & 0o077 == 0
    second = subprocess.run(command, capture_output=True, text=True)
    assert second.returncode == 2 and key.read_text().strip() == private


@pytest.mark.parametrize("profile", ["cpu", "gpu"])
def test_observer_to_atomic_recovery_through_real_api_contract(h, submit, request, profile):
    import time
    from uuid import UUID

    from gpu_platform.adapters.agent_runtime import RoutedRuntime
    from gpu_platform.application.investigations import quarantine
    from gpu_platform.application.worker import Worker
    from test_agent_transport import drive
    from test_cpu_jobs import cpu_spec, enroll
    from test_credit_corrections import approver
    from test_credit_management import headers
    from test_gpu_jobs import gpu_spec
    from test_release_recovery import issuer

    fixture = request.getfixturevalue(profile)
    directory, identity, cfg, now, api, backend = fixture
    http = enroll(h, fixture)
    approver(h)
    item = submit(body=(cpu_spec if profile == "cpu" else gpu_spec)(h)).json()
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    now[0] = api.now = time.time_ns() // 1000000
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        drive(h, worker, journal, http, item["workload_id"], "Running")
    h.service.cancel(h.token, UUID(item["workload_id"]), "lost agent", 1, "cancel")
    api.finish(False)  # Kubernetes finished, but its terminal observation never reached the server.
    disable = h.client.patch(
        f"/api/v1/agents/{identity['agent_id']}",
        json={"disabled": True, "reason": "isolate failed execution agent"},
        headers=headers(h, "disable", 1),
    )
    assert disable.status_code == 200, disable.text
    with h.db.uow() as u:
        actor = u.identity.authenticate(hashlib.sha256(h.token.encode()).hexdigest())
        workload = u.workloads.get(actor, UUID(item["workload_id"]))
    quarantine(h.db.uow, workload, "InvalidRuntimeObservation")
    registered, private = issuer(h, backend="kubernetes-job-v1", config=cfg)
    r = h.client.post(
        f"/api/v1/workloads/{item['workload_id']}/recovery",
        json={"issuer_id": registered["id"], "reason": "independent retained evidence"},
        headers=headers(h, "challenge", 2),
    )
    assert r.status_code == 200, r.text
    challenge = r.json()
    # Allow the fixture's one-second terminal interval to be in the observer's actual past.
    remaining = (api.now + 1001 - time.time_ns() // 1000000) / 1000
    if remaining > 0:
        time.sleep(remaining)
    api.username = f"system:serviceaccount:{cfg['namespace']}:recovery-observer"
    evidence, _ = collect(api, cfg, challenge, private)
    r = h.client.post(
        f"/api/v1/recovery/{challenge['id']}/evidence",
        json=evidence,
        headers=headers(h, "proof", 1),
    )
    assert r.status_code == 200, r.text
    r = h.client.post(
        f"/api/v1/recovery/{challenge['id']}:decide",
        json={"decision": "Approved", "reason": "separate reviewer"},
        headers={**headers(h, "approve", 2), "Authorization": "Bearer " + h.bob},
    )
    assert r.status_code == 200, r.text
    view = h.service.workload(h.token, UUID(item["workload_id"]))
    assert view["phase"] == "Finished" and view["release_state"] == "ReleaseVerified"
    usage = h.service.usage(h.token, UUID(h.project))
    assert usage["reserved_gpu_units"] == usage["reserved_cpu_millicores"] == 0
    assert usage["settled_gpu_ms"] == ("1000" if profile == "gpu" else "0")
