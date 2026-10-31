"""Initial supply simulator is not real Kubernetes, activation or GPU evidence."""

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
from gpu_platform.adapters.cluster_signer import LocalClusterSigner
from gpu_platform.adapters.object_provider import load_reader_provider
from gpu_platform.entrypoints.deployment_config import SCHEMA_VERSION
from test_pilot_api_access_inputs import private
from test_pilot_runtime_database_projection_rollout import original
from test_pilot_serving_access_inputs import prepared as prepared
from test_pilot_serving_access_inputs import serving_inputs as serving_inputs
from test_release_pilot_kubernetes_bundle import load

from scripts import run_pilot_access_supply as supply
from scripts import run_release_pilot_credential_operator as credentials
from scripts.install_release_pilot_bundle import Installer


@pytest.fixture
def case(serving_inputs, tmp_path):
    root, _, path, _, _ = serving_inputs
    source = load(root / "20-migrate.json")["items"][0]
    source["metadata"].update(uid=str(uuid4()), resourceVersion="31")
    deployments = [
        original({d["metadata"]["name"]: d}, d["metadata"]["name"], "legacy")
        for d in load(root / "50-runtime.json")["items"]
        if d["kind"] == "Deployment"
    ]
    target = dict(
        cluster_uid=load(root / "receipt.json")["cluster_uid"],
        namespace=source["metadata"]["namespace"],
        namespace_uid=str(uuid4()),
        node="fixture-node",
        node_uid=str(uuid4()),
        node_boot_id=str(uuid4()),
        secret_uid=source["metadata"]["uid"],
        expected_subject="TEST-operator",
        context="fixture",
        runtime_image_id="sha256:" + "a" * 64,
    )
    plan = supply.prepare_plan(source, deployments, target, path)
    directory = tmp_path / "operation"
    directory.mkdir(mode=0o700)
    private(directory / "plan.private.json", plan)
    kube = private(tmp_path / "kubeconfig", b"TEST-placeholder-never-real-cluster")
    return SimpleNamespace(
        root=root,
        source=source,
        deployments=deployments,
        target=target,
        path=path,
        plan=plan,
        directory=directory,
        kube=kube,
    )


