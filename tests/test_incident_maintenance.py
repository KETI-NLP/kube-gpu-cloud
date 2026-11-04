"""Synthetic host transitions + real durable journal/PG/API. No hardware return."""

import copy
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from gpu_platform.adapters.postgres.repositories import Operations
from gpu_platform.application.serving_incident_maintenance import ServingIncidentMaintenanceService
from gpu_platform.application.serving_incidents import ServingIncidentService
from gpu_platform.application.user_workloads import UserWorkloadService
from gpu_platform.domain.models import Problem
from gpu_platform_agent import incident_maintenance as native
from gpu_platform_evidence import canonical, digest, generate
from gpu_platform_evidence import incident_maintenance as contract
from gpu_platform_evidence.boundary_events import signed
from psycopg.types.json import Jsonb
from test_quota_accounting import query
from test_serving_groups import group_row
from test_serving_incident_scope import sources
from test_serving_incidents import accounting
from test_serving_incidents import incident_case as incident_case
from test_user_serving_routes import route_case as route_case


def snapshot(binding, boot=None):
    return dict(
        boot_id=boot or binding["before_boot_id"],
        machine_id_sha256="a" * 64,
        pid1_sha256="b" * 64,
        pid1_start_ticks=100,
        namespaces=[[1, 2], [1, 3], [1, 4]],
        devices=[
            dict(uuid=gpu, pci=f"0000:{n:02x}:00.0", major=195, minor=n)
            for n, gpu in enumerate(binding["devices"])
        ],
    )


def resign(bundle, key):
    previous = "0" * 64
    for n, record in enumerate(bundle["records"], 1):
        body = record["body"]
        body.update(sequence=n, previous_hash=previous, payload_sha256=digest(body["payload"]))
        bundle["records"][n - 1] = signed(key, contract.JOURNAL, body)
        previous = digest(bundle["records"][n - 1])


@pytest.fixture
def maintenance_case(h, incident_case, tmp_path, monkeypatch):
    row, _, revision, service, _, _ = incident_case
    pairs = sources(h, row)
    keys = []
    with h.db.uow() as u:
        actor = UserWorkloadService.actor(u, h.operator)
        for _, release in pairs:
            private, public = generate()
            release["registration"]["public_key"] = public
            release["registration"]["revision"] = 2
            release["registration"]["epoch"] = str(uuid4())
            u.release_authority.register(
                release,
                hashlib.sha256(uuid4().bytes).hexdigest(),
                1,
                actor=actor,
                project_id=group_row(h, row)["project_id"],
            )
            keys.append(private)
        u.commit()
    plan = service.read(h.operator, row["id"])
    request = service.request(
        h.operator,
        row["id"],
        dict(
            plan_sha256=plan["plan_sha256"],
            policy="operator-borne-unmeasured-usage/v1",
            reason="TEST incident",
        ),
        revision,
        "request",
    )
    paths, bindings, bundles = [], [], []
    monkeypatch.setattr(native, "host_snapshot", snapshot)
    for n, (candidate, key) in enumerate(
        zip(plan["target"]["registered_device_scope"]["candidates"], keys, strict=True)
    ):
        binding = dict(
            profile=contract.PROFILE,
            incident_id=request["id"],
            request_sha256=digest(request),
            cluster_uid=plan["target"]["cluster_uid"],
            node_uid=candidate["node_uid"],
            before_boot_id=candidate["boot_id"],
            devices=sorted(candidate["device_uuids"]),
        )
        path = tmp_path / f"node-{n}"
        with native.IncidentMaintenance(path, binding, key, create=True) as producer:
            bundles.append(producer.before())
        paths.append(path)
        bindings.append(binding)
    body = dict(
        incident_id=request["id"],
        request_sha256=digest(request),
        plan_sha256=plan["plan_sha256"],
        impact_sha256="c" * 64,
        checkpoints=bundles,
        reason="TEST explicit maintenance impact",
    )
    manager = ServingIncidentMaintenanceService(h.db.uow)
    return dict(
        row=row,
        revision=revision,
        request=request,
        manager=manager,
        body=body,
        paths=paths,
        keys=keys,
        bindings=bindings,
        pairs=pairs,
        plan=plan,
    )


