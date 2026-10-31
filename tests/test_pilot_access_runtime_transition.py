"""Synthetic CAS/reader-parent history; never GPU or live upgrade acceptance."""

import base64
import copy
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest
from gpu_platform.entrypoints.deployment_config import SCHEMA_VERSION
from gpu_platform_evidence import digest
from test_pilot_access_supply import Native, args, private
from test_pilot_access_supply import case as case
from test_pilot_serving_access_inputs import prepared as prepared
from test_pilot_serving_access_inputs import serving_inputs as serving_inputs
from test_update_release_pilot_runtime import release_manifest

from scripts import pilot_access_runtime_transition as transition
from scripts import rotate_pilot_access_supply as rotation
from scripts import run_pilot_access_supply as supply


class TransitionNative(Native):
    def __init__(self, c, prior):
        super().__init__(c)
        self.source = copy.deepcopy(prior.source)
        self.deployments = copy.deepcopy(prior.deployments)
        self.created = copy.deepcopy(prior.created)
        self.access_secrets = {self.created["metadata"]["name"]: self.created}
        self.transition_writes = []
        self.requests = 0
        self.dryruns = 0
        self.fail_index = None
        self.fail_after = False
        self.after_effect = None

    def __call__(self, argv, *, input=None, **kwargs):
        if "auth" in argv:
            return super().__call__(argv, input=input, **kwargs)
        if "--raw" in argv and "/secrets/" in argv[-1]:
            name = argv[-1].rsplit("/", 1)[-1]
            if name != supply.runtime.SECRET:
                return SimpleNamespace(
                    returncode=0, stdout=json.dumps(self.access_secrets[name]).encode(), stderr=b""
                )
        if "get" in argv and "secret" in argv:
            value = self.access_secrets.get(argv[argv.index("secret") + 1])
            return SimpleNamespace(
                returncode=0, stdout=json.dumps(value).encode() if value else b"", stderr=b""
            )
        if "create" in argv:
            name = json.loads(input)["metadata"]["name"]
            previous = self.created
            self.created = None
            result = super().__call__(argv, input=input, **kwargs)
            if "--dry-run=server" not in argv:
                self.access_secrets[name] = self.created
            else:
                self.created = previous
            return result
        if "replace" not in argv:
            return super().__call__(argv, input=input, **kwargs)
        value = json.loads(input)
        kind, name = value["kind"], value["metadata"]["name"]
        current = self.source if kind == "Secret" else self.deployments[name]
        assert all(
            value["metadata"][k] == current["metadata"][k] for k in ("uid", "resourceVersion")
        )
        if "--dry-run=server" in argv:
            self.dryruns += 1
        else:
            index = len(self.transition_writes)
            self.requests += 1
            if self.fail_index == index and not self.fail_after:
                raise subprocess.TimeoutExpired(argv, 20)
            value["metadata"]["resourceVersion"] = str(
                int(current["metadata"]["resourceVersion"]) + 1
            )
            if kind == "Secret":
                self.source = copy.deepcopy(value)
            else:
                self.deployments[name] = copy.deepcopy(value)
            self.transition_writes.append(name)
            if self.after_effect:
                self.after_effect(self)
            if self.fail_index == index and self.fail_after:
                raise subprocess.TimeoutExpired(argv, 20)
        return SimpleNamespace(
            returncode=0,
            stdout=(("secret/" if kind == "Secret" else "deployment.apps/") + name + "\n").encode(),
            stderr=b"",
        )


def operation(c, action="apply"):
    return SimpleNamespace(
        action=action,
        plan=c.operation / "plan.private.json",
        expected_sha256=c.transition["plan_sha256"],
        kubeconfig=c.kube,
    )


def fake_ready(native):
    def ready(base, ns, name, uid, image, image_id, release, manifest_sha, node, **kwargs):
        if not native.ready:
            return None
        spec = native.deployments[name]["spec"]
        assert kwargs["expected_spec_sha256"] == digest(spec)
        assert {row[2] for row in supply.runtime._image_rows(spec)} == {image}
        return dict(
            deployment_uid=uid,
            replicaset_uid=str(uuid4()),
            pod_uid=str(uuid4()),
            container_count=len(spec["template"]["spec"]["containers"]),
            init_container_count=len(spec["template"]["spec"]["initContainers"]),
            restart_count=0,
            image_id=image_id,
        )

    return ready


