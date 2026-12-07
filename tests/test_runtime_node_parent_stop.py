"""Real temporary S1/files/CAS; root/PID1/unit/cgroup/job positives are TEST."""

import copy
import hashlib
import json
import os
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import asdict, replace
from types import SimpleNamespace

import pytest
from gpu_platform_agent import incident_host_session_stop as host_session
from gpu_platform_agent import incident_native_retirement as retirement
from gpu_platform_agent import runtime_gpu_host_runtime as runtime
from gpu_platform_agent import runtime_node_parent_stop as module
from gpu_platform_agent import runtime_sandbox_kernel as kernel
from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
from gpu_platform_agent.runtime_gpu_host_plan import GPUHostRecoveryPlan
from gpu_platform_agent.systemd_private_manager import PrivateSystemdManager
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import incident_host_only_closure as teardown
from gpu_platform_evidence import incident_pre_native_closure as closure
from test_runtime_gpu_host_bootstrap import inputs, journal_args, plan


@pytest.fixture(
    params=[
        (profile, termination)
        for profile in ("metadata-only-v1", "rootful-cni-v1", "rootful-native-images-v1")
        for termination in ("original-exit0", "recorded-creator-stop")
    ]
)
def ready(tmp_path, monkeypatch, request):
    value = inputs(tmp_path)
    value["daemon"]["execution_profile"], termination = request.param
    j = S1InstallJournal(**journal_args(value))
    p = plan(j)
    group = kernel.CgroupIdentity(17, 19, 0, 0, 0o40755)
    for role in ("parent", "creator"):
        response = dict(
            unit=p.unit(role),
            invocation=("1" if role == "parent" else "2") * 32,
            cgroup=p.group(role),
            cgroup_identity=asdict(group),
        )
        if role == "creator":
            response["controller"] = json.loads(
                canonical(asdict(replace(p.controller, cgroup=p.group(role))))
            )
        j.begin_host_install(p.record(), role)
        j.record_host_response(p.record(), role, response)
    request = value["daemon"]
    daemon = replace(
        p.controller,
        pid=p.controller.pid + 100,
        parent_pid=p.controller.pid,
        cgroup=p.group("creator"),
        executable_sha256=request["binary_sha256"],
    )
    for phase, answer in [
        ("HostDaemonIntent", None),
        ("HostDaemonKnown", dict(daemon=asdict(daemon))),
    ]:
        j.host_daemon_event(p.record(), request, phase, answer)
    actor = replace(p.controller, start_ticks=200, cgroup="/TEST/external")
    if termination == "original-exit0":
        for phase, answer in [
            ("HostDaemonStopIntent", None),
            ("HostDaemonExited", dict(exit_code=0)),
        ]:
            j.host_daemon_event(p.record(), request, phase, answer)
    else:
        job = "/org/freedesktop/systemd1/job/901"
        for phase, answer in [
            ("HostCreatorStopIntent", None),
            ("HostCreatorStopJob", dict(job=job)),
            (
                "HostCreatorStopResult",
                dict(id=901, job=job, unit=p.creator_unit, result="done"),
            ),
        ]:
            j.host_creator_stop_event(p.record(), asdict(actor), phase, answer)
    manager = object.__new__(PrivateSystemdManager)
    manager.plan = GPUHostRecoveryPlan(p, actor)
    manager._boot = lambda: None
    controls = dict(
        dispatched=0,
        subscribed=0,
        result="done",
        reply_loss=False,
        result_loss=False,
        invocation="1" * 32,
        missing=False,
        hook=lambda: None,
    )
    job = "/org/freedesktop/systemd1/job/900"
    original_call = PrivateSystemdManager.__call__

    def call(self, argv):
        if self is not manager:
            return original_call(self, argv)
        controls["hook"]()
        if "GetUnit" in argv:
            assert argv[-1] == p.parent_unit
            if controls["missing"]:
                raise ValueError("TEST unit absent")
            return canonical(dict(type="o", data=["/org/freedesktop/systemd1/unit/TESTparent"]))
        signature, v = dict(
            Id=("s", p.parent_unit),
            Description=("s", p.description("parent")),
            InvocationID=("ay", list(bytes.fromhex(controls["invocation"]))),
            ActiveState=("s", "active"),
            SubState=("s", "active"),
            ControlGroup=("s", p.group("parent")),
        )[argv[-1]]
        return canonical(dict(type=signature, data=v))

    def watch(*, role):
        assert role == "parent"
        controls["subscribed"] += 1

    def dispatch():
        assert controls["subscribed"] == 1
        assert j.host_status()["operations"][module.KEY]["response"] is None
        controls["dispatched"] += 1
        if controls["reply_loss"]:
            raise OSError("TEST original accepted reply lost")
        return job

    def result(kept, *, timeout):
        assert kept == job and timeout > 0
        if controls["result_loss"]:
            raise TimeoutError("TEST original JobRemoved delayed")
        return dict(id=900, job=job, unit=p.parent_unit, result=controls["result"])

    cgroup = tmp_path / "TEST-cgroup"
    cgroup.mkdir()
    events = cgroup / "cgroup.events"
    events.write_bytes(b"populated 0\nfrozen 0\n")

    @contextmanager
    def opened(path, *, directory):
        assert directory and path == "/sys/fs/cgroup" + p.group("parent")
        fd = os.open(cgroup, os.O_RDONLY | os.O_DIRECTORY)
        try:
            yield fd
        finally:
            os.close(fd)

    monkeypatch.setattr(PrivateSystemdManager, "__call__", call)
    monkeypatch.setattr(kernel, "opened", opened)
    monkeypatch.setattr(kernel.CgroupIdentity, "read", lambda fd: group)
    manager._watch_gpu_host_stop = watch
    manager._stop_gpu_host_parent = dispatch
    manager._gpu_host_stop_result = result
    owner = module.OriginalNodeParentStop(j, manager)
    try:
        yield SimpleNamespace(
            journal=j,
            plan=p,
            manager=manager,
            owner=owner,
            controls=controls,
            events=events,
            actor=actor,
            value=value,
            termination=termination,
        )
    finally:
        owner.close()
        j.close()


