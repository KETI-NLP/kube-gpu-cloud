"""Scheduled TEST graphs never prove allocation, first launch or historical coverage."""

# ruff: noqa: F811

import hashlib
import json
import os
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from uuid import uuid4

import pytest
from gpu_platform_agent.nri_live_registration import (
    PROSPECTIVE_CONTRACT,
    validate_live_source_bundle,
)
from gpu_platform_agent.nri_prospective_registration import (
    compact_install_ids,
    current_scheduled_lws_snapshot,
    main,
    prepare_prospective_registration,
)
from gpu_platform_agent.nri_s1_live_source_stage import stage_source_material
from gpu_platform_evidence import canonical
from test_nri_live_registration import inputs, kubernetes_snapshot
from test_nri_protocol import callback, configure, response
from test_nri_protocol import peer as nri_peer  # noqa: F401


def fixture(tmp_path, node_name="workstation1"):
    values = inputs(tmp_path)
    values["node"]["name"] = node_name
    snapshot = kubernetes_snapshot(values)
    snapshot["cluster_uid"] = values["cluster_uid"]
    snapshot["group_state"] = "Submitted"
    snapshot["expected_pods"] = [
        {k: p[k] for k in ("rank", "name", "uid", "node")} for p in values["pods"]
    ]
    snapshot["lws"]["status"] = {
        "observedGeneration": 0,
        "conditions": [{"type": "Available", "status": "False"}],
    }
    for pod in snapshot["pods"]:
        pod["status"] = {
            "phase": "Pending",
            "containerStatuses": [
                {
                    "name": "engine",
                    "ready": False,
                    "restartCount": 0,
                    "state": {"waiting": {"reason": "ContainerCreating"}},
                }
            ],
        }
    return values, snapshot


def prepare(values, snapshot):
    return prepare_prospective_registration(
        values["directory"],
        cluster_uid=snapshot["cluster_uid"],
        build_digest=values["build_digest"],
        principal=values["principal"],
        **{k: v for k, v in snapshot.items() if k != "cluster_uid"},
    )


def test_request_scoped_names_match_the_original_registration(tmp_path):
    values, snapshot = fixture(tmp_path)
    ticket = str(uuid4())
    uid = snapshot["expected_node"]["uid"]
    names = compact_install_ids(ticket, uid)
    assert names["source"] != names["publisher"]
    assert names != compact_install_ids(str(uuid4()), uid)
    assert names != compact_install_ids(ticket, str(uuid4()))
    args = dict(
        snapshot,
        build_digest=values["build_digest"],
        principal=values["principal"],
        s1_request_uid=ticket,
    )
    result = prepare_prospective_registration(values["directory"], **args)
    assert result["source_id"] == names["source"]
    original = files(values["directory"])
    with pytest.raises(ValueError, match="LiveSourceDirectoryExists"):
        prepare_prospective_registration(values["directory"], **args)
    assert files(values["directory"]) == original


def files(directory):
    return {p.name: p.read_bytes() for p in directory.iterdir()}


@pytest.mark.parametrize("node_name", ["workstation1", "spark-6bd6"])
def test_scheduled_source_is_sealed_without_future_CID_or_authority(tmp_path, node_name):
    values, snapshot = fixture(tmp_path, node_name)
    before = deepcopy(snapshot)
    current = current_scheduled_lws_snapshot(**snapshot)
    assert current["physical_absence_or_fence_proved"] is False
    result = prepare(values, snapshot)
    assert snapshot == before
    binding, registered, _ = validate_live_source_bundle(
        *[
            files(values["directory"])[n]
            for n in ("binding.json", "registration.json", "private.key")
        ]
    )
    assert binding["contract"] == result["binding_contract"] == PROSPECTIVE_CONTRACT
    assert binding["pods"] == snapshot["expected_pods"]
    assert all("container_id" not in p for p in binding["pods"])
    assert binding["historical_coverage"] is result["historical_coverage"] is False
    assert all(
        result[k] is False
        for k in (
            "accounting_eligible",
            "release_verified",
            "execution_enabled",
            "physical_absence_or_fence_proved",
        )
    )
    assert registered["registration"]["profile"] == "nri-observation-v2"
    assert registered["registration"]["capabilities"] == ["runtime_events"]
    assert registered["pod_uids"] == sorted(p["uid"] for p in snapshot["expected_pods"])


