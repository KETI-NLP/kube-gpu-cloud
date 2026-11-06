"""Real /tmp immutable S1 engine; Kubernetes/root/native positives are TEST.

No actual object, host unit, source, allocation, fence, release or accounting.
"""

import copy
import fcntl
import os
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import replace
from threading import Barrier
from uuid import uuid4

import pytest
from gpu_platform_agent import runtime_gpu_host_bootstrap as bootstrap
from gpu_platform_agent import runtime_gpu_host_execution as execution
from gpu_platform_agent import runtime_gpu_host_runtime as runtime
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
from gpu_platform_agent.runtime_cri_peer import ShimIdentity
from gpu_platform_agent.runtime_gpu_host_plan import GPUHostPlan
from gpu_platform_evidence import canonical
from gpu_platform_evidence.allocation_lifecycle import NodeScope
from test_nri_s1_review import pilot_target
from test_observation_ingest import registration
from test_runtime_gpu_host_execution import declaration as declaration
from test_runtime_gpu_host_execution import target as target
from test_runtime_gpu_host_install import case as case
from test_runtime_gpu_host_install import codec as codec
from test_runtime_gpu_host_install import host as host
from test_runtime_gpu_host_install import installed as installed
from test_runtime_gpu_host_startup import declaration as legacy


def inputs(tmp_path):
    value = legacy(tmp_path)
    value["manager"]["library"] = "/approved/libsystemd.so"
    _, registered = registration()
    target = pilot_target(registered)
    declared = dict(
        profile=bootstrap.PROFILE,
        target=target,
        expected_subject="TEST-operator",
        manager=value["manager"],
        daemon=value["daemon"],
        link_pin=dict(
            directory="/TEST/pin", directory_pin=dict(device=1, inode=2, owner=0, mode=0o40700)
        ),
    )
    return value | dict(
        profile=runtime.BOOTSTRAP_STARTUP_PROFILE,
        journal=dict(
            directory=value["journal"]["directory"],
            attempt_id=str(uuid4()),
            host_bootstrap=declared,
        ),
        link_pin=declared["link_pin"],
        bootstrap_credentials=dict(ca_file="/TEST/ca.pem", token_file="/TEST/operator.token"),
        execution=None,
    )


def journal_args(value):
    return dict(value["journal"], registered=None, items=None)


def plan(journal):
    scope = NodeScope(*(journal.header[k] for k in ("cluster_uid", "node_uid", "boot_id")))
    init = ShimIdentity(1, 0, 100, scope.boot_id, 0, 0, "a" * 64, "/", ((1, 2), (3, 4), (5, 6)))
    actor = replace(init, pid=os.getpid(), parent_pid=1, start_ticks=101, cgroup="/TEST/installer")
    return GPUHostPlan(
        scope, journal.header["attempt_id"], journal.header["manifest_digest"], actor, init
    )


def test_explicit_bootstrap_has_no_fake_observer_CREATE_and_retains_unknown(tmp_path):
    value = inputs(tmp_path)
    args = journal_args(value)
    writer = S1InstallJournal(**args)
    p = plan(writer)
    assert writer.header["manifest_digest"] == bootstrap.digest(value["journal"]["host_bootstrap"])
    assert writer.items == [] and writer.registered is None
    assert writer.snapshot()["created_responses"] == 0
    assert writer.begin_host_install(p.record(), "parent") == "IntentDurable"
    head = writer.host_status()["event_head"]
    writer.close()
    reader = S1InstallJournal(**args, read_only=True)
    assert reader.host_status()["event_head"] == head
    assert reader.host_status()["unknown_request_outcome"] is True
    assert reader.host_status()["observer_create_verified"] is False
    assert not any(
        reader.host_status()[k]
        for k in (
            "allocation_authority_verified",
            "physical_release_verified",
            "settlement_authorized",
        )
    )
    reader.close()
    restored = S1InstallJournal(**args)
    assert restored.begin_host_install(p.record(), "parent") == "UnknownRequestOutcome"
    with pytest.raises(ValueError):
        restored.begin_host_install(p.record(), "creator")
    assert restored.host_status()["event_head"] == head
    with pytest.raises(ValueError, match="NotObserverRollback"):
        restored.rollback_review()
    with pytest.raises(ValueError):
        restored.begin_create({"kind": "Job", "metadata": {"name": "fake"}})
    with pytest.raises(sqlite3.DatabaseError):
        restored.c.execute("UPDATE scope SET body='{}'")
    restored.close()


