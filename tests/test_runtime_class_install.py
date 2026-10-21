"""TEST cluster metadata only; not actual node-handler/allocation/fence proof."""

import copy
import json
import os
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from types import SimpleNamespace
from uuid import uuid4

import pytest
from gpu_platform_evidence import digest
from test_release_pilot_scope_operator import FakeProxy
from test_serving_scope_provisioning import FakeKubernetes

from scripts import runtime_class_install as install


@pytest.fixture
def env(tmp_path, monkeypatch):
    tmp_path.chmod(0o700)
    values = {
        "cluster_uid": str(uuid4()),
        "product_namespace": {"name": "product-pilot", "uid": str(uuid4())},
        "nodes": [
            {"name": name, "uid": str(uuid4()), "boot_id": str(uuid4()), "architecture": arch}
            for name, arch in [("gpu-a", "amd64"), ("gpu-b", "arm64")]
        ],
    }
    install.identity.save(tmp_path, "input.json", values)
    args = SimpleNamespace(
        directory=tmp_path / "install",
        input_file=tmp_path / "input.json",
        kubeconfig=tmp_path / "kubeconfig",
        subject="TEST://owner",
    )
    runtime = FakeKubernetes(values["cluster_uid"])
    ns = values["product_namespace"]
    runtime.objects["/api/v1/namespaces/" + ns["name"]] = {"metadata": {"uid": ns["uid"]}}
    for node in values["nodes"]:
        runtime.objects["/api/v1/nodes/" + node["name"]] = {
            "metadata": {
                "uid": node["uid"],
                "labels": {"kubernetes.io/arch": node["architecture"], "kubernetes.io/os": "linux"},
            },
            "status": {
                "nodeInfo": {"bootID": node["boot_id"]},
                "conditions": [{"type": "Ready", "status": "True"}],
            },
        }
    proxies = []

    def proxy(kubeconfig, subject, allowed):
        result = FakeProxy(runtime, subject, allowed)
        result.kubeconfig_fd = 42
        proxies.append(result)
        return result

    monkeypatch.setattr(install.owner, "KubectlProxyAPI", proxy)
    monkeypatch.setattr(install.owner, "_whoami", lambda fd, subject: subject)
    return SimpleNamespace(args=args, runtime=runtime, values=values, proxies=proxies)


def prepare(env):
    assert install.prepare(env.args)["cluster_mutation_performed"] is False
    return install.plan(env.args.directory)


def test_metadata_install_reopen_and_verify_never_claim_handler_GPU_or_authority(env):
    plan = prepare(env)
    assert plan["object"]["handler"] == install.NAME
    assert "scheduling" not in plan["object"] and "overhead" not in plan["object"]
    first = install.execute(env.args)
    assert first["POST"] == 1 and first["DELETE"] == 0
    assert (
        not first["node_handler_verified"] and not first["execution_or_GPU_or_accounting_authority"]
    )
    original = {p.name: p.read_bytes() for p in env.args.directory.iterdir()}
    assert install.execute(env.args)["POST"] == 0
    assert env.runtime.post_number == 1
    assert {p.name: p.read_bytes() for p in env.args.directory.iterdir()} == original
    assert all(p.stat().st_mode & 0o777 == 0o600 for p in env.args.directory.iterdir())
    assert not install.verify(env.args)["current_authorization_verified"]
    assert all(not path.startswith("/apis/apps/") for path in env.proxies[-1].allowed)


@pytest.mark.parametrize(
    "change",
    [
        "cluster",
        "product",
        "node_uid",
        "boot",
        "architecture",
        "os",
        "ready",
        "cordon",
        "deleting",
        "subject",
    ],
)
def test_changed_current_input_prevents_first_POST(env, monkeypatch, change):
    prepare(env)
    node = env.runtime.objects["/api/v1/nodes/gpu-a"]
    if change == "cluster":
        env.runtime.cluster_uid = str(uuid4())
    elif change == "product":
        env.runtime.objects["/api/v1/namespaces/product-pilot"]["metadata"]["uid"] = str(uuid4())
    elif change == "node_uid":
        node["metadata"]["uid"] = str(uuid4())
    elif change == "boot":
        node["status"]["nodeInfo"]["bootID"] = str(uuid4())
    elif change in {"architecture", "os"}:
        node["metadata"]["labels"][
            "kubernetes.io/" + ("arch" if change == "architecture" else "os")
        ] = "other"
    elif change == "ready":
        node["status"]["conditions"][0]["status"] = "False"
    elif change == "cordon":
        node["spec"] = {"unschedulable": True}
    elif change == "deleting":
        node["metadata"]["deletionTimestamp"] = "now"
    else:
        monkeypatch.setattr(install.owner, "_whoami", lambda fd, subject: "TEST://revoked")
    with pytest.raises(ValueError):
        install.execute(env.args)
    assert env.runtime.post_number == 0
    assert not (env.args.directory / install.INTENT).exists()


