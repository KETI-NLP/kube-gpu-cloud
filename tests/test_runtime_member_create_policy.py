"""TEST central/Pod/execution positives; no actual host mount/GPU authority."""

import base64
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from copy import deepcopy
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_member_resolution as resolution
from gpu_platform_agent.runtime_gpu_host_execution import OriginalGPUHostExecution, inputs
from gpu_platform_agent.runtime_member_create_policy import compile_opaque
from gpu_platform_agent.runtime_member_preparation import PreparedRuntimeMember
from gpu_platform_agent.runtime_termination_mount import PROFILE, residue
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.runtime_cri_policy import create_policy
from gpu_platform_evidence.runtime_cri_wire import create_opaque_policy, message
from runtime_member_fixture import member_fixture
from test_runtime_gpu_host_execution import declaration as declaration
from test_runtime_gpu_host_execution import target as target
from test_runtime_member_resolution_startup import envelope, pending, reader

RECIPE = {"pods_directory": "/var/lib/kubelet/pods"}
BASE = {
    "log_path": "engine/0.log",
    "annotations": {"operator.example/policy": "independent"},
    "linux": {"security_context": {"no_new_privs": True}},
    "mounts": [
        {"container_path": "/tmp"},
        {"container_path": "/etc/hosts", "selinux_relabel": True},
        {"container_path": "/dev/termination-log", "selinux_relabel": True},
        {"container_path": "/approved", "host_path": "/TEST/independent", "readonly": True},
    ],
}


def case(declaration):
    value, member = pending(declaration)
    value["create_member_fields"] = deepcopy(RECIPE)
    raw = create_policy(BASE)
    policy = message("CreateContainerRequest").FromString(raw)
    security = policy.config.linux.security_context
    security.readonly_rootfs = True
    security.run_as_user.value = member.binding.run_as_user
    security.run_as_group.value = member.binding.run_as_group
    raw = create_opaque_policy(policy.SerializeToString(deterministic=True))
    value["rpc"]["create_opaque_base64"] = base64.b64encode(raw).decode()
    termination = {
        "profile": PROFILE,
        **RECIPE,
        "pods_directory_pin": {"device": 1, "inode": 2, "owner": os.getuid(), "mode": 0o40750},
    }
    value["rpc"]["termination_mount"] = termination
    record = member_fixture(member)[0].prepared.record()
    spec = record["template"]["spec"]
    spec["containers"][0]["volumeMounts"] = [{"name": "scratch", "mountPath": "/tmp"}]
    spec["volumes"] = [
        {"name": "scratch", "emptyDir": {"medium": "Memory", "sizeLimit": "33554432"}}
    ]
    record["template_sha256"] = digest(record["template"])
    prepared = PreparedRuntimeMember(member.sha256, canonical(record).decode())
    graph, _, objects, _ = member_fixture(member, prepared)
    pod = next(v for v in objects.values() if v["kind"] == "Pod")
    remote, queries = reader(member)
    original = remote.resolve_member

    def resolve(selector, *, current):
        original(selector, current=current)
        return member, prepared

    remote.resolve_member = resolve
    remote.prepare_member = lambda *_a, **_kw: prepared
    return value, member, raw, termination, prepared, graph, pod, remote, queries


def test_actual_paths_only_all_independent_bytes_preserved_and_recipe_removed(
    declaration, monkeypatch
):
    value, member, raw, termination, _, graph, _, remote, queries = case(declaration)
    original = canonical(value)
    monkeypatch.setattr(resolution, "KubernetesHTTPS", lambda _c: graph.upstream)
    bound = resolution.bind_execution(value, remote, current=lambda: None)
    assert queries == [value["member_selector"]] and canonical(value) == original
    assert "create_member_fields" not in bound and inputs(bound) == bound
    output = base64.b64decode(bound["rpc"]["create_opaque_base64"])
    request = message("CreateContainerRequest").FromString(output)
    mounts = {m.container_path: m for m in request.config.mounts}
    prefix = RECIPE["pods_directory"] + "/" + member.pod_uid
    assert mounts["/tmp"].host_path == prefix + "/volumes/kubernetes.io~empty-dir/scratch"
    assert mounts["/etc/hosts"].host_path == prefix + "/etc-hosts"
    assert mounts["/dev/termination-log"].host_path == ""
    assert residue(output, termination, member.pod_uid, approved=True) == output
    assert not request.pod_sandbox_id and not request.HasField("sandbox_config")
    for path in ("/tmp", "/etc/hosts"):
        mounts[path].ClearField("host_path")
    assert create_opaque_policy(request.SerializeToString(deterministic=True)) == raw