def prepare(h, case):
    return case["manager"].prepare(
        h.operator, case["row"]["id"], case["body"], case["revision"], "prepare"
    )


def transitions(h, case, monkeypatch):
    receipt = prepare(h, case)
    journals = []
    # All dispatch intents precede either node/source boot transition.
    for path, binding, key in zip(case["paths"], case["bindings"], case["keys"], strict=True):
        with native.IncidentMaintenance(path, binding, key) as producer:
            producer.arm(lambda: case["manager"].read(h.operator, case["row"]["id"]))
    for path, binding, key, pair in zip(
        case["paths"], case["bindings"], case["keys"], case["pairs"], strict=True
    ):
        boot = str(uuid4())
        with monkeypatch.context() as patch:
            patch.setattr(
                native, "host_snapshot", lambda b, current_boot=boot: snapshot(b, current_boot)
            )
            with native.IncidentMaintenance(path, binding, key) as restarted:
                journals.append(restarted.after())
                assert restarted.after() == journals[-1]
        # TEST-only source boot rotation; never a reboot/evidence authority.
        for kind, registration in zip(("allocation", "release"), pair, strict=True):
            registration = copy.deepcopy(registration)
            registration["registration"]["scope"]["boot_id"] = boot
            query(
                h,
                f"UPDATE control.{kind}_authority_sources SET body=%s WHERE id=%s",
                (Jsonb(registration), registration["registration"]["source_id"]),
            )
    return receipt, dict(
        maintenance_id=receipt["id"], receipt_sha256=digest(receipt), journals=journals
    )


def test_prospective_pin_restart_exact_dispatch_and_independent_review_no_refund(
    h, maintenance_case, monkeypatch
):
    case = maintenance_case
    before = accounting(h)
    receipt, body = transitions(h, case, monkeypatch)
    assert prepare(h, case) == receipt  # Historical replay survives the changed boot.
    observed = case["manager"].observe(
        h.operator, case["row"]["id"], body, case["revision"], "observe"
    )
    assert observed["state"] == "KernelTransitionsRetained"
    restarted = ServingIncidentMaintenanceService(h.db.uow)
    assert (
        restarted.observe(h.operator, case["row"]["id"], body, case["revision"], "observe")
        == observed
    )
    view = restarted.read(h.operator, case["row"]["id"])
    assert view["maintenance_current"]
    review = dict(
        maintenance_id=receipt["id"],
        receipt_sha256=digest(observed),
        plan_sha256=view["plan_sha256"],
        reason="TEST independent review",
    )
    with pytest.raises(Problem):
        restarted.review(h.operator, case["row"]["id"], review, case["revision"], "self-review")
    # Use current principal IDs rather than fixture token spelling for promotion.
    with h.db.uow() as u:
        reviewer = UserWorkloadService.actor(u, h.bob)
    query(
        h,
        "UPDATE control.principals SET policy_admin=true,revision=revision+1 WHERE id=%s",
        (reviewer.id,),
    )
    result = restarted.review(h.bob, case["row"]["id"], review, case["revision"], "review")
    assert result["state"] == "KernelTransitionsReviewed"
    assert restarted.review(h.bob, case["row"]["id"], review, case["revision"], "review") == result
    assert all(
        result[k] is False
        for k in (
            "fencing_verified",
            "device_reaccepted",
            "physical_return_verified",
            "execution_enabled",
            "credit_hold_released",
            "reservation_released",
            "settlement_approved",
        )
    )
    assert accounting(h) == before
    events = query(
        h,
        "SELECT kind FROM control.serving_group_events WHERE kind=ANY(%s) ORDER BY position",
        (list(contract.EVENTS),),
    )
    assert [e["kind"] for e in events] == list(contract.EVENTS)
    query(
        h,
        "UPDATE control.principals SET policy_admin=false,revision=revision+1 WHERE id=%s",
        (reviewer.id,),
    )
    with pytest.raises(Problem):
        restarted.review(h.bob, case["row"]["id"], review, case["revision"], "review")


