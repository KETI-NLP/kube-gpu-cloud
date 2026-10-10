"""Real compiler/graph/wire checks; Kubernetes/source/native authority are TEST.

No actual node kubelet/GPU/physical return or central settlement acceptance.
"""

import base64
from copy import deepcopy
from datetime import timedelta
from fractions import Fraction
from uuid import uuid4

import pytest
import test_user_lws_compiler as compiler
from gpu_platform.adapters.user_lws import compile_user_group
from gpu_platform_agent import runtime_member_requests as module
from gpu_platform_agent.runtime_member_graph import projected
from gpu_platform_agent.runtime_member_preparation import PreparedRuntimeMember
from gpu_platform_agent.runtime_pod_quantity import quantity
from gpu_platform_agent.runtime_provision import pod_literal
from gpu_platform_agent.runtime_sandbox_member import SandboxMemberTarget
from gpu_platform_agent.strict_json import decode_json
from gpu_platform_contracts.workload_bindings import WorkloadBinding
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.runtime_cri_wire import message
from runtime_member_fixture import member_fixture
from test_workload_compiler import NOW


def labels(pod):
    m = pod["metadata"]
    return {"io.kubernetes.pod." + key: m[key] for key in ("name", "namespace", "uid")}


def packet_pair(target, pod, env):
    """TEST installer full approval, not a production kubelet packet compiler."""
    runtime = target.binding.runtime_class
    sandbox = message("RunPodSandboxRequest")()
    sandbox.runtime_handler = runtime.handler
    m = pod["metadata"]
    sandbox.config.metadata.name = m["name"]
    sandbox.config.metadata.namespace = m["namespace"]
    sandbox.config.metadata.uid = m["uid"]
    sandbox.config.labels.update(m["labels"] | labels(pod))
    sandbox.config.annotations.update(m.get("annotations", {}))
    sandbox.config.linux.SetInParent()
    create = message("CreateContainerRequest")()
    create.sandbox_config.CopyFrom(sandbox.config)
    c = create.config
    source = pod["spec"]["containers"][0]
    c.metadata.name = "engine"
    c.labels.update(labels(pod) | {"io.kubernetes.container.name": "engine"})
    c.image.image = source["image"]
    c.command.extend(pod_literal(v) for v in source["command"])
    c.args.extend(pod_literal(v) for v in source["args"])
    c.working_dir = source["workingDir"]
    s = c.linux.security_context
    s.readonly_rootfs = s.no_new_privs = True
    s.capabilities.drop_capabilities.append("ALL")
    s.run_as_user.value = target.binding.run_as_user
    s.run_as_group.value = target.binding.run_as_group
    c.linux.resources.cpu_period = 100000
    c.linux.resources.cpu_quota = int(quantity(source["resources"]["limits"]["cpu"]) * 1000) * 100
    c.linux.resources.memory_limit_in_bytes = int(quantity(source["resources"]["limits"]["memory"]))
    for key, value in env.items():
        c.envs.add(key=key, value=value)
    for mount in source["volumeMounts"]:
        c.mounts.add(
            container_path=mount["mountPath"],
            host_path="/TEST/original-volume",
            readonly=mount.get("readOnly", False),
        )
    return sandbox.SerializeToString(deterministic=True), create.SerializeToString(
        deterministic=True
    )


def build(target, prepared, env=None):
    graph, _, objects, calls = member_fixture(target, prepared)
    pod = next(v for v in objects.values() if v["kind"] == "Pod")
    container = pod["spec"]["containers"][0]
    runtime = {
        "LWS_LEADER_ADDRESS": "original-leader",
        "LWS_WORKER_INDEX": str(target.rank),
        "LWS_GROUP_SIZE": "2",
    }
    container.setdefault("env", []).extend({"name": k, "value": v} for k, v in runtime.items())
    for kind in ("requests", "limits"):
        q = container["resources"][kind]
        cpu = quantity(q["cpu"])
        if cpu.denominator == 1:  # Actual server normalization 1000m -> 1, not Fraction "1/4".
            q["cpu"] = str(cpu.numerator)
    values = {
        e["name"]: pod_literal(e.get("value", "")) for e in container["env"] if "valueFrom" not in e
    }
    for bound in target.binding.secrets:
        objects[
            f"/api/v1/namespaces/{target.binding.namespace.name}/secrets/{bound.object.name}"
        ] = dict(
            apiVersion="v1",
            kind="Secret",
            metadata=dict(
                name=bound.object.name,
                namespace=target.binding.namespace.name,
                uid=str(bound.object.uid),
                resourceVersion=bound.resource_version,
            ),
            type="Opaque",
            data={"token": base64.b64encode(b"TEST literal $(OTHER) secret").decode()},
        )
    values.update(
        {e["name"]: "TEST literal $(OTHER) secret" for e in container["env"] if "valueFrom" in e}
    )
    pair = packet_pair(target, pod, values if env is None else env)
    return dict(
        target=target,
        prepared=prepared,
        graph=graph,
        objects=objects,
        calls=calls,
        pod=pod,
        pair=pair,
        runtime=runtime,
    )