def test_both_member_recipes_share_actual_central_and_Pod_graph(declaration, monkeypatch):
    from gpu_platform_evidence.runtime_cri_policy import sandbox_policy
    from gpu_platform_evidence.runtime_kubelet_annotations import PROFILE as ANNOTATIONS

    value, member, _, _, prepared, _, _, remote, queries = case(declaration)
    record = prepared.record()
    template = record["template"]
    template["metadata"]["labels"]["gpu-platform.dev/group-attempt"] = member.group_id
    template["metadata"]["annotations"] = {
        "gpu-platform.dev/revision": member.binding.revision_sha256,
        "gpu-platform.dev/deadline": member.binding.deadline.isoformat(),
    }
    quantities = {"cpu": "1000m", "memory": "256Mi"}
    template["spec"]["containers"][0]["resources"] = {"requests": quantities, "limits": quantities}
    record["template_sha256"] = digest(template)
    fresh = PreparedRuntimeMember(member.sha256, canonical(record).decode())
    graph, _, objects, _ = member_fixture(member, fresh)
    pod = next(v for v in objects.values() if v["kind"] == "Pod")
    pod["metadata"]["annotations"] = deepcopy(template["metadata"]["annotations"])
    value["sandbox_member_fields"] = {"pod_log_root": "/var/log/pods", "cgroup_driver": "systemd"}
    value["rpc"]["kubelet_annotations"] = {"profile": ANNOTATIONS}
    value["rpc"]["sandbox_opaque_base64"] = base64.b64encode(sandbox_policy({})).decode()
    original = remote.resolve_member

    def resolve(selector, *, current):
        original(selector, current=current)
        return member, fresh

    remote.resolve_member = resolve
    remote.prepare_member = lambda *_a, **_kw: fresh
    monkeypatch.setattr(resolution, "KubernetesHTTPS", lambda _c: graph.upstream)
    bound = resolution.bind_execution(value, remote, current=lambda: None)
    assert queries == [value["member_selector"]]
    assert "create_member_fields" not in bound and "sandbox_member_fields" not in bound
    sandbox = message("RunPodSandboxRequest").FromString(
        base64.b64decode(bound["rpc"]["sandbox_opaque_base64"])
    )
    create = message("CreateContainerRequest").FromString(
        base64.b64decode(bound["rpc"]["create_opaque_base64"])
    )
    assert sandbox.config.labels["io.kubernetes.pod.uid"] == member.pod_uid
    assert create.config.mounts[0].host_path.startswith(
        RECIPE["pods_directory"] + "/" + member.pod_uid + "/"
    )


def test_existing_exact_quantity_projection_accepts_API_canonical_scratch_size(declaration):
    _, member, raw, termination, prepared, _, pod, _, _ = case(declaration)
    pod["spec"]["volumes"][0]["emptyDir"]["sizeLimit"] = "32Mi"
    assert compile_opaque(
        RECIPE, raw, termination, target=member, prepared=prepared, pod=pod, pod_name="original-pod"
    )
    pod["spec"]["volumes"][0]["emptyDir"]["sizeLimit"] = "31Mi"
    with pytest.raises(ValueError):
        compile_opaque(
            RECIPE,
            raw,
            termination,
            target=member,
            prepared=prepared,
            pod=pod,
            pod_name="original-pod",
        )


@pytest.mark.parametrize("bad", ["root", "unknown", "null", "termination", "pin", "missing"])
def test_bad_recipe_rejects_before_query(declaration, bad):
    value, _, _, _, _, _, _, remote, queries = case(declaration)
    if bad == "root":
        value["create_member_fields"]["pods_directory"] = "/other"
    elif bad == "unknown":
        value["create_member_fields"]["future_uid"] = "invented"
    elif bad == "null":
        value["create_member_fields"] = None
    elif bad == "termination":
        value["rpc"]["termination_mount"]["pods_directory"] = "/other"
    elif bad == "pin":
        value["rpc"]["termination_mount"]["pods_directory_pin"]["mode"] = 0o40777
    else:
        del value["rpc"]["termination_mount"]
    with pytest.raises(ValueError):
        resolution.bind_execution(value, remote, current=lambda: None)
    assert queries == []


