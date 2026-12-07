import copy
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from uuid import uuid4

import psycopg
import pytest
from gpu_platform.adapters.lws_runtime import DIGEST, OWNER, SCOPE, LwsRuntime, manifest
from gpu_platform.adapters.postgres.bootstrap import ALICE, TENANT
from gpu_platform.adapters.postgres.credit_management import CreditManagement
from gpu_platform.adapters.postgres.repositories import Operations
from gpu_platform.application.serving_groups import ServingGroupService, ServingGroupWorker
from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving_execution import group_name
from test_quota_accounting import query
from test_serving_deployments import PATH, configure_serving, create, stop
from test_serving_plans import snapshot
from test_serving_reservations import reserve


class FixtureLaunch:
    """Synthetic transport authorization only; not engine compatibility or physical fencing."""

    def check(self, group):
        pass


def bound(h):
    return {
        "tenant_id": str(TENANT),
        "project_id": h.project,
        "pool_id": "33333333-3333-4333-8333-333333333333",
        "cluster_uid": str(uuid4()),
        "namespace": "gp-serving-fixture",
        "namespace_uid": str(uuid4()),
        "queue": "fixture",
        "queue_uid": str(uuid4()),
        "scope_id": str(uuid4()),
        "ranks": [
            {"node_name": "rank-" + str(i), "node_uid": str(uuid4()), "architecture": a}
            for i, a in enumerate(("amd64", "arm64"))
        ],
    }


def prepared_group(h):
    configure_serving(h)
    row = reserve(h, create(h).json())
    value = bound(h)
    result = ServingGroupService(h.db.uow).prepare(h.token, row["id"], 2, value, "prepare")
    return row, value, result


def group_row(h, row):
    return query(
        h,
        "SELECT g.*,w.submitter_id FROM control.serving_groups g JOIN control.workloads w ON w.id=g.workload_id WHERE deployment_id=%s",
        (row["id"],),
    )[0]


class Cluster:
    def __init__(self, b):
        self.binding = b
        self.objects = {}
        self.calls = []
        self.lose_create = False
        self.pending_delete = False
        self.named_lws_not_found = True
        self.objects["/api/v1/namespaces/kube-system"] = {"metadata": {"uid": b["cluster_uid"]}}
        self.objects["/api/v1/namespaces/" + b["namespace"]] = {
            "metadata": {"uid": b["namespace_uid"], "annotations": {SCOPE: b["scope_id"]}}
        }
        self.objects["/apis/scheduling.volcano.sh/v1beta1/queues/" + b["queue"]] = {
            "metadata": {"uid": b["queue_uid"]}
        }
        for r in b["ranks"]:
            self.objects["/api/v1/nodes/" + r["node_name"]] = {
                "metadata": {
                    "uid": r["node_uid"],
                    "labels": {"kubernetes.io/arch": r["architecture"]},
                },
                "status": {
                    "conditions": [
                        {"type": "Ready", "status": "True"},
                        *[
                            {"type": c, "status": "False"}
                            for c in ("DiskPressure", "MemoryPressure", "PIDPressure")
                        ],
                    ]
                },
            }

    def request(self, method, path, body=None):
        self.calls.append((method, path, copy.deepcopy(body)))
        if method == "GET":
            if path in self.objects:
                return 200, copy.deepcopy(self.objects[path])
            collection, _, name = path.rpartition("/")
            if self.named_lws_not_found and collection.endswith("/leaderworkersets"):
                return 404, {
                    "apiVersion": "v1",
                    "kind": "Status",
                    "status": "Failure",
                    "reason": "NotFound",
                    "code": 404,
                    "details": {
                        "group": "leaderworkerset.x-k8s.io",
                        "kind": "leaderworkersets",
                        "name": name,
                    },
                }
            return 404, {}
        if method == "POST":
            value = copy.deepcopy(body)
            value["metadata"]["uid"] = str(uuid4())
            value["metadata"]["generation"] = 1
            self.objects[path + "/" + value["metadata"]["name"]] = value
            if self.lose_create:
                raise OSError("simulated response loss")
            return 201, value
        assert method == "DELETE"
        value = self.objects.get(path)
        if value and value["metadata"]["uid"] != body["preconditions"]["uid"]:
            return 409, {}
        if not self.pending_delete:
            self.objects.pop(path, None)
        return 202, {}