def test_change_while_absence_GET_is_rechecked_before_intent_and_POST(env, monkeypatch):
    prepare(env)
    original = env.runtime.get

    def get(path):
        result = original(path)
        if path == install.OBJECT:
            env.runtime.objects["/api/v1/nodes/gpu-a"]["status"]["nodeInfo"]["bootID"] = str(
                uuid4()
            )
        return result

    monkeypatch.setattr(env.runtime, "get", get)
    with pytest.raises(ValueError, match="RuntimeClassNodeChanged"):
        install.execute(env.args)
    assert env.runtime.post_number == 0 and not (env.args.directory / install.INTENT).exists()


def test_lost_POST_response_reopens_only_same_original_nonce_UID_without_POST(env):
    prepare(env)
    env.runtime.lose_create = {1}
    with pytest.raises(TimeoutError):
        install.execute(env.args)
    assert (env.args.directory / install.INTENT).exists() and not (
        env.args.directory / install.PIN
    ).exists()
    result = install.execute(env.args)
    assert result["POST"] == 0 and env.runtime.post_number == 1


@pytest.mark.parametrize("action", [install.execute, install.revoke])
def test_unconfirmed_CREATE_with_corrupt_intent_never_pins_or_deletes(env, action):
    prepare(env)
    env.runtime.lose_create = {1}
    with pytest.raises(TimeoutError):
        install.execute(env.args)
    (env.args.directory / install.INTENT).write_text(json.dumps({"plan_sha256": "wrong"}))
    with pytest.raises(ValueError, match="RuntimeClassIntentInvalid"):
        action(env.args)
    assert not (env.args.directory / install.PIN).exists()
    assert env.runtime.post_number == 1 and not any(c[0] == "DELETE" for c in env.runtime.calls)


def test_intent_without_observed_object_is_unknown_and_never_reposts(env, monkeypatch):
    prepare(env)

    def post(path, body):
        raise TimeoutError("unconfirmed transport")

    monkeypatch.setattr(env.runtime, "post", post)
    with pytest.raises(TimeoutError):
        install.execute(env.args)
    with pytest.raises(ValueError, match="RuntimeClassCreateOutcomeUnknown"):
        install.execute(env.args)
    assert not (env.args.directory / install.RECEIPT).exists()


@pytest.mark.parametrize("change", ["uid", "nonce", "handler", "scheduling", "overhead", "deleted"])
def test_reopen_never_adopts_replacement_or_changed_selector(env, change):
    prepare(env)
    install.execute(env.args)
    row = env.runtime.objects[install.OBJECT]
    if change == "uid":
        row["metadata"]["uid"] = str(uuid4())
    elif change == "nonce":
        row["metadata"]["annotations"]["gpu-platform.dev/runtime-class-install-token"] = str(
            uuid4()
        )
    elif change == "handler":
        row["handler"] = "nvidia"
    elif change in {"scheduling", "overhead"}:
        row[change] = {"unexpected": "value"}
    else:
        del env.runtime.objects[install.OBJECT]
    with pytest.raises(ValueError):
        install.execute(env.args)
    assert env.runtime.post_number == 1


def test_sixteen_competing_executors_issue_only_one_POST_and_keep_original_records(env):
    prepare(env)
    with ThreadPoolExecutor(max_workers=16) as pool:
        results = list(pool.map(lambda _: install.execute(env.args), range(16)))
    assert sum(r["POST"] for r in results) == 1 and env.runtime.post_number == 1
    assert len({r["uid"] for r in results}) == 1


def test_contender_can_lock_original_inode_before_creator_writes_sentinel(env, monkeypatch):
    prepare(env)
    path = env.args.directory / "runtime-class.lock"
    created, resume = Event(), Event()
    original_open = os.open

    def paused_open(candidate, flags, *args, **kwargs):
        descriptor = original_open(candidate, flags, *args, **kwargs)
        if candidate == path and flags & os.O_EXCL:
            created.set()
            if not resume.wait(10):
                os.close(descriptor)
                raise AssertionError("TEST lock creator was not resumed")
        return descriptor

    monkeypatch.setattr(install.owner.os, "open", paused_open)
    with ThreadPoolExecutor(max_workers=2) as pool:
        creator = pool.submit(install.execute, env.args)
        try:
            assert created.wait(10)
            assert path.stat().st_size == 0
            contender = pool.submit(install.execute, env.args)
            first = contender.result(timeout=10)
        finally:
            resume.set()
        second = creator.result(timeout=10)
    assert sum(row["POST"] for row in (first, second)) == env.runtime.post_number == 1
    assert first["uid"] == second["uid"]
    assert path.read_bytes() == b"{}\n"
    records = {p.name: p.read_bytes() for p in env.args.directory.iterdir()}
    assert install.execute(env.args)["POST"] == 0
    assert {p.name: p.read_bytes() for p in env.args.directory.iterdir()} == records


