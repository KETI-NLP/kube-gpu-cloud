"""Synthetic Kubernetes graph, local files/processes; never GPU or cluster acceptance."""

import base64
import copy
import hashlib
import json
from pathlib import Path
from threading import Event
from types import SimpleNamespace
from uuid import uuid4

import pytest
from gpu_platform.entrypoints.deployment_config import load
from gpu_platform_evidence import canonical
from test_install_release_pilot_bundle import Remote as FakeRemote
from test_pilot_deployment import deployment

from scripts import pilot_serving_gateway_process as startup
from scripts import release_pilot_serving_gateway as gateway
from scripts.install_release_pilot_bundle import Installer, object_key
from scripts.release_pilot_kubernetes_bundle import _signed_server_certificate


@pytest.fixture
def prepared(tmp_path, monkeypatch):
    _, value = deployment(tmp_path)
    value["schema_version"] = 68
    ns = "gpu-platform-serving-gateway-test"
    api_ca, api_cert, api_key = _signed_server_certificate(
        "api", ["api.test", "gpu-platform-api." + ns + ".svc.cluster.local"]
    )
    engine_ca, engine_cert, engine_key = _signed_server_certificate(
        "engine", ["user-engine." + ns + ".internal"]
    )
    api_tls = {"ca.crt": api_ca, "tls.crt": api_cert, "tls.key": api_key}
    engine_tls = {"ca.crt": engine_ca, "tls.crt": engine_cert, "tls.key": engine_key}
    database_ca = Path(value["database"]["ca_file"]).read_bytes()
    ca_hash = hashlib.sha256(database_ca).hexdigest()
    plan = {
        "contract": gateway.CONTRACT,
        "cluster_uid": str(uuid4()),
        "gateway_id": str(uuid4()),
        "namespace": ns,
        "product_namespace": {"name": "gpu-platform-product-test", "uid": str(uuid4())},
        "execution_namespace": {"name": "gpu-platform-execution-test", "uid": str(uuid4())},
        "node": {"name": "worker-test", "uid": str(uuid4()), "boot_id": str(uuid4())},
        "image": {
            "reference": "gpu-platform-pilot-runtime:local-test",
            "config_id": "sha256:" + "a" * 64,
        },
        "frontend_address": "10.1.92.1",
        "node_port": 31443,
        "database": {
            "address": "10.42.1.20",
            "port": 5432,
            "server_name": "database.example.test",
            "ca_sha256": ca_hash,
        },
        "kubernetes": {
            "address": "10.1.92.12",
            "port": 6443,
            "server_name": "10.1.92.12",
            "ca_sha256": ca_hash,
        },
        "identity": {
            "address": "10.42.1.30",
            "port": 443,
            "server_name": "identity.example.test",
            "ca_sha256": ca_hash,
        },
        "dns": {
            "address": "10.43.0.10",
            "pod_labels": {"k8s-app": "kube-dns"},
            "service": {"name": "kube-dns", "uid": str(uuid4())},
        },
        "peer_pods": {
            peer: {"name": peer + "-pod", "uid": str(uuid4())} for peer in ("database", "identity")
        },
        "database_selector": {"component": "database"},
        "identity_selector": {"component": "identity"},
        "pins": [{"key": ["Namespace", "", "gpu-platform-product-test"], "uid": str(uuid4())}],
    }
    # Convert the existing full fixture into a projected pilot source layout.
    release_raw = Path(value["release"]["manifest_file"]).read_bytes()
    original = {
        "release.json": release_raw,
        "db-ca.pem": database_ca,
        "cluster-ca.pem": database_ca,
        "oidc-ca.pem": database_ca,
        "cursor.secret": Path(value["cursor_secret_file"]).read_bytes(),
    }
    for role, path in value["database"]["dsn_files"].items():
        from psycopg.conninfo import make_conninfo

        original[role + ".dsn"] = make_conninfo(
            Path(path).read_text(), sslrootcert="/runtime/db-ca.pem"
        ).encode()
    value["database"]["ca_file"] = "/runtime/db-ca.pem"
    value["database"]["dsn_files"] = {
        r: "/runtime/" + r + ".dsn" for r in value["database"]["dsn_files"]
    }
    value["release"]["manifest_file"] = "/runtime/release.json"
    value["api_tls"].update(
        certificate_file="/runtime/api.crt", private_key_file="/runtime/api.key"
    )
    value["cursor_secret_file"] = "/runtime/cursor.secret"
    value["user_serving_catalog"] = "/runtime/serving-catalog.json"
    value["oidc"].update(ca_file="/runtime/oidc-ca.pem", ca_sha256=ca_hash)
    original["config.json"] = canonical(value)
    runtime = tmp_path / "run"
    monkeypatch.setattr(gateway, "RUNTIME", str(runtime))
    config, inputs = gateway.prepare_inputs(
        {k: base64.b64encode(v).decode() for k, v in original.items()},
        release_raw,
        api_tls,
        engine_ca,
        plan,
    )
    source = Path(startup.__file__).read_text()
    objects = gateway.initial(plan, inputs, api_tls, engine_tls, source)
    return SimpleNamespace(
        plan=plan,
        config=config,
        inputs=inputs,
        api_tls=api_tls,
        engine_tls=engine_tls,
        source=source,
        objects=objects,
        original_data={k: base64.b64encode(v).decode() for k, v in original.items()},
        release_raw=release_raw,
        runtime=runtime,
        tmp=tmp_path,
    )


