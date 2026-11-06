"""Original journals + TEST CPU transport; never real GPU/host/fence evidence."""

# ruff: noqa: F811

import base64
import copy
import hashlib
import json
import tempfile
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest
from gpu_platform_evidence import canonical, digest
from test_live_pilot_gateway_recovery import adapter  # noqa: F401
from test_pilot_gateway_bundle import prepared  # noqa: F401
from test_pilot_gateway_maintenance import active  # noqa: F401
from test_pilot_gateway_maintenance import step as pause_step
from test_pilot_gateway_scope_handoff import case  # noqa: F401

from scripts import install_release_pilot_bundle as install
from scripts import pilot_gateway_recovery as core
from scripts import pilot_gateway_scope_handoff as handoff
from scripts import resume_pilot_gateway as resume
from scripts import update_release_pilot_runtime as rollout
from scripts.install_release_pilot_bundle import Installer, object_key


def put(path, value):
    path.write_bytes(canonical(value))
    path.chmod(0o600)


@pytest.fixture
def paused(active, monkeypatch):
    a = active.adapter
    for name in resume.maintenance.ORDER:
        pause_step(active, name)
    active.session.verify()
    previous = copy.deepcopy(a.plan)
    current = copy.deepcopy(previous["current_plan"])
    current["node"]["boot_id"] = str(uuid4())  # TEST current boot, not an old process adoption.
    current["image"] = dict(
        reference="gpu-platform-pilot-runtime:local-TEST-current",
        config_id="sha256:" + "b" * 64,
    )
    manifest = dict(
        contract="gpu-platform-wheel-set/v1",
        python_version="3.12.14",
        architecture="x86_64",
        packages={key: "c" * 64 for key in rollout.RELEASE_PACKAGES},
    )
    update = dict(
        image=current["image"], release_manifest=base64.b64encode(canonical(manifest)).decode()
    )
    desired = handoff.initial_objects(previous["parent"], previous["scope_handoff"])
    originals = [a.transport.get(object_key(o)) for o in desired]
    policy = next(o for o in originals if o["kind"] == "NetworkPolicy")
    plan = core.build(
        previous["parent"],
        current,
        originals,
        active.value["CPU_target"]["retired_uids"],
        str(uuid4()),
        scope_handoff=previous["scope_handoff"],
        maintenance_resume=dict(
            maintenance=active.value, predecessor=previous, activation=active.frame, policy=policy
        ),
        runtime_update=update,
    )
    directory = a.case.prepared.tmp / "durable-resume"
    directory.mkdir(mode=0o700)
    put(directory / "recovery-plan.json", plan)
    s = active.session
    s.__class__ = resume.Session
    s.resume_ready = True
    s.directory, s.plan = directory, plan
    s.output_current = s.stack.enter_context(core.journal_guard(directory))
    secret = dict(
        metadata=dict(uid=str(uuid4())), data={"release.json": update["release_manifest"]}
    )
    a.transport.objects[
        ("Secret", current["product_namespace"]["name"], "gpu-platform-private-inputs")
    ] = secret
    s.resume_origin = dict(
        files={},
        release_sha256=hashlib.sha256(base64.b64decode(update["release_manifest"])).hexdigest(),
        product_secret_uid=secret["metadata"]["uid"],
        product_secret_hashes={
            k: hashlib.sha256(base64.b64decode(v)).hexdigest() for k, v in secret["data"].items()
        },
        product_api_uid=str(uuid4()),
    )
    s.ac = lambda: None
    s.ah = None
    s.admission = None
    s.guard_plan = None
    value = dict(
        s.value,
        plan_sha256=plan["plan_sha256"],
        plan_file_sha256=hashlib.sha256(
            (directory / "recovery-plan.json").read_bytes()
        ).hexdigest(),
    )
    value["CPU_target"] = {**active.value["CPU_target"], "boot_id": current["node"]["boot_id"]}
    value["sha256"] = digest({k: v for k, v in value.items() if k != "sha256"})
    s.value = value
    put(directory / resume.live.CONTEXT, value)
    monkeypatch.setattr(
        resume,
        "current_runtime",
        lambda *_: resume.check(
            not getattr(a.state, "runtime_changed", False), "TESTCurrentRuntimeChanged"
        ),
    )
    monkeypatch.setattr(
        resume,
        "current_image",
        lambda *_: resume.check(not getattr(a.state, "cache_changed", False), "TESTCacheChanged"),
    )
    original_call = a.transport.call

    def call(args, body=None):
        result = original_call(args, body)
        if (
            args[0] == "replace"
            and json.loads(body).get("spec", {}).get("replicas") == 1
            and "--dry-run=server" not in args
        ):
            for pod in a.case.graph.pods:
                pod["status"]["containerStatuses"][0]["imageID"] = current["image"]["config_id"]
        return result

    monkeypatch.setattr(a.transport, "call", call)
    history = directory / "input-history"
    history.mkdir(mode=0o700)
    journal = Installer(
        history,
        dict(
            contract=resume.CONTRACT,
            plan_sha256=plan["plan_sha256"],
            namespace=current["namespace"],
        ),
    )
    try:
        for obj in plan["input_objects"]:
            journal.create(obj, a.transport)
    finally:
        journal.close()
    put(
        directory / "input-receipt.json",
        dict(
            plan_sha256=plan["plan_sha256"],
            history_sha256=resume.sha(history / "install-history.sqlite"),
        ),
    )
    yield SimpleNamespace(
        a=a,
        session=s,
        plan=plan,
        directory=directory,
        previous=previous,
        update=update,
        secret=secret,
    )


