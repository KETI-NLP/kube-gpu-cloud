import base64
import json
from uuid import uuid4

import pytest
from gpu_platform.entrypoints.deployment_config import SCHEMA_VERSION

from scripts.update_release_pilot_secret import prepare


def encoded(value):
    if not isinstance(value, bytes):
        value = value.encode()
    return base64.b64encode(value).decode()


def config(*, release="old", oidc="old", api="old", schema_version=SCHEMA_VERSION):
    return {
        "contract": "gpu-platform-pilot-deployment/v1",
        "schema_version": schema_version,
        "deployment_id": str(uuid4()),
        "release": {"value": release},
        "oidc": {"value": oidc},
        "api_tls": {"value": api},
        "database": {"ca_sha256": "a" * 64},
    }


def objects():
    namespace = "pilot"
    uid = str(uuid4())
    old = config()
    new = config(release="new", oidc="new", api="new")
    current = {
        "apiVersion": "v1",
        "kind": "Secret",
        "metadata": {
            "name": "gpu-platform-private-inputs",
            "namespace": namespace,
            "uid": uid,
            "resourceVersion": "42",
        },
        "type": "Opaque",
        "data": {
            "config.json": encoded(json.dumps(old)),
            "release.json": encoded("old-release"),
            "db-ca.pem": encoded("old-db-ca"),
            "api.crt": encoded("old-api-cert"),
            "api.key": encoded("old-api-key"),
            "migration.dsn": encoded("old-dsn"),
            "cursor.secret": encoded("old-cursor"),
            "route.token": encoded("static-token"),
        },
    }
    candidate = {
        "data": {
            "config.json": encoded(json.dumps(new)),
            "release.json": encoded("new-release"),
            "oidc-ca.pem": encoded("new-oidc-ca"),
            "api-ca.pem": encoded("new-api-ca"),
            "api.crt": encoded("new-api-cert"),
            "api.key": encoded("new-api-key"),
        }
    }
    return current, candidate, namespace, uid


def test_prepare_replaces_only_auth_release_tls_and_removes_static_route_token():
    current, candidate, namespace, uid = objects()
    request, summary = prepare(current, candidate, namespace, uid)
    data = request["data"]
    merged = json.loads(base64.b64decode(data["config.json"]))
    assert (
        merged["deployment_id"]
        == json.loads(base64.b64decode(current["data"]["config.json"]))["deployment_id"]
    )
    assert [merged[key]["value"] for key in ("release", "oidc", "api_tls")] == [
        "new",
        "new",
        "new",
    ]
    assert data["db-ca.pem"] == current["data"]["db-ca.pem"]
    assert data["migration.dsn"] == current["data"]["migration.dsn"]
    assert data["cursor.secret"] == current["data"]["cursor.secret"]
    assert merged["schema_version"] == SCHEMA_VERSION
    assert "route.token" not in data
    assert summary["database_ca_preserved"] is True
    assert summary["dsn_values_preserved"] is True
    assert summary["cursor_preserved"] is True
    assert summary["static_route_token_absent"] is True


def test_prepare_rejects_secret_uid_change_and_implicit_schema_upgrade():
    current, candidate, namespace, _ = objects()
    with pytest.raises(ValueError, match="identity changed"):
        prepare(current, candidate, namespace, str(uuid4()))
    for current_schema, candidate_schema in ((61, 62), (62, 61), (61, 61)):
        current, candidate, namespace, uid = objects()
        for obj, version in ((current, current_schema), (candidate, candidate_schema)):
            value = json.loads(base64.b64decode(obj["data"]["config.json"]))
            value["schema_version"] = version
            obj["data"]["config.json"] = encoded(json.dumps(value))
        with pytest.raises(ValueError, match="config contract changed"):
            prepare(current, candidate, namespace, uid)


@pytest.mark.parametrize("schema_version", [61, 62, 63, 64, 65, SCHEMA_VERSION + 1])
def test_prepare_rejects_matching_noncurrent_schema_without_migration(schema_version):
    current, candidate, namespace, uid = objects()
    for obj in (current, candidate):
        value = json.loads(base64.b64decode(obj["data"]["config.json"]))
        value["schema_version"] = schema_version
        obj["data"]["config.json"] = encoded(json.dumps(value))
    with pytest.raises(ValueError, match="config contract changed"):
        prepare(current, candidate, namespace, uid)
