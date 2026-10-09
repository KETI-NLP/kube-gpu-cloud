"""Private bootstrap/UID revocation of GET-only identity, not runtime authority."""

import copy
import json
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
from uuid import uuid4

import pytest
from gpu_platform_evidence import digest
from test_release_pilot_scope_operator import FakeProxy
from test_serving_scope_provisioning import FakeKubernetes

from scripts import scope_worker_identity as identity


@pytest.fixture
def env(tmp_path, monkeypatch):
    args = SimpleNamespace(
        directory=tmp_path / "owner",
        kubeconfig=tmp_path / "private-kubeconfig",
        namespace="product-pilot",
        namespace_uid=uuid4(),
        service_account_uid=uuid4(),
        deployment_uid=uuid4(),
        cluster_uid=uuid4(),
        subject="TEST://owner",
    )
    runtime = FakeKubernetes(args.cluster_uid)
    minimal = {
        "namespace": args.namespace,
        "namespace_uid": str(args.namespace_uid),
        "service_account_uid": str(args.service_account_uid),
        "deployment_uid": str(args.deployment_uid),
        "cluster_uid": str(args.cluster_uid),
        "token": str(uuid4()),
    }
    minimal["objects"] = identity.objects(minimal)
    paths = identity.paths(minimal)[0]
    for path, kind, uid in zip(
        paths,
        ("Namespace", "ServiceAccount", "Deployment"),
        (args.namespace_uid, args.service_account_uid, args.deployment_uid),
        strict=True,
    ):
        runtime.objects[path] = {"apiVersion": "v1", "kind": kind, "metadata": {"uid": str(uid)}}
    runtime.objects[paths[2]]["spec"] = {
        "replicas": 1,
        "template": {"spec": {"serviceAccountName": identity.owner.WORKER_SERVICE_ACCOUNT}},
    }
    proxies = []

    def proxy(kubeconfig, subject, allowed):
        result = FakeProxy(runtime, subject, allowed)
        proxies.append(result)
        return result

    monkeypatch.setattr(identity.owner, "KubectlProxyAPI", proxy)
    return SimpleNamespace(
        args=args, runtime=runtime, paths=paths, proxies=proxies, minimal=minimal
    )


def prepared(env):
    result = identity.prepare(env.args)
    assert result["cluster_mutation_performed"] is False
    return identity.read_plan(env.args.directory)


def test_policy_is_only_named_cluster_get_and_fixed_single_sa(env):
    role, binding = identity.objects(env.minimal)
    assert role["rules"] == [
        {
            "apiGroups": [""],
            "resources": ["namespaces"],
            "resourceNames": ["kube-system"],
            "verbs": ["get"],
        }
    ]
    assert binding["subjects"] == [
        {
            "kind": "ServiceAccount",
            "name": identity.owner.WORKER_SERVICE_ACCOUNT,
            "namespace": env.args.namespace,
        }
    ]
    assert "aggregationRule" not in role and "*" not in json.dumps([role, binding])


def test_prepare_install_verify_reopen_are_private_and_no_duplicate_grants(env):
    value = prepared(env)
    original = (env.args.directory / identity.PLAN).read_bytes()
    result = identity.execute(env.args)
    assert result["POST"] == 2 and result["DELETE"] == 0
    assert result["native_or_GPU_or_execution_or_accounting_authority"] is False
    assert identity.verify(env.args)["current_authorization_verified"] is False
    receipt = (env.args.directory / identity.RECEIPT).read_bytes()
    assert identity.execute(env.args)["POST"] == 0
    assert env.runtime.post_number == 2
    assert (env.args.directory / identity.PLAN).read_bytes() == original
    assert (env.args.directory / identity.RECEIPT).read_bytes() == receipt
    assert env.args.directory.stat().st_mode & 0o777 == 0o700
    assert all(p.stat().st_mode & 0o777 == 0o600 for p in env.args.directory.iterdir())
    assert len(value["objects"]) == 2


@pytest.mark.parametrize(
    "mutation",
    [
        "namespace_uid",
        "account_uid",
        "deployment_uid",
        "deployment_spec",
        "account_name",
        "cluster_uid",
        "deleting",
    ],
)
def test_current_identity_changes_stop_before_first_write(env, mutation):
    prepared(env)
    if mutation.endswith("uid") and mutation != "cluster_uid":
        i = {"namespace_uid": 0, "account_uid": 1, "deployment_uid": 2}[mutation]
        env.runtime.objects[env.paths[i]]["metadata"]["uid"] = str(uuid4())
    elif mutation == "cluster_uid":
        env.runtime.cluster_uid = str(uuid4())
    elif mutation == "deployment_spec":
        env.runtime.objects[env.paths[2]]["spec"]["replicas"] = 2
    elif mutation == "account_name":
        env.runtime.objects[env.paths[2]]["spec"]["template"]["spec"]["serviceAccountName"] = (
            "other"
        )
    else:
        env.runtime.objects[env.paths[0]]["metadata"]["deletionTimestamp"] = "now"
    with pytest.raises(ValueError, match="Identity(Worker|Cluster)Changed"):
        identity.execute(env.args)
    assert env.runtime.post_number == 0 and not (env.args.directory / identity.RECEIPT).exists()


