"""Fresh local pidfd/TLS DB and synthetic handoff transport; no GPU authority."""

import copy
import json
from contextlib import ExitStack
from types import SimpleNamespace
from uuid import uuid4

import psycopg
import pytest
from gpu_platform_evidence import canonical, digest
from psycopg import sql
from test_pilot_cpu_consumer import cpu_pod, inputs
from test_pilot_cpu_consumer import database as database
from test_pilot_cpu_consumer import processes as processes
from test_pilot_gateway_recovery import API
from test_serving_groups import prepared_group

from scripts import pilot_cpu_consumer as cpu
from scripts import pilot_gateway_recovery as core
from scripts import pilot_user_worker_handoff as handoff
from scripts.release_pilot_kubernetes_bundle import _product_pod_spec


def case_value():
    _, pod, node = cpu_pod()
    pod["metadata"]["name"] = handoff.NAME + "-TEST"
    pod["metadata"]["name"] = pod["metadata"]["name"].lower()
    pod["spec"]["serviceAccountName"] = "gpu-platform-route"
    target = cpu.capture(pod, node, pod["status"]["containerStatuses"][0]["imageID"])
    original = dict(
        apiVersion="apps/v1",
        kind="Deployment",
        metadata=dict(
            name=handoff.NAME,
            namespace=target["namespace"],
            uid=str(uuid4()),
            resourceVersion="1",
            annotations={},
        ),
        spec=dict(replicas=1, template=dict(spec=copy.deepcopy(pod["spec"]))),
    )
    return handoff.build(original, target, "10.42.1.22", dict(name="TEST"), {}, str(uuid4()))


@pytest.fixture
def plan(tmp_path):
    value = case_value()
    directory = tmp_path / "handoff"
    directory.mkdir(mode=0o700)
    api = API({tuple(value["changes"]["pause"]["key"]): value["original"]})
    return value, directory, api


def cas(value, directory, api, arm=lambda: None):
    handoff.validate(value)
    return core.guarded_cas_step(
        api,
        directory,
        value,
        "pause",
        order=("pause",),
        contract=handoff.CONTRACT,
        marker=handoff.MARKER,
        before_intent=arm,
    )


def test_only_replica_changes_and_original_CPU_capture_supports_explicit_user_profile(plan):
    value, directory, api = plan
    assert handoff.validate(value) == value
    desired = copy.deepcopy(value["original"]["spec"])
    desired["replicas"] = 0
    assert value["changes"]["pause"]["desired"] == desired
    calls = []
    first = cas(value, directory, api, lambda: calls.append("armed-before-intent"))
    again = cas(value, directory, api, lambda: pytest.fail("no new watcher on completed replay"))
    assert (
        first["CAS"] == 1
        and again["CAS"] == 0
        and api.posts == 1
        and calls == ["armed-before-intent"]
    )
    assert not first["accounting_or_fence_authority"]
    assert core.cas_done(directory, value, "pause", contract=handoff.CONTRACT)


@pytest.mark.parametrize(
    "fault", ["replicas", "UID", "namespace", "target-name", "marker", "code", "extra"]
)
def test_modified_handoff_plan_fails_before_any_CAS(plan, fault):
    value, directory, api = plan
    if fault == "replicas":
        value["changes"]["pause"]["desired"]["replicas"] = 2
    elif fault == "UID":
        value["changes"]["pause"]["uid"] = str(uuid4())
    elif fault == "namespace":
        value["changes"]["pause"]["key"][1] = "kube-system"
    elif fault == "target-name":
        value["target"]["pod_name"] = "gpu-platform-serving-scope-worker-foreign"
    elif fault == "marker":
        value["generation"] = "not-a-UUID"
    elif fault == "code":
        value["code_sha256"]["consumer"] = "f" * 64
    else:
        value["extra"] = "TEST"
    with pytest.raises((ValueError, KeyError)):
        cas(value, directory, api)
    assert api.posts == 0


@pytest.mark.parametrize("loss", ["before", "after"])
def test_shared_original_CAS_core_retains_lost_response_without_resend(plan, loss):
    value, directory, api = plan
    api.failure = loss
    with pytest.raises(TimeoutError):
        cas(value, directory, api)
    assert (directory / "intent-pause.json").exists()
    api.failure = None
    if loss == "before":
        with pytest.raises(ValueError, match="OutcomeUnknownNoResend"):
            cas(value, directory, api)
    else:
        assert cas(value, directory, api)["CAS"] == 0
    assert api.posts == 1


