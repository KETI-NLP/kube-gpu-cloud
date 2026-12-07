import json
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest
from gpu_platform.domain.serving_execution import group_name
from test_runtime_submitted_members import submitted as submitted  # noqa: F401

from scripts import runtime_nvidia_serving as serving


def test_installer_standby_is_current_for_one_job_and_one_original_pair():
    now = datetime.now(UTC)
    ticket, job_uid, review_uid = (str(uuid4()) for _ in range(3))
    sha, image = "a" * 64, "registry/installer@sha256:" + "b" * 64
    expires = (now + timedelta(minutes=5)).isoformat()
    published = dict(state="OriginalPairPublished", request_uid=ticket, result_sha256=sha)
    pin = dict(
        s1_uid=ticket,
        s1_digest=sha,
        job_uid=job_uid,
        image=image,
        installer_account="installer",
        expires_at=expires,
    )
    job_name = "gp-observer-install-" + ticket
    review_name = "gp-installer-review-" + ticket
    command = ["python", "-B", "-m", "scripts.install_scheduled_compact_observers"]
    args = ["--approval", "/tmp/reviewed/approval.json"]
    pod = dict(
        serviceAccountName="installer",
        restartPolicy="Never",
        initContainers=[
            dict(name="reviewed-inputs", image=image),
            dict(
                name="verify-standby",
                image=image,
                command=command,
                args=["--pre-reservation-check", *args],
            ),
        ],
        containers=[dict(name="installer", image=image, command=command, args=args)],
    )
    anns = {
        "gpu-platform.dev/s1-uid": ticket,
        "gpu-platform.dev/s1-digest": sha,
        "gpu-platform.dev/installer-expires": expires,
    }
    job = dict(
        kind="Job",
        metadata=dict(name=job_name, namespace="system", uid=job_uid, annotations=anns),
        spec=dict(backoffLimit=0, activeDeadlineSeconds=600, template=dict(spec=pod)),
        status=dict(ready=1, active=1, startTime=now.isoformat()),
    )
    review = dict(
        kind="ConfigMap",
        immutable=True,
        metadata=dict(name=review_name, namespace="system", uid=review_uid),
        data={
            "standby.json": json.dumps(pin),
            "request.json": json.dumps(dict(image=image, s1_uid=ticket)),
        },
    )
    get = {
        "/api/v1/namespaces/system/configmaps/" + review_name: review,
        "/apis/batch/v1/namespaces/system/jobs/" + job_name: job,
    }.__getitem__
    assert (
        serving.installer_standby(get, "system", published, review_uid, now=now)["job_uid"]
        == job_uid
    )
    for instant, key, value in (
        (now + timedelta(minutes=6), "active", 1),
        (now, "ready", 0),
        (now, "failed", 1),
    ):
        status = job["status"].copy()
        job["status"][key] = value
        with pytest.raises(ValueError):
            serving.installer_standby(get, "system", published, review_uid, now=instant)
        job["status"] = status
    job["metadata"]["uid"] = str(uuid4())
    with pytest.raises(ValueError):
        serving.installer_standby(get, "system", published, review_uid, now=now)


def publisher_input(deployment):
    return dict(
        deployment_id=deployment,
        usage=dict(owner_id=str(uuid4()), public_key="1" * 64),
        release=dict(owner_id=str(uuid4()), public_key="2" * 64),
    )