@pytest.mark.parametrize("bad", ["overwrite", "duplicate", "missing", "readonly", "termination"])
def test_bad_operator_mount_base_rejects_before_query(declaration, bad):
    value, _, _, _, _, _, _, remote, queries = case(declaration)
    config = deepcopy(BASE)
    if bad == "overwrite":
        config["mounts"][0]["host_path"] = "/future/uid"
    elif bad == "duplicate":
        config["mounts"].append(deepcopy(config["mounts"][0]))
    elif bad == "missing":
        config["mounts"].pop(1)
    elif bad == "readonly":
        config["mounts"][0]["readonly"] = True
    else:
        config["mounts"][2]["host_path"] = "/future/random"
    value["rpc"]["create_opaque_base64"] = base64.b64encode(create_policy(config)).decode()
    with pytest.raises(ValueError):
        resolution.bind_execution(value, remote, current=lambda: None)
    assert queries == []


@pytest.mark.parametrize(
    "bad",
    [
        "uid",
        "namespace",
        "node",
        "deleting",
        "host",
        "aliases",
        "init",
        "scratch",
        "subpath",
        "volume",
        "medium",
        "override",
        "central",
    ],
)
def test_member_mismatch_never_compiles_mount_approval(declaration, bad):
    value, member, raw, termination, prepared, _, pod, _, _ = case(declaration)
    if bad == "uid":
        pod["metadata"]["uid"] = "22222222-2222-4222-8222-222222222222"
    elif bad == "namespace":
        pod["metadata"]["namespace"] = "other"
    elif bad == "node":
        pod["spec"]["nodeName"] = "other"
    elif bad == "deleting":
        pod["metadata"]["deletionTimestamp"] = "2026-01-01T00:00:00Z"
    elif bad == "host":
        pod["spec"]["hostNetwork"] = True
    elif bad == "aliases":
        pod["spec"]["hostAliases"] = [{"ip": "127.0.0.1", "hostnames": ["other"]}]
    elif bad == "init":
        pod["spec"]["initContainers"] = [{"name": "foreign"}]
    elif bad == "scratch":
        pod["spec"]["containers"][0]["volumeMounts"][0]["name"] = "other"
    elif bad == "subpath":
        pod["spec"]["containers"][0]["volumeMounts"][0]["subPath"] = "foreign"
    elif bad == "volume":
        pod["spec"]["volumes"][0]["hostPath"] = {"path": "/"}
    elif bad == "medium":
        pod["spec"]["volumes"][0]["emptyDir"]["medium"] = ""
    elif bad == "override":
        pod["spec"]["containers"][0]["volumeMounts"].append(
            {"name": "other", "mountPath": "/etc/hosts"}
        )
    else:
        prepared = PreparedRuntimeMember(member.sha256, "{}")
    with pytest.raises((ValueError, KeyError)):
        compile_opaque(
            value["create_member_fields"],
            raw,
            termination,
            target=member,
            prepared=prepared,
            pod=pod,
            pod_name="original-pod",
        )


@pytest.mark.parametrize("change", ["mount", "volume", "uid", "annotation", "central"])
def test_graph_or_central_cross_read_drift_blocks_before_startup(declaration, monkeypatch, change):
    value, _, _, _, prepared, graph, pod, remote, _ = case(declaration)
    original = remote.prepare_member

    def drift(*args, **kwargs):
        if change == "mount":
            pod["spec"]["containers"][0]["volumeMounts"][0]["readOnly"] = True
        elif change == "volume":
            pod["spec"]["volumes"][0]["emptyDir"]["sizeLimit"] = "1"
        elif change == "uid":
            pod["metadata"]["uid"] = "22222222-2222-4222-8222-222222222222"
        elif change == "annotation":
            pod["metadata"].setdefault("annotations", {})["foreign"] = "changed"
        else:
            return PreparedRuntimeMember(prepared.target_sha256, "{}")
        return original(*args, **kwargs)

    remote.prepare_member = drift
    monkeypatch.setattr(resolution, "KubernetesHTTPS", lambda _c: graph.upstream)
    with pytest.raises(ValueError):
        resolution.bind_execution(value, remote, current=lambda: None)


