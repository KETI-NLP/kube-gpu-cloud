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


@pytest.mark.parametrize("fault", [None, "new-job", "wrong-review", "wrong-owner", "wrong-result"])
def test_native_operator_resolves_only_the_reviewed_dispatch_pair(monkeypatch, fault):
    from scripts import runtime_node_identity

    uid = str(uuid4())
    name = "gp-start-dispatch-" + "a" * 16
    job = {"name": name, "uid": uid}
    review = {"name": "review", "uid": str(uuid4())}
    rows = {n: {"node_uid": n, "reporter_pod_uid": "input-" + n} for n in ("a", "b")}
    refs = {n: "service-" + n for n in rows}
    requests = {n: {"sender_pod_uid": ref} for n, ref in refs.items()}
    plan = json.dumps({"starter": {"subject": "system:serviceaccount:ns:starter"}})
    delivery = dict(
        review=review if fault != "wrong-review" else {},
        bootstrapRuntime="node-preparation",
        pods={n: {"uid": r["reporter_pod_uid"]} for n, r in rows.items()},
    )
    end = dict(
        exitCode=0,
        message=json.dumps(
            dict(
                state="NodeStartRequestsReceived",
                service_pods=refs,
                requests=requests if fault != "wrong-result" else {},
            )
        ),
    )
    pod = dict(
        metadata={
            "ownerReferences": [
                dict(
                    kind="Job",
                    controller=True,
                    name=name,
                    uid=uid if fault != "wrong-owner" else str(uuid4()),
                )
            ]
        },
        spec={
            "serviceAccountName": "starter",
            "volumes": [{"name": "plan", "configMap": {"name": name}}],
        },
        status={
            "phase": "Succeeded",
            "containerStatuses": [dict(name="review", restartCount=0, state={"terminated": end})],
        },
    )
    base = "/api/v1/namespaces/ns"
    objects = {
        "/apis/batch/v1/namespaces/ns/jobs/" + name: dict(
            metadata=dict(
                name=name,
                namespace="ns",
                uid=uid if fault != "new-job" else str(uuid4()),
                annotations={
                    "meta.helm.sh/release-name": "gp-runtime-controller",
                    "meta.helm.sh/release-namespace": "ns",
                },
            ),
            status=dict(succeeded=1),
            spec=dict(backoffLimit=0),
        ),
        base + "/configmaps/" + name: dict(
            metadata={},
            immutable=True,
            data={"plan.json": plan, "dispatch.json": json.dumps(delivery)},
        ),
        base + "/configmaps/review": dict(
            metadata=review, immutable=True, data={"plan.json": plan}
        ),
        base + "/pods?labelSelector=batch.kubernetes.io%2Fcontroller-uid%3D" + uid: {
            "items": [pod]
        },
    }

    def read(get, namespace, reports, service_pods, clock):
        assert namespace == "ns" and reports == rows and service_pods == refs
        return requests

    monkeypatch.setattr(runtime_node_identity, "read_node_start_requests", read)
    args = objects.__getitem__, "ns", rows, job, review, lambda: datetime.now(UTC)
    if fault:
        with pytest.raises(ValueError):
            tool.read_dispatched_node_starts(*args)
    else:
        assert tool.read_dispatched_node_starts(*args) == requests


@pytest.mark.parametrize("prepared", [False, True])
def test_node_preparation_preserves_the_executor_bootstrap_guard(monkeypatch, prepared):
    view = {"deployment_id": "d", "profile_id": "p", "revision": 2}
    placement = {**view, "active": True, "profile": {"deployment_id": "d"}}
    gateway = SimpleNamespace(user_serving_placement=lambda *_: placement)
    monkeypatch.setattr(tool, "check_placement", lambda *_: None)
    checks = []
    terminal = tool.Terminal(
        None,
        None,
        gateway,
        None,
        view,
        None,
        None,
        require_preparation=prepared,
        preparation=lambda profile: checks.append(("preparation", profile)),
        executor_access=lambda: checks.append(("legacy", None)),
    )
    terminal.step("preflight")
    assert checks == ([("preparation", placement["profile"])] if prepared else []) + [
        ("legacy", None)
    ]


