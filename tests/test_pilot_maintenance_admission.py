"""TEST admission-only maintenance is never physical or accounting authority."""

import copy
import json
import subprocess
from types import SimpleNamespace
from uuid import uuid4

import pytest
from gpu_platform_evidence import canonical, digest
from test_install_release_pilot_bundle import Remote as OriginalRemote

from scripts import pilot_maintenance_admission as guard
from scripts.install_release_pilot_bundle import Installer, object_key


@pytest.fixture
def maintenance_plan():
    return guard.build(
        str(uuid4()), "TEST-owner", {"test-system": str(uuid4())}, str(uuid4()), "scoped"
    )


class Remote(OriginalRemote):
    def __init__(self):
        super().__init__()
        self.deletes = []
        self.delete_lost = None
        self.preserve = True

    def guard(self, events, *, preserve=True):
        if preserve and not self.preserve:
            raise ValueError("TEST namespace changed")
        super().guard(events)

    def authorize(self, key, *, verb="create"):
        self.guard([], preserve=verb != "delete")
        if not self.create_allowed:
            raise ValueError("TEST authority revoked")

    def create(self, desired):
        value = super().create(desired)
        value["metadata"]["resourceVersion"] = "41"
        self.objects[tuple(object_key(value))] = copy.deepcopy(value)
        return value

    def delete(self, key, uid, revision):
        self.deletes.append((key, uid, revision))
        assert self.objects[tuple(key)]["metadata"]["uid"] == uid and revision == "41"
        if self.delete_lost == "before":
            raise TimeoutError("TEST before delete")
        del self.objects[tuple(key)]
        if self.delete_lost == "after":
            raise TimeoutError("TEST after delete")


def journal(tmp_path, value):
    directory = tmp_path / "journal"
    directory.mkdir(mode=0o700, exist_ok=True)
    return Installer(directory, dict(contract=guard.CONTRACT, plan_sha256=value["plan_sha256"]))


def install(j, r, p):
    for obj in p["objects"]:
        j.create(obj, r)


def test_closed_fail_policy_has_no_namespace_exemption_or_gpu_alias_gap(maintenance_plan):
    p = maintenance_plan
    assert guard.validate(p, p["plan_sha256"]) == p
    assert p["plan_sha256"] == digest({k: v for k, v in p.items() if k != "plan_sha256"})
    policy, binding = p["objects"]
    assert policy["spec"]["failurePolicy"] == "Fail"
    match = policy["spec"]["matchConstraints"]
    assert match["namespaceSelector"] == match["objectSelector"] == {}
    rule = match["resourceRules"][0]
    assert rule["operations"] == ["CREATE", "UPDATE"]
    assert rule["resources"] == ["pods", "pods/ephemeralcontainers"]
    expression = policy["spec"]["validations"][0]["expression"]
    assert all(
        f"object.spec.{field}.exists" in expression
        for field in ("containers", "initContainers", "ephemeralContainers")
    )
    assert expression.count("k.startsWith('nvidia.com/')") == 6
    assert "runtimeClassName != 'scoped'" in expression
    assert binding["spec"]["validationActions"] == ["Deny"]
    assert binding["spec"]["policyName"] == policy["metadata"]["name"]
    assert max(len(o["metadata"]["name"]) for o in p["objects"]) <= 63