def case(rank=0, *, architecture=None):
    g, d, p, b = compiler.example()
    if architecture is not None:  # TEST mixed-architecture compiler input.
        b["nodes"][rank]["architecture"] = architecture
        g["binding"]["ranks"][rank]["architecture"] = architecture
    b["runtime_class"] = dict(
        contract="user-serving-runtime-class-v1",
        object=dict(name="gpu-platform-scoped", uid=str(uuid4())),
        handler="gpu-platform-scoped",
    )
    manifest = compile_user_group(g, d, p, b, now=NOW)
    binding = WorkloadBinding.model_validate(b)
    target = SandboxMemberTarget(
        binding, str(g["id"]), 1, rank, str(uuid4()), str(uuid4()), NOW + timedelta(seconds=30)
    )
    name = "leaderTemplate" if rank == 0 else "workerTemplate"
    template = manifest["spec"]["leaderWorkerTemplate"][name]
    member = dict(
        group_id=target.group_id,
        lws_uid=str(uuid4()),
        namespace=binding.namespace.model_dump(mode="json"),
        node=binding.nodes[rank].model_dump(mode="json"),
        runtime_class=binding.runtime_class.model_dump(mode="json"),
        template=template,
        template_sha256=digest(template),
    )
    prepared = PreparedRuntimeMember(target.sha256, canonical(member).decode())
    return build(target, prepared)


def verify(c):
    # Actual graph implementation, with explicit TEST transport/no native rights.
    raw = c["graph"].before_store(c["pod"]["metadata"]["name"])
    pod = decode_json(raw, "TEST pre-store snapshot")
    module.validate_requests(
        c["target"], c["prepared"], pod, *c["pair"], c["runtime"], api=c["graph"].upstream
    )
    return raw


@pytest.mark.parametrize("rank", [0, 1])
def test_real_compiled_template_pre_CID_graph_and_full_packet_program_match(rank):
    c = case(rank)
    raw = verify(c)
    assert type(raw) is bytes and not c["graph"].attempted and c["graph"].receipt is None
    assert all("status" not in path and "log" not in path for path in c["calls"])
    assert c["pod"]["status"] == {"phase": "Pending"}
    snapshot = decode_json(raw, "TEST detached")
    snapshot["metadata"]["uid"] = "foreign"
    assert c["pod"]["metadata"]["uid"] == c["target"].pod_uid
    assert not hasattr(c["target"], "container_id")


@pytest.mark.parametrize(
    "change",
    [
        "image",
        "command",
        "args",
        "workdir",
        "env",
        "env-duplicate",
        "secret-value",
        "pod-label",
        "pod-annotation",
        "container-label",
        "uid",
        "caps",
        "cpu",
        "period",
        "memory",
        "mount-mode",
        "mount-missing",
        "mount-extra",
        "sandbox-config",
        "routing-CID",
    ],
)
def test_even_self_consistent_operator_packet_cannot_replace_current_central_program(change):
    c = case()
    sandbox = message("RunPodSandboxRequest").FromString(c["pair"][0])
    create = message("CreateContainerRequest").FromString(c["pair"][1])
    config = create.config
    if change == "image":
        config.image.image = "foreign@sha256:" + "b" * 64
    elif change == "command":
        config.command[0] = "foreign"
    elif change == "args":
        config.args.append("foreign")
    elif change == "workdir":
        config.working_dir = "/foreign"
    elif change in {"env", "secret-value"}:
        next(
            v for v in config.envs if v.key == ("TOKEN" if change == "secret-value" else "PUBLIC")
        ).value = "foreign"
    elif change == "env-duplicate":
        config.envs.add(key=config.envs[0].key, value=config.envs[0].value)
    elif change in {"pod-label", "pod-annotation"}:
        getattr(sandbox.config, "labels" if change == "pod-label" else "annotations")["foreign"] = (
            "foreign"
        )
        create.sandbox_config.CopyFrom(sandbox.config)
    elif change == "container-label":
        config.labels["foreign"] = "foreign"
    elif change == "uid":
        config.linux.security_context.run_as_user.value += 1
    elif change == "caps":
        config.linux.security_context.capabilities.ClearField("drop_capabilities")
    elif change == "cpu":
        config.linux.resources.cpu_quota += 1
    elif change == "period":
        config.linux.resources.cpu_period += 1
    elif change == "memory":
        config.linux.resources.memory_limit_in_bytes += 1
    elif change == "mount-mode":
        config.mounts[0].readonly = not config.mounts[0].readonly
    elif change == "mount-missing":
        config.ClearField("mounts")
    elif change == "mount-extra":
        config.mounts.add(container_path="/foreign", host_path="/foreign")
    elif change == "sandbox-config":
        create.sandbox_config.metadata.uid = "foreign"
    else:
        create.pod_sandbox_id = "a" * 64
    c["pair"] = (
        sandbox.SerializeToString(deterministic=True),
        create.SerializeToString(deterministic=True),
    )
    with pytest.raises(
        module.RuntimeMemberRequestError, match="^RuntimeOriginalMemberRequestRejected$"
    ):
        verify(c)
    assert not c["graph"].attempted and c["graph"].receipt is None


