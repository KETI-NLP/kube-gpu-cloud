"""Native restart fault fixtures; never operating DB or physical authority."""

import copy
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest

from scripts import verify_pilot_database_restart as probe


@pytest.mark.parametrize("fault", [None, "restart", "UID", "image", "gap", "clock", "process"])
def test_recovery_requires_full_new_window_and_unchanged_current_samples(monkeypatch, fault):
    clock = [0.0]
    calls = [0]
    records = []

    def read():
        calls[0] += 1
        return dict(
            pod="new" if fault == "UID" and calls[0] > 2 else "original",
            restarts=3 if fault == "restart" and calls[0] > 2 else 2,
            image="changed" if fault == "image" and calls[0] > 2 else "image",
        )

    def pause(seconds):
        clock[0] += 31 if fault == "gap" else -1 if fault == "clock" else seconds

    if fault == "process":
        monkeypatch.setattr(probe.os, "getpid", lambda: 1 if calls[0] < 2 else 2)
    if fault is None:
        value = probe.stable_recovery(read, records.append, clock=lambda: clock[0], pause=pause)
        assert value["observed_seconds"] >= 870 and value["samples"] >= 88
        assert not value["in_flight_or_GPU_acceptance"]
    else:
        with pytest.raises(ValueError):
            probe.stable_recovery(read, records.append, clock=lambda: clock[0], pause=pause)


@pytest.mark.parametrize("seconds", [0, 60, 869, True, 3601])
def test_short_or_invalid_recovery_window_never_reads(seconds):
    with pytest.raises(ValueError, match="WindowInvalid"):
        probe.stable_recovery(lambda: pytest.fail("must not read"), lambda _: None, seconds=seconds)


def test_record_delay_cannot_substitute_for_last_verified_sample():
    clock = [0.0]
    delayed = [False]

    def record(row):
        if row["elapsed"] >= 860 and not delayed[0]:
            clock[0] += 15
            delayed[0] = True

    def pause(seconds):
        clock[0] += seconds

    result = probe.stable_recovery(
        lambda: {"restart_count": 2}, record, clock=lambda: clock[0], pause=pause
    )
    assert result["observed_seconds"] >= 870 and delayed[0]


@pytest.fixture
def admitted():
    template = dict(
        nodeName="workstation1",
        containers=[dict(name="postgres", image="postgres:pinned")],
        volumes=[dict(name="data", persistentVolumeClaim=dict(claimName="data"))],
    )
    spec = copy.deepcopy(template)
    spec.update(
        enableServiceLinks=True,
        hostname="postgres-0",
        subdomain="postgres",
        preemptionPolicy="PreemptLowerPriority",
        priority=0,
        serviceAccount="default",
        serviceAccountName="default",
        tolerations=[
            dict(
                effect="NoExecute",
                key="node.kubernetes.io/not-ready",
                operator="Exists",
                tolerationSeconds=300,
            ),
            dict(
                effect="NoExecute",
                key="node.kubernetes.io/unreachable",
                operator="Exists",
                tolerationSeconds=300,
            ),
        ],
    )
    name = "kube-api-access-abc12"
    spec["volumes"].append(
        dict(
            name=name,
            projected=dict(
                defaultMode=420,
                sources=[
                    dict(serviceAccountToken=dict(expirationSeconds=3607, path="token")),
                    dict(
                        configMap=dict(
                            items=[dict(key="ca.crt", path="ca.crt")], name="kube-root-ca.crt"
                        )
                    ),
                    dict(
                        downwardAPI=dict(
                            items=[
                                dict(
                                    fieldRef=dict(apiVersion="v1", fieldPath="metadata.namespace"),
                                    path="namespace",
                                )
                            ]
                        )
                    ),
                ],
            ),
        )
    )
    spec["containers"][0]["volumeMounts"] = [
        dict(name=name, mountPath="/var/run/secrets/kubernetes.io/serviceaccount", readOnly=True)
    ]
    return template, spec


def test_generated_SA_volume_name_is_not_a_cross_Pod_identity(admitted):
    template, spec = admitted
    assert probe.matches_template(spec, template)
    changed = json.loads(json.dumps(spec).replace("kube-api-access-abc12", "kube-api-access-def34"))
    assert probe.matches_template(changed, template)
    assert spec["volumes"][-1]["name"] == "kube-api-access-abc12"