@pytest.mark.parametrize(
    "fault",
    [
        None,
        "policy",
        "binding",
        "terminating",
        "unbound",
        "alias",
        "renamed-binding",
        "pagination",
        "remaining",
        "implicit-type",
        "wrong-item-type",
        "wrong-item-api",
        "kind",
        "api",
        "duplicate",
        "uid",
        "revision",
        "denied",
    ],
)
def test_current_complete_maintenance_inventory_is_not_cached_admission_or_return_authority(fault):
    rows = {}
    saved, calls = [], []
    for kind, resource in guard.RESOURCES.items():
        row = dict(
            apiVersion=guard.GROUP + "/v1",
            kind=kind,
            metadata=dict(name="unrelated", uid=str(uuid4()), resourceVersion="1"),
            spec={},
        )
        value = dict(apiVersion=guard.GROUP + "/v1", kind=kind + "List", metadata={}, items=[row])
        rows[guard.API + resource] = value
    policy, binding = (r["items"][0] for r in rows.values())
    if fault in {"policy", "unbound", "terminating"}:
        policy["metadata"]["name"] = guard.PREFIX + "TEST"
        if fault == "unbound":
            list(rows.values())[1]["items"] = []
        if fault == "terminating":
            policy["metadata"]["deletionTimestamp"] = "TEST"
    elif fault == "binding":
        binding["metadata"]["name"] = guard.PREFIX + "TEST-bind"
    elif fault == "alias":
        policy["metadata"]["annotations"] = {guard.GENERATION: "TEST"}
    elif fault == "renamed-binding":
        binding["spec"]["policyName"] = guard.PREFIX + "TEST"
    elif fault in {"pagination", "remaining"}:
        list(rows.values())[0]["metadata"] = (
            {"continue": "TEST"} if fault == "pagination" else {"remainingItemCount": 1}
        )
    elif fault in {"kind", "api"}:
        list(rows.values())[0]["kind" if fault == "kind" else "apiVersion"] = "TEST"
    elif fault == "implicit-type":
        for row in (policy, binding):
            del row["kind"], row["apiVersion"]
    elif fault in {"wrong-item-type", "wrong-item-api"}:
        policy["kind" if fault == "wrong-item-type" else "apiVersion"] = "TEST"
    elif fault == "duplicate":
        list(rows.values())[0]["items"].append(copy.deepcopy(policy))
    elif fault in {"uid", "revision"}:
        policy["metadata"].pop("uid" if fault == "uid" else "resourceVersion")

    def request(method, path):
        calls.append((method, path))
        assert method == "GET"
        if fault == "denied":
            raise PermissionError("TEST list denied")
        return rows[path]

    api = SimpleNamespace(request=request)
    if fault in {None, "implicit-type"}:
        assert guard.check_admission_open(api, lambda n, v: saved.append((n, v))) is None
        assert len(calls) == len(saved) == 2
        # A later maintenance transition must be read, never reuse the prior result.
        policy["metadata"]["name"] = guard.PREFIX + "TEST"
    with pytest.raises((ValueError, PermissionError)):
        guard.check_admission_open(api, lambda n, v: saved.append((n, v)))


@pytest.mark.parametrize("field", ["objects", "generation", "cluster_uid", "scope", "extra"])
def test_mutation_cannot_be_self_rehashed_into_another_scope(maintenance_plan, field):
    value = copy.deepcopy(maintenance_plan)
    value[field] = [] if field == "objects" else "TEST-tampered"
    value["plan_sha256"] = digest({k: v for k, v in value.items() if k != "plan_sha256"})
    with pytest.raises((ValueError, TypeError)):
        guard.validate(value, value["plan_sha256"])


@pytest.mark.parametrize("fault", ["uuid", "namespace", "empty", "runtime", "subject"])
def test_invalid_plan_is_rejected(maintenance_plan, fault):
    p = maintenance_plan
    values = [
        p["cluster_uid"],
        p["expected_subject"],
        p["preserved_namespaces"],
        p["generation"],
        "scoped",
    ]
    index, bad = {
        "uuid": (0, None),
        "namespace": (2, {"../test": str(uuid4())}),
        "empty": (2, {}),
        "runtime": (4, "scoped' || true"),
        "subject": (1, "bad\nowner"),
    }[fault]
    values[index] = bad
    with pytest.raises((ValueError, TypeError)):
        guard.build(*values)


def test_original_installer_restart_replay_and_no_physical_authority(tmp_path, maintenance_plan):
    p, r = maintenance_plan, Remote()
    j = journal(tmp_path, p)
    try:
        install(j, r, p)
        result, head = guard.verify(j, r, p), j.head
        assert len(result["objects"]) == 2
        assert all(
            result[k] is False
            for k in (
                "physical_return_verified",
                "settlement_authorized",
                "old_Unknown_released",
                "host_fence_verified",
            )
        )
    finally:
        j.close()
    j = journal(tmp_path, p)
    try:
        install(j, r, p)
        assert j.head == head and guard.verify(j, r, p) == result and r.posts == 2
        with pytest.raises(BlockingIOError):
            journal(tmp_path, p)
    finally:
        j.close()


