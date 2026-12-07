"""User LWS intent, admission and conservative group lifecycle on fresh PostgreSQL."""

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from uuid import uuid4

import psycopg
import pytest
from gpu_platform.adapters.lws_runtime import LwsRuntime
from gpu_platform.adapters.postgres.bootstrap import ALICE, TENANT
from gpu_platform.application.serving_groups import ServingGroupService, ServingGroupWorker
from gpu_platform.application.serving_reservations import ServingReservations
from gpu_platform.application.user_serving import UserServingService
from gpu_platform.domain.models import Problem
from gpu_platform_contracts.planning import canonical
from test_quota_accounting import query
from test_serving_deployments import PATH, preflight, stop
from test_serving_groups import Cluster, FixtureLaunch, bound, group_row
from test_user_submissions import configure_credit, installed, policy, publish, spec
from test_workload_compiler import fixture, policy_digest

USER_PATH = "/api/v1/user-serving-deployments"


def draft(h):
    s = spec(h)
    s.update(
        kind="serving",
        adapter="lws-v1",
        storage_refs=[],
        secret_refs=[],
        reporting={"mode": "none"},
        max_allocated_seconds=60,
    )
    s["resources"].update(
        nodes=2,
        gpu_per_node=1,
        gpu_class="nvidia-full",
        cpu_millicores_per_node=250,
        memory_bytes_per_node=268435456,
    )
    return {
        "name": "my model",
        "spec": s,
        "options": {"port": 8080, "worker_argv": ["python3", "worker.py", "private-worker"]},
    }


def create(h, values=None, key="create", credential=None):
    return h.client.post(
        USER_PATH,
        json=values or draft(h),
        headers={"Authorization": "Bearer " + (credential or h.token), "Idempotency-Key": key},
    )


def reserve(h, row, revision=1, key="reserve"):
    return h.client.post(
        f"{USER_PATH}/{row['id']}:reserve",
        headers={**h.headers, "If-Match": f'"{revision}"', "Idempotency-Key": key},
    )


def prepare(h, *, gateway=None, values=None):
    installed(h)
    configure_credit(h, kind="user-lws")
    d = values or draft(h)
    row = create(h, d).json()
    response = reserve(h, row)
    assert response.status_code == 200, response.text
    b = bound(h)
    b["ranks"][1]["architecture"] = "amd64"
    now = datetime.now(UTC)
    _, _, runtime = fixture(training=True, now=now)
    runtime.update(
        revision_sha256=row["plan"]["revision_sha256"],
        policy_sha256=policy_digest(policy(h)["policy"]),
        cluster_uid=b["cluster_uid"],
        namespace={"name": b["namespace"], "uid": b["namespace_uid"]},
        scope_id=b["scope_id"],
        queue={"name": b["queue"], "uid": b["queue_uid"]},
        nodes=[
            {
                "rank": i,
                "name": r["node_name"],
                "uid": r["node_uid"],
                "architecture": r["architecture"],
            }
            for i, r in enumerate(b["ranks"])
        ],
        storage=[],
        secrets=[],
    )
    if d["spec"]["resources"]["gpu_per_node"] == 0:
        runtime.update(gpu_class=None, gpu_resource=None)
    result = ServingGroupService(h.db.uow).prepare(
        h.token, row["id"], 2, b, "prepare", user_runtime=runtime, user_gateway=gateway
    )
    return row, b, runtime, result


def test_user_intent_api_privacy_policy_credit_stop_and_replay(h):
    installed(h)
    configure_credit(h, kind="user-lws")
    response = create(h)
    assert response.status_code == 201, response.text
    row = response.json()
    assert row["profile"] == "user-lws-v1" and row["state"] == "Draft"
    assert not row["execution_enabled"] and row["endpoint"] is None
    assert b"private-" not in response.content
    assert (
        b"private-"
        not in h.client.get(PATH, params={"project_id": h.project}, headers=h.headers).content
    )
    raw = h.client.get(f"{PATH}/{row['id']}/user-spec", headers=h.headers)
    assert raw.status_code == 200 and "private-worker" in raw.text
    assert create(h).json() == row
    checked = preflight(h, row)
    assert checked.status_code == 200, checked.text
    assert checked.json()["credit"]["fits"] and checked.json()["quota"]["fits"]
    held = reserve(h, row)
    assert held.status_code == 200, held.text
    assert held.json()["state"] == "Reserved"
    assert (
        query(h, "SELECT coordinator,spec FROM control.workloads")[0]["spec"]["kind"] == "user-lws"
    )
    assert all(
        r["reserved_gpu"] == 2
        for r in query(h, "SELECT * FROM control.quota_buckets WHERE reserved_gpu>0")
    )
    assert not query(h, "SELECT * FROM control.agent_commands")
    assert not h.worker.cycle()
    result = stop(h, row, revision=2)
    assert result.status_code == 200 and result.json()["state"] == "Stopped", result.text
    assert all(r["state"] == "Released" for r in query(h, "SELECT * FROM control.credit_holds"))
    assert not query(h, "SELECT * FROM control.ledger")
    assert create(h).json()["state"] == reserve(h, row).json()["state"] == "Stopped"
    assert b"private-" not in canonical(query(h, "SELECT detail FROM control.audit"))


