"""Real PG/API single-use claims; native systemctl effects are ALWAYS replaced."""

import copy
import io
import json
import urllib.error
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest
from gpu_platform.adapters.postgres.database import PgUnitOfWork
from gpu_platform.adapters.postgres.repositories import Operations
from gpu_platform.adapters.postgres.serving_incidents import ServingIncidents
from gpu_platform.application.serving_incident_reboot import ServingIncidentRebootService
from gpu_platform.domain.models import Problem
from gpu_platform_agent import incident_maintenance as native
from gpu_platform_agent import incident_reboot as reboot
from gpu_platform_agent.authority_relay import AuthorityRemote
from gpu_platform_agent.boundary_journal import SignedDispatchJournal
from gpu_platform_agent.scoped_runc import executable_sha256, opened
from gpu_platform_contracts.serving_incidents import pending_authority
from gpu_platform_evidence import digest
from gpu_platform_evidence import incident_reboot as contract
from test_authority_relay import Opener, Response
from test_incident_maintenance import maintenance_case as maintenance_case
from test_incident_maintenance import prepare, snapshot
from test_quota_accounting import query
from test_serving_groups import group_row
from test_serving_incidents import accounting
from test_serving_incidents import incident_case as incident_case
from test_user_serving_routes import route_case as route_case


@pytest.fixture
def reboot_case(h, maintenance_case):
    case = maintenance_case
    receipt = prepare(h, case)
    with native.IncidentMaintenance(
        case["paths"][0], case["bindings"][0], case["keys"][0]
    ) as producer:
        bundle = producer.arm(lambda: case["manager"].read(h.operator, case["row"]["id"]))
    values = dict(
        maintenance_id=receipt["id"],
        receipt_sha256=digest(receipt),
        impact_sha256=receipt["impact_sha256"],
        node_uid=case["bindings"][0]["node_uid"],
        systemctl_sha256="e" * 64,
        journal=bundle,
        nonce=str(uuid4()),
        reason="TEST explicit normal reboot",
    )
    return dict(case=case, manager=ServingIncidentRebootService(h.db.uow), values=values)


def consume(h, f, key="consume"):
    c = f["case"]
    return f["manager"].consume(h.operator, c["row"]["id"], f["values"], c["revision"], key)


def check_body(response):
    return dict(
        command_id=response["command"]["id"],
        node_uid=response["command"]["node_uid"],
        ticket=response["ticket"],
        nonce=str(uuid4()),
    )


def test_ticket_delivered_once_never_persisted_or_replayed_and_never_releases(h, reboot_case):
    f, before = reboot_case, accounting(h)
    result = consume(h, f)
    assert result["ticket_issued"] and len(result["ticket"]) == 43
    assert set(contract.CEILING) == set(pending_authority())
    assert all(result["command"][k] is False for k in pending_authority())
    case = f["case"]
    body = check_body(result)
    live = f["manager"].check(h.operator, case["row"]["id"], body)
    contract.live_response(live, body, result["command"])
    assert live["dispatch_authorized"]
    restarted = ServingIncidentRebootService(h.db.uow)
    replay = restarted.consume(
        h.operator, case["row"]["id"], f["values"], case["revision"], "consume"
    )
    assert (
        replay["command"] == result["command"]
        and replay["ticket"] is None
        and not replay["ticket_issued"]
    )
    status = restarted.read(h.operator, case["row"]["id"], body["node_uid"])
    assert not status["dispatch_authorized"] and "ticket" not in status
    for table in ("serving_group_events", "audit", "idempotency"):
        assert result["ticket"] not in json.dumps(
            query(h, f"SELECT * FROM control.{table}"), default=str
        )
    assert accounting(h) == before


@pytest.mark.parametrize("mode", ["same-key", "different-key"])
def test_concurrent_consumers_only_one_transient_ticket(h, reboot_case, mode):
    f = reboot_case

    def call(n):
        try:
            return h.db.run(lambda: consume(h, f, "one" if mode == "same-key" else str(n)))
        except Problem as error:
            return error.code

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(call, range(4)))
    successes = [r for r in results if isinstance(r, dict)]
    assert sum(r["ticket_issued"] for r in successes) == 1
    assert len(successes) == (4 if mode == "same-key" else 1)
    assert (
        len(
            query(
                h, "SELECT * FROM control.serving_group_events WHERE kind=%s", (contract.CONSUMED,)
            )
        )
        == 1
    )


