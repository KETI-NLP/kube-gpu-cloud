"""Closed wire/declaration + explicitly TEST-only coordinator ports.

No root daemon/CNI/GPU or allocation/fence/settlement positive is supplied.
Existing original service/RPC/native tests separately cover concrete owners.
"""

import base64
import hashlib
import os
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from dataclasses import asdict
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_gpu_host_execution as module
from gpu_platform_agent import runtime_gpu_host_runtime as runtime_module
from gpu_platform_agent.runtime_allocation_source import PROFILE as SOURCE_PROFILE
from gpu_platform_agent.runtime_cri import CRINativeOptions
from gpu_platform_evidence import canonical
from gpu_platform_evidence.runtime_cri_wire import (
    bind_create_template,
    create_request,
    create_template,
    message,
)
from test_gpu_device_spec import GPU, mapping
from test_runtime_cri import class_target
from test_scoped_runtime_guard import target as target


def wire(value):
    return value.SerializeToString(deterministic=True)


def encoded(raw):
    return base64.b64encode(raw).decode()


def pin(inode=1):
    return dict(device=1, inode=inode, owner=os.getuid(), mode=0o40700)


def layout(name):
    return {
        key: value
        for i, leaf in enumerate(("directory", "source_root", "launch_root", "bundle_root"))
        for key, value in (
            (leaf, "/TEST/" + name + "/" + leaf),
            (leaf + "_pin", pin(i + 1)),
        )
    }


@pytest.fixture
def declaration(target):
    target = class_target(target)
    plan = {
        name: getattr(target, name)
        for name in ("allocation_id", "group_id", "generation", "rank", "boot_id", "pod_uid")
    } | dict(
        attempt_id=str(target.binding.attempt_id),
        node_uid=target.scope.node_uid,
        device_uuids=[GPU],
        gpu=1,
        cpu=1000,
        memory=256 * 1024**2,
    )
    sandbox = message("RunPodSandboxRequest")()
    sandbox.runtime_handler = target.binding.runtime_class.handler
    sandbox.config.metadata.name = "original-pod"
    sandbox.config.metadata.uid = target.pod_uid
    sandbox.config.metadata.namespace = target.binding.namespace.name
    sandbox.config.linux.SetInParent()
    create = message("CreateContainerRequest")()
    create.sandbox_config.CopyFrom(sandbox.config)
    create.config.metadata.name = "engine"
    create.config.image.image = "TEST/image@sha256:" + "a" * 64
    security = create.config.linux.security_context
    security.readonly_rootfs = security.no_new_privs = True
    security.run_as_user.value = target.binding.run_as_user
    security.run_as_group.value = target.binding.run_as_group
    sandbox_raw, template_raw = wire(sandbox), wire(create)
    return dict(
        profile=module.PROFILE,
        binding=target.binding.model_dump(mode="json"),
        allocation_plan=plan,
        start_before=target.start_before.isoformat(),
        source=dict(
            profile=SOURCE_PROFILE,
            directory="/TEST/original-source",
            directory_pin=pin(),
            registration_file="/TEST/registration",
            registration_sha256="a" * 64,
            key_file="/TEST/source-key",
            session_id=target.boot_id,
            max_age_us=30_000_000,
            transport=dict(
                server="https://central.invalid",
                token_file="/TEST/token",
                ca_file="/TEST/ca",
                ca_sha256="b" * 64,
            ),
        ),
        permission=dict(
            server="https://central.invalid",
            token_file="/TEST/operator-token",
            ca_file="/TEST/ca",
            ca_sha256="b" * 64,
        ),
        kubernetes=dict(
            server="https://kubernetes.invalid",
            ca_file="/TEST/kube-ca",
            ca_sha256="b" * 64,
            token_file="/TEST/kube-token",
            cluster_uid=str(target.binding.cluster_uid),
            namespace=target.binding.namespace.name,
            namespace_uid=str(target.binding.namespace.uid),
        ),
        native=dict(
            binary="/TEST/native",
            binary_sha256="c" * 64,
            root="/TEST/native-root",
            root_pin=pin(),
            cri=CRINativeOptions("/TEST/shim-root").record(),
            anchor_sha256="d" * 64,
        ),
        sandbox=dict(
            archive="/TEST/pause.tar",
            reference="TEST/pause@sha256:" + "a" * 64,
            cpu_milli=100,
            memory_bytes=8 * 1024**2,
            user=dict(
                image_user="65534:65534",
                run_as_user=65534,
                run_as_group=65534,
                supplemental_groups=[],
            ),
            journal_directory="/TEST/sandbox-journal",
            key_file="/TEST/sandbox-key",
            options_base64=encoded(b"TEST options"),
            layout=layout("sandbox"),
        ),
        gpu=dict(
            archive="/TEST/application.tar",
            runtime_environment={},
            mapping=mapping(target.scope).record(),
            mounts=[],
            journal_directory="/TEST/gpu-journal",
            key_file="/TEST/gpu-key",
            options_base64=encoded(b"TEST options"),
            layout=layout("gpu"),
        ),
        network=dict(directory="/TEST/runtime/state/netns", directory_pin=pin()),
        caller=dict(
            shim_executable_sha256="e" * 64,
            shim_namespaces=[[1, 2]] * 3,
            caller_executable_sha256="f" * 64,
            argv_prefix=["/TEST/native"],
        ),
        rpc=dict(
            path="/TEST/runtime/state/containerd.sock",
            parent_pin=pin(),
            pod_name="original-pod",
            sandbox_request_base64=encoded(sandbox_raw),
            sandbox_request_sha256=hashlib.sha256(sandbox_raw).hexdigest(),
            create_template_base64=encoded(template_raw),
            create_template_sha256=hashlib.sha256(template_raw).hexdigest(),
            timeout=5,
        ),
        protected_majors=[195, 235],
    )


