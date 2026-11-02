"""Local immutable journals + synthetic cluster/owner, never physical authority."""

import copy
import hashlib
import json
from contextlib import contextmanager
from datetime import datetime, timedelta
from types import SimpleNamespace
from uuid import UUID, uuid4

import psycopg
import pytest
from gpu_platform_evidence import canonical, digest
from psycopg.conninfo import conninfo_to_dict, make_conninfo
from test_pilot_cpu_consumer import database as database
from test_pilot_gateway_bundle import prepared as prepared
from test_pilot_gateway_scope_handoff import case as case

from scripts import install_release_pilot_bundle as install
from scripts import pilot_gateway_scope_destinations as destinations
from scripts import release_pilot_serving_gateway as gateway


def put(path, value):
    path.write_bytes(canonical(value))
    path.chmod(0o600)
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_active_group_blocks_new_destination_but_not_maintenance_owner_read(live):
    live.state.group = True
    db = live.factories["database_class"]()
    with pytest.raises(ValueError, match="ScopeGroupActive"):
        destinations.current_scope(db, live.case.parent, live.case.value)
    assert destinations.current_scope_for_maintenance(db, live.case.parent, live.case.value)


def test_maintenance_owner_read_still_rejects_active_scope_commands(live):
    live.state.group = live.state.commands = True
    db = live.factories["database_class"]()
    with pytest.raises(ValueError, match="ScopeCommandActive"):
        destinations.current_scope_for_maintenance(db, live.case.parent, live.case.value)


