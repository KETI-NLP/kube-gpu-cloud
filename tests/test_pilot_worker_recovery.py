"""Synthetic native faults and real child/DB restart; never actual GPU evidence."""

import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import UUID

import pytest
from conftest import query

from scripts import verify_pilot_worker_recovery as probe


def test_targets_are_the_existing_three_installed_worker_names():
    assert probe.WORKERS == {
        "gpu-platform-worker",
        "gpu-platform-user-serving-worker",
        "gpu-platform-serving-scope-worker",
    }


@pytest.fixture
def case(monkeypatch, tmp_path):
    tmp_path.chmod(0o700)
    c = SimpleNamespace(
        time=datetime.now(UTC),
        effects=[],
        denied=False,
        drift=False,
        lost=False,
        waiting=False,
        mismatch=False,
    )
    c.name = "gpu-platform-worker"
    c.before = dict(pod_uid="old", deployment_uid="dep", replicaset_uid="rs", image_id="image")
    c.after = c.before | dict(pod_uid="new")
    c.meta = dict(name="worker-abc", uid="old", resourceVersion="17")
    c.api = SimpleNamespace(base=["TEST-kubectl"], _run=None, guard=lambda _: None)
    c.history = SimpleNamespace(events=[])
    c.value = dict(
        plan_sha256="a" * 64,
        target=dict(namespace="pilot", runtime_image_id="image"),
        deployments={name: dict(uid="dep") for name in probe.WORKERS},
    )
    c.directory = tmp_path

    def ready(*_):
        if not c.effects:
            return c.before
        return None if c.waiting else c.after | (dict(replicaset_uid="other") if c.mismatch else {})

    def get(base, path, **kw):
        if path.endswith("/pods"):
            return dict(items=[dict(metadata=dict(c.meta))])
        return dict(metadata=c.meta | (dict(resourceVersion="18") if c.drift else {}))

    def command(argv, **kw):
        if "can-i" in argv:
            return b"no\n" if c.denied else b"yes\n"
        assert "delete" in argv
        intent = json.loads((tmp_path / "intent-worker-pod-restart.json").read_bytes())
        assert json.loads(kw["body"]) == intent["body"]["options"]
        c.effects.append(kw["body"])
        if c.lost:
            raise subprocess.TimeoutExpired(argv, 1)
        return b"{}"

    monkeypatch.setattr(probe, "ready", ready)
    monkeypatch.setattr(probe, "object_get", get)
    monkeypatch.setattr(probe, "command", command)
    return c


def run(c, **kwargs):
    def pause(_):
        c.time += timedelta(seconds=51)

    return probe.recover(
        c.api,
        c.history,
        c.value,
        c.name,
        c.directory,
        c.time + timedelta(seconds=50),
        clock=lambda: c.time,
        pause=pause,
        **kwargs,
    )


@pytest.mark.parametrize("name", sorted(probe.WORKERS))
def test_worker_exact_UID_RV_and_read_only_reconciliation(case, name):
    c = case
    c.name = name
    result = run(c)
    assert result["after"] == c.after and not result["in_flight_acceptance"]
    assert json.loads(c.effects[0])["preconditions"] == dict(uid="old", resourceVersion="17")
    assert run(c, observe=True)["read_only_reconciliation"]
    with pytest.raises(ValueError, match="IntentExists"):
        run(c)
    assert len(c.effects) == 1


@pytest.mark.parametrize("name", ["gpu-platform-api", "postgres-0", "foreign"])
def test_API_DB_or_foreign_targets_rejected_before_guard(case, name):
    case.name = name
    with pytest.raises(ValueError, match="TargetInvalid"):
        run(case)
    assert not case.effects


@pytest.mark.parametrize("fault", ["denied", "drift", "lost", "waiting", "mismatch", "guard"])
def test_failure_never_redeletes_or_claims_success(case, fault):
    c = case
    if fault == "guard":

        def failed(_):
            raise ValueError("TEST-revoked")

        c.api.guard = failed
    else:
        setattr(c, fault, True)
    with pytest.raises((ValueError, subprocess.TimeoutExpired)):
        run(c)
    assert len(c.effects) == (1 if fault in {"lost", "waiting", "mismatch"} else 0)
    if (c.directory / "intent-worker-pod-restart.json").exists():
        with pytest.raises(ValueError, match="IntentExists"):
            run(c)
        if fault in {"lost", "waiting"}:
            c.waiting = False
            assert run(c, observe=True)["after"] == c.after
            assert len(c.effects) == 1


def test_concurrent_callers_have_one_delete(case):
    def attempt(_):
        try:
            run(case)
            return True
        except ValueError:
            return False

    with ThreadPoolExecutor(max_workers=8) as pool:
        assert list(pool.map(attempt, range(8))).count(True) == 1
    assert len(case.effects) == 1


