"""Operator wiring tests with local ports and synthetic approval records."""

import copy
import io
import json
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest
from test_runtime_submitted_members import submitted as submitted

from scripts import run_original_native_operator as tool
from scripts.runtime_first_kubelet import submitted_members
from scripts.runtime_operator_credentials import BootstrapIssuer


def test_start_admits_once_after_both_s1s_and_keeps_same_progress(monkeypatch):
    terminal = tool.Terminal(None, None, None, None, None, None, None)
    calls, reported = [], []
    s1 = iter(
        [
            dict(ready=["one"], pending=["two"], unsent=[], uncertain=[]),
            dict(ready=["one", "two"], pending=[], unsent=[], uncertain=[]),
        ]
    )
    progress = iter([dict(observation_pending=True), dict(observation_pending=False)])

    def step(action):
        calls.append(action)
        if action == "observe-s1":
            return next(s1)
        if action == "progress":
            return next(progress)
        return {}

    monkeypatch.setattr(terminal, "step", step)
    terminal.start(lambda action, value: reported.append(action))
    with pytest.raises(ValueError):
        terminal.start(lambda *_: pytest.fail("repeated start reported"))

    assert (
        calls
        == reported
        == [
            "authenticate",
            "authenticate",
            "bootstrap",
            "observe-s1",
            "observe-s1",
            "admit",
            "progress",
            "progress",
        ]
    )


@pytest.mark.parametrize("fault", ["pending", "uncertain", "error"])
def test_start_stops_before_admission_on_unconfirmed_s1(monkeypatch, fault):
    terminal = tool.Terminal(None, None, None, None, None, None, None)
    calls = []

    def step(action):
        calls.append(action)
        assert action != "admit"
        if action != "observe-s1":
            return {}
        if fault == "error":
            raise TimeoutError
        return dict(
            ready=["one"],
            pending=["two"] if fault == "pending" else [],
            unsent=[],
            uncertain=["two"] if fault == "uncertain" else [],
        )

    monkeypatch.setattr(terminal, "step", step)
    if fault == "error":
        with pytest.raises(TimeoutError):
            terminal.start(lambda *_: None)
    else:
        terminal.start(lambda *_: None)
    reads = tool.S1_READ_LIMIT if fault == "pending" else 1
    assert calls == ["authenticate", "authenticate", "bootstrap"] + ["observe-s1"] * reads


@pytest.fixture
def issuance():
    now = datetime.now(UTC)
    placement = SimpleNamespace(
        runtime=SimpleNamespace(
            namespace=SimpleNamespace(name="test-scope"), expires_at=now + timedelta(minutes=30)
        )
    )
    executor = SimpleNamespace(name="agent-execution")
    ca = b"TEST-native-ca"
    reads, requests = [], []
    ca_data = dict(
        kind="ConfigMap",
        metadata=dict(name="kube-root-ca.crt", namespace="test-scope"),
        data={"ca.crt": ca.decode()},
    )
    response = dict(
        apiVersion="authentication.k8s.io/v1",
        kind="TokenRequest",
        metadata=dict(namespace="test-scope", name="agent-execution"),
        status=dict(
            token="TEST-native", expirationTimestamp=(now + timedelta(minutes=9)).isoformat()
        ),
    )
    allowed = [True]

    def read(path):
        reads.append(path)
        return ca_data

    def issue(path, body):
        requests.append((path, body))
        return response

    issuer = BootstrapIssuer(
        read,
        issue,
        lambda *_: allowed[0],
        lambda: (b"TEST-bootstrap-ca", "TEST-bootstrap", now + timedelta(minutes=8)),
        lambda: ("TEST-operator", now + timedelta(minutes=7)),
        lambda: ca,
    )
    return SimpleNamespace(
        issuer=issuer,
        placement=placement,
        executor=executor,
        reads=reads,
        requests=requests,
        response=response,
        now=now,
        allowed=allowed,
        ca_data=ca_data,
    )


