"""API-to-journal CPU journeys with an injected Kubernetes API, not live evidence."""

import copy
import time
from uuid import uuid4

import pytest
from gpu_platform.adapters.agent_runtime import RoutedRuntime
from gpu_platform.application.worker import Worker
from gpu_platform_agent.cpu_journal import CpuJournal
from gpu_platform_agent.journal import initialize
from gpu_platform_agent.kubernetes_http import KubernetesError
from gpu_platform_agent.main import cycle
from gpu_platform_agent.user_cpu_jobs import UserCpuConfig, UserCpuJobs
from test_agent_transport import ready
from test_cpu_jobs import Api, enroll
from test_user_submissions import PATH, POOL, cancel, configure_credit, create, installed, spec, sql


def cpu_spec(h):
    body = spec(h)
    body.update(
        storage_refs=[],
        max_allocated_seconds=20,
        working_directory="/tmp",
        argv=["python3", "-c", "import os; print(os.environ['PUBLIC'])"],
    )
    body["resources"].update(cpu_millicores_per_node=250, memory_bytes_per_node=268435456)
    return body


def start(h, row, key="start"):
    return h.client.post(
        f"{PATH}/{row['id']}:start",
        headers={**h.headers, "If-Match": f'"{row["revision"]}"', "Idempotency-Key": key},
    )


class UserApi(Api):
    def __init__(self, config, now):
        super().__init__(config, now)
        self.net = None
        self.activation_lost = False
        self.suspended_pods = []

    def request(self, method, path, body=None, *, patch=False):
        cfg = self.cfg
        if "networkpolicies" in path:
            self.calls.append((method, path, copy.deepcopy(body)))
            if method == "GET":
                if "?" in path:
                    return {"items": [copy.deepcopy(self.net)] if self.net else []}
                if self.net is None:
                    raise KubernetesError(404)
                return copy.deepcopy(self.net)
            if method == "POST":
                self.net = copy.deepcopy(body)
                self.net["metadata"].update(uid=str(uuid4()), resourceVersion="1")
                return copy.deepcopy(self.net)
            if method == "DELETE":
                assert body["preconditions"]["uid"] == self.net["metadata"]["uid"]
                self.net = None
                return {}
        if "/serviceaccounts/" in path:
            return {
                "metadata": {**cfg["service_account"], "namespace": cfg["namespace"]},
                "automountServiceAccountToken": False,
            }
        if "/jobs?" in path:
            return {"items": [copy.deepcopy(self.job)] if self.job else []}
        if method == "PATCH" and any(op.get("path") == "/spec/suspend" for op in body):
            self.calls.append((method, path, copy.deepcopy(body)))
            assert body[0]["value"] == self.job["metadata"]["uid"]
            assert body[1]["value"] == self.job["metadata"]["resourceVersion"]
            self.job["spec"]["suspend"] = False
            self.job["spec"]["activeDeadlineSeconds"] = body[3]["value"]
            self.job["status"] = {"active": 1}
            self.pods = self.suspended_pods
            if self.activation_lost:
                self.activation_lost = False
                raise TimeoutError("activation response lost")
            return copy.deepcopy(self.job)
        lost = method == "POST" and path.endswith("/jobs") and self.create_lost
        if lost:
            self.create_lost = False
        result = super().request(method, path, body, patch=patch)
        if path.endswith("/selfsubjectreviews"):
            result["status"]["userInfo"]["uid"] = cfg["agent_service_account_uid"]
        if "/nodes/" in path:
            result["metadata"].update(
                name=cfg["node_name"],
                labels={"kubernetes.io/arch": cfg["architecture"], "kubernetes.io/os": "linux"},
            )
            result["status"]["conditions"] += [
                {"type": k, "status": "False"}
                for k in ("DiskPressure", "MemoryPressure", "PIDPressure")
            ]
        if path.endswith("/kube-system"):
            result["metadata"]["name"] = "kube-system"
        if path.endswith("/" + cfg["namespace"]):
            result["metadata"].update(
                name=cfg["namespace"],
                annotations={"gpu-platform.dev/workload-scope": cfg["scope_id"]},
            )
            result["status"] = {"phase": "Active"}
        if method == "POST" and path.endswith("/jobs"):
            self.pods[0]["status"]["containerStatuses"][0]["name"] = "workload"
            self.suspended_pods, self.pods = self.pods, []
            self.job["status"] = {}
            result = copy.deepcopy(self.job)
        if lost:
            raise TimeoutError("suspended creation response lost")
        return result