def worker(h, b):
    api = Cluster(b)
    return ServingGroupWorker(h.db.uow, LwsRuntime(api), FixtureLaunch()), api


def test_atomic_transfer_preserves_history_and_pending_stop_releases_once(h):
    row, b, result = prepared_group(h)
    assert result["deployment"]["state"] == "ExecutionPending"
    group = group_row(h, row)
    assert group["state"] == "Pending" and group["lws_uid"] is None
    assert ServingGroupService(h.db.uow).prepare(h.token, row["id"], 2, b, "prepare") == result
    workloads = query(
        h, "SELECT coordinator,execution_mode FROM control.workloads ORDER BY created_at"
    )
    assert [w["coordinator"] for w in workloads] == ["serving-reservation", "serving-lws"]
    assert workloads[1]["execution_mode"] == "kubernetes-serving-experimental"
    assert [
        r["state"] for r in query(h, "SELECT state FROM control.reservations ORDER BY created_at")
    ] == ["Released", "Held"]
    assert sorted(r["state"] for r in query(h, "SELECT state FROM control.credit_holds")) == [
        "Held",
        "Released",
    ]
    assert query(h, "SELECT count(*) AS n FROM control.outbox")[0]["n"] == 0
    assert query(h, "SELECT count(*) AS n FROM control.ledger")[0]["n"] == 0
    assert all(
        r["reserved_gpu"] == 2
        for r in query(h, "SELECT reserved_gpu FROM control.quota_buckets WHERE reserved_gpu>0")
    )
    stopped = stop(h, row, revision=3)
    assert stopped.status_code == 200 and stopped.json()["state"] == "Stopped", stopped.text
    assert group_row(h, row)["state"] == "Stopped"
    assert all(r["state"] == "Released" for r in query(h, "SELECT state FROM control.credit_holds"))
    assert query(h, "SELECT state FROM control.serving_commands")[0]["state"] == "Cancelled"


@pytest.mark.parametrize("fault", ["audit", "budget", "unknown", "expired", "binding", "revoked"])
def test_promotion_failure_rolls_back_old_release_and_new_reservation(h, monkeypatch, fault):
    configure_serving(h)
    row = reserve(h, create(h).json())
    b = bound(h)
    if fault == "audit":

        def fail(*args, **kwargs):
            raise RuntimeError("audit unavailable")

        monkeypatch.setattr(Operations, "audit", fail)
    elif fault == "budget":
        query(
            h, "UPDATE control.credit_budget_policies SET limit_microcredits=1,revision=revision+1"
        )
        query(h, "UPDATE control.credit_budget_periods SET limit_microcredits=1")
    elif fault == "unknown":
        query(h, "UPDATE control.credit_holds SET state='Unknown'")
    elif fault == "expired":
        expires = query(h, "SELECT expires_at FROM control.serving_reservations")[0]["expires_at"]
        monkeypatch.setattr(CreditManagement, "now", lambda _: expires + timedelta(seconds=1))
    elif fault == "binding":
        b["namespace"] = "kube-system"
    else:
        query(h, "UPDATE control.memberships SET active=false WHERE principal_id=%s", (ALICE,))
    before = snapshot(h)
    with pytest.raises((Problem, RuntimeError)):
        ServingGroupService(h.db.uow).prepare(h.token, row["id"], 2, b, "prepare")
    assert snapshot(h) == before
    assert query(h, "SELECT state FROM control.serving_deployments")[0]["state"] == "Reserved"
    assert query(h, "SELECT state FROM control.reservations")[0]["state"] == "Held"