@pytest.mark.parametrize(
    "fault", ["node", "receipt", "impact", "prefix", "unarmed", "revision", "current-source"]
)
def test_stale_or_wrong_consumption_never_creates_command(h, reboot_case, fault):
    f = reboot_case
    values, revision = copy.deepcopy(f["values"]), f["case"]["revision"]
    if fault == "node":
        values["node_uid"] = str(uuid4())
    elif fault in {"receipt", "impact"}:
        values[fault + "_sha256"] = "f" * 64
    elif fault == "prefix":
        values["journal"]["records"][0]["body"]["payload"]["pid1_start_ticks"] += 1
    elif fault == "unarmed":
        values["journal"]["records"].pop()
    elif fault == "revision":
        revision -= 1
    else:
        query(h, "UPDATE control.release_authority_sources SET revoked=true,revision=revision+1")
    before = accounting(h)
    with pytest.raises(Problem):
        f["manager"].consume(h.operator, f["case"]["row"]["id"], values, revision, "bad")
    assert not query(
        h, "SELECT * FROM control.serving_group_events WHERE kind=%s", (contract.CONSUMED,)
    )
    assert accounting(h) == before


@pytest.mark.parametrize("fault", ["ticket", "id", "actor", "revoked", "expired", "target"])
def test_live_check_rejects_current_changes_without_refund(h, reboot_case, monkeypatch, fault):
    f = reboot_case
    result = consume(h, f)
    body, credential = check_body(result), h.operator
    if fault == "ticket":
        body["ticket"] = "x" * 43
    elif fault == "id":
        body["command_id"] = str(uuid4())
    elif fault == "actor":
        credential = h.bob
        from gpu_platform.application.user_workloads import UserWorkloadService

        with h.db.uow() as u:
            other = UserWorkloadService.actor(u, h.bob)
        query(
            h,
            "UPDATE control.principals SET policy_admin=true,revision=revision+1 WHERE id=%s",
            (other.id,),
        )
    elif fault == "revoked":
        cmd = result["command"]
        f["manager"].revoke(
            h.operator,
            f["case"]["row"]["id"],
            dict(
                command_id=cmd["id"],
                node_uid=cmd["node_uid"],
                command_sha256=digest(cmd),
                reason="TEST revoke before effect",
            ),
            f["case"]["revision"],
            "revoke",
        )
    elif fault == "expired":
        monkeypatch.setattr(
            ServingIncidents,
            "now",
            lambda self: contract.timestamp(result["command"]["expires_at"]) + timedelta(seconds=1),
        )
    else:
        query(
            h,
            "UPDATE control.credit_holds SET unconsumed_microcredits=unconsumed_microcredits+1 WHERE attempt_id=%s",
            (group_row(h, f["case"]["row"])["attempt_id"],),
        )
    before = accounting(h)
    with pytest.raises(Problem):
        f["manager"].check(credential, f["case"]["row"]["id"], body)
    assert accounting(h) == before


def test_audit_failure_rolls_back_but_lost_commit_response_never_regrants(
    h, reboot_case, monkeypatch
):
    f = reboot_case
    before = accounting(h)
    with monkeypatch.context() as patch:

        def fail(*args, **kwargs):
            raise RuntimeError("TEST audit failed")

        patch.setattr(Operations, "audit", fail)
        with pytest.raises(RuntimeError):
            consume(h, f)
    assert not query(
        h, "SELECT * FROM control.serving_group_events WHERE kind=%s", (contract.CONSUMED,)
    )
    commit = PgUnitOfWork.commit
    with monkeypatch.context() as patch:

        def lost(self):
            commit(self)
            raise TimeoutError("TEST commit reply lost")

        patch.setattr(PgUnitOfWork, "commit", lost)
        with pytest.raises(TimeoutError):
            consume(h, f)
    replay = consume(h, f)
    assert not replay["ticket_issued"] and replay["ticket"] is None
    assert accounting(h) == before


