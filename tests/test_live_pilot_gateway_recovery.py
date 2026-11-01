"""Synthetic live transport + original local journal; never cluster acceptance."""

import copy
import hashlib
import json
from contextlib import ExitStack, contextmanager
from types import SimpleNamespace
from uuid import uuid4

import pytest
from gpu_platform_evidence import canonical, digest
from test_pilot_gateway_bundle import prepared as prepared
from test_pilot_gateway_recovery import API
from test_pilot_gateway_scope_handoff import case as case

from scripts import pilot_gateway_recovery as core
from scripts import pilot_gateway_scope_handoff as handoff
from scripts import run_pilot_gateway_recovery as live
from scripts.install_release_pilot_bundle import Installer, object_key


@pytest.fixture
def adapter(case, monkeypatch):
    private = case.prepared.tmp / "live-recovery"
    private.mkdir(mode=0o700)
    d = case.prepared.tmp / "new-engine-history"
    d.mkdir(mode=0o700)
    engine = Installer(d, dict(TEST="new canonical engine3"))
    desired = handoff.initial_objects(case.parent, case.value)
    for obj in desired:
        if obj["metadata"].get("namespace") == case.new["namespace"]:
            engine.create(obj, case.graph)
    engine.close()
    current = copy.deepcopy(case.parent["plan"])
    current["execution_namespace"] = case.value["execution_namespace"]
    anchors = [case.graph.objects[tuple(object_key(o))] for o in desired]
    plan = core.build(
        case.parent,
        current,
        anchors,
        [p["metadata"]["uid"] for p in case.graph.pods],
        str(uuid4()),
        scope_handoff=case.value,
    )
    (private / "recovery-plan.json").write_bytes(canonical(plan))
    (private / "recovery-plan.json").chmod(0o600)
    state = SimpleNamespace(
        revoked=False, busy=False, bad_CPU=False, code_changed=False, connections=0, closed=0
    )
    old_pods = copy.deepcopy(case.graph.pods)
    helper = dict(name="TEST-helper", evidence=dict(uid=str(uuid4())))
    value = dict(
        contract=live.CONTRACT,
        subject="TEST-operator",
        plan_file_sha256=hashlib.sha256((private / "recovery-plan.json").read_bytes()).hexdigest(),
        plan_sha256=plan["plan_sha256"],
        CPU_source_sha256=hashlib.sha256(live.CPU_SOURCE.read_bytes()).hexdigest(),
        helper=helper,
        CPU_target=dict(
            namespace=current["namespace"],
            node_uid=current["node"]["uid"],
            boot_id=current["node"]["boot_id"],
            retired_uids=plan["retired_uids"],
            retired_addresses=["10.42.1.20", "10.42.1.21"],
        ),
    )
    value["sha256"] = digest(value)
    (private / live.CONTEXT).write_bytes(canonical(value))
    (private / live.CONTEXT).chmod(0o600)
    session = live.Session.__new__(live.Session)
    session.directory, session.plan, session.value = private, plan, value
    session.output_current = lambda: None
    session.gc = session.pc = session.dc = lambda: None

    class History:
        events = []

        def __init__(self, objects):
            self.objects = objects
            self.session = objects[0]["metadata"]["annotations"][
                "gpu-platform.dev/fresh-install-session"
            ]

        def rows(self, kind, key):
            matches = [o for o in self.objects if object_key(o) == key]
            return [
                dict(
                    uid=o["metadata"]["uid"],
                    body_sha256=o["metadata"]["annotations"]["gpu-platform.dev/fresh-install-body"],
                )
                for o in matches
            ]

    session.gh = History(
        [o for o in anchors if o["metadata"].get("namespace") != case.new["namespace"]]
    )
    session.dh = History(
        [o for o in anchors if o["metadata"].get("namespace") == case.new["namespace"]]
    )
    session.ph = SimpleNamespace()
    session.peers = {}
    session.documents = {}
    session.guard_scope_handoff = lambda p: live.check(not state.revoked, "TESTApprovalRevoked")
    from psycopg.conninfo import make_conninfo

    session.db = SimpleNamespace(
        db=SimpleNamespace(
            dsn=make_conninfo(
                user="gp_serving_scope_worker",
                host=current["database"]["server_name"],
                hostaddr="127.0.0.1",
                port="5432",
                sslmode="verify-full",
                sslrootcert="/TEST/ca",
            )
        )
    )
    session.fd = 99
    session.target = {}
    monkeypatch.setattr(
        live,
        "_access",
        lambda *args, **kwargs: live.check(not state.revoked, "TESTPermissionRevoked"),
    )
    monkeypatch.setattr(
        live.preparation,
        "peer_objects",
        lambda *_: {
            k: dict(**current["peer_pods"][k], address=current[k]["address"])
            for k in ("database", "identity")
        },
    )
    monkeypatch.setattr(live, "_helper_evidence", lambda *_, **__: helper["evidence"])

    @contextmanager
    def connect(*_, **__):
        state.connections += 1
        try:
            yield object()
        finally:
            state.closed += 1

    monkeypatch.setattr(live.psycopg, "connect", connect)
    monkeypatch.setattr(
        live.cpu,
        "peer_sample",
        lambda *args: dict(
            consumers=[dict(pid=2)] if state.busy else [],
            verify_full_read_only_own_role=True,
            physical_release_fence_or_accounting_authority=False,
        ),
    )

    class Transport(API):
        lost = None

        def authorize(self, key):
            self.guard([])

        def dry_run(self, desired):
            return copy.deepcopy(desired)

        def create(self, desired):
            self.posts += 1
            if self.lost == "before":
                raise TimeoutError("TEST unknown before CREATE")
            row = copy.deepcopy(desired)
            row["metadata"].update(uid=str(uuid4()), resourceVersion="1")
            self.objects[tuple(object_key(row))] = row
            if self.lost == "after":
                raise TimeoutError("TEST unknown after CREATE")
            return copy.deepcopy(row)

        def guard(self, events):
            live.check(not state.revoked, "TESTRevoked")

        def call(self, args, body=None):
            if args[0] == "replace":
                request = json.loads(body)
                if "--dry-run=server" in args:
                    return copy.deepcopy(request)
                super().replace(request)
                if request["kind"] == "Deployment" and request["spec"]["replicas"] == 0:
                    role = (
                        "gateway-api"
                        if request["metadata"]["name"] == "gpu-platform-api"
                        else "gateway-worker"
                    )
                    case.graph.pods[:] = [
                        p
                        for p in case.graph.pods
                        if p["metadata"]["labels"]["app.kubernetes.io/component"] != role
                    ]
                elif request["kind"] == "Deployment":
                    key = "api" if request["metadata"]["name"] == "gpu-platform-api" else "worker"
                    pod = copy.deepcopy(old_pods[0 if key == "api" else 1])
                    pod["metadata"]["uid"] = str(uuid4())
                    pod["spec"] = copy.deepcopy(request["spec"]["template"]["spec"])
                    case.graph.pods.append(pod)
                return self.get(object_key(request))
            if args[:2] == ["get", "pods"]:
                return dict(items=copy.deepcopy(case.graph.pods))
            if args[:2] == ["get", "pod"]:
                return dict(metadata=dict(name="TEST-helper"), spec=dict(hostPID=True))
            if args[:2] == ["get", "replicasets"]:
                return dict(items=copy.deepcopy(case.graph.sets))
            if args[0] == "exec":
                target = json.loads(body)["target"]
                return dict(
                    target=target,
                    complete_host_CPU_cgroup_censuses=[
                        dict(
                            scanned=20,
                            matching_CPU_processes=[dict(pid=2)] if state.bad_CPU else [],
                        )
                    ]
                    * 2,
                    CRI_runtime_ready=True,
                    physical_release_fence_or_accounting_authority=False,
                )
            raise AssertionError("TEST unexpected command")

    transport = Transport({tuple(object_key(o)): o for o in anchors})
    session.remote = transport
    session.stack = ExitStack()
    yield SimpleNamespace(
        session=session, plan=plan, directory=private, state=state, transport=transport, case=case
    )