class GraphRemote(FakeRemote):
    def create(self, desired):
        result = super().create(desired)
        result["metadata"]["resourceVersion"] = "1"
        self.objects[tuple(object_key(result))] = result
        return copy.deepcopy(result)

    def call(self, args):
        return {"items": copy.deepcopy(self.pods if args[1] == "pods" else self.sets)}


def install_fixture(prepared):
    root = prepared.tmp / "history"
    root.mkdir(mode=0o700)
    remote = GraphRemote()
    installer = Installer(root, {"contract": "TEST-gateway", "bundle_sha256": "a" * 64})
    for obj in prepared.objects:
        installer.create(obj, remote)
    remote.pods, remote.sets = [], []
    ns = prepared.plan["namespace"]
    for role in ("api", "user-serving-worker"):
        deployment = remote.get(["Deployment", ns, "gpu-platform-" + role])
        rs_uid, rs_name = str(uuid4()), "set-" + role
        remote.sets.append(
            {
                "metadata": {
                    "name": rs_name,
                    "uid": rs_uid,
                    "ownerReferences": [
                        {
                            "kind": "Deployment",
                            "name": deployment["metadata"]["name"],
                            "uid": deployment["metadata"]["uid"],
                            "controller": True,
                        }
                    ],
                }
            }
        )
        pod = copy.deepcopy(deployment["spec"]["template"])
        pod["metadata"].update(
            name="pod-" + role,
            namespace=ns,
            uid=str(uuid4()),
            ownerReferences=[
                {"kind": "ReplicaSet", "name": rs_name, "uid": rs_uid, "controller": True}
            ],
        )
        pod["status"] = {
            "phase": "Running",
            "containerStatuses": [
                {
                    "restartCount": 0,
                    "imageID": prepared.plan["image"]["config_id"],
                    "state": {"running": {}},
                    "ready": False,
                }
            ],
        }
        remote.pods.append(pod)
    return installer, remote


def value(prepared):
    return {
        "plan": prepared.plan,
        "configuration": prepared.config,
        "initial": prepared.objects,
        "role_inputs": {
            r: {k: base64.b64encode(v).decode() for k, v in values.items()}
            for r, values in prepared.inputs.items()
        },
    }


def test_single_container_no_GPU_host_mount_or_initial_config(prepared):
    deployments = [o for o in prepared.objects if o["kind"] == "Deployment"]
    assert len(deployments) == 2 and prepared.objects[-2:] == deployments
    for obj in deployments:
        spec = obj["spec"]["template"]["spec"]
        assert "initContainers" not in spec and len(spec["containers"]) == 1
        assert spec["automountServiceAccountToken"] is False
        assert not any(spec.get(k) for k in ("hostNetwork", "hostPID", "hostIPC"))
        assert not any("hostPath" in v for v in spec["volumes"])
        assert "nvidia.com/gpu" not in spec["containers"][0]["resources"]["requests"]
    for obj in prepared.objects:
        if obj["kind"] == "Secret" and obj.get("type") == "Opaque":
            assert obj["immutable"] and "config.json" not in obj["data"]
    assert "api.key" not in prepared.inputs["user-serving-worker"]
    assert "api.dsn" not in prepared.inputs["user-serving-worker"]