def test_exact_empty_node_parent_job_same_S1_not_GPU_return_and_readonly_restart(ready):
    s = ready
    before = s.journal.host_status()["operations"]
    result = s.owner.stop()
    assert result["node_parent_stop_job_done"] and s.controls["dispatched"] == 1
    assert not any(
        result[k]
        for k in (
            "GPU_parent_cleanup",
            "root_detached",
            "allocation_authority_verified",
            "physical_release_verified",
            "settlement_authorized",
        )
    )
    assert {
        k: v for k, v in s.journal.host_status()["operations"].items() if k != module.KEY
    } == before
    s.controls["missing"] = True
    fresh = module.OriginalNodeParentStop(s.journal, s.manager)
    try:
        assert not fresh.stop()["stop_dispatched"]
        assert s.controls["dispatched"] == 1
    finally:
        fresh.close()
    reader = S1InstallJournal(**journal_args(s.value), read_only=True)
    try:
        assert reader.host_status() == s.journal.host_status()
        assert not reader.host_status()["unknown_request_outcome"]
    finally:
        reader.close()


def test_host_session_requires_the_exact_completed_original_parent_stop(ready):
    s = ready
    reader = S1InstallJournal(**journal_args(s.value), read_only=True)
    try:
        original_head = reader.host_status()["event_head"]
        with pytest.raises(ValueError):
            host_session.checked_history(reader, original_head)
        s.owner.stop()
        current_head = reader.host_status()["event_head"]
        with pytest.raises(ValueError):
            host_session.checked_history(reader, original_head)
        with pytest.raises(ValueError):
            host_session.checked_history(s.journal, current_head)
        receipt = host_session.checked_history(reader, current_head)
        assert receipt["response"]["job"] == receipt["job"]
        assert receipt["response"]["result"] == "done"
    finally:
        reader.close()