@pytest.mark.parametrize("fault", ["revoked-after-arm", "arm-failed", "directory", "RV", "intent"])
def test_arm_or_current_race_never_leads_to_blind_effect(plan, fault):
    value, directory, api = plan

    def arm():
        assert not (directory / "intent-pause.json").exists()
        if fault == "revoked-after-arm":
            api.revoked = True
        elif fault == "arm-failed":
            raise TimeoutError("TEST watcher not armed")
        elif fault == "directory":
            directory.rename(directory.with_name("retained"))
            directory.mkdir(mode=0o700)
        elif fault == "RV":
            api.objects[tuple(value["changes"]["pause"]["key"])]["metadata"]["resourceVersion"] = (
                "20"
            )
        else:
            path = directory / "intent-pause.json"
            path.write_bytes(canonical(dict(foreign=True)))
            path.chmod(0o600)

    with pytest.raises((ValueError, TimeoutError)):
        cas(value, directory, api, arm)
    assert api.posts == 0


def test_user_CPU_profile_real_local_pidfd_exit_observation(processes):
    value = case_value()["target"]
    inspect, identity = inputs(value, processes)
    result = []

    def emit(row):
        result.append(row)
        if row["phase"] == "armed":
            for child in processes:
                child.stdin.close()

    cpu.watch(
        value, emit, inspect=inspect, identity=identity, boot=lambda: value["boot_id"], seconds=5
    )
    assert cpu.verify_exit(value, *result)["cpu_process_exit_observed"]


@pytest.mark.parametrize("fault", [None, "boot", "busy", "empty", "visibility", "runtime"])
def test_complete_post_exit_census_is_not_API_absence(plan, fault):
    value, _, _ = plan
    clock = [0]

    def fail():
        raise PermissionError("TEST incomplete visibility")

    kwargs = dict(
        visibility=fail if fault == "visibility" else lambda: None,
        ready=fail if fault == "runtime" else lambda: None,
        census=lambda _: dict(
            scanned=0 if fault == "empty" else 30,
            matching_CPU_processes=[dict(pid=12)] if fault == "busy" else [],
        ),
        boot=lambda: str(uuid4()) if fault == "boot" else value["target"]["boot_id"],
        clock=lambda: clock[0],
        pause=lambda n: clock.__setitem__(0, clock[0] + n),
        seconds=1,
    )
    if fault:
        with pytest.raises((ValueError, PermissionError)):
            cpu.retired_census(value["target"], **kwargs)
    else:
        proof = cpu.retired_census(value["target"], **kwargs)
        assert (
            len(proof["complete_censuses"]) == 2
            and not proof["physical_release_or_fence_authority"]
        )


@pytest.mark.parametrize(
    "fault",
    [
        None,
        "CPU-busy",
        "CPU-empty",
        "CPU-target",
        "CPU-contract",
        "GPU-authority",
        "DB-peer",
        "DB-command",
        "DB-TLS",
        "DB-readonly",
        "DB-address",
    ],
)
def test_cpu_and_own_role_DB_both_required_without_GPU_authority(plan, fault):
    value, _, _ = plan
    observation = dict(
        contract=cpu.CONTRACT,
        target=copy.deepcopy(value["target"]),
        physical_release_or_fence_authority=False,
        complete_censuses=[
            dict(scanned=30, matching_CPU_processes=[]),
            dict(scanned=31, matching_CPU_processes=[]),
        ],
    )
    sample = dict(
        verify_full_TLS=True,
        read_only_transaction=True,
        retired_address=value["retired_address"],
        other_sessions=[],
        active_serving_commands=0,
        physical_release_or_fence_authority=False,
    )
    if fault == "CPU-busy":
        observation["complete_censuses"][1]["matching_CPU_processes"] = [dict(pid=12)]
    elif fault == "CPU-empty":
        observation["complete_censuses"][0]["scanned"] = 0
    elif fault == "CPU-target":
        observation["target"]["pod_uid"] = str(uuid4())
    elif fault == "CPU-contract":
        observation["contract"] = "TEST-foreign"
    elif fault == "GPU-authority":
        observation["physical_release_or_fence_authority"] = True
    elif fault == "DB-peer":
        sample["other_sessions"] = [dict(pid=20)]
    elif fault == "DB-command":
        sample["active_serving_commands"] = 1
    elif fault == "DB-TLS":
        sample["verify_full_TLS"] = False
    elif fault == "DB-readonly":
        sample["read_only_transaction"] = False
    elif fault == "DB-address":
        sample["retired_address"] = "10.42.1.99"
    if fault:
        with pytest.raises(ValueError):
            handoff.verify_closure(value, observation, sample)
    else:
        assert handoff.verify_closure(value, observation, sample) is None