class Native:
    """Typed native-shape responses plus exact UID/resourceVersion CAS."""

    def __init__(self, c):
        self.c = c
        self.source = copy.deepcopy(c.source)
        self.deployments = {d["metadata"]["name"]: copy.deepcopy(d) for d in c.deployments}
        self.created = None
        self.creates = self.replaces = 0
        self.allowed = True
        self.lost = None
        self.after_create = None
        self.writes = []
        self.ready = True
        self.readonly = False

    def __call__(self, argv, *, input=None, **kwargs):
        t = self.c.target
        if "auth" in argv:
            if "whoami" in argv:
                value = dict(status=dict(userInfo=dict(username=t["expected_subject"])))
            else:
                denied = not self.allowed or (
                    self.readonly and any(v in argv for v in ("create", "update"))
                )
                return SimpleNamespace(
                    returncode=0, stdout=b"no\n" if denied else b"yes\n", stderr=b""
                )
        elif "--raw" in argv:
            path = argv[argv.index("--raw") + 1]
            if path.endswith("/namespaces/kube-system"):
                value = dict(metadata=dict(uid=t["cluster_uid"]))
            elif path.endswith("/namespaces/" + t["namespace"]):
                value = dict(metadata=dict(uid=t["namespace_uid"]))
            elif "/nodes/" in path:
                value = dict(
                    metadata=dict(uid=t["node_uid"]),
                    status=dict(
                        nodeInfo=dict(bootID=t["node_boot_id"]),
                        conditions=[dict(type="Ready", status="True")],
                    ),
                )
            elif "/secrets/" in path:
                value = self.source
            elif "/replicasets/" in path:
                value = dict(
                    metadata=dict(
                        uid="TEST-rs-uid",
                        ownerReferences=[
                            dict(
                                controller=True,
                                apiVersion="apps/v1",
                                kind="Deployment",
                                uid=self.deployments[supply.API]["metadata"]["uid"],
                                name=supply.API,
                            )
                        ],
                    )
                )
            elif "/pods?" in path:
                spec = copy.deepcopy(self.deployments[supply.API]["spec"]["template"]["spec"])
                spec["nodeName"] = t["node"]
                value = dict(
                    items=[
                        dict(
                            metadata=dict(
                                uid="TEST-api-pod",
                                ownerReferences=[
                                    dict(
                                        controller=True,
                                        apiVersion="apps/v1",
                                        kind="ReplicaSet",
                                        uid="TEST-rs-uid",
                                        name="test-rs",
                                    )
                                ],
                            ),
                            spec=spec,
                            status=dict(
                                phase="Running",
                                containerStatuses=[
                                    dict(
                                        name=c["name"],
                                        ready=True,
                                        restartCount=0,
                                        imageID=t["runtime_image_id"],
                                    )
                                    for c in spec["containers"]
                                ],
                                initContainerStatuses=[
                                    dict(
                                        name=c["name"],
                                        restartCount=0,
                                        imageID=t["runtime_image_id"],
                                        state=dict(terminated=dict(exitCode=0)),
                                    )
                                    for c in spec["initContainers"]
                                ],
                            ),
                        )
                    ]
                )
            else:
                value = copy.deepcopy(self.deployments[path.rsplit("/", 1)[1]])
                if self.ready:
                    value["metadata"]["generation"] = 2
                    value["status"] = dict(
                        observedGeneration=2,
                        updatedReplicas=1,
                        readyReplicas=1,
                        availableReplicas=1,
                        unavailableReplicas=0,
                    )
        elif "get" in argv:
            value = self.created
            if value is None:
                return SimpleNamespace(returncode=0, stdout=b"", stderr=b"")
        elif "create" in argv:
            value = json.loads(input)
            value["metadata"].update(uid=str(uuid4()), resourceVersion="51")
            if "--dry-run=server" not in argv:
                assert self.created is None
                self.creates += 1
                if self.lost == "create-before":
                    raise subprocess.TimeoutExpired(argv, 20)
                self.created = copy.deepcopy(value)
                self.writes.append("create")
                if self.after_create:
                    self.after_create(self)
                if self.lost == "create-after":
                    raise subprocess.TimeoutExpired(argv, 20)
        elif "replace" in argv:
            value = json.loads(input)
            assert value["kind"] == "Deployment" and value["metadata"]["name"] == supply.API
            current = self.deployments[supply.API]
            assert all(
                value["metadata"][k] == current["metadata"][k] for k in ("uid", "resourceVersion")
            )
            self.replaces += 1
            if self.lost == "replace-before":
                raise subprocess.TimeoutExpired(argv, 20)
            value["metadata"]["resourceVersion"] = "43"
            self.deployments[supply.API] = copy.deepcopy(value)
            self.writes.append("replace")
            if self.lost == "replace-after":
                raise subprocess.TimeoutExpired(argv, 20)
            return SimpleNamespace(
                returncode=0, stdout=b"deployment.apps/gpu-platform-api\n", stderr=b""
            )
        else:
            raise AssertionError(argv)
        return SimpleNamespace(returncode=0, stdout=json.dumps(value).encode(), stderr=b"")


def args(c, action="apply"):
    return SimpleNamespace(
        action=action,
        plan=c.directory / "plan.private.json",
        expected_sha256=c.plan["plan_sha256"],
        access_inputs=c.path,
        kubeconfig=c.kube,
    )


def test_prepare_uses_current_schema_without_rewriting_original_inputs(case):
    c = case
    before = copy.deepcopy((c.source, c.deployments))
    config = json.loads(base64.b64decode(c.source["data"]["config.json"]))
    assert config["schema_version"] == SCHEMA_VERSION
    assert supply.prepare_plan(c.source, c.deployments, c.target, c.path) == c.plan
    assert (c.source, c.deployments) == before