@pytest.mark.parametrize(
    "fault",
    [
        "uid",
        "spec",
        "selector",
        "warning",
        "deleting",
        "annotation",
        "session",
        "absent",
        "authority",
        "namespace",
        "lock",
    ],
)
def test_live_drift_or_revocation_cannot_verify_or_recreate(tmp_path, maintenance_plan, fault):
    p, r = maintenance_plan, Remote()
    j = journal(tmp_path, p)
    try:
        install(j, r, p)
        live = r.objects[tuple(object_key(p["objects"][0]))]
        if fault == "uid":
            live["metadata"]["uid"] = str(uuid4())
        elif fault == "spec":
            live["spec"]["matchConditions"] = [{"name": "bypass", "expression": "false"}]
        elif fault == "selector":
            live["spec"]["matchConstraints"]["namespaceSelector"] = {"matchLabels": {"test": "yes"}}
        elif fault == "warning":
            live["status"] = {"typeChecking": {"expressionWarnings": [{"warning": "TEST"}]}}
        elif fault == "deleting":
            live["metadata"]["deletionTimestamp"] = "TEST"
        elif fault in {"annotation", "session"}:
            key = "maintenance-generation" if fault == "annotation" else "fresh-install-session"
            live["metadata"]["annotations"]["gpu-platform.dev/" + key] = "TEST"
        elif fault == "absent":
            r.objects.clear()
        elif fault == "authority":
            r.allowed = False
        elif fault == "namespace":
            r.preserve = False
        else:
            (j.directory / "install.lock").rename(j.directory / "old.lock")
            (j.directory / "install.lock").touch(mode=0o600)
        with pytest.raises(ValueError):
            guard.verify(j, r, p)
        assert r.posts == 2 and not r.deletes
    finally:
        j.close()


@pytest.mark.parametrize("lost", ["before", "after"])
def test_original_create_unknown_has_no_second_post(tmp_path, maintenance_plan, lost):
    p, r = maintenance_plan, Remote()
    j = journal(tmp_path, p)
    try:
        r.lost = lost
        with pytest.raises(TimeoutError):
            j.create(p["objects"][0], r)
    finally:
        j.close()
    r.lost = None
    j = journal(tmp_path, p)
    try:
        if lost == "before":
            with pytest.raises(ValueError, match="CreateOutcomeUnknown"):
                j.create(p["objects"][0], r)
        else:
            assert j.create(p["objects"][0], r)
        assert r.posts == 1
    finally:
        j.close()


@pytest.mark.parametrize("lost", [None, "before", "after"])
def test_cleanup_is_original_uid_rv_and_uncertain_delete_is_get_only(
    tmp_path, maintenance_plan, lost
):
    p, r = maintenance_plan, Remote()
    j = journal(tmp_path, p)
    try:
        install(j, r, p)
        r.preserve = False  # Cleanup does not require preserved namespace health.
        r.delete_lost = lost
        if lost:
            with pytest.raises(TimeoutError):
                guard.remove(j, r, p)
        else:
            assert len(guard.remove(j, r, p)["objects_API_absent"]) == 2
    finally:
        j.close()
    r.delete_lost = None
    j = journal(tmp_path, p)
    try:
        if lost == "before":
            with pytest.raises(ValueError, match="DeletePendingNoRetry"):
                guard.remove(j, r, p)
            assert len(r.deletes) == 1
        else:
            result = guard.remove(j, r, p)
            assert len(r.deletes) == 2 and len(result["objects_API_absent"]) == 2
            assert result["physical_return_verified"] is False
            assert not r.objects
    finally:
        j.close()


