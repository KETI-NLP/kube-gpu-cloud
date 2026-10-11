"""Actual-shaped TEST central/Pod recipe; no real native/GPU/return grant."""

import base64
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from copy import deepcopy
from dataclasses import replace

import pytest
from gpu_platform_agent import runtime_member_resolution as resolution
from gpu_platform_agent.runtime_gpu_host_execution import OriginalGPUHostExecution
from gpu_platform_agent.runtime_member_preparation import PreparedRuntimeMember
from gpu_platform_agent.runtime_member_sandbox_policy import compile_opaque
from gpu_platform_agent.runtime_permission_reader import (
    RuntimePermissionError,
    RuntimePermissionRemote,
)
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.runtime_cri_policy import sandbox_policy
from gpu_platform_evidence.runtime_cri_wire import message, sandbox_opaque_policy
from gpu_platform_evidence.runtime_kubelet_annotations import PROFILE
from runtime_member_fixture import member_fixture
from test_runtime_gpu_host_execution import declaration as declaration
from test_runtime_gpu_host_execution import target as target
from test_runtime_member_resolution_startup import envelope, pending, reader

RECIPE = {"pod_log_root": "/var/log/pods", "cgroup_driver": "systemd"}
BASE = {
    "dns_config": {"servers": ["10.43.0.10"], "options": ["ndots:5"]},
    "linux": {"security_context": {"namespace_options": {"pid": 1}}},
    "annotations": {"operator.example/policy": "original"},
}


def setup_case(declaration, rank=0):
    value, member = pending(declaration)
    member = replace(member, rank=rank)
    value["member_selector"].update(rank=rank, node_uid=member.scope.node_uid)
    value["gpu"]["mapping"]["scope"]["node_uid"] = member.scope.node_uid
    value["sandbox_member_fields"] = deepcopy(RECIPE)
    value["rpc"]["kubelet_annotations"] = {"profile": PROFILE}
    raw = sandbox_policy(BASE)
    value["rpc"]["sandbox_opaque_base64"] = base64.b64encode(raw).decode()
    template = member_fixture(member)[0].prepared.record()
    template["template"]["metadata"]["labels"]["gpu-platform.dev/group-attempt"] = member.group_id
    template["template"]["metadata"]["annotations"] = {
        "gpu-platform.dev/revision": member.binding.revision_sha256,
        "gpu-platform.dev/deadline": member.binding.deadline.isoformat(),
    }
    quantities = {"cpu": "1000m", "memory": "256Mi"}
    template["template"]["spec"]["containers"][0]["resources"] = {
        "requests": deepcopy(quantities),
        "limits": deepcopy(quantities),
    }
    template["template_sha256"] = digest(template["template"])
    prepared = PreparedRuntimeMember(member.sha256, canonical(template).decode())
    graph, _, objects, calls = member_fixture(member, prepared)
    pod = objects["/api/v1/namespaces/" + member.binding.namespace.name + "/pods/original-pod"]
    pod["metadata"]["annotations"] = (
        template["template"]["metadata"]["annotations"] | BASE["annotations"]
    )
    remote, queries = reader(member)
    original = remote.resolve_member

    def resolve(selector, *, current):
        original(selector, current=current)
        return member, prepared

    remote.resolve_member = resolve
    remote.prepare_member = lambda *_a, **_kw: prepared
    return value, member, raw, graph, pod, remote, queries, calls