def test_bound_rejects_recipe_and_32_compilers_do_not_open_paths(declaration, monkeypatch):
    value, member, raw, termination, prepared, graph, pod, remote, _ = case(declaration)
    monkeypatch.setattr(resolution, "KubernetesHTTPS", lambda _c: graph.upstream)
    bound = resolution.bind_execution(value, remote, current=lambda: None)
    bound["create_member_fields"] = deepcopy(RECIPE)
    with pytest.raises(ValueError):
        inputs(bound)
    before = canonical(pod)
    monkeypatch.setattr(os, "open", lambda *_a, **_kw: pytest.fail("unexpected host I/O"))

    def build(_):
        return compile_opaque(
            RECIPE,
            raw,
            termination,
            target=member,
            prepared=prepared,
            pod=pod,
            pod_name="original-pod",
        )

    with ThreadPoolExecutor(max_workers=32) as pool:
        result = list(pool.map(build, range(32)))
    assert len(set(result)) == 1 and canonical(pod) == before


def test_two_new_processes_compile_same_policy_without_received_request(declaration, tmp_path):
    _, member, raw, termination, prepared, _, pod, _, _ = case(declaration)
    path = tmp_path / "independent.json"
    document = dict(
        target=member.record(),
        recipe=RECIPE,
        raw=base64.b64encode(raw).decode(),
        termination=termination,
        prepared=prepared.record(),
        pod=pod,
    )
    path.write_bytes(canonical(document))
    code = """
import base64,json,sys
from pathlib import Path
from gpu_platform_agent.runtime_member_create_policy import compile_opaque
from gpu_platform_agent.runtime_member_preparation import PreparedRuntimeMember
from gpu_platform_agent.runtime_sandbox_member import SandboxMemberTarget
from gpu_platform_evidence import canonical
v=json.loads(Path(sys.argv[1]).read_bytes());t=SandboxMemberTarget.from_record(v['target']);p=PreparedRuntimeMember(t.sha256,canonical(v['prepared']).decode())
print(base64.b64encode(compile_opaque(v['recipe'],base64.b64decode(v['raw']),v['termination'],target=t,prepared=p,pod=v['pod'],pod_name='original-pod')).decode())
"""
    results = [
        subprocess.run([sys.executable, "-I", "-B", "-c", code, str(path)], capture_output=True)
        for _ in range(2)
    ]
    assert all(r.returncode == 0 for r in results) and results[0].stdout == results[1].stdout
    assert path.read_bytes() == canonical(document)


@pytest.mark.parametrize(
    "bad",
    [
        None,
        "scratch",
        "hosts",
        "flags",
        "log",
        "annotation",
        "device",
        "privileged",
        "other-mount",
        "termination-uid",
        "termination-leaf",
    ],
)
def test_received_create_stays_exact_except_existing_termination_class(
    declaration, monkeypatch, bad
):
    value, member, _, _, _, graph, _, remote, _ = case(declaration)
    monkeypatch.setattr(resolution, "KubernetesHTTPS", lambda _c: graph.upstream)
    bound = resolution.bind_execution(value, remote, current=lambda: None)
    frame = object.__new__(OriginalGPUHostExecution)
    frame.value, frame.target = bound, member
    frame.materialized_sandbox = base64.b64decode(declaration["rpc"]["sandbox_request_base64"])
    frame.sandbox_target = SimpleNamespace(container_id="a" * 64)
    request = message("CreateContainerRequest").FromString(
        base64.b64decode(bound["rpc"]["create_opaque_base64"])
    )
    request.pod_sandbox_id = frame.sandbox_target.container_id
    request.sandbox_config.CopyFrom(
        message("RunPodSandboxRequest").FromString(frame.materialized_sandbox).config
    )
    request.config.metadata.name = "engine"
    request.config.image.image = "TEST/independent-image"
    mounts = {m.container_path: m for m in request.config.mounts}
    mounts["/dev/termination-log"].host_path = (
        RECIPE["pods_directory"] + "/" + member.pod_uid + "/containers/engine/1234abcd"
    )
    frame.check_deferred_create(request.SerializeToString(deterministic=True))
    if bad == "scratch":
        mounts["/tmp"].host_path += "-other"
    elif bad == "hosts":
        mounts["/etc/hosts"].host_path = "/etc/hosts"
    elif bad == "flags":
        mounts["/etc/hosts"].selinux_relabel = False
    elif bad == "log":
        request.config.log_path = "engine/1.log"
    elif bad == "annotation":
        request.config.annotations["operator.example/policy"] = "other"
    elif bad == "device":
        request.config.devices.add(host_path="/dev/other", container_path="/dev/other")
    elif bad == "privileged":
        request.config.linux.security_context.privileged = True
    elif bad == "other-mount":
        mounts["/approved"].host_path = "/"
    elif bad == "termination-uid":
        mounts[
            "/dev/termination-log"
        ].host_path = "/var/lib/kubelet/pods/other/containers/engine/1234abcd"
    elif bad == "termination-leaf":
        mounts["/dev/termination-log"].host_path += "Z"
    else:
        mounts["/dev/termination-log"].host_path = (
            mounts["/dev/termination-log"].host_path[:-8] + "abcdef12"
        )
    incoming = request.SerializeToString(deterministic=True)
    if bad is None:
        # Pure class equality only: existing full-wire/S1 one-attempt checks
        # separately deny a second actual Create with a different random leaf.
        frame.check_deferred_create(incoming)
    else:
        with pytest.raises(ValueError):
            frame.check_deferred_create(incoming)
    assert request.SerializeToString(deterministic=True) == incoming