@pytest.mark.parametrize(
    "mutate",
    [
        lambda s: s.update(group_state="Unknown"),
        lambda s: s.update(group_state="Running"),
        lambda s: s["namespace"]["metadata"].update(uid=str(uuid4())),
        lambda s: s["lws"]["metadata"].update(uid=str(uuid4())),
        lambda s: s["lws"]["metadata"].update(deletionTimestamp="2026-10-12T03:00:00Z"),
        lambda s: s["lws"]["metadata"]["annotations"].update(
            {"gpu-platform.dev/manifest-sha256": "0" * 64}
        ),
        lambda s: s["lws"]["metadata"]["annotations"].update(
            {"gpu-platform.dev/group-attempt": str(uuid4())}
        ),
        lambda s: s["lws"]["status"]["conditions"][0].update(status="True"),
        lambda s: s["node"]["metadata"].update(uid=str(uuid4())),
        lambda s: s["node"]["status"]["nodeInfo"].update(bootID=str(uuid4())),
        lambda s: s["node"]["status"]["nodeInfo"].update(
            containerRuntimeVersion="containerd://other"
        ),
        lambda s: s["node"]["status"]["conditions"][0].update(status="False"),
        lambda s: s["pods"][0]["metadata"].update(uid=str(uuid4())),
        lambda s: s["pods"][0]["metadata"].update(namespace="foreign"),
        lambda s: s["pods"][0]["metadata"].update(deletionTimestamp="2026-10-12T03:00:00Z"),
        lambda s: s["pods"][0]["metadata"]["labels"].update(
            {"leaderworkerset.sigs.k8s.io/worker-index": "1"}
        ),
        lambda s: s["pods"][0]["metadata"]["labels"].update(
            {"gpu-platform.dev/group-attempt": str(uuid4())}
        ),
        lambda s: s["pods"][0]["spec"].update(nodeName="other-node"),
        lambda s: s["pods"].pop(),
        lambda s: s["pods"].append(deepcopy(s["pods"][0])),
        lambda s: s["pods"][0]["status"].update(phase="Running"),
        lambda s: s["pods"][0]["status"].update(phase="Succeeded"),
        lambda s: s["pods"][0]["status"]["containerStatuses"][0].update(
            containerID="containerd://" + "a" * 64
        ),
        lambda s: s["pods"][0]["status"]["containerStatuses"][0].update(state={"running": {}}),
        lambda s: s["pods"][0]["status"]["containerStatuses"][0].update(state={"terminated": {}}),
        lambda s: s["pods"][0]["status"]["containerStatuses"][0].update(
            lastState={"terminated": {}}
        ),
        lambda s: s["pods"][0]["status"]["containerStatuses"][0].update(restartCount=1),
        lambda s: s["pods"][0]["status"]["containerStatuses"][0].update(containerID=None),
        lambda s: s["pods"][0]["status"]["containerStatuses"][0].update(containerID=0),
        lambda s: s["pods"][0]["status"]["containerStatuses"][0].update(ready=0),
        lambda s: s["pods"][0]["status"]["containerStatuses"][0].update(started=0),
        lambda s: s["pods"][0]["status"]["containerStatuses"][0].update(restartCount=False),
        lambda s: s["pods"][0].update(status=None),
        lambda s: s["lws"].update(status=None),
        lambda s: s["node"]["status"].update(conditions=[None]),
        lambda s: s["expected_pods"][0].update(container_id=None),
        lambda s: s["expected_node"].update(runtime="containerd://"),
    ],
)
def test_changed_or_already_observed_graph_rejects_before_key_or_leaf(tmp_path, mutate):
    values, snapshot = fixture(tmp_path)
    mutate(snapshot)
    with pytest.raises(ValueError):
        prepare(values, snapshot)
    assert not values["directory"].exists()


@pytest.mark.parametrize("field", ["initContainerStatuses", "ephemeralContainerStatuses"])
def test_non_engine_container_already_observed_also_rejects(tmp_path, field):
    values, snapshot = fixture(tmp_path)
    snapshot["pods"][0]["status"][field] = [{"containerID": "containerd://" + "b" * 64}]
    with pytest.raises(ValueError, match="AlreadyObserved"):
        prepare(values, snapshot)
    assert not values["directory"].exists()


def test_missing_current_container_status_is_scope_only_not_physical_absence(tmp_path):
    values, snapshot = fixture(tmp_path)
    for pod in snapshot["pods"]:
        pod["status"].pop("containerStatuses")
    result = prepare(values, snapshot)
    assert result["physical_absence_or_fence_proved"] is False
    assert result["historical_coverage"] is False


