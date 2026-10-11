"""Pure original producer + existing local publication; no live GPU authority."""

import ast
import hashlib
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path

import pytest
import test_runtime_provision as old_cases
from gpu_platform_agent import runtime_provision as module
from gpu_platform_agent.gpu_device_spec import GPUSpec
from gpu_platform_agent.systemd_deadline import DeadlinePlan
from gpu_platform_evidence import canonical

inputs = old_cases.inputs
target = old_cases.target
elf = old_cases.elf
native_setup = old_cases.native_setup
native_os = old_cases.native_os
head = old_cases.head
handler_setup = old_cases.handler_setup
gpu_setup = old_cases.gpu_setup
image_native = old_cases.image_native


def prepared(inputs, *, root="rootfs"):
    pending, kw, *_ = inputs
    approval = GPUSpec.prepare(
        pending,
        kw["allocation"],
        kw["mapping"],
        root=root,
        mounts=kw["mounts"],
        network_namespace=kw["network_namespace"],
        program=kw["program"],
    )
    plan = DeadlinePlan(pending, kw["anchor_sha256"])
    environment = module.resolved_environment(kw["api"], pending, kw["program"])
    return pending, approval, plan, environment


def test_pure_original_producer_has_no_IO_or_CDI_template_and_preserves_inputs(inputs, monkeypatch):
    pending, policy, plan, environment = prepared(inputs)
    before = canonical([pending.record(), policy.record(), environment])
    monkeypatch.setattr(os, "open", lambda *_a, **_kw: pytest.fail("host IO"))
    monkeypatch.setattr(os, "mkdir", lambda *_a, **_kw: pytest.fail("publication"))
    monkeypatch.setattr(subprocess, "run", lambda *_a, **_kw: pytest.fail("native call"))
    raw = module.render_original_gpu_oci(pending, policy, plan, environment)
    body = json.loads(raw)
    assert before == canonical([pending.record(), policy.record(), environment])
    assert body["root"] == {"path": "rootfs", "readonly": True}
    assert "hooks" not in body and body["process"]["capabilities"] == {
        key: [] for key in ["ambient", "bounding", "effective", "inheritable", "permitted"]
    }
    assert body["process"]["user"] == {
        "uid": pending.binding.run_as_user,
        "gid": pending.binding.run_as_group,
    }
    assert {n["path"] for n in body["linux"]["devices"]} == {
        "/dev/nvidiactl",
        "/dev/nvidia-uvm",
        *["/dev/nvidia" + str(dict(policy.mapping.gpus)[g]) for g in policy.devices],
    }
    assert (
        next(n for n in body["linux"]["namespaces"] if n["type"] == "network")["path"]
        == policy.network_namespace
    )
    assert all(set(n) == {"type"} for n in body["linux"]["namespaces"] if n["type"] != "network")
    assert body["mounts"] == json.loads(policy.mounts_json)


@pytest.mark.parametrize(
    "change",
    [
        "current-digest",
        "different-plan",
        "diagnostic",
        "policy-target",
        "policy-scope",
        "policy-user",
        "no-program",
        "no-network",
        "env-type",
        "extra-env",
        "missing-env",
        "duplicate-env",
    ],
)
def test_unbound_original_policy_mismatch_fails_without_effect(inputs, change, monkeypatch):
    pending, policy, plan, environment = prepared(inputs)
    if change == "current-digest":
        pending = replace(pending, spec_sha256="a" * 64)
    elif change == "different-plan":
        plan = replace(plan, target=replace(pending, spec_sha256="a" * 64))
    elif change == "diagnostic":
        plan = replace(plan, diagnostic=True)
    elif change == "policy-target":
        policy = replace(policy, target_sha256="a" * 64)
    elif change == "policy-scope":
        policy = replace(
            policy,
            mapping=replace(
                policy.mapping,
                scope=replace(
                    policy.mapping.scope, node_uid="22222222-2222-4222-8222-222222222222"
                ),
            ),
        )
    elif change == "policy-user":
        policy = replace(policy, uid=policy.uid + 1)
    elif change == "no-program":
        policy = replace(policy, program=None)
    elif change == "no-network":
        policy = replace(policy, network_namespace=None)
    elif change == "env-type":
        environment = tuple(environment)
    elif change == "extra-env":
        environment.append("NVIDIA_VISIBLE_DEVICES=all")
    elif change == "missing-env":
        environment.pop()
    elif change == "duplicate-env":
        environment.append(environment[0])
    monkeypatch.setattr(os, "open", lambda *_a, **_kw: pytest.fail("host IO"))
    with pytest.raises(module.ProvisionError, match="^RuntimeInitialProvisionRejected$"):
        module.render_original_gpu_oci(pending, policy, plan, environment)


def test_existing_publication_exactly_matches_frozen_previous_producer_bytes(inputs, tmp_path):
    repo = Path(__file__).resolve().parents[1]
    original = subprocess.check_output(
        ["git", "show", "1cdd819:packages/agent/src/gpu_platform_agent/runtime_provision.py"],
        cwd=repo,
    ).decode()
    tree = ast.parse(original)
    function = next(
        n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "prepare_bundle"
    )
    historical = {**module.__dict__}
    exec(
        compile(
            ast.Module(body=[function], type_ignores=[]), "<exact-previous-producer-TEST>", "exec"
        ),
        historical,
    )
    pending, kwargs, *_ = inputs
    old = historical["prepare_bundle"](pending, **kwargs)
    new = module.prepare_bundle(
        pending, **(kwargs | {"directory": str(tmp_path / "new-publication")})
    )
    assert (
        Path(old.directory, "config.json").read_bytes()
        == Path(new.directory, "config.json").read_bytes()
    )
    assert old.target.record() == new.target.record() and old.plan.sha256 == new.plan.sha256
    assert old.gpu_spec.record() == new.gpu_spec.record()


