"""CPU/AST protocol tests only; no Kubernetes, host, GPU or authority positives."""

import ast
import copy
import inspect
from types import SimpleNamespace

import pytest
from test_runtime_gpu_infrastructure import declared

from scripts import runtime_first_serving as serving
from scripts import runtime_original_native_frame as native

SUBJECT = "system:serviceaccount:TEST-user:agent-execution"
CHECKS = [
    dict(attributes=dict(group="", resource="nodes", name="TEST-node", verb="get"), allowed=True),
    dict(attributes=dict(group="", resource="namespaces", verb="list"), allowed=False),
    dict(
        attributes=dict(group="", resource="secrets", namespace="TEST-user", verb="get"),
        allowed=False,
    ),
]
GETS = [
    dict(path="/api/v1/nodes/TEST-node", uid="TEST-node-uid"),
    dict(path="/api/v1/namespaces/TEST-user", uid="TEST-namespace-uid"),
]


def test_infrastructure_exact_named_reads_are_detached_and_not_custody():
    value = declared()
    original = copy.deepcopy(value)
    checks, gets = native.infrastructure_native_access(value)
    assert value == original
    assert len(gets) == 5 and len(checks) == 12
    assert len({item["path"] for item in gets}) == 5
    positives = [row["attributes"] for row in checks if row["allowed"]]
    assert len(positives) == 5
    assert all(row["verb"] == "get" and row["name"] for row in positives)
    assert {row["resource"] for row in positives} == {"namespaces", "pods", "daemonsets"}
    assert all(row["namespace"] == "gpu-operator" for row in positives if "namespace" in row)
    assert not any("source" in row or "pid" in row or "authority" in row for row in gets)
    checks[0]["attributes"]["name"] = "foreign"
    gets[0]["uid"] = "foreign"
    assert native.infrastructure_native_access(value) != (checks, gets)
    assert value == original


def test_persistenced_uses_original_unit_not_a_new_Kubernetes_exception():
    value = declared()
    value["participants"] = [m for m in value["participants"] if m["role"] == "nvidia-persistenced"]
    assert native.infrastructure_native_access(value) == ([], [])


@pytest.mark.parametrize("conflict", ["namespace", "daemonset"])
def test_infrastructure_rejects_conflicting_UID_for_one_named_dependency(conflict):
    value = declared()
    a, b = [m["binding"] for m in value["participants"] if m["role"] != "nvidia-persistenced"]
    if conflict == "namespace":
        b["namespace_uid"] = "77777777-7777-4777-8777-777777777777"
    else:
        b["daemonset_name"] = a["daemonset_name"]
    original = copy.deepcopy(value)
    with pytest.raises(ValueError):
        native.infrastructure_native_access(value)
    assert value == original


class InfrastructureAccessTLS:
    """Explicit TEST SAR/GET responses; not actual identity or GPU evidence."""

    def __init__(self, checks, gets, fault=None):
        self.checks, self.gets, self.fault = checks, gets, fault
        self.calls = []

    def request(self, method, path, body=None):
        self.calls.append((method, path))
        if path.endswith("/selfsubjectreviews"):
            return dict(
                apiVersion="authentication.k8s.io/v1",
                kind="SelfSubjectReview",
                status=dict(userInfo=dict(username=SUBJECT)),
            )
        if path.endswith("/selfsubjectaccessreviews"):
            attrs = body["spec"]["resourceAttributes"]
            want = next(row["allowed"] for row in self.checks if row["attributes"] == attrs)
            if self.fault == "missing-infra-get" and attrs["resource"] == "daemonsets" and want:
                want = False
            if self.fault == "broad-infra-get" and not want and attrs["verb"] == "get":
                want = True
            return dict(
                apiVersion="authorization.k8s.io/v1",
                kind="SelfSubjectAccessReview",
                spec=copy.deepcopy(body["spec"]),
                status=dict(allowed=want),
            )
        pin = next(row for row in self.gets if row["path"] == path)
        return dict(
            metadata=dict(
                name=path.rsplit("/", 1)[1],
                uid="foreign" if self.fault == "replaced-infra" else pin["uid"],
            )
        )


@pytest.mark.parametrize("fault", ["missing-infra-get", "broad-infra-get", "replaced-infra"])
def test_pre_reservation_infrastructure_access_rejects_missing_broad_or_replaced(fault):
    checks, gets = native.infrastructure_native_access(declared())
    port = InfrastructureAccessTLS(checks, gets)
    assert native.review_native_access(port, SUBJECT, checks, gets) is None
    port.fault = fault
    with pytest.raises(ValueError):
        native.review_native_access(port, SUBJECT, checks, gets)
    assert all(
        method == "GET" or path.endswith(("/selfsubjectreviews", "/selfsubjectaccessreviews"))
        for method, path in port.calls
    )