def test_live_adapter_reuses_five_CAS_and_replay_zero_with_actual_lineage_checks(adapter):
    s = adapter.session
    answers = [core.cas_step(s, adapter.directory, adapter.plan, step) for step in core.ORDER]
    assert [a["CAS"] for a in answers] == [1] * 5 and adapter.transport.posts == 5
    assert all(
        core.cas_step(s, adapter.directory, adapter.plan, step)["CAS"] == 0 for step in core.ORDER
    )
    assert not s.quiet["physical_release_fence_or_accounting_authority"]
    assert adapter.state.connections == 2 and adapter.state.closed == 0
    s.close()
    assert adapter.state.closed == 2


def test_each_CPU_DB_census_rechecks_both_roles_without_closing_shared_TLS_transport(adapter):
    for step in core.ORDER[:2]:
        core.cas_step(adapter.session, adapter.directory, adapter.plan, step)
    adapter.session.require_quiescence(adapter.plan)
    assert adapter.state.connections == 2 and adapter.state.closed == 0
    adapter.state.busy = True
    with pytest.raises(ValueError, match="DatabaseConsumersRemain"):
        adapter.session.require_quiescence(adapter.plan)
    assert adapter.state.connections == 2 and adapter.state.closed == 0
    adapter.session.close()
    assert adapter.state.closed == 2


