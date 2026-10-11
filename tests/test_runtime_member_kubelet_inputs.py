"""Independent TEST authoring; no allocation/native/GPU/return authority."""

import base64
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import pytest
from gpu_platform_agent import runtime_member_compile as compiler
from gpu_platform_agent import runtime_member_resolution as resolution
from gpu_platform_evidence import canonical
from gpu_platform_evidence.runtime_cri_policy import (
    create_policy,
    sandbox_policy,
    user_kubelet_fields,
)
from gpu_platform_evidence.runtime_cri_wire import message
from test_runtime_gpu_host_execution import declaration as declaration
from test_runtime_gpu_host_execution import target as target
from test_runtime_member_prepare import pending, private


def facts(namespace="test-pilot"):
    return dict(
        version="v1.35.5+rke2r2",
        run_as_user=65532,
        run_as_group=65532,
        namespace=namespace,
        thermal_throttle_cpus=[0, 1, 3],
        cluster_dns=["10.43.0.10"],
        cluster_domain="cluster.local",
        host_searches=[".", "svc.cluster.local", "."],
        selinux_enabled=False,
    )


@pytest.mark.parametrize("cpus", [[], [0], [0, 1, 3]])
@pytest.mark.parametrize("selinux", [False, True])
def test_pinned_security_DNS_first_mount_and_presence(cpus, monkeypatch, selinux):
    source = facts() | dict(thermal_throttle_cpus=cpus, selinux_enabled=selinux)
    before = canonical(source)
    monkeypatch.setattr(os, "open", lambda *_a, **_kw: pytest.fail("IO"))
    monkeypatch.setattr(subprocess, "run", lambda *_a, **_kw: pytest.fail("RPC"))
    authored = user_kubelet_fields(source)
    assert canonical(source) == before
    assert authored["dns_config"] == dict(
        servers=["10.43.0.10"],
        searches=["test-pilot.svc.cluster.local", "svc.cluster.local", "cluster.local", "."],
        options=["ndots:5"],
    )
    for kind, encode, config in [
        (
            "RunPodSandboxRequest",
            sandbox_policy,
            dict(
                linux=dict(security_context=authored["sandbox_security"]),
                dns_config=authored["dns_config"],
            ),
        ),
        (
            "CreateContainerRequest",
            create_policy,
            dict(
                linux=dict(security_context=authored["create_security"]), mounts=authored["mounts"]
            ),
        ),
    ]:
        wire = message(kind).FromString(encode(config))
        security = wire.config.linux.security_context
        assert security.run_as_user.value == security.run_as_group.value == 65532
        assert list(security.supplemental_groups) == [65532]
        assert security.seccomp.profile_type == 0 and security.HasField("seccomp")
        assert security.namespace_options.pid == 1
        if kind == "CreateContainerRequest":
            assert not security.HasField("apparmor") and security.apparmor_profile == ""
            assert security.no_new_privs and security.readonly_rootfs
            assert list(security.capabilities.drop_capabilities) == ["ALL"]
            assert list(security.masked_paths)[12:] == [
                f"/sys/devices/system/cpu/cpu{n}/thermal_throttle" for n in cpus
            ]
            assert len(security.readonly_paths) == 5
            assert [
                (m.container_path, m.host_path, m.readonly, m.selinux_relabel)
                for m in wire.config.mounts
            ] == [(p, "", False, selinux) for p in ["/tmp", "/etc/hosts", "/dev/termination-log"]]
    authored["create_security"]["supplemental_groups"].clear()
    assert user_kubelet_fields(source)["sandbox_security"]["supplemental_groups"] == [65532]


