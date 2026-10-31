"""Original compute mount authoring; ELF/Pod/native positives are TEST only."""

import base64
import hashlib
import json
import os
import struct
import subprocess
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest
from gpu_platform_agent import gpu_device_spec
from gpu_platform_agent import runtime_member_compile as compiler
from gpu_platform_agent import runtime_member_resolution as resolution
from gpu_platform_agent.gpu_device_spec import GPUSpec
from gpu_platform_agent.runtime_program import ServingProgram
from gpu_platform_agent.runtime_provision import render_original_gpu_oci
from gpu_platform_agent.systemd_deadline import DeadlinePlan
from gpu_platform_contracts.user_serving import UserServingDraft
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.runtime_allocation import INTENT
from test_runtime_member_program_fields import case

from scripts import prepare_runtime_native_mounts as module


def policy(c, architecture="amd64"):
    version = "580.178.04"
    parent = module.directory(architecture, version)
    return dict(
        profile=module.PROFILE,
        architecture=architecture,
        driver_version=version,
        mapping=deepcopy(c["value"]["gpu"]["mapping"]),
        shm_size_bytes=64 * 1024**2,
        libraries=[
            dict(
                name=name,
                source=parent + "/" + name + ".so." + version,
                sha256="a" * 64,
                bytes=4096,
            )
            for name in module.LIBRARIES
        ],
    )


def pending(c):
    args = c["args"]
    value = deepcopy(c["value"])
    member = dict(
        member_selector=value.pop("member_selector"), pod_name=value["rpc"].pop("pod_name")
    )
    document = dict(
        execution=value,
        sandbox_config=deepcopy(args["sandbox_config"]),
        create_config=deepcopy(args["create_config"]),
        runtime_config_base64=base64.b64encode(args["runtime_config"]).decode(),
        prefix=args["prefix"],
        handler=args["handler"],
    )
    return document, member


@pytest.mark.parametrize("architecture", ["amd64", "arm64"])
@pytest.mark.parametrize("rank", [0, 1])
def test_independent_mounts_through_original_member_and_original_OCI(
    architecture, rank, monkeypatch
):
    c = case(rank)
    # Both path families and the later render target are explicit TEST inputs,
    # not actual node architecture/native/allocation evidence.
    value = policy(c, architecture)
    doc, member = pending(c)
    before = canonical((doc, value))
    monkeypatch.setattr(os, "open", lambda *_a, **_kw: pytest.fail("host IO"))
    monkeypatch.setattr(subprocess, "run", lambda *_a, **_kw: pytest.fail("native or hook"))
    prepared = module.prepare_template(doc, value)
    assert "member_selector" not in prepared["execution"]
    compiled = compiler.complete_template(prepared, member)
    monkeypatch.setattr(resolution, "KubernetesHTTPS", lambda _: c["graph"].upstream)
    bound = resolution.bind_execution(compiled, c["remote"], current=lambda: None)
    nodes = [n.model_copy(deep=True) for n in c["app"].binding.nodes]
    nodes[rank] = nodes[rank].model_copy(update={"architecture": architecture})
    target = replace(
        c["app"],
        spec_sha256="0" * 64,
        allocation_binding_profile=INTENT,
        binding=c["app"].binding.model_copy(update={"nodes": tuple(nodes)}),
    )
    program = ServingProgram.prepare(
        target,
        c["draft"],
        options_sha256=digest(
            UserServingDraft.model_validate(c["draft"]).options.model_dump(mode="json")
        ),
        runtime_environment=bound["gpu"]["runtime_environment"],
    )
    mapping = gpu_device_spec.GPUMap.from_record(bound["gpu"]["mapping"])
    approval = GPUSpec(
        target.sha256,
        target.binding.run_as_user,
        target.binding.run_as_group,
        "rootfs",
        canonical(bound["gpu"]["mounts"]).decode(),
        "/run/TEST-original-network",
        mapping,
        tuple(sorted(g for g, _ in mapping.gpus)),
        program,
    )
    env = {e.name: e.value for e in program.draft.spec.environment} | bound["gpu"][
        "runtime_environment"
    ]
    raw = render_original_gpu_oci(
        target,
        approval,
        DeadlinePlan(target, "a" * 64, gpu_managed=True),
        [k + "=" + env[k] for k in sorted(env)],
    )
    final = replace(target, spec_sha256=hashlib.sha256(raw).hexdigest())
    monkeypatch.setattr(gpu_device_spec, "capture_mapping", lambda *_: mapping)
    checked = replace(approval, target_sha256=final.sha256).spec(raw, final)
    assert not checked["allocation_authority_verified"] and not checked["settlement_authorized"]
    body = json.loads(raw)
    assert body["mounts"] == bound["gpu"]["mounts"]
    assert "hooks" not in body and not any(
        "NVIDIA_VISIBLE_DEVICES=" in v for v in body["process"]["env"]
    )
    assert not any(m["source"].endswith("/socket") for m in body["mounts"])
    assert canonical((doc, value)) == before and not c["graph"].attempted