@pytest.fixture
def live(case, monkeypatch):
    root = case.prepared.tmp
    bundle = root / "destination-bundle"
    bundle.mkdir(mode=0o700)
    bundle_sha = put(bundle / "bundle.json", case.parent)
    target = dict(cluster_uid=case.parent["plan"]["cluster_uid"])
    target_file = root / "destination-target.json"
    put(target_file, target)
    monkeypatch.setattr(destinations, "_target", lambda _: target)
    proposal = root / "handoff.json"
    proposal_sha = put(proposal, case.value)
    history = root / "destination-original-history"
    history.mkdir(mode=0o700)
    original = install.Installer(
        history,
        dict(
            contract=gateway.CONTRACT,
            bundle_sha256=bundle_sha,
            target_sha256=digest(target),
            expected_subject="TEST-owner",
            namespace=case.parent["plan"]["namespace"],
        ),
    )
    graph = case.graph.objects
    for obj in case.parent["initial"]:
        key = install.object_key(obj)
        row = graph[tuple(key)]
        row["metadata"]["annotations"].update(
            {
                "gpu-platform.dev/fresh-install-session": original.session,
                "gpu-platform.dev/fresh-install-body": digest(obj),
            }
        )
        original.record(dict(type="CreateIntent", key=key, body_sha256=digest(obj)))
        original.record(
            dict(
                type="Created",
                key=key,
                uid=row["metadata"]["uid"],
                body_sha256=digest(obj),
                response_loss_readback=False,
            )
        )
    original.close()
    history_sha = hashlib.sha256((history / "install-history.sqlite").read_bytes()).hexdigest()
    for pin in case.next_owner[1]:
        row = copy.deepcopy(pin["body"])
        row["metadata"].update(uid=pin["uid"], resourceVersion="1")
        graph[tuple(install.object_key(row))] = row
    product = case.parent["plan"]["product_namespace"]
    graph[("Namespace", "", product["name"])] = dict(
        metadata=dict(name=product["name"], uid=product["uid"])
    )
    state = SimpleNamespace(
        proposal=copy.deepcopy(case.value),
        posts=0,
        lost=None,
        authorized=True,
        commands=False,
        group=False,
        now=datetime.fromisoformat(case.value["captured_at"]),
        closed=0,
    )
    old = dict(
        id=UUID(case.old["scope_id"]),
        ownership_token=UUID(case.core["ownership_token"]),
        view=copy.deepcopy(case.old),
    )
    new = dict(
        id=UUID(case.new["scope_id"]),
        ownership_token=UUID(case.next_owner[0]["ownership_token"]),
        view=copy.deepcopy(case.new),
    )

    class DB:
        def __init__(self, *_):
            pass

        def close(self):
            state.closed += 1

        @contextmanager
        def uow(self):
            scopes = SimpleNamespace(
                any=lambda sid: old if sid == old["id"] else new,
                command=lambda *_: dict(goal="Apply", state="Done"),
                active_commands=lambda _: state.commands,
                active_group=lambda _: state.group,
            )
            yield SimpleNamespace(
                serving_scopes=scopes, credit_management=SimpleNamespace(now=lambda: state.now)
            )

    monkeypatch.setattr(destinations, "scope_view", lambda u, row: copy.deepcopy(row["view"]))
    monkeypatch.setattr(
        destinations.owner,
        "_worker_access_snapshot",
        lambda *_: copy.deepcopy(state.proposal["next_owner"]),
    )
    monkeypatch.setattr(install, "_subject", lambda *_: "TEST-owner")
    monkeypatch.setattr(install, "_get", lambda *_: dict(metadata=dict(uid=target["cluster_uid"])))

    class Remote(destinations.Remote):
        def __init__(self, fd, target, subject, namespace, preserved, **kwargs):
            self.fd, self.target, self.subject, self.namespace, self.preserved = (
                fd,
                target,
                subject,
                namespace,
                preserved,
            )
            self.parent, self.proposal, self.history = (
                kwargs["parent"],
                kwargs["proposal"],
                kwargs["history"],
            )
            self.history_current, self.inputs_current, self.db = (
                kwargs["history_current"],
                kwargs["inputs_current"],
                kwargs["db"],
            )
            self.output_current = lambda: None
            self.allowed = {tuple(k) for k in kwargs["allowed"]}

        def authorize(self, key):
            assert tuple(key) in self.allowed
            destinations.check(state.authorized, "TESTPermissionRevoked")

        def call(self, args, body=None):
            if args[:2] == ["get", "--raw"]:
                pin = next(p for p in state.proposal["next_owner"][1] if p["path"] == args[2])
                return copy.deepcopy(graph.get(tuple(install.object_key(pin["body"]))))
            if args[0] == "get":
                kind = next(k for k, v in gateway.RESOURCES.items() if v == args[1])
                ns = args[args.index("-n") + 1] if "-n" in args else ""
                return copy.deepcopy(graph.get((kind, ns, args[2])))
            assert args[0] == "create"
            desired = json.loads(body)
            if "--dry-run=server" in args:
                return copy.deepcopy(desired)
            state.posts += 1
            if state.lost == "before":
                raise TimeoutError("TEST-before-response")
            row = copy.deepcopy(desired)
            row["metadata"].update(uid=str(uuid4()), resourceVersion="1")
            graph[tuple(install.object_key(row))] = row
            if state.lost == "after":
                raise TimeoutError("TEST-after-response")
            return copy.deepcopy(row)

    kube = root / "destination-kube"
    kube.write_text("TEST")
    kube.chmod(0o600)
    args = SimpleNamespace(
        bundle=bundle,
        bundle_sha256=bundle_sha,
        history=history,
        history_sha256=history_sha,
        target=target_file,
        target_sha256=digest(target),
        handoff=proposal,
        handoff_sha256=proposal_sha,
        expected_subject="TEST-owner",
        directory=root / "destination-output",
        kubeconfig=kube,
        database_url_file=root / "unused-TEST-DSN",
    )
    yield SimpleNamespace(
        args=args,
        state=state,
        old=old,
        new=new,
        graph=graph,
        case=case,
        factories=dict(remote_class=Remote, database_class=DB),
        Remote=Remote,
    )


def test_prepare_create_three_replay_zero_and_original_history_unchanged(live):
    history = (live.args.history / "install-history.sqlite").read_bytes()
    answer = destinations.prepare(live.args, **live.factories)
    assert answer["resource_writes"] == live.state.posts == 0 and answer["objects"] == 3
    first = destinations.execute(live.args, **live.factories)
    again = destinations.execute(live.args, **live.factories)
    assert first["newly_journaled"] == 3 and again["newly_journaled"] == 0 and live.state.posts == 3
    assert (
        first["resources"] == again["resources"]
        and not first["physical_release_fence_or_accounting_authority"]
    )
    assert (live.args.history / "install-history.sqlite").read_bytes() == history
    assert live.state.closed == 3


