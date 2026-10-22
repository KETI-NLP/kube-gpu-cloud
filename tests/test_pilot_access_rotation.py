"""Generation-supply simulation, never native reader/physical authority evidence."""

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
from test_pilot_access_supply import Native, args
from test_pilot_access_supply import case as case
from test_pilot_access_supply import private as write_private
from test_pilot_serving_access_inputs import prepared as prepared
from test_pilot_serving_access_inputs import serving_inputs as serving_inputs

from scripts import rotate_pilot_access_supply as rotation
from scripts import run_pilot_access_supply as supply


def private(path, value):
    return write_private(Path(path), value)


class GenerationNative(Native):
    def __init__(self, case, prior):
        super().__init__(case)
        self.deployments = copy.deepcopy(prior.deployments)
        self.old_secret = copy.deepcopy(prior.created)

    def __call__(self, argv, **kwargs):
        if "--raw" in argv and argv[-1].endswith("/secrets/" + self.old_secret["metadata"]["name"]):
            return SimpleNamespace(
                returncode=0, stdout=json.dumps(self.old_secret).encode(), stderr=b""
            )
        return super().__call__(argv, **kwargs)


@pytest.fixture
def generation(case, tmp_path):
    old = Native(case)
    supply.run(args(case), runner=old)
    source = supply.load(case.path)
    reader = supply.load(source["reader_provider"])
    private(reader["token_file"], b"TEST-new-distinct-reader-token")
    private(source["reader_provider"], reader | dict(epoch=str(uuid4())))
    native = GenerationNative(case, old)
    options = SimpleNamespace(
        action="prepare-live",
        previous_plan=case.directory / "plan.private.json",
        previous_sha256=case.plan["plan_sha256"],
        access_inputs=case.path,
        kubeconfig=case.kube,
        directory=tmp_path / "generation",
    )
    original = copy.deepcopy(native.old_secret)
    result = rotation.run(options, runner=native)
    plan = supply.load(options.directory / "plan.private.json")
    assert native.old_secret == original and native.creates == native.replaces == 0
    return SimpleNamespace(
        c=case,
        native=native,
        options=options,
        plan=plan,
        result=result,
        old=old,
    )


def operation(g, action="apply"):
    return SimpleNamespace(
        action=action,
        plan=g.options.directory / "plan.private.json",
        expected_sha256=g.plan["plan_sha256"],
        access_inputs=g.c.path,
        kubeconfig=g.c.kube,
    )


def test_generation_rotates_only_token_epoch_and_one_volume_pointer(generation):
    g = generation
    old = copy.deepcopy(g.native.old_secret)
    workers = copy.deepcopy({n: d for n, d in g.native.deployments.items() if n != supply.API})
    result = rotation.run(operation(g), runner=g.native)
    replay = rotation.run(operation(g), runner=g.native)
    assert result == replay and result["contract"] == rotation.CONTRACT
    assert g.native.creates == g.native.replaces == 1
    assert g.native.old_secret == old
    assert g.native.source == g.c.source
    assert all(g.native.deployments[n] == d for n, d in workers.items())
    assert g.native.created["metadata"]["name"] != old["metadata"]["name"]
    assert g.native.created["immutable"] is True
    previous = copy.deepcopy(g.plan["deployments"][supply.API]["original"])
    desired = g.plan["deployments"][supply.API]["desired"]
    pointer = next(
        v for v in previous["template"]["spec"]["volumes"] if v["name"] == "api-access-inputs"
    )
    pointer["secret"]["secretName"] = g.plan["secret"]["metadata"]["name"]
    assert previous == desired
    g.native.readonly = True
    assert rotation.run(operation(g, "verify"), runner=g.native)["runtime_ready"]