def test_user_intent_current_policy_and_no_trial_rate_fallback(h):
    installed(h)
    configure_credit(h, kind="serving-lws")
    row = create(h).json()
    result = reserve(h, row)
    assert result.status_code == 409 and result.json()["error"]["code"] == "Unpriced", result.text
    p = policy(h, revision=2)
    p["policy"]["allowed_adapters"] = ["container-v1"]
    assert publish(h, p, revision=1).status_code == 200
    assert reserve(h, row).status_code == 422
    assert not query(h, "SELECT * FROM control.credit_holds")


@pytest.mark.parametrize("change", ["policy", "permission"])
def test_reserved_revocation_reconciles_without_execution(h, change):
    installed(h)
    configure_credit(h, kind="user-lws")
    row = create(h).json()
    assert reserve(h, row).status_code == 200
    if change == "policy":
        p = policy(h, 2)
        p["enabled"] = False
        assert publish(h, p, revision=1).status_code == 200
    else:
        query(h, "UPDATE control.memberships SET active=false WHERE principal_id=%s", (ALICE,))
    assert ServingReservations(h.db.uow).reconcile() == 1
    assert query(h, "SELECT state FROM control.serving_deployments")[0]["state"] == "Stopped"
    assert query(h, "SELECT state FROM control.credit_holds")[0]["state"] == "Released"


def test_group_compile_transfer_stop_and_default_runtime_boundary(h):
    row, b, runtime, result = prepare(h)
    group = group_row(h, row)
    assert result["deployment"]["state"] == "ExecutionPending"
    body = group["compiled_manifest"]
    assert body["kind"] == "LeaderWorkerSet"
    template = body["spec"]["leaderWorkerTemplate"]
    assert "private-worker" in template["workerTemplate"]["spec"]["containers"][0]["args"]
    assert group["binding"]["user_runtime"]["attempt_id"] == str(group["attempt_id"])
    assert str(group["attempt_id"]) != runtime["attempt_id"]
    assert sorted(r["state"] for r in query(h, "SELECT state FROM control.credit_holds")) == [
        "Held",
        "Released",
    ]
    api = Cluster(b)
    with pytest.raises(Problem, match="ServingRuntimeNotAccepted"):
        ServingGroupWorker(h.db.uow, LwsRuntime(api)).once()
    with pytest.raises(Problem, match="UserServingRuntimeNotAccepted"):
        LwsRuntime(api).create(group)
    assert api.calls == []
    assert stop(h, row, revision=3).json()["state"] == "Stopped"
    assert all(r["state"] == "Released" for r in query(h, "SELECT state FROM control.credit_holds"))
    assert not query(h, "SELECT * FROM control.ledger")


def test_bad_compiler_binding_rolls_back_transfer(h):
    row, b, runtime, _ = prepare(h)
    # A separate fresh draft uses a broken image/placement pair.
    second = create(h, key="second").json()
    # Free the first held resources.
    assert stop(h, row, revision=3).status_code == 200
    assert reserve(h, second, key="reserve-second").status_code == 200
    runtime["policy_sha256"] = "0" * 64
    from gpu_platform_contracts.planning import DraftError

    with pytest.raises(DraftError, match="PolicyBindingMismatch"):
        ServingGroupService(h.db.uow).prepare(
            h.token, second["id"], 2, b, "bad", user_runtime=runtime
        )
    assert h.client.get(f"{PATH}/{second['id']}", headers=h.headers).json()["state"] == "Reserved"
    assert len(query(h, "SELECT * FROM control.serving_groups")) == 1
    assert (
        len([r for r in query(h, "SELECT state FROM control.credit_holds") if r["state"] == "Held"])
        == 1
    )