def policy(value):
    raw = base64.b64decode(value["rpc"]["sandbox_request_base64"])
    return module._rpc_policy(module._target(value), raw)


def test_full_declaration_detached_before_any_io(declaration, monkeypatch):
    monkeypatch.setattr(os, "open", lambda *_a, **_kw: pytest.fail("IO"))
    result = module.inputs(declaration)
    assert canonical(result) == canonical(declaration) and result is not declaration
    declaration["caller"]["argv_prefix"][0] = "changed"
    assert result["caller"]["argv_prefix"] == ["/TEST/native"]
    assert "container_id" not in result["allocation_plan"]


@pytest.mark.parametrize(
    "path,value",
    [
        ("profile", "unknown"),
        ("authority", True),
        ("callback", "module.provider"),
        ("allocation_plan.container_id", "1" * 64),
        ("allocation_plan.rank", True),
        ("allocation_plan.gpu", 0),
        ("allocation_plan.node_uid", "11111111-1111-4111-8111-111111111111"),
        ("start_before", "not a date"),
        ("source.max_age_us", True),
        ("source.directory_pin.owner", -1),
        ("permission.token_file", "/TEST/token"),
        ("permission.server", "https://other.invalid"),
        ("permission.inline_token", "TEST"),
        ("kubernetes.server", "http://remote.invalid"),
        ("kubernetes.server", "https://secret@remote.invalid"),
        ("kubernetes.server", "https://remote.invalid/path"),
        ("kubernetes.namespace", "foreign"),
        ("kubernetes.namespace_uid", "bad"),
        ("native.root", "/tmp/../other"),
        ("native.root_pin.mode", 0o40755),
        ("native.cri.no_pivot", 1),
        ("sandbox.cpu_milli", True),
        ("sandbox.memory_bytes", 1),
        ("sandbox.reference", "latest"),
        ("sandbox.user.run_as_user", -1),
        ("sandbox.options_base64", "%%%"),
        ("gpu.runtime_environment", {"KEY": "nul\0"}),
        ("gpu.mapping.scope.boot_id", "bad"),
        ("gpu.mounts", [{"destination": "/tmp", "provider": "bad"}]),
        ("network.directory", "relative"),
        ("caller.shim_namespaces", [[True, 1]] * 3),
        ("caller.argv_prefix", []),
        ("rpc.timeout", True),
        ("rpc.timeout", 61),
        ("rpc.sandbox_request_sha256", "0" * 64),
        ("rpc.create_template_sha256", "0" * 64),
        ("rpc.parent_pin.inode", 0),
        ("protected_majors", [235, 195]),
        ("protected_majors", [195, 195]),
        ("protected_majors", [True]),
    ],
)
def test_bad_inputs_rejected_before_original_runtime_or_source_io(
    declaration, monkeypatch, path, value
):
    root = declaration
    fields = path.split(".")
    for field in fields[:-1]:
        root = root[field]
    root[fields[-1]] = value
    monkeypatch.setattr(os, "open", lambda *_a, **_kw: pytest.fail("IO"))
    with pytest.raises(
        module.GPUHostExecutionError, match="^RuntimeOriginalGPUHostExecutionRejected$"
    ):
        module.inputs(declaration)


