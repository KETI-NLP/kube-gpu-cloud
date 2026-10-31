"""Complete real template/program/CRI checks; TEST graph, no native authority."""

import ast
import base64
import inspect
import os
import socket
import subprocess
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy

import pytest
from gpu_platform_agent import runtime_member_compile as compiler
from gpu_platform_agent.runtime_program import TLS_ROOT
from gpu_platform_evidence import canonical
from gpu_platform_evidence.runtime_cri_policy import user_kubelet_fields
from gpu_platform_evidence.runtime_cri_wire import message
from test_runtime_member_compile import document
from test_runtime_member_kubelet_inputs import facts
from test_runtime_member_program_fields import case as program_case

from scripts import runtime_original_native_frame as frame


def case(rank=0):
    c = program_case(rank)
    doc = document((c["value"], c["args"]))
    member = dict(
        member_selector=doc["execution"].pop("member_selector"),
        pod_name=doc["execution"]["rpc"].pop("pod_name"),
    )
    doc = compiler.prepare_template(doc)
    source = facts(doc["execution"]["kubernetes"]["namespace"]) | dict(
        run_as_user=c["app"].binding.run_as_user,
        run_as_group=c["app"].binding.run_as_group,
    )
    return doc, source, member


def no_io(monkeypatch):
    def denied(*_a, **_kw):
        pytest.fail("pure template rebuild attempted IO or RPC")

    monkeypatch.setattr(os, "open", denied)
    monkeypatch.setattr(subprocess, "run", denied)
    monkeypatch.setattr(subprocess, "Popen", denied)
    monkeypatch.setattr(socket, "create_connection", denied)


@pytest.mark.parametrize("rank", [0, 1])
@pytest.mark.parametrize("selinux", [False, True])
def test_complete_rebuild_preserves_leader_TLS_and_worker_absence_without_IO_or_mutation(
    rank, selinux, monkeypatch
):
    doc, source, member = case(rank)
    source["selinux_enabled"] = selinux
    before = canonical((doc, source, member))
    expected = user_kubelet_fields(source)
    generated = {m["container_path"] for m in expected["mounts"]}
    independent = [
        m for m in doc["create_config"]["mounts"] if m["container_path"] not in generated
    ]
    no_io(monkeypatch)
    result = frame.rebuild_original_kubelet_template(doc, source)
    assert canonical((doc, source, member)) == before and result is not doc
    assert compiler.prepare_template(result) == result
    assert result["execution"] == doc["execution"]
    assert result["create_config"]["mounts"] == expected["mounts"] + independent
    assert sum(m["container_path"] == TLS_ROOT for m in independent) == int(rank == 0)
    assert any(m["container_path"] == "/approved" for m in independent)
    assert result["sandbox_config"]["dns_config"] == expected["dns_config"]
    for kind in ("sandbox", "create"):
        assert {
            k: v for k, v in result[kind + "_config"]["linux"].items() if k != "security_context"
        } == {k: v for k, v in doc[kind + "_config"]["linux"].items() if k != "security_context"}
        assert result[kind + "_config"]["linux"]["security_context"] == expected[kind + "_security"]
    full = compiler.complete_template(result, member)
    wire = message("CreateContainerRequest").FromString(
        base64.b64decode(full["rpc"]["create_opaque_base64"])
    )
    selected = [m for m in wire.config.mounts if m.container_path == TLS_ROOT]
    assert len(selected) == int(rank == 0)
    assert all(m.readonly and not m.host_path for m in selected)
    assert (
        "member_selector" not in result["execution"]
        and "pod_name" not in result["execution"]["rpc"]
    )


def test_old_whole_mount_reset_fails_the_real_leader_contract_not_the_worker():
    for rank in (0, 1):
        doc, source, _ = case(rank)
        for kind in ("sandbox", "create"):
            doc[kind + "_config"]["linux"]["security_context"] = {}
        doc["sandbox_config"]["dns_config"] = {}
        doc["create_config"]["mounts"] = []
        if rank == 0:
            with pytest.raises(ValueError, match="RuntimeMemberCreatePolicyRejected"):
                compiler.prepare_kubelet_template(doc, source)
        else:
            compiler.prepare_kubelet_template(doc, source)


