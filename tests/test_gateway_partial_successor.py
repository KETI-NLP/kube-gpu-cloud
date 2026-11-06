"""TEST custody/CPU transport; delayed startup is virtual, never GPU authority."""

# ruff: noqa: F811

import base64
import copy
import json
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest
from gpu_platform_evidence import digest
from test_gateway_maintenance_resume import paused, put  # noqa: F401
from test_live_pilot_gateway_recovery import adapter  # noqa: F401
from test_partial_gateway_retirement import partial  # noqa: F401
from test_pilot_gateway_bundle import prepared  # noqa: F401
from test_pilot_gateway_maintenance import active  # noqa: F401
from test_pilot_gateway_scope_handoff import case  # noqa: F401

from scripts import install_release_pilot_bundle as install
from scripts import pilot_gateway_recovery as core
from scripts import resume_pilot_gateway as resume
from scripts import retire_partial_gateway as retirement


@pytest.fixture
def successor(partial, monkeypatch):
    s = partial.session
    previous = copy.deepcopy(s.plan)
    for step in retirement.ORDER:
        partial.step(step)
    target = partial.target
    quiet = dict(
        CPU=dict(
            target=target,
            CRI_runtime_ready=True,
            complete_host_CPU_cgroup_censuses=[dict(scanned=20, matching_CPU_processes=[])] * 2,
            physical_release_fence_or_accounting_authority=False,
        ),
        DB=[
            dict(
                role=role,
                consumers=[],
                verify_full_read_only_own_role=True,
                retired_addresses=target["retired_addresses"],
                physical_release_fence_or_accounting_authority=False,
            )
            for role in ("gp_api", "gp_user_serving_worker")
        ],
        physical_release_fence_or_accounting_authority=False,
    )
    put(
        partial.directory / "partial-retirement-complete.json",
        dict(
            plan_sha256=partial.plan["plan_sha256"],
            CPU_and_own_role_DB=quiet,
            old_intents_and_configurations_preserved=True,
            physical_GPU_fence_or_accounting_authority=False,
        ),
    )
    # Ancestor CREATE/maintenance transport is independently exercised by the
    # existing suite. Here retain a real immutable parent file and isolate only
    # that ancestor reader; the partial stop/files/configuration are not mocked.
    inherited = {
        str(s.directory / "input-receipt.json"): resume.sha(s.directory / "input-receipt.json")
    }
    original_source_files = resume.source_files

    def ancestor(context, plan):
        if plan == previous:
            return (
                previous["maintenance_resume"]["maintenance"],
                previous["maintenance_resume"]["activation"],
                inherited,
            )
        return original_source_files(context, plan)

    monkeypatch.setattr(resume, "source_files", ancestor)
    stopped, frame, files = resume.partial_files(partial.directory, s.directory)
    originals = [
        s.get(install.object_key(o))
        for o in resume.live.handoff.initial_objects(previous["parent"], previous["scope_handoff"])
    ]
    policy = next(
        o for o in originals if install.object_key(o) == previous["changes"]["policy"]["key"]
    )
    update = dict(previous["runtime_update"], startup_wait_seconds=900, schema_version=68)
    payload = dict(retirement=stopped, predecessor=previous, activation=frame, policy=policy)
    plan = core.build(
        previous["parent"],
        previous["current_plan"],
        originals,
        stopped["CPU_target"]["retired_uids"],
        str(uuid4()),
        scope_handoff=previous["scope_handoff"],
        partial_resume=payload,
        runtime_update=update,
    )
    root = s.directory.parent / "partial-successor"
    root.mkdir(mode=0o700)
    put(root / "recovery-plan.json", plan)
    s.__class__ = resume.Session
    s.directory, s.plan = root, plan
    s.output_current = s.stack.enter_context(core.journal_guard(root))
    s.resume_origin = dict(
        s.resume_origin,
        files=files,
        partial_retirement_directory=str(partial.directory),
        gateway_directory=partial.origin["directory"],
    )
    value = dict(
        s.value,
        plan_sha256=plan["plan_sha256"],
        plan_file_sha256=resume.sha(root / "recovery-plan.json"),
        CPU_target=stopped["CPU_target"],
        resume_origin=s.resume_origin,
    )
    value["sha256"] = digest({k: v for k, v in value.items() if k != "sha256"})
    s.value = value
    put(root / resume.live.CONTEXT, value)
    directory = root / "input-history"
    directory.mkdir(mode=0o700)
    history = install.Installer(
        directory,
        dict(
            contract=resume.CONTRACT,
            plan_sha256=plan["plan_sha256"],
            namespace=plan["current_plan"]["namespace"],
        ),
    )
    try:
        for obj in plan["input_objects"]:
            history.create(obj, s.remote)
    finally:
        history.close()
    put(
        root / "input-receipt.json",
        dict(
            plan_sha256=plan["plan_sha256"],
            history_sha256=resume.sha(directory / "install-history.sqlite"),
        ),
    )
    yield SimpleNamespace(
        partial=partial,
        session=s,
        plan=plan,
        directory=root,
        previous=previous,
        payload=payload,
        update=update,
        files=files,
    )