class HttpOpener:
    """Actual ASGI API through the same pinned HTTP wire serializer. No network."""

    def __init__(self, h):
        self.h = h

    def open(self, request, timeout):
        path = urllib.parse.urlsplit(request.full_url).path
        response = self.h.client.request(
            request.get_method(), path, content=request.data, headers=dict(request.header_items())
        )
        if response.status_code >= 400:
            raise urllib.error.HTTPError(
                request.full_url, response.status_code, "TEST API rejected", {}, io.BytesIO(b"")
            )
        return Response(response.json())


def native_setup(h, case, monkeypatch):
    # Even an accidentally unmocked _run executes ONLY /usr/bin/true, never systemctl.
    with opened("/usr/bin/true", directory=False) as fd:
        binary = executable_sha256(fd, 64 * 1024**2)
    monkeypatch.setattr(
        reboot, "opened", lambda path, directory: opened("/usr/bin/true", directory=directory)
    )
    monkeypatch.setattr(reboot, "persistent_store", lambda journal: None)
    effects = []

    def run(fd):
        effects.append(fd)
        return 0

    monkeypatch.setattr(reboot, "_run", run)
    transport = AuthorityRemote("release", "http://127.0.0.1", h.operator, opener=HttpOpener(h))
    remote = reboot.IncidentRebootRemote(transport, case["row"]["id"], case["revision"], "native")
    return binary, remote, effects


def run_native(case, binary, remote):
    return reboot.dispatch(
        case["paths"][0],
        case["bindings"][0],
        case["keys"][0],
        remote,
        binary,
        "TEST native command, backend replaced",
    )


def test_native_to_real_API_once_and_after_boot_is_separate(h, maintenance_case, monkeypatch):
    case = maintenance_case
    prepare(h, case)
    binary, remote, effects = native_setup(h, case, monkeypatch)
    before = accounting(h)
    result = run_native(case, binary, remote)
    assert result["reboot_request_accepted"] and not result["boot_transition_verified"]
    assert len(effects) == 1
    with pytest.raises(RuntimeError):
        run_native(case, binary, remote)
    assert len(effects) == 1
    with native.IncidentMaintenance(
        case["paths"][0], case["bindings"][0], case["keys"][0]
    ) as producer:
        assert producer.journal.state()["sequence"] == 2
        with pytest.raises(ValueError):
            producer.after()
        monkeypatch.setattr(native, "host_snapshot", lambda b: snapshot(b, str(uuid4())))
        producer.after()
        assert producer.journal.state()["kernel_transition_observed"]
    assert accounting(h) == before


def test_native_resumes_after_local_intent_commit_reply_loss_only_if_central_not_consumed(
    h, maintenance_case, monkeypatch
):
    case = maintenance_case
    prepare(h, case)
    binary, remote, effects = native_setup(h, case, monkeypatch)
    append = SignedDispatchJournal.append
    with monkeypatch.context() as patch:

        def lost(self, *args, **kwargs):
            append(self, *args, **kwargs)
            raise TimeoutError("TEST local durable intent reply lost")

        patch.setattr(SignedDispatchJournal, "append", lost)
        with pytest.raises(TimeoutError):
            run_native(case, binary, remote)
    assert not effects
    assert not query(
        h, "SELECT * FROM control.serving_group_events WHERE kind=%s", (contract.CONSUMED,)
    )
    assert run_native(case, binary, remote)["reboot_request_accepted"]
    assert len(effects) == 1


@pytest.mark.parametrize("fault", ["binary", "disk", "check-revoked", "commit-response"])
def test_native_failures_never_retry_or_execute_without_final_current_check(
    h, maintenance_case, monkeypatch, fault
):
    case = maintenance_case
    prepare(h, case)
    binary, remote, effects = native_setup(h, case, monkeypatch)
    if fault == "binary":
        binary = "f" * 64
    elif fault == "disk":

        def no_disk(journal):
            raise OSError("TEST durable store unavailable")

        monkeypatch.setattr(reboot, "persistent_store", no_disk)
    elif fault == "check-revoked":
        check = remote.check

        def revoked(command, ticket):
            query(
                h,
                "UPDATE control.principals SET policy_admin=false,revision=revision+1 WHERE policy_admin",
            )
            return check(command, ticket)

        monkeypatch.setattr(remote, "check", revoked)
    else:
        commit = PgUnitOfWork.commit

        def lost(self):
            commit(self)
            raise TimeoutError("TEST central commit response lost")

        monkeypatch.setattr(PgUnitOfWork, "commit", lost)
    with pytest.raises((ValueError, OSError, RuntimeError, TimeoutError)):
        run_native(case, binary, remote)
    assert not effects