@pytest.fixture
def serving_database(database, h):
    connection, role, ca, sha, dsn = database
    with psycopg.connect(h.dsn, autocommit=True) as admin:
        admin.execute(
            sql.SQL("GRANT SELECT ON control.serving_commands TO {}").format(sql.Identifier(role))
        )
    return connection, role, ca, sha, dsn


def test_real_readonly_DB_keeps_gateway_peer_and_historical_Unknown(serving_database, h):
    connection, role, ca, sha, dsn = serving_database

    def sample():
        return cpu.serving_sample(
            connection, role, "consumer-db.example.test", ca, sha, "10.42.1.22"
        )

    peer = psycopg.connect(dsn, autocommit=True)
    try:
        first = sample()
        assert first["other_sessions"] == [] and first["active_serving_commands"] == 0
        assert peer.info.backend_pid in [r["pid"] for r in first["same_role_other_sessions"]]
        prepared_group(h)
        assert sample()["active_serving_commands"] == 1
        with h.db.uow() as u:
            group = u.serving_groups.candidates(limit=1)[0]
            command = u.serving_groups.next_command(group["id"])
            issued = u.serving_groups.issue(command)
            u.commit()
        assert sample()["active_serving_commands"] == 1
        with h.db.uow() as u:
            assert u.serving_groups.complete(issued, "Unknown")
            u.commit()
        assert sample()["active_serving_commands"] == 0
        assert peer.execute("SELECT 1").fetchone() == (1,)
        with psycopg.connect(h.dsn, autocommit=True) as admin:
            assert admin.execute(
                "SELECT state FROM control.serving_commands WHERE id=%s", (issued["id"],)
            ).fetchone() == ("Unknown",)
    finally:
        peer.close()


@pytest.mark.parametrize("fault", ["role", "SNI", "CA", "transaction", "address"])
def test_serving_DB_identity_staleness_is_rejected(serving_database, fault):
    connection, role, ca, sha, _ = serving_database
    if fault == "role":
        role = "foreign"
    elif fault == "CA":
        sha = "a" * 64
    elif fault == "transaction":
        connection.execute("BEGIN")
    with pytest.raises(ValueError):
        cpu.serving_sample(
            connection,
            role,
            "wrong.example.test" if fault == "SNI" else "consumer-db.example.test",
            ca,
            sha,
            "10.42.1.22/0" if fault == "address" else "10.42.1.22",
        )
    if fault == "transaction":
        connection.rollback()


@pytest.fixture
def custody(tmp_path):
    ns = "gpu-platform-pilot-release-test"
    original_body = dict(
        apiVersion="apps/v1",
        kind="Deployment",
        metadata=dict(name=handoff.NAME, namespace=ns),
        spec=dict(
            replicas=1,
            template=dict(
                spec=_product_pod_spec(
                    "runtime:old",
                    "gpu-platform-private-inputs",
                    [
                        "gpu-platform-server",
                        "user-serving-worker",
                        "--config",
                        "/runtime/config.json",
                    ],
                    restart="Always",
                    route_identity="gpu-platform-route",
                    database_role="user-serving-worker",
                )
            ),
        ),
    )
    original = copy.deepcopy(original_body)
    uid = str(uuid4())
    session = str(uuid4())
    original["metadata"].update(
        uid=uid,
        resourceVersion="1",
        annotations={
            "gpu-platform.dev/fresh-install-session": session,
            "gpu-platform.dev/fresh-install-body": digest(original_body),
        },
    )
    p = dict(
        cluster_uid=str(uuid4()),
        product_namespace=dict(name=ns, uid=str(uuid4())),
        node=dict(uid=str(uuid4())),
        image=dict(reference="runtime:new", config_id="sha256:" + "b" * 64),
    )
    before = dict(deployments=[original], expected_current_image="runtime:old")
    receipt = dict(
        contract=handoff.runtime.RECEIPT_CONTRACT,
        cluster_uid=p["cluster_uid"],
        namespace_uid=p["product_namespace"]["uid"],
        node_uid=p["node"]["uid"],
        image=p["image"]["reference"],
        image_id=p["image"]["config_id"],
        secret_non_release_values_preserved=True,
        deployments=[dict(name=handoff.NAME, deployment_uid=uid)],
        release="v0.829",
        release_manifest_sha256="c" * 64,
    )
    receipt["receipt_sha256"] = digest(receipt)

    def put(name, value):
        path = tmp_path / name
        path.write_bytes(canonical(value))
        path.chmod(0o600)
        return handoff.pin(path)

    origin = dict(
        rollout_before=put("before.json", before), rollout_receipt=put("receipt.json", receipt)
    )
    record = dict(uid=uid, body_sha256=digest(original_body))
    g = SimpleNamespace(
        plan=dict(current_plan=p),
        documents={"60-runtime": [original_body]},
        ph=SimpleNamespace(session=session, rows=lambda *args: [record]),
    )
    return SimpleNamespace(
        g=g, origin=origin, before=before, receipt=receipt, record=record, put=put
    )