def test_partial_successor_preserves_pending_CREATE_and_only_derives_bounded_wait(successor):
    value = successor.plan
    assert core.validate(value) == value
    assert "partial_resume" in value and "maintenance_resume" not in value
    assert len(value["input_objects"]) == 3
    assert [o["kind"] for o in value["input_objects"]] == ["Secret", "Secret", "ConfigMap"]
    source = value["parent"]["startup_source"]
    expected = source.replace("wait_seconds=240", "wait_seconds=900").replace(
        "1 <= wait_seconds <= 300", "1 <= wait_seconds <= 900"
    )
    assert (
        core.startup_source(value) == expected == value["input_objects"][-1]["data"]["startup.py"]
    )
    assert value["input_objects"][-1]["immutable"] is True
    for key in ("api", "worker"):
        before = value["changes"]["pause-" + key]["original"]["template"]["spec"]
        after = value["changes"]["pause-" + key]["desired"]["template"]["spec"]
        assert before["containers"] == after["containers"]
        assert (
            next(v["configMap"]["name"] for v in after["volumes"] if v["name"] == "startup")
            == value["startup_name"]
        )
    assert successor.partial.history.read_bytes() == successor.partial.before
    assert not (Path(successor.partial.origin["directory"]) / "sealed.json").exists()


def test_partial_successor_five_CAS_fresh_binding_and_replay_zero(successor):
    s = successor.session
    assert [core.cas_step(s, s.directory, s.plan, step)["CAS"] for step in core.ORDER] == [1] * 5
    assert all(core.cas_step(s, s.directory, s.plan, step)["CAS"] == 0 for step in core.ORDER)
    graph = successor.partial.paused.a.case.graph
    frame = core.fresh_activation(s.plan, graph.pods, graph.sets)
    assert all(
        json.loads(base64.b64decode(c["data"]["config.json"]))["schema_version"] == 68
        for c in frame["documents"]
    )
    assert not set(frame["Pod_UIDs"].values()) & set(s.plan["retired_uids"])
    assert successor.partial.history.read_bytes() == successor.partial.before
    assert frame["binding"]["pod"]["uid"] != successor.partial.frame["binding"]["pod"]["uid"]


@pytest.mark.parametrize("lost", [False, True])
def test_official_activate_reuses_current_session_and_replays_confirmed_CAS_only(
    successor, monkeypatch, lost
):
    s = successor.session
    for step in core.ORDER[:3]:
        core.cas_step(s, s.directory, s.plan, step)
    closed = []

    class CurrentSession:
        def __getattr__(self, key):
            return getattr(s, key)

        def close(self):
            closed.append(True)

    current = CurrentSession()
    monkeypatch.setattr(resume, "Session", lambda _: current)
    count = [0]

    def seal(args, *, session_class, catalog_context):
        assert session_class(args) is current and catalog_context is resume.catalog_context
        assert all(core._done(s.directory, s.plan, step) for step in core.ORDER)
        count[0] += 1
        if lost and count[0] == 1:
            raise TimeoutError("TEST seal read/response loss; preserve original journal")
        return dict(newly_created=2, TEST_only=True)

    monkeypatch.setattr(resume.live, "seal", seal)
    before = successor.partial.paused.a.transport.posts
    if lost:
        with pytest.raises(TimeoutError):
            resume.activate(None)
    value = resume.activate(None)
    assert [r["CAS"] for r in value["steps"]] == ([0, 0] if lost else [1, 1])
    assert successor.partial.paused.a.transport.posts == before + 2 and closed
    assert not value["GPU_or_accounting_acceptance"]


