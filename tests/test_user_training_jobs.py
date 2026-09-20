"""Local durable torchrun kernel tests; these do not claim central or physical GPU acceptance."""

import copy
import json
import time
from pathlib import Path
from uuid import uuid4

import pytest
from gpu_platform_agent.cpu_journal import CpuJournal
from gpu_platform_agent.journal import ProtocolError, digest, initialize, iso
from gpu_platform_agent.kubernetes_http import KubernetesError
from gpu_platform_agent.user_training_config import UserTrainingConfig
from gpu_platform_agent.user_training_jobs import UserTrainingJobs
from gpu_platform_contracts.workloads import WorkloadSpec
from test_cpu_jobs import cmd
from test_user_cpu_execution import UserApi

ROOT = Path(__file__).resolve().parents[1]


class TrainingApi:
    def __init__(self, config, now):
        self.cfg = config
        self.apis = [UserApi(c, now) for c in config.rank_configs]
        self.objects = {}
        self.calls = []
        self.queue = {
            "apiVersion": "scheduling.volcano.sh/v1beta1",
            "kind": "Queue",
            "metadata": copy.deepcopy(config["queue"]),
            "status": {"state": "Open"},
        }
        self.after = None

    def request(self, method, path, body=None, *, patch=False):
        self.calls.append((method, path, copy.deepcopy(body)))
        result = self.dispatch(method, path, body, patch=patch)
        if self.after:
            self.after(method, path, body, result)
        return result

    def dispatch(self, method, path, body=None, *, patch=False):
        if "/queues/" in path:
            return copy.deepcopy(self.queue)
        for kind in ("networkpolicies", "podgroups", "services"):
            if "/" + kind not in path:
                continue
            if method == "GET" and "?" in path:
                return {
                    "items": [copy.deepcopy(self.objects[kind])] if kind in self.objects else []
                }
            if method == "GET":
                if kind not in self.objects:
                    raise KubernetesError(404)
                return copy.deepcopy(self.objects[kind])
            if method == "POST":
                if kind in self.objects:
                    raise KubernetesError(409)
                obj = copy.deepcopy(body)
                obj["metadata"].update(uid=str(uuid4()), resourceVersion="1")
                if kind == "services" and obj["spec"].get("type") == "ClusterIP":
                    obj["spec"]["clusterIP"] = "10.43.20.10"
                self.objects[kind] = obj
                return copy.deepcopy(obj)
            if method == "DELETE":
                assert body["preconditions"]["uid"] == self.objects[kind]["metadata"]["uid"]
                del self.objects[kind]
                return {}
        if "/pods?" in path:
            return {"items": [copy.deepcopy(p) for a in self.apis for p in a.pods]}
        if "/jobs?" in path:
            return {"items": [copy.deepcopy(a.job) for a in self.apis if a.job]}
        rank = 0
        if "/nodes/" in path:
            rank = next(
                i
                for i, c in enumerate(self.cfg.rank_configs)
                if path.endswith("/" + c["node_name"])
            )
        elif "/jobs" in path:
            name = body["metadata"]["name"] if method == "POST" else path.rsplit("/", 1)[-1]
            rank = int(name[-1])
        elif "/pods/" in path:
            rank = next(
                i
                for i, a in enumerate(self.apis)
                if any(p["metadata"]["name"] == path.rsplit("/", 1)[-1] for p in a.pods)
            )
        api = self.apis[rank]
        result = api.request(method, path, body, patch=patch)
        if "/nodes/" in path:
            result["status"]["allocatable"] = {"nvidia.com/gpu": "4"}
        if method == "POST" and path.endswith("/jobs"):
            for pod in api.suspended_pods:
                pod["metadata"].update(copy.deepcopy(body["spec"]["template"]["metadata"]))
                pod["metadata"].update(
                    name=f"rank-{rank}",
                    namespace=self.cfg["namespace"],
                    ownerReferences=[
                        {
                            "apiVersion": "batch/v1",
                            "kind": "Job",
                            "name": body["metadata"]["name"],
                            "uid": api.job["metadata"]["uid"],
                            "controller": True,
                            "blockOwnerDeletion": True,
                        }
                    ],
                )
        return result


