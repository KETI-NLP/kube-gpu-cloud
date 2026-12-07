"""Real source PostgreSQL/API and local SQLite. Kubernetes/Ready/host are TEST."""

# ruff: noqa: F811
import copy
import hashlib
import json
from datetime import datetime, timedelta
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


@pytest.mark.parametrize("index", [0, 1])
def test_preflight_rejects_an_existing_node_observer_account_before_registration(prepared, index):
    p = prepared
    uid = list(p.nodes)[index]
    cfg = p.nodes[uid]
    api = cfg["api"]
    target = api.target
    renderer = factory_module.renderer
    name = renderer.observer_service_account(target, renderer.NODE_SCOPED_IDENTITY)
    path = f"/api/v1/namespaces/{target['system_namespace']}/serviceaccounts/{name}"
    existing = {"kind": "ServiceAccount", "metadata": {"name": name, "uid": str(uuid4())}}
    api.objects[path] = existing

    with pytest.raises(factory_module.ObserverServiceAccountConflict) as error:
        p.value.preflight()

    assert error.value.node_uid == uid
    assert api.objects[path] == existing
    assert all(method == "GET" for cfg in p.nodes.values() for method, _ in cfg["api"].calls)
    assert p.calls == [] and p.factory.built == set() and p.factory.retained == {}
    assert list(p.factory.directory.iterdir()) == []
    assert not query(p.h, "SELECT * FROM control.observation_sources")
    assert not query(p.h, "SELECT * FROM control.ledger")


def test_scheduled_pair_pins_same_group_deadline_budget_into_both_lifetimes(prepared):
    p = prepared
    prepare(p)
    for node in p.value.nodes.values():
        budget = node.journal.options["capture_budget_seconds"]
        assert 120 < budget <= 180
        assert node.publisher.journal.plan["duration_seconds"] == budget
        assert node.journal.plan[-1]["spec"]["activeDeadlineSeconds"] == budget + 50
        assert node.publisher.journal.items[-1]["spec"]["activeDeadlineSeconds"] == budget + 20
        assert node.journal.snapshot()["created_count"] == 0
    assert all(method != "POST" for method, *_ in p.calls)


@pytest.mark.parametrize("offset", [0, -1, 481])
def test_capture_horizon_rejected_before_first_node_key_or_directory(prepared, offset):
    from datetime import UTC

    p = prepared
    group = copy.deepcopy(p.s.group)
    group["deadline"] = (datetime.now(UTC) + timedelta(seconds=offset)).isoformat()
    with pytest.raises(ValueError, match="ScheduledObservationFactoryRejected"):
        p.factory.build(next(iter(p.s.boots)), group, p.s.pods, p.s.boots)
    assert not p.factory.built and not p.factory.retained and not p.calls


@pytest.mark.parametrize("remaining,expected", [(0.001, 121), (180, 300), (360, 480), (480, 600)])
def test_capture_budget_covers_original_deadline_without_deadline_renewal(remaining, expected):
    from datetime import UTC

    now = datetime(2026, 11, 7, tzinfo=UTC)
    group = {"deadline": (now + timedelta(seconds=remaining)).isoformat()}
    before = copy.deepcopy(group)
    assert factory_module.capture_budget(group, now) == expected and group == before


def test_naive_capture_clock_or_deadline_never_claims_a_usable_window():
    from datetime import UTC

    now = datetime(2026, 11, 7, tzinfo=UTC)
    for group, clock in (
        ({"deadline": "2026-11-07T00:01:00"}, now),
        ({"deadline": "2026-11-07T00:01:00+00:00"}, now.replace(tzinfo=None)),
    ):
        with pytest.raises(ValueError, match="ScheduledObservationFactoryRejected"):
            factory_module.capture_budget(group, clock)


def test_original_node_directory_is_synced_before_source_material(prepared, monkeypatch):
    p = prepared
    original = factory_module.create_directory
    created = []

    def create(path):
        result = original(path)
        assert not (result / "source").exists()
        created.append(str(result))
        return result

    monkeypatch.setattr(factory_module, "create_directory", create)
    prepare(p)
    assert set(created) == {str(p.factory.directory / uid) for uid in p.s.boots}
    assert len(created) == 2 and p.calls == []


