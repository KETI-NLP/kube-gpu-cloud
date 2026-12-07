import json
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from gpu_platform_evidence import digest

from scripts.runtime_s1_publication import name, publish, status


class API:
    def __init__(self, intent, namespace, uid):
        self.object = {
            "kind": "ConfigMap",
            "metadata": {
                "name": name(intent["deployment_id"]),
                "namespace": namespace,
                "uid": uid,
                "resourceVersion": "31",
            },
            "data": {"request.json": json.dumps(intent)},
        }
        self.writes = 0
        self.lose_response = False

    def get(self, path):
        meta = self.object["metadata"]
        assert path == f"/api/v1/namespaces/{meta['namespace']}/configmaps/{meta['name']}"
        return deepcopy(self.object)

    def _run(self, args, *, body):
        assert args[0:2] == ["patch", "configmap"]
        operations = json.loads(body)
        assert [item["op"] for item in operations] == ["test", "test", "add", "add"]
        meta = self.object["metadata"]
        for op in operations[:2]:
            assert op["value"] == meta[op["path"].split("/")[-1]]
        assert operations[2]["path"] == "/data/result.json"
        assert operations[3] == {"op": "add", "path": "/immutable", "value": True}
        self.object["data"]["result.json"] = operations[2]["value"]
        self.object["immutable"] = True
        self.writes += 1
        if self.lose_response:
            raise TimeoutError


@pytest.fixture
def batch():
    nodes = {}
    originals = {}
    deployment, scope, namespace_uid, cluster, uid = [str(uuid4()) for _ in range(5)]
    for node in ("node-a", "node-b"):
        node_uid, boot_id = str(uuid4()), str(uuid4())
        nodes[node_uid] = boot_id
        target = dict(
            node=node,
            node_uid=node_uid,
            boot_id=boot_id,
            trial_namespace_uid=namespace_uid,
            cluster_uid=cluster,
        )
        original = dict(
            startup={"journal": {"host_bootstrap": {"target": target}, "attempt_id": str(uuid4())}},
            bootstrap_journal={
                "header_sha256": "a" * 64,
                "event_head": "b" * 64,
                "runtime_attempted": False,
            },
            private_field="never-publish-this",
        )
        originals[node_uid] = dict(
            originals=original,
            originals_sha256=digest(original),
            event="NativeExecutionBootstrapRetained",
            prepared_before_reserve=True,
            originals_alive=True,
            no_runtime_attempt=True,
            same_private_FDs=True,
        )
    intent = dict(
        deployment_id=deployment,
        scope_id=scope,
        cluster_uid=cluster,
        namespace_uid=namespace_uid,
        nodes=nodes,
    )
    placement = dict(
        deployment_id=deployment,
        runtime=dict(
            issued_at=(datetime.now(UTC) - timedelta(minutes=1)).isoformat(),
            expires_at=(datetime.now(UTC) + timedelta(minutes=1)).isoformat(),
            scope_id=scope,
            namespace={"uid": namespace_uid},
            cluster_uid=cluster,
            nodes=[{"name": n, "uid": i} for n, i in zip(("node-a", "node-b"), nodes, strict=True)],
        ),
    )
    return API(intent, "product", uid), "product", uid, placement, originals


@pytest.mark.parametrize("response_lost", [False, True])
def test_seal_once_and_recover_response(batch, response_lost):
    api = batch[0]
    api.lose_response = response_lost
    result = publish(*batch)
    assert publish(*batch) == result
    assert api.writes == 1
    raw = api.object["data"]["result.json"]
    assert "never-publish-this" not in raw
    assert result == {"request_uid": batch[2], "result_sha256": digest(json.loads(raw))}


@pytest.mark.parametrize(
    "change",
    [
        "missing",
        "replaced",
        "boot",
        "scope",
        "changed-source",
        "duplicate-attempt",
        "mutable-result",
    ],
)
def test_reject_unrelated_or_unverified_input(batch, change):
    api, _, _, placement, reports = batch
    first, second = reports.values()
    if change == "missing":
        reports.pop(next(iter(reports)))
    elif change == "replaced":
        api.object["metadata"]["uid"] = str(uuid4())
    elif change == "scope":
        placement["runtime"]["scope_id"] = str(uuid4())
    elif change == "boot":
        first["originals"]["startup"]["journal"]["host_bootstrap"]["target"]["boot_id"] = str(
            uuid4()
        )
        first["originals_sha256"] = digest(first["originals"])
    elif change == "changed-source":
        first["originals"]["bootstrap_journal"]["event_head"] = "0" * 64
    elif change == "duplicate-attempt":
        first["originals"]["startup"]["journal"]["attempt_id"] = second["originals"]["startup"][
            "journal"
        ]["attempt_id"]
        first["originals_sha256"] = digest(first["originals"])
    else:
        api.object["data"]["result.json"] = "{}"
    with pytest.raises(ValueError):
        publish(*batch)
    assert api.writes == 0