def test_bootstrap_readonly_missing_store_does_not_create(tmp_path):
    value = inputs(tmp_path)
    with pytest.raises(FileNotFoundError):
        S1InstallJournal(**journal_args(value), read_only=True)
    assert list((tmp_path / "install").iterdir()) == []


def test_owned_cleanup_reopens_exact_bootstrap_without_new_subject_or_source(tmp_path, monkeypatch):
    value = inputs(tmp_path)
    writer = S1InstallJournal(**runtime._journal_inputs(value))
    p = plan(writer)
    writer.begin_host_install(p.record(), "parent")
    before = writer.host_status()
    writer.close()
    monkeypatch.setattr(
        bootstrap, "OriginalGPUNodeBootstrap", lambda *_: pytest.fail("fresh admission")
    )
    retained = S1InstallJournal(**runtime._journal_inputs(value))
    assert retained.host_status() == before
    assert retained.begin_host_install(p.record(), "parent") == "UnknownRequestOutcome"
    retained.close()


@pytest.mark.parametrize("change", ["attempt", "boot", "subject", "daemon", "manager", "pin"])
def test_existing_bootstrap_cannot_be_rebound_after_restart(tmp_path, change):
    value = inputs(tmp_path)
    S1InstallJournal(**journal_args(value)).close()
    changed = copy.deepcopy(value)
    b = changed["journal"]["host_bootstrap"]
    if change == "attempt":
        changed["journal"]["attempt_id"] = str(uuid4())
    elif change == "boot":
        b["target"]["boot_id"] = str(uuid4())
    elif change == "subject":
        b["expected_subject"] = "TEST-other"
    elif change == "daemon":
        b["daemon"]["binary_sha256"] = "e" * 64
    elif change == "manager":
        b["manager"]["manager_sha256"] = "e" * 64
    else:
        b["link_pin"]["directory_pin"]["inode"] += 1
    with pytest.raises(ValueError, match="ScopeChanged"):
        S1InstallJournal(**journal_args(changed))


def test_two_original_writers_and_worker_read_view_same_engine(tmp_path):
    value = inputs(tmp_path)
    args = journal_args(value)
    writer = S1InstallJournal(**args)
    p = plan(writer)
    barrier = Barrier(2)

    def create(_):
        other = S1InstallJournal(**args)
        try:
            barrier.wait()
            return other.begin_host_install(p.record(), "parent")
        finally:
            other.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(create, range(2)))
        view = pool.submit(writer.host_read).result()
    assert sorted(results) == ["IntentDurable", "UnknownRequestOutcome"]
    assert view == writer.host_status()
    assert writer.c.execute("SELECT count(*) FROM events").fetchone()[0] == 1
    writer.close()


def test_legacy_uncompleted_observer_gate_unchanged_and_no_adoption(tmp_path):
    value = legacy(tmp_path)
    writer = S1InstallJournal(**value["journal"])
    p = plan(writer)
    with pytest.raises(ValueError, match="KubeIncomplete"):
        writer.begin_host_install(p.record(), "parent")
    writer.close()
    _, registered = registration()
    # Same old store cannot be reinterpreted even before any CREATE intents.
    declared = dict(
        profile=bootstrap.PROFILE,
        target=pilot_target(registered),
        expected_subject="TEST",
        manager=value["manager"],
        daemon=value["daemon"],
        link_pin=dict(
            directory="/TEST/pin", directory_pin=dict(device=1, inode=2, owner=0, mode=0o40700)
        ),
    )
    with pytest.raises(ValueError, match="ScopeChanged"):
        S1InstallJournal(
            value["journal"]["directory"],
            None,
            None,
            value["journal"]["attempt_id"],
            host_bootstrap=declared,
        )


@pytest.mark.parametrize(
    "change",
    [
        "empty",
        "profile",
        "extra",
        "subject",
        "bool-pin",
        "manager",
        "scope",
        "credentials",
        "mixed-items",
        "mismatch",
    ],
)
def test_bad_closed_bootstrap_before_any_writable_store(tmp_path, monkeypatch, change):
    value = inputs(tmp_path)
    b = value["journal"]["host_bootstrap"]
    if change == "empty":
        value["journal"]["host_bootstrap"] = {}
    elif change == "profile":
        b["profile"] = "legacy"
    elif change == "extra":
        b["authority"] = True
    elif change == "subject":
        b["expected_subject"] = " TEST "
    elif change == "bool-pin":
        b["link_pin"]["directory_pin"]["device"] = True
    elif change == "manager":
        b["manager"]["manager_sha256"] = "bad"
    elif change == "scope":
        b["target"]["node_uid"] = b["target"]["cluster_uid"]
    elif change == "credentials":
        value["bootstrap_credentials"]["token"] = "inline"
    elif change == "mixed-items":
        value["journal"]["items"] = []
    else:
        value["daemon"] = dict(value["daemon"], timeout=6)
    import gpu_platform_agent.nri_s1_install_journal as engine

    monkeypatch.setattr(engine, "S1InstallJournal", lambda **_: pytest.fail("writable store"))
    with pytest.raises((ValueError, TypeError)):
        runtime._configured(value, readonly=False)


