"""Bound user program + real sealed ELF/journal, NOT real OCI/GPU authority."""

import hashlib
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import FrozenInstanceError, replace
from datetime import timedelta
from pathlib import Path

import pytest
import test_gpu_device_spec as fixtures
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent.gpu_device_spec import GPUSpec, GPUSpecError
from gpu_platform_agent.runtime_allocation_head import RuntimeAllocationHeadReader
from gpu_platform_agent.runtime_device_install import RuntimeDeviceInstaller
from gpu_platform_agent.runtime_dispatch_journal import RuntimeDispatchAuthority
from gpu_platform_agent.runtime_handler import RuntimeHandler, RuntimeHandlerError
from gpu_platform_agent.runtime_program import RuntimeProgramError, ServingProgram
from gpu_platform_agent.scoped_runc import ScopedRunc
from gpu_platform_agent.scoped_runtime_guard import RuntimeTarget
from gpu_platform_agent.systemd_deadline_install import SystemdDeadlineInstaller
from gpu_platform_contracts.planning import plan_workload
from gpu_platform_contracts.runtime_program import program_intent_sha256
from gpu_platform_contracts.user_serving import UserServingDraft
from gpu_platform_evidence import canonical, digest, generate
from test_user_lws_compiler import example
from test_workload_compiler import NOW, ref

elf = fixtures.elf
native_setup = fixtures.native_setup
native_os = fixtures.native_os
head = fixtures.head
handler_setup = fixtures.handler_setup
gpu_setup = fixtures.setup


@pytest.fixture(autouse=True)
def mapped_native(monkeypatch):
    monkeypatch.setattr(fixtures.gpu, "capture_mapping", lambda scope, *_: fixtures.mapping(scope))


def intent():
    group, d, p, b = example()
    d["spec"]["resources"].update(
        gpu_per_node=1, cpu_millicores_per_node=250, memory_bytes_per_node=268435456
    )
    b["revision_sha256"] = plan_workload(d["spec"], p, now=NOW)["revision_sha256"]
    group["binding"]["user_runtime"] = b
    group["start_before"] = NOW + timedelta(seconds=30)
    return group, d


@pytest.fixture
def target():
    group, _ = intent()
    return RuntimeTarget.from_group(
        group,
        allocation_id=ref("allocation")["uid"],
        generation=1,
        rank=0,
        boot_id=ref("boot")["uid"],
        pod_uid=ref("pod")["uid"],
        container_id="1" * 64,
        spec_sha256="2" * 64,
        allocation_sha256="a" * 64,
    )


def program(target, draft=None):
    d = UserServingDraft.model_validate(draft or intent()[1])
    return ServingProgram.prepare(
        target,
        d,
        options_sha256=digest(d.options.model_dump(mode="json")),
        runtime_environment={
            "LWS_WORKER_INDEX": str(target.rank),
            "LWS_GROUP_SIZE": "2",
            "PATH": "/usr/bin:/bin",
        },
    )


def spec(target, mapped, approval):
    body = fixtures.body(target, mapped)
    d = approval.draft
    argv = (
        d.options.worker_argv if target.rank and d.options.worker_argv is not None else d.spec.argv
    )
    body["process"].update(
        args=list(argv),
        cwd=d.spec.working_directory,
        env=[f"{e.name}={e.value}" for e in d.spec.environment]
        + [f"{e.environment_name}=ephemeral-test-secret" for e in d.spec.secret_refs]
        + ["LWS_WORKER_INDEX=" + str(target.rank), "LWS_GROUP_SIZE=2", "PATH=/usr/bin:/bin"],
    )
    body["linux"]["resources"] = {
        "cpu": {"period": 100000, "quota": d.spec.resources.cpu_millicores_per_node * 100},
        "memory": {"limit": d.spec.resources.memory_bytes_per_node},
    }
    body["mounts"] = [
        {
            "destination": r.mount_path,
            "type": "bind",
            "source": "/approved/" + str(r.storage_id),
            "options": ["bind", "nosuid", "nodev", "ro" if r.read_only else "rw"],
        }
        for r in d.spec.storage_refs
    ]
    return body