def test_partial_install_cleanup_skips_never_issued_binding(tmp_path, maintenance_plan):
    p, r = maintenance_plan, Remote()
    j = journal(tmp_path, p)
    try:
        j.create(p["objects"][0], r)
        assert len(guard.remove(j, r, p)["objects_API_absent"]) == 1
        assert len(r.deletes) == 1 and not r.objects
    finally:
        j.close()


@pytest.mark.parametrize("fault", ["warning", "pending"])
def test_unchecked_policy_is_never_bound_but_exact_uid_cleanup_still_works(
    tmp_path, maintenance_plan, monkeypatch, fault
):
    p, r = maintenance_plan, Remote()
    original_create = r.create

    def create(obj):
        value = original_create(obj)
        if fault == "warning":
            value["status"] = {"typeChecking": {"expressionWarnings": [{"warning": "TEST"}]}}
            r.objects[tuple(object_key(value))] = copy.deepcopy(value)
        return value

    monkeypatch.setattr(r, "create", create)
    monkeypatch.setattr(guard.time, "sleep", lambda _: None)
    j = journal(tmp_path, p)
    try:
        with pytest.raises(ValueError):
            guard.install(j, r, p)
        assert r.posts == 1
        assert not j.rows("CreateIntent", object_key(p["objects"][1]))
        assert len(guard.remove(j, r, p)["objects_API_absent"]) == 1
        assert len(r.deletes) == 1 and not r.objects
    finally:
        j.close()


def test_cleanup_never_deletes_foreign_replacement(tmp_path, maintenance_plan):
    p, r = maintenance_plan, Remote()
    j = journal(tmp_path, p)
    try:
        install(j, r, p)
        r.objects[tuple(object_key(p["objects"][1]))]["metadata"]["uid"] = str(uuid4())
        with pytest.raises(ValueError):
            guard.remove(j, r, p)
        assert not r.deletes
    finally:
        j.close()


@pytest.mark.parametrize(
    "fault",
    [
        None,
        "missing-intent",
        "missing-receipt",
        "drift",
        "replacement",
        "authority",
        "namespace",
        "lock",
    ],
)
def test_removed_inspection_requires_original_delete_receipts_and_current_state_without_writes(
    tmp_path, maintenance_plan, fault
):
    p, r = maintenance_plan, Remote()
    j = journal(tmp_path, p)
    install(j, r, p)
    guard.remove(j, r, p)
    head = j.head
    j.close()
    j = journal(tmp_path, p)
    try:
        obj = p["objects"][1]
        marker = "maintenance-delete-" + digest(object_key(obj))
        if fault in {"missing-intent", "missing-receipt"}:
            suffix = "-absent" if fault == "missing-receipt" else ""
            (j.directory / ("intent-" + marker + suffix + ".json")).unlink()
        elif fault == "drift":
            (j.directory / ("intent-" + marker + ".json")).write_bytes(canonical({"TEST": True}))
        elif fault == "replacement":
            r.objects[tuple(object_key(obj))] = dict(
                obj, metadata=dict(obj["metadata"], uid=str(uuid4()))
            )
        elif fault == "authority":
            r.allowed = False
        elif fault == "namespace":
            r.preserve = False
        elif fault == "lock":
            (j.directory / "install.lock").rename(j.directory / "original.lock")
            (j.directory / "install.lock").touch(mode=0o600)
        before = {f.name: f.read_bytes() for f in j.directory.iterdir() if f.is_file()}
        if fault is None:
            result = guard.verify_removed(j, r, p)
            assert result["original_removal_verified"] and len(result["objects_API_absent"]) == 2
            assert all(
                result[k] is False
                for k in (
                    "physical_return_verified",
                    "settlement_authorized",
                    "old_Unknown_released",
                )
            )
        else:
            with pytest.raises((ValueError, OSError)):
                guard.verify_removed(j, r, p)
        assert j.head == head and r.posts == 2 and len(r.deletes) == 2
        assert {f.name: f.read_bytes() for f in j.directory.iterdir() if f.is_file()} == before
    finally:
        j.close()