def test_controller_retains_group_on_lost_response_and_stops_only_once(
    submitted, tmp_path, monkeypatch
):
    group, pods, boots = submitted
    deployment = str(uuid4())
    group["deployment_id"] = deployment
    runtime = dict(
        contract="user-serving-runtime-class-v1",
        handler="nvidia",
        object=dict(name="nvidia", uid=str(uuid4())),
    )
    group["binding"]["user_runtime"]["runtime_class"] = runtime
    placement = dict(runtime=dict(runtime_class=runtime))
    stopped, reads = [], []
    owner = SimpleNamespace(
        serving_group=lambda dep: group, stop_serving=lambda *args: stopped.append(args)
    )
    api = SimpleNamespace(user_serving_placement=lambda *_: dict(active=True, profile=placement))
    spec = {"spec": {"runtimeClassName": "nvidia"}}
    lws = dict(
        kind="LeaderWorkerSet",
        metadata=dict(
            name=group_name(group["id"]),
            uid=group["lws_uid"],
            namespace=group["binding"]["namespace"],
        ),
        spec=dict(
            replicas=1, leaderWorkerTemplate=dict(size=2, leaderTemplate=spec, workerTemplate=spec)
        ),
    )
    driver = serving.KubernetesNvidiaServing(
        placement, boots, tmp_path, lambda: reads.append(1), lambda *_: lws
    )

    meter = dict(group_id=group["id"], sources=[], latest_report=None, context_hash="a" * 64)
    owner.serving_metering = lambda _: meter

    def register(_, values, key):
        source = dict(**values, group_id=group["id"], revision=1, disabled=False)
        meter["sources"].append(source)
        return source

    api.serving_meter_source = register

    def admit(*args, before_effect, on_group_prepared, **kwargs):
        before_effect()
        on_group_prepared(dict(group_id=group["id"], deployment_id=deployment))
        assert [source["kind"] for source in meter["sources"]] == ["usage", "release"]
        raise TimeoutError

    monkeypatch.setattr(serving, "admit", admit)
    args = (owner, api, deployment, str(uuid4()), 1, {}, {}, {}, {})
    with pytest.raises(ValueError, match="MeterPublishersRequired"):
        driver.request_admission(*args, network=None, policy_hashes={})
    assert not driver.attempted and not reads and driver.target is None
    with pytest.raises(TimeoutError):
        driver.request_admission(
            *args, network=None, policy_hashes={}, meter_publishers=publisher_input(deployment)
        )
    with pytest.raises(ValueError):
        driver.request_admission(*args, network=None, policy_hashes={})
    assert reads == [1, 1]
    for pod in pods:
        pod["spec"].update(
            runtimeClassName="nvidia",
            containers=[dict(resources={"limits": {"nvidia.com/gpu": "1"}})],
        )
        pod["status"].update(conditions=[dict(type="Ready", status="True")], phase="Running")
    assessment = dict(group_id=group["id"], attempt_id=group["attempt_id"], provenance=[])
    owner.serving_observation_assessment = lambda _: assessment
    waiting = driver.progress_prepared(owner, lambda _: pods, max_rounds=1)
    assert waiting["phase"] == "awaiting-metering" and waiting["members_ready"]
    assert waiting["reason"] == "RankObservationsMissing" and waiting["observation_pending"]
    body = dict(
        group_id=group["id"],
        source_id=meter["sources"][0]["id"],
        source_revision=1,
        context_hash=meter["context_hash"],
        ranks=[],
    )
    for rank, pod in enumerate(pods):
        uid = pod["metadata"]["uid"]
        container = str(rank) * 64
        pod["status"]["containerStatuses"] = [
            dict(
                name="engine",
                ready=True,
                restartCount=0,
                state={"running": {}},
                containerID="containerd://" + container,
            )
        ]
        assessment["provenance"].append(
            dict(rank=rank, pod_uid=uid, container_id=container, current_state="RecentReceipt")
        )
        body["ranks"].append(
            dict(
                rank=rank,
                pod_uid=uid,
                container_id="containerd://" + container,
                node_uid=group["binding"]["ranks"][rank]["node_uid"],
                ended_at=None,
            )
        )
    assert (
        driver.progress_prepared(owner, lambda _: pods, max_rounds=1)["reason"]
        == "UsageReportMissing"
    )
    meter["latest_report"] = dict(body=body, body_hash=serving.digest(body))
    observation = driver.progress_prepared(owner, lambda _: pods, max_rounds=1)
    assert observation["lws_uid"] == group["lws_uid"] and observation["phase"] == "members-ready"
    assert (
        not observation["physical_or_accounting_authority"]
        and not observation["observation_pending"]
    )
    engine = pods[0]["status"]["containerStatuses"][0]
    for change in ({"containerID": "containerd://" + "c" * 64}, {"restartCount": 1}):
        original = engine.copy()
        engine.update(change)
        assert (
            driver.progress_prepared(owner, lambda _: pods, max_rounds=1)["reason"]
            == "RunningContainerChanged"
        )
        engine.update(original)
    assessment["provenance"][0]["container_id"] = "f" * 64
    assert (
        driver.progress_prepared(owner, lambda _: pods, max_rounds=1)["reason"]
        == "RankAllocationChanged"
    )
    pods[0]["metadata"]["uid"] = str(uuid4())
    with pytest.raises(ValueError):
        driver.progress_prepared(owner, lambda _: pods, max_rounds=1)
    driver.stop_group_once(owner, 4, "stop")
    with pytest.raises(ValueError):
        driver.stop_group_once(owner, 4, "stop")
    assert len(stopped) == 1


def test_stale_placement_rejected_before_reservation(tmp_path, monkeypatch):
    runtime = dict(handler="nvidia", object=dict(name="nvidia", uid=str(uuid4())))
    placement = dict(runtime=dict(runtime_class=runtime))
    driver = serving.KubernetesNvidiaServing(placement, {}, tmp_path, lambda: None, None)
    api = SimpleNamespace(user_serving_placement=lambda *_: dict(active=True, profile={}))
    monkeypatch.setattr(serving, "admit", lambda *_a, **_kw: pytest.fail("unexpected reservation"))
    with pytest.raises(ValueError):
        driver.request_admission(
            None,
            api,
            "dep",
            "profile",
            1,
            {},
            {},
            {},
            {},
            network=None,
            policy_hashes={},
            meter_publishers=publisher_input("dep"),
        )