def test_startup_budget_never_accepts_an_unrecognized_original_source(paused):
    parent = copy.deepcopy(paused.plan["parent"])
    parent["startup_source"] = parent["startup_source"].replace(
        "wait_seconds=240", "wait_seconds=12"
    )
    with pytest.raises(ValueError, match="StartupSourceUnsupported"):
        core.startup_source(dict(parent=parent, runtime_update=dict(startup_wait_seconds=900)))


def test_current_startup_derives_schema_from_preserved_legacy_parent(paused):
    parent = copy.deepcopy(paused.plan["parent"])
    original = parent["configuration"]["schema_version"]
    parent["startup_source"] = parent["startup_source"].replace(
        'config["schema_version"] == ' + str(original), 'config["schema_version"] == 66'
    )
    parent["configuration"]["schema_version"] = 66
    before = copy.deepcopy(parent)
    source = core.startup_source(dict(parent=parent, runtime_update=dict(schema_version=68)))
    assert source == before["startup_source"].replace(
        'config["schema_version"] == 66', 'config["schema_version"] == 68'
    )
    assert parent == before


@pytest.mark.parametrize("version", [True, 67, 69, "68", None])
def test_startup_schema_refuses_noncurrent_or_untyped_version(paused, version):
    with pytest.raises(ValueError, match="StartupSchemaInvalid"):
        core.startup_source(
            dict(parent=paused.plan["parent"], runtime_update=dict(schema_version=version))
        )


def test_activation_requires_explicit_current_schema_before_any_CAS(successor, monkeypatch):
    s = successor.session
    plan = copy.deepcopy(s.plan)
    del plan["runtime_update"]["schema_version"]
    current = SimpleNamespace(plan=plan, close=lambda: None)
    monkeypatch.setattr(resume, "Session", lambda _: current)
    with pytest.raises(ValueError, match="CurrentSchemaRequired"):
        resume.activate(None)


@pytest.mark.parametrize(
    "fault",
    [
        "old_config_UID",
        "old_config_body",
        "old_history",
        "old_source",
        "old_seal",
        "authority",
        "CPU",
        "DB",
        "startup_map",
    ],
)
def test_partial_successor_refuses_changed_custody_before_effect(successor, fault):
    s = successor.session
    a = successor.partial.paused.a
    if fault in {"old_config_UID", "old_config_body"}:
        row = a.transport.objects[tuple(install.object_key(successor.partial.first))]
        if fault == "old_config_UID":
            row["metadata"]["uid"] = str(uuid4())
        else:
            row["data"]["config.json"] = "changed"
    elif fault == "old_history":
        with successor.partial.history.open("ab") as f:
            f.write(b"changed")
    elif fault == "old_source":
        p = Path(successor.partial.origin["directory"]) / "activation.private.json"
        with p.open("ab") as f:
            f.write(b" ")
    elif fault == "old_seal":
        put(Path(successor.partial.origin["directory"]) / "sealed.json", {})
    elif fault == "startup_map":
        a.transport.objects[tuple(install.object_key(s.plan["input_objects"][-1]))]["data"][
            "startup.py"
        ] += "\n# changed"
    elif fault == "authority":
        a.state.revoked = True
    elif fault == "CPU":
        a.state.bad_CPU = True
    else:
        a.state.busy = True
    before = a.transport.posts
    step = "pause-api" if fault not in {"CPU", "DB"} else "policy"
    if step == "policy":
        for name in core.ORDER[:2]:
            core.cas_step(s, s.directory, s.plan, name)
        before = a.transport.posts
    with pytest.raises(ValueError):
        core.cas_step(s, s.directory, s.plan, step)
    assert a.transport.posts == before


@pytest.mark.parametrize(
    "fault", ["completion", "CPU", "CRI", "DB", "DB_role", "boot", "stop_done", "sealed"]
)
def test_partial_source_requires_exact_completed_retirement(successor, fault):
    d = successor.partial.directory
    p = d / "partial-retirement-complete.json"
    v = resume.read(p)
    if fault == "completion":
        v["old_intents_and_configurations_preserved"] = False
    elif fault == "CPU":
        v["CPU_and_own_role_DB"]["CPU"]["complete_host_CPU_cgroup_censuses"][0][
            "matching_CPU_processes"
        ] = [dict(pid=1)]
    elif fault == "CRI":
        v["CPU_and_own_role_DB"]["CPU"]["CRI_runtime_ready"] = False
    elif fault == "DB":
        v["CPU_and_own_role_DB"]["DB"][0]["consumers"] = [dict(pid=1)]
    elif fault == "DB_role":
        v["CPU_and_own_role_DB"]["DB"][0]["role"] = "other"
    elif fault == "boot":
        v["CPU_and_own_role_DB"]["CPU"]["target"]["boot_id"] = str(uuid4())
    elif fault == "stop_done":
        (d / "done-pause-worker.json").unlink()
    else:
        put(Path(successor.partial.origin["directory"]) / "sealed.json", {})
    if fault not in {"stop_done", "sealed"}:
        put(p, v)
    with pytest.raises(ValueError):
        resume.partial_files(d, Path(successor.partial.origin["directory"]))