def test_stage_reopen_uses_same_contract_key_registration_and_false_rights(tmp_path):
    values, snapshot = fixture(tmp_path)
    result = prepare(values, snapshot)
    parent = tmp_path / "host"
    parent.mkdir(mode=0o700)
    child = parent / result["source_id"]
    child.mkdir(mode=0o755)
    options = dict(
        binding_file=values["directory"] / "binding.json",
        registration_file=values["directory"] / "registration.json",
        private_key_file=values["directory"] / "private.key",
        journal_directory=child,
        expected_source_id=result["source_id"],
        expected_uid=os.geteuid(),
        expected_parent=parent,
        expected_initial_uid=os.geteuid(),
        expected_initial_gid=os.getegid(),
    )
    first, registered = stage_source_material(**options)
    before = files(child)
    resumed, same = stage_source_material(**options)
    assert first["resumed"] is False and resumed["resumed"] is True
    assert registered == same and files(child) == before
    assert resumed["allocation_or_fence_authority"] is False


def test_competing_first_creators_do_not_regenerate_or_adopt(tmp_path):
    values, snapshot = fixture(tmp_path)

    def worker():
        try:
            return prepare(values, snapshot)
        except ValueError:
            return None

    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda _: worker(), range(2)))
    assert sum(r is not None for r in results) == 1
    before = files(values["directory"])
    with pytest.raises(ValueError, match="DirectoryExists"):
        prepare(values, snapshot)
    assert files(values["directory"]) == before


def test_partial_write_is_preserved_and_never_recreated(tmp_path, monkeypatch):
    from gpu_platform_agent import nri_live_registration as module

    values, snapshot = fixture(tmp_path)
    original = module._write

    def fail_second(path, raw):
        if path.name == "registration.json":
            raise OSError("TEST write interruption")
        return original(path, raw)

    monkeypatch.setattr(module, "_write", fail_second)
    with pytest.raises(OSError):
        prepare(values, snapshot)
    before = files(values["directory"])
    assert set(before) == {"binding.json"}
    monkeypatch.setattr(module, "_write", original)
    with pytest.raises(ValueError, match="DirectoryExists"):
        prepare(values, snapshot)
    assert files(values["directory"]) == before


@pytest.mark.parametrize(
    "mutate",
    [
        lambda b: b.update(historical_coverage=True),
        lambda b: b.update(execution_enabled=True),
        lambda b: b["pods"][0].update(container_id="a" * 64),
        lambda b: b.update(contract="gpu-platform-nri-live-lws-binding/v1"),
    ],
)
def test_bundle_cannot_claim_history_CID_rights_or_relabel_as_live(tmp_path, mutate):
    values, snapshot = fixture(tmp_path)
    prepare(values, snapshot)
    binding = json.loads((values["directory"] / "binding.json").read_bytes())
    mutate(binding)
    with pytest.raises(ValueError):
        validate_live_source_bundle(
            canonical(binding),
            (values["directory"] / "registration.json").read_bytes(),
            (values["directory"] / "private.key").read_bytes(),
        )


def test_cli_check_does_not_create_and_prepare_replay_rejects_safely(tmp_path, capsys):
    values, snapshot = fixture(tmp_path)
    config = tmp_path / "config.json"
    config.write_bytes(
        canonical(
            dict(
                directory=str(values["directory"]),
                cluster_uid=snapshot.pop("cluster_uid"),
                build_digest=values["build_digest"],
                principal=values["principal"],
                snapshot=snapshot,
            )
        )
    )
    config.chmod(0o600)
    assert main(["--check", str(config)]) == 0
    assert not values["directory"].exists()
    assert main(["--prepare", str(config)]) == 0
    before = files(values["directory"])
    assert main(["--prepare", str(config)]) == 2
    output = capsys.readouterr()
    assert output.err == "NriProspectiveSourceRejected\n"
    assert "private.key" not in output.out and "private_key" not in output.out
    assert files(values["directory"]) == before
    assert hashlib.sha256(before["binding.json"]).hexdigest()