def test_resume_preserves_original_TLS_roles_resources_and_publishes_only_release_inputs(paused):
    value = paused.plan
    assert core.validate(value) == value
    assert len(value["input_objects"]) == 2
    for obj, role in zip(value["input_objects"], ("api", "worker"), strict=True):
        old = next(
            o
            for o in value["parent"]["initial"]
            if o["kind"] == "Secret"
            and o["metadata"]["name"]
            == resume.gateway.names(value["parent"]["plan"])[role + "-input"]
        )
        assert {k for k in obj["data"] if obj["data"][k] != old["data"][k]} == {"release.json"}
        change = value["changes"]["pause-" + role]
        before, after = change["original"], change["desired"]
        assert before["replicas"] == after["replicas"] == 0
        resume.live.cpu_template(after["template"]["spec"])
        assert (
            after["template"]["spec"]["containers"][0]["resources"]
            == before["template"]["spec"]["containers"][0]["resources"]
        )
        assert (
            after["template"]["spec"]["containers"][0]["image"]
            == value["runtime_update"]["image"]["reference"]
        )
    assert paused.previous["parent"] == value["parent"]


@pytest.fixture
def catalog_case(paused):
    p = paused.plan["current_plan"]
    original = dict(
        subject=paused.session.value["subject"],
        core=dict(scope_id=paused.plan["scope_handoff"]["next_scope"]["scope_id"]),
        target=dict(
            cluster_uid=p["cluster_uid"],
            product_namespace=p["namespace"],
            execution_namespace=p["execution_namespace"]["name"],
            execution_namespace_uid=p["execution_namespace"]["uid"],
        ),
        consumers=[
            dict(
                uid=paused.plan["changes"]["resume-" + key]["uid"],
                path=f"/apis/apps/v1/namespaces/{p['namespace']}/deployments/{paused.plan['changes']['resume-' + key]['key'][2]}",
                spec_sha256="a" * 64,
            )
            for key in ("api", "worker")
        ],
        objects=[dict(TEST_original_grant=True)],
    )
    specs = [paused.plan["changes"]["resume-" + key]["desired"] for key in ("api", "worker")]
    snapshot = (dict(original["core"], TEST_current_approval=True), [], [])
    return paused, original, snapshot, specs