def test_issuer_checks_ca_and_requests_only_explicit_executor_once(issuance):
    s = issuance
    credentials = s.issuer(s.placement, s.executor)
    assert s.reads == ["/api/v1/namespaces/test-scope/configmaps/kube-root-ca.crt"]
    assert s.requests == [
        (
            "/api/v1/namespaces/test-scope/serviceaccounts/agent-execution/token",
            dict(
                apiVersion="authentication.k8s.io/v1",
                kind="TokenRequest",
                spec=dict(expirationSeconds=1800),
            ),
        )
    ]
    assert credentials.native_token == "TEST-native"
    assert credentials.expires_at == s.now + timedelta(minutes=7)
    assert "TEST-native" not in repr(credentials)
    with pytest.raises(ValueError):
        s.issuer(s.placement, s.executor)
    assert len(s.requests) == 1


@pytest.mark.parametrize(
    "fault", ["changed-ca", "revoked", "expiry", "wrong-account", "lost", "revoked-after"]
)
def test_issuer_rejects_changed_inputs_and_does_not_repeat_a_token_request(issuance, fault):
    s = issuance
    if fault == "changed-ca":
        s.ca_data["data"]["ca.crt"] = "changed"
    elif fault == "revoked":
        s.allowed[0] = False
    elif fault == "expiry":
        s.response["status"]["expirationTimestamp"] = (s.now + timedelta(hours=1)).isoformat()
    elif fault == "wrong-account":
        s.response["metadata"]["name"] = "workload"
    else:
        original = s.issuer.token_request

        def request(*args):
            result = original(*args)
            if fault == "lost":
                raise TimeoutError("TEST response lost")
            s.allowed[0] = False
            return result

        s.issuer.token_request = request
    with pytest.raises((ValueError, TimeoutError)):
        s.issuer(s.placement, s.executor)
    if fault in {"changed-ca", "revoked"}:
        assert not s.requests
    else:
        with pytest.raises(ValueError):
            s.issuer(s.placement, s.executor)
        assert len(s.requests) == 1


@pytest.mark.parametrize(
    "host,port,valid",
    [
        ("10.40.0.1", 443, True),
        ("10.0.0.3", 6443, True),
        ("10.0.0.3", 443, False),
        ("10.0.0.4", 6443, False),
    ],
)
def test_observer_endpoint_is_the_service_or_a_ready_approved_backend(host, port, valid):
    service = dict(
        kind="Service",
        metadata=dict(name="kubernetes"),
        spec=dict(clusterIP="10.40.0.1", ports=[dict(port=443, protocol="TCP")]),
    )
    slice_ = dict(
        addressType="IPv4",
        metadata=dict(labels={"kubernetes.io/service-name": "kubernetes"}),
        ports=[dict(port=6443, protocol="TCP")],
        endpoints=[
            dict(addresses=["10.0.0.3"], conditions=dict(ready=True)),
            dict(addresses=["10.0.0.4"], conditions=dict(ready=False)),
        ],
    )

    def read(path):
        if path.endswith("/services/kubernetes"):
            return copy.deepcopy(service)
        return {"items": [copy.deepcopy(slice_)]}

    if valid:
        tool.observer_endpoint(read, f"https://{host}:{port}")
    else:
        with pytest.raises(ValueError):
            tool.observer_endpoint(read, f"https://{host}:{port}")


