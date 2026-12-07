"""Fresh PG/HTTP and complete TEST original bytes, never live GPU authority."""

# ruff: noqa: F811
import base64
import copy
import hashlib
import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
from uuid import uuid4

import pytest
from gpu_platform.adapters.postgres.repositories import Operations
from gpu_platform.application.serving_incident_resolution import ServingIncidentResolutionService
from gpu_platform.application.serving_incidents import ServingIncidentService
from gpu_platform.domain.models import Problem
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import incident_pre_native as evidence
from gpu_platform_evidence import incident_pre_native_closure as closure
from gpu_platform_evidence.boundary_events import signed
from test_incident_pre_native_api import retain
from test_incident_pre_native_api import sample as sample
from test_runtime_gpu_host_bootstrap import inputs as startup_inputs
from test_serving_incidents import accounting
from test_serving_incidents import incident_case as incident_case
from test_user_serving_routes import route_case as route_case


def original_bytes(node, target, tmp_path):
    """Explicit TEST bootstrap/terminal/root; SQLite serialization is real local."""
    root = dict(
        path="/var/lib/gpu-platform/TEST-" + node["native_attempt_id"] + "/native",
        pin=dict(device=1, inode=2, owner=0, mode=0o40700),
    )
    startup = startup_inputs(tmp_path)
    bootstrap = startup["journal"]["host_bootstrap"]
    bootstrap["target"].update(
        contract="gpu-platform-nri-s1-pilot-target/v3",
        cluster_uid=target["cluster_uid"],
        node_uid=node["node"]["uid"],
        boot_id=node["boot_id"],
        node=node["node"]["name"],
        architecture=node["node"]["architecture"],
        trial_namespace=target["namespace"]["name"],
        trial_namespace_uid=target["namespace"]["uid"],
    )
    header = dict(
        attempt_id=node["native_attempt_id"],
        manifest_digest=digest(bootstrap),
        cluster_uid=target["cluster_uid"],
        node_uid=node["node"]["uid"],
        boot_id=node["boot_id"],
        host_bootstrap=bootstrap,
    )
    with sqlite3.connect(":memory:") as db:
        db.executescript(
            "CREATE TABLE scope(id INTEGER PRIMARY KEY CHECK(id=1),body TEXT NOT NULL); CREATE TABLE events(seq INTEGER PRIMARY KEY,body TEXT NOT NULL,previous_hash TEXT NOT NULL,event_hash TEXT NOT NULL);"
        )
        db.execute("INSERT INTO scope VALUES (1,?)", (canonical(header).decode(),))
        db.commit()
        raw = db.serialize()
    kept = dict(
        contract="gpu-platform-first-bootstrap-journal/v1",
        directory="/var/lib/gpu-platform/TEST/" + node["native_attempt_id"],
        directory_pin=dict(device=1, inode=2, owner=0, mode=0o40700),
        header_sha256=digest(header),
        event_head="0" * 64,
        runtime_attempted=False,
        allocation_fence_release_accounting_authority=False,
    )
    template = dict(execution=dict(native=dict(root=root["path"], root_pin=root["pin"]), rpc={}))
    startup["journal"] = dict(
        directory=kept["directory"],
        attempt_id=header["attempt_id"],
        host_bootstrap=bootstrap,
    )
    originals = dict(
        startup=startup,
        bootstrap_journal=kept,
        prepared_template=template,
        prepared_template_sha256=digest(template),
        native_root=root,
        original_child_images_prepared_before_reserve=True,
    )
    ready = dict(
        event="NativeExecutionBootstrapRetained",
        originals=originals,
        originals_sha256=digest(originals),
        same_private_FDs=True,
        originals_alive=True,
        prepared_before_reserve=True,
        bootstrap_journal_prepared=True,
        no_runtime_attempt=True,
        physical_or_settlement_authority=False,
    )
    terminal = {
        node["node"]["name"]: dict(
            GPU_return_or_settlement=False, record=node["terminal"], terminal_exit_code=0
        )
    }
    ready_raw, terminal_raw = canonical(ready), canonical(terminal)
    node.update(
        bootstrap_ready_sha256=hashlib.sha256(ready_raw).hexdigest(),
        terminal_artifact_sha256=hashlib.sha256(terminal_raw).hexdigest(),
        prepared_template_sha256=digest(template),
        S1_head="0" * 64,
        S1_metadata_sha256=hashlib.sha256(raw).hexdigest(),
        S1_metadata_bytes=len(raw),
        S1_header_sha256=digest(header),
    )
    return dict(
        profile=closure.PROFILE,
        ready_base64=base64.b64encode(ready_raw).decode(),
        terminal_base64=base64.b64encode(terminal_raw).decode(),
        S1_base64=base64.b64encode(raw).decode(),
        native_root=dict(**root, entries=[]),
    )


