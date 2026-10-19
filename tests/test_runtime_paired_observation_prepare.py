"""Real source PostgreSQL/API and local SQLite. Kubernetes/Ready/host are TEST."""

# ruff: noqa: F811
import copy
import hashlib
import json
from types import SimpleNamespace
from uuid import uuid4

import pytest
from conftest import query
from gpu_platform.domain.serving_execution import group_name
from gpu_platform_evidence import canonical, digest
from test_nri_s1_live_session_lifecycle import session_running, stage_terminal
from test_observation_node_relay_lifecycle import API as PublisherAPI
from test_runtime_serving_observation_barrier import scenario  # noqa: F401

from scripts import runtime_paired_observation_prepare as controller
from scripts import runtime_scheduled_observer_factory as factory_module


@pytest.fixture
def prepared(h, scenario, tmp_path):
    s = scenario
    s.group["project_id"] = h.project
    s.live[0]["project_id"] = h.project
    name = group_name(s.group["id"])
    s.lws["metadata"]["name"] = name
    for p in s.live[1]:
        p["metadata"]["labels"]["leaderworkerset.sigs.k8s.io/name"] = name
    for p in s.pods:
        p["metadata"]["labels"]["leaderworkerset.sigs.k8s.io/name"] = name
    nodes = {}
    for target, options, _, _, journal, api, _ in s.rows:
        api.objects.clear()
        api.calls.clear()
        api.namespaces[s.group["binding"]["namespace"]] = dict(
            apiVersion="v1",
            kind="Namespace",
            metadata=dict(
                name=s.group["binding"]["namespace"], uid=s.group["binding"]["namespace_uid"]
            ),
        )
        nodes[target["node_uid"]] = dict(
            target_file=options["target_file"],
            host_impact_file=options["host_impact_file"],
            image_ref=options["image_ref"],
            image_id=options["image_id"],
            api_server=options["api_server"],
            api_ca_sha256=options["api_ca_sha256"],
            runtime=journal.expected_runtime,
            api=api,
            publisher_api=PublisherAPI(),
            helper=dict(
                metadata=dict(namespace="gpu-operator"),
                container="nvidia-container-toolkit-ctr",
                node=target["node"],
                host_root_mount_read_only=True,
            ),
            prefix="/var/lib/gpu-platform/runtime-pilot-test",
            manifest_sha256="d" * 64,
        )
    admission = tmp_path / "admission"
    admission.mkdir(mode=0o700)
    route = dict(
        group_id=s.group["id"],
        attempt_id=s.group["attempt_id"],
        project_id=h.project,
        runtime_sha256=digest(s.group["binding"]["user_runtime"]),
        manifest_sha256=s.lws["metadata"]["annotations"]["gpu-platform.dev/manifest-sha256"],
    )
    result = dict(
        deployment_id=s.group["deployment_id"],
        group_id=s.group["id"],
        generation=1,
        route_sha256=digest(route),
    )
    for leaf, value in (("bound-route.json", route), ("route-response.json", result)):
        p = admission / leaf
        p.write_bytes(canonical(value))
        p.chmod(0o600)
    calls = []

    def request(method, path, **kwargs):
        calls.append((method, path, copy.deepcopy(kwargs)))
        headers = {"Authorization": "Bearer " + h.operator, **kwargs.pop("headers", {})}
        answer = h.client.request(method, path, headers=headers, **kwargs)
        assert answer.status_code == 200, answer.text
        return answer.json()

    operator = SimpleNamespace(request=request)
    kube = SimpleNamespace(subject=s.rows[0][4].header["expected_subject"])
    ca = b"TEST-public-CA"
    product = dict(
        namespace="api-pilot",
        namespace_uid=str(uuid4()),
        api_selector={"app.kubernetes.io/component": "api"},
    )
    factory = factory_module.ScheduledObserverFactory(
        tmp_path / "factory",
        s.owner,
        s.read_pods,
        s.read_lws,
        operator,
        kube,
        nodes,
        admission,
        product,
        ca,
        hashlib.sha256(ca).hexdigest(),
    )
    value = controller.PairedObservationPreparation(
        s.owner, s.read_pods, s.read_lws, factory, s.boots
    )
    try:
        yield SimpleNamespace(
            value=value, factory=factory, s=s, h=h, calls=calls, admission=admission, nodes=nodes
        )
    finally:
        for row in factory.retained.values():
            for key in ("nri_journal", "publisher_journal"):
                if key in row:
                    row[key].close()


def prepare(p):
    p.value.preflight()
    p.value.prepare(p.s.group, p.s.pods, p.s.boots)