@pytest.mark.parametrize("budget", [True, False, "900", 299, 1801, -1])
def test_startup_budget_rejects_unbounded_or_untyped_value(paused, budget):
    with pytest.raises(ValueError, match="StartupBudgetInvalid"):
        core.startup_source(
            dict(parent=paused.plan["parent"], runtime_update=dict(startup_wait_seconds=budget))
        )


@pytest.mark.parametrize(
    "fault", ["startup_code", "startup_volume", "GPU", "retired_UID", "partial_target", "ambiguous"]
)
def test_partial_successor_self_rehash_cannot_expand_plan(successor, fault):
    v = copy.deepcopy(successor.plan)
    if fault == "startup_code":
        v["input_objects"][-1]["data"]["startup.py"] += "\n# arbitrary code"
    elif fault == "startup_volume":
        next(
            x
            for x in v["changes"]["pause-api"]["desired"]["template"]["spec"]["volumes"]
            if x["name"] == "startup"
        )["configMap"]["name"] = "other"
    elif fault == "GPU":
        v["changes"]["resume-api"]["desired"]["template"]["spec"]["containers"][0]["resources"][
            "limits"
        ]["nvidia.com/gpu"] = "1"
    elif fault == "retired_UID":
        v["retired_uids"][0] = str(uuid4())
    elif fault == "partial_target":
        v["partial_resume"]["retirement"]["CPU_target"]["node_uid"] = str(uuid4())
    else:
        v["maintenance_resume"] = successor.previous["maintenance_resume"]
    v["plan_sha256"] = digest({k: x for k, x in v.items() if k != "plan_sha256"})
    with pytest.raises(ValueError):
        core.validate(v)


@pytest.mark.parametrize(
    "budget,delay,expected,limit",
    [
        (None, 300, "timeout", 240),
        (900, 300, "ready", 900),
        (900, 600, "ready", 900),
        (900, 1000, "timeout", 900),
        (900, 1000, "stopped", 900),
    ],
)
def test_canonical_startup_wait_has_virtual_delay_no_child_before_projection(
    paused, monkeypatch, budget, delay, expected, limit
):
    source = core.startup_source(
        dict(
            parent=paused.plan["parent"],
            runtime_update={} if budget is None else dict(startup_wait_seconds=budget),
        )
    )
    scope = {"__name__": "TEST_bounded_startup"}
    exec(compile(source, "<TEST-canonical-startup>", "exec"), scope)
    now = [0.0]
    called = []

    class FakePath:
        def __init__(self, *_):
            pass

        def __truediv__(self, _):
            return self

        def stat(self):
            return SimpleNamespace(st_size=int(now[0] >= delay))

    class Stop:
        def wait(self, _):
            now[0] += 1
            return expected == "stopped"

    class BoundReached(Exception):
        pass

    def bound(*_, **__):
        called.append(now[0])
        raise BoundReached

    scope["Path"] = FakePath
    scope["materialize"] = bound
    scope["time"] = SimpleNamespace(monotonic=lambda: now[0])
    for name in ("POD_UID", "POD_NAME", "POD_NAMESPACE"):
        monkeypatch.setenv(name, "TEST")
    scope["subprocess"] = SimpleNamespace(Popen=lambda *_a, **_k: pytest.fail("unsealed child"))
    if expected == "stopped":
        assert scope["supervise"]("api", "source", "runtime", "projected", stop=Stop()) == 143
        assert not called
        return
    with pytest.raises(BoundReached if expected == "ready" else ValueError):
        scope["supervise"]("api", "source", "runtime", "projected", stop=Stop())
    assert bool(called) == (expected == "ready")
    assert now[0] <= limit