@pytest.mark.parametrize("rank", [0, 1])
def test_bind_only_real_member_strings_preserve_all_other_runtime_fields(
    declaration, monkeypatch, rank
):
    value, member, raw, graph, pod, remote, queries, _ = setup_case(declaration, rank)
    before = canonical(value)
    monkeypatch.setattr(resolution, "KubernetesHTTPS", lambda _c: graph.upstream)
    result = resolution.bind_execution(value, remote, current=lambda: None)
    assert canonical(value) == before and "sandbox_member_fields" not in result
    assert queries == [value["member_selector"]]
    output = base64.b64decode(result["rpc"]["sandbox_opaque_base64"])
    assert sandbox_opaque_policy(output) == output
    config = message("RunPodSandboxRequest").FromString(output).config
    assert config.hostname == pod["metadata"]["name"]
    assert (
        config.log_directory
        == "/var/log/pods/" + member.binding.namespace.name + "_original-pod_" + member.pod_uid
    )
    assert (
        config.linux.cgroup_parent
        == "/kubepods.slice/kubepods-pod" + member.pod_uid.replace("-", "_") + ".slice"
    )
    assert config.labels["io.kubernetes.pod.uid"] == member.pod_uid
    assert config.labels["gpu-platform.dev/role"] == ("leader" if rank == 0 else "worker")
    assert dict(config.annotations) == pod["metadata"]["annotations"]
    assert not config.HasField("metadata")
    config.ClearField("labels")
    config.ClearField("hostname")
    config.ClearField("log_directory")
    config.linux.ClearField("cgroup_parent")
    for key in ("gpu-platform.dev/revision", "gpu-platform.dev/deadline"):
        del config.annotations[key]
    original_config = message("RunPodSandboxRequest").FromString(raw).config
    assert config.SerializeToString(deterministic=True) == original_config.SerializeToString(
        deterministic=True
    )
    for key in set(value) - {
        "profile",
        "bound_profile",
        "member_selector",
        "allocation_plan",
        "sandbox_member_fields",
        "rpc",
    }:
        assert canonical(result[key]) == canonical(value[key])


@pytest.mark.parametrize(
    "bad",
    [
        None,
        {},
        {"pod_log_root": "/tmp", "cgroup_driver": "systemd"},
        {"pod_log_root": "/var/log/pods", "cgroup_driver": "cgroupfs"},
        {**RECIPE, "uid": "future"},
        {**RECIPE, "profile": "foreign"},
    ],
)
def test_invalid_recipe_rejects_before_central_or_IO(declaration, bad):
    value, _, _, _, _, remote, queries, _ = setup_case(declaration)
    value["sandbox_member_fields"] = bad
    with pytest.raises(ValueError):
        resolution.bind_execution(value, remote, current=lambda: None)
    assert queries == []


@pytest.mark.parametrize(
    "config",
    [
        {"hostname": "invented"},
        {"log_directory": "/future/UID"},
        {"labels": {"io.kubernetes.pod.uid": "future"}},
        {"linux": {"cgroup_parent": "/invented"}},
        {"annotations": {"gpu-platform.dev/deadline": "future"}},
        {"annotations": {"gpu-platform.dev/revision": "future"}},
    ],
)
def test_no_overwrite_of_independently_declared_member_fields(declaration, config):
    value, _, _, _, _, remote, queries, _ = setup_case(declaration)
    value["rpc"]["sandbox_opaque_base64"] = base64.b64encode(sandbox_policy(config)).decode()
    with pytest.raises(ValueError):
        resolution.bind_execution(value, remote, current=lambda: None)
    assert queries == []


def test_recipe_requires_original_annotation_mode_and_cannot_enter_bound_execution(declaration):
    value, _, _, _, _, remote, queries, _ = setup_case(declaration)
    del value["rpc"]["kubelet_annotations"]
    with pytest.raises(ValueError):
        resolution.bind_execution(value, remote, current=lambda: None)
    assert queries == []
    from gpu_platform_agent.runtime_gpu_host_execution import inputs

    declaration["sandbox_member_fields"] = RECIPE
    with pytest.raises(ValueError):
        inputs(declaration)


@pytest.mark.parametrize(
    "bad",
    [
        "UID",
        "name",
        "namespace",
        "deleting",
        "node",
        "hostname",
        "FQDN",
        "QoS",
        "pod-resources",
        "init",
        "ephemeral",
        "revision",
        "deadline",
        "annotation",
        "role",
        "group",
    ],
)
def test_bad_actual_member_or_central_fields_never_become_policy(declaration, bad):
    _, member, raw, graph, pod, _, _, _ = setup_case(declaration)
    pod = deepcopy(pod)
    record = graph.prepared.record()
    if bad in {"UID", "name", "namespace"}:
        pod["metadata"][{"UID": "uid", "name": "name", "namespace": "namespace"}[bad]] = "foreign"
    elif bad == "deleting":
        pod["metadata"]["deletionTimestamp"] = "2026-01-01T00:00:00Z"
    elif bad == "node":
        pod["spec"]["nodeName"] = "foreign"
    elif bad == "hostname":
        pod["spec"]["hostname"] = "foreign"
    elif bad == "FQDN":
        pod["spec"]["setHostnameAsFQDN"] = True
    elif bad == "QoS":
        pod["spec"]["containers"][0]["resources"]["requests"]["cpu"] = "500m"
    elif bad == "pod-resources":
        pod["spec"]["resources"] = {"limits": {"cpu": "1"}}
    elif bad in {"init", "ephemeral"}:
        pod["spec"]["initContainers" if bad == "init" else "ephemeralContainers"] = [
            {"name": "extra"}
        ]
    elif bad == "annotation":
        pod["metadata"]["annotations"]["incoming.example/self-approve"] = "privilege"
    elif bad in {"role", "group"}:
        record["template"]["metadata"]["labels"][
            "gpu-platform.dev/role" if bad == "role" else "gpu-platform.dev/group-attempt"
        ] = "foreign"
    else:
        record["template"]["metadata"]["annotations"]["gpu-platform.dev/" + bad] = "foreign"
    prepared = PreparedRuntimeMember(member.sha256, canonical(record).decode())
    with pytest.raises(ValueError):
        compile_opaque(
            RECIPE, raw, target=member, prepared=prepared, pod=pod, pod_name="original-pod"
        )