def test_gateway_binding_identifies_rotated_certificate_by_its_ca(prepared):
    installer, remote = install_fixture(prepared)
    try:
        plan = prepared.plan
        ns = plan["namespace"]
        names = gateway.names(plan)
        _, pods = gateway.current_binding(installer, remote, value(prepared))
        api_tls = copy.deepcopy(remote.get(["Secret", ns, names["tls"]]))
        engine = remote.get(["Secret", plan["execution_namespace"]["name"], names["engine-tls"]])
        namespace = remote.get(["Namespace", "", ns])
        account = remote.get(["ServiceAccount", ns, "gpu-platform-route"])
        ca_hash = hashlib.sha256(prepared.api_tls["ca.crt"]).hexdigest()
        api_tls["metadata"].update(name=names["tls"] + "-" + ca_hash[:12], uid=str(uuid4()))
        args = (plan, namespace, account, pods["api"], api_tls, engine)
        control = gateway.binding(*args)["control_plane"]
        assert control["tls_secret"] == {k: api_tls["metadata"][k] for k in ("name", "uid")}
        assert control["ca_sha256"] == ca_hash
        api_tls["metadata"]["name"] = names["tls"] + "-000000000000"
        with pytest.raises(ValueError, match="PilotGatewayBundleRejected"):
            gateway.binding(*args)
    finally:
        installer.close()


def test_current_owned_UIDs_seal_exact_replay_without_new_posts(prepared):
    installer, remote = install_fixture(prepared)
    try:
        count = remote.posts
        bound, pods = gateway.current_binding(installer, remote, value(prepared))
        assert remote.posts == count
        docs = gateway.sealed_activation(value(prepared), bound, pods)
        for obj in docs:
            installer.create(obj, remote)
        after = remote.posts
        for obj in docs:
            installer.create(obj, remote)
        assert remote.posts == after == count + 2
        assert gateway.current_binding(installer, remote, value(prepared))[0] == bound
    finally:
        installer.close()


@pytest.mark.parametrize(
    "fault",
    (
        "hostNetwork",
        "hostPID",
        "restart",
        "image",
        "owner",
        "envFrom",
        "extra-pod",
        "command",
        "foreign-secret",
    ),
)
def test_drift_cannot_receive_bound_configuration(prepared, fault):
    installer, remote = install_fixture(prepared)
    try:
        api = remote.pods[0]
        if fault in ("hostNetwork", "hostPID"):
            api["spec"][fault] = True
        elif fault == "restart":
            api["status"]["containerStatuses"][0]["restartCount"] = 1
        elif fault == "image":
            api["status"]["containerStatuses"][0]["imageID"] = "sha256:" + "b" * 64
        elif fault == "owner":
            remote.sets[0]["metadata"]["ownerReferences"][0]["uid"] = str(uuid4())
        elif fault == "envFrom":
            api["spec"]["containers"][0]["envFrom"] = [{"secretRef": {"name": "unapproved"}}]
        elif fault == "extra-pod":
            remote.pods.append(copy.deepcopy(api))
        elif fault == "command":
            api["spec"]["containers"][0]["command"] = ["unapproved"]
        else:
            key = next(k for k in remote.objects if k[0] == "Secret")
            remote.objects[key]["metadata"]["uid"] = str(uuid4())
        before = remote.posts
        with pytest.raises(ValueError):
            gateway.current_binding(installer, remote, value(prepared))
        assert remote.posts == before
    finally:
        installer.close()