def test_default_launch_gate_prevents_io_and_issuance(h):
    row, b, _ = prepared_group(h)
    api = Cluster(b)
    with pytest.raises(Problem, match="ServingRuntimeNotAccepted"):
        ServingGroupWorker(h.db.uow, LwsRuntime(api)).once()
    assert api.calls == []
    assert group_row(h, row)["state"] == "Pending"
    assert query(h, "SELECT state FROM control.serving_commands")[0]["state"] == "Ready"
    assert not h.worker.cycle()  # Ordinary worker never dispatches the new command.


def test_dispatch_and_uid_delete_never_manufacture_release_or_cost(h):
    row, b, _ = prepared_group(h)
    w, api = worker(h, b)
    assert w.once()
    group = group_row(h, row)
    assert group["state"] == "Submitted" and group["lws_uid"] is not None
    assert sum(m == "POST" for m, _, _ in api.calls) == 1
    assert not w.once()
    assert stop(h, row, revision=4).json()["state"] == "Stopping"
    assert w.once()
    assert group_row(h, row)["state"] == "ApiAbsent"
    assert (
        h.client.get(f"{PATH}/{row['id']}", headers=h.headers).json()["state"] == "ExecutionUnknown"
    )
    assert (
        query(h, "SELECT state FROM control.credit_holds WHERE state<>'Released'")[0]["state"]
        == "Unknown"
    )
    assert query(h, "SELECT count(*) AS n FROM control.ledger")[0]["n"] == 0
    assert all(
        r["reserved_gpu"] == 2
        for r in query(h, "SELECT reserved_gpu FROM control.quota_buckets WHERE reserved_gpu>0")
    )
    delete = next(body for method, _, body in api.calls if method == "DELETE")
    assert (
        delete["preconditions"]["uid"] == str(group["lws_uid"])
        and delete["propagationPolicy"] == "Foreground"
    )


def test_response_loss_cannot_repeat_create_or_delete_unknown_uid(h):
    row, b, _ = prepared_group(h)
    w, api = worker(h, b)
    api.lose_create = True
    assert w.once()
    assert not w.once()
    assert group_row(h, row)["state"] == "Unknown" and group_row(h, row)["lws_uid"] is None
    assert stop(h, row, revision=4).json()["state"] == "ExecutionUnknown"
    assert not w.once()
    assert sum(m == "POST" for m, _, _ in api.calls) == 1
    assert not any(m == "DELETE" for m, _, _ in api.calls)


def test_late_create_receipt_after_stop_is_bound_only_for_cleanup(h):
    row, b, _ = prepared_group(h)
    w, api = worker(h, b)
    original = w.runtime.create

    def during(group):
        result = original(group)
        assert stop(h, row, revision=3).json()["state"] == "ExecutionUnknown"
        return result

    w.runtime.create = during
    assert w.once()
    assert group_row(h, row)["lws_uid"] is not None
    assert group_row(h, row)["state"] == "Stopping"
    assert w.once()
    assert group_row(h, row)["state"] == "ApiAbsent"
    assert sum(m == "POST" for m, _, _ in api.calls) == 1


def test_crash_after_create_and_late_ack_after_lease_expiry(h, monkeypatch):
    row, b, _ = prepared_group(h)
    w, api = worker(h, b)

    class Crash(BaseException):
        pass

    original = w.runtime.create
    receipts = []

    def crash(group):
        receipts.append(original(group))
        raise Crash()

    w.runtime.create = crash
    with pytest.raises(Crash):
        w.once()
    command = query(h, "SELECT * FROM control.serving_commands")[0]
    assert command["state"] == "Issued"
    monkeypatch.setattr(
        CreditManagement, "now", lambda _: command["lease_until"] + timedelta(seconds=1)
    )
    assert w.reconcile() == 1
    assert not w.once()
    with h.db.uow() as u:
        candidate = u.serving_groups.candidates()[0]
    w.accept(candidate, command, receipts[0])
    assert group_row(h, row)["lws_uid"] is not None
    assert sum(m == "POST" for m, _, _ in api.calls) == 1
    w.accept(candidate, command, receipts[0])  # duplicate acknowledgment is inert