@pytest.mark.parametrize(
    "lost", ["create-before", "create-after", "replace-before", "replace-after"]
)
def test_generation_response_loss_uses_original_intents(generation, lost):
    g = generation
    g.native.lost = lost
    with pytest.raises((subprocess.TimeoutExpired, ValueError)):
        rotation.run(operation(g), runner=g.native)
    g.native.lost = None
    if lost == "create-before":
        with pytest.raises(ValueError, match="CreateOutcomeUnknown"):
            rotation.run(operation(g), runner=g.native)
        assert g.native.creates == 1 and g.native.replaces == 0
    else:
        rotation.run(operation(g), runner=g.native)
        assert g.native.creates == 1
        assert g.native.replaces == (2 if lost == "replace-before" else 1)
    assert g.native.old_secret == g.old.created


@pytest.mark.parametrize(
    "change", ["issuer", "CA", "provider_id", "binding", "same_epoch", "same_token"]
)
def test_only_token_and_new_epoch_can_be_prepared(generation, change, tmp_path):
    g = generation
    spec = supply.load(g.c.path)
    reader = supply.load(spec["reader_provider"])
    if change == "issuer":
        config = supply.load(spec["cluster_issuer"])
        private(config["key_file"], b"d" * 32)
    elif change == "CA":
        private(reader["ca_file"], b"TEST-changed-CA")
    elif change == "provider_id":
        private(spec["reader_provider"], reader | dict(id=str(uuid4())))
    elif change == "binding":
        private(spec["reader_provider"], reader | dict(serving_group_id=str(uuid4())))
    elif change == "same_epoch":
        old_reader = json.loads(base64.b64decode(g.c.plan["secret"]["data"]["access-reader.json"]))
        private(spec["reader_provider"], reader | dict(epoch=old_reader["epoch"]))
    else:
        private(
            reader["token_file"],
            base64.b64decode(g.c.plan["secret"]["data"]["access-reader.token"]),
        )
    g.options.directory = tmp_path / "rejected"
    with pytest.raises((ValueError, OSError)):
        rotation.run(g.options, runner=g.native)
    assert not g.options.directory.exists()


@pytest.mark.parametrize(
    "change", ["secret_UID", "old_secret", "worker", "API", "parent_file", "permission"]
)
def test_generation_drift_before_effect_preserves_old_state(generation, change):
    g = generation
    if change == "secret_UID":
        g.native.old_secret["metadata"]["uid"] = str(uuid4())
    elif change == "old_secret":
        g.native.old_secret["immutable"] = False
    elif change in {"worker", "API"}:
        name = supply.API if change == "API" else "gpu-platform-worker"
        g.native.deployments[name]["spec"]["replicas"] = 0
    elif change == "parent_file":
        private(g.options.previous_plan, dict(g.c.plan, source_data_sha256="0" * 64))
    else:
        g.native.allowed = False
    with pytest.raises(ValueError):
        rotation.run(operation(g), runner=g.native)
    assert g.native.creates == g.native.replaces == 0


def test_previous_incomplete_history_is_not_manufactured(case, tmp_path):
    absent = private(tmp_path / "plan.private.json", case.plan)
    with pytest.raises((ValueError, OSError)):
        rotation.previous(absent, case.plan["plan_sha256"])
    assert not (tmp_path / "install-history.sqlite").exists()


def test_same_output_concurrency_has_one_publication(generation, tmp_path):
    g = generation
    g.options.directory = tmp_path / "concurrent"

    def run(_):
        try:
            rotation.run(g.options, runner=g.native)
            return True
        except (ValueError, OSError):
            return False

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(run, range(8)))
    assert results.count(True) == 1
    assert g.native.creates == g.native.replaces == 0