def test_bootstrap_inspect_needs_no_source_token_Kube_or_host_io(tmp_path, monkeypatch):
    value = inputs(tmp_path)
    S1InstallJournal(**journal_args(value)).close()
    path = tmp_path / "install" / "s1-install.sqlite"
    before = path.read_bytes()
    monkeypatch.setattr(bootstrap, "OriginalGPUNodeBootstrap", lambda *_: pytest.fail("Kube IO"))
    reader, manager, host, params = runtime._configured(value, readonly=True)
    assert manager is host is params is None
    assert reader.host_status()["operations"] == {}
    reader.close()
    assert path.read_bytes() == before


def test_scope_revoked_before_opening_writable_store(tmp_path, monkeypatch):
    value = inputs(tmp_path)
    monkeypatch.setattr(runtime, "_link_pin_inputs", lambda *_a, **_k: {})

    def reject(*_):
        raise ValueError("TEST revoked subject")

    monkeypatch.setattr(bootstrap, "OriginalGPUNodeBootstrap", reject)
    with pytest.raises(ValueError, match="revoked"):
        runtime._configured(value, readonly=False)
    assert list((tmp_path / "install").iterdir()) == []


@pytest.fixture
def port(tmp_path, monkeypatch):
    directory = tmp_path / "bootstrap-port-inputs"
    directory.mkdir(mode=0o700)
    value = inputs(directory)
    token = directory / "operator.token"
    token.write_text("TEST-only-operator")
    token.chmod(0o600)
    value["bootstrap_credentials"]["token_file"] = str(token)
    declared = value["journal"]["host_bootstrap"]
    target = declared["target"]
    state = dict(fail=None, calls=[], cycle=0)

    def constructor(self, config):
        self.config = config
        self.target = copy.deepcopy(config.target)
        self.http = object()
        self.scope_verified = False

    def request(self, method, path, body=None, **_):
        state["calls"].append((method, path, body))
        failure = state["fail"]
        if failure == "IO":
            raise OSError("TEST response lost")
        if path.endswith("/selfsubjectreviews"):
            state["cycle"] += 1
            return {
                "apiVersion": "authentication.k8s.io/v1" if failure != "version" else "foreign/v1",
                "kind": "SelfSubjectReview" if failure != "kind" else "Status",
                "status": {
                    "userInfo": {
                        "username": "TEST-other" if failure == "subject" else "TEST-operator"
                    }
                },
            }
        if path.endswith("/selfsubjectaccessreviews"):
            if failure == "credential":
                token.write_text("TEST-changed-during-review")
            return {
                "apiVersion": "authorization.k8s.io/v1",
                "kind": "SelfSubjectAccessReview",
                "spec": {
                    "resourceAttributes": dict(
                        body["spec"]["resourceAttributes"], namespace="foreign"
                    )
                    if failure == "attributes"
                    else {
                        k: v for k, v in body["spec"]["resourceAttributes"].items() if k != "group"
                    }
                },
                "status": {
                    "allowed": failure != "rights",
                    "evaluationError": "TEST" if failure == "evaluation" else "",
                },
            }
        if path.startswith("/api/v1/namespaces/"):
            name = path.rsplit("/", 1)[1]
            key = (
                "cluster_uid"
                if name == "kube-system"
                else "system_namespace_uid"
                if name == target["system_namespace"]
                else "trial_namespace_uid"
            )
            return {
                "apiVersion": "v1",
                "kind": "Namespace" if failure != "object-kind" else "Status",
                "metadata": {
                    "name": name,
                    "uid": str(uuid4()) if failure == "UID" else target[key],
                    "deletionTimestamp": "TEST" if failure == "deleting" else None,
                },
            }
        assert method == "GET" and path == "/api/v1/nodes/" + target["node"]
        return {
            "apiVersion": "v1",
            "kind": "Node",
            "metadata": {"name": target["node"], "uid": target["node_uid"]},
            "spec": {"unschedulable": failure == "cordoned"},
            "status": {
                "nodeInfo": {
                    "bootID": str(uuid4())
                    if failure == "boot" or failure == "between" and state["cycle"] % 2 == 0
                    else target["boot_id"]
                },
                "conditions": [
                    {"type": "Ready", "status": "False" if failure == "ready" else "True"}
                ],
            },
        }

    monkeypatch.setattr(bootstrap.PilotKubernetesHTTPS, "__init__", constructor)
    monkeypatch.setattr(bootstrap.KubernetesHTTPS, "request", request)
    frame = bootstrap.OriginalGPUNodeBootstrap(declared, value["bootstrap_credentials"])
    return frame, state