@pytest.fixture
def training(tmp_path):
    spec = json.loads((ROOT / "examples/user-workloads/training.json").read_text())
    spec.update(
        max_allocated_seconds=60,
        storage_refs=[],
        secret_refs=[],
        reporting={"mode": "none"},
        argv=["train.py", "--epochs", "3", "literal $(HOME)"],
        working_directory="/tmp",
    )
    spec = WorkloadSpec.model_validate(spec).model_dump(mode="json")
    policy = json.loads((ROOT / "examples/user-workloads/policy.json").read_text())
    cfg = UserTrainingConfig(
        {
            "server": "https://cluster.invalid",
            "ca_file": "/unused",
            "ca_sha256": "a" * 64,
            "token_file": "/unused",
            "cluster_uid": str(uuid4()),
            "namespace_uid": str(uuid4()),
            "namespace": "gpu-platform-dev-p-training",
            "project_id": spec["project_id"],
            "pool_id": spec["resources"]["pool_id"],
            "scope_id": str(uuid4()),
            "service_account": {"name": "workload", "uid": str(uuid4())},
            "agent_service_account_uid": str(uuid4()),
            "network": {
                "profile": "project-private",
                "contract": "attempt-peers-dns-v1",
                "dns_addresses": ["10.43.0.10"],
            },
            "ranks": [
                {"name": f"node-{i}", "uid": str(uuid4()), "architecture": arch, "rank": i}
                for i, arch in enumerate(("amd64", "arm64"))
            ],
            "queue": {"name": "training-queue", "uid": str(uuid4())},
            "gpu_class": "nvidia-full",
            "gpu_resource": "nvidia.com/gpu",
        }
    )
    directory = tmp_path / "training"
    identity = initialize(directory, UserTrainingJobs.runtime)
    now = [time.time_ns() // 1000000]
    api = TrainingApi(cfg, now[0])
    bundle = directory, identity, cfg, now, api, UserTrainingJobs(api, cfg)
    return bundle, spec, policy


def command(training, attempt, action="Authorize", generation=1):
    from gpu_platform_agent.user_training_route import build_route

    bundle, spec, policy = training
    value = cmd(bundle, attempt, action, generation)
    if action == "Authorize":
        value["body"]["payload"].update(
            resources=spec["resources"],
            resource_hash=digest(spec["resources"]),
            remaining_ms=spec["max_allocated_seconds"] * 1000,
            user_workload={
                "spec": spec,
                "policy": policy,
                "configuration_sha256": digest(bundle[2].values),
                "route": build_route(bundle[2].values, iso(bundle[3][0] + 3600000)),
            },
        )
    value["body_hash"] = digest(value["body"])
    return value


def state(journal):
    return json.loads(journal.c.execute("SELECT state FROM executions").fetchone()[0])


def open_journal(training, **kwargs):
    bundle = training[0]
    return CpuJournal(bundle[0], bundle[5], clock=lambda: bundle[3][0], **kwargs)


def activations(api):
    return [
        c for c in api.calls if c[0] == "PATCH" and any(o["path"] == "/spec/suspend" for o in c[2])
    ]


def test_stages_two_ranks_before_activation_and_aggregates_real_envelopes(training):
    bundle, spec, _ = training
    _, _, cfg, now, api, _ = bundle
    attempt = uuid4()
    with open_journal(training) as journal:
        result = journal.apply(command(training, attempt))["result"]
        calls = [
            (i, c) for i, c in enumerate(api.calls) if c[0] == "POST" and c[1].endswith("/jobs")
        ]
        first = next(i for i, c in enumerate(api.calls) if c in activations(api))
        assert len(calls) == 2 and all(i < first and c[2]["spec"]["suspend"] for i, c in calls)
        assert len(result["allocations"]) == 2
        assert sum(a["gpu"] for a in result["allocations"]) == 4
        assert sum(a["cpu"] for a in result["allocations"]) == 16000
        assert result["group"]["contract"] == "user-training-group-v1"
        for i, a in enumerate(api.apis):
            container = a.job["spec"]["template"]["spec"]["containers"][0]
            assert container["command"] == ["torchrun"]
            assert container["args"][-len(spec["argv"]) :] == [
                s.replace("$", "$$") for s in spec["argv"]
            ]
            assert container["image"] == spec["images"][i]["reference"]
            assert (
                a.job["metadata"]["ownerReferences"][0]["uid"]
                == api.objects["podgroups"]["metadata"]["uid"]
            )
            assert not any(e["name"] == "NVIDIA_VISIBLE_DEVICES" for e in container["env"])
        assert not journal.inventory()["issues"]
        api.apis[0].finish()
        now[0] += 2000
        assert not journal.reconcile(str(attempt))["result"]["release_verified"]
        api.apis[1].finish()
        api.apis[1].pods[0]["status"]["containerStatuses"][0]["state"]["terminated"][
            "finishedAt"
        ] = iso(api.apis[1].now + 3000)
        now[0] += 2000
        final = journal.reconcile(str(attempt))["result"]
        assert final["release_verified"] and final["outcome"] == "Succeeded"
        assert len(final["allocations"]) == 2 and all(a["ended_at"] for a in final["allocations"])
        journal.cleanup(str(attempt))
        journal.cleanup(str(attempt))
        assert not api.objects and all(a.job is None and not a.pods for a in api.apis)


@pytest.mark.parametrize("ending", ["cancel", "timeout", "failed-rank0", "failed-rank1"])
def test_stop_all_ranks_then_wait_for_every_terminal(training, ending):
    bundle = training[0]
    now, api = bundle[3:5]
    attempt = uuid4()
    with open_journal(training) as journal:
        journal.apply(command(training, attempt))
        if ending == "cancel":
            journal.apply(command(training, attempt, "Stop", 2))
        elif ending == "timeout":
            now[0] += 61000
            journal.reconcile(str(attempt))
        else:
            api.apis[int(ending[-1])].finish(False)
            now[0] += 2000
            journal.reconcile(str(attempt))
        assert not state(journal)["release_verified"]
        for i, a in enumerate(api.apis):
            if ending != f"failed-rank{i}":
                assert a.job["spec"]["activeDeadlineSeconds"] == 1
                a.finish(False)
        now[0] += 2000
        assert journal.reconcile(str(attempt))["result"]["release_verified"]


@pytest.mark.parametrize(
    "target",
    ["networkpolicies", "podgroups", "services", "rank0", "rank1", "activate0", "activate1"],
)
def test_process_death_recovers_without_recreation_or_deadline_reset(training, target):
    bundle = training[0]
    now, api = bundle[3:5]
    attempt = uuid4()
    auth = command(training, attempt)

    def crash(method, path, body, result):
        match = method == "POST" and path.endswith("/" + target)
        match |= (
            method == "POST"
            and path.endswith("/jobs")
            and target == "rank" + body["metadata"]["name"][-1]
        )
        match |= (
            method == "PATCH"
            and any(o["path"] == "/spec/suspend" for o in body)
            and target == "activate" + path[-1]
        )
        if match:
            api.after = None
            raise SystemExit(73)

    api.after = crash
    with open_journal(training) as journal:
        with pytest.raises(SystemExit):
            journal.apply(auth)
        deadline = state(journal)["deadline_ms"]
        assert not state(journal)["release_verified"]
    now[0] += 2000
    with open_journal(training) as journal:
        journal.apply(auth)
        assert state(journal)["deadline_ms"] == deadline
        assert len(state(journal)["allocations"]) == 2
        assert not state(journal).get("group_failed")
    assert len([c for c in api.calls if c[0] == "POST" and c[1].endswith("/jobs")]) == 2
    assert len(activations(api)) == 2


@pytest.mark.parametrize(
    "target",
    ["networkpolicies", "podgroups", "services", "rank0", "rank1", "activate0", "activate1"],
)
def test_timeout_latches_group_stop_and_never_retries_unknown_effect(training, target):
    bundle = training[0]
    now, api = bundle[3:5]
    attempt = uuid4()

    def lost(method, path, body, result):
        match = method == "POST" and path.endswith("/" + target)
        match |= (
            method == "POST"
            and path.endswith("/jobs")
            and target == "rank" + body["metadata"]["name"][-1]
        )
        match |= (
            method == "PATCH"
            and any(o["path"] == "/spec/suspend" for o in body)
            and target == "activate" + path[-1]
        )
        if match:
            api.after = None
            raise TimeoutError("lost")

    api.after = lost
    with open_journal(training) as journal:
        with pytest.raises(TimeoutError):
            journal.apply(command(training, attempt))
        assert not state(journal)["release_verified"]
        assert state(journal)["group_failed"]
    before = len(
        [
            c
            for c in api.calls
            if c[0] in {"POST", "PATCH"} and (c[1].endswith("/jobs") or c in activations(api))
        ]
    )
    with open_journal(training) as journal:
        journal.reconcile(str(attempt))
        for a in api.apis:
            if a.pods:
                assert a.job["spec"]["activeDeadlineSeconds"] == 1
                a.finish(False)
        now[0] += 2000
        assert journal.reconcile(str(attempt))["result"]["release_verified"]
        journal.cleanup(str(attempt))
    after = len(
        [
            c
            for c in api.calls
            if c[0] in {"POST", "PATCH"} and (c[1].endswith("/jobs") or c in activations(api))
        ]
    )
    assert before == after


@pytest.mark.parametrize(
    "fault",
    [
        "missing-job",
        "missing-pod",
        "job-uid",
        "pod-owner",
        "pod-argv",
        "pod-finalizer",
        "service-uid",
        "group-uid",
        "network-uid",
        "queue-uid",
        "node-down",
    ],
)
def test_partial_evidence_conflict_never_releases_and_stops_healthy_peer(training, fault):
    api = training[0][4]
    attempt = uuid4()
    with open_journal(training) as journal:
        journal.apply(command(training, attempt))
        if fault == "missing-job":
            api.apis[1].job = None
        elif fault == "missing-pod":
            api.apis[1].pods = []
        elif fault == "job-uid":
            api.apis[1].job["metadata"]["uid"] = str(uuid4())
        elif fault == "pod-owner":
            api.apis[1].pods[0]["metadata"]["ownerReferences"][0]["name"] = "wrong-job"
        elif fault == "pod-argv":
            api.apis[1].pods[0]["spec"]["containers"][0]["args"] = ["evil.py"]
        elif fault == "pod-finalizer":
            api.apis[1].pods[0]["metadata"]["finalizers"] = []
        elif fault == "queue-uid":
            api.queue["metadata"]["uid"] = str(uuid4())
        elif fault == "node-down":
            api.apis[1].ready = False
        else:
            key = {
                "service-uid": "services",
                "group-uid": "podgroups",
                "network-uid": "networkpolicies",
            }[fault]
            api.objects[key]["metadata"]["uid"] = str(uuid4())
        with pytest.raises(ProtocolError):
            journal.reconcile(str(attempt))
        assert not state(journal)["release_verified"]
        assert api.apis[0].job["spec"]["activeDeadlineSeconds"] == 1
        with pytest.raises(ProtocolError):
            journal.cleanup(str(attempt))


@pytest.mark.parametrize(
    "target",
    ["networkpolicies", "podgroups", "services", "rank0", "rank1", "activate0", "activate1"],
)
def test_unknown_creation_or_activation_remains_held_after_restart_and_deadline(training, target):
    bundle = training[0]
    now, api = bundle[3:5]
    attempt = uuid4()

    def vanish(method, path, body, result):
        match = method == "POST" and path.endswith("/" + target)
        match |= (
            method == "POST"
            and path.endswith("/jobs")
            and target == "rank" + body["metadata"]["name"][-1]
        )
        match |= (
            method == "PATCH"
            and any(o["path"] == "/spec/suspend" for o in body)
            and target == "activate" + path[-1]
        )
        if match:
            api.after = None
            if target in api.objects:
                del api.objects[target]
            elif target.startswith("rank"):
                api.apis[int(target[-1])].job = None
            else:
                rank = api.apis[int(target[-1])]
                rank.job["spec"]["suspend"] = True
                rank.job["status"] = {}
                rank.pods = []
            raise TimeoutError("unresolved effect")

    api.after = vanish
    with open_journal(training) as journal:
        with pytest.raises(TimeoutError):
            journal.apply(command(training, attempt))
    now[0] += 70000
    with open_journal(training) as journal:
        with pytest.raises(ProtocolError):
            journal.reconcile(str(attempt))
        assert not state(journal)["release_verified"]
        with pytest.raises(ProtocolError):
            journal.cleanup(str(attempt))
    assert len(activations(api)) <= 2
    assert len([c for c in api.calls if c[0] == "POST" and c[1].endswith("/jobs")]) <= 2


@pytest.mark.parametrize(
    "fault",
    ["queue", "gpu", "namespace", "service-account", "config-hash", "grant-resources", "policy"],
)
def test_binding_and_authority_are_checked_before_creating_anything(training, fault):
    api = training[0][4]
    auth = command(training, uuid4())
    if fault == "config-hash":
        auth["body"]["payload"]["user_workload"]["configuration_sha256"] = "0" * 64
    elif fault == "grant-resources":
        auth["body"]["payload"]["resources"] = {
            **auth["body"]["payload"]["resources"],
            "gpu_per_node": 1,
        }
        auth["body"]["payload"]["resource_hash"] = digest(auth["body"]["payload"]["resources"])
    elif fault == "policy":
        auth["body"]["payload"]["user_workload"]["policy"]["allowed_registries"] = ["other.invalid"]
    else:

        def mutate(method, path, body, result):
            if method != "GET":
                return
            if fault == "queue" and "/queues/" in path:
                result["status"]["state"] = "Closed"
            elif fault == "gpu" and "/nodes/" in path:
                result["status"]["allocatable"]["nvidia.com/gpu"] = "1"
            elif fault == "namespace" and path.endswith("/" + api.cfg["namespace"]):
                result["metadata"]["annotations"] = {}
            elif fault == "service-account" and "/serviceaccounts/" in path:
                result["metadata"]["uid"] = str(uuid4())

        api.after = mutate
    auth["body_hash"] = digest(auth["body"])
    with open_journal(training) as journal:
        with pytest.raises(ProtocolError):
            journal.apply(auth)
    assert not any(c[0] == "POST" and not c[1].endswith("/selfsubjectreviews") for c in api.calls)
    assert not api.objects and all(a.job is None for a in api.apis)


def test_start_window_does_not_stop_already_active_ranks(training):
    now, api = training[0][3:5]
    attempt = uuid4()
    with open_journal(training) as journal:
        journal.apply(command(training, attempt))
        now[0] += 31000
        journal.reconcile(str(attempt))
        assert not state(journal).get("group_failed")
        assert not state(journal)["release_verified"]
        assert all(a.job["spec"]["activeDeadlineSeconds"] > 1 for a in api.apis)


def test_allocated_rendezvous_address_is_persisted_and_cannot_change(training):
    api, backend = training[0][4:6]
    with open_journal(training) as journal:
        journal.apply(command(training, uuid4()))
        saved = state(journal)
        assert saved["service_cluster_ip"] == "10.43.20.10"
        backend.validate_controls(saved)
        api.objects["services"]["spec"]["clusterIP"] = "10.43.20.11"
        with pytest.raises(ProtocolError, match="ClusterIP changed"):
            backend.validate_controls(saved)


@pytest.mark.parametrize(
    "address", [None, "None", "127.0.0.1", "0.0.0.0", "224.0.0.1", "169.254.1.1"]
)
def test_new_service_rejects_missing_or_unsafe_cluster_address(training, address):
    api, backend = training[0][4:6]
    with open_journal(training) as journal:
        journal.apply(command(training, uuid4()))
        saved = state(journal)
        api.objects["services"]["spec"]["clusterIP"] = address
        with pytest.raises(ProtocolError):
            backend.validate_controls(saved)


def test_retained_legacy_headless_manifest_still_validates(training):
    api, backend = training[0][4:6]
    with open_journal(training) as journal:
        journal.apply(command(training, uuid4()))
        saved = state(journal)
        saved.pop("service_cluster_ip")
        manifest = saved["manifest"]["service"]
        manifest["spec"].pop("type")
        manifest["spec"]["clusterIP"] = "None"
        backend.seal(manifest)
        legacy = copy.deepcopy(manifest)
        legacy["metadata"]["uid"] = saved["service_uid"]
        api.objects["services"] = legacy
        backend.validate_controls(saved)


def test_stop_before_authorize_and_spool_full_precede_external_mutation(training):
    from gpu_platform_agent.journal import SpoolFull

    attempt = uuid4()
    api = training[0][4]
    with open_journal(training) as journal:
        journal.apply(command(training, attempt, "Stop", 2))
        journal.apply(command(training, attempt))
        assert state(journal)["release_verified"]
        assert not api.calls
    with open_journal(training, max_spool_bytes=1) as journal:
        with pytest.raises(SpoolFull):
            journal.apply(command(training, uuid4()))
        assert not api.calls


@pytest.mark.parametrize("target", ["networkpolicies", "podgroups", "services", "rank0", "rank1"])
def test_unjournaled_matching_objects_are_never_adopted(training, target):
    bundle, _, _ = training
    cfg, now, api, backend = bundle[2:]
    attempt = uuid4()
    auth = command(training, attempt)
    prepared = backend.prepare_user(str(attempt), auth["body"]["payload"], now[0], now[0] + 60000)
    key = {"networkpolicies": "network", "podgroups": "podgroup", "services": "service"}.get(target)
    if key:
        obj = copy.deepcopy(backend.object_manifest(prepared, key))
        obj["metadata"].update(uid=str(uuid4()), resourceVersion="1")
        api.objects[target] = obj
    else:
        # Inject immediately after shared objects are bound, before rank creation.
        def inject(method, path, body, result):
            if method == "POST" and path.endswith("/services"):
                i = int(target[-1])
                obj = copy.deepcopy(backend.current["manifest"]["ranks"][i])
                obj["metadata"].update(uid=str(uuid4()), resourceVersion="1")
                api.apis[i].job = obj
                api.after = None

        api.after = inject
    with open_journal(training) as journal:
        with pytest.raises(ProtocolError):
            journal.apply(auth)
        assert not state(journal)["release_verified"]
        assert not activations(api)


@pytest.mark.parametrize(
    "resource",
    [
        "same-node",
        "same-uid",
        "rank-order",
        "extra-rank",
        "bad-gpu-resource",
        "unknown",
        "references",
    ],
)
def test_configuration_rejects_ambiguous_or_unsupported_scope(training, resource):
    values = copy.deepcopy(training[0][2].values)
    if resource == "same-node":
        values["ranks"][1]["name"] = values["ranks"][0]["name"]
    elif resource == "same-uid":
        values["ranks"][1]["uid"] = values["ranks"][0]["uid"]
    elif resource == "rank-order":
        values["ranks"].reverse()
    elif resource == "extra-rank":
        values["ranks"].append(copy.deepcopy(values["ranks"][0]))
    elif resource == "references":
        values[resource] = {"unapproved": True}
    elif resource == "bad-gpu-resource":
        values["gpu_resource"] = "other.invalid/gpu"
    else:
        values[resource] = {}
    with pytest.raises(ProtocolError):
        UserTrainingConfig(values)


@pytest.mark.parametrize(
    "kind",
    ["container", "nodes", "seconds", "reporting", "storage", "secrets", "gpu", "cpu", "memory"],
)
def test_capability_rejects_unsupported_requests_before_intent(training, kind):
    spec = training[1]
    if kind == "container":
        spec["adapter"] = "container-v1"
    elif kind == "nodes":
        spec["resources"]["nodes"] = 3
    elif kind == "seconds":
        spec["max_allocated_seconds"] = 61
    elif kind == "reporting":
        spec["reporting"] = {"mode": "sdk-v1"}
    elif kind in {"storage", "secrets"}:
        source = json.loads((ROOT / "examples/user-workloads/training.json").read_text())
        field = "storage_refs" if kind == "storage" else "secret_refs"
        spec[field] = source[field]
    else:
        field, value = {
            "gpu": ("gpu_per_node", 5),
            "cpu": ("cpu_millicores_per_node", 32001),
            "memory": ("memory_bytes_per_node", 137438953473),
        }[kind]
        spec["resources"][field] = value
    with open_journal(training) as journal:
        with pytest.raises(ProtocolError):
            journal.apply(command(training, uuid4()))
        assert journal.c.execute("SELECT count(*) FROM executions").fetchone()[0] == 0
    assert not training[0][4].calls


def test_cpu_torchrun_disables_image_gpu_defaults_and_accounts_zero_gpu(training):
    bundle, spec, _ = training
    values = copy.deepcopy(bundle[2].values)
    values.update(gpu_class=None, gpu_resource=None)
    spec["resources"].update(gpu_class=None, gpu_per_node=0)
    cfg = UserTrainingConfig(values)
    api = TrainingApi(cfg, bundle[3][0])
    training = ((*bundle[:2], cfg, bundle[3], api, UserTrainingJobs(api, cfg)), spec, training[2])
    with open_journal(training) as journal:
        result = journal.apply(command(training, uuid4()))["result"]
        assert len(result["allocations"]) == 2 and all(a["gpu"] == 0 for a in result["allocations"])
        assert all(
            {"name": "NVIDIA_VISIBLE_DEVICES", "value": "void"}
            in a.pods[0]["spec"]["containers"][0]["env"]
            for a in api.apis
        )


def test_configuration_cannot_rebind_existing_journal(training):
    bundle = training[0]
    with open_journal(training):
        pass
    changed = copy.deepcopy(bundle[2].values)
    changed["queue"]["uid"] = str(uuid4())
    with pytest.raises(ProtocolError, match="configuration changed"):
        CpuJournal(bundle[0], UserTrainingJobs(bundle[4], UserTrainingConfig(changed)))


@pytest.mark.parametrize("target", ["podgroups", "networkpolicies", "services"])
def test_inventory_quarantines_replacements_and_cleanup_never_deletes_them(training, target):
    api = training[0][4]
    attempt = uuid4()
    with open_journal(training) as journal:
        journal.apply(command(training, attempt))
        for a in api.apis:
            a.finish()
        training[0][3][0] += 2000
        assert journal.reconcile(str(attempt))["result"]["release_verified"]
        replacement = str(uuid4())
        api.objects[target]["metadata"]["uid"] = replacement
        report = journal.inventory()
        assert report["quarantined"] and any(i["reason"] == "UIDConflict" for i in report["issues"])
        with pytest.raises(ProtocolError):
            journal.cleanup(str(attempt))
        assert api.objects[target]["metadata"]["uid"] == replacement
        assert not any(
            c[0] == "DELETE" and c[2]["preconditions"]["uid"] == replacement for c in api.calls
        )


def test_cleanup_waits_for_jobs_and_keeps_network_until_last(training):
    api = training[0][4]
    attempt = uuid4()
    with open_journal(training) as journal:
        journal.apply(command(training, attempt))
        for a in api.apis:
            a.finish()
        training[0][3][0] += 2000
        journal.reconcile(str(attempt))
        original = api.request

        def pending(method, path, body=None, **kwargs):
            if method == "DELETE" and "/jobs/" in path:
                return {}
            return original(method, path, body, **kwargs)

        api.request = pending
        with pytest.raises(ProtocolError, match="cleanup pending"):
            journal.cleanup(str(attempt))
        assert set(api.objects) == {"networkpolicies", "podgroups", "services"}
        api.request = original
        journal.cleanup(str(attempt))
        deletes = [c[1] for c in api.calls if c[0] == "DELETE"]
        assert "/networkpolicies/" in deletes[-1]
        assert "/podgroups/" in deletes[-2] and "/services/" in deletes[-3]


@pytest.mark.parametrize("rank", [0, 1])
def test_activation_preconditions_change_stops_whole_group_without_retry(training, rank):
    api = training[0][4]
    attempt = uuid4()
    original = api.request

    def reject(method, path, body=None, **kwargs):
        if (
            method == "PATCH"
            and path.endswith(f"-r{rank}")
            and any(o["path"] == "/spec/suspend" for o in body)
        ):
            raise KubernetesError(409)
        return original(method, path, body, **kwargs)

    api.request = reject
    with open_journal(training) as journal:
        with pytest.raises(KubernetesError):
            journal.apply(command(training, attempt))
        saved = state(journal)
        assert saved["group_failed"] and not saved["release_verified"]
        assert saved["ranks"][rank]["activation_attempted"] is False
        api.request = original
        for a in api.apis:
            if a.pods:
                assert a.job["spec"]["activeDeadlineSeconds"] == 1
                a.finish(False)
        training[0][3][0] += 2000
        assert journal.reconcile(str(attempt))["result"]["release_verified"]
        assert api.apis[rank].job["spec"]["suspend"]


def test_partial_staging_expires_without_activating_either_rank(training):
    api = training[0][4]
    attempt = uuid4()

    def delay(method, path, body, result):
        if method == "POST" and path.endswith("/jobs") and body["metadata"]["name"].endswith("-r1"):
            training[0][3][0] += 31000

    api.after = delay
    with open_journal(training) as journal:
        journal.apply(command(training, attempt))
        assert state(journal)["release_verified"] and not activations(api)
        assert all(a.job["spec"]["suspend"] for a in api.apis)
        assert state(journal)["allocations"] == []


def test_training_runtime_requires_route_and_matching_execution_agent(h, training):
    from test_user_cpu_execution import start
    from test_user_submissions import create, installed, sql

    # Deliberately do not call enroll: registration must return a schema rejection.
    bundle, spec, _ = training
    identity, cfg = bundle[1:3]
    response = h.client.post(
        "/api/v1/agents",
        headers={"Authorization": "Bearer " + h.operator, "Idempotency-Key": "kernel-only"},
        json={
            "id": identity["agent_id"],
            "source_id": identity["source_id"],
            "project_id": h.project,
            "cluster_uid": cfg["cluster_uid"],
            "namespace": cfg["namespace"],
            "token_digest": "a" * 64,
            "reason": "kernel exposure boundary",
            "runtime": UserTrainingJobs.runtime,
        },
    )
    assert response.status_code == 422
    installed(h)
    spec["project_id"] = h.project
    spec["resources"]["pool_id"] = "33333333-3333-4333-8333-333333333333"
    row = create(h, spec)
    assert row.status_code == 201, row.text
    response = start(h, row.json())
    assert response.status_code == 409
    assert not sql(h, "SELECT * FROM control.outbox")
    assert not sql(h, "SELECT * FROM control.workloads")


def test_crash_between_terminal_rank_reads_cannot_publish_group_release(training, monkeypatch):
    api, backend = training[0][4:]
    attempt = uuid4()
    with open_journal(training) as journal:
        journal.apply(command(training, attempt))
        api.apis[1].finish()
        training[0][3][0] += 2000
        journal.reconcile(str(attempt))
        assert state(journal)["ranks"][1]["release_verified"]
        api.apis[0].finish()
        original = backend.ranks[1].reconcile

        def crash(*args, **kwargs):
            raise SystemExit(73)

        monkeypatch.setattr(backend.ranks[1], "reconcile", crash)
        with pytest.raises(SystemExit):
            journal.reconcile(str(attempt))
        assert not state(journal)["release_verified"]
    monkeypatch.setattr(backend.ranks[1], "reconcile", original)
    api.apis[1].job["metadata"]["uid"] = str(uuid4())
    with open_journal(training) as journal:
        with pytest.raises(ProtocolError):
            journal.reconcile(str(attempt))
        assert not state(journal)["release_verified"]


def test_unbound_terminal_pods_release_without_fabricated_allocations(training):
    api = training[0][4]
    attempt = uuid4()

    def unbound(method, path, body, result):
        if method == "PATCH" and any(o["path"] == "/spec/suspend" for o in body):
            for a in api.apis:
                if a.pods:
                    a.pods[0]["status"] = {"phase": "Pending"}

    api.after = unbound
    with open_journal(training) as journal:
        journal.apply(command(training, attempt))
        assert state(journal)["allocations"] == []
        journal.apply(command(training, attempt, "Stop", 2))
        api.after = None
        for a in api.apis:
            a.job["status"] = {
                "active": 0,
                "failed": 1,
                "conditions": [{"type": "Failed", "status": "True"}],
            }
            a.pods[0]["metadata"]["deletionTimestamp"] = iso(training[0][3][0])
            a.pods[0]["status"] = {"phase": "Failed"}
        final = journal.reconcile(str(attempt))["result"]
        assert final["release_verified"] and final["allocations"] == []
        journal.cleanup(str(attempt))
        assert not api.objects and all(not a.pods for a in api.apis)