def test_native_command_is_fixed_no_force_no_auto_soft_or_kexec(monkeypatch):
    seen = []
    monkeypatch.setattr(
        reboot.subprocess,
        "run",
        lambda argv, **kwargs: seen.append((argv, kwargs)) or SimpleNamespace(returncode=0),
    )
    assert reboot._run(123) == 0
    argv, options = seen[0]
    assert argv == ["/proc/self/fd/123", "--system", "--no-ask-password", "--no-block", "reboot"]
    assert options["pass_fds"] == (123,) and options["timeout"] == 15
    assert (
        options["env"]["SYSTEMCTL_SKIP_AUTO_KEXEC"]
        == options["env"]["SYSTEMCTL_SKIP_AUTO_SOFT_REBOOT"]
        == "1"
    )
    assert "--force" not in argv and "shell" not in options


@pytest.mark.parametrize(
    "path",
    [
        "/internal/v1/release-authority-facts",
        "/api/v1/release-authority-sources",
        "/api/v1/user-serving-deployments/not-a-uuid/incident/maintenance/reboot",
        "/api/v1/user-serving-deployments/" + str(uuid4()) + "/incident/maintenance/reboot:check",
    ],
    ids=["ingest", "source-management", "invalid-deployment", "live-check"],
)
def test_new_CAS_header_slot_does_not_widen_other_paths(path):
    opener = Opener([])
    remote = AuthorityRemote("release", "http://127.0.0.1", "operator", opener=opener)
    with pytest.raises(ValueError):
        remote.request(path, {}, incident_management=(1, "key"))
    assert not opener.requests


def test_tmpfs_or_tmp_path_is_not_a_reboot_journal_and_transport_drift_fails(tmp_path):
    with pytest.raises(ValueError):
        reboot.persistent_store(SimpleNamespace(directory=tmp_path))
    transport = AuthorityRemote("release", "http://127.0.0.1", "operator", opener=Opener([]))
    remote = reboot.IncidentRebootRemote(transport, str(uuid4()), 1, "key")
    transport.server = "http://127.0.0.2"
    with pytest.raises(ValueError):
        remote.view()


def test_HTTP_CLI_status_revoke_and_no_caller_authority_flags(h, reboot_case, tmp_path):
    import typer
    from gpu_platform_cli.serving import register_serving_cli
    from gpu_platform_client.client import Client
    from typer.testing import CliRunner

    f = reboot_case
    case = f["case"]
    path = f"/api/v1/user-serving-deployments/{case['row']['id']}/incident/maintenance/reboot"
    headers = {"Authorization": "Bearer " + h.operator}
    assert h.client.post(path, json=f["values"], headers=headers).status_code == 428
    headers.update({"If-Match": f'"{case["revision"]}"', "Idempotency-Key": "flags"})
    assert (
        h.client.post(
            path, json={**f["values"], "physical_return_verified": True}, headers=headers
        ).status_code
        == 422
    )
    response = h.client.post(path, json=f["values"], headers=headers)
    assert response.status_code == 200
    assert (
        response.headers["Cache-Control"] == "no-store" and response.headers["Pragma"] == "no-cache"
    )
    result = response.json()
    bad_ticket = "TEST-private-ticket-not-to-echo"
    invalid = h.client.post(
        path + ":check", json={**check_body(result), "ticket": bad_ticket}, headers=headers
    )
    assert invalid.status_code == 422 and bad_ticket not in invalid.text
    cmd = result["command"]
    cli = typer.Typer()
    register_serving_cli(
        cli,
        lambda _: Client("http://testserver", h.operator, transport=h.client._transport),
        lambda v: typer.echo(json.dumps(v)),
    )
    args = ["serving", "incident-reboot", case["row"]["id"], cmd["node_uid"]]
    status = CliRunner().invoke(cli, args)
    assert status.exit_code == 0 and result["ticket"] not in status.output
    assert not json.loads(status.output)["dispatch_authorized"]
    doc = tmp_path / "revoke.json"
    doc.write_text(
        json.dumps(
            dict(
                command_id=cmd["id"],
                node_uid=cmd["node_uid"],
                command_sha256=digest(cmd),
                reason="TEST explicit revoke",
            )
        )
    )
    revoked = CliRunner().invoke(
        cli,
        [
            "serving",
            "incident-reboot-revoke",
            case["row"]["id"],
            str(doc),
            "--revision",
            str(case["revision"]),
            "--key",
            "cli",
        ],
    )
    assert revoked.exit_code == 0, revoked.output
    assert json.loads(revoked.output)["revoked"] and not json.loads(revoked.output)["reboot_undone"]
    assert result["ticket"] not in revoked.output