def test_prospective_callback_CID_raw_lost_ACK_and_restart_use_existing_intake(
    h, tmp_path, nri_peer
):  # noqa: F811
    from conftest import query
    from gpu_platform_agent.observation_outbox import ObservationOutbox
    from gpu_platform_evidence.nri_wire import message
    from test_observation_ingest import admin
    from test_observation_outbox import Remote

    values, snapshot = fixture(tmp_path)
    values["node"]["runtime"] = "containerd://test-build"
    snapshot["expected_node"]["runtime"] = "containerd://test-build"
    snapshot["node"]["status"]["nodeInfo"]["containerRuntimeVersion"] = "containerd://test-build"
    prepare(values, snapshot)
    data = files(values["directory"])
    registered = json.loads(data["registration.json"])
    key = data["private.key"].decode().strip()
    token = "TEST-prospective-source-" + uuid4().hex
    registration_values = dict(
        project_id=h.project,
        registration=registered,
        token_hash=hashlib.sha256(token.encode()).hexdigest(),
        reason="TEST scheduled metadata plus scripted NRI, never physical authority",
    )
    result = h.client.post(
        "/api/v1/observation-sources",
        json=registration_values,
        headers=admin(h, "prospective-test"),
    )
    assert result.status_code == 200, result.text
    session, runtime, _, pod, container = nri_peer
    pod.uid = snapshot["expected_pods"][0]["uid"]
    session.pod_uids = frozenset(registered["pod_uids"])
    box_path = tmp_path / "outbox"
    box = ObservationOutbox(box_path, registered, key)
    session.sink = box
    remote = Remote(h, (key, registered, token, registration_values))
    try:
        configure(nri_peer)
        callback(runtime, 3, "Synchronize", message("SynchronizeRequest")())
        assert session.poll(timeout=0.3) == 1
        response(runtime, "SynchronizeResponse")
        assert box.status()["retained"] == 2
        assert container.id not in data["binding.json"].decode()
        callback(
            runtime,
            5,
            "CreateContainer",
            message("CreateContainerRequest")(pod=pod, container=container),
        )
        assert session.poll(timeout=0.3) == 1
        response(runtime, "CreateContainerResponse")
        callback(
            runtime,
            7,
            "StateChange",
            message("StateChangeEvent")(event=6, pod=pod, container=container),
        )
        assert session.poll(timeout=0.3) == 1
        response(runtime, "Empty")
        session.close()
        kinds = [
            json.loads(row[0])["kind"]
            for row in box.c.execute("SELECT raw FROM batches ORDER BY seq")
        ]
        assert kinds == ["Configure", "Synchronize", "Create", "Start", "Gap"]
        raw = "".join(row[0] for row in box.c.execute("SELECT raw FROM batches ORDER BY seq"))
        assert container.id in raw and "secret" not in raw
        assert all(
            json.loads(row[0])["release_verified"] is False
            for row in box.c.execute("SELECT raw FROM batches")
        )
        original = remote.append_batch
        posts = []

        def lose_response(envelope):
            posts.append(envelope)
            original(envelope)
            raise TimeoutError("TEST loss after central commit")

        remote.append_batch = lose_response
        with pytest.raises(TimeoutError):
            box.flush(remote)
        assert box.status()["acknowledged"] == 0
    finally:
        box.close()
    remote.append_batch = lambda envelope: (posts.append(envelope), original(envelope))[1]
    reopened = ObservationOutbox(box_path, registered)
    try:
        assert reopened.flush(remote)["acknowledged"] == 5
        assert reopened.flush(remote)["delivered"] == 0 and len(posts) == 5
        assert reopened.status()["retained"] == reopened.status()["acknowledged"] == 5
        assert all(
            reopened.status()[k] is False for k in ("accounting_eligible", "execution_enabled")
        )
        assert query(h, "SELECT count(*) AS n FROM control.observation_batches")[0]["n"] == 5
        assert query(h, "SELECT count(*) AS n FROM control.usage_intervals")[0]["n"] == 0
        assert query(h, "SELECT count(*) AS n FROM control.ledger")[0]["n"] == 0
    finally:
        reopened.close()
    assert json.loads(data["binding.json"])["historical_coverage"] is False


@pytest.mark.parametrize(
    "field,value",
    [
        ("directory", "relative"),
        ("directory", None),
        ("directory", "/tmp/../source"),
        ("cluster_uid", "invalid"),
        ("build_digest", "invalid"),
        ("principal", "wrong"),
    ],
)
@pytest.mark.parametrize("mode", ["--check", "--prepare"])
def test_cli_validates_complete_config_before_check_or_create(tmp_path, capsys, field, value, mode):
    values, snapshot = fixture(tmp_path)
    config = dict(
        directory=str(values["directory"]),
        cluster_uid=snapshot.pop("cluster_uid"),
        build_digest=values["build_digest"],
        principal=values["principal"],
        snapshot=snapshot,
    )
    config[field] = value
    path = tmp_path / "invalid.json"
    path.write_bytes(canonical(config))
    path.chmod(0o600)
    assert main([mode, str(path)]) == 2
    output = capsys.readouterr()
    assert not output.out and output.err == "NriProspectiveSourceRejected\n"
    assert not values["directory"].exists()