@pytest.mark.parametrize(
    "fault",
    [
        "profile",
        "architecture",
        "version",
        "extra",
        "mapping",
        "duplicate-library",
        "missing-library",
        "source",
        "foreign-version",
        "foreign-family",
        "relative",
        "hash",
        "size",
        "size-bool",
        "extra-library-field",
        "shm-small",
        "shm-large",
        "shm-bool",
        "shm-unaligned",
    ],
)
def test_bad_independent_inputs_never_become_a_policy(fault, monkeypatch):
    p = policy(case())
    row = p["libraries"][0]
    if fault in {"profile", "architecture", "version"}:
        p[{"version": "driver_version"}.get(fault, fault)] = "foreign/../value"
    elif fault == "extra":
        p["incoming_CDI"] = {}
    elif fault == "mapping":
        p["mapping"]["nodes"] = []
    elif fault == "duplicate-library":
        p["libraries"][-1] = deepcopy(row)
    elif fault == "missing-library":
        p["libraries"].pop()
    elif fault == "source":
        row["source"] = "/run/nvidia-persistenced/socket"
    elif fault == "foreign-version":
        row["source"] = row["source"].replace(p["driver_version"], "610.43.02")
    elif fault == "foreign-family":
        row["source"] = row["source"].replace("x86_64", "aarch64")
    elif fault == "relative":
        row["source"] = "libcuda.so.1"
    elif fault == "hash":
        row["sha256"] = "not-a-hash"
    elif fault in {"size", "size-bool"}:
        row["bytes"] = 0 if fault == "size" else True
    elif fault == "extra-library-field":
        row["hook"] = "/usr/bin/nvidia-cdi-hook"
    else:
        p["shm_size_bytes"] = {
            "shm-small": 0,
            "shm-large": 2**31,
            "shm-bool": True,
            "shm-unaligned": 65537,
        }[fault]
    before = canonical(p)
    monkeypatch.setattr(os, "open", lambda *_a, **_kw: pytest.fail("host IO"))
    with pytest.raises((ValueError, TypeError, KeyError)):
        module.mounts(p)
    assert canonical(p) == before


@pytest.mark.parametrize(
    "fault", ["prepopulated", "future-member", "future-Pod", "mapping", "memory"]
)
def test_original_template_guards_not_overwritten(fault):
    c = case()
    doc, member = pending(c)
    p = policy(c)
    if fault == "prepopulated":
        doc["execution"]["gpu"]["mounts"] = module.mounts(p)
    elif fault == "future-member":
        doc["execution"]["member_selector"] = member["member_selector"]
    elif fault == "future-Pod":
        doc["execution"]["rpc"]["pod_name"] = member["pod_name"]
    elif fault == "mapping":
        p["mapping"]["binary_sha256"] = "b" * 64
    else:
        p["shm_size_bytes"] = doc["execution"]["allocation_plan"]["memory"] + 4096
    before = canonical((doc, p))
    with pytest.raises(ValueError):
        module.prepare_template(doc, p)
    assert canonical((doc, p)) == before