@pytest.mark.parametrize("role", ("api", "user-serving-worker"))
def test_sealed_projection_loads_normal_pilot_with_only_own_credentials(prepared, role):
    installer, remote = install_fixture(prepared)
    try:
        bound, pods = gateway.current_binding(installer, remote, value(prepared))
        docs = gateway.sealed_activation(value(prepared), bound, pods)
        selected = docs[0 if role == "api" else 1]
        source = prepared.tmp / "input"
        source.mkdir(mode=0o700)
        material = {
            **prepared.inputs[role],
            **{k: base64.b64decode(v) for k, v in selected["data"].items()},
        }
        for name, raw in material.items():
            startup.write_new(source / name, raw)
        own = pods[role]["metadata"]
        startup.materialize(
            role,
            source,
            prepared.runtime,
            pod_uid=own["uid"],
            pod_name=own["name"],
            namespace=own["namespace"],
        )
        projected = prepared.tmp / "projected"
        projected.mkdir(mode=0o700)
        startup.write_new(projected / "ca.crt", prepared.inputs[role]["cluster-ca.pem"])
        startup.write_new(projected / "token", b"TEST-current-projected-token")
        startup.refresh(projected, prepared.runtime)
        config = load(prepared.runtime / "config.json", role)
        assert (
            config["database_role"] == role
            and config["serving_control_gateway"]["binding"] == bound
        )
        assert not (prepared.runtime / "migration.dsn").exists()
        if role != "api":
            assert (
                not (prepared.runtime / "api.key").exists()
                and not (prepared.runtime / "api.dsn").exists()
            )
        with pytest.raises(FileExistsError):
            startup.materialize(
                role,
                source,
                prepared.runtime,
                pod_uid=own["uid"],
                pod_name=own["name"],
                namespace=own["namespace"],
            )
    finally:
        installer.close()


def test_bootstrap_only_allows_fixed_control_peers_and_frontend(prepared):
    spec = gateway.bootstrap_policy(prepared.plan)["spec"]
    assert spec["ingress"] == [
        {
            "from": [{"ipBlock": {"cidr": "10.1.92.1/32"}}],
            "ports": [{"protocol": "TCP", "port": 8443}],
        }
    ]
    assert len(spec["egress"]) == 4  # No guessed GroupAttempt or inference authority.
    assert all(rule["ports"] for rule in spec["egress"])
    roles = [o for o in prepared.objects if o["kind"] == "Role"]
    for obj in roles:
        for rule in obj["rules"]:
            if "secrets" in rule["resources"]:
                assert rule["verbs"] == ["get"] and len(rule["resourceNames"]) == 1


def test_controller_frontend_is_pinned_to_one_namespace_and_attempt(prepared):
    from gpu_platform.adapters.serving_gateway_network import policies
    from gpu_platform.domain.models import Problem
    from test_serving_control_network import control_case

    plan = copy.deepcopy(prepared.plan)
    g, _, _ = control_case()
    g["deployment_id"] = uuid4()
    g["binding"]["scope_id"] = str(uuid4())
    binding = g["binding"]["user_gateway"]
    binding["contract"] = "user-serving-control-gateway-binding-v2"
    control = binding["control_plane"]
    control.update(contract="user-serving-control-plane-v2", identity=plan["identity"])
    ref = {"name": "runtime-system", "uid": str(uuid4())}
    peer = {
        "namespace": ref,
        "release": "serving-controller",
        "attempt_id": str(uuid4()),
        "deployment_id": str(g["deployment_id"]),
        "scope_id": str(g["binding"]["scope_id"]),
    }
    control["controller_peer"] = plan["controller_peer"] = peer
    with pytest.raises(ValueError):
        gateway.bootstrap_policy(plan)
    plan["pins"].append({"key": ["Namespace", "", ref["name"]], "uid": ref["uid"]})
    initial = gateway.bootstrap_policy(plan)["spec"]["ingress"][0]
    params = dict(gateway_name="gateway", client_name="client", dns_pod_labels={"app": "dns"})
    _, policy = policies(g, binding, **params)
    actual = policy["spec"]["ingress"][0]
    assert (
        actual["from"][1:]
        == initial["from"][1:]
        == [
            {
                "namespaceSelector": {"matchLabels": {"kubernetes.io/metadata.name": ref["name"]}},
                "podSelector": {
                    "matchLabels": {
                        "gpu-platform.dev/controller-access": peer["release"],
                        "gpu-platform.dev/controller-attempt": peer["attempt_id"],
                    }
                },
            }
        ]
    )
    assert actual["ports"] == initial["ports"]
    for key in ("deployment_id", "scope_id"):
        control["controller_peer"] = dict(peer, **{key: str(uuid4())})
        with pytest.raises(Problem):
            policies(g, binding, **params)