@pytest.mark.parametrize("loss", ["before", "after"])
def test_live_adapter_lost_CAS_response_preserves_original_intent_without_resend(adapter, loss):
    adapter.transport.failure = loss
    with pytest.raises(TimeoutError):
        core.cas_step(adapter.session, adapter.directory, adapter.plan, "pause-api")
    adapter.transport.failure = None
    if loss == "before":
        with pytest.raises(ValueError, match="OutcomeUnknownNoResend"):
            core.cas_step(adapter.session, adapter.directory, adapter.plan, "pause-api")
    else:
        assert (
            core.cas_step(adapter.session, adapter.directory, adapter.plan, "pause-api")["CAS"] == 0
        )
    assert adapter.transport.posts == 1


@pytest.mark.parametrize(
    "fault", ["approval", "UID", "spec", "original-body-marker", "intent", "CPU", "DB"]
)
def test_live_current_guard_and_quiescence_fail_closed(adapter, fault):
    if fault in {"CPU", "DB"}:
        for step in core.ORDER[:2]:
            core.cas_step(adapter.session, adapter.directory, adapter.plan, step)
        adapter.state.bad_CPU = fault == "CPU"
        adapter.state.busy = fault == "DB"
        step = "policy"
        before = 2
    else:
        step = "pause-api"
        before = 0
        row = adapter.transport.objects[tuple(adapter.plan["changes"][step]["key"])]
        if fault == "approval":
            adapter.state.revoked = True
        elif fault == "UID":
            row["metadata"]["uid"] = str(uuid4())
        elif fault == "spec":
            row["spec"]["replicas"] = 3
        elif fault == "original-body-marker":
            row["metadata"]["annotations"]["gpu-platform.dev/fresh-install-body"] = "0" * 64
        else:
            path = adapter.directory / "intent-pause-api.json"
            path.write_bytes(canonical(dict(body={})))
            path.chmod(0o600)
    with pytest.raises((ValueError, KeyError)):
        core.cas_step(adapter.session, adapter.directory, adapter.plan, step)
    assert adapter.transport.posts == before