@pytest.mark.parametrize(
    "change", ["UID", "version", "key", "base64", "nul", "type", "deleted", "namespace"]
)
def test_bound_secret_values_are_not_request_selected_or_unversioned(change):
    c = case()
    secret = next(v for v in c["objects"].values() if v["kind"] == "Secret")
    if change == "UID":
        secret["metadata"]["uid"] = str(uuid4())
    elif change == "version":
        secret["metadata"]["resourceVersion"] += "-changed"
    elif change == "key":
        secret["data"].clear()
    elif change == "base64":
        secret["data"]["token"] = "bad%%%"
    elif change == "nul":
        secret["data"]["token"] = base64.b64encode(b"nul\0").decode()
    elif change == "type":
        secret["type"] = "kubernetes.io/tls"
    elif change == "deleted":
        secret["metadata"]["deletionTimestamp"] = "now"
    else:
        secret["metadata"]["namespace"] = "foreign"
    with pytest.raises(module.RuntimeMemberRequestError):
        verify(c)
    assert not c["graph"].attempted


@pytest.mark.parametrize(
    "before,after",
    [
        ("1000m", "1"),
        ("1500m", "1.5"),
        ("134217728", "128Mi"),
        ("1G", "1000000000"),
        ("1e3", "1000"),
        ("1Ei", "1152921504606846976"),
        ("+1.0", "1000m"),
        ("1m", "1000000n"),
    ],
)
def test_quantity_has_exact_value_equivalence_no_float_or_accounting(before, after):
    assert quantity(before) == quantity(after)


@pytest.mark.parametrize(
    "bad",
    [
        None,
        1,
        True,
        "",
        "-1",
        "1K",
        "NaN",
        "Infinity",
        "1e999",
        "1e-999",
        "9223372036854775808",
        "1mi",
        "0x1",
        "1 m",
        "1;command",
        "1" * 65,
    ],
)
def test_unsupported_negative_overflow_or_unbounded_quantities_rejected(bad):
    with pytest.raises(ValueError):
        quantity(bad)


def test_quantity_normalization_does_not_generalize_to_labels_command_env_or_different_values():
    before = {
        "containers": [
            {
                "resources": {"limits": {"cpu": "1000m"}},
                "command": ["1000m"],
                "env": [{"name": "X", "value": "1000m"}],
            }
        ]
    }
    after = deepcopy(before)
    after["containers"][0]["resources"]["limits"]["cpu"] = "1"
    assert projected(before, after)
    after["containers"][0]["command"] = ["1"]
    assert not projected(before, after)
    after = deepcopy(before)
    after["containers"][0]["env"][0]["value"] = "1"
    assert not projected(before, after)
    assert not projected(
        {"metadata": {"labels": {"cpu": "1000m"}}}, {"metadata": {"labels": {"cpu": "1"}}}
    )
    assert not projected(
        {"containers": [{"resources": {"limits": {"cpu": "1"}}}]},
        {"containers": [{"resources": {"limits": {"cpu": "1001m"}}}]},
    )
    assert projected(
        {"volumes": [{"emptyDir": {"sizeLimit": "134217728"}}]},
        {"volumes": [{"emptyDir": {"sizeLimit": "128Mi"}}]},
    )
    assert quantity("0.1") == Fraction(1, 10)


