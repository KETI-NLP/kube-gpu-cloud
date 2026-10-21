"""Synthetic four-target writes use the original rollout/current-CAS machinery."""

import copy
import subprocess
from pathlib import Path
from uuid import uuid4

import pytest
from test_pilot_runtime_database_projection_rollout import original
from test_pilot_runtime_database_projection_rollout import prepared as source_prepared
from test_update_release_pilot_runtime import rollout_fixture

from scripts import release_pilot_kubernetes_bundle as bundle
from scripts import update_release_pilot_runtime as runtime


@pytest.fixture
def prepared(tmp_path):
    return source_prepared.__wrapped__(tmp_path)


def projection_fixture(tmp_path, monkeypatch, prepared):
    private = tmp_path / "control"
    private.mkdir(mode=0o700)
    args, state, runner = rollout_fixture(private, monkeypatch)
    args.release = "v0.829"
    args.isolate_runtime_database_role = True
    args.deployment = []
    for name in runtime.DEPLOYMENTS:
        current = original(prepared, name)
        current["metadata"]["namespace"] = args.namespace
        path = f"/apis/apps/v1/namespaces/{args.namespace}/deployments/{name}"
        state.objects[path] = current
        args.deployment.append(name + "=" + current["metadata"]["uid"])
    return args, state, runner


@pytest.mark.parametrize("dry_run", [True, False])
def test_four_target_projection_uses_existing_rollout_preserves_secret_and_restarts(
    tmp_path, monkeypatch, prepared, dry_run
):
    args, state, runner = projection_fixture(tmp_path, monkeypatch, prepared)
    before = copy.deepcopy(state.objects)
    args.dry_run = dry_run
    result = runtime.run(args, runner=runner)
    if dry_run:
        assert state.writes == [] and state.objects == before
        assert not Path(args.receipt_output).exists()
        assert all(row["runtime_database_role_isolated"] for row in result["deployments"])
        return
    assert result["accepted"] is True
    assert state.writes == ["Secret"] + ["Deployment"] * 4
    for name, role in runtime.DEPLOYMENTS.items():
        path = f"/apis/apps/v1/namespaces/{args.namespace}/deployments/{name}"
        after = state.objects[path]
        assert after["metadata"]["uid"] == before[path]["metadata"]["uid"]
        assert after["spec"]["template"]["spec"]["initContainers"][
            0
        ] == bundle._volume_materializer(args.desired_image, runtime.SECRET, database_role=role)
    secret = f"/api/v1/namespaces/{args.namespace}/secrets/{runtime.SECRET}"
    assert runtime._private_non_release_material(
        before[secret]
    ) == runtime._private_non_release_material(state.objects[secret])
    args.receipt_output = str(tmp_path / "rerun.json")
    assert runtime.run(args, runner=runner)["accepted"] is True
    assert len(state.writes) == 5


@pytest.mark.parametrize("lost_after", [1, 2, 3, 4, 5])
def test_projection_response_loss_does_not_reapply_original_uid_CAS(
    tmp_path, monkeypatch, prepared, lost_after
):
    args, state, runner = projection_fixture(tmp_path, monkeypatch, prepared)

    def lose_once():
        if len(state.writes) == lost_after:
            state.post_write = None
            raise subprocess.TimeoutExpired("synthetic-replace", 1)

    state.post_write = lose_once
    with pytest.raises(ValueError, match="PilotReplaceOutcomeUnknown"):
        runtime.run(args, runner=runner)
    assert len(state.writes) == lost_after
    assert not Path(args.receipt_output).exists()
    assert runtime.run(args, runner=runner)["accepted"] is True
    assert state.writes == ["Secret"] + ["Deployment"] * 4


@pytest.mark.parametrize("name", runtime.DEPLOYMENTS)
def test_foreign_projection_is_rejected_before_first_write(tmp_path, monkeypatch, prepared, name):
    args, state, runner = projection_fixture(tmp_path, monkeypatch, prepared)
    path = f"/apis/apps/v1/namespaces/{args.namespace}/deployments/{name}"
    state.objects[path]["spec"]["template"]["spec"]["initContainers"][0]["command"][2] += "; false"
    before = copy.deepcopy(state.objects)
    with pytest.raises(ValueError, match="PilotDeploymentProjectionDrift"):
        runtime.run(args, runner=runner)
    assert state.writes == [] and state.objects == before


@pytest.mark.parametrize("drift", ["subject", "boot", "namespace"])
def test_projection_rechecks_current_authority_between_existing_writes(
    tmp_path, monkeypatch, prepared, drift
):
    args, state, runner = projection_fixture(tmp_path, monkeypatch, prepared)

    def change():
        if drift == "subject":
            state.subject = "foreign"
        elif drift == "boot":
            state.objects["/api/v1/nodes/node"]["status"]["nodeInfo"]["bootID"] = str(uuid4())
        else:
            state.objects["/api/v1/namespaces/pilot"]["metadata"]["uid"] = str(uuid4())

    state.post_write = change
    with pytest.raises(ValueError, match="Pilot(Subject|RolloutNode|RolloutTarget)Changed"):
        runtime.run(args, runner=runner)
    assert state.writes == ["Secret"]
    assert not Path(args.receipt_output).exists()