def test_gateway_namespace_GET_is_exact_and_uses_original_create_replay(prepared):
    installer, remote = install_fixture(prepared)
    try:
        objects = gateway.namespace_reads(prepared.plan)
        assert objects[0]["rules"] == [
            {
                "apiGroups": [""],
                "resources": ["namespaces"],
                "resourceNames": [prepared.plan["namespace"]],
                "verbs": ["get"],
            }
        ]
        assert objects[1]["subjects"] == [
            {
                "kind": "ServiceAccount",
                "name": "gpu-platform-route",
                "namespace": prepared.plan["namespace"],
            }
        ]
        before = remote.posts
        for obj in objects:
            installer.create(obj, remote)
        for obj in objects:
            installer.create(obj, remote)
        assert remote.posts == before + 2
    finally:
        installer.close()


def test_fresh_gateway_grants_only_own_policy_GET_LIST_before_consumers(prepared):
    role = next(
        o
        for o in prepared.objects
        if o["kind"] == "Role" and o["metadata"]["name"] == gateway.names(prepared.plan)["reads"]
    )
    expected = {
        "apiGroups": ["networking.k8s.io"],
        "resources": ["networkpolicies"],
        "verbs": ["get", "list"],
    }
    assert [r for r in role["rules"] if r["apiGroups"] == ["networking.k8s.io"]] == [expected]
    assert role["metadata"]["namespace"] == prepared.plan["namespace"]
    assert prepared.objects.index(role) < next(
        i for i, o in enumerate(prepared.objects) if o["kind"] == "Deployment"
    )


def test_additive_policy_reads_reuse_original_UID_journal_and_preserve_old_roles(prepared):
    installer, remote = install_fixture(prepared)
    try:
        before_plan = canonical(prepared.plan)
        previous = copy.deepcopy(remote.objects)
        objects = gateway.network_policy_reads(prepared.plan)
        assert [o["kind"] for o in objects] == ["Role", "RoleBinding"]
        role, binding = objects
        assert role["rules"] == [gateway.network_policy_read_rule()]
        assert {o["metadata"]["namespace"] for o in objects} == {prepared.plan["namespace"]}
        assert binding["subjects"] == [
            {
                "kind": "ServiceAccount",
                "name": "gpu-platform-route",
                "namespace": prepared.plan["namespace"],
            }
        ]
        assert binding["roleRef"] == {
            "apiGroup": "rbac.authorization.k8s.io",
            "kind": "Role",
            "name": role["metadata"]["name"],
        }
        posts = remote.posts
        for body in objects:
            installer.create(body, remote)
        original_uids = [remote.objects[tuple(object_key(o))]["metadata"]["uid"] for o in objects]
        for body in objects:
            installer.create(body, remote)
        assert remote.posts == posts + 2
        assert [
            remote.objects[tuple(object_key(o))]["metadata"]["uid"] for o in objects
        ] == original_uids
        assert all(remote.objects[k] == v for k, v in previous.items())
        assert canonical(prepared.plan) == before_plan
    finally:
        installer.close()


@pytest.mark.parametrize("fault", ("uid", "rules"))
def test_policy_read_upgrade_replay_rejects_drift_without_recreate(prepared, fault):
    installer, remote = install_fixture(prepared)
    try:
        role = gateway.network_policy_reads(prepared.plan)[0]
        installer.create(role, remote)
        live = remote.objects[tuple(object_key(role))]
        if fault == "uid":
            live["metadata"]["uid"] = str(uuid4())
        else:
            live["rules"][0]["verbs"].append("patch")
        posts = remote.posts
        with pytest.raises(ValueError):
            installer.create(role, remote)
        assert remote.posts == posts
    finally:
        installer.close()