def test_concurrent_workers_issue_one_create(h):
    row, b, _ = prepared_group(h)
    w, api = worker(h, b)
    with ThreadPoolExecutor(max_workers=4) as pool:
        result = list(pool.map(lambda _: w.once(), range(4)))
    assert result.count(True) == 1
    assert sum(m == "POST" for m, _, _ in api.calls) == 1
    assert group_row(h, row)["state"] == "Submitted"


@pytest.mark.parametrize("fault", ["uid", "scope", "owner"])
def test_cleanup_never_deletes_replacement_or_foreign_scope(h, fault):
    row, b, _ = prepared_group(h)
    w, api = worker(h, b)
    w.once()
    g = group_row(h, row)
    target = LwsRuntime.path(g) + "/" + group_name(g["id"])
    if fault == "uid":
        api.objects[target]["metadata"]["uid"] = str(uuid4())
    elif fault == "owner":
        api.objects[target]["metadata"]["annotations"][OWNER] = str(uuid4())
    else:
        api.objects["/api/v1/namespaces/" + b["namespace"]]["metadata"]["uid"] = str(uuid4())
    assert stop(h, row, revision=4).status_code == 200
    assert w.once()
    assert not any(m == "DELETE" for m, _, _ in api.calls)
    assert group_row(h, row)["state"] == "Unknown"


@pytest.mark.parametrize("fault", ["before-delete", "after-delete", "namespace-replaced"])
def test_delete_requires_named_absence_in_original_namespace(h, monkeypatch, fault):
    row, b, _ = prepared_group(h)
    w, api = worker(h, b)
    assert w.once()
    group = group_row(h, row)
    target = LwsRuntime.path(group) + "/" + group_name(group["id"])
    api.named_lws_not_found = fault == "namespace-replaced"
    if fault == "before-delete":
        api.objects.pop(target)
    if fault == "namespace-replaced":
        request = api.request

        def replace_namespace_after_delete(method, path, body=None):
            result = request(method, path, body)
            if method == "DELETE":
                namespace = api.objects["/api/v1/namespaces/" + b["namespace"]]
                namespace["metadata"]["uid"] = str(uuid4())
            return result

        monkeypatch.setattr(api, "request", replace_namespace_after_delete)
    assert stop(h, row, revision=4).status_code == 200
    assert w.once()
    assert sum(method == "DELETE" for method, _, _ in api.calls) == int(fault != "before-delete")
    assert group_row(h, row)["state"] == "Unknown"
    assert any(r["state"] == "Unknown" for r in query(h, "SELECT state FROM control.credit_holds"))
    assert not query(h, "SELECT * FROM control.ledger")


@pytest.mark.parametrize("fault", ["expired", "revoked"])
def test_unissued_groups_are_reconciled_by_standard_worker(h, monkeypatch, fault):
    row, b, _ = prepared_group(h)
    g = group_row(h, row)
    if fault == "expired":
        monkeypatch.setattr(
            CreditManagement, "now", lambda _: g["start_before"] + timedelta(seconds=1)
        )
    else:
        query(h, "UPDATE control.memberships SET active=false WHERE principal_id=%s", (ALICE,))
    assert h.worker.cycle()
    assert group_row(h, row)["state"] == "Stopped"
    assert all(r["state"] == "Released" for r in query(h, "SELECT state FROM control.credit_holds"))


