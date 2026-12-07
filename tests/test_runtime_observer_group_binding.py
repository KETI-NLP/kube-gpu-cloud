import json
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
from gpu_platform_evidence import digest

from scripts.runtime_observer_group_binding import read_slot, seal_patch


def test_installer_binds_only_the_submitted_group_of_its_original_s1():
    def new():
        return str(uuid4())

    deployment, scope, cluster, workspace, ticket, slot_uid = [new() for _ in range(6)]
    request = dict(
        deployment_id=deployment, scope_id=scope, cluster_uid=cluster, namespace_uid=workspace
    )
    nodes = {new(): {}, new(): {}}
    original = dict(**request, profile="gpu-platform-original-s1-pair/v1", receipts=nodes)
    anchor = dict(
        deployment_id=deployment, scope_id=scope, s1_uid=ticket, result_sha256=digest(original)
    )
    system = "observers"
    s1_name = "gp-s1-" + deployment + "." + scope
    slot_name = "gp-observer-bind-" + ticket
    approval = dict(
        workspace={"name": "work", "uid": workspace},
        scope_id=scope,
        cluster_uid=cluster,
        expires_at=(datetime.now(UTC) + timedelta(minutes=5)).isoformat(),
        nodes=nodes,
        binding_slot=dict(namespace=system, s1_name=s1_name, uid=slot_uid, **anchor),
    )

    def cm(name, pin, data):
        return dict(
            kind="ConfigMap",
            metadata=dict(name=name, namespace=system, uid=pin, resourceVersion="8"),
            data=data,
        )

    source = dict(
        cm(
            s1_name,
            ticket,
            {"request.json": json.dumps(request), "result.json": json.dumps(original)},
        ),
        immutable=True,
    )
    slot = cm(slot_name, slot_uid, {"request.json": json.dumps(anchor)})
    base = "/api/v1/namespaces/observers/configmaps/"
    objects = {base + s1_name: source, base + slot_name: slot}
    assert read_slot(objects.__getitem__, approval) == (slot, None)

    group = dict(
        deployment_id=deployment,
        id=new(),
        attempt_id=new(),
        lws_uid=new(),
        state="Submitted",
        binding=dict(cluster_uid=cluster, namespace="work", namespace_uid=workspace),
    )
    name = "gp-group-" + UUID(group["id"]).hex
    objects["/apis/leaderworkerset.x-k8s.io/v1/namespaces/work/leaderworkersets/" + name] = dict(
        kind="LeaderWorkerSet",
        metadata=dict(
            namespace="work",
            name=name,
            uid=group["lws_uid"],
            annotations={"gpu-platform.dev/group-attempt": group["id"]},
        ),
    )
    client = SimpleNamespace(serving_group=lambda key: group if key == deployment else None)
    patch = seal_patch(objects.__getitem__, approval, client)
    assert [p["value"] for p in patch[:2]] == [slot_uid, "8"]
    slot["data"]["group.json"] = patch[2]["value"]
    with pytest.raises(ValueError, match="Unsealed"):
        read_slot(objects.__getitem__, approval)
    slot["immutable"] = True
    assert seal_patch(objects.__getitem__, approval, client) == []
    group["attempt_id"] = new()
    with pytest.raises(ValueError, match="AlreadyUsed"):
        seal_patch(objects.__getitem__, approval, client)
    slot["metadata"]["uid"] = new()
    with pytest.raises(ValueError, match="IdentityChanged"):
        read_slot(objects.__getitem__, approval)