def test_only_original_sandbox_routing_field_can_be_bound(declaration):
    raw = base64.b64decode(declaration["rpc"]["create_template_base64"])
    create_template(raw, **policy(declaration))
    actual = bind_create_template(raw, sandbox_id="1" * 64, **policy(declaration))
    parsed = create_request(actual, sandbox_id="1" * 64, **policy(declaration))
    parsed.pod_sandbox_id = ""
    assert wire(parsed) == raw
    with pytest.raises(ValueError):
        create_template(actual, **policy(declaration))
    assert raw == base64.b64decode(declaration["rpc"]["create_template_base64"])


@pytest.mark.parametrize(
    "change", ["cid", "privileged", "tty", "user", "image", "caps", "foreign", "unknown-wire"]
)
def test_template_retains_all_existing_cri_semantic_gates(declaration, change):
    raw = base64.b64decode(declaration["rpc"]["create_template_base64"])
    value = message("CreateContainerRequest")()
    value.ParseFromString(raw)
    if change == "cid":
        value.pod_sandbox_id = "1" * 64
    elif change == "privileged":
        value.config.linux.security_context.privileged = True
    elif change == "tty":
        value.config.tty = True
    elif change == "user":
        value.config.linux.security_context.run_as_user.value = 0
    elif change == "image":
        value.config.image.image = ""
    elif change == "caps":
        value.config.linux.security_context.capabilities.add_capabilities.append("SYS_ADMIN")
    elif change == "foreign":
        value.sandbox_config.metadata.uid = "foreign"
    raw = wire(value) + (b"\x98\x06\x01" if change == "unknown-wire" else b"")
    with pytest.raises(ValueError):
        create_template(raw, **policy(declaration))