@pytest.mark.parametrize(
    "verb", ("create", "update", "patch", "delete", "deletecollection", "watch")
)
def test_policy_read_rule_never_grants_mutating_or_watch_verbs(verb):
    rule = gateway.network_policy_read_rule()
    assert rule["apiGroups"] == ["networking.k8s.io"]
    assert rule["resources"] == ["networkpolicies"]
    assert rule["verbs"] == ["get", "list"] and verb not in rule["verbs"]
    assert "*" not in canonical(rule).decode()


@pytest.mark.parametrize("extra_policy", (False, True))
def test_existing_runtime_requires_gateway_LIST_but_still_rejects_extra_policies(
    prepared, extra_policy
):
    from gpu_platform.adapters.user_lws_runtime import UserLwsRuntime
    from gpu_platform.domain.models import Problem
    from test_serving_control_network import control_case
    from test_workload_compiler import NOW

    group, api, route = control_case()
    namespace = group["binding"]["user_gateway"]["namespace"]["name"]
    path = "/apis/networking.k8s.io/v1/namespaces/" + namespace + "/networkpolicies"
    original = api.request
    rules = []  # Reproduce the old missing own-namespace rule, not actual RBAC.

    def request(method, target, body=None):
        if target == path and not any(r == gateway.network_policy_read_rule() for r in rules):
            return 403, {}
        return original(method, target, body)

    api.request = request
    runtime = UserLwsRuntime(api, route, clock=lambda: NOW)
    with pytest.raises(Problem) as error:
        runtime.check(group)
    assert error.value.code == "ServingScopeUnavailable"
    rules.extend(gateway.network_policy_reads(prepared.plan)[0]["rules"])
    if extra_policy:
        extra = copy.deepcopy(api.objects[path]["items"][0])
        extra["metadata"]["name"] = "old-bootstrap-policy"
        extra["metadata"]["uid"] = str(uuid4())
        api.objects[path]["items"].append(extra)
        with pytest.raises(Problem) as error:
            runtime.check(group)
        assert error.value.code == "UserServingNetworkChanged"
    else:
        assert runtime.check(group)["live_verified"]
    assert not any(m == "POST" for m, *_ in api.calls)


@pytest.mark.parametrize("fault", ("uid", "namespace", "role", "sha", "escape"))
def test_bad_manifest_or_projection_cannot_copy_credentials(prepared, fault):
    role = "api"
    source = prepared.tmp / "input"
    source.mkdir(mode=0o700)
    contents = {
        **prepared.inputs[role],
        "config.json": canonical(
            {
                "serving_control_gateway": {
                    "binding": {
                        "namespace": {"name": prepared.plan["namespace"]},
                        "pod": {"name": "own", "uid": "own-uid"},
                    }
                }
            }
        ),
    }
    for name, raw in contents.items():
        startup.write_new(source / name, raw)
    manifest = {
        "contract": startup.CONTRACT,
        "role": role,
        "pod_name": "own",
        "pod_uid": "own-uid",
        "namespace": prepared.plan["namespace"],
        "files": {k: hashlib.sha256(v).hexdigest() for k, v in contents.items()},
    }
    if fault == "uid":
        manifest["pod_uid"] = "different"
    elif fault == "namespace":
        manifest["namespace"] = "different"
    elif fault == "role":
        manifest["role"] = "user-serving-worker"
    elif fault == "sha":
        manifest["files"]["api.key"] = "0" * 64
    else:
        (source / "api.key").unlink()
        (source / "api.key").symlink_to(prepared.tmp / "api.key")
    startup.write_new(source / "gateway-startup.json", canonical(manifest))
    with pytest.raises((ValueError, FileNotFoundError)):
        startup.materialize(
            role,
            source,
            prepared.runtime,
            pod_uid="own-uid",
            pod_name="own",
            namespace=prepared.plan["namespace"],
        )
    assert not prepared.runtime.exists()


def test_waiting_without_bound_configuration_never_starts_child(prepared, monkeypatch):
    source = prepared.tmp / "pending"
    source.mkdir()
    monkeypatch.setattr(
        startup.subprocess, "Popen", lambda *_args, **_kwargs: pytest.fail("unsealed startup")
    )
    stop = Event()
    stop.set()
    assert (
        startup.supervise("api", source, prepared.runtime, source, stop=stop, wait_seconds=1) == 143
    )