def test_kubelet_runtime_waits_for_the_exact_pilot_endpoint(monkeypatch):
    target = {"node": "worker-1", "node_uid": str(uuid4()), "boot_id": str(uuid4())}
    listener = "/var/lib/gpu-platform/runtime-pilot-" + "a" * 32 + "/state/k-" + "b" * 16 + ".sock"
    endpoints = iter(["unix:///run/k3s/containerd/containerd.sock", "unix://" + listener])
    requests = []

    def read(path):
        requests.append(path)
        if path.endswith("/configz"):
            return {"kubeletconfig": {"containerRuntimeEndpoint": next(endpoints)}}
        return {
            "metadata": {"uid": target["node_uid"]},
            "status": {
                "nodeInfo": {"bootID": target["boot_id"]},
                "conditions": [{"type": "Ready", "status": "True"}],
            },
        }

    monkeypatch.setattr(tool, "sleep", lambda _: None)
    assert tool.wait_kubelet_runtime(read, target, listener)
    assert requests == [
        "/api/v1/nodes/worker-1/proxy/configz",
        "/api/v1/nodes/worker-1/proxy/configz",
        "/api/v1/nodes/worker-1",
    ]


@pytest.mark.parametrize(
    "failure", [None, "runtime-node", "terminating", "wrong-service-uid", "missing-node"]
)
def test_helm_control_path_checks_current_service_backends_before_reservation(failure):
    service_uid = str(uuid4())
    services = []

    def read(path):
        namespace = path.split("/namespaces/", 1)[1].split("/", 1)[0]
        name = path.rsplit("/", 1)[1].rsplit("%3D", 1)[-1]
        if "/services/" in path:
            services.append((namespace, name))
            return {
                "kind": "Service",
                "metadata": {"namespace": namespace, "name": name, "uid": service_uid},
                "spec": {},
            }
        affected = name == "postgres"
        node = "control-2"
        if affected and failure == "runtime-node":
            node = "worker-1"
        if affected and failure == "missing-node":
            node = None
        return {
            "kind": "EndpointSliceList",
            "metadata": {},
            "items": [
                {
                    "metadata": {
                        "namespace": namespace,
                        "labels": {"kubernetes.io/service-name": name},
                        "ownerReferences": [
                            {
                                "kind": "Service",
                                "name": name,
                                "uid": str(uuid4())
                                if affected and failure == "wrong-service-uid"
                                else service_uid,
                            }
                        ],
                    },
                    "endpoints": [
                        {
                            "nodeName": node,
                            "conditions": {
                                "ready": True,
                                "terminating": affected and failure == "terminating",
                            },
                        }
                    ],
                }
            ],
        }

    def preflight():
        tool.check_control_services(read, "product", "gateway", {"worker-1", "worker-2"})

    if failure is None:
        preflight()
        assert services == [
            ("product", "gpu-platform-api"),
            ("product", "pilot-oidc"),
            ("product", "postgres"),
            ("gateway", "gpu-platform-api"),
        ]
        return

    terminal = tool.Terminal(None, None, None, None, None, None, None, control_ready=preflight)
    with pytest.raises(tool.ControlServiceUnavailableForTransition, match="product/postgres"):
        terminal.step("admit")
    assert terminal.driver is None