def test_infrastructure_input_validation_precedes_private_writes_and_ready_reuses_checks():
    tree = ast.parse(inspect.getsource(native._main))
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)]
    validation = next(
        n
        for n in calls
        if isinstance(n.func, ast.Name) and n.func.id == "infrastructure_native_access"
    )
    first_write = min(
        n.lineno for n in calls if isinstance(n.func, ast.Name) and n.func.id == "write"
    )
    assert validation.lineno < first_write
    initial_review = min(
        n.lineno
        for n in calls
        if isinstance(n.func, ast.Name) and n.func.id == "review_native_access"
    )
    extensions = [
        n
        for n in calls
        if isinstance(n.func, ast.Attribute)
        and n.func.attr == "extend"
        and isinstance(n.func.value, ast.Name)
        and n.func.value.id in {"checks", "gets"}
    ]
    assert len(extensions) == 2 and all(n.lineno < initial_review for n in extensions)
    assert {n.args[0].id for n in extensions} == {"infrastructure_checks", "infrastructure_gets"}


class TLSFixture:
    def __init__(self, fault=None):
        self.fault = fault
        self.calls = []
        self.identities = 0

    def request(self, method, path, body=None):
        self.calls.append((method, path, copy.deepcopy(body)))
        if self.fault == "HTTP":
            raise RuntimeError("TEST-unavailable")
        if path.endswith("/selfsubjectreviews"):
            self.identities += 1
            subject = (
                "foreign"
                if self.fault == "subject"
                or (self.fault == "late-subject" and self.identities % 2 == 0)
                else SUBJECT
            )
            return dict(
                apiVersion="authentication.k8s.io/v1",
                kind="foreign" if self.fault == "identity-kind" else "SelfSubjectReview",
                status=dict(userInfo=dict(username=subject)),
            )
        if path.endswith("/selfsubjectaccessreviews"):
            attrs = copy.deepcopy(body["spec"]["resourceAttributes"])
            allowed = next(c["allowed"] for c in CHECKS if c["attributes"] == attrs)
            status = dict(allowed=allowed)
            if self.fault == "revoked" and allowed:
                status["allowed"] = False
            if self.fault == "escalated" and not allowed:
                status["allowed"] = True
            if self.fault == "integer":
                status["allowed"] = int(allowed)
            if self.fault == "evaluation":
                status["evaluationError"] = "TEST"
            if self.fault == "contradiction":
                status["denied"] = True
            if self.fault == "denied-type":
                status["denied"] = 0
            if self.fault == "echo":
                attrs["verb"] = "create"
            if self.fault == "mutate-request":
                body["spec"]["resourceAttributes"]["verb"] = "create"
            if self.fault == "core-omitempty":
                attrs.pop("group")
            return dict(
                apiVersion="foreign" if self.fault == "apiVersion" else "authorization.k8s.io/v1",
                kind="foreign" if self.fault == "access-kind" else "SelfSubjectAccessReview",
                spec=dict(resourceAttributes=attrs),
                status=status,
            )
        expected = next(g for g in GETS if g["path"] == path)
        metadata = dict(name=path.rsplit("/", 1)[1], uid=expected["uid"])
        if self.fault == "UID":
            metadata["uid"] = "foreign"
        if self.fault == "name":
            metadata["name"] = "foreign"
        if self.fault == "deleting":
            metadata["deletionTimestamp"] = "TEST"
        return dict(metadata=metadata)


@pytest.mark.parametrize("fault", [None, "core-omitempty"])
def test_fresh_access_and_identity_bracket_exact_GET_only_policy(fault):
    port = TLSFixture(fault)
    before = copy.deepcopy((CHECKS, GETS))
    assert native.review_native_access(port, SUBJECT, CHECKS, GETS) is None
    assert (CHECKS, GETS) == before
    assert len(port.calls) == 7 and port.identities == 2
    assert port.calls[0][1].endswith("/selfsubjectreviews")
    assert port.calls[-1][1].endswith("/selfsubjectreviews")
    assert all(
        method == "GET" or path.endswith(("/selfsubjectreviews", "/selfsubjectaccessreviews"))
        for method, path, _ in port.calls
    )