def test_node_directory_fsync_failure_preserves_attempt_before_source_or_API(prepared, monkeypatch):
    p = prepared
    from scripts import runtime_evidence_directory as evidence

    def failed(_fd):
        raise OSError("TEST directory fsync failed")

    with monkeypatch.context() as patch:
        patch.setattr(evidence.os, "fsync", failed)
        with pytest.raises(OSError):
            prepare(p)
    assert len(p.factory.built) == 1 and not p.factory.retained and p.calls == []
    uid = next(iter(p.factory.built))
    output = p.factory.directory / uid
    assert output.is_dir() and not list(output.iterdir())
    with pytest.raises(ValueError):
        prepare(p)
    assert output.is_dir() and not list(output.iterdir()) and p.calls == []


@pytest.mark.parametrize("index", [0, 1])
@pytest.mark.parametrize(
    "endpoint",
    [
        "https://kubernetes.default.svc:443",
        "https://10.0.0.1:443/k8s/clusters/local",
        "http://10.0.0.1:443",
        "https://8.8.8.8:443",
        "https://10.0.0.1",
        "https://10.0.0.1:443?query=forbidden",
        "https://user:TEST-only@10.0.0.1:443",
    ],
)
def test_future_observer_endpoint_rejected_before_provider_io_or_source_keys(
    prepared, tmp_path, monkeypatch, index, endpoint
):
    p = prepared
    configs = {uid: dict(cfg) for uid, cfg in p.nodes.items()}
    configs[list(configs)[index]]["api_server"] = endpoint
    original = p.factory
    value = factory_module.ScheduledObserverFactory(
        tmp_path / "bad-endpoint",
        original.owner,
        original.read_pods,
        original.read_lws,
        original.registration_api.client,
        original.kubernetes,
        configs,
        p.admission,
        original.product,
        original.ca,
        original.ca_sha256,
    )
    monkeypatch.setattr(
        factory_module.renderer, "load_target", lambda *a: pytest.fail("provider IO")
    )
    with pytest.raises(ValueError, match="LiveSessionAPIServerInvalid"):
        value.preflight()
    assert not value.built and not value.retained and not list(value.directory.iterdir())
    assert not p.calls and not query(p.h, "SELECT * FROM control.observation_sources")
    assert not query(p.h, "SELECT * FROM control.ledger")


def capacity_factory(p, tmp_path, *, fault=None):
    from test_runtime_support_capacity import make_original, resources

    from scripts import runtime_support_capacity as capacity

    holders = {}
    targets = [row[0] for row in p.s.rows]
    for i, target in enumerate(targets):
        holders[target["node_uid"]] = dict(
            apiVersion="v1",
            kind="Pod",
            metadata=dict(name="test-held-" + str(i), namespace=target["system_namespace"]),
            spec=dict(
                nodeName=target["node"], containers=[dict(name="installer", resources=resources())]
            ),
        )
    if fault == "node":
        next(iter(holders.values()))["spec"]["nodeName"] = "test-other-node"
    guard = make_original(capacity.portfolio(holders), tmp_path, targets[0]["system_namespace_uid"])
    if fault == "late-quota":
        read = guard.port.read_state

        def late():
            if len(guard.calls) == 2:
                for kind in ("spec", "status"):
                    guard.state["quota"][kind]["hard"]["limits.cpu"] = "2"
            return read()

        guard.port.read_state = late
        guard.port.pin = guard.port._policy()  # Explicit TEST provider setup only.
    elif fault == "namespace":
        guard.port.namespace_uid = guard.state["namespace"]["metadata"]["uid"] = str(uuid4())
        guard.port.pin = guard.port._policy()
    original = p.factory
    factory = factory_module.ScheduledObserverFactory(
        tmp_path / "capacity-factory",
        p.s.owner,
        p.s.read_pods,
        p.s.read_lws,
        original.registration_api.client,
        original.kubernetes,
        p.nodes,
        p.admission,
        original.product,
        original.ca,
        original.ca_sha256,
        support_capacity=SimpleNamespace() if fault == "fake-port" else guard.port,
    )
    return factory, guard


