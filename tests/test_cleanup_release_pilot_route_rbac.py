import copy
import fcntl
import json
from types import SimpleNamespace
from uuid import uuid4

import pytest
from test_release_pilot_route_rbac import args as render_args

from scripts import cleanup_release_pilot_route_rbac as cleanup
from scripts.render_release_pilot_route_rbac import render


def fixture(tmp_path, monkeypatch, resource_budget_reads=False, runtime_class=None):
    values = render_args(tmp_path)
    values.resource_budget_reads = resource_budget_reads
    if runtime_class is not None:
        values.runtime_class = runtime_class
    receipt = render(values)
    bodies = json.loads((tmp_path / "rbac/route-rbac.json").read_text())["items"]
    objects = {
        cleanup.CLUSTER_PATH: {"metadata": {"uid": receipt["cluster_uid"]}},
        "/api/v1/namespaces/" + receipt["product_namespace"]: {
            "metadata": {"uid": receipt["product_namespace_uid"]}
        },
        "/api/v1/namespaces/" + receipt["execution_namespace"]: {
            "metadata": {"uid": receipt["execution_namespace_uid"]}
        },
        f"/api/v1/namespaces/{receipt['product_namespace']}/serviceaccounts/"
        + receipt["route_service_account"]: {
            "metadata": {"uid": receipt["route_service_account_uid"]}
        },
    }
    for body in bodies:
        value = copy.deepcopy(body)
        value["metadata"].update(uid=str(uuid4()), resourceVersion="20")
        if value.get("subjects"):
            value["subjects"][0]["apiGroup"] = ""
        objects[cleanup._path(body)] = value
    state = SimpleNamespace(
        objects=objects,
        deletes=[],
        subject="owner",
        after_delete=None,
        lost=False,
        asynchronous=False,
        conflict=False,
    )

    class API:
        kubeconfig_fd = 42

        def __init__(self, kubeconfig, subject, allowed):
            self.allowed = allowed
            assert subject == "owner"

        def request(self, method, path, body=None):
            assert method in self.allowed[path]
            if method == "GET":
                return (200, copy.deepcopy(objects[path])) if path in objects else (404, {})
            assert method == "DELETE"
            current = objects[path]
            assert body["preconditions"] == {
                "uid": current["metadata"]["uid"],
                "resourceVersion": current["metadata"]["resourceVersion"],
            }
            if state.conflict:
                return 409, {}
            state.deletes.append(path)
            if state.asynchronous:
                current["metadata"]["deletionTimestamp"] = "2026-09-30T09:00:00Z"
            else:
                del objects[path]
            if state.after_delete:
                state.after_delete()
            if state.lost:
                state.lost = False
                raise TimeoutError("synthetic response loss")
            return 200, {"kind": "Status"}

        def close(self):
            pass

    def whoami(fd, expected):
        cleanup._check(state.subject == expected, "ScopeOperatorSubjectChanged")
        return state.subject

    monkeypatch.setattr(cleanup, "KubectlProxyAPI", API)
    monkeypatch.setattr(cleanup, "_whoami", whoami)
    args = SimpleNamespace(
        route_directory=tmp_path / "rbac",
        directory=tmp_path / "cleanup",
        kubeconfig=tmp_path / "kubeconfig",
        expected_subject="owner",
    )
    cleanup.prepare(args)
    return args, state, bodies


@pytest.mark.parametrize("resource_budget_reads", [False, True])
def test_cleanup_is_uid_rv_conditional_bindings_first_and_rerun_read_only(
    tmp_path, monkeypatch, resource_budget_reads
):
    args, state, bodies = fixture(tmp_path, monkeypatch, resource_budget_reads)
    result = cleanup.execute(args)
    assert result["accepted"] is True and result["execution_release_authority"] is False
    assert len(state.deletes) == 10
    assert all("bindings/" in path for path in state.deletes[:5])
    head = result["head"]
    second = cleanup.execute(args)
    assert second["rerun_current_absence_verified"] is True and second["head"] == head
    assert len(state.deletes) == 10
    assert not any(cleanup._path(body) in state.objects for body in bodies)


def test_response_loss_resumes_observation_without_deleting_replacement(tmp_path, monkeypatch):
    args, state, _ = fixture(tmp_path, monkeypatch)
    state.lost = True
    with pytest.raises(TimeoutError):
        cleanup.execute(args)
    assert len(state.deletes) == 1 and not (args.directory / "receipt.json").exists()
    assert cleanup.execute(args)["accepted"] is True
    assert len(state.deletes) == 10 and len(set(state.deletes)) == 10


