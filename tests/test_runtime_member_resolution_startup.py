"""Real private input/pidfd custody; central/native/host positives are TEST."""

import base64
import os
from contextlib import ExitStack
from copy import deepcopy
from dataclasses import asdict, replace

import pytest
from gpu_platform_agent import authority_relay
from gpu_platform_agent import runtime_kubelet_command as command
from gpu_platform_agent import runtime_member_resolution as module
from gpu_platform_agent.runtime_cri_peer import ShimIdentity
from gpu_platform_agent.runtime_gpu_host_execution import _target
from gpu_platform_agent.runtime_host_owned_command import _Custody
from gpu_platform_agent.runtime_permission_reader import (
    RuntimePermissionError,
    RuntimePermissionRemote,
)
from gpu_platform_evidence import canonical
from gpu_platform_evidence.runtime_cri_wire import create_opaque, sandbox_opaque
from runtime_member_fixture import member_fixture
from test_runtime_gpu_host_execution import declaration as declaration
from test_runtime_gpu_host_execution import target as target


def pending(value):
    value = deepcopy(value)
    member = _target(value)
    rpc = value["rpc"]
    raw = base64.b64decode(rpc.pop("sandbox_request_base64"))
    create = base64.b64decode(rpc.pop("create_template_base64"))
    del rpc["sandbox_request_sha256"], rpc["create_template_sha256"]
    rpc.update(
        sandbox_mode=module.DEFERRED_RUN,
        create_mode=module.DEFERRED_CREATE,
        sandbox_opaque_base64=base64.b64encode(sandbox_opaque(raw)).decode(),
        create_opaque_base64=base64.b64encode(create_opaque(create)).decode(),
        request_custody="original-host-cri-journal-v1",
    )
    value.update(
        bound_profile=value["profile"],
        profile=module.PROFILE,
        member_selector={
            "group_id": member.group_id,
            "cluster_uid": member.scope.cluster_uid,
            "node_uid": member.scope.node_uid,
            "boot_id": member.boot_id,
            "pod_uid": member.pod_uid,
            "rank": member.rank,
        },
    )
    del value["binding"], value["start_before"]
    value["allocation_plan"] = {k: value["allocation_plan"][k] for k in module.PLAN_FIELDS.split()}
    return value, member


def reader(member):
    remote = RuntimePermissionRemote(
        authority_relay.AuthorityRemote("allocation", "http://127.0.0.1", "TEST")
    )
    calls = []

    def resolve(selector, *, current):
        current()
        calls.append(deepcopy(selector))
        current()
        return member, member_fixture(member)[0].prepared

    remote.resolve_member = resolve
    remote.prepare_member = lambda *_a, **_kw: member_fixture(member)[0].prepared
    return remote, calls


def test_resolved_binding_composes_existing_closed_execution_without_policy_rewrite(
    declaration, monkeypatch
):
    value, member = pending(declaration)
    before = canonical(value)
    remote, calls = reader(member)
    monkeypatch.setattr(
        module, "KubernetesHTTPS", lambda _config: member_fixture(member)[0].upstream
    )
    result = module.bind_execution(value, remote, current=lambda: None)
    assert calls == [value["member_selector"]] and canonical(value) == before
    assert _target(result) == member
    assert result["binding"] == declaration["binding"]
    for key in (
        "permission",
        "source",
        "native",
        "sandbox",
        "gpu",
        "network",
        "caller",
        "rpc",
        "protected_majors",
    ):
        assert canonical(result[key]) == canonical(value[key])
    for key, item in value["allocation_plan"].items():
        assert result["allocation_plan"][key] == item
    result["rpc"]["timeout"] = 1
    assert canonical(value) == before


@pytest.mark.parametrize(
    "bad", ["Pod", "owner", "runtime", "404", "central-after", "template-after"]
)
def test_member_graph_or_current_central_loss_blocks_bound_startup(declaration, monkeypatch, bad):
    value, member = pending(declaration)
    remote, _ = reader(member)
    graph, _receipt, objects, _calls = member_fixture(member)
    pod = next(v for v in objects.values() if v["kind"] == "Pod")
    if bad == "Pod":
        pod["metadata"]["uid"] = "22222222-2222-4222-8222-222222222222"
    elif bad == "owner":
        pod["metadata"]["ownerReferences"][0]["uid"] = "22222222-2222-4222-8222-222222222222"
    elif bad == "runtime":
        pod["spec"]["runtimeClassName"] = "foreign"
    elif bad == "404":

        def missing(*_a, **_kw):
            raise OSError("TEST absent Pod is NOT a physical return")

        graph.upstream.request = missing
    elif bad == "central-after":

        def revoked(*_a, **_kw):
            raise RuntimePermissionError()

        remote.prepare_member = revoked
    else:
        prepared = graph.prepared
        from gpu_platform_agent.runtime_member_preparation import PreparedRuntimeMember

        remote.prepare_member = lambda *_a, **_kw: PreparedRuntimeMember(
            prepared.target_sha256, "{}"
        )
    monkeypatch.setattr(module, "KubernetesHTTPS", lambda _config: graph.upstream)
    with pytest.raises(ValueError):
        module.bind_execution(value, remote, current=lambda: None)
    assert graph.receipt is None and not graph.attempted