@pytest.mark.parametrize(
    "change", ["labels", "annotations", "security", "resources", "uid", "owner"]
)
def test_cross_graph_read_drift_blocks_compilation_before_startup(declaration, monkeypatch, change):
    value, _, _, graph, pod, remote, _, _ = setup_case(declaration)
    original = remote.prepare_member

    def drift(*args, **kwargs):
        if change == "labels":
            pod["metadata"]["labels"]["monitor.example/extra"] = "changed"
        elif change == "annotations":
            pod["metadata"]["annotations"]["operator.example/policy"] = "changed"
        elif change == "security":
            pod["spec"]["hostPID"] = True
        elif change == "resources":
            pod["spec"]["containers"][0]["resources"]["limits"]["cpu"] = "2"
        elif change == "uid":
            pod["metadata"]["uid"] = "22222222-2222-4222-8222-222222222222"
        else:
            pod["metadata"]["ownerReferences"][0]["uid"] = "22222222-2222-4222-8222-222222222222"
        return original(*args, **kwargs)

    remote.prepare_member = drift
    monkeypatch.setattr(resolution, "KubernetesHTTPS", lambda _c: graph.upstream)
    before = canonical(value)
    with pytest.raises(ValueError):
        resolution.bind_execution(value, remote, current=lambda: None)
    assert canonical(value) == before and graph.receipt is None and not graph.attempted


def test_central_recheck_revocation_never_publishes_compiled_policy(declaration, monkeypatch):
    value, _, _, graph, _, remote, _, _ = setup_case(declaration)

    def revoked(*_a, **_k):
        raise RuntimePermissionError()

    remote.prepare_member = revoked
    monkeypatch.setattr(resolution, "KubernetesHTTPS", lambda _c: graph.upstream)
    before = canonical(value)
    with pytest.raises(ValueError):
        resolution.bind_execution(value, remote, current=lambda: None)
    assert canonical(value) == before


@pytest.mark.parametrize(
    "bad", ["hostname", "log", "cgroup", "labels", "deadline", "DNS", "privileged"]
)
def test_resolved_policy_still_rejects_changed_original_run_not_normalized(
    declaration, monkeypatch, bad
):
    value, member, _, graph, _, remote, _, _ = setup_case(declaration)
    monkeypatch.setattr(resolution, "KubernetesHTTPS", lambda _c: graph.upstream)
    bound = resolution.bind_execution(value, remote, current=lambda: None)
    frame = object.__new__(OriginalGPUHostExecution)
    frame.value = bound
    frame.target = member
    request = message("RunPodSandboxRequest").FromString(
        base64.b64decode(bound["rpc"]["sandbox_opaque_base64"])
    )
    request.runtime_handler = member.binding.runtime_class.handler
    request.config.metadata.name = "original-pod"
    request.config.metadata.namespace = member.binding.namespace.name
    request.config.metadata.uid = member.pod_uid
    request.config.annotations.update(
        {"kubernetes.io/config.source": "api", "kubernetes.io/config.seen": "2026-01-01T00:00:00Z"}
    )
    frame.check_deferred_run(request.SerializeToString(deterministic=True))
    if bad == "hostname":
        request.config.hostname = "other"
    elif bad == "log":
        request.config.log_directory += "-other"
    elif bad == "cgroup":
        request.config.linux.cgroup_parent = "/other"
    elif bad == "labels":
        request.config.labels["io.kubernetes.pod.uid"] = "other"
    elif bad == "deadline":
        request.config.annotations["gpu-platform.dev/deadline"] = "other"
    elif bad == "DNS":
        request.config.dns_config.servers[0] = "127.0.0.1"
    else:
        request.config.linux.security_context.privileged = True
    incoming = request.SerializeToString(deterministic=True)
    with pytest.raises(ValueError):
        frame.check_deferred_run(incoming)
    assert request.SerializeToString(deterministic=True) == incoming