def test_concrete_deny_only_port_never_creates_objects_or_caches_positive(port):
    frame, state = port
    result = frame.current()
    assert result["node_bootstrap_scope_current"] is True
    assert not any(result[k] for k in result if k != "node_bootstrap_scope_current")
    assert all(
        m == "GET" or p.endswith(("/selfsubjectreviews", "/selfsubjectaccessreviews"))
        for m, p, _ in state["calls"]
    )
    assert frame.transport.scope_verified is False
    with pytest.raises(ProtocolError):
        frame.transport.request("POST", "/api/v1/namespaces/test/pods", {})


@pytest.mark.parametrize(
    "failure",
    [
        "subject",
        "rights",
        "evaluation",
        "UID",
        "deleting",
        "boot",
        "cordoned",
        "ready",
        "between",
        "IO",
        "config",
        "declaration",
        "http",
        "http-equal",
        "fork",
        "credential",
        "version",
        "kind",
        "attributes",
        "object-kind",
    ],
)
def test_same_current_port_detects_every_revocation_and_keeps_attempt(port, failure, monkeypatch):
    frame, state = port
    pin = frame.pin
    state["fail"] = failure
    if failure == "config":
        frame.transport.config.values["server"] += "/foreign"
    elif failure == "declaration":
        frame.declared["expected_subject"] = "TEST-other"
    elif failure == "http":
        frame.transport.http = object()
    elif failure == "http-equal":

        class Equal:
            def __eq__(self, other):
                return True

        frame.transport.http = Equal()
    elif failure == "fork":
        monkeypatch.setattr(bootstrap.os, "getpid", lambda: frame.pid + 1)
    with pytest.raises((ValueError, OSError)):
        frame.current()
    assert frame.pin is pin


@pytest.mark.parametrize(
    "flag", ["--serve", "--inspect", "--serve-execution", "--inspect-execution"]
)
def test_bootstrap_not_silently_accepted_by_old_CLI(tmp_path, monkeypatch, flag):
    import gpu_platform_agent.nri_s1_pilot_admission as admission

    value = inputs(tmp_path)
    monkeypatch.setattr(admission, "_private_json", lambda *_: value)
    monkeypatch.setattr(runtime, "_configured", lambda *_a, **_k: pytest.fail("host IO"))
    assert runtime.main([flag, "/TEST/private.json"]) == 1


def test_bootstrap_full_execution_retains_original_scope_and_paths(tmp_path, declaration, target):
    value = inputs(tmp_path)
    declared = value["journal"]["host_bootstrap"]
    value["execution"] = declaration
    for k in ("cluster_uid", "node_uid", "boot_id"):
        declared["target"][k] = getattr(execution._target(declaration).scope, k)
    value["daemon"]["execution_profile"] = "rootful-cni-v1"
    result, _ = runtime._startup_inputs(value)
    assert canonical(result["execution"]) == canonical(declaration)
    value["journal"]["host_bootstrap"]["target"]["boot_id"] = str(uuid4())
    with pytest.raises(ValueError):
        runtime._startup_inputs(value)