@pytest.mark.parametrize(
    "fault",
    [
        "missing",
        "duplicate",
        "writable",
        "host-path",
        "nested",
        "changed-path",
        "truthy-readonly",
        "unknown-field",
        "worker-TLS",
        "recipe-changed",
        "future-member",
        "future-pod",
        "source",
        "namespace",
        "uid",
        "extra-facts",
    ],
)
def test_incomplete_or_modified_original_policy_is_not_repaired_or_overwritten(fault, monkeypatch):
    doc, source, member = case(1 if fault == "worker-TLS" else 0)
    mounts = doc["create_config"]["mounts"]
    tls = next((m for m in mounts if m["container_path"] == TLS_ROOT), None)
    if fault == "missing":
        mounts.remove(tls)
    elif fault == "duplicate":
        mounts.append(deepcopy(tls))
    elif fault in {"writable", "host-path", "nested", "changed-path", "truthy-readonly"}:
        if fault == "writable":
            tls["readonly"] = False
        elif fault == "host-path":
            tls["host_path"] = "/TEST/not-an-unbound-Secret-slot"
        elif fault == "nested":
            tls["container_path"] += "/tls.key"
        elif fault == "changed-path":
            tls["container_path"] += "-other"
        else:
            tls["readonly"] = 1
    elif fault == "unknown-field":
        doc["create_config"]["unreviewed"] = True
    elif fault == "worker-TLS":
        mounts.append(dict(container_path=TLS_ROOT, readonly=True))
    elif fault == "recipe-changed":
        doc["execution"]["create_member_fields"]["program_fields"]["tls_server_name"] = None
    elif fault == "future-member":
        doc["execution"]["member_selector"] = member["member_selector"]
    elif fault == "future-pod":
        doc["execution"]["rpc"]["pod_name"] = member["pod_name"]
    elif fault == "source":
        doc["execution"]["source"]["directory_pin"]["owner"] += 1
    elif fault == "namespace":
        source["namespace"] = "different-namespace"
    elif fault == "uid":
        source["run_as_user"] = True
    else:
        source["received-Pod"] = {}
    before = canonical((doc, source))
    no_io(monkeypatch)
    with pytest.raises(ValueError):
        frame.rebuild_original_kubelet_template(doc, source)
    assert canonical((doc, source)) == before


def test_retained_mount_flags_are_detached_not_normalized_or_shared():
    doc, source, _ = case()
    tls = next(m for m in doc["create_config"]["mounts"] if m["container_path"] == TLS_ROOT)
    tls["selinux_relabel"] = False
    before = canonical((doc, source))
    rebuilt = frame.rebuild_original_kubelet_template(doc, source)
    retained = next(
        m for m in rebuilt["create_config"]["mounts"] if m["container_path"] == TLS_ROOT
    )
    assert retained == tls and retained is not tls
    retained["readonly"] = False
    assert canonical((doc, source)) == before
    assert (
        frame.rebuild_original_kubelet_template(doc, source)["create_config"]["mounts"][-1] == tls
    )


def test_repeated_and_concurrent_authoring_is_not_a_future_identity_or_cached_grant():
    doc, source, _ = case()
    before = canonical((doc, source))
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(
            pool.map(lambda _: frame.rebuild_original_kubelet_template(doc, source), range(16))
        )
    assert all(r == results[0] and r is not doc for r in results)
    assert len({id(r) for r in results}) == 16 and canonical((doc, source)) == before
    assert frame.rebuild_original_kubelet_template(results[0], source) == results[0]


def test_original_main_uses_full_rebuild_not_the_lossy_empty_mount_path():
    tree = ast.parse(inspect.getsource(frame._main))
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)]
    assert (
        sum(
            isinstance(n.func, ast.Name) and n.func.id == "rebuild_original_kubelet_template"
            for n in calls
        )
        == 1
    )
    assert not any(
        isinstance(n.func, ast.Name) and n.func.id == "prepare_kubelet_template" for n in calls
    )
    assert not any(
        isinstance(n, ast.Assign)
        and any(ast.unparse(t) == "document['create_config']['mounts']" for t in n.targets)
        for n in ast.walk(tree)
    )