@pytest.mark.parametrize(
    "schema_version", [*range(SCHEMA_VERSION - 5, SCHEMA_VERSION), SCHEMA_VERSION + 1]
)
def test_build_rejects_noncurrent_schema_before_release_or_runtime_IO(
    case, monkeypatch, schema_version
):
    c = case
    before = copy.deepcopy((c.plan, c.source))
    source, old = copy.deepcopy(c.source), copy.deepcopy(c.plan)
    config = json.loads(base64.b64decode(source["data"]["config.json"]))
    config["schema_version"] = schema_version
    source["data"]["config.json"] = base64.b64encode(json.dumps(config).encode()).decode()
    old["source_data_sha256"] = digest(source["data"])

    def unexpected(*args, **kwargs):
        pytest.fail("noncurrent schema must be rejected before release or runtime IO")

    monkeypatch.setattr(transition.runtime, "_manifest", unexpected)
    with pytest.raises(ValueError, match="^RuntimeTransitionSourceChanged$"):
        transition.build(old, {}, {}, source, [], b"not-consumed", "unused", "unused", "unused")
    assert (c.plan, c.source) == before


@pytest.fixture
def linked(case, tmp_path, monkeypatch):
    initial = Native(case)
    supply.run(args(case), runner=initial)
    native = TransitionNative(case, initial)
    parent_before = {p.name: p.read_bytes() for p in case.directory.iterdir() if p.is_file()}
    manifest = private(tmp_path / "next-release.json", release_manifest("b"))
    options = SimpleNamespace(
        action="prepare-live",
        previous_plan=case.directory / "plan.private.json",
        previous_sha256=case.plan["plan_sha256"],
        directory=tmp_path / "runtime-transition",
        release_manifest=manifest,
        image="runtime:new",
        image_id="sha256:" + "b" * 64,
        release="v0.829",
        kubeconfig=case.kube,
    )
    result = transition.run(options, runner=native)
    value = supply.load(options.directory / "plan.private.json")
    case.operation, case.transition, case.native, case.options = (
        options.directory,
        value,
        native,
        options,
    )
    case.parent_before = parent_before

    monkeypatch.setattr(supply.runtime, "_ready_evidence", fake_ready(native))
    assert result["plan_sha256"] == value["plan_sha256"] and not native.transition_writes
    return case


def test_parent_and_reader_secret_survive_five_CAS_and_readonly_replay(linked):
    c = linked
    old_secret = copy.deepcopy(c.native.created)
    assert "secret" not in c.transition and "data" not in c.transition
    assert transition.run(operation(c, "dry-run"), runner=c.native)["CAS_replaces"] == 0
    assert c.native.dryruns == 5 and not c.native.transition_writes
    result = transition.run(operation(c), runner=c.native)
    assert result["runtime_ready"] and result["CAS_replaces"] == 5
    assert len(c.native.transition_writes) == 5 and c.native.created == old_secret
    replay = transition.run(operation(c), runner=c.native)
    assert (
        replay["runtime_ready"]
        and replay["CAS_replaces"] == 0
        and not replay["cluster_mutation_performed"]
    )
    value, secret, pin = rotation.previous(
        c.operation / "plan.private.json", c.transition["plan_sha256"]
    )
    assert pin["secret_uid"] == old_secret["metadata"]["uid"]
    assert value["secret"] == c.plan["secret"] and secret["data"] == old_secret["data"]
    assert value["source_data_sha256"] == digest(c.native.source["data"])
    assert all((c.directory / name).read_bytes() == raw for name, raw in c.parent_before.items())


@pytest.mark.parametrize("index", range(5))
@pytest.mark.parametrize("after", [False, True])
def test_lost_CAS_response_reuses_original_intent_and_never_rebases(linked, index, after):
    c = linked
    c.native.fail_index = index
    c.native.fail_after = after
    with pytest.raises(ValueError, match="PilotReplaceOutcomeUnknown"):
        transition.run(operation(c), runner=c.native)
    with pytest.raises(ValueError):
        rotation.previous(c.operation / "plan.private.json", c.transition["plan_sha256"])
    c.native.fail_index = None
    result = transition.run(operation(c), runner=c.native)
    assert result["runtime_ready"] and len(c.native.transition_writes) == 5
    assert len(set(c.native.transition_writes)) == 5


def test_before_effect_loss_cannot_rebase_even_status_only_RV_change(linked):
    c = linked
    c.native.fail_index = 0
    with pytest.raises(ValueError):
        transition.run(operation(c), runner=c.native)
    c.native.fail_index = None
    c.native.source["metadata"]["resourceVersion"] = "999"
    with pytest.raises(ValueError, match="RuntimeTransitionCASVersionChanged"):
        transition.run(operation(c), runner=c.native)
    assert not c.native.transition_writes