@pytest.mark.parametrize(
    "fault", ["signature", "node", "boot", "request", "missing", "order", "authority"]
)
def test_prepare_rejects_unsigned_wrong_scope_incomplete_or_escalated_checkpoints(
    h, maintenance_case, fault
):
    case = maintenance_case
    body = copy.deepcopy(case["body"])
    bundle = body["checkpoints"][0]
    if fault == "signature":
        bundle["records"][0]["signature"] = "0" * 128
    elif fault == "node":
        bundle["scope"]["node_uid"] = str(uuid4())
    elif fault == "boot":
        bundle["scope"]["before_boot_id"] = str(uuid4())
    elif fault == "request":
        body["request_sha256"] = "f" * 64
    elif fault == "missing":
        body["checkpoints"].pop()
    elif fault == "order":
        body["checkpoints"].reverse()
    else:
        bundle["records"][0]["body"]["release_verified"] = True
    before = accounting(h)
    with pytest.raises(Problem):
        case["manager"].prepare(h.operator, case["row"]["id"], body, case["revision"], "bad")
    assert case["manager"].read(h.operator, case["row"]["id"])["maintenance"] is None
    assert accounting(h) == before


def test_dispatch_is_durable_single_attempt_and_same_boot_cannot_complete(maintenance_case, h):
    case = maintenance_case
    prepare(h, case)
    path, binding, key = case["paths"][0], case["bindings"][0], case["keys"][0]
    with native.IncidentMaintenance(path, binding, key) as producer:
        producer.arm(lambda: case["manager"].read(h.operator, case["row"]["id"]))
        raw = canonical(producer.journal.bundle())
    with native.IncidentMaintenance(path, binding, key) as restarted:
        with pytest.raises(ValueError):
            restarted.arm(lambda: case["manager"].read(h.operator, case["row"]["id"]))
        with pytest.raises(ValueError):
            restarted.after()
        assert canonical(restarted.journal.bundle()) == raw


@pytest.mark.parametrize("fault", ["host", "device", "major", "minor"])
def test_post_boot_host_or_device_change_fails_before_append(
    h, maintenance_case, monkeypatch, fault
):
    case = maintenance_case
    prepare(h, case)
    path, binding, key = case["paths"][0], case["bindings"][0], case["keys"][0]
    with native.IncidentMaintenance(path, binding, key) as producer:
        producer.arm(lambda: case["manager"].read(h.operator, case["row"]["id"]))
        raw = canonical(producer.journal.bundle())
        value = snapshot(binding, str(uuid4()))
        if fault == "host":
            value["machine_id_sha256"] = "d" * 64
        elif fault == "device":
            value["devices"][0]["uuid"] = "GPU-" + str(uuid4())
        else:
            value["devices"][0][fault] += 1
        monkeypatch.setattr(native, "host_snapshot", lambda _: value)
        with pytest.raises(ValueError):
            producer.after()
        assert canonical(producer.journal.bundle()) == raw


def test_current_permission_and_changed_view_reject_dispatch_without_record(h, maintenance_case):
    case = maintenance_case
    prepare(h, case)
    with native.IncidentMaintenance(
        case["paths"][0], case["bindings"][0], case["keys"][0]
    ) as producer:
        with pytest.raises(Problem):
            producer.arm(lambda: case["manager"].read(h.token, case["row"]["id"]))
        assert producer.journal.state()["sequence"] == 1
        view = case["manager"].read(h.operator, case["row"]["id"])
        values = iter([view, {**view, "maintenance_current": False}])
        with pytest.raises(ValueError):
            producer.arm(lambda: next(values))
        assert producer.journal.state()["sequence"] == 1


def test_concurrent_prepare_and_atomic_audit_failure(h, maintenance_case, monkeypatch):
    case = maintenance_case
    before = accounting(h)
    with monkeypatch.context() as patch:

        def fail(*args, **kwargs):
            raise RuntimeError("TEST audit failed")

        patch.setattr(Operations, "audit", fail)
        with pytest.raises(RuntimeError):
            prepare(h, case)
    assert case["manager"].read(h.operator, case["row"]["id"])["maintenance"] is None
    with ThreadPoolExecutor(max_workers=4) as pool:
        receipts = list(pool.map(lambda _: h.db.run(lambda: prepare(h, case)), range(4)))
    assert all(r == receipts[0] for r in receipts)
    assert (
        len(
            query(
                h, "SELECT * FROM control.serving_group_events WHERE kind=%s", (contract.PREPARED,)
            )
        )
        == 1
    )
    assert accounting(h) == before