def test_central_host_only_replay_on_original_s1(ready):
    if ready.termination != "original-exit0":
        pytest.skip("the creator-stop profile is outside the closed 11-event profile")
    result = ready.owner.stop()
    raw = (ready.journal.directory / "s1-install.sqlite").read_bytes()
    scope, events = closure.read_store(raw, host_history=True)
    head = ready.journal.host_status()["event_head"]
    assert teardown.replay(events, scope, head) == result["job"]
    prefix = events[:5]
    parent, creator = teardown.unanswered_daemon(prefix, scope, prefix[-1][3])
    assert parent == events[1][1]["response"]
    assert creator == events[3][1]["response"]
    with pytest.raises(ValueError):
        teardown.unanswered_daemon(events[:6], scope, events[5][3])
    with pytest.raises(ValueError):
        teardown.unanswered_daemon(prefix, scope, head)
    seq, body, previous, _ = prefix[-1]
    forged = dict(body, response={"exit_code": 0})
    forged_head = digest({"body": forged, "previous_hash": previous})
    with pytest.raises(ValueError):
        teardown.unanswered_daemon(
            [*prefix[:-1], (seq, forged, previous, forged_head)], scope, forged_head
        )
    state = dict(
        event_head=prefix[-1][3],
        unknown_request_outcome=True,
        operations={
            "parent": {"response": parent},
            "creator": {"response": creator},
            "daemon": {"response": None},
        },
    )
    marker = {"S1_head": prefix[-1][3]}
    assert not retirement.state_matches(state, marker)
    assert retirement.state_matches(state, marker, interrupted=True)
    with pytest.raises(ValueError):
        closure.header(raw)
    for index, key, changed in (
        (4, "phase", "HostCRIIntent"),
        (7, "response", {"exit_code": 9}),
        (10, "response", dict(result["job"], result="timeout")),
    ):
        forged = [copy.deepcopy(row[1]) for row in events]
        forged[index][key] = changed
        replayed = []
        prev = "0" * 64
        for seq, body in enumerate(forged, 1):
            tail = digest({"body": body, "previous_hash": prev})
            replayed.append((seq, body, prev, tail))
            prev = tail
        with pytest.raises(ValueError):
            teardown.replay(replayed, scope, prev)


def test_host_session_preservation_keeps_bytes_and_rejects_changed_handles(tmp_path, monkeypatch):
    original = b"SQLite format 3\x00original"
    path = tmp_path / "s1-install.sqlite"
    path.write_bytes(original)
    path.chmod(0o600)
    intent = {
        "boot_id": "test-boot",
        "native_attempt_id": "test-attempt",
        "S1_head": "a" * 64,
        "S1_metadata_sha256": hashlib.sha256(original).hexdigest(),
    }
    worker = SimpleNamespace(original=SimpleNamespace(sha256="b" * 64))
    inventory = [{"fd": 32, "inode": 42, "kind": "pidfd"}]
    monkeypatch.setattr(host_session, "handle_inventory", lambda _: copy.deepcopy(inventory))
    with host_session.opened(str(tmp_path), directory=True) as directory:
        host_session.route.save_at(directory, host_session.INTENT, canonical(intent))
        result = host_session.preserve_evidence(directory, worker, intent, lambda: None)
        assert result["preserved"] and not result["stop_dispatched"]
        assert host_session.preserve_evidence(directory, worker, intent, lambda: None) == result
        inventory[0]["inode"] += 1
        with pytest.raises(ValueError):
            host_session.preserve_evidence(directory, worker, intent, lambda: None)
    assert path.read_bytes() == (tmp_path / host_session.PRESERVED_S1).read_bytes() == original
    manifest = json.loads((tmp_path / host_session.PRESERVED_HANDLES).read_bytes())
    assert manifest["handles"][0]["inode"] == 42 and not manifest["settlement_authorized"]


@pytest.mark.parametrize(
    "raw",
    [
        b"populated 1\n",
        b"frozen 0\n",
        b"populated 0\npopulated 0\n",
        b"populated 0",
        b"populated 0 extra\n",
        b"x" * 4097,
    ],
)
def test_nonempty_or_bad_kernel_current_never_intent_or_stop(ready, raw):
    s = ready
    head = s.journal.host_status()["event_head"]
    s.events.write_bytes(raw)
    with pytest.raises(ValueError):
        s.owner.stop()
    assert s.controls["dispatched"] == 0 and s.journal.host_status()["event_head"] == head


def test_population_after_last_PID1_read_rejected(ready):
    s = ready
    s.controls["hook"] = lambda: s.events.write_bytes(b"populated 1\n")
    with pytest.raises(ValueError):
        s.owner.stop()
    assert s.controls["dispatched"] == 0