@pytest.fixture
def bootstrap_host(port, monkeypatch, request):
    """Reuse original installer/PID1 fixture, no new fake host implementation."""
    import test_runtime_gpu_host_install as original_fixture
    from gpu_platform_agent import incident_native_retirement
    from gpu_platform_agent import runtime_gpu_host_install as installer

    frame, state = port
    real_constructor = installer.OriginalGPUHostInstaller.__init__

    def journal(directory, _registered, _items, attempt):
        return S1InstallJournal(directory, None, None, attempt, host_bootstrap=frame.declared)

    def constructor(self, journal, manager, **kw):
        real_constructor(self, journal, manager, bootstrap=frame, **kw)

    @contextmanager
    def token_opened(path, *, directory):
        assert not directory and path == frame.transport.config["token_file"]
        original = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
        try:
            # Original PID1 TEST fixture projects one old low directory FD;
            # do not let that projection reinterpret this real token file.
            fd = fcntl.fcntl(original, fcntl.F_DUPFD_CLOEXEC, 256)
        finally:
            os.close(original)
        try:
            yield fd
        finally:
            os.close(fd)

    monkeypatch.setattr(original_fixture, "S1InstallJournal", journal)
    monkeypatch.setattr(installer.OriginalGPUHostInstaller, "__init__", constructor)
    monkeypatch.setattr(bootstrap, "opened", token_opened)  # TEST root namespace projection only.
    host = request.getfixturevalue("host")

    @contextmanager
    def retirement_opened(path, *, directory):
        # The original host fixture globally projects uid0 and one low FD.
        # Keep this real private S1 directory outside that TEST projection;
        # the production component still walks every ancestor without symlinks.
        assert directory and path == str(host.journal.directory)
        original = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            fd = fcntl.fcntl(original, fcntl.F_DUPFD_CLOEXEC, 256)
        finally:
            os.close(original)
        try:
            yield fd
        finally:
            os.close(fd)

    monkeypatch.setattr(incident_native_retirement, "opened", retirement_opened)
    return host, frame, state


def test_same_original_installer_bootstraps_without_canary_CREATE(bootstrap_host):
    s, frame, _ = bootstrap_host
    assert s.journal.items == [] and s.owner.bootstrap is frame
    assert s.owner.install("parent")["native_invoked"] is True
    assert s.owner.install("creator")["native_invoked"] is True
    assert s.owner.install("creator")["native_invoked"] is False
    assert s.journal.snapshot()["created_responses"] == 0
    assert s.journal.host_status()["observer_create_verified"] is False
    assert len(s.controls["starts"]) == 2


@pytest.mark.parametrize("stage", ["before-parent", "after-parent"])
def test_bootstrap_revocation_never_retries_or_discards_original_host(bootstrap_host, stage):
    s, frame, state = bootstrap_host
    if stage != "before-parent":
        s.owner.install("parent")
    previous = s.journal.host_status()
    state["fail"] = "rights"
    with pytest.raises(ValueError):
        s.owner.install("parent" if stage == "before-parent" else "creator")
    assert s.journal.host_status() == previous
    assert s.owner.bootstrap is frame
    assert (
        len(s.controls["starts"])
        == {"before-parent": 0, "after-parent": 1, "after-creator": 2}[stage]
    )


def test_bootstrap_original_unit_response_loss_remains_unknown(bootstrap_host):
    s, _, _ = bootstrap_host
    s.controls["loss"] = "parent"
    with pytest.raises(ValueError, match="SystemdPrivateManagerRejected"):
        s.owner.install("parent")
    previous = s.journal.host_status()
    assert previous["unknown_request_outcome"] is True
    s.controls["loss"] = None
    with pytest.raises(ValueError):
        s.owner.install("parent")
    assert s.journal.host_status() == previous
    assert len(s.controls["starts"]) == 1


def test_new_host_permission_revoked_after_effect_still_records_original_response(
    bootstrap_host, monkeypatch
):
    s, _, state = bootstrap_host
    original = s.manager._start_gpu_host_unit

    def effect(role):
        result = original(role)
        state["fail"] = "rights"
        return result

    monkeypatch.setattr(s.manager, "_start_gpu_host_unit", effect)
    assert s.owner.install("parent")["native_invoked"] is True
    assert s.journal.host_status()["operations"]["parent"]["response"] is not None
    assert not s.journal.host_status()["unknown_request_outcome"]
    assert s.owner.install("parent")["native_invoked"] is False  # Metadata, not new permission.
    previous = s.journal.host_status()
    with pytest.raises(ValueError):
        s.owner.install("creator")  # NEW effect still requires current scope/subject/access.
    assert s.journal.host_status() == previous
    assert len(s.controls["starts"]) == 1


def test_known_host_readback_and_close_are_not_new_bootstrap_permission(bootstrap_host):
    s, _, state = bootstrap_host
    s.owner.install("parent")
    s.owner.install("creator")
    state["fail"] = "IO"
    assert s.owner.inspect_known("creator")["native_invoked"] is False
    assert s.owner.install("creator")["native_invoked"] is False
    assert len(s.controls["starts"]) == 2
    s.owner.close()