@pytest.mark.parametrize(
    "schema_version", [*range(SCHEMA_VERSION - 5, SCHEMA_VERSION), SCHEMA_VERSION + 1]
)
def test_prepare_rejects_noncurrent_schema_before_access_input_loading(
    case, monkeypatch, schema_version
):
    c = case
    before = copy.deepcopy((c.source, c.deployments))
    source = copy.deepcopy(c.source)
    config = json.loads(base64.b64decode(source["data"]["config.json"]))
    config["schema_version"] = schema_version
    source["data"]["config.json"] = base64.b64encode(json.dumps(config).encode()).decode()

    def unexpected(*args, **kwargs):
        pytest.fail("noncurrent schema must be rejected before loading access inputs")

    monkeypatch.setattr(supply, "prepare", unexpected)
    with pytest.raises(ValueError, match="^AccessSupplyInitialCurrentSchemaRequired$"):
        supply.prepare_plan(source, c.deployments, c.target, c.path)
    assert (c.source, c.deployments) == before


def test_native_adapter_single_create_single_CAS_replay_and_worker_source_preservation(case):
    c = case
    native = Native(c)
    before = copy.deepcopy((native.source, native.deployments))
    result = supply.run(args(c), runner=native)
    assert result["API_state"] == "desired" and not result["runtime_ready"]
    assert native.creates == native.replaces == 1
    assert native.source == before[0]
    assert all(native.deployments[n] == d for n, d in before[1].items() if n != supply.API)
    assert native.created["immutable"] is True
    assert not any(
        k.endswith(".dsn") or k in {"api.key", "config.json", "bootstrap.json"}
        for k in native.created["data"]
    )
    assert set(json.loads(base64.b64decode(native.created["data"]["adapter-config.json"]))) == {
        "cluster_issuer",
        "reader_provider",
        "gateway_tls",
    }
    assert supply.run(args(c), runner=native)["event_head"] == result["event_head"]
    assert native.creates == native.replaces == 1
    inspected = supply.run(args(c, "inspect"), runner=native)
    assert not inspected["cluster_mutation_performed"]


@pytest.mark.parametrize(
    "lost", ["create-before", "create-after", "replace-before", "replace-after"]
)
def test_response_loss_reopens_original_history_without_blind_CREATE(case, lost):
    native = Native(case)
    native.lost = lost
    with pytest.raises((subprocess.TimeoutExpired, ValueError)):
        supply.run(args(case), runner=native)
    native.lost = None
    if lost == "create-before":
        with pytest.raises(ValueError, match="CreateOutcomeUnknown"):
            supply.run(args(case), runner=native)
        assert native.creates == 1 and native.replaces == 0
    else:
        supply.run(args(case), runner=native)
        assert native.creates == 1
        assert native.replaces == (2 if lost == "replace-before" else 1)


@pytest.mark.parametrize(
    "fault",
    [
        "source",
        "worker",
        "api",
        "namespace",
        "credential",
        "input",
        "permission",
        "foreign-secret",
        "foreign-desired",
        "schema62",
    ],
)
def test_pre_effect_drift_or_unapproved_scope_rejected(case, fault):
    c = case
    native = Native(c)
    if fault == "source":
        native.source["data"]["cursor.secret"] = "Y2hhbmdlZA=="
    elif fault in {"worker", "api"}:
        name = supply.API if fault == "api" else "gpu-platform-worker"
        native.deployments[name]["metadata"]["uid"] = str(uuid4())
    elif fault == "namespace":
        native.c = copy.copy(c)
        native.c.target = c.target | dict(namespace_uid=str(uuid4()))
    elif fault == "credential":
        native.allowed = False
    elif fault == "input":
        private(
            Path(load(c.path)["reader_provider"]),
            load(Path(load(c.path)["reader_provider"])) | dict(epoch=str(uuid4())),
        )
    elif fault == "permission":
        native.allowed = False
    elif fault == "foreign-secret":
        native.created = copy.deepcopy(c.plan["secret"])
        native.created["metadata"].update(uid=str(uuid4()), resourceVersion="51")
    elif fault == "foreign-desired":
        native.deployments[supply.API]["spec"] = copy.deepcopy(
            c.plan["deployments"][supply.API]["desired"]
        )
    else:
        config = json.loads(base64.b64decode(native.source["data"]["config.json"]))
        config["schema_version"] = 62
        native.source["data"]["config.json"] = base64.b64encode(
            json.dumps(config).encode()
        ).decode()
    with pytest.raises(ValueError):
        supply.run(args(c), runner=native)
    assert native.creates == native.replaces == 0