def test_not_ready_does_not_become_parent_and_verify_never_writes_cluster(linked):
    c = linked
    c.native.ready = False
    result = transition.run(operation(c), runner=c.native)
    assert not result["accepted"] and len(c.native.transition_writes) == 5
    with pytest.raises(ValueError, match="Incomplete"):
        rotation.previous(c.operation / "plan.private.json", c.transition["plan_sha256"])
    c.native.ready = True
    assert transition.run(operation(c, "verify"), runner=c.native)["runtime_ready"]
    assert len(c.native.transition_writes) == 5


def test_completed_runtime_transition_is_parent_of_next_reader_generation(linked, tmp_path):
    c = linked
    transition.run(operation(c), runner=c.native)
    spec = supply.load(c.path)
    reader = supply.load(spec["reader_provider"])
    private(Path(reader["token_file"]), b"TEST-next-runtime-reader-token")
    private(Path(spec["reader_provider"]), reader | dict(epoch=str(uuid4())))
    options = SimpleNamespace(
        action="prepare-live",
        previous_plan=c.operation / "plan.private.json",
        previous_sha256=c.transition["plan_sha256"],
        access_inputs=c.path,
        kubeconfig=c.kube,
        directory=tmp_path / "next-reader",
    )
    result = rotation.run(options, runner=c.native)
    plan = supply.load(options.directory / "plan.private.json")
    assert result["plan_sha256"] == plan["plan_sha256"]
    assert plan["target"]["runtime_image_id"] == c.options.image_id
    assert plan["source_data_sha256"] == digest(c.native.source["data"])
    assert c.native.created["data"] == c.plan["secret"]["data"]

    run = SimpleNamespace(
        action="apply",
        plan=options.directory / "plan.private.json",
        expected_sha256=plan["plan_sha256"],
        access_inputs=c.path,
        kubeconfig=c.kube,
    )
    assert rotation.run(run, runner=c.native)["API_state"] == "desired"
    run.action = "verify"
    assert rotation.run(run, runner=c.native)["runtime_ready"]
    assert digest(c.native.source["data"]) == c.transition["source_data_sha256"]
    assert len(c.native.transition_writes) == 6 and c.native.creates == 1


@pytest.mark.parametrize("fault", ["UID", "spec", "reader", "source", "permission"])
def test_current_drift_is_rejected_before_any_CAS(linked, fault):
    c = linked
    if fault == "UID":
        c.native.deployments[supply.API]["metadata"]["uid"] = str(uuid4())
    elif fault == "spec":
        c.native.deployments[supply.API]["spec"]["replicas"] = 2
    elif fault == "reader":
        c.native.created["metadata"]["uid"] = str(uuid4())
    elif fault == "source":
        c.native.source["data"]["cursor.secret"] = base64.b64encode(b"TEST-drift").decode()
    else:
        c.native.allowed = False
    with pytest.raises(ValueError):
        transition.run(operation(c), runner=c.native)
    assert not c.native.transition_writes


def test_partial_transition_revocation_then_resume_preserves_all_inputs(linked):
    c = linked

    def revoke(n):
        n.allowed = False

    c.native.after_effect = revoke
    with pytest.raises(ValueError, match="AccessDenied"):
        transition.run(operation(c), runner=c.native)
    assert len(c.native.transition_writes) == 1
    c.native.allowed = True
    c.native.after_effect = None
    assert transition.run(operation(c), runner=c.native)["runtime_ready"]
    assert len(c.native.transition_writes) == 5


def test_concurrent_same_parent_has_one_five_effect_transition(linked):
    c = linked

    def run(_):
        try:
            return transition.run(operation(c), runner=c.native)
        except (ValueError, BlockingIOError):
            return None

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(run, range(4)))
    assert any(r and r["runtime_ready"] for r in results)
    assert len(c.native.transition_writes) == 5


def test_durable_intent_failure_is_before_external_effect(linked, monkeypatch):
    c = linked

    def fail(*args, **kwargs):
        raise OSError("TEST fsync failed")

    monkeypatch.setattr(transition, "_intent", fail)
    with pytest.raises(OSError):
        transition.run(operation(c), runner=c.native)
    assert not c.native.transition_writes