@pytest.fixture
def user_cpu(h, tmp_path):
    directory = tmp_path / "user-agent"
    identity = initialize(directory, UserCpuJobs.runtime)
    cfg = UserCpuConfig(
        {
            "server": "https://cluster.invalid",
            "ca_file": "/unused",
            "ca_sha256": "a" * 64,
            "token_file": "/unused",
            "cluster_uid": str(uuid4()),
            "namespace_uid": str(uuid4()),
            "namespace": "gpu-platform-dev-p-user",
            "node_name": "node1",
            "node_uid": str(uuid4()),
            "project_id": h.project,
            "pool_id": POOL,
            "scope_id": str(uuid4()),
            "architecture": "amd64",
            "service_account": {"name": "workload", "uid": str(uuid4())},
            "agent_service_account_uid": str(uuid4()),
            "network": {
                "profile": "project-private",
                "contract": "attempt-peers-dns-v1",
                "dns_addresses": ["10.43.0.10"],
            },
        }
    )
    now = [time.time_ns() // 1000000]
    api = UserApi(cfg, now[0])
    backend = UserCpuJobs(api, cfg)
    bundle = directory, identity, cfg, now, api, backend
    http = enroll(h, bundle)
    installed(h)
    configure_credit(h)
    return bundle, http


def status(h, row):
    r = h.client.get(f"{PATH}/{row['id']}", headers=h.headers)
    assert r.status_code == 200, r.text
    return r.json()


def drive_user(h, worker, journal, http, row, phase):
    for _ in range(12):
        ready(h)
        worker.cycle()
        cycle(journal, http)
        value = status(h, row)
        if value["execution"]["phase"] == phase:
            return value
    raise AssertionError((value, list(journal.c.execute("SELECT * FROM meta"))))


@pytest.mark.parametrize("ending", ["success", "failed", "cancel", "timeout"])
def test_user_cpu_vertical_journey(h, user_cpu, ending):
    bundle, http = user_cpu
    directory, _, _, now, api, backend = bundle
    row = create(h, cpu_spec(h)).json()
    result = start(h, row)
    assert result.status_code == 200, result.text
    assert result.json()["execution_enabled"] and result.json()["reservation_active"]
    assert start(h, row).json() == result.json()
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    with CpuJournal(directory, backend, clock=lambda: now[0], inventory=True) as journal:
        active = drive_user(h, worker, journal, http, row, "Running")
        assert not journal.scope_status()["issues"]
        diagnostics = h.client.get(
            f"/api/v1/workloads/{active['execution']['workload_id']}/diagnostics", headers=h.headers
        )
        assert diagnostics.status_code == 200, diagnostics.text
        assert diagnostics.json()["execution_mode"] == UserCpuJobs.runtime
        assert diagnostics.json()["eta"]["state"] == "unknown"
        assert "private-value" not in diagnostics.text
        assert {"name": "NVIDIA_VISIBLE_DEVICES", "value": "void"} in api.pods[0]["spec"][
            "containers"
        ][0]["env"]
        assert (
            api.job["spec"]["template"]["spec"]["containers"][0]["args"] == cpu_spec(h)["argv"][1:]
        )
        if ending == "cancel":
            response = cancel(h, active, revision=active["revision"])
            assert response.status_code == 200, response.text
        elif ending == "timeout":
            now[0] += 21000
            cycle(journal, http)
            worker.cycle()
        api.finish(ending == "success")
        now[0] += 2000
        final = drive_user(h, worker, journal, http, row, "Finished")
        assert final["execution"]["release_state"] == "ReleaseVerified"
        assert not final["reservation_active"]
        assert (
            final["execution"]["outcome"]
            == {
                "success": "Succeeded",
                "failed": "Failed",
                "cancel": "Cancelled",
                "timeout": "TimedOut",
            }[ending]
        )
        assert not sql(h, "SELECT * FROM fake_runtime.executions")
        assert len(sql(h, "SELECT * FROM control.usage_intervals")) == 1
        journal.cleanup(final["execution"]["attempt_id"])
        assert api.job is None


@pytest.mark.parametrize("field", ["duration", "gpu", "storage", "report"])
def test_unsupported_capability_never_reserves_or_dispatches(h, user_cpu, field):
    body = cpu_spec(h)
    if field == "duration":
        body["max_allocated_seconds"] = 61
    elif field == "gpu":
        body["resources"].update(gpu_per_node=1, gpu_class="nvidia-full")
    elif field == "storage":
        body["storage_refs"] = spec(h)["storage_refs"]
    else:
        body["reporting"] = {"mode": "sdk-v1"}
    created = create(h, body)
    if field == "report" and created.status_code != 201:
        assert created.status_code == 422
        return
    assert created.status_code == 201, created.text
    result = start(h, created.json())
    assert result.status_code == 422, result.text
    assert not sql(h, "SELECT * FROM control.workloads")
    assert not sql(h, "SELECT * FROM control.outbox")


def test_dedicated_agent_required(h):
    installed(h)
    configure_credit(h)
    row = create(h, cpu_spec(h)).json()
    result = start(h, row)
    assert (
        result.status_code == 409
        and result.json()["error"]["code"] == "UserExecutionAgentUnavailable"
    )
    assert not sql(h, "SELECT * FROM control.workloads")


def test_reservation_transfer_is_atomic_and_exactly_once(h, user_cpu):
    row = create(h, cpu_spec(h)).json()
    held = h.client.post(
        f"{PATH}/{row['id']}:reserve",
        headers={**h.headers, "If-Match": '"1"', "Idempotency-Key": "reserve"},
    )
    assert held.status_code == 200, held.text
    result = start(h, held.json())
    assert result.status_code == 200, result.text
    assert start(h, held.json()).json() == result.json()
    states = sql(
        h,
        "SELECT w.coordinator,a.release_state FROM control.workloads w JOIN control.attempts a ON a.workload_id=w.id ORDER BY w.coordinator",
    )
    assert states == [("user-cpu", "Held"), ("user-reservation", "ReleaseVerified")]
    assert len(sql(h, "SELECT * FROM control.user_workload_executions")) == 1
    assert len(sql(h, "SELECT * FROM control.outbox")) == 1


def test_concurrent_start_and_stale_revision(h, user_cpu):
    from concurrent.futures import ThreadPoolExecutor

    row = create(h, cpu_spec(h)).json()
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: start(h, row), range(2)))
    assert [r.status_code for r in results] == [200, 200]
    assert results[0].json() == results[1].json()
    assert start(h, row, "stale").status_code == 412
    assert len(sql(h, "SELECT * FROM control.user_workload_executions")) == 1