@pytest.fixture
def coordinator(declaration, monkeypatch):
    """All privileged/central/native ports BELOW are explicitly TEST fakes."""
    events, constructed = [], {}

    class Port:
        def __init__(self, name, **kwargs):
            self.name, self.kwargs = name, kwargs
            self.closed = False
            self.errors, self.thread = [], None
            constructed.setdefault(name, []).append(self)
            events.append(name + ".construct")

        def current(self):
            events.append(self.name + ".current")

        def before_store(self, _pod_name):
            events.append(self.name + ".before_store")

        def close(self):
            self.closed = True
            events.append(self.name + ".close")

        def install(self):
            events.append(self.name + ".install")

        def start(self, **kwargs):
            if self.name == "create":
                events.append("create.start")
                return Port("start", **kwargs)
            events.append(self.name + ".start")
            self.thread = SimpleNamespace(is_alive=lambda: True)

        def stop_worker(self):
            events.append(self.name + ".stop_worker")
            self.thread = SimpleNamespace(is_alive=lambda: False)

        def run(self):
            events.append(self.name + ".run")
            if self.name == "create":
                return "2" * 64
            return (
                SimpleNamespace(container_id="1" * 64) if self.name == "sandbox-rpc" else object()
            )

    for attribute, name in (
        ("OriginalSandboxMemberPreparation", "preparation"),
        ("OriginalSandboxCNI", "network"),
        ("SandboxOCIApproval", "approval"),
        ("OriginalSandboxInstaller", "installer"),
        ("OriginalSandboxHostReferenceCapture", "sandbox-reference"),
        ("OriginalSandboxService", "sandbox"),
        ("OriginalGPUHostNativeInputs", "native-inputs"),
        ("OriginalSandboxRPC", "sandbox-rpc"),
        ("OriginalGPUCreateRPC", "create"),
    ):

        def port(*a, _name=name, **kw):
            result = Port(_name, **kw)
            if _name == "preparation":
                # Explicit TEST central template, not runtime image authority.
                if declaration["rpc"].get("create_mode") == module.DEFERRED_CREATE:
                    reference = "TEST/image@sha256:" + "a" * 64
                else:
                    raw = base64.b64decode(declaration["rpc"]["create_template_base64"])
                    reference = message("CreateContainerRequest").FromString(raw).config.image.image
                result.prepared = SimpleNamespace(
                    record=lambda: {"template": {"spec": {"containers": [{"image": reference}]}}}
                )
            return result

        monkeypatch.setattr(module, attribute, port)
    monkeypatch.setattr(module.DaemonGRPCSocketPin, "capture", lambda *_: "TEST socket pin")
    source = Port("source")
    source.box = SimpleNamespace(
        registered={"registration": {"scope": asdict(module._target(declaration).scope)}}
    )
    source.remote = SimpleNamespace(token="TEST-source-token")
    source.head_inputs = SimpleNamespace(clock=lambda: None)
    image = Port("image")
    image.config = {"TEST": "image"}
    monkeypatch.setattr(module, "RuntimeAllocationSource", lambda _: source)
    monkeypatch.setattr(module, "read_token", lambda _: "TEST-distinct-operator-token")
    monkeypatch.setattr(module, "AuthorityRemote", lambda *a, **kw: SimpleNamespace(token=a[2]))
    monkeypatch.setattr(module, "KubernetesHTTPS", lambda _: Port("upstream"))
    monkeypatch.setattr(module.SandboxImageApproval, "from_archive", lambda *_: image)
    monkeypatch.setattr(module, "RuntimePermissionRemote", lambda *_, **kw: Port("remote", **kw))
    from gpu_platform_agent import runtime_gpu_oci

    def original_producer(execution):
        return Port("gpu-producer", execution=execution)

    monkeypatch.setattr(runtime_gpu_oci, "OriginalGPUOCIApproval", original_producer)
    runtime = object.__new__(runtime_module.OriginalGPUHostRuntime)
    runtime.execution = runtime.execution_pin = None
    runtime.host = SimpleNamespace(
        plan=SimpleNamespace(scope=module._target(declaration).scope),
        manager=SimpleNamespace(policy=object()),
        groups={"parent": SimpleNamespace(inspect=lambda: SimpleNamespace(inode=9))},
    )
    runtime._guard = lambda: nullcontext()
    runtime._local = lambda: None  # TEST-only host/S1 pins; no original host positive.
    runtime.current = lambda: events.append("runtime.current")
    runtime.process = SimpleNamespace(execution_profile="rootful-cni-v1", prefix="/TEST/runtime")
    sandbox_lease, gpu_lease = Port("sandbox-lease"), Port("gpu-lease")
    runtime.owner = SimpleNamespace(
        gpu_infrastructure=None,
        member=lambda _: sandbox_lease,
        application_plan=lambda *_: gpu_lease,
        creator_identity=object(),
        creator=object(),
        daemon_handle=object(),
    )

    def member_service(*args, **kwargs):
        assert kwargs["creation_lease"] is gpu_lease
        value = Port("gpu", **kwargs)
        value.owner = object()
        return value

    runtime.member_service = member_service
    frame = module.OriginalGPUHostExecution(runtime, declaration)
    yield frame, runtime, events, constructed, Port
    frame.close()