def test_catalog_rebind_is_GET_context_only_and_never_edits_original_grants(catalog_case):
    paused, original, snapshot, specs = catalog_case
    before = copy.deepcopy(original)
    view = resume.catalog_view(paused.session, original, snapshot, specs)
    assert original == before and view["objects"] == original["objects"]
    assert view["core"] == snapshot[0]
    assert [p["uid"] for p in view["consumers"]] == [p["uid"] for p in original["consumers"]]
    assert [p["spec_sha256"] for p in view["consumers"]] == list(map(digest, specs))
    assert view["sha256"] == digest({k: v for k, v in view.items() if k != "sha256"})


@pytest.mark.parametrize(
    "fault",
    [
        "subject",
        "scope",
        "cluster",
        "namespace",
        "execution",
        "execution_UID",
        "consumer_UID",
        "consumer_path",
        "coverage",
    ],
)
def test_catalog_rebind_rejects_boundary_or_original_consumer_change(catalog_case, fault):
    paused, original, snapshot, specs = catalog_case
    if fault == "subject":
        original["subject"] += "-other"
    elif fault == "scope":
        original["core"]["scope_id"] = str(uuid4())
    elif fault in {"cluster", "namespace", "execution", "execution_UID"}:
        key = {
            "cluster": "cluster_uid",
            "namespace": "product_namespace",
            "execution": "execution_namespace",
            "execution_UID": "execution_namespace_uid",
        }[fault]
        original["target"][key] += "-other"
    elif fault == "consumer_UID":
        original["consumers"][0]["uid"] = str(uuid4())
    elif fault == "consumer_path":
        original["consumers"][0]["path"] += "-other"
    else:
        specs.pop()
    with pytest.raises(ValueError, match="GatewayResumeCatalog"):
        resume.catalog_view(paused.session, original, snapshot, specs)


def test_five_existing_CAS_restart_replay_and_fresh_activation_use_current_release(paused):
    s, value = paused.session, paused.plan
    before = paused.a.transport.posts
    for step in core.ORDER:
        assert core.cas_step(s, paused.directory, value, step)["CAS"] == 1
    assert paused.a.transport.posts == before + 5
    for step in core.ORDER:
        assert core.cas_step(s, paused.directory, value, step)["CAS"] == 0
    frame = core.fresh_activation(value, paused.a.case.graph.pods, paused.a.case.graph.sets)
    assert not frame["execution_or_release_or_accounting_authority"]
    for obj in frame["documents"]:
        config = json.loads(base64.b64decode(obj["data"]["config.json"]))
        startup = json.loads(base64.b64decode(obj["data"]["gateway-startup.json"]))
        raw = base64.b64decode(value["runtime_update"]["release_manifest"])
        assert config["release"]["manifest_sha256"] == hashlib.sha256(raw).hexdigest()
        assert startup["files"]["release.json"] == hashlib.sha256(raw).hexdigest()


@pytest.mark.parametrize("loss", ["before", "after"])
def test_original_durable_intent_handles_unknown_CAS_without_resend(paused, loss):
    paused.a.transport.failure = loss
    with pytest.raises(TimeoutError):
        core.cas_step(paused.session, paused.directory, paused.plan, "pause-api")
    count = paused.a.transport.posts
    paused.a.transport.failure = None
    # A new caller uses the original journal; no new plan/command or old PID.
    if loss == "before":
        with pytest.raises(ValueError, match="OutcomeUnknownNoResend"):
            core.cas_step(paused.session, paused.directory, paused.plan, "pause-api")
    else:
        assert core.cas_step(paused.session, paused.directory, paused.plan, "pause-api")["CAS"] == 0
    assert paused.a.transport.posts == count