def test_concurrent_and_reopened_plans_detached_never_reusable_authority():
    c = case()
    doc, _ = pending(c)
    p = policy(c)
    before = canonical((doc, p))
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: module.prepare_template(doc, p), range(32)))
    assert len({canonical(r) for r in results}) == 1
    assert len({id(r) for r in results}) == 32 and canonical((doc, p)) == before
    reopened = json.loads(canonical(results[0]))
    with pytest.raises(ValueError):
        resolution.declaration(reopened["execution"])
    with pytest.raises(ValueError):
        module.prepare_template(reopened, p)


def library_files(tmp_path, monkeypatch, architecture="amd64"):
    real_stat = os.fstat
    files = {}
    machine = {"amd64": 62, "arm64": 183}[architecture]
    for name in module.LIBRARIES:
        header = bytearray(64)
        header[:7] = b"\x7fELF\x02\x01\x01"
        struct.pack_into("<HHI", header, 16, 3, machine, 1)
        path = tmp_path / name
        path.write_bytes(bytes(header) + name.encode() * 100)
        path.chmod(0o644)
        files[name] = path

    @contextmanager
    def opened(path, *, directory):
        assert not directory and path.startswith(module.directory(architecture, "580.178.04") + "/")
        name = Path(path).name.split(".so.", 1)[0]
        fd = os.open(files[name], os.O_RDONLY | os.O_CLOEXEC)
        try:
            yield fd
        finally:
            os.close(fd)

    def fstat(fd):
        s = real_stat(fd)
        return SimpleNamespace(
            **{k: getattr(s, k) for k in dir(s) if k.startswith("st_")} | {"st_uid": 0, "st_gid": 0}
        )

    monkeypatch.setattr(module, "opened", opened)
    monkeypatch.setattr(module.os, "fstat", fstat)
    return files


@pytest.mark.parametrize("architecture", ["amd64", "arm64"])
def test_original_FD_ELF_hash_reader_never_loads_libraries(tmp_path, monkeypatch, architecture):
    files = library_files(tmp_path, monkeypatch, architecture)
    calls = []
    monkeypatch.setattr(subprocess, "run", lambda *_a, **_kw: pytest.fail("library execution"))
    rows = module.read_libraries(architecture, "580.178.04", current=lambda: calls.append(1))
    assert len(rows) == 5 and len(calls) == 11
    assert all(
        row["sha256"] == hashlib.sha256(files[row["name"]].read_bytes()).hexdigest() for row in rows
    )


@pytest.mark.parametrize("fault", ["ELF", "architecture", "kind", "truncated", "writable", "race"])
def test_bad_or_changing_ELF_never_returned(tmp_path, monkeypatch, fault):
    files = library_files(tmp_path, monkeypatch)
    path = files["libcuda"]
    raw = bytearray(path.read_bytes())
    if fault == "ELF":
        raw[0] = 0
    elif fault == "architecture":
        struct.pack_into("<H", raw, 18, 183)
    elif fault == "kind":
        struct.pack_into("<H", raw, 16, 2)
    elif fault == "truncated":
        raw = raw[:10]
    path.write_bytes(raw)
    if fault == "writable":
        path.chmod(0o666)
    if fault == "race":
        original = module.os.read
        count = []

        def changed(fd, size):
            data = original(fd, size)
            count.append(1)
            if len(count) == 2:
                path.write_bytes(raw + b"TEST-race")
            return data

        monkeypatch.setattr(module.os, "read", changed)
    with pytest.raises(ValueError):
        module.read_libraries("amd64", "580.178.04", current=lambda: None)


@pytest.mark.parametrize("at", range(1, 12))
def test_every_explicit_current_loss_aborts_read(tmp_path, monkeypatch, at):
    library_files(tmp_path, monkeypatch)
    calls = []

    def current():
        calls.append(1)
        if len(calls) == at:
            raise ValueError("TEST-current-revoked")

    with pytest.raises(ValueError, match="TEST-current-revoked"):
        module.read_libraries("amd64", "580.178.04", current=current)
    assert len(calls) == at