@pytest.mark.parametrize(
    "fault",
    [
        "receipt-body",
        "receipt-flag",
        "receipt-missing",
        "lock-missing",
        "incomplete-parent",
        "forged-view",
    ],
)
def test_completed_parent_never_accepts_tamper_or_missing_custody(linked, fault):
    c = linked
    transition.run(operation(c), runner=c.native)
    path = c.operation / "runtime-ready.private.json"
    if fault == "receipt-body":
        value = supply.load(path)
        value["image_id"] = "sha256:" + "c" * 64
        private(path, value)
    elif fault == "receipt-flag":
        value = supply.load(path)
        value["physical_GPU_or_accounting_authority"] = 0
        private(path, value)
    elif fault == "receipt-missing":
        path.rename(c.operation / "receipt-preserved")
    elif fault == "lock-missing":
        (c.operation / "install.lock").rename(c.operation / "lock-preserved")
    elif fault == "incomplete-parent":
        (c.directory / "install-history.sqlite").rename(c.directory / "history-preserved.sqlite")
    else:
        value = supply.load(c.operation / "plan.private.json")
        value["deployments"][supply.API]["desired"]["replicas"] = 2
        value["plan_sha256"] = digest({k: v for k, v in value.items() if k != "plan_sha256"})
        private(c.operation / "plan.private.json", value)
        c.transition = value
    with pytest.raises((ValueError, OSError)):
        rotation.previous(c.operation / "plan.private.json", c.transition["plan_sha256"])
    assert len(c.native.transition_writes) == 5
    if fault == "lock-missing":
        assert not (c.operation / "install.lock").exists()


def test_foreign_desired_state_is_not_adopted_without_own_CAS_history(linked):
    c = linked
    request, _ = supply.runtime.prepare_secret(
        c.native.source,
        c.transition["manifest_raw"].encode(),
        namespace=c.target["namespace"],
        secret_uid=c.target["secret_uid"],
        expected_current_release_sha256=c.transition["original_release_sha256"],
    )
    c.native.source = request
    with pytest.raises(ValueError, match="ForeignDesired"):
        transition.run(operation(c), runner=c.native)
    assert not c.native.transition_writes


def test_crash_after_effect_restarts_original_history_without_duplicate_CAS(linked, tmp_path):
    c = linked
    state = private(
        tmp_path / "child-state.json",
        dict(
            source=c.native.source,
            deployments=c.native.deployments,
            created=c.native.created,
            target=c.target,
        ),
    )
    program = """import json,os,sys
from pathlib import Path
from types import SimpleNamespace
from test_pilot_access_runtime_transition import TransitionNative,fake_ready,private
from scripts import pilot_access_runtime_transition as m
from scripts import run_pilot_access_supply as s
v=s.load(sys.argv[1]);c=SimpleNamespace(source=v['source'],deployments=list(v['deployments'].values()),target=v['target'])
n=TransitionNative(c,SimpleNamespace(**v));s.runtime._ready_evidence=fake_ready(n)
if sys.argv[4]=='interrupt':
 def stop(n):
  private(Path(sys.argv[1]),dict(source=n.source,deployments=n.deployments,created=n.created,target=c.target));os._exit(73)
 n.after_effect=stop
r=m.run(SimpleNamespace(action='apply',plan=Path(sys.argv[2]),expected_sha256=sys.argv[3],kubeconfig=Path(sys.argv[5])),runner=n)
print(json.dumps(dict(result=r,writes=len(n.transition_writes))))
"""
    argv = [
        sys.executable,
        "-B",
        "-c",
        program,
        str(state),
        str(c.operation / "plan.private.json"),
        c.transition["plan_sha256"],
        "interrupt",
        str(c.kube),
    ]
    first = subprocess.run(argv, capture_output=True, text=True, timeout=45)
    assert first.returncode == 73, first.stderr
    argv[-2] = "resume"
    second = subprocess.run(argv, capture_output=True, text=True, timeout=45)
    assert second.returncode == 0, second.stderr
    result = json.loads(second.stdout)
    assert result["writes"] == 4 and result["result"]["runtime_ready"]
    rotation.previous(c.operation / "plan.private.json", c.transition["plan_sha256"])


def test_ready_receipt_written_before_local_phase_failure_is_resumed(linked, monkeypatch):
    c = linked
    original = transition.Installer.record

    def fail(history, event):
        if event.get("phase") == "runtime-ready":
            raise OSError("TEST late history failure")
        return original(history, event)

    monkeypatch.setattr(transition.Installer, "record", fail)
    with pytest.raises(OSError):
        transition.run(operation(c), runner=c.native)
    assert (c.operation / "runtime-ready.private.json").exists()
    monkeypatch.setattr(transition.Installer, "record", original)
    result = transition.run(operation(c, "verify"), runner=c.native)
    assert result["runtime_ready"] and result["CAS_replaces"] == 0
    assert len(c.native.transition_writes) == 5