@pytest.fixture
def originals():
    return []


@pytest.fixture
def original_custody_factory(originals, tmp_path):
    def prepare(custody, target):
        for node in custody["nodes"]:
            directory = tmp_path / node["native_attempt_id"]
            directory.mkdir(mode=0o700)
            originals.append(original_bytes(node, target, directory))

    return prepare


def append_qualification(journal, key, payload):
    value = copy.deepcopy(journal)
    body = dict(
        sequence=4,
        previous_hash=digest(value["records"][-1]),
        scope_hash=digest(value["scope"]),
        observed_ns=4,
        kind="PreNativeNonAcquisitionQualified",
        operation_id=None,
        payload=payload,
        payload_sha256=digest(payload),
        accounting_eligible=False,
        release_verified=False,
        execution_enabled=False,
    )
    value["records"].append(signed(key, evidence.JOURNAL, body))
    return value


@pytest.fixture
def final(h, sample, originals, route_case):
    f = sample
    f.body["journals"] = [
        append_qualification(j, k, p) for j, k, p in zip(f.journals, f.keys, originals, strict=True)
    ]
    saved = retain(h, f)
    api, catalog = route_case[2:4]
    api.http = SimpleNamespace(base_url="https://TEST-cluster.invalid/")
    api.ca_sha256 = "a" * 64
    for node, item in zip(f.group["binding"]["user_runtime"]["nodes"], f.inputs, strict=True):
        api.objects["/api/v1/nodes/" + node["name"]]["status"]["nodeInfo"] = dict(
            bootID=item["scope"]["boot_id"], architecture=node["architecture"]
        )
    f.resolver = ServingIncidentResolutionService(h.db.uow, catalog)
    f.catalog, f.saved, f.originals = catalog, saved, originals
    cut = f.resolver.read(h.bob, f.row["id"])
    f.decision = dict(
        incident_id=cut["cut"]["incident_id"],
        policy=cut["cut"]["policy"],
        plan_sha256=cut["cut"]["plan_sha256"],
        resolution_sha256=cut["resolution_sha256"],
        reason="TEST original pre-effect non-acquisition; never measured usage",
    )
    return f


def resolve(h, f, key="final"):
    return f.resolver.resolve(h.bob, f.row["id"], f.decision, f.revision, key)