def test_empty_lock_is_not_an_empty_authoritative_record(env):
    prepare(env)
    path = env.args.directory / "runtime-class.lock"
    path.touch(mode=0o600)
    with pytest.raises(ValueError, match="ExactArtifactPrivateFileRequired"):
        install.owner.read_private(path, maximum=64)
    result = install.execute(env.args)
    assert result["POST"] == env.runtime.post_number == 1
    assert path.read_bytes() == b""
    assert install.execute(env.args)["POST"] == 0


@pytest.mark.parametrize("change", ["mode", "symlink", "hardlink", "oversized", "parent_mode"])
def test_lock_sentinel_keeps_owner_private_file_guards(env, change):
    prepare(env)
    path = env.args.directory / "runtime-class.lock"
    path.write_bytes(b"{}\n")
    path.chmod(0o600)
    if change == "mode":
        path.chmod(0o644)
    elif change == "symlink":
        target = env.args.directory / "foreign-lock"
        path.rename(target)
        path.symlink_to(target)
    elif change == "hardlink":
        os.link(path, env.args.directory / "lock-alias")
    elif change == "oversized":
        path.write_bytes(b"x" * 65)
    else:
        env.args.directory.chmod(0o755)
    with pytest.raises(ValueError):
        install.execute(env.args)
    assert env.runtime.post_number == 0
    assert not (env.args.directory / install.INTENT).exists()


def test_revoke_original_UID_does_not_require_new_boot_or_live_product(env):
    prepare(env)
    result = install.execute(env.args)
    del env.runtime.objects["/api/v1/nodes/gpu-a"]
    del env.runtime.objects["/api/v1/namespaces/product-pilot"]
    env.runtime.objects[install.OBJECT]["handler"] = "altered"
    revoked = install.revoke(env.args)
    assert revoked["selector_absent"] and not revoked["GPU_physical_return_or_accounting_authority"]
    assert ("DELETE", install.OBJECT, result["uid"]) in env.runtime.calls
    assert install.revoke(env.args) == revoked
    with pytest.raises(ValueError, match="RuntimeClassRevoked"):
        install.execute(env.args)


def test_revoke_refuses_replacement_UID(env):
    prepare(env)
    install.execute(env.args)
    env.runtime.objects[install.OBJECT]["metadata"]["uid"] = str(uuid4())
    with pytest.raises(ValueError, match="RuntimeClassUIDChanged"):
        install.revoke(env.args)
    assert not any(call[0] == "DELETE" for call in env.runtime.calls)


def test_revoke_can_resolve_lost_CREATE_response_with_original_nonce_only(env):
    prepare(env)
    env.runtime.lose_create = {1}
    with pytest.raises(TimeoutError):
        install.execute(env.args)
    assert install.revoke(env.args)["selector_absent"]


def test_lost_DELETE_response_reopens_without_repeated_DELETE(env):
    prepare(env)
    install.execute(env.args)
    env.runtime.lose_delete = {install.OBJECT}
    with pytest.raises(TimeoutError):
        install.revoke(env.args)
    assert install.revoke(env.args)["selector_absent"]
    assert len([r for r in env.runtime.calls if r[0] == "DELETE"]) == 1


def test_lost_CREATE_then_lost_DELETE_retains_UID_before_cleanup_effect(env):
    prepare(env)
    env.runtime.lose_create = {1}
    with pytest.raises(TimeoutError):
        install.execute(env.args)
    original = copy.deepcopy(env.runtime.objects[install.OBJECT])
    env.runtime.lose_delete = {install.OBJECT}
    with pytest.raises(TimeoutError):
        install.revoke(env.args)
    assert install.read(env.args.directory, install.PIN)["uid"] == original["metadata"]["uid"]
    replacement = copy.deepcopy(original)
    replacement["metadata"]["uid"] = str(uuid4())
    env.runtime.objects[install.OBJECT] = replacement
    with pytest.raises(ValueError, match="RuntimeClassUIDChanged"):
        install.revoke(env.args)
    assert len([r for r in env.runtime.calls if r[0] == "DELETE"]) == 1


@pytest.mark.parametrize(
    "change", ["handler", "class_name", "overhead", "unknown_input", "duplicate_node"]
)
def test_rehashed_plan_cannot_expand_selector_profile(env, change):
    value = prepare(env)
    if change in {"handler", "overhead"}:
        value["object"][change] = "other"
    elif change == "class_name":
        value["object"]["metadata"]["name"] = "foreign"
    elif change == "unknown_input":
        value["input"]["callback"] = "TEST://not-allowed"
    else:
        value["input"]["nodes"][1] = copy.deepcopy(value["input"]["nodes"][0])
    value["sha256"] = digest({k: v for k, v in value.items() if k != "sha256"})
    path = env.args.directory / install.PLAN
    path.write_text(json.dumps(value))
    with pytest.raises(ValueError):
        install.execute(env.args)
    assert env.runtime.post_number == 0