def test_group_policy_change_releases_unissued_group(h):
    row, b, _, _ = prepare(h)
    p = policy(h, 2)
    assert publish(h, p, revision=1).status_code == 200
    worker = ServingGroupWorker(h.db.uow, LwsRuntime(Cluster(b)))
    assert worker.reconcile() == 1
    assert group_row(h, row)["state"] == "Stopped"
    assert all(r["state"] == "Released" for r in query(h, "SELECT state FROM control.credit_holds"))


def test_concurrent_create_and_reserve_have_one_effect(h):
    installed(h)
    configure_credit(h, kind="user-lws")
    values = draft(h)
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows = list(
            pool.map(
                lambda _: UserServingService(h.db.uow).create(h.token, values, "same"), range(8)
            )
        )
    assert len({r["id"] for r in rows}) == 1
    with ThreadPoolExecutor(max_workers=4) as pool:
        holds = list(
            pool.map(
                lambda _: ServingReservations(h.db.uow).reserve(h.token, rows[0]["id"], 1, "same"),
                range(8),
            )
        )
    assert all(r == holds[0] for r in holds)
    assert len(query(h, "SELECT * FROM control.user_serving_intents")) == 1
    assert len(query(h, "SELECT * FROM control.credit_holds")) == 1


def test_private_spec_authorization_and_history_are_immutable(h):
    installed(h)
    row = create(h).json()
    path = f"{PATH}/{row['id']}/user-spec"
    query(h, "UPDATE control.memberships SET role='researcher' WHERE principal_id<>%s", (ALICE,))
    assert h.client.get(path, headers={"Authorization": "Bearer " + h.bob}).status_code == 404
    assert h.client.get(f"{PATH}/{uuid4()}/user-spec", headers=h.headers).status_code == 404
    with pytest.raises(psycopg.Error):
        query(h, "UPDATE control.user_serving_intents SET draft=%s", ("{}",))
    with pytest.raises(psycopg.Error):
        query(h, "DELETE FROM control.user_serving_intents")


@pytest.mark.parametrize("loss", [False, True])
def test_sent_group_stop_never_refunds_from_api_absence(h, loss):
    row, b, _, _ = prepare(h)

    class SyntheticRuntime:
        creates = 0
        deletes = 0

        def create(self, group):
            self.creates += 1
            if loss:
                raise OSError("lost response after hypothetical create")
            return {"lws_uid": str(uuid4())}

        def delete(self, group):
            self.deletes += 1
            return {"api_absent": True}

    runtime = SyntheticRuntime()
    worker = ServingGroupWorker(h.db.uow, runtime, FixtureLaunch())
    assert worker.once()
    group = group_row(h, row)
    assert group["state"] == ("Unknown" if loss else "Submitted")
    assert not worker.once() and runtime.creates == 1
    current = h.client.get(f"{PATH}/{row['id']}", headers=h.headers).json()
    result = stop(h, row, revision=current["revision"])
    assert result.status_code == 200, result.text
    if not loss:
        assert worker.once() and runtime.deletes == 1
        assert group_row(h, row)["state"] == "ApiAbsent"
    assert sorted(r["state"] for r in query(h, "SELECT state FROM control.credit_holds")) == [
        "Released",
        "Unknown",
    ]
    assert not query(h, "SELECT * FROM control.ledger")
    assert all(
        r["reserved_gpu"] == 2
        for r in query(h, "SELECT * FROM control.quota_buckets WHERE reserved_gpu>0")
    )


def test_trial_invocation_and_backend_trust_do_not_apply_to_user_program(h):
    from gpu_platform.application.serving_invocations import ServingInvocationService

    row, _, _, _ = prepare(h)
    group = group_row(h, row)
    with h.db.uow() as u:
        actor = u.identity.for_admission(TENANT, ALICE)
        deployment = u.serving.get(actor, row["id"])
        with pytest.raises(Problem, match="UserServingGatewayNotAccepted"):
            ServingInvocationService.live(u, actor, deployment, group)