def test_explicit_bootstrap_CLI_inspects_same_immutable_store_without_credentials(tmp_path, capsys):
    value = inputs(tmp_path)
    S1InstallJournal(**journal_args(value)).close()
    private = tmp_path / "startup.json"
    private.write_bytes(canonical(value))
    private.chmod(0o600)
    assert runtime.main(["--inspect-bootstrap", str(private)]) == 0
    import json

    report = json.loads(capsys.readouterr().out)
    assert report["node_bootstrap_only"] is True
    assert report["observer_create_verified"] is False
    assert report["operations"] == {}


@pytest.mark.parametrize("execution_mode", [False, True])
def test_bootstrap_serve_same_frame_order_and_separate_owned_stop(
    tmp_path, declaration, execution_mode, monkeypatch, capsys
):
    """TEST CLI lifecycle ordering only, not native or revocation positives."""
    from types import SimpleNamespace

    import gpu_platform_agent.nri_s1_pilot_admission as admission

    value = inputs(tmp_path)
    if execution_mode:
        value["execution"] = declaration
        t = execution._target(declaration)
        for k in ("cluster_uid", "node_uid", "boot_id"):
            value["journal"]["host_bootstrap"]["target"][k] = getattr(t.scope, k)
        value["daemon"]["execution_profile"] = "rootful-cni-v1"
    events = []
    monkeypatch.setattr(admission, "_private_json", lambda *_: value)

    def resource(name):
        return SimpleNamespace(close=lambda: events.append(name + ".close"))

    monkeypatch.setattr(
        runtime,
        "_configured",
        lambda *_a, **_k: (resource("journal"), resource("manager"), resource("host"), {}),
    )

    class Runtime:
        def __init__(self, *_a, **_k):
            self.execution = None
            events.append("runtime.construct")

        def start(self, **_):
            events.append("runtime.start")

        def status(self):
            return {"TEST_metadata": True}

        def stop(self):
            events.append("runtime.owned-stop")

        def close(self):
            events.append("runtime.close")

    class Execution:
        def __init__(self, original, declared):
            original.execution = self
            self.closed = False
            self.drained = False
            events.append("execution.construct")

        def start(self):
            events.append("execution.start")

        def status(self):
            return {"TEST_routing": True}

        def drain_observation(self):
            if not self.drained:
                events.append("observation.drain")
                self.drained = True

        def close(self):
            self.drain_observation()
            self.closed = True
            events.append("execution.close")

    monkeypatch.setattr(runtime, "OriginalGPUHostRuntime", Runtime)
    monkeypatch.setattr(execution, "OriginalGPUHostExecution", Execution)
    monkeypatch.setattr(runtime.threading, "Event", lambda: SimpleNamespace(wait=lambda *_: True))
    assert runtime.main(["--serve-bootstrap", "/TEST/private.json"]) == 0
    assert "runtime.owned-stop" in events
    if execution_mode:
        assert events.count("observation.drain") == 1
        assert events.index("observation.drain") < events.index("execution.close")
        assert (
            events.index("execution.construct")
            < events.index("runtime.start")
            < events.index("execution.start")
        )
        assert events.index("execution.close") < events.index("runtime.owned-stop")
    else:
        assert not any(e.startswith("execution.") for e in events)
    assert events[-3:] == ["host.close", "manager.close", "journal.close"]
    assert "TEST_metadata" in capsys.readouterr().out


def test_credential_rotation_between_polls_is_not_a_cached_subject(port):
    frame, state = port
    from pathlib import Path

    token = Path(frame.transport.config["token_file"])
    token.write_text("TEST-new-credential-between-polls")
    previous = state["cycle"]
    assert frame.current()["node_bootstrap_scope_current"] is True
    assert state["cycle"] == previous + 2
    assert frame.credential_pin is None


@pytest.mark.parametrize("change", ["public", "missing", "empty", "symlink", "hardlink"])
def test_current_token_file_boundary_is_not_bypassed_by_previous_positive(port, change):
    from pathlib import Path

    frame, _ = port
    token = Path(frame.transport.config["token_file"])
    if change == "public":
        token.chmod(0o644)
    elif change == "empty":
        token.write_text("")
    elif change == "missing":
        token.rename(token.with_suffix(".preserved"))
    elif change == "symlink":
        original = token.with_suffix(".preserved")
        token.rename(original)
        token.symlink_to(original)
    else:
        os.link(token, token.with_suffix(".link"))
    with pytest.raises((ValueError, OSError)):
        frame.current()
    assert frame.credential_pin is None
