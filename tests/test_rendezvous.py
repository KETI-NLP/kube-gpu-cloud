"""Versioned rendezvous must preserve old manifests and reject profile downgrade."""

# ruff: noqa: F811

import copy
import json
import sqlite3
from uuid import uuid4

import psycopg
import pytest
from conftest import query
from gpu_platform_agent.ddp_jobs import DdpJobs
from gpu_platform_agent.journal import ProtocolError
from test_checkpoints import checkpoint_run  # noqa: F401
from test_cpu_jobs import cpu  # noqa: F401
from test_ddp_jobs import ddp, ddp_spec  # noqa: F401


@pytest.mark.parametrize("checkpoint_run", [5], indirect=True)
def test_v5_clusterip_pin_and_legacy_manifest_preservation(h, checkpoint_run):
    assert (
        h.client.get("/api/v1/capabilities", headers=h.headers).json()["checkpoint_reporting"]
        == "experimental-ddp-template-v5-clusterip-tested"
    )
    directory, cfg, api, _, _, _ = checkpoint_run
    backend = DdpJobs(api, cfg)
    attempt = str(uuid4())
    resources = ddp_spec(h)["resources"]
    old = backend.manifest(
        attempt, resources, 60, reporting="pod-log-v2", checkpoint={"mode": "save"}
    )
    new = backend.manifest(
        attempt,
        resources,
        60,
        reporting="pod-log-v2",
        checkpoint={"mode": "save"},
        rendezvous_profile="cluster-ip-v1",
    )
    assert old["ranks"] == new["ranks"]  # frozen v4 training/reporting bytes and Job hashes
    assert old["service"]["spec"]["clusterIP"] == "None"
    assert (
        new["service"]["spec"]["type"] == "ClusterIP" and "clusterIP" not in new["service"]["spec"]
    )
    with sqlite3.connect(directory / "journal.sqlite3") as c:
        state = json.loads(c.execute("SELECT state FROM executions").fetchone()[0])
    assert backend.reference(state)["scope"]["rendezvous_profile"] == "cluster-ip-v1"
    assert backend.valid_service(state["manifest"]["service"], api.api.service)
    for address in ["None", "", "0.0.0.0", "127.0.0.1", "224.0.0.1", "169.254.1.1"]:
        bad = copy.deepcopy(api.api.service)
        bad["spec"]["clusterIP"] = address
        assert not backend.valid_service(state["manifest"]["service"], bad)
    for profile in ["unknown", "cluster-ip-v1"]:
        with pytest.raises(ProtocolError):
            backend.manifest(attempt, resources, 60, rendezvous_profile=profile)


@pytest.mark.parametrize("checkpoint_run", [4], indirect=True)
def test_legacy_agent_cannot_admit_v5(h, checkpoint_run, submit):
    with psycopg.connect(h.dsn) as c:
        c.execute("UPDATE control.agents SET rendezvous_profile=NULL")
    spec = ddp_spec(h)
    spec.update(template={**spec["template"], "version": 5}, checkpoint={"mode": "save"})
    result = submit(body=spec, key="v5-unsupported")
    assert result.status_code == 422 and result.json()["error"]["code"] == "RendezvousUnavailable"
    assert len(query(h, "SELECT * FROM control.workloads")) == 1


@pytest.mark.parametrize("checkpoint_run", [5], indirect=True)
def test_central_rejects_rendezvous_downgrade_without_mutating_pins(h, checkpoint_run):
    _, _, _, http, _, _ = checkpoint_run
    before = query(h, "SELECT * FROM control.attempt_group_pins")
    observation = query(h, "SELECT * FROM control.agent_observations ORDER BY seq DESC LIMIT 1")[0]
    changed = copy.deepcopy(observation["result"])
    changed["group"]["scope"].pop("rendezvous_profile")
    with pytest.raises(AssertionError) as error:
        http.request(
            "/observations",
            {
                "schema_version": 1,
                "source_id": str(query(h, "SELECT source_id FROM control.agents")[0]["source_id"]),
                "seq": observation["seq"] + 1,
                "command_id": str(observation["command_id"]),
                "result": changed,
            },
        )
    assert "GroupIdentityConflict" in str(error.value)
    assert query(h, "SELECT * FROM control.attempt_group_pins") == before