def test_group_read_and_event_pages_hide_compiler_and_enforce_scope(h):
    row, b, _ = prepared_group(h)
    response = h.client.get(f"{PATH}/{row['id']}/group", headers=h.headers)
    assert response.status_code == 200 and "compiled_manifest" not in response.json()
    assert response.json()["endpoint_ready"] is False
    assert (
        h.client.get(
            f"{PATH}/{row['id']}/group", headers={"Authorization": "Bearer " + h.bob}
        ).status_code
        == 404
    )
    events = h.client.get(
        f"{PATH}/{row['id']}/group/events", params={"limit": 1}, headers=h.headers
    )
    assert events.status_code == 200 and events.json()["items"][0]["kind"] == "Prepared"
    assert (
        h.client.get(
            f"{PATH}/{row['id']}/group/events", params={"limit": 201}, headers=h.headers
        ).status_code
        == 422
    )
    assert h.client.post(f"{PATH}/{row['id']}:activate", headers=h.headers).status_code in {
        404,
        405,
    }


def test_persisted_manifest_survives_compiler_changes_and_cannot_mutate(h, monkeypatch):
    row, b, _ = prepared_group(h)
    g = group_row(h, row)
    original = manifest(g)
    import gpu_platform.adapters.lws_runtime as runtime

    monkeypatch.setattr(
        runtime,
        "compile_group",
        lambda *a, **k: (_ for _ in ()).throw(AssertionError("must use persisted manifest")),
    )
    assert manifest(g) == original
    with psycopg.connect(h.dsn) as c:
        with pytest.raises(psycopg.errors.RaiseException):
            c.execute("UPDATE control.serving_groups SET compiled_manifest='{}'")
    with psycopg.connect(h.dsn) as c:
        with pytest.raises(psycopg.errors.RaiseException):
            c.execute(
                "UPDATE control.workloads SET coordinator='batch',execution_mode='fake' WHERE coordinator='serving-lws'"
            )


def test_fixed_manifest_contains_deadline_and_two_distinct_architectures(h):
    row, b, _ = prepared_group(h)
    g = group_row(h, row)
    body = manifest(g)
    assert body["metadata"]["annotations"][OWNER] == str(g["id"])
    assert len(body["metadata"]["annotations"][DIGEST]) == 64
    for key, arch in [("leaderTemplate", "amd64"), ("workerTemplate", "arm64")]:
        spec = body["spec"]["leaderWorkerTemplate"][key]["spec"]
        c = spec["containers"][0]
        assert spec["nodeSelector"]["kubernetes.io/arch"] == arch
        assert not spec["automountServiceAccountToken"]
        assert (
            c["command"][:3] == ["python3", "-u", "-c"]
            and float(c["args"][0]) == g["deadline"].timestamp()
        )
        assert c["resources"]["limits"]["nvidia.com/gpu"] == "1"
    assert g["deadline"] - g["start_before"] == timedelta(seconds=300)