def test_existing_actual_registration_first_before_stage_and_no_accounting(prepared):
    from test_runtime_observer_process_owner import reject_in_child

    p = prepared
    prepare(p)
    assert not p.calls and not p.value.ready(p.s.group, p.s.pods, p.s.boots)
    first = next(iter(p.value.nodes.values()))
    reject_in_child(first.register_once, "ScheduledObservationFactoryRejected")
    assert not p.calls and not query(p.h, "SELECT * FROM control.observation_sources")
    for uid, node in p.value.nodes.items():
        assert p.value.advance_once(uid) == "RegistrationConfirmed"
        assert node.registration_confirmed() and node.journal.snapshot()["created_count"] == 0
        assert p.value.advance_once(uid) == "NRIObjectCreated"
        assert node.journal.snapshot()["created_count"] == 1
        assert node.registered["registration"]["authority_binding"] == digest(node.reads.binding)
    assert (
        len([m for m, path, kw in p.calls if m == "POST"]) == 2
        and len(query(p.h, "SELECT * FROM control.observation_sources")) == 2
    )
    assert not query(p.h, "SELECT * FROM control.ledger")
    assert not query(p.h, "SELECT * FROM control.usage_intervals")
    for method, path, kw in p.calls:
        if method == "GET":
            assert path == "/internal/v1/observation-sessions"
            continue
        assert method == "POST" and path == "/api/v1/observation-sources"
        assert kw["headers"]["If-Match"] == '"0"'
        assert "private.key" not in json.dumps(kw) and "source.token" not in json.dumps(kw)


def test_stage_acceptance_precedes_observer_and_publisher_initialization(prepared, monkeypatch):
    p = prepared
    prepare(p)
    uid = next(iter(p.value.nodes))
    node = p.value.nodes[uid]
    p.value.advance_once(uid)
    for _ in range(6):
        assert p.value.advance_once(uid) == "NRIObjectCreated"
    assert p.value.advance_once(uid) == "StagePending"
    assert not p.value.ready(p.s.group, p.s.pods, p.s.boots)
    stage_terminal(node.api, node.journal)
    assert p.value.advance_once(uid) == "StageAccepted"
    assert p.value.advance_once(uid) == "ObserverCreated"
    assert p.value.advance_once(uid) == "ObserverPending"
    session_running(node.api, node.journal)
    # TEST Ready/hash adapters only; source/current/native positive authority is
    # not granted by this controller test. Separate file/outbox tests use real FD/API.
    monkeypatch.setattr(
        controller.nri, "observe_session_ready", lambda *a, **kw: dict(observer_ready=True)
    )
    node.publisher.initialized = lambda _: True
    for _ in range(4):
        assert p.value.advance_once(uid) == "PublisherObjectCreated"
    calls = len(node.publisher.api.calls)
    assert p.value.advance_once(uid) == "PublisherObjectsCurrent"
    assert len(node.publisher.api.calls) == calls


def test_ready_is_read_only_and_does_not_hide_missing_other_node(prepared, monkeypatch):
    p = prepared
    prepare(p)
    calls = [len(n.api.calls) for n in p.value.nodes.values()]
    assert p.value.ready(p.s.group, p.s.pods, p.s.boots) is False
    assert [len(n.api.calls) for n in p.value.nodes.values()] == calls
    assert not p.calls


def test_registration_response_loss_replays_same_existing_operation_not_new_source(prepared):
    from test_runtime_observer_process_owner import reject_in_child

    p = prepared
    prepare(p)
    uid = next(iter(p.value.nodes))
    node = p.value.nodes[uid]
    original = node.registration_api.client.request
    lost = True

    def request(*a, **kw):
        nonlocal lost
        answer = original(*a, **kw)
        if lost:
            lost = False
            raise OSError("TEST-lost-after-commit")
        return answer

    node.registration_api.client.request = request
    with pytest.raises(OSError):
        p.value.advance_once(uid)
    assert len(query(p.h, "SELECT * FROM control.observation_sources")) == 1
    reject_in_child(node.reconcile_registration, "ScheduledObservationFactoryRejected")
    assert len(p.calls) == 1 and not node.registration_confirmed()
    with pytest.raises(FileExistsError):
        p.value.advance_once(uid)
    assert len(p.calls) == 1
    p.value.reconcile_registration(uid)
    assert node.registration_confirmed() and len(p.calls) == 2
    assert p.calls[0][2] == p.calls[1][2]
    assert len(query(p.h, "SELECT * FROM control.observation_sources")) == 1
    assert len(query(p.h, "SELECT * FROM control.audit WHERE action='observation.register'")) == 1


def test_unknown_NRI_create_is_not_adopted_or_reposted(prepared):
    p = prepared
    prepare(p)
    uid = next(iter(p.value.nodes))
    node = p.value.nodes[uid]
    p.value.advance_once(uid)
    node.api.create_response_loss = "ServiceAccount"
    with pytest.raises(OSError):
        p.value.advance_once(uid)
    creates = len(
        [m for m, path in node.api.calls if m == "POST" and path.endswith("/serviceaccounts")]
    )
    with pytest.raises(ValueError):
        p.value.advance_once(uid)
    with pytest.raises(ValueError):
        p.value.reconcile_creation(uid)
    assert (
        len([m for m, path in node.api.calls if m == "POST" and path.endswith("/serviceaccounts")])
        == creates
        == 1
    )


