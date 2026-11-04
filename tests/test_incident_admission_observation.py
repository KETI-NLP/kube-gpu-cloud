"""Synthetic current-admission cuts, never GPU/host/settlement authority."""

import copy
import json
import subprocess
from types import SimpleNamespace
from uuid import UUID

import pytest
from gpu_platform_contracts.serving_incidents import PROFILE, pending_authority
from gpu_platform_evidence import canonical, digest
from test_pilot_maintenance_admission import Runner

from scripts import inspect_incident_admission as observe
from scripts import pilot_maintenance_admission as guard
from scripts.install_release_pilot_bundle import object_key


def uid(number):
    return str(UUID(int=number))


class Remote:
    """Explicit TEST port: no Kubernetes, credentials, GPU, DB or writes."""

    def __init__(self, plan, target, pins):
        self.objects, self.calls = {}, []
        self.allowed, self.closed, self.after_probe = True, False, lambda: None
        for desired, pin in zip(plan["objects"], pins, strict=True):
            live = copy.deepcopy(desired)
            live["metadata"].update(uid=pin, generation=1, resourceVersion="41")
            if live["kind"] == "ValidatingAdmissionPolicy":
                live["status"] = dict(
                    observedGeneration=1, typeChecking=dict(expressionWarnings=[])
                )
            self.objects[tuple(object_key(live))] = live
        ref = target["namespace"]
        self.objects["/api/v1/namespaces/" + ref["name"]] = dict(
            apiVersion="v1", kind="Namespace", metadata=copy.deepcopy(ref)
        )
        for node in target["nodes"]:
            self.objects["/api/v1/nodes/" + node["name"]] = dict(
                apiVersion="v1",
                kind="Node",
                metadata=dict(name=node["name"], uid=node["uid"]),
                status=dict(
                    nodeInfo=dict(bootID=uid(30 + node["rank"]), architecture=node["architecture"])
                ),
            )

    def guard(self, events):
        self.calls.append(("guard",))
        if not self.allowed:
            raise ValueError("TEST credential revoked")

    def get(self, key):
        self.calls.append(("get", key))
        return copy.deepcopy(self.objects[key if isinstance(key, str) else tuple(key)])

    def probe(self, namespace, image, mode):
        self.calls.append(("probe", namespace, image, mode))
        self.after_probe()
        return dict(
            mode=mode, dry_run_accepted=False, maintenance_denial=True, actual_Pod_created=False
        )

    def close(self):
        self.closed = True


@pytest.fixture
def case():
    target = dict(
        profile=PROFILE,
        namespace=dict(name="test-incident", uid=uid(6)),
        deployment_id=uid(1),
        group_id=uid(2),
        attempt_id=uid(3),
        lws_uid=uid(4),
        cluster_uid=uid(5),
        nodes=[
            dict(name="test-x86", uid=uid(10), rank=0, architecture="amd64"),
            dict(name="test-arm", uid=uid(11), rank=1, architecture="arm64"),
        ],
    )
    incident = dict(target=target, plan_sha256=digest(target), **pending_authority())
    plan = guard.build(uid(5), "TEST-observer", {"test-incident": uid(6)}, uid(7), "scoped")
    pins = [uid(8), uid(9)]
    remote = Remote(plan, target, pins)
    return SimpleNamespace(incident=incident, plan=plan, pins=pins, remote=remote)


def collect(c, **kwargs):
    return observe.collect(
        c.remote, c.plan, c.pins, c.incident, "invalid.local/test:dryrun", **kwargs
    )


def policy(c):
    return c.remote.objects[tuple(object_key(c.plan["objects"][0]))]


def test_endpoint_cut_and_two_denials_are_observation_only_without_creator_journal(case):
    before = copy.deepcopy(case.remote.objects)
    value = collect(case)
    assert value["profile"] == observe.OBSERVATION
    assert value["incident_plan_sha256"] == case.incident["plan_sha256"]
    assert value["namespace"] == "test-incident"
    assert value["observation"]["namespace_uid"] == uid(6)
    assert [p["mode"] for p in value["probes"]] == ["gpu", "scoped"]
    assert [n["boot_id"] for n in value["observation"]["nodes"]] == [uid(30), uid(31)]
    assert value["admission_denial_observed"] is True
    assert all(value[k] is False for k in pending_authority())
    assert all(
        value[k] is False
        for k in (
            "host_fence_verified",
            "creation_history_verified",
            "central_plan_current_verified",
        )
    )
    assert value["observed_start"] <= value["observed_end"]
    assert 0 <= value["observation_seconds"] <= 120
    assert case.remote.objects == before
    assert "TEST-observer" not in canonical(value).decode()
    assert {call[0] for call in case.remote.calls} == {"get", "guard", "probe"}