@pytest.mark.parametrize("command", ["verify-removed", "probe-open"])
def test_official_removed_cli_inspects_existing_history_and_only_dry_runs(
    tmp_path, maintenance_plan, monkeypatch, capsys, command
):
    p, r = maintenance_plan, Remote()
    j = journal(tmp_path, p)
    install(j, r, p)
    guard.remove(j, r, p)
    (j.directory / guard.PLAN).write_bytes(canonical(p))
    (j.directory / guard.PLAN).chmod(0o600)
    j.close()
    modes = []

    def probe(namespace, image, mode):
        assert namespace == "test-system" and image == "TEST-image:fixed"
        modes.append(mode)
        return dict(
            mode=mode, dry_run_accepted=True, maintenance_denial=False, actual_Pod_created=False
        )

    def request(method, path):
        assert method == "GET"
        kind = next(k for k, resource in guard.RESOURCES.items() if path == guard.API + resource)
        return dict(apiVersion=guard.GROUP + "/v1", kind=kind + "List", metadata={}, items=[])

    r.probe, r.request, r.close = probe, request, lambda: None
    monkeypatch.setattr(guard, "Remote", lambda *_: r)
    assert (
        guard.main(
            [
                command,
                "--directory",
                str(j.directory),
                "--kubeconfig",
                "TEST",
                "--plan-sha256",
                p["plan_sha256"],
                "--probe-namespace",
                "test-system",
                "--probe-image",
                "TEST-image:fixed",
            ]
        )
        == 0
    )
    value = json.loads(capsys.readouterr().out)
    assert modes == ([] if command == "verify-removed" else ["cpu", "gpu", "scoped", "init-gpu"])
    assert value.get("original_removal", value)["settlement_authorized"] is False
    assert r.posts == len(r.deletes) == 2


@pytest.mark.parametrize("lost", ["before", "after"])
def test_removed_inspection_cannot_complete_uncertain_delete_or_resend_it(
    tmp_path, maintenance_plan, lost
):
    p, r = maintenance_plan, Remote()
    j = journal(tmp_path, p)
    install(j, r, p)
    r.delete_lost = lost
    try:
        with pytest.raises(TimeoutError):
            guard.remove(j, r, p)
    finally:
        j.close()
    r.delete_lost = None
    j = journal(tmp_path, p)
    try:
        before = {f.name: f.read_bytes() for f in j.directory.iterdir() if f.is_file()}
        with pytest.raises(ValueError, match="ExactArtifactPrivateFileRequired"):
            guard.verify_removed(j, r, p)
        assert len(r.deletes) == 1
        assert {f.name: f.read_bytes() for f in j.directory.iterdir() if f.is_file()} == before
        if lost == "before":
            with pytest.raises(ValueError, match="PilotMaintenanceDeletePendingNoRetry"):
                guard.remove(j, r, p)
            assert len(r.deletes) == 1
        else:
            guard.remove(
                j, r, p
            )  # Original first DELETE is GET-only; only second object is deleted.
            assert (
                len(r.deletes) == 2 and guard.verify_removed(j, r, p)["original_removal_verified"]
            )
    finally:
        j.close()


class Runner:
    def __init__(self, plan):
        self.plan, self.calls, self.allowed, self.fault = plan, [], True, None

    def __call__(self, argv, **kw):
        self.calls.append((argv, kw))
        raw, code, error = {}, 0, b""
        if "whoami" in argv:
            raw = {
                "apiVersion": "authentication.k8s.io/v1",
                "kind": "SelfSubjectReview",
                "status": {"userInfo": {"username": self.plan["expected_subject"]}},
            }
        elif "/api/v1/namespaces/kube-system" in argv:
            raw = {"metadata": {"uid": self.plan["cluster_uid"]}}
        elif any("selfsubjectaccessreviews" in a for a in argv):
            raw = {
                "apiVersion": "authorization.k8s.io/v1",
                "kind": "SelfSubjectAccessReview",
                "status": {"allowed": self.allowed},
            }
        elif "create" in argv:
            assert any("dryRun=All" in a for a in argv)
            raw = json.loads(kw["input"])
            if self.fault == "timeout":
                raise subprocess.TimeoutExpired(argv, 20)
            if self.fault == "wrong-response":
                raw["metadata"]["namespace"] = "foreign"
            if self.fault in {"denied", "wrong-denial"}:
                code = 1
                error = (
                    b"Error from server (Forbidden): "
                    + guard.message(self.plan["generation"]).encode()
                    if self.fault == "denied"
                    else b"Forbidden quota or RBAC"
                )
        else:
            name = next(iter(self.plan["preserved_namespaces"]))
            raw = {"metadata": {"uid": self.plan["preserved_namespaces"][name]}}
        output = canonical(raw)
        if kw.get("text"):
            output, error = output.decode(), error.decode()
        return SimpleNamespace(returncode=code, stdout=output, stderr=error)


