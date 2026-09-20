"""Offline route generation derives the exact local mapping, without exposing config paths."""

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import pytest
from gpu_platform_agent.journal import digest
from gpu_platform_agent.user_cpu_route import build_route, main
from gpu_platform_contracts.agent_routes import AgentRoute
from test_cpu_jobs import cpu as cpu


def configuration(cpu):
    return {
        **{k: v for k, v in cpu[2].values.items() if k != "image"},
        "project_id": str(uuid4()),
        "pool_id": str(uuid4()),
        "scope_id": str(uuid4()),
        "architecture": "amd64",
        "service_account": {"name": "workload", "uid": str(uuid4())},
        "agent_service_account_uid": str(uuid4()),
        "network": {
            "profile": "project-private",
            "contract": "attempt-peers-dns-v1",
            "dns_addresses": ["10.43.0.10"],
        },
        "references": json.loads(
            (Path(__file__).parents[1] / "examples/user-workloads/cpu-references.json").read_text()
        ),
    }


def test_offline_draft_has_exact_hash_and_capabilities(cpu, tmp_path, capsys):
    values = configuration(cpu)
    source = tmp_path / "config.json"
    source.write_text(json.dumps(values))
    dest = tmp_path / "route.json"
    until = (datetime.now(UTC) + timedelta(hours=1)).isoformat()
    main(["--config", str(source), "--valid-until", until, "--output", str(dest)])
    assert json.loads(capsys.readouterr().out) == {
        "state": "OperatorRouteDraft",
        "registered": False,
        "live_verified": False,
    }
    route = AgentRoute.model_validate_json(dest.read_text())
    assert route.configuration_sha256 == digest(values)
    assert [g.writable for g in route.storage_grants] == [False, True]
    assert route.secret_grants[0].keys == ("token",)
    assert dest.stat().st_mode & 0o777 == 0o600
    assert "token_file" not in dest.read_text() and values["token_file"] not in dest.read_text()
    original = dest.read_bytes()
    with pytest.raises(SystemExit) as error:
        main(["--config", str(source), "--valid-until", until, "--output", str(dest)])
    assert error.value.code == 2 and dest.read_bytes() == original


@pytest.mark.parametrize(
    "invalid",
    ["expired", "naive", "invalid-config", "unknown-field", "duplicate-grant", "wrong-rank"],
)
def test_invalid_draft_is_rejected(cpu, invalid):
    values = configuration(cpu)
    until = datetime.now(UTC) + timedelta(hours=1)
    if invalid == "expired":
        until = datetime.now(UTC) - timedelta(seconds=1)
    elif invalid == "naive":
        until = until.replace(tzinfo=None)
    elif invalid == "invalid-config":
        values["service_account"]["uid"] = "bad"
    elif invalid == "unknown-field":
        values["raw_credential"] = "must-not-accept"
    elif invalid == "duplicate-grant":
        values["references"]["storage"].append(values["references"]["storage"][0])
    else:
        values["references"]["storage"][0]["rank"] = 1
    from gpu_platform_agent.journal import ProtocolError

    with pytest.raises((ValueError, ProtocolError)):
        build_route(values, until)