def test_capacity_preflight_uses_original_holders_before_registration_or_reservation(
    prepared, tmp_path
):
    p = prepared
    factory, guard = capacity_factory(p, tmp_path)
    value = controller.PairedObservationPreparation(
        p.s.owner, p.s.read_pods, p.s.read_lws, factory, p.s.boots
    )
    value.preflight()
    assert guard.calls == ["GET"] * 4 and not p.calls and not factory.retained
    assert not query(p.h, "SELECT * FROM control.observation_sources")
    assert not query(p.h, "SELECT * FROM control.ledger")
    assert all(t.child is None for t in guard.ports.values())


@pytest.mark.parametrize("fault", ["late-quota", "namespace", "node", "fake-port", "changed-port"])
def test_capacity_late_change_wrong_scope_or_owner_cannot_reach_existing_central_effects(
    prepared, tmp_path, fault
):
    p = prepared
    with pytest.raises(ValueError):
        factory, guard = capacity_factory(p, tmp_path, fault=fault)
        if fault == "changed-port":
            factory.support_capacity = None
        factory.preflight()
    assert not p.calls and not query(p.h, "SELECT * FROM control.observation_sources")
    assert not query(p.h, "SELECT * FROM control.ledger")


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


@pytest.mark.parametrize("offset_ms", [0, 1, 1000])
def test_current_deadline_has_specific_diagnosis_without_renewal_or_effects(prepared, offset_ms):
    p = prepared
    deadline = datetime.fromisoformat(p.s.group["deadline"])
    now = [deadline - timedelta(milliseconds=1)]
    p.value = controller.PairedObservationPreparation(
        p.s.owner, p.s.read_pods, p.s.read_lws, p.factory, p.s.boots, clock=lambda: now[0]
    )
    prepare(p)
    uid = next(iter(p.value.nodes))
    now[0] = deadline + timedelta(milliseconds=offset_ms)
    with pytest.raises(controller.PreparationDeadlineExceeded) as caught:
        p.value.advance_once(uid)
    assert caught.value.deadline == deadline and caught.value.observed_at == now[0]
    assert str(caught.value) == "PairedObservationPreparationDeadlineExceeded"
    assert not p.calls and not query(p.h, "SELECT * FROM control.observation_sources")
    assert all(n.journal.snapshot()["created_count"] == 0 for n in p.value.nodes.values())
    assert p.value.phase == "prepared" and not p.value.cleanup_started