@pytest.mark.parametrize(
    "fault",
    [
        None,
        "receipt-node",
        "receipt-image",
        "receipt-contract",
        "before-command",
        "original-marker",
        "CREATE-UID",
    ],
)
def test_current_worker_must_descend_from_original_CREATE_and_normal_rollout(custody, fault):
    c = custody
    if fault == "receipt-node":
        c.receipt["node_uid"] = str(uuid4())
    elif fault == "receipt-image":
        c.receipt["image"] = "runtime:foreign"
    elif fault == "receipt-contract":
        c.receipt["contract"] = "TEST-foreign"
    elif fault == "before-command":
        c.before["deployments"][0]["spec"]["template"]["spec"]["containers"][0]["command"] = [
            "foreign"
        ]
    elif fault == "original-marker":
        c.before["deployments"][0]["metadata"]["annotations"][
            "gpu-platform.dev/fresh-install-session"
        ] = str(uuid4())
    elif fault == "CREATE-UID":
        c.record["uid"] = str(uuid4())
    if fault:
        c.receipt["receipt_sha256"] = digest(
            {k: v for k, v in c.receipt.items() if k != "receipt_sha256"}
        )
        c.origin["rollout_before"] = c.put("changed-before.json", c.before)
        c.origin["rollout_receipt"] = c.put("changed-receipt.json", c.receipt)
        with pytest.raises(ValueError):
            handoff.original_worker(c.g, c.origin)
    else:
        desired = handoff.original_worker(c.g, c.origin)
        assert desired["metadata"]["uid"] == c.record["uid"] and desired["spec"]["replicas"] == 1
        assert {row[2] for row in handoff.runtime._image_rows(desired["spec"])} == {"runtime:new"}