@pytest.mark.parametrize(
    "fault",
    [
        "audience",
        "expiration",
        "CA",
        "downward",
        "mode",
        "mount",
        "extra_volume",
        "image",
        "privileged",
        "SA",
        "toleration",
        "missing_volume",
    ],
)
def test_generated_volume_equivalence_never_ignores_privilege_or_spec_drift(admitted, fault):
    template, spec = admitted
    projected = spec["volumes"][-1]["projected"]
    if fault == "audience":
        projected["sources"][0]["serviceAccountToken"]["audience"] = "other"
    elif fault == "expiration":
        projected["sources"][0]["serviceAccountToken"]["expirationSeconds"] = 7200
    elif fault == "CA":
        projected["sources"][1]["configMap"]["name"] = "other"
    elif fault == "downward":
        projected["sources"][2]["downwardAPI"]["items"][0]["fieldRef"]["fieldPath"] = "metadata.uid"
    elif fault == "mode":
        projected["defaultMode"] = 511
    elif fault == "mount":
        spec["containers"][0]["volumeMounts"][0]["readOnly"] = False
    elif fault == "extra_volume":
        spec["volumes"].append(dict(name="extra", hostPath=dict(path="/")))
    elif fault == "image":
        spec["containers"][0]["image"] = "other"
    elif fault == "privileged":
        spec["containers"][0]["securityContext"] = dict(privileged=True)
    elif fault == "SA":
        spec["serviceAccountName"] = "admin"
    elif fault == "toleration":
        spec["tolerations"][0]["tolerationSeconds"] = 3600
    else:
        spec["volumes"].pop()
    assert not probe.matches_template(spec, template)


@pytest.fixture
def case(monkeypatch, tmp_path):
    tmp_path.chmod(0o700)
    c = SimpleNamespace(
        time=datetime.now(UTC),
        effects=[],
        denied=False,
        lost=False,
        waiting=False,
        drift=False,
        backup_changed=False,
        backup_failed=False,
        guards=0,
    )
    c.sts = dict(metadata=dict(name="postgres", uid="sts"), spec=dict(replicas=1, template={}))
    c.pvc = dict(metadata=dict(uid="pvc"), spec=dict(volumeName="pv"), status=dict(phase="Bound"))
    c.original = dict(
        metadata=dict(
            name="postgres-0",
            uid="old",
            resourceVersion="17",
            ownerReferences=[dict(controller=True, kind="StatefulSet", name="postgres", uid="sts")],
        ),
        spec=dict(
            nodeName="workstation1",
            containers=[dict(name="postgres")],
            volumes=[dict(persistentVolumeClaim=dict(claimName="data"))],
            initContainers=[dict(name="init")],
        ),
        status=dict(
            phase="Running",
            containerStatuses=[
                dict(
                    name="postgres",
                    ready=True,
                    restartCount=0,
                    containerID="old-container",
                    imageID="image",
                    state=dict(running={}),
                )
            ],
            initContainerStatuses=[
                dict(
                    name="init",
                    restartCount=0,
                    imageID="init-image",
                    state=dict(terminated=dict(exitCode=0)),
                )
            ],
        ),
    )
    c.sts["spec"]["template"]["spec"] = copy.deepcopy(c.original["spec"])
    c.value = dict(plan_sha256="a" * 64, target=dict(namespace="pilot"))
    c.history = SimpleNamespace(events=[])

    def guard(_):
        c.guards += 1

    c.api = SimpleNamespace(base=["TEST-kubectl"], _run=None, guard=guard)

    def get(base, path, **kw):
        return copy.deepcopy(c.sts if "/statefulsets/" in path else c.pvc)

    def command(argv, **kw):
        if "get" in argv:
            if c.effects and c.waiting:
                return b""
            p = copy.deepcopy(c.original)
            if c.effects:
                p["metadata"]["uid"] = "new"
                p["status"]["containerStatuses"][0]["containerID"] = "new-container"
                if getattr(c, "rotate_generated", False):
                    p = json.loads(
                        json.dumps(p).replace("kube-api-access-abc12", "kube-api-access-def34")
                    )
            elif c.drift and c.guards >= 2:
                p["metadata"]["resourceVersion"] = "18"
            return json.dumps(p).encode()
        if "can-i" in argv:
            return b"no\n" if c.denied else b"yes\n"
        assert "delete" in argv
        intent = json.loads((tmp_path / "intent-postgres-pod-restart.json").read_bytes())
        assert json.loads(kw["body"]) == intent["body"]["options"]
        assert not any(
            k in intent["body"]["options"] for k in ("gracePeriodSeconds", "propagationPolicy")
        )
        c.effects.append(kw["body"])
        if c.lost:
            raise subprocess.TimeoutExpired(argv, 1)
        return b"{}"

    monkeypatch.setattr(probe, "object_get", get)
    monkeypatch.setattr(probe, "command", command)
    c.pins = probe.pins(c.api, c.value)
    c.directory = tmp_path
    c.backup_calls = 0

    def backup():
        c.backup_calls += 1
        if c.backup_failed:
            raise ValueError("TEST-restore-unverified")
        return ("b" if c.backup_changed and c.backup_calls > 1 else "a") * 64

    c.backup = backup
    return c


def run(c, **kwargs):
    def pause(_):
        c.time += timedelta(seconds=51)

    return probe.recover(
        c.api,
        c.history,
        c.value,
        c.pins,
        c.directory,
        c.time + timedelta(seconds=50),
        c.backup,
        clock=lambda: c.time,
        pause=pause,
        **kwargs,
    )