def test_same_source_network_owner_head_rpc_objects_and_explicit_worker_restart(coordinator):
    frame, runtime, events, objects, _ = coordinator
    result = frame.start()
    assert result is frame.application_target and runtime.execution is frame
    assert frame.native_inputs.kwargs["allocation_head_inputs"] is frame.source.head_inputs
    assert frame.gpu.kwargs["member_inputs"]["producer"] is frame.gpu_producer
    assert frame.gpu_producer.kwargs["execution"] is frame
    assert frame.gpu.kwargs["member_inputs"]["handoff"]["network_namespace"] is frame.network
    assert frame.sandbox.kwargs["factory"]["permission_remote"] is frame.remote
    assert frame.sandbox.kwargs["factory"]["host_reference"] is frame.sandbox_reference
    assert "host_reference" not in frame.gpu.kwargs["member_inputs"]["factory"]
    assert "deadline_anchor_sha256" not in frame.gpu.kwargs["member_inputs"]["factory"]
    assert frame.gpu.kwargs["member_inputs"]["factory"]["current_reader"] is None
    assert frame.sandbox_rpc.kwargs["service"] is frame.sandbox
    assert frame.create_rpc.kwargs["owner"] is frame.gpu.owner
    assert events.index("sandbox-rpc.run") < events.index("create.run") < events.index("start.run")
    assert frame.status()["execution_authority_verified"] is False
    identities = tuple(frame.resources_pin)
    before = [v for v in events if v.endswith(".run")]
    frame.restart_workers()
    assert frame.resources_pin == identities
    assert [v for v in events if v.endswith(".run")] == before
    assert len(objects["source"]) == len(objects["create"]) == len(objects["start"]) == 1
    with pytest.raises(module.GPUHostExecutionError):
        frame.start()
    assert not frame.failed
    frame.close()
    assert frame.source.closed and frame.gpu.closed and frame.sandbox.closed
    assert runtime.execution is frame and not any("runtime.stop" in v for v in events)


@pytest.mark.parametrize(
    "phase",
    [
        "runtime.current",
        "preparation.construct",
        "sandbox.construct",
        "gpu.install",
        "sandbox.start",
        "gpu.start",
        "sandbox-rpc.run",
        "create.run",
        "create.start",
        "start.run",
    ],
)
def test_partial_failure_retains_same_originals_and_attempt_no_replay(coordinator, phase):
    frame, runtime, events, _, _ = coordinator
    # Existing TEST closures use original list; instrument specific existing port.
    if phase == "runtime.current":
        runtime.current = lambda: (_ for _ in ()).throw(ValueError("TEST-private-token"))
    else:
        name, action = phase.rsplit(".", 1)
        port_class = coordinator[-1]
        original = getattr(port_class, "__init__" if action == "construct" else action)

        def fail(self, *args, **kwargs):
            value = original(self, *args, **kwargs)
            if self.name == name:
                raise ValueError("TEST-private-token")
            return value

        setattr(port_class, "__init__" if action == "construct" else action, fail)
    with pytest.raises(module.GPUHostExecutionError) as error:
        frame.start()
    assert str(error.value) == "RuntimeOriginalGPUHostExecutionRejected"
    assert frame.failed and frame.attempted and runtime.execution is frame
    retained, count = frame.resources_pin, len(events)
    with pytest.raises(module.GPUHostExecutionError):
        frame.start()
    assert frame.resources_pin == retained and len(events) == count


def test_32_start_calls_exactly_one_attempt_no_duplicate_poison(coordinator):
    frame, _, events, _, _ = coordinator

    def run(_):
        try:
            return frame.start()
        except module.GPUHostExecutionError:
            return None

    with ThreadPoolExecutor(max_workers=32) as pool:
        results = list(pool.map(run, range(32)))
    assert sum(v is not None for v in results) == 1 and not frame.failed
    assert (
        events.count("sandbox-rpc.run")
        == events.count("create.run")
        == events.count("start.run")
        == 1
    )


@pytest.mark.parametrize(
    "phase",
    ["gpu.stop_worker", "sandbox.stop_worker", "sandbox.start", "gpu.start", "source.current"],
)
def test_explicit_worker_restart_failure_retains_originals_and_never_replays_rpc(
    coordinator, phase
):
    frame, _, events, _, port_class = coordinator
    frame.start()
    retained = frame.resources_pin
    previous_rpc = [v for v in events if v.endswith(".run")]
    name, action = phase.rsplit(".", 1)
    original = getattr(port_class, action)
    calls = 0

    def fail(self, *args, **kwargs):
        nonlocal calls
        value = original(self, *args, **kwargs)
        if self.name == name:
            calls += 1
            if phase != "source.current" or calls == 2:
                raise ValueError("TEST private failure after metadata drain")
        return value

    setattr(port_class, action, fail)  # Explicit TEST ports only; no product callback injection.
    with pytest.raises(module.GPUHostExecutionError):
        frame.restart_workers()
    assert frame.failed and frame.resources_pin == retained and not frame.source.closed
    assert [v for v in events if v.endswith(".run")] == previous_rpc
    count = len(events)
    with pytest.raises(module.GPUHostExecutionError):
        frame.start()
    with pytest.raises(module.GPUHostExecutionError):
        frame.restart_workers()
    assert len(events) == count