@pytest.mark.parametrize("ticket_consumed", [False, True])
def test_prepared_maintenance_does_not_require_reboot_until_ticket_consumed(
    h, final, tmp_path, monkeypatch, ticket_consumed
):
    from gpu_platform.application.serving_incident_maintenance import (
        ServingIncidentMaintenanceService,
    )
    from gpu_platform.application.serving_incident_reboot import ServingIncidentRebootService
    from gpu_platform_agent import incident_maintenance as native
    from gpu_platform_evidence import incident_maintenance as contract
    from test_incident_maintenance import snapshot

    f = final
    current = ServingIncidentService(h.db.uow).read(h.operator, f.row["id"])
    incident = current["incident"]
    candidates = current["target"]["registered_device_scope"]["candidates"]
    checkpoints = []
    bindings = []
    monkeypatch.setattr(native, "host_snapshot", snapshot)
    for n, (candidate, key) in enumerate(zip(candidates, f.keys, strict=True)):
        binding = dict(
            profile=contract.PROFILE,
            incident_id=incident["id"],
            request_sha256=digest(incident),
            cluster_uid=current["target"]["cluster_uid"],
            node_uid=candidate["node_uid"],
            before_boot_id=candidate["boot_id"],
            devices=sorted(candidate["device_uuids"]),
        )
        with native.IncidentMaintenance(
            tmp_path / f"maintenance-{n}", binding, key, create=True
        ) as journal:
            checkpoints.append(journal.before())
        bindings.append(binding)
    maintenance = ServingIncidentMaintenanceService(h.db.uow)
    prepared = maintenance.prepare(
        h.operator,
        f.row["id"],
        dict(
            incident_id=incident["id"],
            request_sha256=digest(incident),
            plan_sha256=current["plan_sha256"],
            impact_sha256="e" * 64,
            checkpoints=checkpoints,
            reason="TEST retain signed before checkpoints only",
        ),
        f.revision,
        "prepare-same-boot",
    )

    def reboot_request():
        with native.IncidentMaintenance(
            tmp_path / "maintenance-0", bindings[0], f.keys[0]
        ) as journal:
            dispatch = journal.arm(lambda: maintenance.read(h.operator, f.row["id"]))
        return dict(
            maintenance_id=prepared["id"],
            receipt_sha256=digest(prepared),
            impact_sha256=prepared["impact_sha256"],
            node_uid=bindings[0]["node_uid"],
            systemctl_sha256="a" * 64,
            journal=dispatch,
            nonce=str(uuid4()),
            reason="TEST ticket with no hardware effect",
        )

    def consume(request):
        return ServingIncidentRebootService(h.db.uow).consume(
            h.operator,
            f.row["id"],
            request,
            f.revision,
            "same-boot-ticket",
        )

    values = reboot_request()
    before = accounting(h)
    if ticket_consumed:
        assert consume(values)["ticket_issued"]
        with pytest.raises(Problem):
            f.resolver.read(h.bob, f.row["id"])
        assert accounting(h) == before
        return

    cut = f.resolver.read(h.bob, f.row["id"])
    assert cut["cut"]["undispatched_maintenance_sha256"] == digest(prepared)
    with pytest.raises(Problem):
        resolve(h, f)  # The previous review digest did not bind the plan.
    f.decision["resolution_sha256"] = cut["resolution_sha256"]
    answer = resolve(h, f)
    assert answer["device_reaccepted"] and not answer["kernel_transition_verified"]
    historical = maintenance.read(h.operator, f.row["id"])
    assert historical["maintenance"] == prepared and historical["historical_receipt"]
    assert not historical["maintenance_current"]
    with pytest.raises(Problem):
        consume(values)


@pytest.mark.parametrize("reviewed", [True, False])
def test_retained_three_record_originals_can_only_extend_exact_fourth_record(
    h, sample, originals, reviewed
):
    from gpu_platform_contracts.incident_pre_native import RETAINED
    from test_quota_accounting import query

    f = sample
    before = accounting(h)
    old = retain(h, f)
    if reviewed:
        old = f.manager.review(
            h.bob,
            f.row["id"],
            dict(
                probe_id=old["id"],
                receipt_sha256=digest(old),
                reason="TEST independent diagnostic review",
            ),
            f.revision,
            "review",
        )
    f.body["journals"] = [
        append_qualification(j, k, p) for j, k, p in zip(f.journals, f.keys, originals, strict=True)
    ]
    saved = retain(h, f, "qualified-extension")
    assert saved["previous_receipt_sha256"] == digest(old)
    assert retain(h, f, "qualified-extension") == saved
    with pytest.raises(Problem):
        retain(h, f, "no-second-extension")
    assert (
        len(query(h, "SELECT * FROM control.serving_group_events WHERE kind=%s", (RETAINED,))) == 2
    )
    assert accounting(h) == before