def test_population_after_durable_intent_preserves_unknown_without_dispatch(ready):
    s = ready

    def changed():
        if module.KEY in s.journal.host_status()["operations"]:
            s.events.write_bytes(b"populated 1\n")

    s.controls["hook"] = changed
    with pytest.raises(ValueError):
        s.owner.stop()
    assert s.controls["dispatched"] == 0 and s.journal.host_status()["unknown_request_outcome"]
    s.controls["hook"] = lambda: None
    s.events.write_bytes(b"populated 0\n")
    with pytest.raises(ValueError):
        s.owner.stop()
    assert s.controls["dispatched"] == 0


@pytest.mark.parametrize("bad", ["invocation", "missing"])
def test_foreign_generation_or_missing_parent_never_adopted(ready, bad):
    s = ready
    s.controls[bad] = "f" * 32 if bad == "invocation" else True
    with pytest.raises(ValueError):
        s.owner.stop()
    assert s.controls["dispatched"] == 0 and module.KEY not in s.journal.host_status()["operations"]


@pytest.mark.parametrize("result", ["failed", "timeout", "canceled", "dependency", "skipped"])
def test_negative_original_job_terminal_not_success_and_no_resignal(ready, result):
    s = ready
    s.controls["result"] = result
    first = s.owner.stop()
    assert first["node_parent_stop_job_terminal"] and not first["node_parent_stop_job_done"]
    assert not s.owner.stop()["stop_dispatched"] and s.controls["dispatched"] == 1
    assert not first["physical_release_verified"] and not first["settlement_authorized"]


@pytest.mark.parametrize("loss", ["reply_loss", "result_loss"])
def test_unknown_no_new_session_adoption_or_repeat_and_same_listener_delayed_result(ready, loss):
    s = ready
    s.controls[loss] = True
    with pytest.raises((OSError, TimeoutError)):
        s.owner.stop()
    assert s.journal.host_status()["unknown_request_outcome"] and s.controls["dispatched"] == 1
    fresh = module.OriginalNodeParentStop(s.journal, s.manager)
    try:
        with pytest.raises(ValueError):
            fresh.stop()
    finally:
        fresh.close()
    s.controls[loss] = False
    if loss == "result_loss":
        assert s.owner.stop()["node_parent_stop_job_done"]
    else:
        with pytest.raises(ValueError):
            s.owner.stop()
    assert s.controls["dispatched"] == 1


@pytest.mark.parametrize(
    "bad",
    [
        "legacy",
        "profile",
        "request",
        "live",
        "nonzero",
        "unknown",
        "GPU",
        "sandbox",
        "stop",
        "root",
    ],
)
def test_metadata_cleanup_never_accepts_GPU_or_other_lifecycle(ready, bad):
    s = ready
    host, header = (
        copy.deepcopy(s.journal.host_status()["operations"]),
        copy.deepcopy(s.journal.header),
    )
    if bad == "legacy":
        del header["host_bootstrap"]
    elif bad == "profile":
        header["host_bootstrap"]["daemon"]["execution_profile"] = "unapproved-v1"
    elif bad == "request":
        host["daemon"]["request"]["execution_profile"] = (
            "rootful-cni-v1"
            if host["daemon"]["request"]["execution_profile"] == "metadata-only-v1"
            else "metadata-only-v1"
        )
    elif bad == "live":
        if s.termination == "original-exit0":
            host["daemon"]["exited"] = False
        else:
            host["creator_stop"]["response"] = None
    elif bad == "nonzero":
        if s.termination == "original-exit0":
            host["daemon"]["exit_code"] = 1
        else:
            host["creator_stop"]["response"]["result"] = "failed"
    elif bad == "unknown":
        host["daemon"]["response"] = None
    else:
        host[
            {
                "GPU": "gpu_references",
                "sandbox": "sandbox_reference",
                "stop": "creator_stop",
                "root": "root_detach",
            }[bad]
        ] = {}
    with pytest.raises(ValueError):
        module.prerequisites(host, header)


def test_CAS_16_cleanup_intent_writers_one_winner_retains_unknown(ready):
    s = ready

    def write(_):
        return s.journal.host_node_parent_stop_event(
            s.plan.record(), asdict(s.actor), "NodeParentStopIntent"
        )

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(write, range(16)))
    assert results.count("IntentDurable") == 1 and results.count("UnknownRequestOutcome") == 15
    assert s.journal.host_status()["unknown_request_outcome"] and s.controls["dispatched"] == 0