@pytest.mark.parametrize(
    "fault",
    [
        "policy-uid",
        "binding-uid",
        "rv",
        "spec",
        "selector",
        "warnings",
        "unchecked",
        "deleting",
        "namespace-uid",
        "namespace-delete",
        "node-uid",
        "node-boot",
        "node-architecture",
        "node-delete",
        "authority",
        "plan",
        "incident",
        "pins",
    ],
)
def test_mid_probe_drift_revocation_or_argument_change_cannot_finish(case, fault):
    def mutate():
        p = policy(case)
        node = case.remote.objects["/api/v1/nodes/test-x86"]
        ns = case.remote.objects["/api/v1/namespaces/test-incident"]
        if fault == "policy-uid":
            p["metadata"]["uid"] = uid(99)
        elif fault == "binding-uid":
            key = tuple(object_key(case.plan["objects"][1]))
            case.remote.objects[key]["metadata"]["uid"] = uid(99)
        elif fault == "rv":
            p["metadata"]["resourceVersion"] = "42"
        elif fault == "spec":
            p["spec"]["failurePolicy"] = "Ignore"
        elif fault == "selector":
            p["spec"]["matchConstraints"]["namespaceSelector"] = {"matchLabels": {"a": "b"}}
        elif fault == "warnings":
            p["status"]["typeChecking"]["expressionWarnings"] = [{"warning": "TEST"}]
        elif fault == "unchecked":
            p["status"]["observedGeneration"] = 0
        elif fault == "deleting":
            p["metadata"]["deletionTimestamp"] = "TEST-deleting"
        elif fault == "namespace-uid":
            ns["metadata"]["uid"] = uid(99)
        elif fault == "namespace-delete":
            ns["metadata"]["deletionTimestamp"] = "TEST-deleting"
        elif fault == "node-uid":
            node["metadata"]["uid"] = uid(99)
        elif fault == "node-boot":
            node["status"]["nodeInfo"]["bootID"] = uid(99)
        elif fault == "node-architecture":
            node["status"]["nodeInfo"]["architecture"] = "arm64"
        elif fault == "node-delete":
            node["metadata"]["deletionTimestamp"] = "TEST-deleting"
        elif fault == "authority":
            case.remote.allowed = False
        elif fault == "plan":
            case.plan["expected_subject"] = "TEST-foreign"
        elif fault == "incident":
            case.incident["target"]["attempt_id"] = uid(99)
        else:
            case.pins[0] = uid(99)

    case.remote.after_probe = mutate
    with pytest.raises(ValueError):
        collect(case)


def test_heartbeat_cordon_taints_do_not_become_extra_maintenance_requirements(case):
    def heartbeat():
        node = case.remote.objects["/api/v1/nodes/test-x86"]
        node["metadata"]["resourceVersion"] = "900"
        node["spec"] = dict(unschedulable=True, taints=[dict(key="TEST", effect="NoSchedule")])
        node["status"]["conditions"] = [dict(type="Ready", status="Unknown")]

    case.remote.after_probe = heartbeat
    assert collect(case)["admission_denial_observed"]


@pytest.mark.parametrize(
    "fault",
    [
        "profile",
        "sha",
        "authority",
        "false-int",
        "duplicate-name",
        "duplicate-uid",
        "duplicate-rank",
        "node-name",
        "node-uid",
        "namespace-uid",
        "cluster",
        "namespace",
        "empty-nodes",
        "bool-rank",
        "pins",
        "same-pins",
        "image",
        "top-shape",
    ],
)
def test_invalid_scope_rejected_before_network_io(case, fault):
    t = case.incident["target"]
    if fault == "profile":
        t["profile"] = "TEST-other"
    elif fault == "sha":
        case.incident["plan_sha256"] = "0" * 64
    elif fault in {"authority", "false-int"}:
        case.incident[next(iter(pending_authority()))] = True if fault == "authority" else 0
    elif fault.startswith("duplicate-"):
        field = fault.removeprefix("duplicate-")
        t["nodes"][1][field] = t["nodes"][0][field]
    elif fault == "node-name":
        t["nodes"][0]["name"] = "../test"
    elif fault == "node-uid":
        t["nodes"][0]["uid"] = "TEST"
    elif fault == "namespace-uid":
        t["namespace"]["uid"] = "TEST"
    elif fault == "cluster":
        t["cluster_uid"] = uid(99)
    elif fault == "namespace":
        t["namespace"]["uid"] = uid(99)
    elif fault == "empty-nodes":
        t["nodes"] = []
    elif fault == "bool-rank":
        t["nodes"][0]["rank"] = False
    elif fault == "pins":
        case.pins[:] = ["TEST", uid(9)]
    elif fault == "same-pins":
        case.pins[1] = case.pins[0]
    elif fault == "image":
        with pytest.raises(ValueError):
            observe.collect(case.remote, case.plan, case.pins, case.incident, "TEST image")
        assert not case.remote.calls
        return
    else:
        case.incident = []
    if fault not in {"sha", "top-shape"}:
        case.incident["plan_sha256"] = digest(t)
    with pytest.raises((ValueError, TypeError)):
        collect(case)
    assert not case.remote.calls