@pytest.fixture
def adapter(tmp_path, monkeypatch):
    value = case_value()
    directory = tmp_path / "adapter"
    directory.mkdir(mode=0o700)
    session_id = str(uuid4())
    docs = [
        dict(
            apiVersion="v1",
            kind="Secret",
            metadata=dict(name="test-" + role, namespace="test-gateway", annotations={}),
            data=dict(TEST="VEVTVA=="),
            immutable=True,
            type="Opaque",
        )
        for role in ("api", "worker")
    ]
    configuration = {}
    pins = []
    for doc in docs:
        row = copy.deepcopy(doc)
        uid = str(uuid4())
        row["metadata"].update(uid=uid, resourceVersion="1")
        row["metadata"]["annotations"].update(
            {
                "gpu-platform.dev/fresh-install-session": session_id,
                "gpu-platform.dev/fresh-install-body": digest(doc),
            }
        )
        configuration[tuple(handoff.install.object_key(doc))] = row
        pins.append(dict(key=handoff.install.object_key(doc), uid=uid))
    frame = dict(documents=docs)
    origin = {}
    for name, body in [
        ("gateway_plan", {}),
        ("gateway_context", {}),
        ("gateway_sealed", dict(resources=pins)),
        ("catalog_plan", {}),
        ("catalog_receipt", {}),
        ("activation_frame", frame),
    ]:
        path = directory / (name + ".json")
        path.write_bytes(canonical(body))
        path.chmod(0o600)
        origin[name] = handoff.pin(path)
    original = copy.deepcopy(value["original"])
    original["metadata"]["annotations"].update(
        {
            "gpu-platform.dev/fresh-install-session": str(uuid4()),
            "gpu-platform.dev/fresh-install-body": "a" * 64,
        }
    )
    value = handoff.build(
        original,
        value["target"],
        value["retired_address"],
        dict(name="TEST-helper", evidence=dict(uid=str(uuid4()))),
        origin,
        value["generation"],
    )
    (directory / handoff.PLAN).write_bytes(canonical(value))
    (directory / handoff.PLAN).chmod(0o600)
    state = SimpleNamespace(
        approved=True,
        update_allowed=True,
        gateway=True,
        history=True,
        CPU_busy=False,
        DB_busy=False,
        commands=0,
        arms=0,
    )
    backend = API({tuple(value["changes"]["pause"]["key"]): original})
    helper = dict(
        metadata=dict(name="TEST-helper", uid=value["helper"]["evidence"]["uid"]),
        spec=dict(hostPID=True),
    )

    class Remote:
        def get(self, key):
            if tuple(key) in configuration:
                return copy.deepcopy(configuration[tuple(key)])
            row = backend.get(key)
            if row:
                row["status"] = dict(replicas=row["spec"]["replicas"])
            return row

        def call(self, args, body=None):
            if args[0] == "replace":
                request = json.loads(body)
                if "--dry-run=server" in args:
                    return request
                return backend.replace(request)
            if args[:2] == ["get", "pod"]:
                return helper
            if args[:2] == ["get", "pods"]:
                return dict(items=[])
            if args[0] == "exec":
                request = json.loads(body)
                assert set(request) == {"consumer", "census", "target"}
                return dict(
                    contract=cpu.CONTRACT,
                    target=request["target"],
                    physical_release_or_fence_authority=False,
                    complete_censuses=[
                        dict(
                            scanned=30,
                            matching_CPU_processes=[dict(pid=12)] if state.CPU_busy else [],
                        )
                    ]
                    * 2,
                )
            raise AssertionError("TEST unexpected command")

    def guard(_):
        handoff.check(state.approved, "TESTApprovalRevoked")

    def current():
        handoff.check(state.history, "TESTHistoryChanged")

    s = handoff.Session.__new__(handoff.Session)
    s.directory, s.value, s.frame = directory, value, frame
    s.g = SimpleNamespace(
        stack=ExitStack(),
        plan={},
        fd=99,
        target=dict(context="test"),
        value=dict(subject="TEST-operator"),
        remote=Remote(),
        guard=guard,
    )
    s.output_current = s.g.stack.enter_context(core.journal_guard(directory))
    s.cat = lambda: handoff.check(state.approved, "TESTCatalogRevoked")
    s.ac = current
    s.ah = SimpleNamespace(
        session=session_id,
        rows=lambda kind, key: [
            dict(
                uid=configuration[tuple(key)]["metadata"]["uid"],
                body_sha256=digest(
                    next(doc for doc in docs if handoff.install.object_key(doc) == key)
                ),
            )
        ],
    )
    # Independent original UID pins: changing the live object must not change history.
    history_rows = {
        tuple(pin["key"]): dict(
            uid=pin["uid"],
            body_sha256=digest(
                next(doc for doc in docs if handoff.install.object_key(doc) == pin["key"])
            ),
        )
        for pin in pins
    }
    s.ah.rows = lambda kind, key: [history_rows[tuple(key)]]
    monkeypatch.setattr(handoff, "original_worker", lambda *args: copy.deepcopy(original))
    monkeypatch.setattr(
        handoff,
        "gateway_ready",
        lambda *args: (
            handoff.check(state.gateway, "TESTGatewayChildMissing") or dict(server_children=1)
        ),
    )
    monkeypatch.setattr(
        handoff, "_helper_evidence", lambda h, *args, **kwargs: dict(uid=h["metadata"]["uid"])
    )
    monkeypatch.setattr(
        handoff,
        "_access",
        lambda *args, **kwargs: handoff.check(
            state.update_allowed and kwargs["verb"] == "update", "TESTUpdateDenied"
        ),
    )
    s.watcher = None
    s.connection = None
    s.helper_args = lambda: handoff.live.gateway.install._base(99, s.g.target) + ["exec"]
    s.current_target = lambda: None
    s.sample = lambda: dict(
        verify_full_TLS=True,
        read_only_transaction=True,
        retired_address=value["retired_address"],
        other_sessions=[dict(pid=123)] if state.DB_busy else [],
        active_serving_commands=state.commands,
        same_role_other_sessions=[dict(pid=456)],
        physical_release_or_fence_authority=False,
    )

    def arm():
        state.arms += 1
        s.watcher = SimpleNamespace(
            poll=lambda: (
                None
                if backend.objects[tuple(value["changes"]["pause"]["key"])]["spec"]["replicas"] == 1
                else 0
            )
        )

    s.arm = arm
    yield SimpleNamespace(
        s=s,
        value=value,
        directory=directory,
        state=state,
        backend=backend,
        configuration=configuration,
        helper=helper,
    )
    s.g.stack.close()