def test_replacement_constructor_never_reopens_source(coordinator, declaration):
    frame, runtime, _, objects, _ = coordinator
    with pytest.raises(module.GPUHostExecutionError):
        module.OriginalGPUHostExecution(runtime, declaration)
    assert runtime.execution is frame and len(objects["source"]) == 1


@pytest.mark.parametrize(
    "change",
    [
        "source",
        "gpu",
        "source-head",
        "pid",
        "raw",
        "target",
        "attempted",
        "closed",
        "dead-worker",
        "worker-error",
    ],
)
def test_current_detects_retained_identity_declaration_or_worker_loss(coordinator, change):
    frame, _, _, _, _ = coordinator
    frame.start()
    if change in {"source", "gpu"}:
        old = getattr(frame, change)
        setattr(frame, change, object())
    elif change == "source-head":
        frame.source.current = lambda: (_ for _ in ()).throw(ValueError("TEST missing head"))
    elif change == "pid":
        frame.pid += 1
    elif change == "raw":
        frame.value["rpc"]["timeout"] += 1
    elif change == "target":
        frame.target = object()
    elif change == "attempted":
        frame.attempted = False
    elif change == "closed":
        frame.closed = True
    elif change == "dead-worker":
        frame.gpu.thread = SimpleNamespace(is_alive=lambda: False)
    else:
        frame.gpu.errors.append(True)
    with pytest.raises(module.GPUHostExecutionError):
        frame.current()
    # Restore only TEST mutation so fixture can drain its original ports.
    if change in {"source", "gpu"}:
        setattr(frame, change, old)
    elif change == "pid":
        frame.pid -= 1
    elif change == "closed":
        frame.closed = False


def test_close_waits_for_same_attempt_no_cancellation(coordinator):
    frame, _, _, _, port_class = coordinator
    entered, release, drained = threading.Event(), threading.Event(), threading.Event()
    original = port_class.run

    def held(self):
        if self.name == "start":
            entered.set()
            assert release.wait(20)
        return original(self)

    port_class.run = held
    with ThreadPoolExecutor(max_workers=2) as pool:
        start = pool.submit(frame.start)
        assert entered.wait(20)

        def close():
            frame.close()
            drained.set()

        closing = pool.submit(close)
        assert not drained.wait(0.05)
        release.set()
        assert start.result(20) is frame.application_target
        closing.result(20)
    assert frame.closed and drained.is_set()


@pytest.mark.parametrize("stage", ["source", "scope", "upstream", "image", "same-token"])
def test_constructor_failure_retains_same_frame_and_closes_only_existing_metadata(
    coordinator, declaration, monkeypatch, stage
):
    original, runtime, _, _, port_class = coordinator
    original.close()
    # NEW explicit TEST runtime represents a different original host fixture.
    replacement = object.__new__(runtime_module.OriginalGPUHostRuntime)
    replacement.__dict__.update(runtime.__dict__)
    runtime = replacement
    runtime.execution = runtime.execution_pin = None
    assert original.runtime.execution is original

    def fail(*_a, **_kw):
        raise ValueError("TEST-private-token")

    if stage == "source":
        monkeypatch.setattr(module, "RuntimeAllocationSource", fail)
    elif stage == "scope":
        original.source.box.registered["registration"]["scope"]["boot_id"] = "foreign"
    elif stage == "upstream":
        monkeypatch.setattr(module, "KubernetesHTTPS", fail)
    elif stage == "image":
        monkeypatch.setattr(module.SandboxImageApproval, "from_archive", fail)
    else:
        monkeypatch.setattr(module, "read_token", lambda _: original.source.remote.token)
    with pytest.raises(module.GPUHostExecutionError):
        module.OriginalGPUHostExecution(runtime, declaration)
    retained = runtime.execution
    assert retained.failed and not retained.attempted
    retained.close()
    assert retained.closed
    with pytest.raises(module.GPUHostExecutionError):
        module.OriginalGPUHostExecution(runtime, declaration)