@pytest.mark.parametrize(
    "bad",
    [
        "binding",
        "start_before",
        "attempt",
        "generation",
        "fullRun",
        "fullCreate",
        "custody",
        "selector",
        "origin",
        "token",
        "profile",
    ],
)
def test_no_future_authority_or_implicit_full_wire_adoption(declaration, bad):
    value, member = pending(declaration)
    if bad in {"binding", "start_before"}:
        value[bad] = declaration[bad]
    elif bad in {"attempt", "generation"}:
        value["allocation_plan"][bad] = "TEST"
    elif bad == "fullRun":
        value["rpc"]["sandbox_request_base64"] = "TEST"
    elif bad == "fullCreate":
        value["rpc"]["create_template_base64"] = "TEST"
    elif bad == "custody":
        del value["rpc"]["request_custody"]
    elif bad == "selector":
        value["member_selector"]["rank"] = True
    elif bad == "origin":
        value["permission"]["server"] = "https://foreign.invalid"
    elif bad == "token":
        value["permission"]["token_file"] = value["source"]["transport"]["token_file"]
    else:
        value["bound_profile"] = "foreign"
    remote, _ = reader(member)
    with pytest.raises(ValueError):
        module.bind_execution(value, remote, current=lambda: None)


def envelope(tmp_path, declaration):
    execution, member = pending(declaration)
    token, ca = tmp_path / "token", tmp_path / "ca"
    for path, raw in ((token, b"operator-TEST"), (ca, b"CA-TEST")):
        path.write_bytes(raw)
        path.chmod(0o600)
    execution["permission"].update(token_file=str(token), ca_file=str(ca))
    execution["kubernetes"].update(token_file=str(token), ca_file=str(ca))  # TEST only.
    execution["source"]["transport"]["ca_file"] = str(ca)
    value = {
        "profile": command.WHOLE_BOUND_PROFILE,
        "actor": asdict(ShimIdentity.inspect_kernel(os.getpid())),
        "startup": {"execution": execution},
    }
    # TEST trusted original kernel scope; the actual central group remains TEST.
    member = replace(member, boot_id=value["actor"]["boot_id"])
    execution["member_selector"]["boot_id"] = member.boot_id
    execution["gpu"]["mapping"]["scope"]["boot_id"] = member.boot_id
    path = tmp_path / "startup.json"
    path.write_bytes(canonical(value))
    path.chmod(0o600)
    return value, path, member, token, ca


@pytest.mark.parametrize("wrapped", [False, True])
def test_official_prelude_holds_private_input_and_SELF_before_read_then_legacy_validation(
    declaration, tmp_path, monkeypatch, wrapped
):
    value, path, member, _, _ = envelope(tmp_path, declaration)
    if wrapped:
        value["startup"] = {
            "profile": "gpu-platform-original-gpu-host-environment/v1",
            "startup": value["startup"],
            "cgroup_view": {},
        }
        path.write_bytes(canonical(value))
    original = authority_relay.AuthorityRemote
    monkeypatch.setattr(
        authority_relay,
        "AuthorityRemote",
        lambda *_a, **_kw: original("allocation", "http://127.0.0.1", "TEST"),
    )
    calls = []

    def resolved(_self, selector, *, current):
        current()
        calls.append(selector)
        current()
        return member, member_fixture(member)[0].prepared

    monkeypatch.setattr(RuntimePermissionRemote, "resolve_member", resolved)
    monkeypatch.setattr(
        RuntimePermissionRemote,
        "prepare_member",
        lambda *_a, **_kw: member_fixture(member)[0].prepared,
    )
    monkeypatch.setattr(
        module, "KubernetesHTTPS", lambda _config: member_fixture(member)[0].upstream
    )
    with ExitStack() as stack:
        custody = _Custody(stack)
        custody.retain(str(path), 2 * 1024**2)
        result = module.resolve_startup(value, custody, "--serve-kubelet")
        assert custody.actor is None  # Full declared actor is approved AFTER host view.
        assert len(custody.files) == 5 and len(calls) == 1
        startup = result["startup"]["startup"] if wrapped else result["startup"]
        assert _target(startup["execution"]) == member
        assert value["startup"] != result["startup"]
        custody.current()


@pytest.mark.parametrize(
    "bad", ["inspect", "actor", "input-change", "token-change", "ca-change", "lost"]
)
def test_official_command_failure_before_S1_host_listener_or_transition(
    declaration, tmp_path, monkeypatch, capfd, bad
):
    value, path, member, token, ca = envelope(tmp_path, declaration)
    if bad == "actor":
        value["actor"]["start_ticks"] += 1
        path.write_bytes(canonical(value))
    original = authority_relay.AuthorityRemote
    monkeypatch.setattr(
        authority_relay,
        "AuthorityRemote",
        lambda *_a, **_kw: original("allocation", "http://127.0.0.1", "TEST"),
    )
    calls = []

    def resolved(_self, _selector, *, current):
        calls.append(True)
        current()
        if bad == "lost":
            raise RuntimePermissionError()
        changed = {"input-change": path, "token-change": token, "ca-change": ca}.get(bad)
        if changed is not None:
            changed.write_bytes(b"TEST replaced original input")
        current()
        return member, member_fixture(member)[0].prepared

    monkeypatch.setattr(RuntimePermissionRemote, "resolve_member", resolved)
    monkeypatch.setattr(command, "_configured", lambda *_a, **_kw: pytest.fail("writable S1"))
    monkeypatch.setattr(command, "enter", lambda *_a, **_kw: pytest.fail("host namespace"))
    monkeypatch.setattr(
        command, "OriginalKubeletResources", lambda *_a, **_kw: pytest.fail("listener")
    )
    assert (
        command.run("--inspect-kubelet" if bad == "inspect" else "--serve-kubelet", str(path)) == 1
    )
    assert capfd.readouterr().err == "RuntimeOriginalKubeletStartupRejected\n"
    assert len(calls) == (0 if bad in {"inspect", "actor"} else 1)