@pytest.mark.parametrize(
    ("eventual_absence", "repeated_stop"), [(True, False), (False, False), (False, True)]
)
def test_delete_retry_is_uid_bound_epoch_fenced_and_limited(
    h, monkeypatch, eventual_absence, repeated_stop
):
    worker_clock = 1.0
    monkeypatch.setattr("gpu_platform.application.serving_groups.monotonic", lambda: worker_clock)
    row, b, _ = prepared_group(h)
    w, api = worker(h, b)
    assert w.once()
    assert stop(h, row, revision=4).status_code == 200
    api.pending_delete = True
    assert w.once()
    first = query(h, "SELECT * FROM control.serving_commands WHERE action='Delete'")[0]
    for _attempt in range(4):
        command = query(h, "SELECT * FROM control.serving_commands WHERE action='Delete'")[0]
        later = command["lease_until"] + timedelta(seconds=1)
        monkeypatch.setattr(CreditManagement, "now", lambda _, at=later: at)
        assert w.reconcile() == 1
        # An earlier attempt cannot acknowledge a new deletion lease.
        w.accept(group_row(h, row), first, {"api_absent": True})
        assert group_row(h, row)["state"] == "Unknown"
        if eventual_absence:
            api.pending_delete = False
        assert w.once()
        if eventual_absence:
            break
    if eventual_absence:
        assert group_row(h, row)["state"] == "ApiAbsent"
    else:
        command = query(h, "SELECT * FROM control.serving_commands WHERE action='Delete'")[0]
        later = command["lease_until"] + timedelta(seconds=1)
        monkeypatch.setattr(CreditManagement, "now", lambda _: later)
        worker_clock += 31
        assert w.reconcile() == 0 and not w.once()
        assert sum(m == "DELETE" for m, _, _ in api.calls) == 5
        assert group_row(h, row)["state"] == "Unknown"
        if repeated_stop:
            revision = h.client.get(f"{PATH}/{row['id']}", headers=h.headers).json()["revision"]
            assert stop(h, row, key="repeat-stop", revision=revision).status_code == 200
            assert group_row(h, row)["state"] == "Stopping"
        # Kubernetes finishes foreground garbage collection after the DELETE
        # retry budget. An unavailable resource API cannot establish absence.
        path = next(path for method, path, _ in api.calls if method == "DELETE")
        api.objects.pop(path)
        api.named_lws_not_found = False
        calls = len(api.calls)
        assert w.reconcile() == 0 and len(api.calls) == calls
        worker_clock += 31
        assert w.reconcile() == 0
        assert group_row(h, row)["state"] == ("Stopping" if repeated_stop else "Unknown")

        api.named_lws_not_found = True
        calls = len(api.calls)
        worker_clock += 31
        assert w.reconcile() == 1
        assert group_row(h, row)["state"] == "ApiAbsent"
        assert api.calls[calls:] == [
            ("GET", "/api/v1/namespaces/kube-system", None),
            ("GET", "/api/v1/namespaces/" + b["namespace"], None),
            ("GET", path, None),
            ("GET", "/api/v1/namespaces/kube-system", None),
            ("GET", "/api/v1/namespaces/" + b["namespace"], None),
        ]
    assert sum(m == "POST" for m, _, _ in api.calls) == 1
    assert query(h, "SELECT count(*) AS n FROM control.ledger")[0]["n"] == 0
    assert (
        query(h, "SELECT state FROM control.credit_holds WHERE state<>'Released'")[0]["state"]
        == "Unknown"
    )


def test_uid_graph_startup_partial_snapshots_and_replacement_withdrawal(h):
    row, b, _ = prepared_group(h)
    w, api = worker(h, b)
    assert w.once()
    g = group_row(h, row)
    lws = api.objects[w.runtime.path(g) + "/" + group_name(g["id"])]
    lws["status"] = {"observedGeneration": 1, "readyReplicas": 1}

    def owner(obj):
        return {
            "apiVersion": obj["apiVersion"],
            "kind": obj["kind"],
            "name": obj["metadata"]["name"],
            "uid": obj["metadata"]["uid"],
            "controller": True,
        }

    sts = {
        "apiVersion": "apps/v1",
        "kind": "StatefulSet",
        "metadata": {
            "name": "rank-set",
            "uid": str(uuid4()),
            "namespace": b["namespace"],
            "ownerReferences": [owner(lws)],
        },
    }
    prefix = "leaderworkerset.sigs.k8s.io/"
    pods = [
        {
            "metadata": {
                "name": f"rank-{i}",
                "uid": str(uuid4()),
                "namespace": b["namespace"],
                "ownerReferences": [owner(sts)],
                "labels": {
                    prefix + "name": group_name(g["id"]),
                    prefix + "group-index": "0",
                    prefix + "worker-index": str(i),
                    prefix + "template-revision-hash": "revision",
                },
            },
            "spec": {"nodeName": r["node_name"]},
            "status": {"phase": "Running", "conditions": [{"type": "Ready", "status": "True"}]},
        }
        for i, r in enumerate(b["ranks"])
    ]
    api.objects["/apis/apps/v1/namespaces/" + b["namespace"] + "/statefulsets"] = {"items": [sts]}
    path = "/api/v1/namespaces/" + b["namespace"] + "/pods"
    for items, expected in [(pods[:1], "Pending"), (pods, "GroupReady"), ([], "Pending")]:
        api.objects[path] = {"items": items}
        observed = w.observe(g)
        assert observed["state"] == expected and observed["endpoint_ready"] is False
        assert group_row(h, row)["state"] == "Submitted"
    pods[1]["metadata"]["uid"] = str(uuid4())
    api.objects[path] = {"items": pods}
    w.observe(g)
    assert group_row(h, row)["state"] == "Stopping"
    assert (
        query(h, "SELECT action FROM control.serving_commands WHERE state='Ready'")[0]["action"]
        == "Delete"
    )
    assert query(h, "SELECT count(*) AS n FROM control.ledger")[0]["n"] == 0