@pytest.mark.parametrize("conflict", [None, "scope", "namespace", "attempt", "mutable", "uid"])
def test_successor_uses_only_its_scoped_record(batch, conflict):
    api, namespace, uid, placement, reports = batch
    intent = json.loads(api.object["data"]["request.json"])
    intent["attempts"] = {
        node: report["originals"]["startup"]["journal"]["attempt_id"]
        for node, report in reports.items()
    }
    api.object["data"]["request.json"] = json.dumps(intent)
    old = deepcopy(intent)
    old.update(
        scope_id=str(uuid4()),
        namespace_uid=str(uuid4()),
        attempts={node: str(uuid4()) for node in intent["nodes"]},
    )
    if conflict in ("scope", "namespace"):
        key = {"scope": "scope_id", "namespace": "namespace_uid"}[conflict]
        old[key] = intent[key]
    if conflict == "attempt":
        node = next(iter(intent["nodes"]))
        old["attempts"][node] = intent["attempts"][node]
    old_api = API(old, namespace, str(uuid4()))
    old_api.object.update(immutable=conflict != "mutable")
    old_api.object["data"]["result.json"] = json.dumps({"receipts": {}})
    before = deepcopy(old_api.object)
    base_name = name(intent["deployment_id"])
    scoped_name = name(intent["deployment_id"], intent["scope_id"])
    api.object["metadata"]["name"] = scoped_name
    if conflict == "uid":
        api.object["metadata"]["uid"] = str(uuid4())

    def get(path):
        return old_api.get(path) if path.endswith("/" + base_name) else API.get(api, path)

    api.get = get
    if conflict:
        with pytest.raises(ValueError):
            publish(*batch, attempts=intent["attempts"])
        assert api.writes == 0
    else:
        receipt = publish(*batch, attempts=intent["attempts"])
        assert publish(*batch, attempts=intent["attempts"]) == receipt
        assert api.writes == 1
    assert old_api.object == before


def test_get_status_before_and_after_publication(batch):
    api, namespace, uid, placement, _ = batch
    boots = json.loads(api.object["data"]["request.json"])["nodes"]
    args = api.get, namespace, uid, placement, boots
    assert status(*args) == {"state": "PendingOriginal", "request_uid": uid}
    published = publish(*batch)
    assert status(*args) == {"state": "OriginalPairPublished", **published}
    assert api.writes == 1


def test_attempts_bound_before_reservation_and_on_readback(batch):
    api, ns, uid, placement, reports = batch
    attempts = {
        key: r["originals"]["startup"]["journal"]["attempt_id"] for key, r in reports.items()
    }
    intent = json.loads(api.object["data"]["request.json"])
    boots = intent["nodes"]
    with pytest.raises(ValueError):
        publish(*batch, attempts=attempts)
    api.object["data"]["request.json"] = json.dumps(dict(intent, attempts=attempts))
    assert status(api.get, ns, uid, placement, boots, attempts)["state"] == "PendingOriginal"
    with pytest.raises(ValueError):
        publish(*batch)
    other = deepcopy(reports)
    first = next(iter(other.values()))
    first["originals"]["startup"]["journal"]["attempt_id"] = str(uuid4())
    first["originals_sha256"] = digest(first["originals"])
    with pytest.raises(ValueError):
        publish(api, ns, uid, placement, other, attempts=attempts)
    assert api.writes == 0
    sealed = publish(*batch, attempts=attempts)
    assert (
        status(api.get, ns, uid, placement, boots, attempts)["result_sha256"]
        == sealed["result_sha256"]
    )
    result = json.loads(api.object["data"]["result.json"])
    next(iter(result["receipts"].values()))["attempt_id"] = str(uuid4())
    api.object["data"]["result.json"] = json.dumps(result)
    with pytest.raises(ValueError):
        status(api.get, ns, uid, placement, boots, attempts)


@pytest.mark.parametrize(
    "change",
    ["unsealed", "wrong-boot", "same-attempt", "missing-node", "bad-digest", "wrong-request"],
)
def test_reader_rejects_invalid_commitments(batch, change):
    api, namespace, uid, placement, _ = batch
    boots = json.loads(api.object["data"]["request.json"])["nodes"]
    publish(*batch)
    data = api.object["data"]
    result = json.loads(data["result.json"])
    first, second = result["receipts"].values()
    if change == "unsealed":
        api.object["immutable"] = False
    elif change == "wrong-boot":
        first["boot_id"] = str(uuid4())
    elif change == "same-attempt":
        first["attempt_id"] = second["attempt_id"]
    elif change == "missing-node":
        result["receipts"].pop(next(iter(boots)))
    elif change == "bad-digest":
        first["header_sha256"] = "not-a-digest"
    else:
        uid = str(uuid4())
    data["result.json"] = json.dumps(result)
    with pytest.raises(ValueError):
        status(api.get, namespace, uid, placement, boots)


def test_sealed_preparation_can_be_reviewed_only_for_readback(batch, monkeypatch):
    from scripts import runtime_node_identity

    api, ns, uid, placement, _ = batch
    intent = json.loads(api.object["data"]["request.json"])
    prepared = {
        node: dict(node_uid=node, boot_id=boot, service_account_uid=str(uuid4()))
        for node, boot in intent["nodes"].items()
    }
    monkeypatch.setattr(runtime_node_identity, "read_reports", lambda *a, **kw: prepared)
    executor = str(uuid4())
    args = (
        api.get,
        placement,
        ns,
        "release",
        "image",
        uid,
        executor,
        lambda **kw: {ns: {"uid": executor}},
    )
    publish(*batch)
    with pytest.raises(ValueError, match="already sealed"):
        runtime_node_identity.verify_node_preparation(*args)
    assert (
        runtime_node_identity.verify_node_preparation(*args, allow_s1_replay=True)["request_uid"]
        == uid
    )
    api.object["data"]["result.json"] = "{}"
    with pytest.raises((ValueError, KeyError)):
        runtime_node_identity.verify_node_preparation(*args, allow_s1_replay=True)


def test_expired_pair_preserves_sealed_history_but_cannot_publish(batch):
    api, _, _, placement, _ = batch
    before = placement["runtime"]["expires_at"]
    placement["runtime"]["expires_at"] = datetime.now(UTC).isoformat()
    with pytest.raises(ValueError):
        publish(*batch)
    assert api.writes == 0
    placement["runtime"]["expires_at"] = before
    result = publish(*batch)
    placement["runtime"]["expires_at"] = datetime.now(UTC).isoformat()
    assert publish(*batch) == result
    assert api.writes == 1