def test_one_original_UID_RV_delete_then_read_only_reconciliation(case):
    c = case
    result = run(c)
    assert result["after"]["pod_uid"] == "new" and result["same_StatefulSet_spec_PVC"]
    assert not result["DB_snapshot_or_service_recovery_verified"]
    assert json.loads(c.effects[0])["preconditions"] == dict(uid="old", resourceVersion="17")
    assert run(c, observe=True)["read_only_reconciliation"]
    with pytest.raises(ValueError, match="IntentExists"):
        run(c)
    assert len(c.effects) == 1


def test_original_intent_reconciles_new_generated_volume_without_redelete(case, admitted):
    c = case
    template, spec = admitted
    c.original["spec"] = spec
    c.original["status"]["initContainerStatuses"] = []
    c.sts["spec"]["template"]["spec"] = template
    c.pins = probe.pins(c.api, c.value)
    c.rotate_generated = True
    assert run(c)["after"]["pod_uid"] == "new"
    assert run(c, observe=True)["read_only_reconciliation"]
    assert len(c.effects) == 1


@pytest.mark.parametrize(
    "fault", ["denied", "lost", "waiting", "drift", "backup_failed", "backup_changed"]
)
def test_failure_never_forces_or_reissues_delete(case, fault):
    c = case
    setattr(c, fault, True)
    with pytest.raises((ValueError, subprocess.TimeoutExpired)):
        run(c)
    assert len(c.effects) == (1 if fault in {"lost", "waiting"} else 0)
    if (c.directory / "intent-postgres-pod-restart.json").exists():
        with pytest.raises(ValueError):
            run(c)
        assert len(c.effects) <= 1
        if fault in {"lost", "waiting"}:
            c.waiting = False
            assert run(c, observe=True)["after"]["pod_uid"] == "new"
            assert len(c.effects) == 1


@pytest.mark.parametrize(
    "fault",
    ["pvc_uid", "volume", "sts_uid", "sts_spec", "pod_spec", "owner", "image", "init_status"],
)
def test_storage_controller_or_partial_native_status_not_accepted(case, fault):
    c = case
    if fault == "pvc_uid":
        c.pvc["metadata"]["uid"] = "foreign"
    elif fault == "volume":
        c.pvc["spec"]["volumeName"] = "other"
    elif fault == "sts_uid":
        c.sts["metadata"]["uid"] = "other"
    elif fault == "sts_spec":
        c.sts["spec"]["replicas"] = 0
    elif fault == "pod_spec":
        c.original["spec"]["nodeName"] = "other"
    elif fault == "owner":
        c.original["metadata"]["ownerReferences"][0]["uid"] = "other"
    elif fault == "image":
        c.original["status"]["containerStatuses"][0]["imageID"] = "other"
    else:
        c.original["status"]["initContainerStatuses"] = []
    with pytest.raises(ValueError):
        run(c)
    assert c.effects == []


@pytest.mark.parametrize("fault", ["plan", "backup", "pins", "uid", "force"])
def test_changed_original_intent_rejected_without_mutation(case, fault):
    c = case
    run(c)
    path = c.directory / "intent-postgres-pod-restart.json"
    v = json.loads(path.read_bytes())
    if fault == "plan":
        v["operator_plan_sha256"] = "b" * 64
    elif fault == "backup":
        v["body"]["backup_sha256"] = "b" * 64
    elif fault == "pins":
        v["body"]["pins"]["pvc_uid"] = "foreign"
    elif fault == "uid":
        v["body"]["options"]["preconditions"]["uid"] = "foreign"
    else:
        v["body"]["options"]["gracePeriodSeconds"] = 0
    path.write_text(json.dumps(v))
    with pytest.raises(ValueError, match="IntentChanged"):
        run(c, observe=True)
    assert len(c.effects) == 1


def test_concurrent_callers_only_one_effect(case):
    def attempt(_):
        try:
            run(case)
            return True
        except ValueError:
            return False

    with ThreadPoolExecutor(max_workers=8) as pool:
        assert list(pool.map(attempt, range(8))).count(True) == 1
    assert len(case.effects) == 1


def test_durable_intent_failure_prevents_effect(case, monkeypatch):
    def failed(*args, **kwargs):
        raise OSError("TEST-full")

    monkeypatch.setattr(probe, "_intent", failed)
    with pytest.raises(OSError):
        run(case)
    assert case.effects == []


def test_revoked_current_authority_after_intent_never_deletes(case):
    c = case

    def guard(_):
        c.guards += 1
        if c.guards == 2:
            raise ValueError("TEST-revoked")

    c.api.guard = guard
    with pytest.raises(ValueError, match="revoked"):
        run(c)
    assert c.effects == [] and (c.directory / "intent-postgres-pod-restart.json").exists()