def test_bad_receipt_and_cross_group_command_cannot_bind_identity(h):
    row, b, _ = prepared_group(h)
    w, api = worker(h, b)
    w.runtime.create = lambda group: {"lws_uid": str(uuid4()), "private": "must-not-persist"}
    with pytest.raises(Problem, match="ServingReceiptInvalid"):
        w.once()
    command = query(h, "SELECT * FROM control.serving_commands")[0]
    assert command["state"] == "Issued"
    assert group_row(h, row)["lws_uid"] is None
    candidate = group_row(h, row)
    command["group_id"] = uuid4()
    with pytest.raises(Problem, match="ServingCommandMismatch"):
        w.accept(candidate, command, {"lws_uid": str(uuid4())})
    assert "must-not-persist" not in str(query(h, "SELECT * FROM control.serving_group_events"))


def test_reconcile_pages_past_pending_groups(h, monkeypatch):
    from gpu_platform.adapters.postgres.serving_groups import ServingGroups

    row, b, _ = prepared_group(h)
    w, _ = worker(h, b)
    query(h, "UPDATE control.quota_buckets SET gpu_cap=4,cpu_cap=64000,memory_cap=68719476736")
    following = reserve(h, create(h, key="following-draft").json(), key="following-reserve")
    ServingGroupService(h.db.uow).prepare(h.token, following["id"], 2, b, "following-prepare")
    assert w.once()  # Both reservations predate Unknown; the oldest consumes the first page.
    later = group_row(h, following)["start_before"] + timedelta(seconds=1)
    monkeypatch.setattr(CreditManagement, "now", lambda _: later)
    original = ServingGroups.candidates
    cursors = []

    def page(self, limit=50, after=None):
        cursors.append(after)
        return original(self, limit=1, after=after)

    monkeypatch.setattr(ServingGroups, "candidates", page)
    assert w.reconcile() == 1
    assert group_row(h, row)["state"] == "Submitted"
    assert group_row(h, following)["state"] == "Stopped"
    assert len(cursors) == 3 and cursors[0] is None and cursors[1][1] == group_row(h, row)["id"]


def test_client_cli_group_read_and_events_share_public_api(h):
    import json

    import typer
    from gpu_platform_cli.serving import register_serving_cli
    from gpu_platform_client.client import Client
    from typer.testing import CliRunner

    row, _, _ = prepared_group(h)
    app = typer.Typer()
    register_serving_cli(
        app,
        lambda _: Client("http://testserver", h.token, transport=h.client._transport),
        lambda value: typer.echo(json.dumps(value)),
    )
    runner = CliRunner()
    group = runner.invoke(app, ["serving", "group", row["id"]])
    assert group.exit_code == 0, group.output
    assert json.loads(group.output)["state"] == "Pending"
    events = runner.invoke(app, ["serving", "group-events", row["id"], "--limit", "1"])
    assert events.exit_code == 0, events.output
    assert json.loads(events.output)["items"][0]["kind"] == "Prepared"
    assert stop(h, row, revision=3).status_code == 200
    result = runner.invoke(app, ["serving", "group-events", row["id"], "--limit", "1"])
    page = json.loads(result.output)
    cursor = page["next_after_position"]
    assert cursor is not None
    result = runner.invoke(
        app, ["serving", "group-events", row["id"], "--after-position", str(cursor)]
    )
    assert json.loads(result.output)["items"][0]["kind"] == "StopRequested"