def test_known_NRI_response_current_read_loss_uses_existing_GET_only_reconcile(prepared):
    p = prepared
    prepare(p)
    uid = next(iter(p.value.nodes))
    node = p.value.nodes[uid]
    p.value.advance_once(uid)
    node.api.get_response_loss = "ServiceAccount"
    with pytest.raises(OSError):
        p.value.advance_once(uid)
    p.value.reconcile_creation(uid)
    assert node.journal.snapshot()["created_count"] == 1
    assert (
        len([m for m, path in node.api.calls if m == "POST" and path.endswith("/serviceaccounts")])
        == 1
    )


@pytest.mark.parametrize(
    "fault", ["pod", "boot", "route", "manifest", "already-running", "project"]
)
def test_scheduled_graph_or_admission_pin_drift_never_registers_source(prepared, fault):
    p = prepared
    if fault == "pod":
        p.s.live[1][0]["metadata"]["uid"] = str(uuid4())
    if fault == "boot":
        p.s.boots[next(iter(p.s.boots))] = str(uuid4())
    if fault == "route":
        path = p.admission / "route-response.json"
        v = json.loads(path.read_bytes())
        v["route_sha256"] = "e" * 64
        path.write_bytes(canonical(v))
    if fault == "manifest":
        p.s.lws["metadata"]["annotations"]["gpu-platform.dev/manifest-sha256"] = "e" * 64
    if fault == "already-running":
        p.s.live[1][0]["status"]["phase"] = "Running"
    if fault == "project":
        p.s.live[0]["project_id"] = str(uuid4())
    with pytest.raises(ValueError):
        prepare(p)
    assert not p.calls and not query(p.h, "SELECT * FROM control.observation_sources")


def test_unknown_member_or_expired_group_cannot_advance_or_refund(prepared):
    p = prepared
    prepare(p)
    uid = next(iter(p.value.nodes))
    p.s.live[0]["deadline"] = "2000-01-01T00:00:00+00:00"
    with pytest.raises(ValueError):
        p.value.advance_once(uid)
    assert not p.calls


def test_prepare_is_first_only_and_partial_material_is_retained(prepared):
    p = prepared
    original = p.factory.build
    count = 0

    def failed(*a):
        nonlocal count
        count += 1
        if count == 2:
            raise OSError("TEST-second-local-build-refused")
        return original(*a)

    p.factory.build = failed
    with pytest.raises(OSError):
        prepare(p)
    assert len(p.value.nodes) == 1 and not p.calls
    first = next(iter(p.value.nodes.values()))
    assert (first.directory / "source/private.key").exists()
    with pytest.raises(ValueError):
        p.value.prepare(p.s.group, p.s.pods, p.s.boots)
    assert len(p.value.nodes) == 1 and not p.calls


def test_changed_private_registration_material_or_factory_scope_never_replays(prepared):
    p = prepared
    prepare(p)
    uid = next(iter(p.value.nodes))
    node = p.value.nodes[uid]
    (node.directory / "source.token").write_bytes(b"TEST-foreign-token")
    with pytest.raises(ValueError):
        p.value.advance_once(uid)
    assert not p.calls
    p.factory.product["namespace_uid"] = str(uuid4())
    with pytest.raises(ValueError):
        p.factory.preflight()


def test_ready_calls_existing_paired_checker_only_when_both_nodes_complete(prepared, monkeypatch):
    p = prepared
    prepare(p)
    for uid in p.value.nodes:
        p.value.advance_once(uid)
    observed = []
    for node in p.value.nodes.values():
        original = node.journal.snapshot

        def state(original=original):
            value = original()
            value["plan_fully_created"] = True
            return value

        monkeypatch.setattr(node.journal, "snapshot", state)
        original_pub = node.publisher.journal.snapshot

        def pub_state(original_pub=original_pub):
            value = original_pub()
            value["publisher_objects_current"] = True
            return value

        monkeypatch.setattr(node.publisher.journal, "snapshot", pub_state)

    def ready(owner, read_pods, read_lws, group, pods, boots, sources, **kw):
        observed.append(sources)
        return True

    monkeypatch.setattr(controller, "serving_observation_ready", ready)
    count = len(p.calls)
    assert p.value.ready(p.s.group, p.s.pods, p.s.boots)
    assert len(observed) == 1 and all(
        observed[0][uid] is node.reads for uid, node in p.value.nodes.items()
    )
    assert len(p.calls) == count


def test_revoked_source_current_read_blocks_next_cluster_effect(prepared):
    from test_observation_ingest import admin

    p = prepared
    prepare(p)
    uid = next(iter(p.value.nodes))
    node = p.value.nodes[uid]
    p.value.advance_once(uid)
    source = node.registered["registration"]["source_id"]
    answer = p.h.client.post(
        "/api/v1/observation-sources/" + source + ":revoke",
        json={"reason": "TEST-current-revocation"},
        headers=admin(p.h, "revoke-current", 1),
    )
    assert answer.status_code == 200
    with pytest.raises(AssertionError):
        p.value.advance_once(uid)
    assert node.journal.snapshot()["created_count"] == 0
    assert (node.directory / "source/private.key").exists()