@pytest.mark.parametrize(
    "fault",
    [
        "approval",
        "guard",
        "runtime",
        "release",
        "credential",
        "input-UID",
        "input-history",
        "DB",
        "CPU",
        "cache",
    ],
)
def test_current_authority_custody_and_CPU_DB_are_rechecked_before_effect(paused, fault):
    s, a = paused.session, paused.a
    if fault == "approval":
        a.state.revoked = True
    elif fault == "guard":
        a.state.guard_revoked = True
    elif fault == "runtime":
        a.state.runtime_changed = True
    elif fault == "release":
        paused.secret["data"]["release.json"] = base64.b64encode(b"{}").decode()
    elif fault == "credential":
        paused.secret["data"]["unexpected"] = base64.b64encode(b"TEST").decode()
    elif fault == "input-UID":
        a.transport.objects[tuple(object_key(paused.plan["input_objects"][0]))]["metadata"][
            "uid"
        ] = str(uuid4())
    elif fault == "input-history":
        (paused.directory / "input-history/install-history.sqlite").write_bytes(b"not a journal")
    elif fault == "DB":
        a.state.busy = True
    elif fault == "CPU":
        a.state.bad_CPU = True
    else:
        a.state.cache_changed = True
    count = a.transport.posts
    with pytest.raises((ValueError, OSError)):
        if fault in {"DB", "CPU"}:
            s.require_quiescence(paused.plan)
        elif fault == "cache":
            s._replace(dict(kind="Deployment", spec=dict(replicas=1)), True)
        else:
            core.cas_step(s, paused.directory, paused.plan, "pause-api")
    assert a.transport.posts == count


@pytest.mark.parametrize(
    "fault",
    ["GPU", "namespace", "input", "manifest", "command", "policy-UID", "extra-image", "image-id"],
)
def test_self_rehash_does_not_expand_the_canonical_completed_stop_transition(paused, fault):
    v = copy.deepcopy(paused.plan)
    if fault == "GPU":
        v["changes"]["resume-api"]["desired"]["template"]["spec"]["containers"][0]["resources"][
            "limits"
        ]["nvidia.com/gpu"] = "1"
    elif fault == "namespace":
        v["current_plan"]["namespace"] = "gpu-platform-other"
    elif fault == "input":
        v["input_objects"][0]["data"]["api.dsn"] = base64.b64encode(b"TEST-foreign").decode()
    elif fault == "manifest":
        v["runtime_update"]["release_manifest"] = base64.b64encode(b"{}").decode()
    elif fault == "command":
        v["maintenance_resume"]["activation"]["plan_sha256"] = "a" * 64
    elif fault == "policy-UID":
        v["maintenance_resume"]["policy"]["metadata"]["uid"] = str(uuid4())
    elif fault == "extra-image":
        v["runtime_update"]["image"]["extra"] = True
    else:
        v["runtime_update"]["image"]["config_id"] = "sha256:" + "z" * 64
    v["plan_sha256"] = digest({k: x for k, x in v.items() if k != "plan_sha256"})
    with pytest.raises((ValueError, KeyError)):
        core.validate(v)


def test_gateway_private_directory_supports_durable_storage_but_not_alias_or_public_mode(tmp_path):
    # Journal storage only: PostgreSQL fixtures still exclusively use /tmp.
    root = Path(__file__).resolve().parents[1] / ".local"
    with tempfile.TemporaryDirectory(prefix="gateway-durable-test-", dir=root) as value:
        path = Path(value)
        assert not path.is_relative_to(Path("/tmp")) and core._directory(path) == path
        path.chmod(0o755)
        with pytest.raises(ValueError):
            core._directory(path)
        path.chmod(0o700)
        alias = tmp_path / "alias"
        alias.symlink_to(path, target_is_directory=True)
        with pytest.raises(ValueError):
            core._directory(alias)