def test_populated_v029_reservation_survives_migration_then_promotes(postgres, monkeypatch):
    import hashlib
    from importlib.resources import files
    from types import SimpleNamespace

    from fastapi.testclient import TestClient
    from gpu_platform.adapters.postgres.bootstrap import PROJECT, seed
    from gpu_platform.adapters.postgres.credit_execution import CreditExecution
    from gpu_platform.adapters.postgres.database import Database, migrate
    from gpu_platform.application.service import Service
    from gpu_platform.transport.api import create_app
    from legacy_reservation_fixture import legacy_binding, legacy_uncertain
    from psycopg import sql

    name = "serving_upgrade_" + uuid4().hex[:16]
    with psycopg.connect(postgres, autocommit=True) as c:
        c.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    dsn = postgres.replace("dbname=postgres", "dbname=" + name)
    try:
        with psycopg.connect(dsn) as c:
            c.execute(
                "CREATE TABLE public.schema_migrations(name text PRIMARY KEY,checksum text NOT NULL)"
            )
            for p in sorted(
                files("gpu_platform.adapters.postgres").joinpath("migrations").iterdir(),
                key=lambda p: p.name,
            ):
                if p.name.endswith(".sql") and int(p.name[:3]) <= 29:
                    body = p.read_text()
                    c.execute(body)
                    c.execute(
                        "INSERT INTO public.schema_migrations VALUES (%s,%s)",
                        (p.name, hashlib.sha256(body.encode()).hexdigest()),
                    )
        tokens = {"alice": "fixture-alice", "bob": "fixture-bob", "operator": "fixture-operator"}
        seed(dsn, tokens, "local")
        db = Database(dsn)
        try:
            app = create_app(Service(db.uow), db.run, "fixture-cursor-secret-over-32-characters")
            with TestClient(app) as client:
                legacy = SimpleNamespace(
                    dsn=dsn,
                    db=db,
                    client=client,
                    token=tokens["alice"],
                    operator=tokens["operator"],
                    project=str(PROJECT),
                    headers={"Authorization": "Bearer " + tokens["alice"]},
                )
                with monkeypatch.context() as setup_patch:
                    setup_patch.setattr(CreditManagement, "set_binding", legacy_binding)
                    configure_serving(legacy)
                    setup_patch.setattr(CreditExecution, "uncertain", legacy_uncertain)
                    setup_patch.setattr(
                        "gpu_platform.adapters.postgres.policy.EFFECTIVE_QUOTA_BUCKETS",
                        "SELECT q.* FROM control.quota_buckets q",
                    )
                    row = reserve(legacy, create(legacy).json())
                tables = [
                    "serving_deployments",
                    "serving_reservations",
                    "workloads",
                    "attempts",
                    "reservations",
                    "credit_holds",
                    "billing_accounts",
                    "credit_postings",
                    "ledger",
                ]
                before = {t: query(legacy, f"SELECT * FROM control.{t}") for t in tables}
                migrate(dsn)
                migrate(dsn)
                after = {t: query(legacy, f"SELECT * FROM control.{t}") for t in tables}
                for posting in after["credit_postings"]:
                    assert posting.pop("incident_position") is None
                assert after == before
                assert (
                    query(legacy, "SELECT count(*) AS n FROM control.serving_groups")[0]["n"] == 0
                )
                result = ServingGroupService(db.uow).prepare(
                    legacy.token, row["id"], 2, bound(legacy), "after-upgrade"
                )
                assert result["deployment"]["state"] == "ExecutionPending"
                assert stop(legacy, row, revision=3).status_code == 200
        finally:
            db.close()
    finally:
        with psycopg.connect(postgres, autocommit=True) as c:
            c.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))