@pytest.mark.parametrize("counts", [(5, 4), (4, 5)])
def test_expiry_after_partial_two_node_create_retains_history_and_allows_exact_cleanup(
    prepared, counts
):
    p = prepared
    deadline = datetime.fromisoformat(p.s.group["deadline"])
    now = [deadline - timedelta(seconds=1)]
    p.value = controller.PairedObservationPreparation(
        p.s.owner, p.s.read_pods, p.s.read_lws, p.factory, p.s.boots, clock=lambda: now[0]
    )
    prepare(p)
    for (uid, node), count in zip(p.value.nodes.items(), counts, strict=True):
        assert p.value.advance_once(uid) == "RegistrationConfirmed"
        for _ in range(count):
            assert p.value.advance_once(uid) == "NRIObjectCreated"
        assert not node.journal.snapshot()["stage_accepted"]
    retained = {u: n.journal.snapshot() for u, n in p.value.nodes.items()}
    central_calls = copy.deepcopy(p.calls)
    node_calls = {u: copy.deepcopy(n.api.calls) for u, n in p.value.nodes.items()}
    now[0] = deadline
    for uid in p.value.nodes:
        with pytest.raises(controller.PreparationDeadlineExceeded):
            p.value.advance_once(uid)
    assert {u: n.journal.snapshot() for u, n in p.value.nodes.items()} == retained
    assert p.calls == central_calls
    assert {u: n.api.calls for u, n in p.value.nodes.items()} == node_calls
    # Real failure may be followed by central ApiAbsent/member disappearance.
    # Cleanup uses original known UID journals, never a healthy execution graph.
    p.s.live[0]["state"] = "ApiAbsent"
    p.s.live[1].clear()
    for uid, node in p.value.nodes.items():
        # The TEST API inventory is shared by both nodes. Preserve the peer's
        # objects while deleting only this journal's exact known paths/UIDs.
        own_uids = {obj["uid"] for obj in retained[uid]["created"]}
        expected_objects = {
            path: copy.deepcopy(obj)
            for path, obj in node.api.objects.items()
            if obj["metadata"]["uid"] not in own_uids
        }
        assert len(node.api.objects) - len(expected_objects) == len(own_uids)
        for _ in range(2 * retained[uid]["created_count"]):
            if node.journal.snapshot()["api_objects_cleanup_complete"]:
                break
            p.value.cleanup_once(uid)
        final = node.journal.snapshot()
        assert final["api_objects_cleanup_complete"] and node.api.objects == expected_objects
        assert final["created_count"] == retained[uid]["created_count"]
        assert final["event_head"] != retained[uid]["event_head"]
        assert all(o["absent"] for o in final["created"])
        assert not final["physical_or_gpu_release_verified"]
        assert not final["accounting_or_credit_authority"]
    assert p.calls == central_calls  # No refund, central stop or implicit source revoke.
    assert len(query(p.h, "SELECT * FROM control.observation_sources")) == 2
    assert not query(p.h, "SELECT * FROM control.ledger")
    assert not query(p.h, "SELECT * FROM control.usage_intervals")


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


def test_compact_pair_waits_for_both_current_pods_and_signed_prefixes(prepared, monkeypatch):
    from gpu_platform_evidence.observation import signed
    from test_observation_ingest import batches

    from scripts.runtime_compact_observer import CompactScheduledPair

    p = prepared
    pair = CompactScheduledPair(p.factory)
    visible = {}
    from urllib.parse import parse_qs, urlsplit

    def list_pod(path):
        name = parse_qs(urlsplit(path).query)["fieldSelector"][0].removeprefix("metadata.name=")
        return dict(
            apiVersion="v1", kind="PodList", items=[visible[name]] if name in visible else []
        )

    monkeypatch.setattr(p.factory.kubernetes, "get", list_pod, raising=False)

    def advance():
        return pair.advance(p.s.group, p.s.pods, p.s.boots, lambda: None)

    assert not advance()
    originals = (p.factory.directory / "compact-pair.json").read_bytes()
    assert len(json.loads(originals)["sources"]) == 2
    for index, source in enumerate(pair.sources.values()):
        reg = source.registration
        assert reg.registration_confirmed()
        path = reg.directory
        assert (path / "compact-stage.json").stat().st_mode & 0o777 == 0o600
        pod = copy.deepcopy(source.pod)
        pod["metadata"].update(uid=str(uuid4()), resourceVersion="10")
        pod["spec"]["nodeName"] = source.node_name
        pod["status"] = dict(
            phase="Running",
            containerStatuses=[
                dict(
                    name=c["name"],
                    ready=True,
                    restartCount=0,
                    containerID="containerd://" + str(uuid4()),
                    imageID=pod["metadata"]["annotations"]["gpu-platform.dev/image-id"],
                    state=dict(running=dict(startedAt="2026-12-04T00:00:00Z")),
                )
                for c in pod["spec"]["containers"]
            ],
        )
        visible[pod["metadata"]["name"]] = pod
        assert not advance()
        key = (path / "source/private.key").read_text().strip()
        token = (path / "source.token").read_text().strip()
        for batch in batches(reg.registered)[:2]:
            response = p.h.client.post(
                "/internal/v1/observation-batches",
                json=signed(key, reg.registered, batch),
                headers={"Authorization": "Bearer " + token},
            )
            assert response.status_code == 200
        assert advance() == (index == 1)
    assert advance() and (p.factory.directory / "compact-pair.json").read_bytes() == originals
    pod["metadata"]["uid"] = str(uuid4())
    with pytest.raises(ValueError, match="CompactSourceSessionChanged"):
        advance()