@pytest.mark.parametrize("fault", [None, "GPU", "privilege", "host", "command", "sidecar"])
def test_only_original_canonical_gateway_CPU_template_is_eligible(adapter, fault):
    spec = copy.deepcopy(adapter.plan["changes"]["pause-api"]["original"]["template"]["spec"])
    if fault == "GPU":
        spec["containers"][0]["resources"]["limits"]["nvidia.com/gpu"] = "1"
    elif fault == "privilege":
        spec["containers"][0]["securityContext"]["privileged"] = True
    elif fault == "host":
        spec["volumes"].append(dict(hostPath=dict(path="/")))
    elif fault == "command":
        spec["containers"][0]["command"] = ["python", "arbitrary-user-code"]
    elif fault == "sidecar":
        spec["containers"].append(copy.deepcopy(spec["containers"][0]))
    if fault:
        with pytest.raises(ValueError, match="NotTrustedCPU"):
            live.cpu_template(spec)
    else:
        assert live.cpu_template(spec) is None


@pytest.fixture
def sealing(adapter, monkeypatch):
    s = adapter.session
    for step in core.ORDER:
        core.cas_step(s, adapter.directory, adapter.plan, step)
    catalog = dict(
        objects=[],
        core=dict(scope_id=adapter.plan["scope_handoff"]["next_scope"]["scope_id"]),
        target=dict(
            execution_namespace=adapter.plan["current_plan"]["execution_namespace"]["name"],
            execution_namespace_uid=adapter.plan["current_plan"]["execution_namespace"]["uid"],
            product_namespace=adapter.plan["current_plan"]["namespace"],
        ),
        subject=s.value["subject"],
        consumers=[
            dict(
                uid=adapter.plan["changes"]["resume-" + key]["uid"],
                spec_sha256=digest(adapter.plan["changes"]["resume-" + key]["desired"]),
            )
            for key in ("api", "worker")
        ],
    )
    state = SimpleNamespace(checks=0, revoke_at=None)

    def make_session(args):
        s.stack = ExitStack()
        return s

    def current(args):
        state.checks += 1
        live.check(state.revoke_at != state.checks, "TESTCatalogRevoked")
        return dict(POST=0, DELETE=0, current_owner_scope_and_consumers_verified=True)

    monkeypatch.setattr(live, "Session", make_session)
    monkeypatch.setattr(live.catalog, "read_plan", lambda _: catalog)
    monkeypatch.setattr(live.catalog, "verify", lambda _: None)
    monkeypatch.setattr(live.catalog, "current", lambda *args: current(args))
    monkeypatch.setattr(live.catalog.route, "_read", lambda _: dict(grants=[]))
    monkeypatch.setattr(
        live.catalog,
        "api_for",
        lambda *args: SimpleNamespace(close=lambda: None, counts=dict(POST=0, DELETE=0)),
    )
    args = SimpleNamespace(catalog_directory="TEST", kubeconfig="TEST", database_url_file="TEST")
    yield SimpleNamespace(adapter=adapter, args=args, catalog=catalog, state=state)


def test_seal_original_installer_creates_two_new_UID_configs_and_exact_replay(sealing):
    result = live.seal(sealing.args)
    replay = live.seal(sealing.args)
    assert result["newly_created"] == 2 and replay["newly_created"] == 0
    assert result["resources"] == replay["resources"]
    assert len(result["Pod_UIDs"]) == 2 and result["catalog_current"]
    assert not result["gateway_TLS_or_GPU_or_accounting_acceptance"]
    assert sealing.adapter.transport.posts == 7 and sealing.state.checks > 2


@pytest.mark.parametrize(
    "fault", ["scope", "consumer", "Pod", "restart", "incomplete", "catalog-race"]
)
def test_seal_rejects_stale_or_revoked_catalog_and_Pod_before_CREATE(sealing, fault):
    a = sealing.adapter
    if fault == "scope":
        sealing.catalog["core"]["scope_id"] = str(uuid4())
    elif fault == "consumer":
        sealing.catalog["consumers"][0]["spec_sha256"] = "f" * 64
    elif fault == "Pod":
        a.case.graph.pods[0]["metadata"]["uid"] = a.plan["retired_uids"][0]
    elif fault == "restart":
        a.case.graph.pods[0]["status"]["containerStatuses"][0]["restartCount"] = 1
    elif fault == "incomplete":
        (a.directory / "done-resume-worker.json").unlink()
    else:
        sealing.state.revoke_at = 2
    with pytest.raises(ValueError):
        live.seal(sealing.args)
    assert a.transport.posts == 5