@pytest.mark.parametrize(
    "fault", ["accepted", "wrong-mode", "false-int", "true-int", "created", "extra", "timeout"]
)
def test_probe_errors_or_caller_authority_flags_never_qualify(case, fault):
    original = case.remote.probe

    def bad(*args):
        if fault == "timeout":
            raise subprocess.TimeoutExpired("TEST", 20)
        result = original(*args)
        if fault == "accepted":
            result["dry_run_accepted"] = True
        elif fault == "wrong-mode":
            result["mode"] = "cpu"
        elif fault == "false-int":
            result["actual_Pod_created"] = 0
        elif fault == "true-int":
            result["maintenance_denial"] = 1
        elif fault == "created":
            result["actual_Pod_created"] = True
        else:
            result["host_fence_verified"] = True
        return result

    case.remote.probe = bad
    with pytest.raises((ValueError, subprocess.SubprocessError)):
        collect(case)


@pytest.mark.parametrize(
    "times", [[0, 121], [1, 0], [0, float("nan")], [float("inf"), float("inf")]]
)
def test_expired_or_invalid_window_does_not_probe(case, times):
    clock = iter(times)
    with pytest.raises(ValueError):
        collect(case, clock=lambda: next(clock))
    assert not case.remote.calls


@pytest.mark.parametrize(
    "method,args,kwargs",
    [
        ("create", ({},), {}),
        ("create", ({},), {"dry_run": True}),
        ("dry_run", ({},), {}),
        ("delete", ([], "TEST", "1"), {}),
        ("delete_pod", ("TEST", "TEST", "TEST"), {}),
        ("replace_secret", ({},), {"dry_run": False}),
    ],
)
def test_readonly_adapter_mutators_are_unreachable_without_credentials(method, args, kwargs):
    remote = observe.ReadOnlyRemote.__new__(observe.ReadOnlyRemote)
    with pytest.raises(ValueError, match="IncidentAdmissionMutationForbidden"):
        getattr(remote, method)(*args, **kwargs)


def test_readonly_adapter_inherits_exact_generation_denial_not_arbitrary_forbidden(tmp_path, case):
    kube = tmp_path / "kubeconfig"
    kube.write_bytes(b"TEST-not-a-real-credential")
    kube.chmod(0o600)
    runner = Runner(case.plan)
    remote = observe.ReadOnlyRemote(str(kube), case.plan, runner=runner)
    try:
        runner.fault = "denied"
        assert remote.probe("test-incident", "TEST-image", "gpu")["maintenance_denial"]
        runner.fault = "wrong-denial"
        with pytest.raises(ValueError):
            remote.probe("test-incident", "TEST-image", "gpu")
        assert all(
            any("dryRun=All" in a for a in argv)
            or any("selfsubjectaccessreviews" in a for a in argv)
            for argv, _ in runner.calls
            if "create" in argv
        )
    finally:
        remote.close()


def cli(tmp_path, case, monkeypatch):
    tmp_path.chmod(0o700)
    source, output = tmp_path / "incident.json", tmp_path / "observation.json"
    source.write_bytes(canonical(case.incident))
    source.chmod(0o600)
    monkeypatch.setattr(observe, "ReadOnlyRemote", lambda *args: case.remote)
    return (
        [
            "--incident-plan",
            str(source),
            "--kubeconfig",
            "TEST-unused",
            "--subject",
            "TEST-observer",
            "--generation",
            uid(7),
            "--policy-uid",
            uid(8),
            "--binding-uid",
            uid(9),
            "--runtime-class",
            "scoped",
            "--probe-image",
            "invalid.local/test:dryrun",
            "--output",
            str(output),
        ],
        source,
        output,
    )


def test_cli_private_atomic_output_and_restart_no_overwrite(tmp_path, case, monkeypatch, capsys):
    argv, source, output = cli(tmp_path, case, monkeypatch)
    original = source.read_bytes()
    assert observe.main(argv) == 0 and case.remote.closed
    value = json.loads(output.read_bytes())
    assert output.stat().st_mode & 0o777 == 0o600
    assert json.loads(capsys.readouterr().out)["output_sha256"] == digest(value)
    assert source.read_bytes() == original and not list(tmp_path.glob(".node-export-*"))
    calls = list(case.remote.calls)
    assert observe.main(argv) == 1 and case.remote.calls == calls
    assert json.loads(output.read_bytes()) == value


@pytest.mark.parametrize(
    "fault", ["permission", "malformed", "symlink", "parent-public", "timeout"]
)
def test_cli_failure_is_sanitized_and_no_final_output(tmp_path, case, monkeypatch, capsys, fault):
    argv, source, output = cli(tmp_path, case, monkeypatch)
    if fault == "permission":
        source.chmod(0o644)
    elif fault == "malformed":
        source.write_bytes(b'{"TEST-secret": "NEVER-PRINT", "TEST-secret": 1}')
    elif fault == "symlink":
        output.symlink_to(tmp_path / "TEST-missing")
    elif fault == "parent-public":
        tmp_path.chmod(0o755)
    else:

        def timeout(*args):
            raise subprocess.TimeoutExpired("NEVER-PRINT", 20, stderr=b"NEVER-PRINT")

        case.remote.probe = timeout
    assert observe.main(argv) == 1
    capture = capsys.readouterr()
    assert not capture.out and capture.err == "IncidentAdmissionObservationRejected\n"
    assert not output.exists()
    if fault == "timeout":
        assert case.remote.closed
    else:
        assert not case.remote.calls
