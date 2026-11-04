"""Only bounded named metadata GETs; rendering never installs authority."""

import copy
import json
from uuid import uuid4

import pytest

from scripts.render_incident_identity_reads import CONTRACT, plan, render


@pytest.fixture
def scope():
    return dict(
        contract=CONTRACT,
        incident_id=str(uuid4()),
        cluster_uid=str(uuid4()),
        product_namespace=dict(name="product", uid=str(uuid4())),
        execution_namespace=dict(name="execution", uid=str(uuid4())),
        service_account=dict(name="gpu-platform-route", uid=str(uuid4())),
        nodes=[dict(name=n, uid=str(uuid4())) for n in ("worker-b", "worker-a")],
    )


def test_exact_get_only_roles_and_subject_no_execution_or_secret_authority(scope):
    value = plan(scope)
    role, binding = value["document"]["items"]
    assert role["kind"] == "ClusterRole" and binding["kind"] == "ClusterRoleBinding"
    assert role["rules"] == [
        dict(
            apiGroups=[""],
            resources=["namespaces"],
            resourceNames=["execution", "kube-system"],
            verbs=["get"],
        ),
        dict(
            apiGroups=[""],
            resources=["nodes"],
            resourceNames=["worker-a", "worker-b"],
            verbs=["get"],
        ),
    ]
    assert binding["subjects"] == [
        dict(kind="ServiceAccount", name="gpu-platform-route", namespace="product")
    ]
    assert binding["roleRef"]["name"] == role["metadata"]["name"]
    assert value["current_UID_recheck_required"] and value["GET_only"]
    assert not value["actual_apply_performed"] and not value["source_or_financial_authority"]
    assert plan({**scope, "nodes": list(reversed(scope["nodes"]))}) == value


@pytest.mark.parametrize(
    "field",
    [
        "cluster_uid",
        "incident_id",
        "product_namespace",
        "execution_namespace",
        "service_account",
        "nodes",
    ],
)
def test_each_UID_change_owns_a_distinct_role_and_never_adopts_old_binding(scope, field):
    original = plan(scope)
    changed = copy.deepcopy(scope)
    if field in {"cluster_uid", "incident_id"}:
        changed[field] = str(uuid4())
    elif field == "nodes":
        changed[field][0]["uid"] = str(uuid4())
    else:
        changed[field]["uid"] = str(uuid4())
    assert (
        plan(changed)["document"]["items"][0]["metadata"]["name"]
        != original["document"]["items"][0]["metadata"]["name"]
    )


@pytest.mark.parametrize(
    "fault",
    [
        "extra",
        "wildcard",
        "duplicate-name",
        "duplicate-uid",
        "empty",
        "many",
        "reserved",
        "bad-uid",
        "node-extra",
    ],
)
def test_unbounded_ambiguous_or_authority_bearing_scope_is_rejected(scope, fault):
    if fault == "extra":
        scope["fencing_verified"] = True
    elif fault == "wildcard":
        scope["nodes"][0]["name"] = "*"
    elif fault.startswith("duplicate-"):
        field = fault.removeprefix("duplicate-")
        scope["nodes"][1][field] = scope["nodes"][0][field]
    elif fault == "empty":
        scope["nodes"] = []
    elif fault == "many":
        scope["nodes"] = [dict(name="node-" + str(i), uid=str(uuid4())) for i in range(17)]
    elif fault == "reserved":
        scope["execution_namespace"]["name"] = "kube-system"
    elif fault == "bad-uid":
        scope["service_account"]["uid"] = "invalid"
    else:
        scope["nodes"][0]["role"] = "admin"
    with pytest.raises((ValueError, TypeError)):
        plan(scope)


def test_render_create_only_private_output_preserves_spec(scope, tmp_path):
    spec = tmp_path / "scope.json"
    raw = json.dumps(scope).encode()
    spec.write_bytes(raw)
    spec.chmod(0o600)
    output = tmp_path / "rendered"
    receipt = render(spec, output)
    assert not receipt["actual_apply_performed"]
    assert spec.read_bytes() == raw and output.stat().st_mode & 0o777 == 0o700
    assert (output / "identity-rbac.json").stat().st_mode & 0o777 == 0o600
    before = (output / "identity-rbac.json").read_bytes()
    with pytest.raises(FileExistsError):
        render(spec, output)
    assert (output / "identity-rbac.json").read_bytes() == before