def test_cli_real_http_user_serving_journey(h, tmp_path):
    import json
    import socket
    import subprocess
    import sys
    import time

    import httpx

    installed(h)
    configure_credit(h, kind="user-lws")
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    config = tmp_path / "config.json"
    config.write_text(
        json.dumps(
            {
                "profile": "local",
                "database_url": h.dsn,
                "cursor_secret": "user-serving-cli-test-secret-at-least-32-bytes",
            }
        )
    )
    token = tmp_path / "actor.token"
    token.write_text(h.token)
    document = tmp_path / "serving.json"
    document.write_text(json.dumps(draft(h)))
    url = f"http://127.0.0.1:{port}"
    server = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "gpu_platform.entrypoints.main",
            "api",
            "--config",
            str(config),
            "--port",
            str(port),
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    def cli(*args):
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "gpu_platform_cli.main",
                "--url",
                url,
                "--token-file",
                str(token),
                "serving",
                *args,
            ],
            capture_output=True,
            text=True,
            timeout=20,
        )
        assert result.returncode == 0, result.stderr
        return json.loads(result.stdout)

    try:
        with httpx.Client(base_url=url, trust_env=False) as http:
            for _ in range(100):
                try:
                    if http.get("/api/v1/capabilities", headers=h.headers).status_code == 200:
                        break
                except httpx.HTTPError:
                    pass
                time.sleep(0.05)
            else:
                pytest.fail("local API did not start")
        row = cli("create-user-draft", str(document), "--key", "cli-create")
        identity = row["id"]
        assert cli("user-spec", identity)["draft"]["options"]["worker_argv"][-1] == "private-worker"
        assert cli("get", identity)["state"] == "Draft"
        assert cli("preflight", identity)["known_policy_checks_pass"]
        assert (
            cli("reserve-user", identity, "--revision", "1", "--key", "cli-hold")["state"]
            == "Reserved"
        )
        assert (
            cli("stop", identity, "--revision", "2", "--reason", "done", "--key", "cli-stop")[
                "state"
            ]
            == "Stopped"
        )
        assert cli("create-user-draft", str(document), "--key", "cli-create")["state"] == "Stopped"
    finally:
        server.terminate()
        server.wait(timeout=10)


@pytest.mark.parametrize("body", ['{"name":"a","name":"b"}', '{"x":NaN}', '{"x":1e999}', "[]"])
def test_user_serving_rejects_ambiguous_json_without_persistence(h, body):
    result = h.client.post(
        USER_PATH,
        content=body,
        headers={**h.headers, "Content-Type": "application/json", "Idempotency-Key": "invalid"},
    )
    assert result.status_code == 422 and result.json()["error"]["code"] == "InvalidInput"
    assert not query(h, "SELECT * FROM control.serving_deployments")


def test_quota_credit_rejection_and_stale_revision_leave_no_partial_hold(h):
    installed(h)
    configure_credit(h, kind="user-lws", amount="1")
    row = create(h).json()
    assert reserve(h, row, revision=2).status_code == 412
    result = reserve(h, row)
    assert result.status_code == 409 and result.json()["error"]["code"] == "CreditInsufficient"
    assert not query(h, "SELECT * FROM control.workloads")
    assert not query(h, "SELECT * FROM control.credit_holds")
    assert h.client.get(f"{PATH}/{row['id']}", headers=h.headers).json()["state"] == "Draft"


def test_revoked_then_restored_membership_does_not_revive_old_intent(h):
    installed(h)
    configure_credit(h, kind="user-lws")
    row = create(h).json()
    query(h, "UPDATE control.memberships SET revision=revision+1 WHERE principal_id=%s", (ALICE,))
    result = reserve(h, row)
    assert result.status_code == 403 and result.json()["error"]["code"] == "PermissionRevoked"
    assert not query(h, "SELECT * FROM control.workloads")


def test_option_change_conflicts_and_public_response_never_echoes_args(h):
    installed(h)
    row = create(h).json()
    changed = draft(h)
    changed["options"]["worker_argv"] = ["another-engine"]
    assert create(h, changed).status_code == 409
    changed["spec"]["project_id"] = h.other_project
    assert create(h, changed, key="other").status_code == 404
    assert len(query(h, "SELECT * FROM control.serving_deployments")) == 1
    assert h.client.get("/api/v1/capabilities", headers=h.headers).json()["user_serving_intents"]
    assert (
        h.client.get(f"{PATH}/{row['id']}", headers=h.headers).json()["execution_enabled"] is False
    )