def test_changed_policy_fences_before_dispatch_and_releases_via_stop(h, user_cpu):
    from test_user_submissions import policy, publish

    bundle, http = user_cpu
    directory, _, _, now, api, backend = bundle
    row = create(h, cpu_spec(h)).json()
    assert start(h, row).status_code == 200
    changed = policy(h, 2)
    changed["enabled"] = False
    assert publish(h, changed, revision=1).status_code == 200
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        final = drive_user(h, worker, journal, http, row, "Finished")
        assert final["execution"]["outcome"] == "Cancelled"
        assert final["execution"]["stop_reason"] == "PermissionRevoked"
        assert api.job is None and api.net is None
        assert sql(h, "SELECT DISTINCT body->>'action' FROM control.agent_commands") == [("Stop",)]


def test_stop_before_authorize_has_no_external_effect(h, user_cpu):
    bundle, http = user_cpu
    directory, _, _, now, api, backend = bundle
    row = create(h, cpu_spec(h)).json()
    result = start(h, row)
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    worker.once()
    assert cancel(h, result.json(), revision=2).status_code == 200
    ready(h)
    for _ in range(3):
        worker.once()
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        final = drive_user(h, worker, journal, http, row, "Finished")
        assert final["execution"]["outcome"] == "Cancelled"
        assert api.job is None and api.net is None