def validate(target, body, mapped, approval):
    raw = canonical(body)
    t = replace(target, spec_sha256=hashlib.sha256(raw).hexdigest())
    g = GPUSpec(
        t.sha256,
        t.binding.run_as_user,
        t.binding.run_as_group,
        "rootfs",
        canonical(body["mounts"]).decode(),
        None,
        mapped,
        tuple(g for g, _ in mapped.gpus),
        approval,
    )
    g.spec(raw, t)
    return g, t, raw


@pytest.mark.parametrize("rank", [0, 1])
def test_exact_rank_program_literal_values_resources_and_roundtrip(target, rank):
    target = replace(target, rank=rank)
    p = program(target)
    mapped = fixtures.mapping(target.scope)
    body = spec(target, mapped, p)
    g, t, raw = validate(target, body, mapped, p)
    p.spec(body, t)
    assert p.binding(t) == next(
        i.reference
        for i in p.draft.spec.images
        if i.architecture == t.binding.nodes[rank].architecture
    )
    assert p.intent_sha256(t) == program_intent_sha256(p.draft, t.binding, rank)
    assert GPUSpec.from_record(g.record()).record() == g.record()
    assert ServingProgram.from_record(p.record()).sha256 == p.sha256
    assert b"ephemeral-test-secret" not in canonical(g.record())
    assert b"ephemeral-test-secret" in raw  # Only original private OCI contains resolved values.
    with pytest.raises(FrozenInstanceError):
        p.rank = 1


@pytest.mark.parametrize(
    "change",
    [
        "argv",
        "shell",
        "cwd",
        "literal",
        "expanded",
        "extra-env",
        "duplicate-env",
        "missing-secret",
        "env-nul",
        "env-shape",
        "quota",
        "period",
        "cpu-bool",
        "memory",
        "memory-bool",
        "extra-resource",
        "missing-cpu",
        "storage-missing",
        "storage-ro",
        "storage-nodev",
    ],
)
def test_rehashed_OCI_cannot_replace_approved_program_or_limits(target, change):
    p, mapped = program(target), fixtures.mapping(target.scope)
    body = spec(target, mapped, p)
    proc, res = body["process"], body["linux"]["resources"]
    if change == "argv":
        proc["args"] = ["other-engine"]
    elif change == "shell":
        proc["args"] = ["sh", "-c", " ".join(proc["args"])]
    elif change == "cwd":
        proc["cwd"] = "/"
    elif change in {"literal", "expanded"}:
        proc["env"][0] = "PUBLIC=" + ("other" if change == "literal" else "literal $$TOKEN")
    elif change == "extra-env":
        proc["env"].append("LD_PRELOAD=/attacker.so")
    elif change == "duplicate-env":
        proc["env"].append(proc["env"][0])
    elif change == "missing-secret":
        proc["env"] = [e for e in proc["env"] if not e.startswith("TOKEN=")]
    elif change == "env-nul":
        proc["env"][0] += "\x00"
    elif change == "env-shape":
        proc["env"] = {}
    elif change == "quota":
        res["cpu"]["quota"] += 1
    elif change == "period":
        res["cpu"]["period"] = 100001
    elif change == "cpu-bool":
        res["cpu"]["quota"] = True
    elif change == "memory":
        res["memory"]["limit"] += 1
    elif change == "memory-bool":
        res["memory"]["limit"] = True
    elif change == "extra-resource":
        res["unified"] = {"memory.max": "max"}
    elif change == "missing-cpu":
        res.pop("cpu")
    elif change == "storage-missing":
        body["mounts"].pop()
    elif change == "storage-ro":
        body["mounts"][0]["options"].append("rw")
    else:
        body["mounts"][0]["options"].remove("nodev")
    with pytest.raises(GPUSpecError):
        validate(target, body, mapped, p)