@pytest.mark.parametrize(
    "fault",
    [
        "HTTP",
        "subject",
        "late-subject",
        "identity-kind",
        "revoked",
        "escalated",
        "integer",
        "evaluation",
        "contradiction",
        "denied-type",
        "echo",
        "mutate-request",
        "apiVersion",
        "access-kind",
        "UID",
        "name",
        "deleting",
    ],
)
def test_each_fresh_revocation_or_target_change_denies_without_mutating_policy(fault):
    before = copy.deepcopy((CHECKS, GETS))
    with pytest.raises((ValueError, RuntimeError)):
        native.review_native_access(TLSFixture(fault), SUBJECT, CHECKS, GETS)
    assert (CHECKS, GETS) == before


def test_same_port_does_not_cache_success_or_negative_reply():
    port = TLSFixture()
    native.review_native_access(port, SUBJECT, CHECKS, GETS)
    port.fault = "revoked"
    with pytest.raises(ValueError):
        native.review_native_access(port, SUBJECT, CHECKS, GETS)
    port.fault = None
    native.review_native_access(port, SUBJECT, CHECKS, GETS)
    assert port.identities == 5


def branch(operation):
    tree = ast.parse(inspect.getsource(native._main))
    found = [
        n
        for n in ast.walk(tree)
        if isinstance(n, ast.If)
        and isinstance(n.test, ast.Compare)
        and isinstance(n.test.left, ast.Name)
        and n.test.left.id == "op"
        and len(n.test.comparators) == 1
        and isinstance(n.test.comparators[0], ast.Constant)
        and n.test.comparators[0].value == operation
    ]
    assert len(found) == 1
    return compile(
        ast.Module(body=found[0].body, type_ignores=[]), "<actual-native-branch-TEST>", "exec"
    )


def poll_environment(fault=None, *, activated=False, run_attempted=False):
    calls = []
    port = TLSFixture(fault)

    def note(label):
        return lambda *a, **k: calls.append((label, a, k))

    env = dict(
        infrastructure_preparation=SimpleNamespace(current=note("infrastructure")),
        image_child=SimpleNamespace(run_attempted=run_attempted, check_images=note("images")),
        driver=SimpleNamespace(activation_attempted=True, start_attempted=False)
        if activated
        else None,
        normal=SimpleNamespace(current=note("normal")),
        review_native_access=native.review_native_access,
        upstream=port,
        v=dict(executor_subject=SUBJECT),
        checks=CHECKS,
        gets=GETS,
        custody=SimpleNamespace(current=note("custody")),
        view=SimpleNamespace(current=note("view")),
        manager_port=SimpleNamespace(_current=note("manager")),
        primary=object(),
        origin="TEST-origin",
        primary_pin=lambda _: "TEST-origin",
        kubelet=SimpleNamespace(inspect=note("kubelet")),
        bootstrap_journal=SimpleNamespace(current=note("journal")),
        answer=note("answer"),
        op="poll",
    )
    return port, env, calls


def test_actual_poll_rechecks_but_close_never_needs_fresh_creation_permission():
    port, env, calls = poll_environment()
    exec(branch("poll"), env)
    assert [c[0] for c in calls] == [
        "infrastructure",
        "images",
        "normal",
        "custody",
        "view",
        "manager",
        "kubelet",
        "journal",
        "normal",
        "answer",
    ]
    assert len(port.calls) == 7
    port.fault = "revoked"
    calls.clear()
    with pytest.raises(ValueError):
        exec(branch("poll"), env)
    assert [c[0] for c in calls] == ["infrastructure", "images", "normal"]
    # Actual close branch ends in break, so compile it in a one-iteration loop.
    tree = ast.parse(inspect.getsource(native._main))
    close = next(
        n
        for n in ast.walk(tree)
        if isinstance(n, ast.If)
        and isinstance(n.test, ast.Compare)
        and isinstance(n.test.left, ast.Name)
        and n.test.left.id == "op"
        and isinstance(n.test.comparators[0], ast.Constant)
        and n.test.comparators[0].value == "close"
    )
    code = ast.fix_missing_locations(
        ast.Module(
            body=[ast.While(test=ast.Constant(True), body=close.body, orelse=[])], type_ignores=[]
        )
    )
    before = len(port.calls)
    env.update(op="close", restored=False)
    calls.clear()
    exec(compile(code, "<actual-close-branch-TEST>", "exec"), env)
    assert env["closed"] and len(port.calls) == before and [c[0] for c in calls] == ["answer"]