def test_atomic_projected_token_refresh_rejects_CA_change_and_symlink(prepared):
    prepared.runtime.mkdir(mode=0o700)
    projected = prepared.tmp / "projected"
    projected.mkdir(mode=0o700)
    startup.write_new(prepared.runtime / "cluster-ca.pem", b"expected-ca")
    startup.write_new(projected / "ca.crt", b"expected-ca")
    startup.write_new(projected / "token", b"TEST-token-one")
    startup.refresh(projected, prepared.runtime)
    assert (prepared.runtime / "route.token").read_bytes() == b"TEST-token-one"
    (projected / "token").write_bytes(b"TEST-token-two")
    startup.refresh(projected, prepared.runtime)
    assert (prepared.runtime / "route.token").read_bytes() == b"TEST-token-two"
    (projected / "ca.crt").write_bytes(b"wrong-ca")
    with pytest.raises(ValueError):
        startup.refresh(projected, prepared.runtime)
    assert (prepared.runtime / "route.token").read_bytes() == b"TEST-token-two"
    (projected / "ca.crt").write_bytes(b"expected-ca")
    (prepared.runtime / "route.token").unlink()
    (prepared.runtime / "route.token").symlink_to(prepared.tmp / "foreign")
    with pytest.raises(ValueError):
        startup.refresh(projected, prepared.runtime)


def test_refresh_failure_stops_original_child_without_restart(prepared, monkeypatch):
    calls = []
    child = SimpleNamespace(
        returncode=None,
        poll=lambda: None,
        terminate=lambda: calls.append("terminate"),
        wait=lambda **_: calls.append("wait"),
    )
    monkeypatch.setattr(startup, "materialize", lambda *_args, **_kwargs: None)
    source = prepared.tmp / "source"
    source.mkdir()
    (source / "gateway-startup.json").write_text("nonempty")
    monkeypatch.setenv("POD_UID", "uid")
    monkeypatch.setenv("POD_NAME", "pod")
    monkeypatch.setenv("POD_NAMESPACE", "ns")
    ticks = iter([0, 0, 2])
    monkeypatch.setattr(startup.time, "monotonic", lambda: next(ticks))

    def refresh(*_):
        calls.append("refresh")
        if calls.count("refresh") == 2:
            raise ValueError("TEST-projected-token-lost")

    monkeypatch.setattr(startup, "refresh", refresh)
    monkeypatch.setattr(
        startup.subprocess, "Popen", lambda *_args, **_kwargs: calls.append("start") or child
    )
    with pytest.raises(ValueError):
        startup.supervise("api", source, prepared.runtime, source, stop=Event(), refresh_seconds=1)
    assert calls == ["refresh", "start", "refresh", "terminate", "wait"]


@pytest.mark.parametrize(
    "fault", ("none", "pod-uid", "pod-ip", "pod-label", "dns-uid", "dns-ip", "dns-selector")
)
def test_current_peer_identity_is_rechecked_before_installer_writes(prepared, monkeypatch, fault):
    plan = prepared.plan
    objects = {tuple(p["key"]): {"metadata": {"uid": p["uid"]}} for p in plan["pins"]}
    objects[("Node", "", plan["node"]["name"])] = {
        "metadata": {"uid": plan["node"]["uid"]},
        "status": {"nodeInfo": {"bootID": plan["node"]["boot_id"]}},
    }
    dns = {
        "metadata": {"uid": plan["dns"]["service"]["uid"]},
        "spec": {"clusterIP": plan["dns"]["address"], "selector": plan["dns"]["pod_labels"]},
    }
    objects[("Service", "kube-system", plan["dns"]["service"]["name"])] = dns
    pods = {
        pin["name"]: {
            "metadata": {"uid": pin["uid"], "labels": plan[peer + "_selector"]},
            "status": {"phase": "Running", "podIP": plan[peer]["address"]},
        }
        for peer, pin in plan["peer_pods"].items()
    }
    database = pods[plan["peer_pods"]["database"]["name"]]
    if fault == "pod-uid":
        database["metadata"]["uid"] = str(uuid4())
    elif fault == "pod-ip":
        database["status"]["podIP"] = "10.42.1.99"
    elif fault == "pod-label":
        database["metadata"]["labels"] = {"component": "foreign"}
    elif fault == "dns-uid":
        dns["metadata"]["uid"] = str(uuid4())
    elif fault == "dns-ip":
        dns["spec"]["clusterIP"] = "10.43.0.99"
    elif fault == "dns-selector":
        dns["spec"]["selector"] = {"k8s-app": "foreign"}
    monkeypatch.setattr(gateway.install.Kubernetes, "guard", lambda *_: None)
    remote = object.__new__(gateway.Remote)
    remote.plan = plan
    remote.get = lambda key: objects[tuple(key)]
    remote.call = lambda args: pods[args[2]]
    if fault == "none":
        remote.guard([])
    else:
        with pytest.raises(ValueError):
            remote.guard([])


