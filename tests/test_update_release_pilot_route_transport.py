import base64
import json
from uuid import uuid4

import pytest

from scripts.update_release_pilot_route_transport import prepare


def encoded(value):
    if not isinstance(value, bytes):
        value = value.encode()
    return base64.b64encode(value).decode()


@pytest.fixture
def objects(tmp_path):
    from scripts.release_pilot_kubernetes_bundle import _signed_server_certificate

    ca, _, _ = _signed_server_certificate("kubernetes.default.svc", ["kubernetes.default.svc"])
    namespace = "pilot"
    secret_uid = str(uuid4())
    cluster_uid = str(uuid4())
    catalog = {
        "contract": "user-serving-transports-v1",
        "clusters": [
            {
                "cluster_uid": cluster_uid,
                "server": "https://kubernetes.default.svc",
                "ca_file": "/runtime/cluster-ca.pem",
                "ca_sha256": "0" * 64,
                "token_file": "/runtime/route.token",
            }
        ],
    }
    scope = {
        "contract": "serving-scope-provisioner-v1",
        "cluster_uid": cluster_uid,
        "server": "https://kubernetes.default.svc",
        "ca_file": "/runtime/cluster-ca.pem",
        "ca_sha256": "0" * 64,
        "token_file": "/runtime/route.token",
    }
    current = {
        "apiVersion": "v1",
        "kind": "Secret",
        "metadata": {
            "name": "gpu-platform-private-inputs",
            "namespace": namespace,
            "uid": secret_uid,
            "resourceVersion": "42",
        },
        "type": "Opaque",
        "data": {
            "cluster-ca.pem": encoded("old-cluster-ca"),
            "db-ca.pem": encoded("db-ca"),
            "oidc-ca.pem": encoded("oidc-ca"),
            "release.json": encoded("release"),
            "api.crt": encoded("api-cert"),
            "api.key": encoded("api-key"),
            "api.dsn": encoded("dsn"),
            "cursor.secret": encoded("cursor"),
            "serving-catalog.json": encoded(json.dumps(catalog)),
            "scope-provisioner.json": encoded(json.dumps(scope)),
        },
    }
    return current, ca, namespace, secret_uid, cluster_uid


def test_prepare_changes_only_route_ca_and_descriptors(objects):
    current, ca, namespace, secret_uid, cluster_uid = objects
    request, summary = prepare(current, ca, namespace, secret_uid, cluster_uid)
    data = request["data"]
    catalog = json.loads(base64.b64decode(data["serving-catalog.json"]))
    scope = json.loads(base64.b64decode(data["scope-provisioner.json"]))
    assert base64.b64decode(data["cluster-ca.pem"]) == ca
    assert catalog["clusters"][0]["ca_sha256"] == summary["route_ca_sha256"]
    assert scope["ca_sha256"] == summary["route_ca_sha256"]
    assert summary["changed_keys"] == [
        "cluster-ca.pem",
        "scope-provisioner.json",
        "serving-catalog.json",
    ]
    assert summary["all_other_secret_values_preserved"] is True
    assert summary["database_ca_preserved"] is True
    assert summary["dsn_values_preserved"] is True
    assert summary["oidc_inputs_preserved"] is True


def test_prepare_rejects_identity_and_transport_drift(objects):
    current, ca, namespace, secret_uid, cluster_uid = objects
    with pytest.raises(ValueError, match="identity changed"):
        prepare(current, ca, namespace, str(uuid4()), cluster_uid)
    current["data"]["serving-catalog.json"] = encoded(json.dumps({"contract": "changed"}))
    with pytest.raises(ValueError, match="catalog changed"):
        prepare(current, ca, namespace, secret_uid, cluster_uid)