@pytest.mark.parametrize(
    "field,bad",
    [
        ("version", "v1.35.6+rke2r2"),
        ("run_as_user", True),
        ("run_as_user", 0),
        ("run_as_user", 2**32 - 1),
        ("run_as_group", 65532.0),
        ("run_as_group", "65532"),
        ("namespace", ""),
        ("namespace", "../escape"),
        ("namespace", "UPPER"),
        ("thermal_throttle_cpus", None),
        ("thermal_throttle_cpus", [True]),
        ("thermal_throttle_cpus", [1, 0]),
        ("thermal_throttle_cpus", [0, 0]),
        ("thermal_throttle_cpus", [-1]),
        ("thermal_throttle_cpus", [4096]),
        ("cluster_dns", []),
        ("cluster_dns", ["not-ip"]),
        ("cluster_dns", ["01.2.3.4"]),
        ("cluster_dns", ["fe80::1%eth0"]),
        ("cluster_dns", ["::1"] * 4),
        ("cluster_domain", "."),
        ("cluster_domain", "cluster.local."),
        ("cluster_domain", "-bad.local"),
        ("host_searches", [None]),
        ("host_searches", [".."]),
        ("host_searches", ["example.."]),
        ("selinux_enabled", None),
        ("selinux_enabled", 0),
        ("selinux_enabled", "false"),
        ("host_searches", ["a" * 64]),
        ("host_searches", [f"h{n}.example" for n in range(30)]),
        ("host_searches", [("a" * 63 + ".") * 3 + str(n) + ".example" for n in range(11)]),
    ],
)
def test_ambiguous_unbounded_or_coerced_facts_rejected(field, bad):
    with pytest.raises(ValueError, match="RuntimeIndependentUserKubeletFieldsRejected"):
        user_kubelet_fields(facts() | {field: bad})


@pytest.mark.parametrize("field", list(facts()))
def test_all_facts_required_and_no_incoming_policy_adoption(field):
    source = facts()
    del source[field]
    with pytest.raises(ValueError):
        user_kubelet_fields(source)
    for extra in ["received", "pod", "binding", "apparmor", "selinux_relabel", "masked_paths"]:
        with pytest.raises(ValueError):
            user_kubelet_fields(facts() | {extra: {}})


def empty_document(declaration):
    doc, member, _ = pending(declaration)
    for name in ["sandbox_config", "create_config"]:
        doc[name]["linux"]["security_context"] = {}
    doc["sandbox_config"]["dns_config"] = {}
    doc["create_config"]["mounts"] = []
    return doc, member


def test_original_prepare_and_complete_no_IO_or_future_identity(declaration, monkeypatch):
    doc, member = empty_document(declaration)
    source = facts(doc["execution"]["kubernetes"]["namespace"])
    before = canonical(doc)
    monkeypatch.setattr(os, "open", lambda *_a, **_kw: pytest.fail("IO"))
    monkeypatch.setattr(subprocess, "run", lambda *_a, **_kw: pytest.fail("RPC"))
    prepared = compiler.prepare_kubelet_template(doc, source)
    assert canonical(doc) == before
    assert compiler.prepare_template(prepared) == prepared
    assert (
        "member_selector" not in prepared["execution"]
        and "pod_name" not in prepared["execution"]["rpc"]
    )
    full = compiler.complete_template(prepared, member)
    assert full["member_selector"] == member["member_selector"]


@pytest.mark.parametrize("cpus", [[], [0, 1, 3]])
def test_original_current_central_graph_binds_without_adopting_received_policy(
    declaration, monkeypatch, cpus
):
    doc, member, c = pending(declaration)
    target_member, graph, pod, remote, queries = c[2], c[4], c[5], c[6], c[7]
    source = facts(target_member.binding.namespace.name) | dict(
        run_as_user=target_member.binding.run_as_user,
        run_as_group=target_member.binding.run_as_group,
        thermal_throttle_cpus=cpus,
    )
    for name in ["sandbox_config", "create_config"]:
        doc[name]["linux"]["security_context"] = {}
    doc["sandbox_config"]["dns_config"] = {}
    doc["create_config"]["mounts"] = []
    prepared = compiler.prepare_kubelet_template(doc, source)
    full = compiler.complete_template(prepared, member)
    before = canonical(pod), canonical(full)
    monkeypatch.setattr(resolution, "KubernetesHTTPS", lambda _c: graph.upstream)
    bound = resolution.bind_execution(full, remote, current=lambda: None)
    assert queries == [full["member_selector"]]
    for kind, key in [
        ("RunPodSandboxRequest", "sandbox_opaque_base64"),
        ("CreateContainerRequest", "create_opaque_base64"),
    ]:
        request = message(kind).FromString(base64.b64decode(bound["rpc"][key]))
        assert list(request.config.linux.security_context.supplemental_groups) == [
            source["run_as_group"]
        ]
        if kind == "CreateContainerRequest":
            assert not request.config.linux.security_context.HasField("apparmor")
            assert all(
                m.selinux_relabel is source["selinux_enabled"] for m in request.config.mounts
            )
    assert (canonical(pod), canonical(full)) == before