def test_actual_adapter_methods_guard_single_CAS_closure_and_replay_without_new_watcher(adapter):
    a = adapter
    s = a.s
    result = core.guarded_cas_step(
        s,
        a.directory,
        a.value,
        "pause",
        order=("pause",),
        contract=handoff.CONTRACT,
        marker=handoff.MARKER,
        before_intent=s.arm,
    )
    assert result["CAS"] == 1 and a.backend.posts == a.state.arms == 1
    accepted = s.verify()
    assert (
        accepted["managed_gateway_user_consumers"] == 1
        and not accepted["physical_GPU_release_fence_or_accounting_authority"]
    )
    assert (
        core.guarded_cas_step(
            s,
            a.directory,
            a.value,
            "pause",
            order=("pause",),
            contract=handoff.CONTRACT,
            marker=handoff.MARKER,
            before_intent=s.arm,
        )["CAS"]
        == 0
    )
    assert s.verify() == accepted and a.backend.posts == a.state.arms == 1


@pytest.mark.parametrize(
    "fault",
    [
        "approval",
        "update",
        "gateway",
        "history",
        "central-UID",
        "central-marker",
        "central-spec",
        "config-UID",
        "config-body",
        "helper",
    ],
)
def test_actual_adapter_rejects_current_custody_or_authority_change_before_effect(adapter, fault):
    a = adapter
    central = a.backend.objects[tuple(a.value["changes"]["pause"]["key"])]
    if fault == "approval":
        a.state.approved = False
    elif fault == "update":
        a.state.update_allowed = False
    elif fault == "gateway":
        a.state.gateway = False
    elif fault == "history":
        a.state.history = False
    elif fault == "central-UID":
        central["metadata"]["uid"] = str(uuid4())
    elif fault == "central-marker":
        central["metadata"]["annotations"]["gpu-platform.dev/fresh-install-body"] = "f" * 64
    elif fault == "central-spec":
        central["spec"]["replicas"] = 2
    elif fault == "config-UID":
        next(iter(a.configuration.values()))["metadata"]["uid"] = str(uuid4())
    elif fault == "config-body":
        next(iter(a.configuration.values()))["data"]["TEST"] = "foreign"
    else:
        a.helper["metadata"]["uid"] = str(uuid4())
    with pytest.raises(ValueError):
        core.guarded_cas_step(
            a.s,
            a.directory,
            a.value,
            "pause",
            order=("pause",),
            contract=handoff.CONTRACT,
            marker=handoff.MARKER,
            before_intent=a.s.arm,
        )
    assert a.backend.posts == 0


@pytest.mark.parametrize("fault", ["CPU", "DB", "command"])
def test_pause_or_API_absence_cannot_complete_handoff_without_actual_closure(adapter, fault):
    a = adapter
    core.guarded_cas_step(
        a.s,
        a.directory,
        a.value,
        "pause",
        order=("pause",),
        contract=handoff.CONTRACT,
        marker=handoff.MARKER,
        before_intent=a.s.arm,
    )
    a.state.CPU_busy = fault == "CPU"
    a.state.DB_busy = fault == "DB"
    a.state.commands = int(fault == "command")
    with pytest.raises(ValueError):
        a.s.verify()
    assert not (a.directory / "handoff-complete.json").exists() and a.backend.posts == 1
    a.state.CPU_busy = a.state.DB_busy = False
    a.state.commands = 0
    assert a.s.verify()["managed_gateway_user_consumers"] == 1
    assert a.backend.posts == 1