def test_rotation_can_continue_to_next_generation(generation, tmp_path):
    g = generation
    rotation.run(operation(g), runner=g.native)
    source = supply.load(g.c.path)
    reader = supply.load(source["reader_provider"])
    private(reader["token_file"], b"TEST-generation-three-token")
    private(source["reader_provider"], reader | dict(epoch=str(uuid4())))
    options = SimpleNamespace(**vars(g.options))
    options.previous_plan = g.options.directory / "plan.private.json"
    options.previous_sha256 = g.plan["plan_sha256"]
    options.directory = tmp_path / "generation-three"
    next_native = GenerationNative(g.c, g.native)
    result = rotation.run(options, runner=next_native)
    next_plan = supply.load(options.directory / "plan.private.json")
    assert result["plan_sha256"] != g.plan["plan_sha256"]
    next_case = SimpleNamespace(**vars(g))
    next_case.options, next_case.plan, next_case.native = options, next_plan, next_native
    rotation.run(operation(next_case), runner=next_native)
    assert next_native.creates == next_native.replaces == 1


def test_unready_old_API_does_not_block_recovery_generation(generation, tmp_path):
    g = generation
    g.native.ready = False
    g.options.directory = tmp_path / "unready-recovery"
    result = rotation.run(g.options, runner=g.native)
    assert not result["cluster_mutation_performed"]
    assert g.native.creates == g.native.replaces == 0


def test_parent_drift_after_CREATE_preserves_partial_generation(generation):
    g = generation
    g.native.after_create = lambda native: native.old_secret["metadata"].update(uid=str(uuid4()))
    with pytest.raises(ValueError, match="PreviousSecretChanged"):
        rotation.run(operation(g), runner=g.native)
    assert g.native.created is not None and g.native.creates == 1 and g.native.replaces == 0
    assert g.native.deployments[supply.API]["spec"] == g.plan["deployments"][supply.API]["original"]


def test_rotation_lost_CAS_cannot_rebase_to_new_RV(generation):
    g = generation
    g.native.lost = "replace-before"
    with pytest.raises((ValueError, subprocess.TimeoutExpired)):
        rotation.run(operation(g), runner=g.native)
    g.native.lost = None
    g.native.deployments[supply.API]["metadata"]["resourceVersion"] = "44"
    with pytest.raises(ValueError, match="IntentDrift"):
        rotation.run(operation(g), runner=g.native)
    assert g.native.creates == 1 and g.native.replaces == 1


def test_actual_child_exit_after_CREATE_and_fresh_process_resume(generation, tmp_path):
    g = generation
    state = private(
        tmp_path / "state.json",
        dict(
            source=g.native.source, deployments=g.native.deployments, old_secret=g.native.old_secret
        ),
    )
    program = """import json,os,sys
from pathlib import Path
from types import SimpleNamespace
from test_pilot_access_rotation import GenerationNative,private
from scripts import rotate_pilot_access_supply as r
v=json.loads(Path(sys.argv[4]).read_bytes());p=json.loads(Path(sys.argv[1]).read_bytes())
c=SimpleNamespace(source=v['source'],deployments=list(v['deployments'].values()),target=p['target'])
n=GenerationNative(c,SimpleNamespace(deployments=v['deployments'],created=v['old_secret']))
n.created=v.get('new_created')
if sys.argv[5]=='interrupt':
 def stop(n):
  private(Path(sys.argv[4]),v|dict(new_created=n.created));os._exit(73)
 n.after_create=stop
a=SimpleNamespace(action='apply',plan=Path(sys.argv[1]),expected_sha256=p['plan_sha256'],access_inputs=Path(sys.argv[2]),kubeconfig=Path(sys.argv[3]))
result=r.run(a,runner=n);print(json.dumps(dict(creates=n.creates,replaces=n.replaces,result=result)))
"""
    argv = [
        sys.executable,
        "-B",
        "-Wignore",
        "-c",
        program,
        str(g.options.directory / "plan.private.json"),
        str(g.c.path),
        str(g.c.kube),
        str(state),
    ]
    first = subprocess.run([*argv, "interrupt"], capture_output=True, timeout=30)
    assert first.returncode == 73 and not first.stdout and not first.stderr
    second = subprocess.run([*argv, "resume"], capture_output=True, timeout=30)
    assert second.returncode == 0, second.stderr
    result = json.loads(second.stdout)
    assert result["creates"] == 0 and result["replaces"] == 1