@pytest.mark.parametrize("fault", ["source", "worker", "permission", "input", "credential"])
def test_change_after_secret_create_never_reaches_API_CAS(case, fault):
    native = Native(case)

    def drift(n):
        if fault == "source":
            n.source["data"]["cursor.secret"] = "bmV3"
        elif fault == "worker":
            n.deployments["gpu-platform-worker"]["spec"]["replicas"] = 0
        elif fault == "permission":
            n.allowed = False
        elif fault == "credential":
            private(case.kube, b"TEST-file-replaced-after-create")
        else:
            private(case.path, b"{}")

    native.after_create = drift
    with pytest.raises(ValueError):
        supply.run(args(case), runner=native)
    assert native.creates == 1 and native.replaces == 0


def test_completed_CAS_never_reapplies_original_or_accepts_replaced_secret(case):
    native = Native(case)
    supply.run(args(case), runner=native)
    desired = copy.deepcopy(native.deployments[supply.API]["spec"])
    native.deployments[supply.API]["spec"] = copy.deepcopy(
        case.plan["deployments"][supply.API]["original"]
    )
    with pytest.raises(ValueError, match="CompletedDeploymentChanged"):
        supply.run(args(case), runner=native)
    native.deployments[supply.API]["spec"] = desired
    native.created["metadata"]["uid"] = str(uuid4())
    with pytest.raises(ValueError):
        supply.run(args(case), runner=native)
    assert native.creates == native.replaces == 1


def test_materializer_merges_only_access_and_keeps_current_base_rotation(case, tmp_path):
    c = case
    pod = c.plan["deployments"][supply.API]["desired"]["template"]["spec"]
    shared = c.source["data"]
    for cycle in range(2):
        root = tmp_path / str(cycle)
        for part in ("input", "access", "runtime"):
            (root / part).mkdir(parents=True)
        if cycle:
            shared = copy.deepcopy(shared)
            shared["api.dsn"] = base64.b64encode(b"TEST-explicit-rotated-api-dsn").decode()
        projection = next(v["secret"] for v in pod["volumes"] if v["name"] == "private-inputs")
        for row in projection["items"]:
            private(root / "input" / row["key"], base64.b64decode(shared[row["key"]]))
        for k, v in c.plan["secret"]["data"].items():
            private(root / "access" / k, base64.b64decode(v))
        command = pod["initContainers"][0]["command"][:]
        command[2] = command[2].replace("/usr/local/bin/python3.12", sys.executable)
        for part in ("input", "runtime", "access"):
            command[2] = command[2].replace("/" + part + "/", str(root / part) + "/")
        subprocess.run(command, check=True, capture_output=True)
        actual = load(root / "runtime/config.json")
        fragment = json.loads(base64.b64decode(c.plan["secret"]["data"]["adapter-config.json"]))
        assert actual == json.loads(base64.b64decode(shared["config.json"])) | fragment
        assert (root / "runtime/api.dsn").read_bytes() == base64.b64decode(shared["api.dsn"])
        assert not list((root / "runtime").glob("worker.dsn"))
        assert not (root / "runtime/adapter-config.json").exists()
        provider = load(root / "runtime/access-reader.json")
        provider.update(
            token_file=str(root / "runtime/access-reader.token"),
            ca_file=str(root / "runtime/access-reader-ca.pem"),
        )
        assert (
            load_reader_provider(provider).descriptor()["config_hash"]
            == c.plan["input_summary"]["reader_config_hash"]
        )
        signer = load(root / "runtime/access-cluster.json")
        signer["key_file"] = str(root / "runtime/access-cluster.key")
        assert LocalClusterSigner.load(signer)
        assert all(p.stat().st_mode & 0o777 == 0o600 for p in (root / "runtime").glob("access-*"))