@pytest.mark.parametrize("field", ["rules", "subjects", "roleRef", "token"])
def test_rehashed_plan_cannot_substitute_policy_or_ownership(env, field):
    value = prepared(env)
    if field == "rules":
        value["objects"][0]["rules"][0]["verbs"].append("create")
    elif field == "subjects":
        value["objects"][1]["subjects"][0]["name"] = "other"
    elif field == "roleRef":
        value["objects"][1]["roleRef"]["name"] = "cluster-admin"
    else:
        value["token"] = str(uuid4())
    value["sha256"] = digest({k: v for k, v in value.items() if k != "sha256"})
    (env.args.directory / identity.PLAN).write_text(json.dumps(value))
    with pytest.raises(ValueError, match="IdentityPlanInvalid"):
        identity.execute(env.args)
    assert env.runtime.post_number == 0


def test_create_response_loss_restarts_adopt_only_original_nonce_exact_body(env):
    value = prepared(env)
    env.runtime.lose_create = {1, 2}
    for _ in range(2):
        with pytest.raises(TimeoutError):
            identity.execute(env.args)
    observed = {
        path: env.runtime.objects[path]["metadata"]["uid"] for _, path in identity.paths(value)[1]
    }
    result = identity.execute(env.args)
    assert env.runtime.post_number == 2 and result["POST"] == 0
    assert {v["path"]: v["uid"] for v in result["grants"]} == observed


@pytest.mark.parametrize("drift", ["nonce", "rule", "aggregation"])
def test_lost_response_conflicting_body_cannot_be_adopted(env, drift):
    value = prepared(env)
    env.runtime.lose_create = {1}
    with pytest.raises(TimeoutError):
        identity.execute(env.args)
    row = env.runtime.objects[identity.paths(value)[1][0][1]]
    if drift == "nonce":
        row["metadata"]["annotations"]["gpu-platform.dev/identity-install-token"] = str(uuid4())
    elif drift == "rule":
        row["rules"][0]["verbs"].append("delete")
    else:
        row["aggregationRule"] = {"clusterRoleSelectors": []}
    with pytest.raises(ValueError, match="OwnershipChanged"):
        identity.execute(env.args)
    assert env.runtime.post_number == 1


def test_original_uid_pin_prevents_recreation_after_partial_install(env):
    value = prepared(env)
    env.runtime.reject_post = 2
    with pytest.raises(ValueError, match="Unavailable"):
        identity.execute(env.args)
    del env.runtime.objects[identity.paths(value)[1][0][1]]
    with pytest.raises(ValueError, match="UIDChanged"):
        identity.execute(env.args)
    assert env.runtime.post_number == 2


def test_receipt_verify_is_read_only_and_missing_pin_is_not_reconstructed(env):
    prepared(env)
    identity.execute(env.args)
    (env.args.directory / "grant-0.json").unlink()
    with pytest.raises(ValueError, match="ExactArtifactPrivateFileRequired"):
        identity.verify(env.args)
    assert not (env.args.directory / "grant-0.json").exists()


def test_uid_replacement_is_not_deleted_or_adopted(env):
    value = prepared(env)
    identity.execute(env.args)
    path = identity.paths(value)[1][1][1]
    env.runtime.objects[path]["metadata"]["uid"] = str(uuid4())
    with pytest.raises(ValueError, match="UIDChanged"):
        identity.revoke(env.args)
    assert not [c for c in env.runtime.calls if c[0] == "DELETE"]


def test_revoke_original_uids_even_after_policy_drift_and_no_resurrection(env):
    value = prepared(env)
    identity.execute(env.args)
    env.runtime.objects[identity.paths(value)[1][0][1]]["rules"][0]["verbs"].append("delete")
    assert identity.revoke(env.args)["RBAC_absent"] is True
    assert identity.revoke(env.args)["RBAC_absent"] is True
    with pytest.raises(ValueError, match="Revoked"):
        identity.execute(env.args)
    assert all("POST" not in methods for methods in env.proxies[-1].allowed.values())
    assert env.runtime.post_number == 2


def test_revoke_delete_response_loss_restart_preserves_receipt_and_original_uid(env):
    value = prepared(env)
    result = identity.execute(env.args)
    receipt = (env.args.directory / identity.RECEIPT).read_bytes()
    expected = {v["path"]: v["uid"] for v in result["grants"]}
    env.runtime.lose_delete = set(expected)
    for _ in range(2):
        with pytest.raises(TimeoutError):
            identity.revoke(env.args)
    assert identity.revoke(env.args)["RBAC_absent"] is True
    assert (env.args.directory / identity.RECEIPT).read_bytes() == receipt
    calls = [c for c in env.runtime.calls if c[0] == "DELETE"]
    assert len(calls) == 2 and all(c[2] == expected[c[1]] for c in calls)
    assert env.runtime.post_number == 2 and len(value["objects"]) == 2


def test_preexisting_grant_is_not_taken_over(env):
    desired = copy.deepcopy(env.minimal["objects"][0])
    collection = identity.paths(env.minimal)[1][0][0]
    env.runtime.post(collection, desired)
    with pytest.raises(ValueError, match="AlreadyExists"):
        identity.prepare(env.args)
    assert not env.args.directory.exists()


def test_concurrent_prepare_only_one_private_plan_no_cluster_writes(env):
    def call():
        try:
            return identity.prepare(env.args)
        except ValueError as error:
            return error

    with ThreadPoolExecutor(max_workers=2) as pool:
        result = list(pool.map(lambda _: call(), range(2)))
    assert sum(type(v) is dict for v in result) == 1 and env.runtime.post_number == 0
    identity.read_plan(env.args.directory)