@pytest.mark.parametrize(
    "slot", ["sandbox_security", "create_security", "dns", "mounts", "namespace", "member"]
)
def test_no_policy_overwrite_or_foreign_namespace(declaration, slot):
    doc, member = empty_document(declaration)
    source = facts(doc["execution"]["kubernetes"]["namespace"])
    if slot.endswith("security"):
        doc[slot.split("_")[0] + "_config"]["linux"]["security_context"] = {"no_new_privs": True}
    elif slot == "dns":
        doc["sandbox_config"]["dns_config"] = {"options": ["ndots:5"]}
    elif slot == "mounts":
        doc["create_config"]["mounts"] = [{"container_path": "/tmp"}]
    elif slot == "namespace":
        source["namespace"] = "foreign-pilot"
    else:
        doc["execution"]["member_selector"] = member["member_selector"]
    before = canonical(doc)
    with pytest.raises(ValueError):
        compiler.prepare_kubelet_template(doc, source)
    assert canonical(doc) == before


def test_concurrent_and_fresh_process_exact_replay():
    source = facts()
    expected = canonical(user_kubelet_fields(source))
    with ThreadPoolExecutor(max_workers=4) as pool:
        assert all(
            v == expected
            for v in pool.map(lambda _: canonical(user_kubelet_fields(source)), range(16))
        )
    code = "from gpu_platform_evidence import canonical;from gpu_platform_evidence.runtime_cri_policy import user_kubelet_fields;import json,sys;sys.stdout.buffer.write(canonical(user_kubelet_fields(json.load(sys.stdin))))"
    for _ in range(2):
        result = subprocess.run(
            [sys.executable, "-B", "-c", code], input=canonical(source), capture_output=True
        )
        assert result.returncode == 0 and result.stdout == expected


def test_official_CLI_restart_and_concurrent_no_overwrite(declaration, tmp_path):
    doc, member = empty_document(declaration)
    source = facts(doc["execution"]["kubernetes"]["namespace"])
    template, _ = private(tmp_path, doc, member)
    path = tmp_path / "kubelet.json"
    path.write_bytes(canonical(source))
    path.chmod(0o600)
    output = tmp_path / "prepared.json"
    cmd = [
        sys.executable,
        "-I",
        "-B",
        "-m",
        "gpu_platform_agent.runtime_member_compile",
        "--prepare",
        "--kubelet-inputs",
        str(path),
        "--template",
        str(template),
        "--output",
        str(output),
    ]
    with ThreadPoolExecutor(max_workers=2) as pool:
        result = list(pool.map(lambda _: subprocess.run(cmd, capture_output=True), range(2)))
    assert sorted(r.returncode for r in result) == [0, 2] and all(not r.stderr for r in result)
    expected = canonical(compiler.prepare_kubelet_template(doc, source))
    assert output.read_bytes() == expected
    ino = output.stat().st_ino
    retry = subprocess.run(cmd, capture_output=True)
    assert retry.returncode == 2 and output.stat().st_ino == ino and output.read_bytes() == expected


@pytest.mark.parametrize("bad", ["mode", "link", "changed", "complete", "both"])
def test_original_private_custody_and_stage_contract(declaration, tmp_path, monkeypatch, bad):
    from gpu_platform_agent.runtime_host_owned_command import _Custody

    doc, member = empty_document(declaration)
    source = facts(doc["execution"]["kubernetes"]["namespace"])
    template, _ = private(tmp_path, doc, member)
    path = tmp_path / "kubelet.json"
    path.write_bytes(canonical(source))
    path.chmod(0o600)
    output = tmp_path / "never.json"
    if bad == "mode":
        path.chmod(0o644)
    elif bad == "link":
        os.link(path, tmp_path / "alias")
    elif bad == "changed":
        original = _Custody.current

        def changed(self):
            path.chmod(0o644)
            return original(self)

        monkeypatch.setattr(_Custody, "current", changed)
    with pytest.raises(ValueError):
        compiler.publish(
            str(template),
            str(output),
            prepare=bad != "complete",
            kubelet_inputs=str(path),
            kubelet_resources=str(path) if bad == "both" else None,
        )
    assert not output.exists()