def test_activation_response_loss_recovers_after_agent_restart(h, user_cpu):
    bundle, http = user_cpu
    directory, _, _, now, api, backend = bundle
    row = create(h, cpu_spec(h)).json()
    assert start(h, row).status_code == 200
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    worker.once()
    api.activation_lost = True
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        journal.apply_batch(http.request("/commands")["items"])
        assert api.job["spec"]["suspend"] is False
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        drive_user(h, worker, journal, http, row, "Running")
        api.finish()
        now[0] += 2000
        drive_user(h, worker, journal, http, row, "Finished")
    assert len([c for c in api.calls if c[0] == "POST" and c[1].endswith("/jobs")]) == 1
    assert (
        len(
            [
                c
                for c in api.calls
                if c[0] == "PATCH" and any(o["path"] == "/spec/suspend" for o in c[2])
            ]
        )
        == 1
    )


@pytest.mark.parametrize(
    "fault", ["missing-pod", "job-uid", "network-uid", "pod-env", "service-account"]
)
def test_evidence_conflicts_retain_reservation(h, user_cpu, fault):
    from gpu_platform_agent.journal import ProtocolError

    bundle, http = user_cpu
    directory, _, cfg, now, api, backend = bundle
    row = create(h, cpu_spec(h)).json()
    assert start(h, row).status_code == 200
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        active = drive_user(h, worker, journal, http, row, "Running")
        attempt = active["execution"]["attempt_id"]
        if fault == "missing-pod":
            api.pods = []
        elif fault == "job-uid":
            api.job["metadata"]["uid"] = str(uuid4())
        elif fault == "network-uid":
            api.net["metadata"]["uid"] = str(uuid4())
        elif fault == "pod-env":
            api.pods[0]["spec"]["containers"][0]["env"].append({"name": "INJECTED", "value": "bad"})
        else:
            api.username = "system:serviceaccount:other:agent-execution"
        if fault == "network-uid":
            assert journal.inventory()["issues"][0]["reason"] == "UIDConflict"
        else:
            with pytest.raises(ProtocolError):
                journal.reconcile(attempt)
        assert status(h, row)["reservation_active"] is True
        assert sql(h, "SELECT release_state FROM control.attempts") == [("Held",)]


def test_different_user_programs_are_not_replaced_with_smoke_code(h, user_cpu):
    bundle, http = user_cpu
    directory, _, _, now, api, backend = bundle
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    with CpuJournal(directory, backend, clock=lambda: now[0], inventory=True) as journal:
        for n, argv in enumerate(
            [
                ["python3", "-c", "print(sum(range(10)))"],
                ["/bin/sh", "-c", "printf '%s' \"$PUBLIC\""],
            ]
        ):
            body = cpu_spec(h)
            body["argv"] = argv
            body["environment"] = [{"name": "PUBLIC", "value": "literal $(HOME)"}]
            row = create(h, body, key=f"program-{n}").json()
            assert start(h, row, key=f"start-{n}").status_code == 200
            drive_user(h, worker, journal, http, row, "Running")
            container = api.job["spec"]["template"]["spec"]["containers"][0]
            assert container["args"] == [s.replace("$", "$$") for s in argv[1:]]
            api.finish()
            now[0] += 2000
            final = drive_user(h, worker, journal, http, row, "Finished")
            journal.cleanup(final["execution"]["attempt_id"])
            assert api.net is None
    assert len(sql(h, "SELECT * FROM control.usage_intervals")) == 2


