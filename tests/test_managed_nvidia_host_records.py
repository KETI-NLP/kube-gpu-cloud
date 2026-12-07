import json
from uuid import uuid4

import pytest
from gpu_platform_evidence import digest

from scripts import run_original_native_operator, runtime_node_identity
from scripts.runtime_host_input_records import MANAGED_NVIDIA, verify
from scripts.runtime_s1_publication import name, request


@pytest.mark.parametrize("change", [None, "boot", "runtime", "receipt", "uid", "extra"])
def test_managed_inputs_require_current_dispatch_and_device_inventory(monkeypatch, change):
    def uid():
        return str(uuid4())

    nodes = [
        dict(name=n, uid=uid(), architecture=a)
        for n, a in (("spark", "arm64"), ("worker", "amd64"))
    ]
    runtime = dict(
        nodes=nodes,
        namespace=dict(name="work", uid=uid()),
        scope_id=uid(),
        cluster_uid=uid(),
        gpu_resource="nvidia.com/gpu",
        runtime_class=dict(object=dict(name="nvidia", uid=uid()), handler="nvidia"),
    )
    placement = dict(runtime=runtime, deployment_id=uid())
    boots = {n["uid"]: uid() for n in nodes}
    attempts = {key: uid() for key in boots}
    intent, request_uid = request(placement, boots, attempts), uid()
    record = dict(
        kind="ConfigMap",
        metadata=dict(name=name(placement["deployment_id"]), namespace="system", uid=request_uid),
        data={"request.json": json.dumps(intent)},
    )
    ref = runtime["runtime_class"]["object"]
    objects = {
        "/api/v1/namespaces/system/configmaps/" + record["metadata"]["name"]: record,
        "/api/v1/namespaces/kube-system": {"metadata": {"uid": runtime["cluster_uid"]}},
        "/api/v1/namespaces/work": {"metadata": runtime["namespace"]},
        "/apis/node.k8s.io/v1/runtimeclasses/nvidia": dict(metadata=dict(ref), handler="nvidia"),
    }
    for n in nodes:
        objects["/api/v1/nodes/" + n["name"]] = dict(
            metadata=dict(n),
            spec={},
            status=dict(
                nodeInfo=dict(bootID=boots[n["uid"]], architecture=n["architecture"]),
                conditions=[dict(type="Ready", status="True")],
                allocatable={"nvidia.com/gpu": "1"},
                runtimeHandlers=[dict(name="nvidia")],
            ),
        )
    starts = {key: dict(attempt_id=attempt) for key, attempt in attempts.items()}
    monkeypatch.setattr(runtime_node_identity, "delivery_reports", lambda *args: {})
    monkeypatch.setattr(
        run_original_native_operator, "read_dispatched_node_starts", lambda *args: starts
    )
    bundle = dict(
        profile=MANAGED_NVIDIA,
        request=intent,
        request_uid=request_uid,
        placement=placement,
        delivery={"originalStart": {"requestUID": request_uid}, "startDelivery": {"plan": {}}},
        release="node-preparation",
        dispatch_job={},
        ca_sha256="a" * 64,
        start_hashes={key: digest(row) for key, row in starts.items()},
    )
    if change == "boot":
        objects["/api/v1/nodes/spark"]["status"]["nodeInfo"]["bootID"] = uid()
    if change == "runtime":
        objects["/api/v1/nodes/worker"]["status"]["runtimeHandlers"] = []
    if change == "receipt":
        starts[nodes[0]["uid"]]["attempt_id"] = uid()
    if change == "uid":
        objects["/apis/node.k8s.io/v1/runtimeclasses/nvidia"]["metadata"]["uid"] = uid()
    if change == "extra":
        bundle["physical_return_verified"] = True
    if change:
        with pytest.raises(ValueError):
            verify(bundle, intent, request_uid, "system", objects.__getitem__)
    else:
        assert verify(bundle, intent, request_uid, "system", objects.__getitem__) == digest(bundle)