@pytest.mark.parametrize("fault", ["plan", "worker", "uid", "image", "options"])
def test_tampered_original_intent_not_adopted(case, fault):
    c = case
    run(c)
    path = c.directory / "intent-worker-pod-restart.json"
    intent = json.loads(path.read_bytes())
    if fault == "plan":
        intent["operator_plan_sha256"] = "b" * 64
    elif fault == "worker":
        intent["body"]["worker"] = "gpu-platform-scope"
    elif fault in {"uid", "image"}:
        intent["body"]["before"][{"uid": "deployment_uid", "image": "image_id"}[fault]] = "other"
    else:
        intent["body"]["options"]["gracePeriodSeconds"] = 0
    path.write_text(json.dumps(intent))
    with pytest.raises(ValueError, match="IntentChanged"):
        run(c, observe=True)
    assert len(c.effects) == 1


def test_intent_sync_failure_has_no_effect(case, monkeypatch):
    def failed(*args, **kwargs):
        raise OSError("TEST-disk-full")

    monkeypatch.setattr(probe, "_intent", failed)
    with pytest.raises(OSError):
        run(case)
    assert not case.effects


def test_same_original_pod_after_unsent_intent_only_expires_observation(case):
    case.drift = True
    with pytest.raises(ValueError, match="PodChanged"):
        run(case)
    with pytest.raises(ValueError, match="ObservationExpiredNotTerminal"):
        run(case, observe=True)
    assert case.effects == []


def test_real_child_crash_after_delete_reconciles_without_second_effect(tmp_path):
    tmp_path.chmod(0o700)
    program = """import json,os,sys
from datetime import UTC,datetime,timedelta
from pathlib import Path
from types import SimpleNamespace
from scripts import verify_pilot_worker_recovery as p
v=json.load(sys.stdin);root=Path(v['root']);effect=root/'TEST-effect'
before=dict(pod_uid='old',deployment_uid='dep',replicaset_uid='rs',image_id='image')
p.ready=lambda *_:before|dict(pod_uid='new'if effect.exists()else'old')
meta=dict(uid='old',resourceVersion='17',name='worker-abc')
p.object_get=lambda base,path,**kw:dict(items=[dict(metadata=meta)])if path.endswith('/pods')else dict(metadata=meta)
def command(argv,**kw):
    if 'can-i'in argv:return b'yes\\n'
    with effect.open('xb')as f:f.write(kw['body']);f.flush();os.fsync(f.fileno())
    os._exit(73)
p.command=command
api=SimpleNamespace(base=['TEST'],_run=None,guard=lambda _:None)
value=dict(plan_sha256='a'*64,target=dict(namespace='pilot',runtime_image_id='image'),deployments={'gpu-platform-worker':dict(uid='dep')})
r=p.recover(api,SimpleNamespace(events=[]),value,'gpu-platform-worker',root,datetime.now(UTC)+timedelta(seconds=10),observe=v['observe'])
print(json.dumps(r))
"""

    def child(observe):
        return subprocess.run(
            [sys.executable, "-B", "-c", program],
            input=json.dumps(dict(root=str(tmp_path), observe=observe)).encode(),
            capture_output=True,
            timeout=15,
        )

    assert child(False).returncode == 73
    original = (tmp_path / "TEST-effect").read_bytes()
    result = child(True)
    assert result.returncode == 0
    assert json.loads(result.stdout)["read_only_reconciliation"]
    assert (tmp_path / "TEST-effect").read_bytes() == original
    assert child(False).returncode != 0


def test_real_worker_child_exit_after_durable_effect_recovers_without_duplicate(
    h, submit, tmp_path
):
    item = submit().json()
    marker = tmp_path / "effect-committed"
    program = """import json,os,sys
from pathlib import Path
from gpu_platform.adapters.postgres.database import Database
from gpu_platform.adapters.fake_runtime import DurableFakeRuntime
from gpu_platform.application.worker import Worker
v=json.load(sys.stdin);db=Database(v['dsn'])
def crash():
    with Path(v['marker']).open('xb')as f:f.write(b'committed');f.flush();os.fsync(f.fileno())
    os._exit(73)
try:
    assert Worker(db.uow,DurableFakeRuntime(v['dsn']),lease_seconds=1).once(after_effect=crash if v['crash']else None)
finally:db.close()
"""

    def child(crash):
        return subprocess.run(
            [sys.executable, "-B", "-c", program],
            input=json.dumps(dict(dsn=h.dsn, marker=str(marker), crash=crash)).encode(),
            capture_output=True,
            timeout=20,
        )

    first = child(True)
    assert first.returncode == 73 and marker.read_bytes() == b"committed"
    assert h.service.operation(h.token, UUID(item["operation_id"]))["state"] == "Accepted"
    assert query(h, "SELECT effect_count FROM fake_runtime.executions")[0]["effect_count"] == 1
    # A real lease expiry reclaims only command delivery, never Unknown holds.
    import time

    deadline = time.monotonic() + 4
    while query(h, "SELECT lease_until>clock_timestamp() AS active FROM control.outbox")[0][
        "active"
    ]:
        assert time.monotonic() < deadline
        time.sleep(0.05)
    assert child(False).returncode == 0
    assert h.service.operation(h.token, UUID(item["operation_id"]))["state"] == "Succeeded"
    assert query(h, "SELECT state,lease_epoch FROM control.outbox")[0] == dict(
        state="Done", lease_epoch=2
    )
    assert query(h, "SELECT effect_count FROM fake_runtime.executions")[0]["effect_count"] == 1