def test_node_owned_start_publishes_after_replay_without_issuing_bootstrap(monkeypatch):
    calls = []

    def observe(action):
        assert action == "observe-s1"
        calls.append("observe")
        return {"ready": ["left", "right"]}

    session = SimpleNamespace(
        node_owned_start=True,
        terminal_step=observe,
        original_s1_reports=lambda: calls.append("replay") or {"pair": 1},
    )
    terminal = tool.Terminal(
        session,
        None,
        None,
        None,
        None,
        None,
        None,
        publish_s1=lambda reports: calls.append(("publish", reports)),
    )
    step = terminal.step
    monkeypatch.setattr(
        terminal,
        "step",
        lambda action: calls.append("preflight") if action == "preflight" else step(action),
    )
    terminal.start(lambda action, _: calls.append(action))
    assert calls == ["preflight", "observe", "replay", ("publish", {"pair": 1}), "observe-s1"]
    assert terminal.driver is None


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
            "preflight",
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
    assert (
        calls == ["preflight", "authenticate", "authenticate", "bootstrap"] + ["observe-s1"] * reads
    )


@pytest.mark.parametrize("manual", [False, True])
def test_controller_reads_quarantine_before_opening_a_host_session(manual):
    calls = []
    deployment, profile = str(uuid4()), str(uuid4())

    def placement(deployment_id, profile_id):
        assert (deployment_id, profile_id) == (deployment, profile)
        return dict(deployment_id=deployment, profile_id=profile, active=True, generation=7)

    def quarantined(*args):
        assert args == (deployment, profile, 1, 7)
        calls.append("read")
        raise tool.ApiError(409, "ServingIncidentQuarantined", "fixture")

    gateway = SimpleNamespace(
        user_serving_placement=placement, check_user_serving_placement=quarantined
    )
    session = SimpleNamespace(
        node_owned_start=False, terminal_step=lambda _: pytest.fail("host session opened")
    )
    terminal = tool.Terminal(
        session,
        None,
        SimpleNamespace(),
        None,
        dict(deployment_id=deployment, profile_id=profile, revision=2),
        None,
        None,
        placement_operator=gateway,
    )

    with pytest.raises(tool.ApiError, match="ServingIncidentQuarantined"):
        if manual:
            terminal.step("authenticate")
        else:
            terminal.start(lambda *_: pytest.fail("unexpected successful operation"))
    assert calls == ["read"]
    assert terminal.driver is None and not terminal.start_attempted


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


@pytest.mark.parametrize("code", ["ServingIncidentQuarantined", "CreditExposureUncertain"])
def test_operator_reports_admission_denial_without_exposing_the_api_message(
    monkeypatch, capsys, code
):
    def rejected(_report):
        raise tool.ApiError(409, code, "private fixture message")

    terminal = SimpleNamespace(start=rejected, step=lambda _: None)
    monkeypatch.setattr(tool.sys, "stdin", io.StringIO("start\nexit\n"))
    monkeypatch.setattr(tool, "private", lambda *_a: b'{"host_relays":{}}')
    monkeypatch.setattr(tool, "check_ca", lambda raw, _: raw)
    monkeypatch.setattr(tool, "configured", lambda *a: terminal)
    args = ["--config", "/TEST/conf", "--config-sha256", "a" * 64, "--directory", "/TEST/output"]
    assert tool.main(args + ["--stdin"]) == 0
    output = capsys.readouterr().out
    assert f'"state": "{code}"' in output
    assert "private fixture message" not in output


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


def test_executor_token_cannot_fill_an_absent_node_credential(issuance):
    issuance.issuer.bootstrap = None
    with pytest.raises(ValueError, match="NodeOwnedBootstrapRequired"):
        issuance.issuer(issuance.placement, issuance.executor)
    assert issuance.requests == []