def test_same_history_lock_has_one_writer_and_intent_cannot_be_edited(case):
    c = case
    header = dict(contract=supply.CONTRACT, plan_sha256=c.plan["plan_sha256"])
    history = Installer(c.directory, header)
    try:
        with ThreadPoolExecutor(max_workers=4) as pool:

            def attempt(_):
                with pytest.raises(BlockingIOError):
                    Installer(c.directory, header)

            list(pool.map(attempt, range(8)))
    finally:
        history.close()
    native = Native(c)
    native.lost = "replace-after"
    with pytest.raises(ValueError):
        supply.run(args(c), runner=native)
    path = c.directory / "intent-api-access.json"
    intent = load(path)
    intent["body"]["uid"] = str(uuid4())
    private(path, intent)
    native.lost = None
    with pytest.raises(ValueError, match="IntentChanged"):
        supply.run(args(c), runner=native)


def test_actual_child_interruption_then_new_process_reuses_journal(case, tmp_path):
    c = case
    # Persist only TEST native state between real interpreter processes.
    state = private(
        tmp_path / "native.private.json", dict(source=c.source, deployments=c.deployments)
    )
    program = """import json,os,sys\nfrom pathlib import Path\nfrom types import SimpleNamespace\nfrom test_pilot_access_supply import Native,args,load,private\nfrom scripts import run_pilot_access_supply as s\nc=SimpleNamespace(directory=Path(sys.argv[1]),path=Path(sys.argv[2]),kube=Path(sys.argv[3]))\nc.plan=load(c.directory/'plan.private.json');c.target=c.plan['target'];v=load(Path(sys.argv[4]));c.source=v['source'];c.deployments=v['deployments']\nn=Native(c);n.created=v.get('created');n.deployments=v.get('current',n.deployments)\nif sys.argv[5]=='interrupt':\n def stop(n):\n  private(Path(sys.argv[4]),dict(source=c.source,deployments=c.deployments,created=n.created,current=n.deployments));os._exit(73)\n n.after_create=stop\nr=s.run(args(c),runner=n);print(json.dumps(dict(creates=n.creates,replaces=n.replaces,result=r)))\n"""
    argv = [
        sys.executable,
        "-B",
        "-Wignore",
        "-c",
        program,
        str(c.directory),
        str(c.path),
        str(c.kube),
        str(state),
    ]
    first = subprocess.run([*argv, "interrupt"], capture_output=True, timeout=30)
    assert first.returncode == 73 and not first.stdout and not first.stderr
    second = subprocess.run([*argv, "resume"], capture_output=True, timeout=30)
    assert second.returncode == 0, second.stderr
    result = json.loads(second.stdout)
    assert result["creates"] == 0 and result["replaces"] == 1


def test_default_credential_intent_contract_unchanged(case):
    credentials._intent(case.directory, case.plan, "old-default", {"TEST": True})
    assert load(case.directory / "intent-old-default.json")["contract"] == credentials.CONTRACT


def test_verify_uses_current_chain_without_requiring_write_permissions(case):
    native = Native(case)
    supply.run(args(case), runner=native)
    native.readonly = True
    result = supply.run(args(case, "verify"), runner=native)
    assert result["runtime_ready"] and not result["central_activation_performed"]
    assert native.creates == native.replaces == 1
    native.ready = False
    with pytest.raises(ValueError, match="RuntimeNotReady"):
        supply.run(args(case, "verify"), runner=native)
    assert native.creates == native.replaces == 1


def test_lost_CAS_before_effect_may_not_be_rebased_to_new_version(case):
    native = Native(case)
    native.lost = "replace-before"
    with pytest.raises(ValueError):
        supply.run(args(case), runner=native)
    native.lost = None
    native.deployments[supply.API]["metadata"]["resourceVersion"] = "44"
    with pytest.raises(ValueError, match="IntentDrift"):
        supply.run(args(case), runner=native)
    assert native.creates == native.replaces == 1


def test_status_only_version_change_during_CREATE_uses_fresh_first_CAS(case):
    native = Native(case)
    native.after_create = lambda n: n.deployments[supply.API]["metadata"].update(
        resourceVersion="77"
    )
    supply.run(args(case), runner=native)
    assert load(case.directory / "intent-api-access.json")["body"]["resource_version"] == "77"
    assert native.creates == native.replaces == 1