@pytest.mark.parametrize("wrapped", [False, True])
@pytest.mark.parametrize("race", [None, "input", "token", "ca"])
def test_official_prelude_keeps_same_kernel_input_and_credential_custody(
    declaration, tmp_path, monkeypatch, wrapped, race
):
    from gpu_platform_agent import authority_relay
    from gpu_platform_agent.runtime_host_owned_command import _Custody
    from gpu_platform_agent.runtime_permission_reader import RuntimePermissionRemote

    whole, path, member, token, ca = envelope(tmp_path, declaration)
    value, _, _, _, original_prepared, _, _, _, _ = case(declaration)
    prepared = PreparedRuntimeMember(member.sha256, canonical(original_prepared.record()).decode())
    graph, _, _, _ = member_fixture(member, prepared)
    execution = whole["startup"]["execution"]
    execution["create_member_fields"] = value["create_member_fields"]
    for key in ("create_opaque_base64", "termination_mount"):
        execution["rpc"][key] = value["rpc"][key]
    if wrapped:
        whole["startup"] = {
            "profile": "gpu-platform-original-gpu-host-environment/v1",
            "startup": whole["startup"],
            "cgroup_view": {},
        }
    path.write_bytes(canonical(whole))
    original = authority_relay.AuthorityRemote
    monkeypatch.setattr(
        authority_relay,
        "AuthorityRemote",
        lambda *_a, **_kw: original("allocation", "http://127.0.0.1", "TEST"),
    )

    def resolved(_self, _selector, *, current):
        current()
        changed = {"input": path, "token": token, "ca": ca}.get(race)
        if changed is not None:
            changed.write_bytes(b"TEST replaced original input")
        current()
        return member, prepared

    monkeypatch.setattr(RuntimePermissionRemote, "resolve_member", resolved)
    monkeypatch.setattr(RuntimePermissionRemote, "prepare_member", lambda *_a, **_kw: prepared)
    monkeypatch.setattr(resolution, "KubernetesHTTPS", lambda _c: graph.upstream)
    with ExitStack() as stack:
        custody = _Custody(stack)
        custody.retain(str(path), 2 * 1024**2)
        if race is not None:
            with pytest.raises(ValueError):
                resolution.resolve_startup(whole, custody, "--serve-kubelet")
        else:
            result = resolution.resolve_startup(whole, custody, "--serve-kubelet")
            startup = result["startup"]["startup"] if wrapped else result["startup"]
            assert "create_member_fields" not in startup["execution"]
            assert len(custody.files) == 5 and custody.actor is None
            output = message("CreateContainerRequest").FromString(
                base64.b64decode(startup["execution"]["rpc"]["create_opaque_base64"])
            )
            assert output.config.mounts[0].host_path.startswith(
                RECIPE["pods_directory"] + "/" + member.pod_uid + "/"
            )
            custody.current()