@pytest.mark.parametrize(
    "change",
    [
        "rank",
        "rank-bool",
        "options",
        "revision",
        "binding",
        "extra",
        "profile",
        "noncanonical",
        "runtime-key",
        "runtime-index",
        "runtime-shadow",
        "runtime-nul",
    ],
)
def test_program_record_and_original_bindings_are_closed(target, change):
    p = program(target)
    value = deepcopy(p.record())
    if change == "rank":
        value["rank"] = 2
    elif change == "rank-bool":
        value["rank"] = True
    elif change == "options":
        value["options_sha256"] = "f" * 64
    elif change == "revision":
        d = p.draft.model_dump(mode="json")
        d["spec"]["argv"] = ["other-program"]
        value["draft_json"] = canonical(d).decode()
    elif change == "binding":
        value["binding_sha256"] = "f" * 64
    elif change == "extra":
        value["permission_current"] = True
    elif change == "profile":
        value["profile"] = "fixture"
    elif change == "noncanonical":
        value["draft_json"] += " "
    else:
        env = {"LWS_WORKER_INDEX": "0", "LWS_GROUP_SIZE": "2"}
        if change == "runtime-key":
            env["LD_PRELOAD"] = "/attacker.so"
        elif change == "runtime-index":
            env["LWS_WORKER_INDEX"] = "1"
        elif change == "runtime-shadow":
            env["PATH"] = "/bin"
            d = p.draft.model_dump(mode="json")
            d["spec"]["environment"].append({"name": "PATH", "value": "/other"})
            value["draft_json"] = canonical(d).decode()
        else:
            env["LWS_GROUP_SIZE"] += "\x00"
        value["runtime_environment_json"] = canonical(env).decode()
    with pytest.raises(RuntimeProgramError):
        ServingProgram.from_record(value).binding(target)


def test_v1_gpu_descriptor_is_byte_compatible_and_cannot_strip_v2_program(target):
    p, mapped = program(target), fixtures.mapping(target.scope)
    g, *_ = validate(target, spec(target, mapped, p), mapped, p)
    old = replace(g, program=None)
    assert old.record()["profile"] == "runtime-gpu-device-spec/v1"
    assert "program" not in old.record() and GPUSpec.from_record(old.record()) == old
    value = g.record()
    value.pop("program")
    with pytest.raises(GPUSpecError):
        GPUSpec.from_record(value)
    value = g.record() | {"profile": "runtime-gpu-device-spec/v1"}
    with pytest.raises(GPUSpecError):
        GPUSpec.from_record(value)


@pytest.mark.parametrize("resource", ["gpu", "cpu", "memory"])
def test_original_allocation_resources_must_match_bound_program(target, resource):
    p, mapped = program(target), fixtures.mapping(target.scope)
    allocation = {
        "allocation_id": target.allocation_id,
        "generation": target.generation,
        "rank": target.rank,
        "group_id": target.group_id,
        "attempt_id": str(target.binding.attempt_id),
        "pod_uid": target.pod_uid,
        "container_id": target.container_id,
        "node_uid": target.scope.node_uid,
        "boot_id": target.boot_id,
        "ended_at": None,
        "device_uuids": [fixtures.GPU],
        "gpu": 1,
        "cpu": 250,
        "memory": 268435456,
    }
    allocation[resource] += 1
    target = replace(target, allocation_sha256=digest(allocation))
    with pytest.raises(GPUSpecError):
        GPUSpec.prepare(target, allocation, mapped, root="rootfs", mounts=[], program=p)