def test_async_deletion_requires_observed_absence_not_delete_ack(tmp_path, monkeypatch):
    args, state, bodies = fixture(tmp_path, monkeypatch)
    state.asynchronous = True
    assert cleanup.execute(args)["accepted"] is False
    assert not (args.directory / "receipt.json").exists()
    assert cleanup.execute(args)["accepted"] is False
    assert len(state.deletes) == 10
    for body in bodies:
        del state.objects[cleanup._path(body)]
    assert cleanup.execute(args)["accepted"] is True


@pytest.mark.parametrize("drift", ["uid", "privileges", "label"])
def test_foreign_last_object_blocks_all_deletes(tmp_path, monkeypatch, drift):
    args, state, bodies = fixture(tmp_path, monkeypatch)
    body = bodies[-1] if drift != "privileges" else bodies[-2]
    value = state.objects[cleanup._path(body)]
    if drift == "uid":
        value["metadata"]["uid"] = str(uuid4())
    elif drift == "label":
        value["metadata"]["labels"]["gpu-platform.example/execution-namespace-uid"] = str(uuid4())
    else:
        value["rules"].append({"apiGroups": ["*"], "resources": ["*"], "verbs": ["*"]})
    with pytest.raises(ValueError, match="RouteCleanup(Object|Privileges)Changed"):
        cleanup.execute(args)
    assert state.deletes == []


@pytest.mark.parametrize("drift", ["subject", "namespace", "service-account"])
def test_current_authority_and_target_rechecked_between_deletes(tmp_path, monkeypatch, drift):
    args, state, _ = fixture(tmp_path, monkeypatch)

    def change():
        if drift == "subject":
            state.subject = "replacement"
        else:
            path = next(
                p
                for p in state.objects
                if (
                    "serviceaccounts/" in p
                    if drift == "service-account"
                    else p.startswith("/api/v1/namespaces/gpu-platform-pilot-release")
                )
            )
            state.objects[path]["metadata"]["uid"] = str(uuid4())

    state.after_delete = change
    with pytest.raises(ValueError, match="(Subject|Target)Changed"):
        cleanup.execute(args)
    assert len(state.deletes) == 1
    assert not (args.directory / "receipt.json").exists()


def test_delete_cas_conflict_never_certifies_cleanup(tmp_path, monkeypatch):
    args, state, _ = fixture(tmp_path, monkeypatch)
    state.conflict = True
    with pytest.raises(ValueError, match="RouteCleanupDeleteNotConfirmed"):
        cleanup.execute(args)
    assert state.deletes == [] and not (args.directory / "receipt.json").exists()


def test_parallel_executor_lock_prevents_duplicate_delete(tmp_path, monkeypatch):
    args, state, _ = fixture(tmp_path, monkeypatch)
    with (args.directory / "lock").open("w") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        with pytest.raises(BlockingIOError):
            cleanup.execute(args)
    assert state.deletes == []


def test_immutable_history_tamper_is_rejected_before_more_writes(tmp_path, monkeypatch):
    args, state, _ = fixture(tmp_path, monkeypatch)
    state.lost = True
    with pytest.raises(TimeoutError):
        cleanup.execute(args)
    event_path = args.directory / "event-000000.json"
    event = json.loads(event_path.read_text())
    event["uid"] = str(uuid4())
    event_path.write_text(json.dumps(event))
    with pytest.raises(ValueError, match="RouteCleanupHistoryChanged"):
        cleanup.execute(args)
    assert len(state.deletes) == 1


def test_saved_receipt_tamper_and_reappeared_object_are_not_success(tmp_path, monkeypatch):
    args, state, bodies = fixture(tmp_path, monkeypatch)
    cleanup.execute(args)
    original = (args.directory / "receipt.json").read_text()
    saved = json.loads(original)
    saved["head"] = "f" * 64
    (args.directory / "receipt.json").write_text(json.dumps(saved))
    with pytest.raises(ValueError, match="RouteCleanupReceiptChanged"):
        cleanup.execute(args)
    (args.directory / "receipt.json").write_text(original)
    replacement = copy.deepcopy(bodies[0])
    replacement["metadata"].update(uid=str(uuid4()), resourceVersion="40")
    state.objects[cleanup._path(replacement)] = replacement
    with pytest.raises(ValueError, match="RouteCleanupObjectChanged"):
        cleanup.execute(args)
    assert len(state.deletes) == 10