@pytest.mark.parametrize("isolated_storage", [False, True])
def test_compact_installer_recovers_one_helm_response_and_checks_both_policies(
    prepared, tmp_path, isolated_storage
):
    from scripts import install_scheduled_compact_observers as installer
    from scripts import nri_s1_live_session_lifecycle as lifecycle

    p = prepared
    sources = {}
    for uid in p.nodes:
        src = p.factory.build_compact(uid, p.s.group, p.s.pods, p.s.boots)
        src.registration.register_once()
        sources[uid] = src.registration.registered["registration"]["source_id"]
    state = tmp_path / "installer"
    state.mkdir(mode=0o700)
    uid = next(iter(sources))
    root = p.factory.directory / uid
    binding = installer.private_json(root / "source/binding.json")
    idx = dict(**binding["group"], sources=sources)
    cfg = p.nodes[uid]
    approval = dict(
        nodes={
            uid: {
                k: cfg[k]
                for k in (
                    "target_file",
                    "host_impact_file",
                    "image_id",
                    "image_ref",
                    "api_server",
                    "api_ca_sha256",
                )
            }
        },
        product=dict(
            **p.factory.product, ca_file=root / "product-ca.pem", ca_sha256=p.factory.ca_sha256
        ),
        cluster_uid=binding["cluster_uid"],
    )
    subject = p.factory.kubernetes.subject
    api = cfg["api"]
    system_namespace = installer.renderer.load_target(cfg["target_file"])["system_namespace"]
    if isolated_storage:
        approval.update(
            binding_slot={"namespace": system_namespace},
            workspace=binding["namespace"],
            scope_id=str(uuid4()),
        )

    def factory(target):
        api.scope_verified = False
        return api

    def open_node():
        return installer.NodeInstall(root, uid, approval, idx, factory, state, subject)

    installs = []

    def helm(name, ns, values):
        assert ns == (binding["namespace"]["name"] if isolated_storage else system_namespace)
        assert values["session"]["metadata"]["namespace"] == system_namespace
        if isolated_storage:
            assert values["releaseWorkspace"] == {
                "uid": binding["namespace"]["uid"],
                "scopeID": approval["scope_id"],
                "observerNamespace": system_namespace,
            }
        installs.append(name)
        for obj in [values["session"], *values["policies"]]:
            item = copy.deepcopy(obj)
            item["metadata"].setdefault("annotations", {}).update(
                {"meta.helm.sh/release-name": name, "meta.helm.sh/release-namespace": ns}
            )
            api.request("POST", lifecycle._collection_path(item), item)
        raise OSError("lost Helm response")

    def step(node):
        return node.advance(lambda: None, helm, lambda name, ns: "deployed")

    n = open_node()
    try:
        for _ in range(6):
            assert not step(n)
        api.access_requests.clear()
        stage_terminal(api, n.journal)
        (pod,) = api.stage_pods
        message = api.logs[(pod["metadata"]["namespace"], pod["metadata"]["name"], "source-stage")]
        pod["status"]["containerStatuses"][0]["state"]["terminated"]["message"] = message
        api.logs.clear()
        assert not step(n) and n.journal.snapshot()["stage_accepted"]
        assert not any(a.get("subresource") == "log" for a in api.access_requests)
        with pytest.raises(OSError, match="lost Helm response"):
            step(n)
    finally:
        n.journal.close()
    n = open_node()
    try:
        assert step(n) and len(installs) == 1
        policy = api.objects[lifecycle._path(n.items[-2])]
        policy["metadata"]["annotations"]["meta.helm.sh/release-name"] = "another-release"
        with pytest.raises(ValueError, match="ObserverHelmOwnerChanged"):
            step(n)
        assert len(installs) == 1
    finally:
        n.journal.close()


