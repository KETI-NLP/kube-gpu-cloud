"""Operator route capability boundaries and offline route CLI output."""

import json
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from gpu_platform_agent.journal import ProtocolError, digest, iso
from gpu_platform_agent.user_training_route import build_route, main
from gpu_platform_contracts.training_routes import TrainingAgentRoute
from gpu_platform_contracts.workloads import WorkloadSpec
from test_user_training_jobs import command
from test_user_training_jobs import training as training


def route(training):
    return build_route(training[0][2].values, (datetime.now(UTC) + timedelta(hours=1)).isoformat())


@pytest.mark.parametrize(
    "fault",
    [
        "expired",
        "naive",
        "same-node",
        "same-uid",
        "rank-order",
        "missing-rank",
        "gpu-mismatch",
        "extra",
        "bool-cap",
    ],
)
def test_invalid_training_route_is_rejected(training, fault):
    value = route(training)
    if fault == "expired":
        with pytest.raises(ValueError):
            build_route(training[0][2].values, datetime.now(UTC) - timedelta(seconds=1))
        return
    if fault == "naive":
        value["valid_until"] = "2030-01-01T00:00:00"
    elif fault == "same-node":
        value["nodes"][1]["name"] = value["nodes"][0]["name"]
    elif fault == "same-uid":
        value["nodes"][1]["uid"] = value["nodes"][0]["uid"]
    elif fault == "rank-order":
        value["nodes"].reverse()
    elif fault == "missing-rank":
        value["nodes"].pop()
    elif fault == "gpu-mismatch":
        value["gpu_resource"] = None
    elif fault == "bool-cap":
        value["max_gpu_per_node"] = True
    else:
        value["credential"] = "secret-marker"
    with pytest.raises(ValueError):
        TrainingAgentRoute.model_validate(value)


@pytest.mark.parametrize(
    "field",
    [
        "pool_id",
        "architecture",
        "gpu_class",
        "max_gpu_per_node",
        "max_processes_per_node",
        "max_cpu_millicores_per_node",
        "max_memory_bytes_per_node",
        "expiry",
    ],
)
def test_route_accepts_only_the_pinned_capability(training, field):
    value = route(training)
    spec = WorkloadSpec.model_validate(training[1])
    if field == "pool_id":
        value[field] = str(uuid4())
    elif field == "architecture":
        spec = spec.model_copy(
            update={"images": tuple(i for i in spec.images if i.architecture == "amd64")}
        )
    elif field == "gpu_class":
        value.update(gpu_class=None, gpu_resource=None, max_gpu_per_node=0)
    elif field == "expiry":
        value["valid_until"] = datetime.now(UTC) - timedelta(seconds=1)
    else:
        value[field] = 1
    assert not TrainingAgentRoute.model_validate(value).accepts(spec, datetime.now(UTC))


@pytest.mark.parametrize(
    "field",
    [
        "scope_id",
        "namespace_uid",
        "queue",
        "nodes",
        "configuration_sha256",
        "valid_until",
        "max_gpu_per_node",
    ],
)
def test_agent_rechecks_route_before_persisting_authority(training, field):
    value = command(training, uuid4())["body"]["payload"]
    r = value["user_workload"]["route"]
    if field in {"scope_id", "namespace_uid"}:
        r[field] = str(uuid4())
    elif field == "queue":
        r["queue"]["uid"] = str(uuid4())
    elif field == "nodes":
        r["nodes"][1]["uid"] = str(uuid4())
    elif field == "configuration_sha256":
        r[field] = "0" * 64
    elif field == "valid_until":
        r[field] = iso(training[0][3][0] + 10000)
    else:
        r[field] = 1
    with pytest.raises(ProtocolError):
        training[0][5].prepare_user(
            str(uuid4()), value, training[0][3][0], training[0][3][0] + 60000
        )
    assert not training[0][4].calls


def test_offline_route_cli_has_private_exclusive_output_and_no_credential_reads(
    training, tmp_path, capsys
):
    cfg = training[0][2].values
    source, dest = tmp_path / "config.json", tmp_path / "route.json"
    source.write_text(json.dumps(cfg))
    until = (datetime.now(UTC) + timedelta(hours=1)).isoformat()
    args = ["--config", str(source), "--valid-until", until, "--output", str(dest)]
    main(args)
    assert json.loads(capsys.readouterr().out)["live_verified"] is False
    r = TrainingAgentRoute.model_validate_json(dest.read_text())
    assert r.configuration_sha256 == digest(cfg)
    assert [n.model_dump(mode="json") for n in r.nodes] == cfg["ranks"]
    assert r.queue.model_dump(mode="json") == cfg["queue"]
    assert dest.stat().st_mode & 0o777 == 0o600
    assert "token_file" not in dest.read_text() and cfg["token_file"] not in dest.read_text()
    original = dest.read_bytes()
    with pytest.raises(SystemExit) as error:
        main(args)
    assert error.value.code == 2 and dest.read_bytes() == original


@pytest.mark.parametrize(
    "raw", ['{"token_file":"secret-marker","token_file":"other"}', '{"private":NaN}', "[]"]
)
def test_route_cli_rejects_ambiguous_documents_without_echo(tmp_path, capsys, raw):
    source = tmp_path / "bad.json"
    source.write_text(raw)
    with pytest.raises(SystemExit):
        main(
            [
                "--config",
                str(source),
                "--valid-until",
                "2030-01-01T00:00:00Z",
                "--output",
                str(tmp_path / "out.json"),
            ]
        )
    assert "secret-marker" not in capsys.readouterr().err
    assert not (tmp_path / "out.json").exists()