def client(tmp_path, value):
    kube = tmp_path / "kubeconfig"
    kube.write_bytes(b"TEST-not-actual-credential")
    kube.chmod(0o600)
    runner = Runner(value)
    return guard.Remote(str(kube), value, runner=runner), runner, kube


@pytest.mark.parametrize("mode", ["cpu", "gpu", "scoped", "init-gpu"])
def test_adapter_constructor_current_auth_and_probes_are_always_server_dry_run(
    tmp_path, maintenance_plan, mode
):
    remote, runner, _ = client(tmp_path, maintenance_plan)
    try:
        result = remote.probe("test-system", "TEST-image:fixed", mode)
        assert result["dry_run_accepted"] and not result["actual_Pod_created"]
        argv, kw = runner.calls[-1]
        body = json.loads(kw["input"])
        assert body["spec"]["securityContext"] == dict(
            runAsNonRoot=True, runAsUser=65532, seccompProfile=dict(type="RuntimeDefault")
        )
        for container in body["spec"]["containers"] + body["spec"].get("initContainers", []):
            assert container["securityContext"] == dict(
                allowPrivilegeEscalation=False, capabilities=dict(drop=["ALL"])
            )
        assert "/api/v1/namespaces/test-system/pods?dryRun=All&fieldValidation=Strict" in argv
        assert kw["pass_fds"] == (remote.fd,)
        assert all("--raw" in a for a, _ in runner.calls if "create" in a)
        assert any("selfsubjectaccessreviews" in arg for a, _ in runner.calls for arg in a)
    finally:
        remote.close()


@pytest.mark.parametrize(
    "fault", ["denied", "wrong-denial", "wrong-response", "timeout", "revoked", "credential"]
)
def test_only_own_generation_policy_denial_qualifies_not_other_errors(
    tmp_path, maintenance_plan, fault
):
    remote, runner, kube = client(tmp_path, maintenance_plan)
    try:
        runner.fault = fault
        if fault == "revoked":
            runner.allowed = False
        if fault == "credential":
            kube.write_bytes(b"TEST-changed")
        if fault == "denied":
            assert remote.probe("test-system", "TEST-image:fixed", "gpu")["maintenance_denial"]
        else:
            with pytest.raises((ValueError, subprocess.SubprocessError)):
                remote.probe("test-system", "TEST-image:fixed", "gpu")
    finally:
        remote.close()


def test_prepare_requires_explicit_development_scope_before_credentials(tmp_path, capsys):
    assert (
        guard.main(
            ["prepare", "--directory", str(tmp_path / "new"), "--kubeconfig", "TEST-missing"]
        )
        == 1
    )
    assert "PilotMaintenanceRejected" in capsys.readouterr().err


def test_current_created_policy_replacement_cannot_reach_binding(tmp_path, maintenance_plan):
    remote, runner, _ = client(tmp_path, maintenance_plan)
    try:
        obj = maintenance_plan["objects"][0]
        event = {"type": "Created", "key": object_key(obj), "uid": str(uuid4())}
        with pytest.raises(ValueError):
            remote.guard([event])
        assert not any("create" in argv for argv, _ in runner.calls)
    finally:
        remote.close()