@pytest.mark.parametrize("loss", ["before", "after"])
def test_seal_unknown_CREATE_keeps_original_intent_without_blind_resend(sealing, loss):
    a = sealing.adapter
    a.transport.lost = loss
    with pytest.raises(TimeoutError):
        live.seal(sealing.args)
    a.transport.lost = None
    if loss == "before":
        with pytest.raises(ValueError, match="[Uu]nknown"):
            live.seal(sealing.args)
        assert a.transport.posts == 6
    else:
        result = live.seal(sealing.args)
        assert result["newly_created"] == 2 and a.transport.posts == 7


def test_seal_changed_new_Pod_cannot_reuse_saved_activation(sealing):
    live.seal(sealing.args)
    sealing.adapter.case.graph.pods[0]["metadata"]["uid"] = str(uuid4())
    with pytest.raises(ValueError):
        live.seal(sealing.args)
    assert sealing.adapter.transport.posts == 7


@pytest.mark.parametrize(
    "fault", [None, "UID", "privilege", "ownership", "404", "revoked", "receipt", "plan", "write"]
)
def test_shared_read_only_catalog_guard_rechecks_original_grant_UID_and_no_effects(
    tmp_path, monkeypatch, fault
):
    desired = dict(
        apiVersion="rbac.authorization.k8s.io/v1",
        kind="Role",
        metadata=dict(
            name="TEST",
            namespace="TEST",
            labels={},
            annotations={"gpu-platform.dev/catalog-install-token": str(uuid4())},
        ),
        rules=[],
    )
    row = copy.deepcopy(desired)
    uid = str(uuid4())
    row["metadata"].update(uid=uid, resourceVersion="1")
    value = dict(objects=[desired])
    receipt = dict(grants=[dict(path="/TEST-role", uid=uid)])
    state = SimpleNamespace(status=200, current=0, closes=0)
    api = SimpleNamespace(counts=dict(POST=0, DELETE=0), request=lambda *args: (state.status, row))
    api.close = lambda: setattr(state, "closes", state.closes + 1)
    session = SimpleNamespace(stack=ExitStack(), db=object())
    args = SimpleNamespace(directory=tmp_path)
    monkeypatch.setattr(live.catalog, "verify", lambda _: None)
    monkeypatch.setattr(live.catalog, "read_plan", lambda _: copy.deepcopy(value))
    monkeypatch.setattr(live.catalog.route, "_read", lambda _: copy.deepcopy(receipt))
    monkeypatch.setattr(live.catalog, "api_for", lambda *args: api)

    def current(db, transport, plan):
        assert db is session.db and transport is api and plan == value
        state.current += 1

    monkeypatch.setattr(live.catalog, "current", current)
    guard = live.current_catalog(session, args, value)
    assert state.current == 1 and state.closes == 0
    if fault == "UID":
        row["metadata"]["uid"] = str(uuid4())
    elif fault == "privilege":
        row["rules"] = [dict(verbs=["*"])]
    elif fault == "ownership":
        row["metadata"]["annotations"] = {}
    elif fault == "404":
        state.status = 404
    elif fault == "revoked":
        (tmp_path / live.catalog.REVOKED).write_text("TEST")
    elif fault == "receipt":
        receipt["grants"][0]["uid"] = str(uuid4())
    elif fault == "plan":
        monkeypatch.setattr(live.catalog, "read_plan", lambda _: {})
    elif fault == "write":
        api.counts["POST"] = 1
    if fault:
        with pytest.raises(ValueError):
            guard()
    else:
        guard()
        assert state.current == 2
    session.stack.close()
    assert state.closes == 1