@pytest.mark.parametrize("wrong_uid,allowed", [(True, True), (False, False), (False, True)])
def test_bootstrap_access_uses_actual_subject_and_uid(wrong_uid, allowed):
    from scripts.runtime_operator_credentials import ExecutorBootstrapAccessDenied, review_executor

    def post(path, body):
        if path.endswith("/selfsubjectreviews"):
            return {
                "status": {
                    "userInfo": {
                        "username": "scope-account",
                        "uid": "foreign" if wrong_uid else "original",
                    }
                }
            }
        assert path.endswith("/selfsubjectaccessreviews")
        assert body["spec"]["resourceAttributes"] == {
            "namespace": "system",
            "verb": "create",
            "resource": "pods",
        }
        return {"spec": body["spec"], "status": {"allowed": allowed}}

    if wrong_uid:
        with pytest.raises(ValueError) as error:
            review_executor(post, "scope-account", "original", "system")
        assert not isinstance(error.value, ExecutorBootstrapAccessDenied)
        return
    with pytest.raises(ExecutorBootstrapAccessDenied) as error:
        review_executor(post, "scope-account", "original", "system")
    assert error.value.diagnostic() == {
        "state": "BootstrapIdentityConflict",
        "namespace": "system",
        "resource": "pods",
        "verb": "create",
        "executor_allowed": allowed,
        "bootstrap_requires": True,
        "native_executor_requires": False,
    }


@pytest.mark.parametrize(
    "fault", [None, "privileged", "no-read", "can-patch", "can-update", "review-error"]
)
def test_executor_checks_under_separate_node_preparation(fault):
    from scripts.runtime_operator_credentials import review_executor

    def post(path, body):
        if path.endswith("selfsubjectreviews"):
            return {"status": {"userInfo": {"username": "executor", "uid": "user-uid"}}}
        attrs = body["spec"]["resourceAttributes"]
        allowed = {
            "create": fault == "privileged",
            "get": fault != "no-read",
            "update": fault == "can-update",
            "patch": fault == "can-patch",
        }[attrs["verb"]]
        if attrs["resource"] == "configmaps":
            assert attrs["name"] == "gp-s1-batch"
        return {
            "spec": body["spec"],
            "status": {
                "allowed": allowed,
                "evaluationError": "unknown" if fault == "review-error" else "",
            },
        }

    if fault:
        with pytest.raises(ValueError):
            review_executor(post, "executor", "user-uid", "product", s1_name="gp-s1-batch")
    else:
        result = review_executor(post, "executor", "user-uid", "product", s1_name="gp-s1-batch")
        assert result["uid"] == "user-uid" and result["system_pod_create"] is False


@pytest.mark.parametrize("publication", ["PendingOriginal", "OriginalPairPublished", "unexpected"])
def test_node_owned_start_uses_current_publication(monkeypatch, publication):
    terminal = tool.Terminal(
        SimpleNamespace(node_owned_start=True),
        None,
        None,
        None,
        None,
        None,
        None,
        require_preparation=True,
    )
    steps = []

    def step(action):
        steps.append(action)
        return (
            {"node_preparation": {"publication_state": publication}}
            if action == "preflight"
            else {"state": "done"}
        )

    monkeypatch.setattr(terminal, "step", step)
    if publication == "unexpected":
        with pytest.raises(ValueError):
            terminal.start(lambda *_: None)
        assert steps == ["preflight"]
        return
    terminal.start(lambda *_: None)
    with pytest.raises(ValueError):
        terminal.start(lambda *_: None)
    assert steps == [
        "preflight",
        *(["prepare-hosts"] if publication == "PendingOriginal" else []),
        "observe-s1",
    ]


def test_node_start_hands_off_the_published_pair_and_rechecks_before_admit(monkeypatch):
    receipt = {"request_uid": "r", "result_sha256": "a" * 64}
    calls = []

    def handoff(publication, verify):
        assert verify() == {"state": "OriginalPairPublished", **receipt}
        assert publication == receipt
        calls.append("handoff")
        return {"state": "OriginalPairRetained"}

    session = SimpleNamespace(
        node_owned_start=True,
        bootstrap_may_have_sent=True,
        terminal_step=lambda action: {"ready": ["left", "right"]},
        original_s1_reports=lambda: {"original": 1},
        handoff_prepared_pair=handoff,
        driver_for_admission=lambda: (_ for _ in ()).throw(tool.NodeSessionExecutionUnavailable()),
    )
    terminal = tool.Terminal(
        session,
        None,
        None,
        None,
        None,
        None,
        None,
        publish_s1=lambda _: receipt,
        verify_published=lambda: {"state": "OriginalPairPublished", **receipt},
    )
    step = terminal.step
    monkeypatch.setattr(
        terminal, "step", lambda action: {} if action == "preflight" else step(action)
    )
    events = []
    terminal.start(lambda action, _: events.append(action))
    assert events == ["observe-s1", "handoff"]
    with pytest.raises(tool.NodeSessionExecutionUnavailable):
        terminal.step("admit")
    assert calls == ["handoff", "handoff"] and terminal.driver is None