def test_32_independent_compilers_no_IO_or_policy_mutation(declaration, monkeypatch):
    _, member, raw, graph, pod, _, _, _ = setup_case(declaration)
    before = canonical(pod)

    def denied(*_a, **_k):
        raise AssertionError("unexpected IO")

    monkeypatch.setattr("os.open", denied)
    monkeypatch.setattr("socket.socket", denied)

    def build(_):
        return compile_opaque(
            RECIPE, raw, target=member, prepared=graph.prepared, pod=pod, pod_name="original-pod"
        )

    with ThreadPoolExecutor(max_workers=8) as pool:
        outputs = list(pool.map(build, range(32)))
    assert len(set(outputs)) == 1 and canonical(pod) == before


def test_new_process_reopens_same_immutable_central_policy_not_received_RPC(declaration, tmp_path):
    _, member, raw, graph, pod, _, _, _ = setup_case(declaration)
    document = dict(
        recipe=RECIPE,
        raw=base64.b64encode(raw).decode(),
        target=member.record(),
        member=graph.prepared.record(),
        pod=pod,
    )
    path = tmp_path / "private.json"
    path.write_bytes(canonical(document))
    code = """import base64,json,sys
from gpu_platform_agent.runtime_member_sandbox_policy import compile_opaque
from gpu_platform_agent.runtime_sandbox_member import SandboxMemberTarget
from gpu_platform_agent.runtime_member_preparation import PreparedRuntimeMember
from gpu_platform_evidence import canonical
v=json.load(open(sys.argv[1]));t=SandboxMemberTarget.from_record(v['target']);p=PreparedRuntimeMember(t.sha256,canonical(v['member']).decode())
print(base64.b64encode(compile_opaque(v['recipe'],base64.b64decode(v['raw']),target=t,prepared=p,pod=v['pod'],pod_name='original-pod')).decode())
"""
    first = subprocess.run([sys.executable, "-I", "-B", "-c", code, str(path)], capture_output=True)
    second = subprocess.run(
        [sys.executable, "-I", "-B", "-c", code, str(path)], capture_output=True
    )
    assert first.returncode == second.returncode == 0 and first.stdout == second.stdout
    assert path.read_bytes() == canonical(document)


@pytest.mark.parametrize("wrapped", [False, True])
@pytest.mark.parametrize("race", [None, "input", "token", "ca"])
def test_official_prelude_keeps_original_custody_through_member_recipe(
    declaration, tmp_path, monkeypatch, wrapped, race
):
    from gpu_platform_agent import authority_relay
    from gpu_platform_agent.runtime_host_owned_command import _Custody

    whole, path, member, token, ca = envelope(tmp_path, declaration)
    _, _, raw, previous, _, _, _, _ = setup_case(declaration)
    record = previous.prepared.record()
    prepared = PreparedRuntimeMember(member.sha256, canonical(record).decode())
    graph, _, objects, _ = member_fixture(member, prepared)
    pod = objects["/api/v1/namespaces/" + member.binding.namespace.name + "/pods/original-pod"]
    pod["metadata"]["annotations"] = (
        record["template"]["metadata"]["annotations"] | BASE["annotations"]
    )
    execution = whole["startup"]["execution"]
    execution["sandbox_member_fields"] = deepcopy(RECIPE)
    execution["rpc"]["kubelet_annotations"] = {"profile": PROFILE}
    execution["rpc"]["sandbox_opaque_base64"] = base64.b64encode(raw).decode()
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
            assert "sandbox_member_fields" not in startup["execution"]
            assert len(custody.files) == 5 and custody.actor is None
            output = message("RunPodSandboxRequest").FromString(
                base64.b64decode(startup["execution"]["rpc"]["sandbox_opaque_base64"])
            )
            assert output.config.labels["io.kubernetes.pod.uid"] == member.pod_uid
            custody.current()
