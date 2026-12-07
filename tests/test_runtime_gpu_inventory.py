from copy import deepcopy
from uuid import uuid4

import pytest

from scripts.runtime_gpu_inventory import inventory


@pytest.fixture
def advertisement():
    pin = {"slice": "node-slice", "slice_uid": str(uuid4()), "uuid": "GPU-" + str(uuid4())}
    node = {"metadata": {"name": "worker", "uid": str(uuid4())}, "status": {"allocatable": {}}}
    owner = dict(node["metadata"], apiVersion="v1", kind="Node", controller=True)
    return (
        node,
        pin,
        {
            "metadata": {"name": pin["slice"], "uid": pin["slice_uid"], "ownerReferences": [owner]},
            "spec": {
                "nodeName": "worker",
                "driver": "gpu.nvidia.com",
                "pool": {"name": "worker", "resourceSliceCount": 1},
                "devices": [
                    {"attributes": {"uuid": {"string": pin["uuid"]}, "type": {"string": "gpu"}}}
                ],
            },
        },
    )


@pytest.mark.parametrize("change", ["", "owner", "recreated", "multiple", "wrong-gpu", "scalar"])
def test_dra_inventory(advertisement, change):
    node, pin, obj = advertisement
    if change == "owner":
        obj["metadata"]["ownerReferences"][0]["uid"] = str(uuid4())
    if change == "recreated":
        obj["metadata"]["uid"] = str(uuid4())
    if change == "multiple":
        obj["spec"]["devices"].append(deepcopy(obj["spec"]["devices"][0]))
    if change == "wrong-gpu":
        obj["spec"]["devices"][0]["attributes"]["uuid"]["string"] = "GPU-" + str(uuid4())
    if change == "scalar":
        node["status"]["allocatable"]["nvidia.com/gpu"] = "1"

    def get(path):
        assert path == "/apis/resource.k8s.io/v1/resourceslices/" + pin["slice"]
        return obj

    if change:
        with pytest.raises(ValueError):
            inventory(get, node, True, pin)
    else:
        assert inventory(get, node, True, pin) == {"dra_inventory": pin}


@pytest.mark.parametrize("uses_dra", [True, False])
def test_preparation_bundle_preserves_reviewed_inventory(monkeypatch, advertisement, uses_dra):
    from scripts import (
        prepare_runtime_host_records,
        run_original_native_operator,
        runtime_node_identity,
    )

    node, pin, _ = advertisement
    delivery = dict(
        deploymentID="id",
        s1Attempts={},
        image="image",
        startDelivery={"plan": {}},
        originalStart={},
    )
    if uses_dra:
        delivery["draInventory"] = {node["metadata"]["name"]: pin}
    plan = {"system_namespace": "system", "request": {}, "request_uid": "uid"}
    monkeypatch.setattr(runtime_node_identity, "delivery_reports", lambda *args: {})
    monkeypatch.setattr(
        run_original_native_operator, "read_dispatched_node_starts", lambda *args: {}
    )
    monkeypatch.setattr(
        prepare_runtime_host_records, "publish_bundle", lambda plan, bundle, query: bundle
    )
    bundle = prepare_runtime_host_records.publish_nvidia(
        plan, {}, delivery, "release", {}, lambda _: b'{"data":{"ca.crt":"test-ca"}}'
    )
    assert bundle["delivery"] == delivery