@pytest.mark.parametrize(
    "source,options",
    [
        ("/", ["bind", "ro", "nosuid"]),
        ("/run/containerd/containerd.sock", ["bind", "ro", "nosuid"]),
        ("/var/lib/rancher/credentials", ["bind", "ro", "nosuid"]),
        ("/TEST/data", ["bind", "rw", "suid"]),
        ("/dev", ["bind", "ro", "nosuid"]),
    ],
)
def test_same_existing_mount_privilege_policy_before_host_effects(declaration, source, options):
    declaration["gpu"]["mounts"] = [
        dict(destination="/data", type="bind", source=source, options=options)
    ]
    with pytest.raises(module.GPUHostExecutionError):
        module.inputs(declaration)


@pytest.mark.parametrize("changed", [None, "source", "image"])
def test_real_existing_outbox_image_and_distinct_operator_transport_no_http_or_host_effect(
    declaration, tmp_path, monkeypatch, changed
):
    from gpu_platform_agent.allocation_outbox import AllocationOutbox
    from test_allocation_authority_provider import source_registration
    from test_allocation_outbox import value
    from test_runtime_allocation_source import record
    from test_runtime_sandbox_image import approved

    target = module._target(declaration)
    key, registered = source_registration(target.scope.node_uid, target.scope.boot_id, GPU)
    registered["registration"]["scope"] = asdict(target.scope)
    box = AllocationOutbox(tmp_path / "original", registered, key)
    item = value(registered)
    box.append(item)
    box.close()
    declaration["source"] = record(
        tmp_path / "original", registered, key, item["session_id"], tmp_path
    )
    token = tmp_path / "operator-token"
    token.write_bytes(b"TEST-distinct-operator")
    token.chmod(0o600)
    declaration["permission"] = declaration["source"]["transport"] | {"token_file": str(token)}
    (tmp_path / "pause").mkdir(mode=0o700)
    image = approved(
        tmp_path / "pause", architecture=target.binding.nodes[target.rank].architecture
    )
    declaration["sandbox"]["archive"] = image.archive
    declaration["sandbox"]["reference"] = image.reference
    original_bytes = (tmp_path / "original" / "allocation.sqlite").read_bytes()
    runtime = object.__new__(runtime_module.OriginalGPUHostRuntime)
    runtime.execution = runtime.execution_pin = None
    runtime.host = SimpleNamespace(plan=SimpleNamespace(scope=target.scope))
    runtime._guard = lambda: nullcontext()
    runtime._local = runtime.current = lambda: None  # TEST host pins only, not actual admission.
    monkeypatch.setattr(
        module, "KubernetesHTTPS", lambda _: object()
    )  # TEST unopened cluster port.
    monkeypatch.setattr(module.AuthorityRemote, "request", lambda *_a, **_kw: pytest.fail("HTTP"))
    frame = module.OriginalGPUHostExecution(runtime, declaration)
    frame.current()
    assert frame.remote.transport is frame.permission_transport
    assert frame.remote.transport is not frame.source.remote
    assert frame.native_inputs is None and not frame.attempted
    assert frame.source.box.registered == registered and frame.sandbox_image.config == image.config
    if changed == "source":
        old = tmp_path / "original" / "allocation.sqlite"
        saved = tmp_path / "original" / "retained.sqlite"
        old.rename(saved)
        try:
            with pytest.raises(module.GPUHostExecutionError):
                frame.current()
        finally:
            saved.rename(old)
    elif changed == "image":
        from pathlib import Path

        path = Path(image.archive)
        path.write_bytes(b"TEST changed image")
        with pytest.raises(module.GPUHostExecutionError):
            frame.current()
    frame.close()
    assert frame.source.closed and runtime.execution is frame
    assert (tmp_path / "original" / "allocation.sqlite").read_bytes() == original_bytes