@pytest.mark.parametrize(
    "kind,key", [("allocation", "key"), ("release", "x y"), ("release", "x\r\nHost: evil")]
)
def test_invalid_remote_slot_or_key_fails_before_any_local_intent(kind, key):
    transport = AuthorityRemote(kind, "http://127.0.0.1", "operator", opener=Opener([]))
    with pytest.raises(ValueError):
        reboot.IncidentRebootRemote(transport, str(uuid4()), 1, key)


@pytest.mark.parametrize(
    "fault",
    [
        "none",
        "nonce",
        "command",
        "expiry",
        "authorized",
        "slow",
        "clock-backwards",
        "clock-skew",
        "deadline-close",
        "transport",
    ],
)
def test_native_final_check_binds_challenge_command_clock_deadline_and_transport(
    monkeypatch, fault
):
    now = datetime.now(UTC)
    command = dict(
        profile=contract.PROFILE,
        id=str(uuid4()),
        actor_id=str(uuid4()),
        maintenance_id=str(uuid4()),
        node_uid=str(uuid4()),
        reason="TEST lease only",
        **{
            name: "a" * 64
            for name in (
                "maintenance_sha256",
                "scope_sha256",
                "journal_sha256",
                "dispatch_head",
                "systemctl_sha256",
                "impact_sha256",
                "plan_sha256",
                "ticket_sha256",
            )
        },
        issued_at=now.isoformat(),
        expires_at=(now + timedelta(seconds=60)).isoformat(),
        **pending_authority(),
    )
    if fault == "deadline-close":
        command.update(
            issued_at=(now - timedelta(seconds=59)).isoformat(),
            expires_at=(now + timedelta(seconds=1)).isoformat(),
        )

    class CurrentOpener:
        def open(self, request, timeout):
            body = json.loads(request.data)
            value = dict(
                profile=contract.PROFILE,
                nonce=body["nonce"],
                command_sha256=digest(command),
                observed_at=now.isoformat(),
                expires_at=command["expires_at"],
                dispatch_authorized=True,
            )
            if fault == "nonce":
                value["nonce"] = str(uuid4())
            elif fault == "command":
                value["command_sha256"] = "f" * 64
            elif fault == "expiry":
                value["observed_at"] = (now + timedelta(seconds=61)).isoformat()
            elif fault == "authorized":
                value["dispatch_authorized"] = False
            elif fault == "clock-skew":
                value["observed_at"] = (now + timedelta(seconds=10)).isoformat()
            elif fault == "transport":
                transport.server = "http://127.0.0.2"
            return Response(value)

    clock = iter([now, now - timedelta(seconds=1) if fault == "clock-backwards" else now])
    transport = AuthorityRemote("release", "http://127.0.0.1", "operator", opener=CurrentOpener())
    remote = reboot.IncidentRebootRemote(
        transport, str(uuid4()), 1, "key", clock=lambda: next(clock)
    )
    if fault == "slow":
        times = iter([0.0, 11.0])
        monkeypatch.setattr(reboot, "time", SimpleNamespace(monotonic=lambda: next(times)))
    if fault == "none":
        assert remote.check(command, "x" * 43) > reboot.time.monotonic()
    else:
        with pytest.raises(ValueError):
            remote.check(command, "x" * 43)