@pytest.mark.parametrize("recover", [True, False])
def test_suspended_create_loss_never_reposts_or_extends_start_window(h, user_cpu, recover):
    from gpu_platform_agent.journal import ProtocolError

    bundle, http = user_cpu
    directory, _, _, now, api, backend = bundle
    row = create(h, cpu_spec(h)).json()
    result = start(h, row).json()
    attempt = result["execution"]["attempt_id"]
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    worker.once()
    api.create_lost = True
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        journal.apply_batch(http.request("/commands")["items"])
        assert api.job["spec"]["suspend"] is True and not api.pods
        if not recover:
            api.job = None
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        if recover:
            now[0] += 31000
            state = journal.reconcile(attempt)
            assert state is not None
            assert api.job["spec"]["suspend"] is True and not api.pods
            final = drive_user(h, worker, journal, http, row, "Finished")
            assert final["execution"]["outcome"] == "Cancelled"
            assert final["execution"]["stop_reason"] == "StartWindowExpired"
        else:
            with pytest.raises(ProtocolError, match="absent"):
                journal.reconcile(attempt)
            assert status(h, row)["reservation_active"]
    assert len([c for c in api.calls if c[0] == "POST" and c[1].endswith("/jobs")]) == 1


def test_lost_activation_without_observable_result_never_refunds(h, user_cpu):
    from gpu_platform_agent.journal import ProtocolError

    bundle, http = user_cpu
    directory, _, _, now, api, backend = bundle
    row = create(h, cpu_spec(h)).json()
    result = start(h, row).json()
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    worker.once()
    original = api.request

    def delayed(method, path, body=None, **kwargs):
        if method == "PATCH" and any(o["path"] == "/spec/suspend" for o in body):
            raise TimeoutError("unresolved in-flight activation")
        return original(method, path, body, **kwargs)

    api.request = delayed
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        journal.apply_batch(http.request("/commands")["items"])
        assert api.job["spec"]["suspend"] is True
        assert cancel(h, result, revision=2).status_code == 200
        now[0] += 61000
        with pytest.raises(ProtocolError, match="activation"):
            journal.reconcile(result["execution"]["attempt_id"])
        assert status(h, row)["reservation_active"]


@pytest.mark.parametrize(
    "field",
    [
        "container-root",
        "extra-capability",
        "host-volume",
        "init-container",
        "env-from",
        "normal-defaults",
    ],
)
def test_pod_admission_mutations_cannot_expand_user_authority(h, user_cpu, field):
    from gpu_platform_agent.journal import ProtocolError

    bundle, http = user_cpu
    directory, _, _, now, api, backend = bundle
    row = create(h, cpu_spec(h)).json()
    result = start(h, row).json()
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        drive_user(h, worker, journal, http, row, "Running")
        pod = api.pods[0]["spec"]
        container = pod["containers"][0]
        if field == "container-root":
            container["securityContext"]["runAsUser"] = 0
        elif field == "extra-capability":
            container["securityContext"]["capabilities"]["add"] = ["SYS_ADMIN"]
        elif field == "host-volume":
            pod["volumes"][0]["hostPath"] = {"path": "/"}
        elif field == "init-container":
            pod["initContainers"] = [copy.deepcopy(container)]
        elif field == "env-from":
            container["envFrom"] = [{"secretRef": {"name": "unapproved"}}]
        else:
            for key in ["hostNetwork", "hostPID", "hostIPC"]:
                del pod[key]
            pod["volumes"][0]["emptyDir"]["sizeLimit"] = "32Mi"
            del container["env"][-1]["value"]
        if field == "normal-defaults":
            journal.reconcile(result["execution"]["attempt_id"])
        else:
            with pytest.raises(ProtocolError):
                journal.reconcile(result["execution"]["attempt_id"])