def test_wait_timeout_never_starts_child(prepared, monkeypatch):
    ticks = iter([0, 2])
    monkeypatch.setattr(startup.time, "monotonic", lambda: next(ticks))
    monkeypatch.setattr(
        startup.subprocess, "Popen", lambda *_a, **_k: pytest.fail("unsealed child")
    )
    with pytest.raises(ValueError):
        startup.supervise(
            "api",
            prepared.tmp / "absent",
            prepared.runtime,
            prepared.tmp,
            stop=Event(),
            wait_seconds=1,
        )


@pytest.mark.parametrize(
    "field",
    (
        "product_namespace",
        "product_namespace_uid",
        "route_service_account",
        "route_service_account_uid",
    ),
)
def test_same_scope_different_consumer_has_disjoint_canonical_RBAC(tmp_path, field):
    from test_release_pilot_route_rbac import args

    from scripts import cleanup_release_pilot_route_rbac as cleanup
    from scripts import render_release_pilot_route_rbac as renderer

    first = args(tmp_path)
    first.runtime_class = "nvidia=" + str(uuid4())
    first.resource_budget_reads = True
    first.consumer_identity_names = True
    a = renderer.render(first)
    second = copy.deepcopy(first)
    second.output_directory = str(tmp_path / "second")
    setattr(second, field, str(uuid4()) if field.endswith("_uid") else "gpu-platform-another")
    b = renderer.render(second)

    def identities(receipt):
        return {(i["kind"], i["namespace"], i["name"]) for i in receipt["objects"]}

    assert identities(a).isdisjoint(identities(b))
    assert cleanup._rendered(tmp_path / "second")[0]["consumer_identity_names"] is True
    one = json.loads((tmp_path / "rbac/route-rbac.json").read_bytes())
    two = json.loads((tmp_path / "second/route-rbac.json").read_bytes())
    assert [o.get("rules") for o in one["items"][:-2]] == [
        o.get("rules") for o in two["items"][:-2]
    ]
    # The ClusterRole's exact namespace read follows the selected product namespace.
    assert len(a["objects"]) == len(b["objects"]) == 10


def test_consumer_isolation_opt_out_preserves_old_bytes_and_flag_cannot_be_removed(tmp_path):
    from test_release_pilot_route_rbac import args

    from scripts import cleanup_release_pilot_route_rbac as cleanup
    from scripts import render_release_pilot_route_rbac as renderer
    from scripts.exact_artifact_files import read_private

    first = args(tmp_path)
    first.runtime_class = "nvidia=" + str(uuid4())
    first.resource_budget_reads = True
    a = renderer.render(first)
    second = copy.deepcopy(first)
    second.output_directory = str(tmp_path / "explicit")
    second.consumer_identity_names = False
    assert renderer.render(second) == a
    second.output_directory = str(tmp_path / "isolated")
    second.consumer_identity_names = True
    renderer.render(second)
    receipt = json.loads(read_private(tmp_path / "isolated/receipt.json", maximum=1048576))
    receipt.pop("consumer_identity_names")
    (tmp_path / "isolated/receipt.json").write_text(json.dumps(receipt))
    with pytest.raises(ValueError):
        cleanup._rendered(tmp_path / "isolated")