def test_compact_install_pair_replay_is_read_only_after_deadline(prepared, tmp_path):
    from datetime import UTC

    from scripts import install_scheduled_compact_observers as installer
    from scripts import nri_s1_live_session_lifecycle as lifecycle
    from scripts.runtime_compact_observer import CompactScheduledPair

    p = prepared
    p.factory.kubernetes.get = lambda path: {"apiVersion": "v1", "kind": "PodList", "items": []}
    pair = CompactScheduledPair(p.factory)
    assert not pair.advance(p.s.group, p.s.pods, p.s.boots, lambda: None)
    nodes = {}
    subject = p.factory.kubernetes.subject
    scope_id = str(uuid4())
    now = datetime.now(UTC)
    for uid, cfg in p.nodes.items():
        api = cfg["api"]
        src = pair.sources[uid].registration
        binding = installer.private_json(src.directory / "source/binding.json")
        ns = binding["namespace"]["name"]
        api.namespaces[ns]["metadata"]["annotations"] = {"gpu-platform.dev/serving-scope": scope_id}
        api.objects[
            f"/apis/leaderworkerset.x-k8s.io/v1/namespaces/{ns}/leaderworkersets/{p.s.lws['metadata']['name']}"
        ] = p.s.lws
        for pod in p.s.pods:
            meta = copy.deepcopy(pod)
            meta["metadata"]["ownerReferences"] = [
                dict(
                    kind="LeaderWorkerSet",
                    apiVersion=p.s.lws["apiVersion"],
                    name=p.s.lws["metadata"]["name"],
                    uid=p.s.lws["metadata"]["uid"],
                    controller=True,
                )
            ]
            api.objects[lifecycle._path(meta)] = meta
        nodes[uid] = {
            k: str(cfg[k])
            for k in (
                "target_file",
                "host_impact_file",
                "image_id",
                "image_ref",
                "api_server",
                "api_ca_sha256",
            )
        }
    approval = dict(
        nodes=nodes,
        cluster_uid=binding["cluster_uid"],
        scope_id=scope_id,
        workspace=binding["namespace"],
        attempt_id=binding["group"]["attempt_id"],
        expires_at=(now + timedelta(minutes=5)).isoformat(),
        product=dict(
            **p.factory.product,
            ca_file=str(src.directory / "product-ca.pem"),
            ca_sha256=p.factory.ca_sha256,
        ),
    )

    def transport(target):
        api = p.nodes[target["node_uid"]]["api"]
        api.scope_verified = False
        return api

    installs = []

    def install(name, namespace, values):
        api = p.nodes[values["session"]["metadata"]["annotations"]["gpu-platform.dev/node-uid"]][
            "api"
        ]
        for item in [values["session"], *values["policies"]]:
            item = copy.deepcopy(item)
            item["metadata"].setdefault("annotations", {}).update(
                {"meta.helm.sh/release-name": name, "meta.helm.sh/release-namespace": namespace}
            )
            api.request("POST", lifecycle._collection_path(item), item)
        installs.append(name)

    def progress(_):
        for uid, cfg in p.nodes.items():
            api = cfg["api"]
            j = p.factory.retained[uid]["nri_journal"]
            if lifecycle._path(j.plan[lifecycle.STAGE_INDEX]) in api.objects:
                stage_terminal(api, j)
                (pod,) = api.stage_pods
                # Kubernetes keeps the original stage Pod UID on later reads.
                if "stage_uid" in cfg:
                    pod["metadata"]["uid"] = cfg["stage_uid"]
                cfg["stage_uid"] = pod["metadata"]["uid"]
                pod["status"]["containerStatuses"][0]["state"]["terminated"]["message"] = api.logs[
                    (pod["metadata"]["namespace"], pod["metadata"]["name"], "source-stage")
                ]

    args = (
        p.factory.directory,
        approval,
        tmp_path / "install-state",
        transport,
        subject,
        install,
        lambda name, ns: "deployed",
    )
    result = installer.run_pair(*args, clock=lambda: now, pause=progress)
    assert result["releases"] == sorted(installs) and len(installs) == 2
    for cfg in p.nodes.values():
        cfg["api"].calls.clear()
    assert (
        installer.run_pair(*args, clock=lambda: now + timedelta(hours=2), pause=progress) == result
    )
    assert all(method == "GET" for cfg in p.nodes.values() for method, _ in cfg["api"].calls)