@pytest.mark.parametrize("failure", ["observe-s1", "handoff"])
def test_pre_admission_failure_closes_the_original_preparations(monkeypatch, failure):
    session = SimpleNamespace(node_owned_start=True, bootstrap_may_have_sent=True)
    terminal = tool.Terminal(
        session,
        None,
        None,
        None,
        None,
        None,
        None,
        require_preparation=True,
        verify_published=lambda: None,
    )
    calls = []

    def step(action):
        calls.append(action)
        if action == failure:
            raise ValueError("placement expired")
        return {
            "preflight": {"node_preparation": {"publication_state": "PendingOriginal"}},
            "prepare-hosts": {"state": "ReviewedHostsPrepared"},
            "observe-s1": {"ready": ["a", "b"]},
            "close-hosts": {"a": {"exit_code": 0}, "b": {"exit_code": 0}},
        }[action]

    monkeypatch.setattr(terminal, "step", step)
    reported = {}
    with pytest.raises(ValueError, match="placement expired"):
        terminal.start(reported.__setitem__)
    assert calls[-2:] == [failure, "close-hosts"]
    assert reported["close-hosts"] == {"a": {"exit_code": 0}, "b": {"exit_code": 0}}
    assert terminal.driver is None and "admit" not in calls


@pytest.mark.parametrize("requested", ["https://10.0.0.3:6443", "https://10.40.0.1:443"])
def test_managed_observer_uses_named_service_without_slice_list(requested):
    def read(path):
        assert path == "/api/v1/namespaces/default/services/kubernetes"
        return {
            "kind": "Service",
            "metadata": {"name": "kubernetes", "namespace": "default"},
            "spec": {"clusterIP": "10.40.0.1", "ports": [{"name": "https", "port": 443}]},
        }

    control = {"address": "10.0.0.3", "port": 6443}
    assert tool.managed_observer_endpoint(read, requested, control) == "https://10.40.0.1:443"
    with pytest.raises(ValueError):
        tool.managed_observer_endpoint(read, "https://10.0.0.4:6443", control)


def test_insufficient_credit_stops_before_host_preparation(monkeypatch):
    view = {"deployment_id": "batch", "revision": 2}
    owner = SimpleNamespace(
        serving_deployment=lambda _: {
            "id": "batch",
            "state": "Draft",
            "revision": 1,
            "owner_id": "owner",
        },
        preflight_serving=lambda _: {
            "deployment_id": "batch",
            "revision": 1,
            "owner_id": "owner",
            "credit": {"binding": False, "fits": False, "reason": "CreditInsufficient"},
            "quota": {"fits": True},
            "known_policy_checks_pass": False,
            "admission_ready": False,
            "reservation_created": False,
            "execution_enabled": False,
        },
    )
    session = SimpleNamespace(node_owned_start=True)
    terminal = tool.Terminal(
        session,
        owner,
        None,
        None,
        view,
        None,
        None,
        require_preparation=True,
        executor_access=lambda: {},
    )
    step = terminal.step
    monkeypatch.setattr(
        terminal,
        "step",
        lambda action: (
            {"node_preparation": {"publication_state": "PendingOriginal"}}
            if action == "preflight"
            else step(action)
        ),
    )
    records = []
    terminal.start(lambda action, result: records.append((action, result)))
    assert records[-1] == (
        "prepare-hosts",
        {
            "state": "ServingBudgetDenied",
            "credit_reason": "CreditInsufficient",
            "quota_reason": None,
            "reservation_created": False,
        },
    )