@pytest.mark.parametrize(
    "bad",
    [
        "no-job",
        "wrong-job",
        "wrong-unit",
        "wrong-id",
        "wrong-plan",
        "wrong-actor",
        "failed",
        "timeout",
        "canceled",
        "dependency",
        "skipped",
        "daemon-stop",
        "daemon-exit",
        "stop-origin",
    ],
)
def test_recorded_creator_stop_is_exact_done_not_invented_daemon_exit(ready, bad):
    s = ready
    host = copy.deepcopy(s.journal.host_status()["operations"])
    if "creator_stop" not in host:
        host["creator_stop"] = dict(
            plan=s.plan.record(),
            operator=asdict(s.actor),
            job="/org/freedesktop/systemd1/job/901",
            response=dict(
                id=901,
                job="/org/freedesktop/systemd1/job/901",
                unit=s.plan.creator_unit,
                result="done",
            ),
        )
        host["daemon"].update(stop_requested=False, exited=False, exit_code=None, stop_origin=None)
    module.prerequisites(host, s.journal.header)
    stopped = host["creator_stop"]
    if bad == "no-job":
        stopped["job"] = None
    elif bad == "wrong-job":
        stopped["job"] = "/org/freedesktop/systemd1/job/902"
    elif bad == "wrong-unit":
        stopped["response"]["unit"] = s.plan.parent_unit
    elif bad == "wrong-id":
        stopped["response"]["id"] = 902
    elif bad == "wrong-plan":
        stopped["plan"]["attempt_id"] = "00000000-0000-0000-0000-000000000002"
    elif bad == "wrong-actor":
        stopped["operator"]["uid"] = 1000
    elif bad == "daemon-stop":
        host["daemon"]["stop_requested"] = True
    elif bad == "daemon-exit":
        host["daemon"].update(exited=True, exit_code=0)
    elif bad == "stop-origin":
        host["daemon"]["stop_origin"] = dict(origin_pid=1, pidfd_inode=2)
    else:
        stopped["response"]["result"] = bad
    with pytest.raises(ValueError):
        module.prerequisites(host, s.journal.header)
    assert s.controls["dispatched"] == 0


@pytest.mark.parametrize("stage", sorted(runtime.STARTUP_STAGES))
def test_closed_stage_diagnostic_never_exception_or_authority(stage):
    assert runtime.startup_diagnostic(stage) == dict(
        event="RuntimeGPUHostStartupDiagnostic", stage=stage, authority=False
    )
    with pytest.raises(ValueError):
        runtime.startup_diagnostic(stage + " secret credential")


@pytest.mark.parametrize("stage", ["owner", "admission", "bind-admission", "current"])
def test_CLI_retains_closed_postKnown_failure_stage_before_owned_abort_without_secret(
    stage, monkeypatch, capfd
):
    from gpu_platform_agent import nri_s1_pilot_admission

    value = dict(profile=runtime.BOOTSTRAP_STARTUP_PROFILE, execution=None)
    monkeypatch.setattr(nri_s1_pilot_admission, "_private_json", lambda *_: value)
    monkeypatch.setattr(runtime, "_startup_inputs", lambda _: (value, {}))
    monkeypatch.setattr(
        runtime,
        "_configured",
        lambda *_, **__: (SimpleNamespace(close=lambda: None), None, None, {}),
    )

    class TESTRejectedRuntime:
        def __init__(self, *_, **__):
            self.startup_stage, self.execution, self.process = stage, None, None

        def start(self, **_):
            raise ValueError("TEST token/password deliberately not printable")

    monkeypatch.setattr(runtime, "OriginalGPUHostRuntime", TESTRejectedRuntime)
    assert runtime.main(["--serve-bootstrap", "/TEST/startup.json"]) == 1
    rows = capfd.readouterr()
    assert not rows.out and "token/password" not in rows.err
    diagnostic, generic = rows.err.splitlines()
    assert json.loads(diagnostic) == runtime.startup_diagnostic(stage)
    assert generic == "RuntimeGPUHostStartupUnavailable"