@pytest.mark.parametrize(
    "fault", ["prefix", "dispatch", "source-boot", "reservation", "missing-rank"]
)
def test_observe_requires_original_prefix_exact_dispatch_current_sources_and_financial_CAS(
    h, maintenance_case, monkeypatch, fault
):
    case = maintenance_case
    _, body = transitions(h, case, monkeypatch)
    if fault in {"prefix", "dispatch"}:
        bundle = body["journals"][0]
        if fault == "prefix":
            bundle["records"][0]["body"]["payload"]["pid1_start_ticks"] += 1
        else:
            bundle["records"][1]["body"]["payload"]["receipt_sha256"] = "f" * 64
        resign(bundle, case["keys"][0])  # Valid signatures do not replace the pinned prefix.
    elif fault == "source-boot":
        release = copy.deepcopy(case["pairs"][0][1])
        release["registration"]["scope"]["boot_id"] = str(uuid4())
        query(
            h,
            "UPDATE control.release_authority_sources SET body=%s WHERE id=%s",
            (Jsonb(release), release["registration"]["source_id"]),
        )
    elif fault == "reservation":
        query(
            h,
            "UPDATE control.credit_holds SET unconsumed_microcredits=unconsumed_microcredits+1 WHERE attempt_id=%s",
            (group_row(h, case["row"])["attempt_id"],),
        )
    else:
        body["journals"].pop()
    before = accounting(h)
    with pytest.raises(Problem):
        case["manager"].observe(h.operator, case["row"]["id"], body, case["revision"], "bad")
    assert case["manager"].read(h.operator, case["row"]["id"])["maintenance"]["state"] == "Prepared"
    assert accounting(h) == before


def test_http_client_CLI_roundtrip_and_no_caller_flags(h, maintenance_case, tmp_path):
    import typer
    from gpu_platform_cli.serving import register_serving_cli
    from gpu_platform_client.client import Client
    from typer.testing import CliRunner

    case = maintenance_case
    row = case["row"]["id"]
    path = f"/api/v1/user-serving-deployments/{row}/incident/maintenance"
    headers = {"Authorization": "Bearer " + h.operator}
    assert h.client.post(path, json=case["body"], headers=headers).status_code == 428
    headers.update({"If-Match": f'"{case["revision"]}"', "Idempotency-Key": "flags"})
    assert (
        h.client.post(
            path, json={**case["body"], "fencing_verified": True}, headers=headers
        ).status_code
        == 422
    )
    cli = typer.Typer()
    register_serving_cli(
        cli,
        lambda _: Client("http://testserver", h.operator, transport=h.client._transport),
        lambda v: typer.echo(json.dumps(v)),
    )
    document = tmp_path / "input.json"
    document.write_text(json.dumps(case["body"]))
    args = [
        "serving",
        "incident-maintenance-prepare",
        row,
        str(document),
        "--revision",
        str(case["revision"]),
        "--key",
        "cli",
    ]
    first = CliRunner().invoke(cli, args)
    assert first.exit_code == 0, first.output
    replay = CliRunner().invoke(cli, args)
    assert replay.exit_code == 0 and json.loads(replay.output) == json.loads(first.output)
    view = CliRunner().invoke(cli, ["serving", "incident-maintenance", row])
    assert view.exit_code == 0 and json.loads(view.output)["maintenance_current"]


def test_prepared_maintenance_cannot_be_rebound_by_incident_replan(h, maintenance_case):
    case = maintenance_case
    prepare(h, case)
    request = case["request"]
    query(h, "UPDATE control.release_authority_sources SET revoked=true,revision=revision+1")
    service = ServingIncidentService(h.db.uow)
    plan = service.read(h.operator, case["row"]["id"])
    body = dict(
        incident_id=request["id"],
        previous_request_sha256=digest(request),
        plan_sha256=plan["plan_sha256"],
        policy=request["policy"],
        reason="TEST disallowed rebind",
    )
    with pytest.raises(Problem, match="ServingIncidentReplanUnavailable"):
        service.replan(h.operator, case["row"]["id"], body, case["revision"], "replan")