def test_rejected_release_publisher_preserves_stop_target_before_start(tmp_path, monkeypatch):
    runtime = dict(handler="nvidia", object=dict(name="nvidia"))
    placement = dict(runtime=dict(runtime_class=runtime))
    deployment, group = str(uuid4()), str(uuid4())
    driver = serving.KubernetesNvidiaServing(placement, {}, tmp_path, lambda: None, None)
    meter = dict(group_id=group, sources=[])
    owner = SimpleNamespace(serving_metering=lambda _: meter)

    def register(_, values, key):
        if values["kind"] == "release":
            raise PermissionError("release publisher rejected")
        source = dict(**values, group_id=group, disabled=False)
        meter["sources"].append(source)
        return source

    api = SimpleNamespace(
        user_serving_placement=lambda *_: dict(active=True, profile=placement),
        serving_meter_source=register,
    )
    target = dict(deployment_id=deployment, group_id=group)

    def prepare(*args, on_group_prepared, **kwargs):
        on_group_prepared(target)
        pytest.fail("LWS start reached after a rejected publisher")

    monkeypatch.setattr(serving, "admit", prepare)
    with pytest.raises(PermissionError):
        driver.request_admission(
            owner,
            api,
            deployment,
            str(uuid4()),
            1,
            {},
            {},
            {},
            {},
            network=None,
            policy_hashes={},
            meter_publishers=publisher_input(deployment),
        )
    assert driver.target == target and driver.attempted
    assert [source["kind"] for source in meter["sources"]] == ["usage"]


def test_stop_observation_follows_same_group_ledger(tmp_path):
    runtime = dict(handler="nvidia", object=dict(name="nvidia", uid=str(uuid4())))
    driver = serving.KubernetesNvidiaServing(
        dict(runtime=dict(runtime_class=runtime)), {}, tmp_path, lambda: None, None
    )
    group = dict(id=str(uuid4()), deployment_id=str(uuid4()), lws_uid=str(uuid4()), state="Unknown")
    driver.target = dict(deployment_id=group["deployment_id"], group_id=group["id"])
    driver.stop_attempted = True
    meter = dict(group_id=group["id"], latest_report=None, release_verified=False)
    owner = SimpleNamespace(serving_group=lambda _: group.copy(), serving_metering=lambda _: meter)
    result = driver.observe_stop_once(owner)
    assert not result["settlement_verified"] and "finalized_microcredits" not in result
    group["state"] = "Settled"
    assert not driver.observe_stop_once(owner)["settlement_verified"]
    body = dict(group_id=group["id"], context_hash="a" * 64)
    meter.update(
        latest_report=dict(body=body, body_hash=serving.digest(body)),
        context_hash=body["context_hash"],
        release_verified=True,
        hold=dict(state="Released", finalized_microcredits="7"),
    )
    result = driver.observe_stop_once(owner)
    assert result["settlement_verified"] and result["finalized_microcredits"] == "7"
    meter["group_id"] = str(uuid4())
    with pytest.raises(ValueError):
        driver.observe_stop_once(owner)


def test_publisher_registration_resumes_after_response_loss_without_replacing_a_source():
    runtime = dict(handler="nvidia", object=dict(name="nvidia"))
    driver = serving.KubernetesNvidiaServing(
        dict(runtime=dict(runtime_class=runtime)), {}, None, None, None
    )
    group = dict(id=str(uuid4()), deployment_id=str(uuid4()))
    publishers = dict(
        deployment_id=group["deployment_id"],
        usage=dict(owner_id=str(uuid4()), public_key="1" * 64),
        release=dict(owner_id=str(uuid4()), public_key="2" * 64),
    )
    driver.configure_meter_publishers(group["deployment_id"], publishers)
    meter = dict(group_id=group["id"], sources=[])
    keys = []

    def register(deployment, values, key):
        assert deployment == group["deployment_id"] and key not in keys
        keys.append(key)
        source = dict(**values, group_id=group["id"], disabled=False)
        meter["sources"].append(source)
        if len(keys) == 1:
            raise TimeoutError
        return source

    driver.observer_operator = SimpleNamespace(serving_meter_source=register)
    with pytest.raises(TimeoutError):
        driver.register_meter_publishers(group, meter)
    driver.register_meter_publishers(group, meter)
    driver.register_meter_publishers(group, meter)
    assert len(keys) == 2
    meter["sources"][0]["public_key"] = "3" * 64
    with pytest.raises(ValueError):
        driver.register_meter_publishers(group, meter)
    for field in ("public_key", "owner_id"):
        with pytest.raises(ValueError):
            driver.configure_meter_publishers(
                group["deployment_id"],
                publishers
                | {"release": publishers["release"] | {field: publishers["usage"][field]}},
            )