@pytest.mark.parametrize("run_attempted", [False, True])
def test_post_activation_poll_keeps_original_handoff_guards_without_requiring_old_kubelet(
    run_attempted,
):
    port, env, calls = poll_environment(activated=True, run_attempted=run_attempted)
    exec(branch("poll"), env)
    assert len(port.calls) == 7
    assert [c[0] for c in calls] == ["infrastructure"] + ([] if run_attempted else ["images"]) + [
        "custody",
        "view",
        "manager",
        "journal",
        "answer",
    ]
    assert calls[-2][2] == dict(require_empty=False)


@pytest.mark.parametrize("activated", [False, True])
def test_lost_infrastructure_handles_reject_poll_before_other_IO(activated):
    port, env, calls = poll_environment(activated=activated)

    def lost():
        raise ValueError("TEST original infrastructure lost")

    env["infrastructure_preparation"] = SimpleNamespace(current=lost)
    with pytest.raises(ValueError):
        exec(branch("poll"), env)
    assert calls == [] and port.calls == []


def test_lost_infrastructure_rejects_bind_before_any_member_or_attempt_change():
    def lost():
        raise ValueError("TEST original infrastructure lost")

    env = dict(infrastructure_preparation=SimpleNamespace(current=lost))
    with pytest.raises(ValueError):
        exec(branch("bind"), env)
    assert "bind_attempted" not in env and "driver" not in env


@pytest.mark.parametrize("late", [False, True])
def test_revocation_before_admission_prevents_central_reserve_on_same_ports(
    tmp_path, monkeypatch, late
):
    from uuid import uuid4

    rows = [poll_environment() for _ in range(2)]
    uids = [str(uuid4()), str(uuid4())]
    calls = []
    ports = {}
    for uid, (_, env, _) in zip(uids, rows, strict=True):
        port = SimpleNamespace(current=lambda env=env: exec(branch("poll"), env))
        for name in (
            "bind",
            "activate",
            "observe_activation",
            "start",
            "stop",
            "restore",
            "restored_ready",
            "close",
        ):
            setattr(port, name, lambda: pytest.fail("unexpected effect"))
        ports[uid] = port

    def preflight():
        calls.append("observer-readonly-preflight")
        if late:
            rows[1][0].fault = "revoked"

    if not late:
        rows[0][0].fault = "revoked"
    observer = SimpleNamespace(preflight=preflight, prepare=lambda *a: None, ready=lambda *a: False)
    seq = serving.OriginalServingSequence(
        ports, observer, {u: str(uuid4()) for u in uids}, tmp_path / "sequence"
    )
    monkeypatch.setattr(
        serving, "admit", lambda *a, **k: pytest.fail("central admission must not run")
    )
    with pytest.raises(ValueError):
        seq.request_admission(
            None,
            None,
            str(uuid4()),
            str(uuid4()),
            1,
            {},
            None,
            None,
            None,
            network=None,
            policy_hashes={},
        )
    assert seq.phase == "uncertain" and seq.group is None and not seq.closed
    assert seq.originals == ports and len(calls) == int(late)


def test_initial_poll_and_observation_use_same_native_review_policy():
    tree = ast.parse(inspect.getsource(native._main))
    reviews = [
        n
        for n in ast.walk(tree)
        if isinstance(n, ast.Call)
        and isinstance(n.func, ast.Name)
        and n.func.id == "review_native_access"
    ]
    # Initial bootstrap, poll and both observation/operating controls must
    # independently recheck the SAME policy. The explicit operating bridge
    # adds a fourth review, not an exemption from current native authority.
    assert len(reviews) == 4
    assert all(
        [ast.unparse(a) for a in n.args] == ["upstream", "v['executor_subject']", "checks", "gets"]
        for n in reviews
    )
    for operation in ("observation", "operating"):
        callback_name = operation + "_current"
        callback = next(
            n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == callback_name
        )
        assert sum(n in reviews for n in ast.walk(callback)) == 1
        code = ast.unparse(callback)
        assert "original_driver.manager.current()" in code and "observation.current()" in code
        assert "kubelet.inspect()" not in code  # The pre-activation kubelet has been replaced.
        dispatch = next(
            n
            for n in ast.walk(tree)
            if isinstance(n, ast.Call)
            and isinstance(n.func, ast.Name)
            and n.func.id == "dispatch_original_" + operation
        )
        assert ast.unparse(dispatch.args[-1]) == callback_name