@pytest.mark.parametrize("version", [66, 67, 68, 65, 69, True, "66"])
def test_retained_bundle_reader_is_not_a_fresh_install_or_schema_gate(tmp_path, version):
    namespace = "gpu-platform-pilot-release-history"
    phases = {}
    for index, phase in enumerate(install.PHASES):
        value = dict(
            apiVersion="v1",
            kind="List",
            items=[
                dict(
                    apiVersion="v1",
                    kind="ConfigMap",
                    metadata=dict(name="phase-" + str(index), namespace=namespace),
                    data={"TEST": "retained history only"},
                )
            ],
        )
        path = tmp_path / (phase + ".json")
        put(path, value)
        phases[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    value = dict(
        contract=install.CONTRACT,
        schema_version=version,
        namespace=namespace,
        cluster_uid=str(uuid4()),
        phases=phases,
    )
    put(tmp_path / "receipt.json", value)
    expected = resume.sha(tmp_path / "receipt.json")
    if type(version) is int and 66 <= version <= 68:
        assert install.load_retained_bundle(tmp_path, expected)[0] == value
    else:
        with pytest.raises(ValueError, match="BundleInvalid"):
            install.load_retained_bundle(tmp_path, expected)
    if type(version) is int and version == 68:
        assert install.load_bundle(tmp_path, expected)[0] == value
    else:
        with pytest.raises(ValueError, match="BundleInvalid"):
            install.load_bundle(tmp_path, expected)
    path = tmp_path / (install.PHASES[0] + ".json")
    path.write_bytes(b"{}")
    if type(version) is int and 66 <= version <= 68:
        with pytest.raises(ValueError, match="PhaseChanged"):
            install.load_retained_bundle(tmp_path, expected)


@pytest.mark.parametrize(
    "fault",
    [
        None,
        "product-image",
        "sidecar-image",
        "Pod-image",
        "Pod-ready",
        "controller",
        "node",
        "duplicate-product",
    ],
)
def test_current_central_runtime_handles_its_real_refresh_sidecar_and_rejects_drift(fault):
    # A central API may have the approved same-image route refresh sidecar.
    plan = dict(
        product_namespace=dict(name="product"),
        node=dict(name="worker"),
        image=dict(
            reference="gpu-platform-pilot-runtime:local-current", config_id="sha256:" + "f" * 64
        ),
    )
    containers = [
        dict(name=name, image=plan["image"]["reference"])
        for name in ("product", "refresh-route-token")
    ]
    uid = str(uuid4())
    rid = str(uuid4())
    deployment = dict(
        metadata=dict(name="gpu-platform-api", uid=uid),
        spec=dict(
            replicas=1,
            selector=dict(matchLabels=dict(app="api")),
            template=dict(spec=dict(containers=containers, nodeName="worker")),
        ),
    )
    replica = dict(
        metadata=dict(
            name="api-rs",
            uid=rid,
            ownerReferences=[
                dict(kind="Deployment", name="gpu-platform-api", uid=uid, controller=True)
            ],
        )
    )
    pod = dict(
        metadata=dict(
            name="api-pod",
            uid=str(uuid4()),
            ownerReferences=[dict(kind="ReplicaSet", name="api-rs", uid=rid, controller=True)],
        ),
        spec=copy.deepcopy(deployment["spec"]["template"]["spec"]),
        status=dict(
            phase="Running",
            containerStatuses=[
                dict(name=c["name"], ready=True, imageID=plan["image"]["config_id"])
                for c in containers
            ],
        ),
    )
    if fault == "product-image":
        containers[0]["image"] = "different"
    elif fault == "sidecar-image":
        containers[1]["image"] = "different"
    elif fault == "Pod-image":
        pod["status"]["containerStatuses"][0]["imageID"] = "sha256:" + "a" * 64
    elif fault == "Pod-ready":
        pod["status"]["containerStatuses"][1]["ready"] = False
    elif fault == "controller":
        replica["metadata"]["ownerReferences"][0]["uid"] = str(uuid4())
    elif fault == "node":
        pod["spec"]["nodeName"] = "foreign"
    elif fault == "duplicate-product":
        containers[1]["name"] = "product"

    class Remote:
        def get(self, key):
            return deployment

        def call(self, args):
            return dict(items=[pod]) if args[1] == "pods" else replica

    if fault is None:
        assert resume.current_runtime(Remote(), plan, uid)["image_id"] == plan["image"]["config_id"]
    else:
        with pytest.raises(ValueError):
            resume.current_runtime(Remote(), plan, uid)