def test_retained_original_head_cannot_be_rebased_to_a_new_valid_signed_probe(h, sample, originals):
    from test_incident_pre_native import bundle

    f = sample
    retain(h, f)
    before = accounting(h)
    candidate = bundle(f.journals[0]["scope"], f.keys[0])  # A valid but DIFFERENT nonce/hash head.
    f.body["journals"] = [
        append_qualification(candidate, f.keys[0], originals[0]),
        append_qualification(f.journals[1], f.keys[1], originals[1]),
    ]
    with pytest.raises(Problem):
        retain(h, f, "rebase-refused")
    assert accounting(h) == before


def test_qualified_pre_effect_cut_reuses_atomic_original_disposition_and_preserves_unknown(
    h, final
):
    f = final
    before = accounting(h)
    answer = resolve(h, f)
    assert answer["pre_native_non_acquisition_verified"] and answer["device_reaccepted"]
    assert not answer["kernel_transition_verified"] and not answer["physical_return_verified"]
    assert not answer["settlement_approved"] and answer["unmeasured_usage"] == "Unknown"
    after = accounting(h)
    for name in ("ledger", "usage_intervals", "serving_settlements", "attempts", "credit_costs"):
        assert after[name] == before[name]
    assert after["reservations"][0]["state"] == after["credit_holds"][0]["state"] == "Released"
    assert len([p for p in after["credit_postings"] if p["kind"] == "IncidentDisposition"]) == 1
    assert resolve(h, f) == answer
    view = ServingIncidentService(h.db.uow).read(h.bob, f.row["id"])
    assert view["execution_retirement"]["retired"] and not view["launch_quarantine"]["blocked"]


@pytest.mark.parametrize(
    "fault",
    [
        "boot",
        "node",
        "namespace",
        "source",
        "decision",
        "self",
        "no-catalog",
        "financial",
        "runtime-event",
    ],
)
def test_current_or_authorization_drift_cannot_commit(h, final, fault):
    from test_quota_accounting import query

    f = final
    runtime = f.group["binding"]["user_runtime"]
    if fault in {"boot", "node"}:
        value = f.api.objects["/api/v1/nodes/" + runtime["nodes"][0]["name"]]
        if fault == "boot":
            value["status"]["nodeInfo"]["bootID"] = str(uuid4())
        else:
            value["metadata"]["uid"] = str(uuid4())
    elif fault == "namespace":
        f.api.objects["/api/v1/namespaces/" + runtime["namespace"]["name"]]["metadata"]["uid"] = (
            str(uuid4())
        )
    elif fault == "source":
        query(h, "UPDATE control.release_authority_sources SET revoked=true")
    elif fault == "decision":
        f.decision["resolution_sha256"] = "f" * 64
    elif fault == "no-catalog":
        f.resolver.catalog = None
    elif fault == "runtime-event":
        with h.db.uow() as u:
            u.serving_groups.event(f.group["id"], "TEST-new-runtime", {})
            u.commit()
    elif fault == "financial":
        query(
            h,
            "UPDATE control.credit_holds SET unconsumed_microcredits=unconsumed_microcredits+1 WHERE attempt_id=%s",
            (f.group["attempt_id"],),
        )
    before = accounting(h)
    with pytest.raises(Problem):
        if fault == "self":
            f.resolver.resolve(h.operator, f.row["id"], f.decision, f.revision, "self")
        else:
            resolve(h, f)
    assert accounting(h) == before