def test_terminal_uses_same_driver_and_requires_original_close():
    calls = []
    start = SimpleNamespace(
        request_admission=lambda *a, **k: calls.append(("admit", a, k)),
        progress_prepared=lambda *a, **k: calls.append(("progress", a, k)),
        stop_group_once=lambda *a: calls.append(("stop", a, {})),
    )

    def session_step(action):
        if action == "bootstrap":
            if not session.authenticated:
                raise ValueError
            session.bootstrap_may_have_sent = True
        if action == "observe-closed":
            return {"left": {"terminal_exit_code": 0}, "right": {"terminal_exit_code": 0}}
        return {"action": action}

    session = SimpleNamespace(
        driver_for_admission=lambda: start,
        terminal_step=session_step,
        authenticated=False,
        bootstrap_may_have_sent=False,
    )
    owner = SimpleNamespace(
        user_serving_spec=lambda _: {"draft": {"name": "TEST"}},
        serving_deployment=lambda _: {"revision": 7},
    )
    stop_key = str(uuid4())
    admission = dict(keys={}, policy={}, policy_hashes={}, route_pins={}, stop_key=stop_key)
    network = object()
    t = tool.Terminal(
        session,
        owner,
        object(),
        object(),
        dict(deployment_id="draft", revision=2, profile_id="p"),
        admission,
        network,
    )
    with pytest.raises(ValueError):
        t.step("bootstrap")
    assert t.step("exit") is None
    session.authenticated = True
    assert t.step("bootstrap") == {"action": "bootstrap"}
    with pytest.raises(ValueError):
        t.step("exit")
    t.step("admit")
    t.step("progress")
    t.step("stop")
    assert t.driver is start and calls[0][0] == "admit" and calls[1][0] == "progress"
    assert calls[0][2]["network"] is network
    assert calls[2] == ("stop", (owner, 7, stop_key), {})
    with pytest.raises(ValueError):
        t.step("admit")
    with pytest.raises(ValueError):
        t.step("sh")
    t.step("observe-closed")
    assert t.step("exit") is None


def test_live_podlist_type_metadata_reaches_the_existing_member_check(submitted):
    group, pods, boots = submitted
    raw = [{k: v for k, v in pod.items() if k not in {"kind", "apiVersion"}} for pod in pods]
    response = dict(apiVersion="v1", kind="PodList", metadata={}, items=raw)
    namespace = group["binding"]["namespace"]

    def read(path):
        assert path == f"/api/v1/namespaces/{namespace}/pods"
        return response

    assert submitted_members(group, tool.read_namespaced_pods(read, namespace), boots) == (
        submitted_members(group, pods, boots)
    )
    assert all("apiVersion" not in item and "kind" not in item for item in raw)
    raw[0]["metadata"]["namespace"] = "other-namespace"
    with pytest.raises(ValueError):
        submitted_members(group, tool.read_namespaced_pods(read, namespace), boots)


@pytest.mark.parametrize(
    "override",
    [
        {"kind": "List"},
        {"apiVersion": "apps/v1"},
        {"metadata": {"continue": "next-page"}},
        {"items": [{}, {"kind": "Node"}]},
        {"items": [{"apiVersion": "apps/v1"}]},
        {"items": [{"apiVersion": None}]},
        {"items": [None]},
    ],
)
def test_podlist_rejects_an_incomplete_or_conflicting_response(override):
    response = dict(apiVersion="v1", kind="PodList", metadata={}, items=[])
    response.update(override)
    with pytest.raises(ValueError):
        tool.read_namespaced_pods(lambda _: response, "test-scope")


def test_stop_key_is_checked_before_other_configuration_or_live_actions():
    stop_key = "native-stop-" + str(uuid4())
    config = dict.fromkeys(
        "declaration management_plan management_sha256 central gateway generation credentials observer admission".split()
    )
    config["admission"] = dict(
        keys={}, policy={}, policy_hashes={}, route_pins={}, stop_key=stop_key
    )
    with pytest.raises(ValueError):
        tool.configured(config, None, None)