def binding():
    return dict(
        profile=contract.PROFILE,
        incident_id=str(uuid4()),
        request_sha256="a" * 64,
        cluster_uid=str(uuid4()),
        node_uid=str(uuid4()),
        before_boot_id=str(uuid4()),
        devices=["GPU-" + str(uuid4())],
    )


@pytest.mark.parametrize(
    "fault",
    [
        "none",
        "zero-pid1-ticks",
        "negative-pid1-ticks",
        "missing-device",
        "wrong-minor",
        "wrong-major",
        "boot-race",
        "non-root",
    ],
)
def test_fixed_native_reader_uses_kernel_proc_and_char_identity_only(monkeypatch, fault):
    import stat
    from pathlib import Path
    from types import SimpleNamespace

    scope = binding()
    info = "Model: TEST\nGPU UUID: " + scope["devices"][0] + "\nDevice Minor: 0\n"
    boots = iter(
        [scope["before_boot_id"], str(uuid4()) if fault == "boot-race" else scope["before_boot_id"]]
    )

    def read(path, limit=16384):
        path = str(path)
        if path == "/proc/sys/kernel/random/boot_id":
            return (next(boots) + "\n").encode()
        if path == "/etc/machine-id":
            return b"a" * 32
        assert path == "/proc/driver/nvidia/gpus/0000:21:00.0/information"
        return info.encode()

    monkeypatch.setattr(native, "_read", read)
    monkeypatch.setattr(
        native,
        "_pid1",
        lambda: (
            0 if fault == "zero-pid1-ticks" else -1 if fault == "negative-pid1-ticks" else 100,
            [[1, 2], [1, 3], [1, 4]],
            "b" * 64,
        ),
    )
    real_os = native.os
    fake_os = SimpleNamespace(
        **{
            name: (lambda: 1000 if fault == "non-root" else 0)
            for name in ("getuid", "geteuid", "getgid", "getegid")
        },
        major=real_os.major,
        minor=real_os.minor,
    )
    monkeypatch.setattr(native, "os", fake_os)
    monkeypatch.setattr(
        Path,
        "iterdir",
        lambda _: iter(
            [] if fault == "missing-device" else [Path("/proc/driver/nvidia/gpus/0000:21:00.0")]
        ),
    )
    fake_os.stat = lambda *args, **kwargs: SimpleNamespace(
        st_mode=stat.S_IFCHR | 0o600,
        st_rdev=real_os.makedev(
            196 if fault == "wrong-major" else 195, 1 if fault == "wrong-minor" else 0
        ),
    )
    if fault in {"none", "zero-pid1-ticks"}:
        result = native.host_snapshot(scope)
        assert result["boot_id"] == scope["before_boot_id"]
        assert result["devices"] == [
            dict(uuid=scope["devices"][0], pci="0000:21:00.0", major=195, minor=0)
        ]
    else:
        with pytest.raises(ValueError):
            native.host_snapshot(scope)


def test_journal_writer_exclusive_and_replacement_or_corruption_not_adopted(tmp_path, monkeypatch):
    scope = binding()
    key, _ = generate()
    monkeypatch.setattr(native, "host_snapshot", snapshot)
    path = tmp_path / "journal"
    with native.IncidentMaintenance(path, scope, key, create=True) as original:
        before = original.before()
        assert original.before() == before
        with pytest.raises(BlockingIOError):
            native.IncidentMaintenance(path, scope, key)
    with pytest.raises(ValueError):
        native.IncidentMaintenance(path, {**scope, "incident_id": str(uuid4())}, key)
    with native.IncidentMaintenance(path, scope, key) as restored:
        assert restored.journal.bundle() == before


def test_clock_reversal_cannot_replace_explicit_kernel_transition(tmp_path, monkeypatch):
    scope = binding()
    key, public = generate()
    monkeypatch.setattr(native, "host_snapshot", snapshot)
    with native.IncidentMaintenance(tmp_path / "journal", scope, key, create=True) as producer:
        bundle = producer.before()
    # Wall time does not stand in for a different boot; valid signed Before
    # with a later timestamp still has no Dispatch/After transition at all.
    bundle["records"][0]["body"]["observed_ns"] = 1
    resign(bundle, key)
    state = contract.replay(bundle, scope, public)
    assert not state["kernel_transition_observed"] and not state["release_verified"]