@pytest.mark.parametrize("same", [True, False])
def test_competing_final_decisions_never_double_release(h, final, same):
    f = final

    def call(i):
        try:
            return h.db.run(lambda: resolve(h, f, "same" if same else str(i)))
        except Problem as error:
            return error.code

    with ThreadPoolExecutor(max_workers=4) as pool:
        answers = list(pool.map(call, range(4)))
    success = [v for v in answers if isinstance(v, dict)]
    assert len(success) == (4 if same else 1) and all(v == success[0] for v in success)
    assert (
        len([p for p in accounting(h)["credit_postings"] if p["kind"] == "IncidentDisposition"])
        == 1
    )


def test_audit_failure_rolls_back_all_then_restart_lost_reply_replays(h, final, monkeypatch):
    f = final
    before = accounting(h)

    def fail(*a, **kw):
        raise RuntimeError("TEST audit failed")

    with monkeypatch.context() as p:
        p.setattr(Operations, "audit", fail)
        with pytest.raises(RuntimeError):
            resolve(h, f)
    assert accounting(h) == before
    saved = resolve(h, f)
    f.resolver = ServingIncidentResolutionService(h.db.uow, f.catalog)
    assert resolve(h, f) == saved


def test_positive_accounted_usage_cannot_be_relabelled_pre_native(h, final):
    from test_incident_resolution import add_open

    f = final
    add_open(h, f)
    before = accounting(h)
    with pytest.raises(Problem):
        f.resolver.read(h.bob, f.row["id"])
    assert accounting(h) == before


@pytest.mark.parametrize("fault", ["runtime-evidence", "occupied-slot"])
def test_valid_originals_cannot_cover_other_effect_or_remote_engine(final, fault):
    from gpu_platform.application.serving_incident_pre_native import ServingIncidentPreNativeService

    f = final
    # Explicit TEST target drift; positive byte witness does not cover it.
    target = dict(
        evidence_counts={"runtime_operating_pins": 0}, invocation_exposure=dict(slot=None)
    )
    if fault == "runtime-evidence":
        target["evidence_counts"]["runtime_operating_pins"] = 1
    else:
        target["invocation_exposure"]["slot"] = {"TEST": "remote engine"}
    with pytest.raises(Problem):
        ServingIncidentPreNativeService.readmission_cut(f.inputs, f.saved, target)


def test_commit_reply_loss_and_revoked_replay_do_not_issue_another_disposition(
    h, final, monkeypatch
):
    from gpu_platform.adapters.postgres.database import PgUnitOfWork
    from test_quota_accounting import query

    f = final
    commit = PgUnitOfWork.commit

    def lost(u):
        commit(u)
        raise RuntimeError("TEST committed reply lost")

    with monkeypatch.context() as p:
        p.setattr(PgUnitOfWork, "commit", lost)
        with pytest.raises(RuntimeError):
            resolve(h, f)
    saved = resolve(h, f)
    assert saved["state"] == "ResolvedOperatorBorneUnmeasured"
    before = accounting(h)
    query(
        h,
        "UPDATE control.principals SET policy_admin=false,revision=revision+1 WHERE id=%s",
        (saved["reviewer_id"],),
    )
    with pytest.raises(Problem):
        resolve(h, f)
    assert accounting(h) == before


def test_official_HTTP_client_and_CLI_use_the_same_qualified_final_consumer(h, final, tmp_path):
    import typer
    from fastapi.testclient import TestClient
    from gpu_platform.transport.api import create_app
    from gpu_platform_cli.serving import register_serving_cli
    from gpu_platform_client.client import Client
    from typer.testing import CliRunner

    f = final
    app = create_app(
        h.service,
        h.db.run,
        "TEST-pre-native-resolution-cursor-over-32",
        user_serving_catalog=f.catalog,
    )
    with TestClient(app) as http:

        def connection(_):
            return Client("http://testserver", h.bob, transport=http._transport)

        with connection(None) as client:
            view = client.user_serving_incident_resolution(f.row["id"])
            assert view["cut"]["readmission"]["pre_native_non_acquisition_verified"]
        cli = typer.Typer()
        register_serving_cli(cli, connection, lambda value: typer.echo(json.dumps(value)))
        path = tmp_path / "TEST-decision.json"
        path.write_text(json.dumps(f.decision))
        args = [
            "serving",
            "incident-resolve",
            str(f.row["id"]),
            str(path),
            "--revision",
            str(f.revision),
            "--key",
            "cli",
        ]
        result = CliRunner().invoke(cli, args)
        assert result.exit_code == 0, result.output
        saved = json.loads(result.stdout)
        assert (
            saved["pre_native_non_acquisition_verified"] and not saved["kernel_transition_verified"]
        )
        assert json.loads(CliRunner().invoke(cli, args).stdout) == saved