def test_check_mode_works_without_a_tty_and_run_fails_before_setup(monkeypatch, capsys):
    configured = []
    monkeypatch.setattr(tool, "open", lambda *_a, **_k: io.StringIO(), raising=False)
    monkeypatch.setattr(tool, "private", lambda *_a: b"{}")
    monkeypatch.setattr(tool, "check_ca", lambda raw, _: raw)
    monkeypatch.setattr(tool, "configured", lambda *a: configured.append(a))
    args = ["--config", "/TEST/conf", "--config-sha256", "a" * 64, "--directory", "/TEST/output"]
    assert tool.main(args) == 2 and not configured
    assert tool.main(args + ["--check"]) == 0 and len(configured) == 1
    assert "OperatorInputsChecked" in capsys.readouterr().out


def test_void_rollback_keeps_the_operator_terminal_open(monkeypatch, capsys):
    class Tty(io.StringIO):
        def isatty(self):
            return True

    calls = []
    terminal = SimpleNamespace(step=lambda action: calls.append(action))
    monkeypatch.setattr(
        tool, "open", lambda *_a, **_k: Tty("rollback\nobserve-originals\nexit\n"), raising=False
    )
    monkeypatch.setattr(tool, "private", lambda *_a: b"{}")
    monkeypatch.setattr(tool, "check_ca", lambda raw, _: raw)
    monkeypatch.setattr(tool, "configured", lambda *_a: terminal)
    args = ["--config", "/TEST/conf", "--config-sha256", "a" * 64, "--directory", "/TEST/output"]
    assert tool.main(args) == 0
    assert calls == ["rollback", "observe-originals", "exit"]
    assert '"action": "rollback"' in capsys.readouterr().out


def test_terminal_operating_payloads_are_explicit_and_replies_are_not_printed(monkeypatch, capsys):
    class Tty(io.StringIO):
        def isatty(self):
            return True

    uid = str(uuid4())
    request = dict(node_uid=uid, request={"operation": "observation-reference"})
    calls = []

    def step(*args):
        calls.append(args)
        return {"private_reply": "only-hash-on-terminal"}

    commands = (
        "status " + "x" * tool.COMMAND_BYTES + "exit\n"
        "operating invalid\n"
        f"operating {json.dumps(request)}\n"
        f"observe-operating {json.dumps({'node_uid': uid})}\n"
        "exit\n"
    )
    monkeypatch.setattr(tool, "open", lambda *_a, **_k: Tty(commands), raising=False)
    monkeypatch.setattr(tool, "private", lambda *_a: b"{}")
    monkeypatch.setattr(tool, "check_ca", lambda raw, _: raw)
    monkeypatch.setattr(tool, "configured", lambda *_a: SimpleNamespace(step=step))
    args = ["--config", "/TEST/conf", "--config-sha256", "a" * 64, "--directory", "/TEST/output"]
    assert tool.main(args) == 0
    assert calls == [("operating", request), ("observe-operating", {"node_uid": uid}), ("exit",)]
    output = capsys.readouterr().out
    assert "only-hash-on-terminal" not in output
    assert "ActionRejected" in output and "RejectedOrUncertain" in output


def test_admission_network_only_translates_policy_patch_in_current_namespaces():
    requests = []
    api = SimpleNamespace(request=lambda *args, **kwargs: requests.append((args, kwargs)))
    network = tool.AdmissionNetwork(api, ("workload", "gateway"))
    base = "/apis/networking.k8s.io/v1/namespaces/"
    current = base + "workload/networkpolicies/current"
    patch = [{"op": "test", "path": "/metadata/uid", "value": "TEST"}]
    headers = {"Content-Type": "application/json-patch+json"}
    network.request("GET", "/api/v1/namespaces/workload")
    network.request("PATCH", current, json=patch, headers=headers)
    for method, path, content in (
        ("DELETE", current, headers),
        ("PATCH", base + "another/networkpolicies/current", headers),
        ("PATCH", current + "?dryRun=All", headers),
        ("PATCH", current, {}),
    ):
        with pytest.raises(ValueError):
            network.request(method, path, json=patch, headers=content)
    assert requests == [
        (("GET", "/api/v1/namespaces/workload"), {}),
        (("PATCH", current, patch), {"patch": True}),
    ]