def test_successor_cpu_allowance_follows_atomic_lws_reservation_replacement(h, monkeypatch):
    from gpu_platform.application import serving_groups
    from gpu_platform.application.admission import reserve_resources

    source, binding, runtime, _ = prepare(h)
    original = group_row(h, source)
    predecessor = query(
        h, "SELECT * FROM control.reservations WHERE attempt_id=%s", (original["attempt_id"],)
    )[0]
    successor = create(h, key="reviewed-successor").json()
    unrelated = create(h, key="other-successor").json()
    query(h, "UPDATE control.reservations SET state='Unknown' WHERE id=%s", (predecessor["id"],))
    query(
        h,
        "UPDATE control.quota_buckets SET cpu_cap=%s,gpu_cap=greatest(gpu_cap,4),"
        "memory_cap=greatest(memory_cap,%s) WHERE id IN "
        "(SELECT bucket_id FROM control.reservation_buckets WHERE reservation_id=%s)",
        (predecessor["cpu"], predecessor["memory"] * 2, predecessor["id"]),
    )
    with h.db.uow() as u:
        actor = u.identity.for_admission(TENANT, ALICE)
        u.operations.audit(
            actor,
            source["project_id"],
            "user-serving.approve-cpu-reuse:" + source["id"],
            original["id"],
            dict(
                profile="incident-successor-cpu-reuse/v1",
                successor_deployment_id=successor["id"],
                reservation_id=str(predecessor["id"]),
                cpu_millicores=predecessor["cpu"],
            ),
        )
        u.commit()
    assert reserve(h, unrelated, key="other-denied").status_code == 409
    first = reserve(h, successor, key="approved-reservation")
    assert first.status_code == 200, first.text
    # Omitting the successor during replacement used to reject the already approved CPU.
    with monkeypatch.context() as previous:
        previous.setattr(
            serving_groups,
            "reserve_resources",
            lambda u, actor, w, ms, **kwargs: reserve_resources(u, actor, w, ms),
        )
        with pytest.raises(Problem, match="QuotaUnavailable"):
            ServingGroupService(h.db.uow).prepare(
                h.token, successor["id"], 2, binding, "replace-once", user_runtime=runtime
            )
    assert reserve(h, successor, key="approved-reservation").json() == first.json()
    group = ServingGroupService(h.db.uow).prepare(
        h.token, successor["id"], 2, binding, "replace-once", user_runtime=runtime
    )
    assert group["deployment"]["state"] == "ExecutionPending"
    assert (
        query(h, "SELECT state FROM control.reservations WHERE id=%s", (predecessor["id"],))[0][
            "state"
        ]
        == "Unknown"
    )
    with h.db.uow() as u:
        assert not u.policy.cpu_reuse(successor["id"], replacing_attempt_id=original["attempt_id"])


def test_cpu_review_moves_only_after_unissued_successor_released(h):
    source, _, _, _ = prepare(h)
    group = group_row(h, source)
    stopped = create(h, key="released-successor").json()
    next_draft = create(h, key="new-successor").json()
    action = "user-serving.approve-cpu-reuse:" + source["id"]

    def record_and_check(u, receipt):
        actor = u.identity.for_admission(TENANT, ALICE)
        u.operations.audit(actor, source["project_id"], action, group["id"], receipt)
        assert [
            r["detail"] for r in u.serving_incidents.current_cpu_reviews(group["id"], action)
        ] == [receipt]
        u.commit()

    with h.db.uow() as u:
        assert not u.serving_incidents.unused_cpu_successor(stopped["id"])
        record_and_check(u, {"successor_deployment_id": stopped["id"]})
    query(
        h,
        "UPDATE control.quota_buckets SET cpu_cap=cpu_cap*2, gpu_cap=gpu_cap*2, memory_cap=memory_cap*2",
    )
    res = reserve(h, stopped, key="reserve-stopped")
    assert res.status_code == 200, res.text
    with h.db.uow() as u:
        assert not u.serving_incidents.unused_cpu_successor(stopped["id"])
    assert stop(h, stopped, revision=2).status_code == 200
    with h.db.uow() as u:
        assert u.serving_incidents.unused_cpu_successor(stopped["id"])
        assert not u.serving_incidents.unused_cpu_successor(source["id"])
        record_and_check(
            u,
            {
                "successor_deployment_id": next_draft["id"],
                "supersedes_deployment_id": stopped["id"],
            },
        )