@pytest.mark.parametrize(
    "change",
    [
        "hook",
        "root-rw",
        "root-user",
        "extra-GID",
        "private-IPC",
        "env",
        "program",
        "quota",
        "wildcard-device",
    ],
)
def test_rendered_bytes_cannot_bypass_existing_full_spec_gate_before_publication(
    inputs, monkeypatch, change
):
    pending, kwargs, *_ = inputs
    target, policy, plan, environment = prepared(inputs, root=kwargs["image"].root)
    body = json.loads(module.render_original_gpu_oci(target, policy, plan, environment))
    if change == "hook":
        body["hooks"] = {"prestart": [{"path": "/unapproved"}]}
    elif change == "root-rw":
        body["root"]["readonly"] = False
    elif change == "root-user":
        body["process"]["user"]["uid"] = 0
    elif change == "extra-GID":
        body["process"]["user"]["additionalGids"] = [44, 993]
    elif change == "private-IPC":
        next(n for n in body["linux"]["namespaces"] if n["type"] == "ipc")["path"] = (
            "/proc/1/ns/ipc"
        )
    elif change == "env":
        body["process"]["env"].append("NVIDIA_VISIBLE_DEVICES=all")
    elif change == "program":
        body["process"]["args"] = ["/bin/false"]
    elif change == "quota":
        body["linux"]["resources"]["cpu"]["quota"] += 1
    elif change == "wildcard-device":
        body["linux"]["resources"]["devices"].append(
            {"allow": True, "type": "c", "major": 195, "access": "rwm"}
        )
    raw = canonical(body)
    monkeypatch.setattr(module, "render_original_gpu_oci", lambda *_a: raw)
    with pytest.raises(module.ProvisionError):
        module.prepare_bundle(pending, **kwargs)
    assert not Path(kwargs["directory"]).exists()


def test_32_competitors_produce_same_original_bytes_without_publication(inputs):
    arguments = prepared(inputs)
    with ThreadPoolExecutor(max_workers=8) as pool:
        outputs = list(pool.map(lambda _: module.render_original_gpu_oci(*arguments), range(32)))
    assert len({hashlib.sha256(raw).hexdigest() for raw in outputs}) == 1
    assert not Path(inputs[1]["directory"]).exists()


@pytest.mark.parametrize("architecture", ["amd64", "arm64"])
def test_managed_original_bytes_keep_existing_fd_export_profile(inputs, architecture, monkeypatch):
    from gpu_platform_agent.runtime_gpu_fd_policy import fd_export_policy
    from gpu_platform_agent.runtime_program import ServingProgram
    from gpu_platform_evidence.runtime_allocation import INTENT

    pending, policy, plan, environment = prepared(inputs)
    # Explicit TEST binding/intent tag, not actual allocation or native rights.
    nodes = [n.model_copy(deep=True) for n in pending.binding.nodes]
    nodes[pending.rank] = nodes[pending.rank].model_copy(update={"architecture": architecture})
    binding = pending.binding.model_copy(update={"nodes": tuple(nodes)})
    pending = replace(pending, binding=binding, allocation_binding_profile=INTENT)
    old = policy.program
    program = ServingProgram.prepare(
        pending,
        old.draft,
        options_sha256=old.options_sha256,
        runtime_environment=json.loads(old.runtime_environment_json),
    )
    policy = replace(policy, target_sha256=pending.sha256, program=program)
    plan = DeadlinePlan(pending, plan.anchor_sha256, gpu_managed=True)
    monkeypatch.setattr(os, "open", lambda *_a, **_kw: pytest.fail("host IO"))
    raw = module.render_original_gpu_oci(pending, policy, plan, environment)
    body = json.loads(raw)
    assert body["linux"]["seccomp"] == fd_export_policy(architecture)
    assert body["linux"]["cgroupsPath"].startswith(plan.anchor_group + "/container-")
    assert "hooks" not in body


def test_new_processes_use_explicit_same_policy_no_creator_adoption(inputs, tmp_path):
    pending, policy, plan, environment = prepared(inputs)
    # No real credentials in this TEST policy. Private fixture artifacts only.
    file = tmp_path / "explicit-policy.json"
    file.write_bytes(
        canonical(
            dict(
                target=pending.record(),
                policy=policy.record(),
                anchor_sha256=plan.anchor_sha256,
                environment=environment,
            )
        )
    )
    file.chmod(0o600)
    code = """import json,sys,hashlib
from gpu_platform_agent.runtime_gpu_current import target_from_record
from gpu_platform_agent.gpu_device_spec import GPUSpec
from gpu_platform_agent.systemd_deadline import DeadlinePlan
from gpu_platform_agent.runtime_provision import render_original_gpu_oci
v=json.load(open(sys.argv[1]));t=target_from_record(v['target']);p=GPUSpec.from_record(v['policy']);plan=DeadlinePlan(t,v['anchor_sha256']);print(hashlib.sha256(render_original_gpu_oci(t,p,plan,v['environment'])).hexdigest())
"""
    results = [
        subprocess.run(
            [sys.executable, "-B", "-c", code, str(file)], capture_output=True, timeout=20
        )
        for _ in range(2)
    ]
    assert all(r.returncode == 0 for r in results), [r.stderr.decode() for r in results]
    assert all(
        r.stdout.decode().strip()
        == hashlib.sha256(
            module.render_original_gpu_oci(pending, policy, plan, environment)
        ).hexdigest()
        for r in results
    )
    assert not Path(inputs[1]["directory"]).exists()