@pytest.fixture
def bound_native(gpu_setup, tmp_path):
    h, original, native, gate, current, mapped, s, *_ = gpu_setup
    p = program(native.target)
    body = spec(native.target, mapped, p)
    body["linux"]["cgroupsPath"] = native.oci_deadline.group
    approval, target, raw = validate(native.target, body, mapped, p)
    original.close()
    Path(native.bundle, "config.json").write_bytes(raw)
    plan = replace(h.installer.plan, target=target)
    h.installer.reader.plan = plan
    reader = RuntimeAllocationHeadReader(
        s[4].box,
        s[4].remote,
        target,
        registration_sha256=s[4].registration_sha256,
        session_id=s[4].session_id,
        max_age=s[4].max_age,
        clock=h.clock,
    )
    current[0] = replace(current[0], target_sha256=target.sha256)
    native = ScopedRunc(
        target,
        authority=object(),
        binary=native.binary,
        binary_sha256=native.binary_sha256,
        root=native.root,
        root_pin=native.root_pin,
        bundle=native.bundle,
        bundle_pin=native.bundle_pin,
        oci_deadline=replace(native.oci_deadline, plan=plan),
        gpu_spec=approval,
    )
    a = RuntimeDispatchAuthority(
        tmp_path / "program-journal",
        target,
        native.custody_sha256,
        generate()[0],
        current_reader=lambda *_: current[0],
        allocation_head_reader=reader,
        create=True,
    )
    native.authority = a
    installer = SystemdDeadlineInstaller(a, h.installer.reader, run=h.installer.run, clock=h.clock)
    handler = RuntimeHandler(a, native, installer, clock=h.clock)
    handler.install_deadline("anchor")
    handler.install_deadline("timer")
    device = RuntimeDeviceInstaller(
        a, installer.reader, approval.policy, kernel=gate.kernel, clock=h.clock
    )
    a.device_gate = device
    device.install()
    key = tmp_path / "program-key"
    key.write_bytes(bytes.fromhex(a.journal.key))
    key.chmod(0o600)
    receipt = bootstrap.retain(handler, key_file=str(key))
    try:
        yield handler, current, receipt, s[-1]
    finally:
        a.close()


def test_32_native_competitors_and_original_program_restart(bound_native):
    h, current, receipt, counter = bound_native
    with ThreadPoolExecutor(max_workers=16) as pool:
        results = list(pool.map(lambda _: h.invoke("create"), range(32)))
    assert sum(r["native_invoked"] for r in results) == 1
    p = h.native.gpu_spec.program
    assert p is not None
    directory = str(h.authority.journal.directory)
    before = fixtures.fixtures.native_fixture.calls(counter)
    h.authority.close()
    with bootstrap.restore(
        directory,
        receipt,
        current_reader=lambda *_: current[0],
        head_reader=h.head_reader,
        os_reader=h.installer.reader,
        clock=h.clock,
    ) as restored:
        assert restored.native.gpu_spec.program.record() == p.record()
        assert not restored.invoke("create")["native_invoked"]
        assert fixtures.fixtures.native_fixture.calls(counter) == before
        assert restored.invoke("kill")["native_invoked"]
    assert not bootstrap.inspect(directory, receipt)["physical_release_verified"]


def test_changed_program_before_effect_never_retries_after_repair(bound_native):
    h, current, receipt, counter = bound_native
    before = fixtures.fixtures.native_fixture.calls(counter)
    path = Path(h.native.bundle, "config.json")
    original = path.read_bytes()
    path.write_bytes(original + b" ")
    with pytest.raises(RuntimeHandlerError):
        h.invoke("create")
    assert fixtures.fixtures.native_fixture.calls(counter) == before
    path.write_bytes(original)
    with pytest.raises(RuntimeHandlerError):
        h.invoke("create")
    assert fixtures.fixtures.native_fixture.calls(counter) == before
    assert h.authority.journal.state()["operations"]["create"]["exit_code"] is None


def test_Unresolved_start_receipt_loss_keeps_program_and_does_not_retry(bound_native, monkeypatch):
    h, current, receipt, counter = bound_native
    h.invoke("create")
    append = h.authority.journal.append

    def lost(kind, *args):
        if kind == "Receipt" and args[-1].get("operation") == "start":
            raise OSError("lost fixture receipt")
        return append(kind, *args)

    with monkeypatch.context() as patch:
        patch.setattr(h.authority.journal, "append", lost)
        with pytest.raises(RuntimeHandlerError):
            h.invoke("start")
    before = fixtures.fixtures.native_fixture.calls(counter)
    directory = str(h.authority.journal.directory)
    h.authority.close()
    with bootstrap.restore(
        directory,
        receipt,
        current_reader=lambda *_: current[0],
        head_reader=h.head_reader,
        os_reader=h.installer.reader,
        clock=h.clock,
    ) as restored:
        with pytest.raises(RuntimeHandlerError):
            restored.invoke("start")
        assert fixtures.fixtures.native_fixture.calls(counter) == before