def test_management_reads_keep_identity_and_fetch_each_observation(tmp_path, monkeypatch):
    import base64
    import hashlib
    import io
    import ssl
    from unittest.mock import Mock

    from cryptography.hazmat.primitives.serialization import Encoding

    from scripts import runtime_host_input_records as records
    from scripts.release_pilot_kubernetes_bundle import _certificate

    _, cert = _certificate("test-ca", ["test.invalid"], ca=True)
    ca = cert.public_bytes(Encoding.PEM)
    config = {
        "current-context": "original",
        "contexts": [{"name": "original", "context": {"cluster": "local", "user": "management"}}],
        "users": [{"name": "management", "user": {"token": "fixture"}}],
        "clusters": [
            {
                "name": "local",
                "cluster": {
                    "server": "https://kubernetes.default.svc:443",
                    "certificate-authority-data": base64.b64encode(ca).decode(),
                },
            }
        ],
    }
    path = tmp_path / "management.kubeconfig"
    path.write_text(json.dumps(config))
    http = Mock()
    make_connection = Mock(return_value=http)
    monkeypatch.setattr(records.http.client, "HTTPSConnection", make_connection)
    responses = []
    for code, content in [(200, b'{"id":1}'), (200, b'{"id":2}'), (302, b"")]:
        response = io.BytesIO(content)
        response.status = code
        responses.append(response)
    disconnected = records.http.client.RemoteDisconnected
    http.getresponse.side_effect = [
        responses[0],
        disconnected(),
        responses[1],
        responses[2],
        disconnected(),
        disconnected(),
    ]
    api = "/api/v1/namespaces/gpu-operator"
    with records.management_reads(path, hashlib.sha256(ca).hexdigest()) as get:
        args, kwargs = make_connection.call_args
        assert args == ("kubernetes.default.svc", 443)
        assert kwargs["context"].check_hostname
        assert kwargs["context"].verify_mode == ssl.CERT_REQUIRED
        assert get(api) == {"id": 1}
        assert get(api) == {"id": 2}
        with pytest.raises(ValueError):
            get(api)
        with pytest.raises(disconnected):
            get(api)
        with pytest.raises(ValueError):
            get("https://other.invalid/")

        def replace_projection_and_close():
            path.write_text("{}")
            raise disconnected()

        http.getresponse.side_effect = replace_projection_and_close
        with pytest.raises(ValueError):
            get(api)
    assert http.request.call_count == 7
    for call in http.request.call_args_list:
        assert call.args == ("GET", api)
        assert call.kwargs == {"headers": {"Authorization": "Bearer fixture"}}
    assert http.close.call_count == 5


@pytest.mark.parametrize(
    ("stamp", "matches"),
    [
        ("2026-12-02T09:22:56.973368Z", True),
        ("2026-12-02T18:22:56.973368+09:00", True),
        ("2026-12-02T09:22:56.973369Z", False),
        ("2026-12-02T09:22:56.973368", False),
    ],
)
def test_preparation_matches_the_approved_instant(stamp, matches):
    from scripts.runtime_host_input_records import check_managed_placement

    runtime = {
        "cluster_uid": str(uuid4()),
        "scope_id": str(uuid4()),
        "namespace": {"name": "work", "uid": str(uuid4())},
        "gpu_resource": "nvidia.com/gpu",
        "runtime_class": {"object": {"name": "nvidia", "uid": str(uuid4())}, "handler": "nvidia"},
        "issued_at": "2026-12-02T09:22:56.973368+00:00",
        "expires_at": "2026-12-02T10:14:27.359914+00:00",
    }
    approved = dict(runtime, issued_at=stamp, expires_at="2026-12-02T10:14:27.359914Z")
    if matches:
        check_managed_placement(runtime, approved)
        with pytest.raises(ValueError):
            check_managed_placement(runtime, dict(approved, namespace={"name": "other"}))
    else:
        with pytest.raises(ValueError):
            check_managed_placement(runtime, approved)