def test_installed_node_module_cli_private_export_and_no_key_output(tmp_path, monkeypatch, capsys):
    import sys

    scope = binding()
    key, _ = generate()
    binding_path, key_path = tmp_path / "binding.json", tmp_path / "key.hex"
    binding_path.write_bytes(canonical(scope))
    binding_path.chmod(0o644)
    key_path.write_text(key)
    key_path.chmod(0o600)
    journal, output = tmp_path / "journal", tmp_path / "before.json"
    monkeypatch.setattr(native, "host_snapshot", snapshot)
    args = [
        "incident-maintenance",
        "before",
        "--directory",
        str(journal),
        "--binding",
        str(binding_path),
        "--key-file",
        str(key_path),
        "--output",
        str(output),
        "--create",
    ]
    monkeypatch.setattr(sys, "argv", args)
    native.main()
    stdout = capsys.readouterr().out
    assert key not in stdout and key not in output.read_text()
    assert json.loads(stdout)["hardware_operation_performed"] is False
    assert output.stat().st_mode & 0o777 == 0o600
    assert len(json.loads(output.read_bytes())["records"]) == 1
    args[1] = "status"
    args.remove("--create")
    args[args.index("--output") + 1] = str(tmp_path / "status.json")
    native.main()
    assert json.loads((tmp_path / "status.json").read_bytes()) == json.loads(output.read_bytes())


def test_lost_dispatch_commit_response_resumes_original_history_without_redispatch(
    tmp_path, monkeypatch
):
    scope = binding()
    key, _ = generate()
    path = tmp_path / "journal"
    monkeypatch.setattr(native, "host_snapshot", snapshot)
    with native.IncidentMaintenance(path, scope, key, create=True) as producer:
        before = producer.before()
        view = dict(
            maintenance_current=True,
            maintenance=dict(id=str(uuid4()), state="Prepared", nodes=[dict(before=before)]),
        )
        append = producer.journal.append

        def lost(*args, **kwargs):
            append(*args, **kwargs)
            raise TimeoutError("TEST response lost AFTER durable append")

        with monkeypatch.context() as patch:
            patch.setattr(producer.journal, "append", lost)
            with pytest.raises(TimeoutError):
                producer.arm(lambda: view)
    with native.IncidentMaintenance(path, scope, key) as resumed:
        assert resumed.journal.state()["sequence"] == 2
        with pytest.raises(ValueError):
            resumed.arm(lambda: view)


@pytest.mark.parametrize("stage", ["observe", "review"])
def test_later_audit_failure_rolls_back_evidence_and_idempotency(
    h, maintenance_case, monkeypatch, stage
):
    case = maintenance_case
    _, observation = transitions(h, case, monkeypatch)
    manager, actor, values = case["manager"], h.operator, observation
    if stage == "review":
        observed = manager.observe(
            actor, case["row"]["id"], observation, case["revision"], "observe"
        )
        with h.db.uow() as u:
            reviewer = UserWorkloadService.actor(u, h.bob)
        query(
            h,
            "UPDATE control.principals SET policy_admin=true,revision=revision+1 WHERE id=%s",
            (reviewer.id,),
        )
        actor = h.bob
        values = dict(
            maintenance_id=observed["id"],
            receipt_sha256=digest(observed),
            plan_sha256=observed["observed_plan_sha256"],
            reason="TEST independent audit",
        )
    before = manager.read(actor, case["row"]["id"])
    financial = accounting(h)

    def fail(*args, **kwargs):
        raise RuntimeError("TEST audit failed")

    with monkeypatch.context() as patch:
        patch.setattr(Operations, "audit", fail)
        with pytest.raises(RuntimeError):
            getattr(manager, stage)(actor, case["row"]["id"], values, case["revision"], "later")
    assert manager.read(actor, case["row"]["id"]) == before
    result = getattr(manager, stage)(actor, case["row"]["id"], values, case["revision"], "later")
    assert result["state"] == (
        "KernelTransitionsRetained" if stage == "observe" else "KernelTransitionsReviewed"
    )
    assert accounting(h) == financial