@pytest.mark.parametrize("fault", ["expired", "second-read-boot", "denied"])
def test_qualified_cut_rechecks_identity_and_deadline_before_commit(h, final, monkeypatch, fault):
    f = final
    before = accounting(h)
    if fault == "expired":
        from gpu_platform.application import serving_incident_resolution as module

        ticks = iter((0, 61))
        monkeypatch.setattr(module.time, "monotonic", lambda: next(ticks))
    else:
        request = f.api.request
        calls = []

        def changed(method, path, body=None):
            calls.append(path)
            if fault == "denied":
                return 403, {}
            if len(calls) == 5:
                node = f.group["binding"]["user_runtime"]["nodes"][0]
                f.api.objects["/api/v1/nodes/" + node["name"]]["status"]["nodeInfo"]["bootID"] = (
                    str(uuid4())
                )
            return request(method, path, body)

        monkeypatch.setattr(f.api, "request", changed)
    with pytest.raises(Problem):
        resolve(h, f)
    assert accounting(h) == before


@pytest.mark.parametrize(
    "fault",
    [
        "missing",
        "root",
        "terminal",
        "ready",
        "raw",
        "head",
        "namespace",
        "host-intent",
        "observer-header",
    ],
)
def test_signed_original_mismatch_or_any_effect_cannot_be_qualified(h, sample, originals, fault):
    f = sample
    payload = copy.deepcopy(originals[0])
    scope = copy.deepcopy(f.journals[0]["scope"])
    if fault == "missing":
        with pytest.raises(Problem):
            retain(h, f)
            ServingIncidentResolutionService(h.db.uow, None).read(h.bob, f.row["id"])
        return
    if fault == "root":
        payload["native_root"]["entries"] = ["TEST-container"]
    elif fault in {"terminal", "ready", "raw"}:
        payload[
            {"terminal": "terminal_base64", "ready": "ready_base64", "raw": "S1_base64"}[fault]
        ] = base64.b64encode(b"{}").decode()
    elif fault == "head":
        scope["original"]["S1_head"] = "e" * 64
    elif fault == "namespace":
        ready = json.loads(base64.b64decode(payload["ready_base64"]))
        ready["originals"]["startup"]["journal"]["host_bootstrap"]["target"][
            "trial_namespace_uid"
        ] = str(uuid4())
        payload["ready_base64"] = base64.b64encode(canonical(ready)).decode()
    else:
        raw = base64.b64decode(payload["S1_base64"])
        with sqlite3.connect(":memory:") as db:
            db.deserialize(raw)
            if fault == "host-intent":
                db.execute("INSERT INTO events VALUES (1,'{}',?,?)", ("0" * 64, "e" * 64))
            else:
                header = json.loads(db.execute("SELECT body FROM scope").fetchone()[0])
                header.pop("host_bootstrap")
                db.execute("UPDATE scope SET body=?", (canonical(header).decode(),))
            db.commit()
            raw = db.serialize()
        payload["S1_base64"] = base64.b64encode(raw).decode()
        scope["original"]["S1_metadata_sha256"] = hashlib.sha256(
            raw
        ).hexdigest()  # TEST even a re-bound raw digest is insufficient.
    with pytest.raises((ValueError, KeyError)):
        closure.validate(payload, scope, f.journals[0]["records"][0]["body"]["payload"])