def test_managed_admission_patch_binds_policy_uid_and_resource_version():
    from uuid import uuid4

    uid = str(uuid4())
    calls = []
    kube = SimpleNamespace(
        get=lambda path: {"path": path},
        _run=lambda args, *, body: calls.append((args, body)) or b'{"kind":"NetworkPolicy"}',
    )
    net = tool.ManagedAdmissionNetwork(
        kube, "work", "gateway", {"network_policy": {"name": "first", "uid": uid}}
    )
    path = "/apis/networking.k8s.io/v1/namespaces/work/networkpolicies/first"
    headers = {"Content-Type": "application/json-patch+json"}
    patch = [
        {"op": "test", "path": "/metadata/uid", "value": uid},
        {"op": "test", "path": "/metadata/resourceVersion", "value": "17"},
        {"op": "replace", "path": "/spec", "value": {}},
    ]
    assert net.request("GET", path) == {"path": path}
    assert net.request("PATCH", path, json=patch, headers=headers)["kind"] == "NetworkPolicy"
    for other_path, other_patch in (
        (path + "2", patch),
        (path, patch[1:]),
        (path, [dict(patch[0], value=str(uuid4())), *patch[1:]]),
    ):
        with pytest.raises(ValueError):
            net.request("PATCH", other_path, json=other_patch, headers=headers)
    assert len(calls) == 1 and json.loads(calls[0][1]) == patch


@pytest.mark.parametrize(
    "status",
    [
        {"allowed": True},
        {"allowed": False},
        {"allowed": True, "evaluationError": "incomplete"},
    ],
)
def test_controller_checks_named_policy_write_before_admission(status):
    import json
    from uuid import uuid4

    names = []

    def request(args, *, body):
        assert args == [
            "create",
            "--raw",
            "/apis/authorization.k8s.io/v1/selfsubjectaccessreviews",
            "-f",
            "-",
        ]
        record = json.loads(body)
        attributes = record["spec"]["resourceAttributes"]
        assert attributes["group"] == "networking.k8s.io"
        assert attributes["resource"] == "networkpolicies" and attributes["verb"] == "patch"
        names.append((attributes["namespace"], attributes["name"]))
        return json.dumps(dict(record, status=status)).encode()

    network = tool.ManagedAdmissionNetwork(
        SimpleNamespace(_run=request),
        "work",
        "gateway",
        {
            key: {"name": name, "uid": str(uuid4())}
            for key, name in [
                ("network_policy", "network"),
                ("gateway_policy", "engine"),
                ("client_policy", "client"),
            ]
        },
    )
    if status == {"allowed": True}:
        network.verify_patch_access()
        assert names == [("work", "network"), ("work", "engine"), ("gateway", "client")]
    else:
        with pytest.raises(ValueError):
            network.verify_patch_access()
        assert names == [("work", "network")]


def test_managed_admission_keeps_gateway_and_central_observation_clients_separate():
    from unittest.mock import Mock

    gateway, central, driver = Mock(), Mock(), Mock()
    session = SimpleNamespace(
        node_owned_start=True,
        nvidia_driver=lambda *_: driver,
        handoff_prepared_pair=lambda *_: None,
    )
    terminal = tool.Terminal(
        session,
        SimpleNamespace(user_serving_spec=lambda _: {"draft": {}}),
        gateway,
        Mock(),
        dict(
            deployment_id="deployment",
            profile_id="profile",
            revision=2,
            runtime={"runtime_class": {"handler": "nvidia"}},
        ),
        dict(keys={}, policy={}, route_pins={}, policy_hashes={}),
        Mock(),
        placement_operator=gateway,
        observation_operator=central,
        verify_published=Mock(),
        read_lws=Mock(),
    )
    terminal.s1_publication = {"state": "OriginalPairPublished"}
    terminal.step("admit")
    args, kwargs = driver.request_admission.call_args
    assert args[1] is gateway
    assert kwargs["observation_operator"] is central