@pytest.mark.parametrize("key", ["LWS_LEADER_ADDRESS", "LWS_WORKER_INDEX", "LWS_GROUP_SIZE"])
def test_execution_runtime_environment_cannot_replace_current_Pod_injection(key):
    c = case()
    c["runtime"][key] = "foreign"
    with pytest.raises(module.RuntimeMemberRequestError):
        verify(c)
    assert not c["graph"].attempted and c["graph"].receipt is None


@pytest.mark.parametrize(
    "raw,result", [("plain", "plain"), ("$$(NAME)", "$(NAME)"), ("$$$$", "$$")]
)
def test_only_compiler_literal_dollar_escaping_is_undone_not_variable_expansion(raw, result):
    assert pod_literal(raw) == result


@pytest.mark.parametrize("raw", ["$(NAME)", "$NAME", "$$$", "nul\x00"])
def test_unescaped_expansion_or_nul_is_never_interpreted(raw):
    with pytest.raises(ValueError):
        pod_literal(raw)


def test_kubelet_runtime_mount_remains_original_full_approval_not_declared_volume_grant():
    c = case()
    value = message("CreateContainerRequest").FromString(c["pair"][1])
    value.config.mounts.add(container_path="/dev/termination-log", host_path="/TEST/runtime-log")
    c["pair"] = (c["pair"][0], value.SerializeToString(deterministic=True))
    assert verify(c)
    assert not c["graph"].attempted


@pytest.mark.parametrize("field", ["labels", "annotations"])
def test_pre_store_snapshot_uses_last_verified_Pod_not_stale_first_metadata(field):
    c = case()
    api = c["graph"].upstream
    original = api.request
    reads = 0

    def request(method, path, body=None):
        nonlocal reads
        if path.endswith("/pods/original-pod"):
            reads += 1
            if reads == 2:
                c["pod"]["metadata"].setdefault(field, {})["nonplatform-late-change"] = "new"
        return original(method, path, body)

    api.request = request  # Explicit TEST race at the last graph read.
    with pytest.raises(module.RuntimeMemberRequestError):
        verify(c)
    assert reads == 2 and not c["graph"].attempted and c["graph"].receipt is None


def test_admission_cannot_add_unapproved_resource_even_with_self_consistent_full_packet():
    c = case()
    resources = c["pod"]["spec"]["containers"][0]["resources"]
    for kind in ("requests", "limits"):
        resources[kind]["example.test/extra-device"] = "1"
    with pytest.raises(module.RuntimeMemberRequestError):
        verify(c)
    assert not c["graph"].attempted


def test_official_GPU_execution_always_passes_original_template_and_environment(
    tmp_path, monkeypatch
):
    from dataclasses import asdict

    from gpu_platform_agent import runtime_gpu_host_execution as host
    from gpu_platform_agent.scoped_runc import DirectoryPin

    c = case()
    tmp_path.chmod(0o700)
    frame = object.__new__(host.OriginalGPUHostExecution)
    frame.sandbox, frame.rpc_socket = object(), object()
    frame.cri_capture = None  # TEST bypasses __init__; retain explicit legacy no-custody state.
    frame.application_image = object()  # TEST constructor composition only.
    frame.value = dict(
        rpc=dict(
            pod_name="original-pod",
            sandbox_request_base64=base64.b64encode(c["pair"][0]).decode(),
            sandbox_request_sha256=digest("TEST unused transport SHA"),
            create_template_base64=base64.b64encode(c["pair"][1]).decode(),
            path=str(tmp_path / "TEST-not-opened.sock"),
            parent_pin=asdict(DirectoryPin.capture(str(tmp_path))),
            timeout=30,
        ),
        gpu=dict(runtime_environment=c["runtime"]),
    )
    retained, stages, result = [], [], object()
    frame._retain = lambda name, value: retained.append((name, value))
    frame.current = lambda: None  # TEST call-composition only; not authority.
    frame._stage = stages.append

    class Port:
        def __init__(self, **kwargs):
            self.kwargs = kwargs

        def run(self):
            return result

    monkeypatch.setattr(host, "OriginalSandboxRPC", Port)  # Actual gate tested separately.
    assert frame._run_sandbox() is result
    values = frame.sandbox_rpc.kwargs
    assert values["container_template"] == c["pair"][1]
    assert values["runtime_environment"] is frame.value["gpu"]["runtime_environment"]
    assert values["application_image"] is frame.application_image
    assert values["service"] is frame.sandbox and values["socket_pin"] is frame.rpc_socket
    assert retained == [("sandbox_rpc", frame.sandbox_rpc), ("sandbox_target", result)]
    assert stages == ["sandbox"]