@pytest.mark.parametrize("loss", ["before", "after"])
def test_lost_response_restart_never_blindly_resends(live, loss):
    destinations.prepare(live.args, **live.factories)
    live.state.lost = loss
    with pytest.raises(TimeoutError):
        destinations.execute(live.args, **live.factories)
    live.state.lost = None
    if loss == "before":
        with pytest.raises(ValueError, match="CreateOutcomeUnknown"):
            destinations.execute(live.args, **live.factories)
        assert live.state.posts == 1
    else:
        answer = destinations.execute(live.args, **live.factories)
        assert answer["newly_journaled"] == 3 and live.state.posts == 3


@pytest.mark.parametrize(
    "fault",
    [
        "approval",
        "expired",
        "command",
        "group",
        "old-active",
        "scope-UID",
        "scope-body",
        "original-history",
        "target",
        "bundle",
        "permission",
        "new-revision-regression",
    ],
)
def test_current_scope_custody_or_permissions_fail_before_CREATE(live, fault):
    destinations.prepare(live.args, **live.factories)
    if fault == "approval":
        live.state.proposal["next_owner"][0]["approved_by"] = str(uuid4())
    elif fault == "expired":
        live.state.now += timedelta(days=2)
    elif fault == "command":
        live.state.commands = True
    elif fault == "group":
        live.state.group = True
    elif fault == "old-active":
        live.old["view"]["state"] = "Ready"
    elif fault in {"scope-UID", "scope-body"}:
        pin = live.case.next_owner[1][0]
        row = live.graph[tuple(install.object_key(pin["body"]))]
        if fault == "scope-UID":
            row["metadata"]["uid"] = str(uuid4())
        else:
            row["metadata"]["annotations"]["gpu-platform.dev/provisioning-owner"] = str(uuid4())
    elif fault == "original-history":
        with (live.args.history / "install-history.sqlite").open("ab") as stream:
            stream.write(b"changed")
    elif fault == "target":
        destinations._target(live.args.target)["cluster_uid"] = str(uuid4())
    elif fault == "bundle":
        (live.args.bundle / "bundle.json").write_bytes(b"{}")
    elif fault == "permission":
        live.state.authorized = False
    else:
        live.state.proposal["next_owner"][0]["prepared_revision"] = 1
    with pytest.raises((ValueError, KeyError)):
        destinations.execute(live.args, **live.factories)
    assert live.state.posts == 0


def test_read_only_same_plan_revision_and_event_head_advance_is_not_new_authority(live):
    destinations.prepare(live.args, **live.factories)
    live.state.proposal["next_owner"][0]["prepared_revision"] += 2
    live.state.proposal["next_owner"][0]["prepared_event_head"] += 4
    live.new["view"]["revision"] += 2
    assert destinations.execute(live.args, **live.factories)["newly_journaled"] == 3


def test_foreign_destination_and_changed_created_UID_are_never_adopted(live):
    objects = destinations.selected(live.case.parent, live.case.value)
    key = tuple(install.object_key(objects[0]))
    live.graph[key] = copy.deepcopy(objects[0])
    with pytest.raises(ValueError, match="DestinationExists"):
        destinations.prepare(live.args, **live.factories)
    assert not live.args.directory.exists()
    live.graph.pop(key)
    destinations.prepare(live.args, **live.factories)
    destinations.execute(live.args, **live.factories)
    live.graph[key]["metadata"]["uid"] = str(uuid4())
    with pytest.raises(ValueError, match="CreatedObjectChanged"):
        destinations.execute(live.args, **live.factories)
    assert live.state.posts == 3


def test_output_directory_replaced_during_dry_run_has_no_CREATE(live):
    destinations.prepare(live.args, **live.factories)
    original = live.Remote.call
    retained = live.args.directory.with_name("retained-original")

    def race(self, args, body=None):
        result = original(self, args, body)
        if "--dry-run=server" in args:
            live.args.directory.rename(retained)
            live.args.directory.mkdir(mode=0o700)
        return result

    live.Remote.call = race
    with pytest.raises(ValueError, match="JournalDirectoryChanged"):
        destinations.execute(live.args, **live.factories)
    assert live.state.posts == 0 and list(live.args.directory.iterdir()) == []
    assert (retained / destinations.PLAN).exists()