@pytest.mark.parametrize("kind", ["legacy", "serving"])
@pytest.mark.parametrize("probe", [False, True])
def test_same_factory_and_optional_probe_are_supplied_without_key_generation(
    case, tmp_path, kind, probe
):
    c = case
    spec = load(c.path)
    if kind == "legacy":
        reader = load(Path(spec["reader_provider"]))
        for name in ("project_id", "serving_group_id", "serving_lws_uid"):
            reader.pop(name)
        reader.update(
            contract="restricted-reader-v1", agent_id=str(uuid4()), source_id=str(uuid4())
        )
        private(Path(spec["reader_provider"]), reader)
    if probe:
        private(tmp_path / "probe.key", b"p" * 32)
        private(
            tmp_path / "probe.json",
            dict(issuer_id=str(uuid4()), epoch=str(uuid4()), key_file=str(tmp_path / "probe.key")),
        )
        private(c.path, spec | dict(access_issuer=str(tmp_path / "probe.json")))
    value = supply.prepare_plan(c.source, c.deployments, c.target, c.path)
    assert len(value["secret"]["data"]) == (8 if probe else 6)
    assert value["input_summary"]["reader_contract"] == (
        "restricted-reader-v1" if kind == "legacy" else "restricted-serving-reader-v1"
    )
    assert not value["input_summary"]["key_generation"]
    assert not value["input_summary"]["cluster_contacted"]


def test_same_target_independent_histories_do_not_adopt_foreign_CREATE(case, tmp_path):
    native = Native(case)
    supply.run(args(case), runner=native)
    second = copy.copy(case)
    second.directory = tmp_path / "foreign-history"
    second.directory.mkdir(mode=0o700)
    private(second.directory / "plan.private.json", case.plan)
    with pytest.raises(ValueError, match="ForeignDesiredDeployment"):
        supply.run(args(second), runner=native)
    assert native.creates == native.replaces == 1


@pytest.mark.parametrize("field", ["request_sha256", "resource_version", "desired_spec_sha256"])
def test_CAS_intent_is_bound_to_original_hash_chain_after_response_loss(case, field):
    native = Native(case)
    native.lost = "replace-after"
    with pytest.raises(ValueError):
        supply.run(args(case), runner=native)
    path = case.directory / "intent-api-access.json"
    value = load(path)
    value["body"][field] = "TEST-changed"
    private(path, value)
    native.lost = None
    with pytest.raises(ValueError, match="IntentChanged"):
        supply.run(args(case), runner=native)
    assert native.creates == native.replaces == 1


@pytest.mark.parametrize("module", [True, False])
def test_prepare_CLI_runs_offline_with_original_private_values(case, tmp_path, module):
    c = case
    private(tmp_path / "source.json", c.source)
    private(
        tmp_path / "deployments.json",
        dict(apiVersion="apps/v1", kind="DeploymentList", items=c.deployments),
    )
    private(tmp_path / "target.json", c.target)
    argv = [
        sys.executable,
        "-B",
        *(
            ["-m", "scripts.run_pilot_access_supply"]
            if module
            else ["scripts/run_pilot_access_supply.py"]
        ),
        "prepare",
        "--access-inputs",
        str(c.path),
        "--source-secret",
        str(tmp_path / "source.json"),
        "--deployments",
        str(tmp_path / "deployments.json"),
        "--target",
        str(tmp_path / "target.json"),
        "--directory",
        str(tmp_path / "prepared"),
    ]
    result = subprocess.run(argv, capture_output=True, timeout=30)
    assert result.returncode == 0 and not result.stderr, result.stderr
    assert json.loads(result.stdout)["plan_sha256"] == c.plan["plan_sha256"]
    assert load(tmp_path / "prepared/plan.private.json") == c.plan


def test_CLI_error_never_prints_private_inputs(case):
    result = subprocess.run(
        [
            sys.executable,
            "-B",
            "-m",
            "scripts.run_pilot_access_supply",
            "apply",
            "--access-inputs",
            str(case.path),
            "--plan",
            str(case.directory / "plan.private.json"),
            "--expected-sha256",
            "0" * 64,
            "--kubeconfig",
            str(case.kube),
        ],
        capture_output=True,
        timeout=30,
    )
    assert result.returncode == 2 and not result.stdout
    assert b"TEST-placeholder" not in result.stderr and b"TEST-reader" not in result.stderr