def test_failed_execution_reservation_rolls_back_prior_hold_transfer(h, user_cpu, monkeypatch):
    from gpu_platform.adapters.postgres.credit_execution import CreditExecution
    from gpu_platform.domain.models import Problem

    row = create(h, cpu_spec(h)).json()
    held = h.client.post(
        f"{PATH}/{row['id']}:reserve",
        headers={**h.headers, "If-Match": '"1"', "Idempotency-Key": "reserve"},
    ).json()
    before = sql(h, "SELECT to_jsonb(r) FROM control.reservations r ORDER BY id")
    credit = sql(h, "SELECT to_jsonb(r) FROM control.credit_holds r ORDER BY id")

    def fail(*args):
        raise Problem("InjectedCreditFailure", 409, "reservation fault")

    monkeypatch.setattr(CreditExecution, "reserve", fail)
    result = start(h, held)
    assert result.status_code == 409, result.text
    assert status(h, row)["state"] == "Reserved"
    assert sql(h, "SELECT to_jsonb(r) FROM control.reservations r ORDER BY id") == before
    assert sql(h, "SELECT to_jsonb(r) FROM control.credit_holds r ORDER BY id") == credit
    assert not sql(h, "SELECT * FROM control.user_workload_executions")
    assert not sql(h, "SELECT * FROM control.outbox")


def test_network_inventory_round_trips_central_schema(h, user_cpu):
    from gpu_platform.transport.inventory_schemas import InventoryScan

    bundle, _ = user_cpu
    directory, identity, cfg, now, api, backend = bundle
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        report = journal.inventory()
        body = journal.inventory_control.evidence()
        value = InventoryScan.model_validate({**body, "source_id": identity["source_id"], "seq": 1})
        assert value.counts.networkpolicies == report["counts"]["networkpolicies"] == 0


@pytest.mark.parametrize("code", [409, 422])
def test_explicit_activation_rejection_can_retry_without_deadline_extension(h, user_cpu, code):
    bundle, http = user_cpu
    directory, _, _, now, api, backend = bundle
    row = create(h, cpu_spec(h)).json()
    result = start(h, row).json()
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    worker.once()
    original, rejected = api.request, [False]

    def conflict(method, path, body=None, **kwargs):
        if (
            method == "PATCH"
            and not rejected[0]
            and any(o["path"] == "/spec/suspend" for o in body)
        ):
            rejected[0] = True
            api.job["metadata"]["resourceVersion"] = "2"
            raise KubernetesError(code)
        return original(method, path, body, **kwargs)

    api.request = conflict
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        journal.apply_batch(http.request("/commands")["items"])
        assert api.job["spec"]["suspend"]
        import json

        state = json.loads(journal.c.execute("SELECT state FROM executions").fetchone()[0])
        deadline = state["deadline_ms"]
        assert state["activation_attempted"] is False and state["activation_rejections"] == 1
        now[0] += 2000
        drive_user(h, worker, journal, http, row, "Running")
        state = json.loads(journal.c.execute("SELECT state FROM executions").fetchone()[0])
        assert state["deadline_ms"] == deadline and state["activation_attempted"]
        assert api.job["spec"]["activeDeadlineSeconds"] == 18
        assert status(h, row)["execution"]["attempt_id"] == result["execution"]["attempt_id"]


def test_late_first_activation_observation_stops_without_refunding(h, user_cpu):
    bundle, http = user_cpu
    directory, _, _, now, api, backend = bundle
    body = cpu_spec(h)
    body["max_allocated_seconds"] = 60
    row = create(h, body).json()
    result = start(h, row).json()
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    worker.once()
    api.activation_lost = True
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        journal.apply_batch(http.request("/commands")["items"])
        now[0] += 31000
        journal.reconcile(result["execution"]["attempt_id"])
        import json

        state = json.loads(journal.c.execute("SELECT state FROM executions").fetchone()[0])
        assert state["stop_reason"] == "StartWindowExpired" and state["late_create"]
        assert not state["release_verified"]
        assert api.job["spec"]["activeDeadlineSeconds"] == 1
        assert status(h, row)["reservation_active"]