def test_partial_plan_is_not_overwritten_and_CLI_error_has_no_private_detail(
    live, monkeypatch, capsys
):
    live.args.directory.mkdir(mode=0o700)
    partial = live.args.directory / destinations.PLAN
    partial.write_text("{partial")
    partial.chmod(0o600)
    with pytest.raises(ValueError):
        destinations.execute(live.args, **live.factories)
    assert partial.read_text() == "{partial" and live.state.posts == 0

    def fail(_):
        raise ValueError("TEST-PRIVATE-DSN-AND-KEY")

    monkeypatch.setattr(destinations, "execute", fail)
    with pytest.raises(SystemExit):
        destinations.main(
            [
                "execute",
                "--directory",
                str(live.args.directory),
                "--kubeconfig",
                "TEST",
                "--database-url-file",
                "TEST",
            ]
        )
    output = capsys.readouterr()
    assert "TEST-PRIVATE" not in output.err + output.out and "no automatic resend" in output.err


@pytest.mark.parametrize("fault", [None, "role", "SNI", "plaintext", "CA"])
def test_constructor_requires_original_separated_role_SNI_CA_before_connect(
    live, monkeypatch, fault
):
    ca = live.case.prepared.tmp / "destination-ca.pem"
    ca.write_bytes(b"TEST public CA")
    ca.chmod(0o600)
    values = dict(
        user="gp_serving_scope_worker",
        host=live.case.parent["plan"]["database"]["server_name"],
        sslmode="verify-full",
        sslrootcert=str(ca),
    )
    parent = copy.deepcopy(live.case.parent)
    parent["plan"]["database"]["ca_sha256"] = hashlib.sha256(ca.read_bytes()).hexdigest()
    if fault == "role":
        values["user"] = "gp_db_owner"
    elif fault == "SNI":
        values["host"] = "foreign.example.test"
    elif fault == "plaintext":
        values["sslmode"] = "disable"
    elif fault == "CA":
        parent["plan"]["database"]["ca_sha256"] = "0" * 64
    path = ca.with_name("role.dsn")
    path.write_text(make_conninfo(**values))
    path.chmod(0o600)
    connected = []

    def connect(*args, **kwargs):
        connected.append(args)
        return SimpleNamespace(close=lambda: None)

    monkeypatch.setattr(destinations.owner, "Database", connect)
    if fault:
        with pytest.raises(ValueError):
            destinations.ReadOnlyDatabase(path, parent)
        assert not connected
    else:
        destinations.ReadOnlyDatabase(path, parent).close()
        assert len(connected) == 1


def test_real_fresh_TLS_UoW_is_read_only_and_CA_change_refuses_next_borrow(database):
    connection, role, ca, ca_sha, dsn = database
    wrapper = destinations.ReadOnlyDatabase.__new__(destinations.ReadOnlyDatabase)
    # Constructor's fixed production-role policy is tested separately above.
    values = conninfo_to_dict(dsn)
    wrapper.expected = {k: values[k] for k in ("user", "host", "sslmode", "sslrootcert")}
    wrapper.ca_sha256 = ca_sha
    wrapper.db = destinations.owner.Database(dsn, max_size=1)
    try:
        with wrapper.uow() as unit:
            assert (
                unit.serving_scopes.c.execute("SELECT current_user AS role").fetchone()["role"]
                == role
            )
            with pytest.raises(psycopg.errors.ReadOnlySqlTransaction):
                unit.serving_scopes.c.execute("CREATE TABLE forbidden_destination_write(x int)")
        ca.write_bytes(ca.read_bytes() + b"\n")
        with pytest.raises(ValueError, match="DatabaseCAChanged"):
            with wrapper.uow():
                pytest.fail("must not borrow")
    finally:
        wrapper.close()


def test_two_writers_have_one_canonical_CREATE_set(live):
    from concurrent.futures import ThreadPoolExecutor

    destinations.prepare(live.args, **live.factories)

    def run(_):
        try:
            return destinations.execute(live.args, **live.factories)
        except (BlockingIOError, ValueError):
            return None

    with ThreadPoolExecutor(max_workers=2) as pool:
        answers = list(pool.map(run, range(2)))
    assert live.state.posts == 3 and sum(a["newly_journaled"] for a in answers if a) == 3
    assert destinations.execute(live.args, **live.factories)["newly_journaled"] == 0
