"""Actual local image files + original sealed ELF/journal, NOT real GPU custody."""

import hashlib
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import replace
from pathlib import Path

import pytest
import test_runtime_program as program_fixture
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent.gpu_device_spec import GPUSpec, GPUSpecError
from gpu_platform_agent.runtime_allocation_head import RuntimeAllocationHeadReader
from gpu_platform_agent.runtime_device_install import RuntimeDeviceInstaller
from gpu_platform_agent.runtime_dispatch_journal import RuntimeDispatchAuthority
from gpu_platform_agent.runtime_handler import RuntimeHandler, RuntimeHandlerError
from gpu_platform_agent.runtime_image import ImageRootfs
from gpu_platform_agent.runtime_program import ServingProgram
from gpu_platform_agent.scoped_runc import ScopedRunc
from gpu_platform_agent.scoped_runtime_guard import RuntimeTarget
from gpu_platform_agent.systemd_deadline_install import SystemdDeadlineInstaller
from gpu_platform_contracts.planning import revision_document
from gpu_platform_contracts.user_serving import UserServingDraft
from gpu_platform_evidence import canonical, digest, generate
from test_runtime_image import make_archive, rootfs
from test_workload_compiler import ref

elf = program_fixture.elf
native_setup = program_fixture.native_setup
native_os = program_fixture.native_os
head = program_fixture.head
handler_setup = program_fixture.handler_setup
gpu_setup = program_fixture.gpu_setup


@pytest.fixture
def target(tmp_path):
    _, reference, *_ = make_archive(tmp_path)
    group, d = program_fixture.intent()
    d["spec"]["images"][0]["reference"] = reference
    draft = UserServingDraft.model_validate(d)
    revision = hashlib.sha256(
        b"gpu-platform:user-workload:v1\x00" + canonical(revision_document(draft.spec))
    ).hexdigest()
    group["binding"]["user_runtime"]["revision_sha256"] = revision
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


@pytest.fixture
def image_native(gpu_setup, tmp_path, monkeypatch):
    h, original, old, gate, current, mapped, s, *_ = gpu_setup
    monkeypatch.setattr(program_fixture.fixtures.gpu, "capture_mapping", lambda *_: mapped)
    archive, reference, *_ = make_archive(tmp_path)
    root = rootfs(tmp_path)
    pin = ImageRootfs.prepare(archive, reference=reference, architecture="amd64", root=str(root))
    d = program_fixture.intent()[1]
    d["spec"]["images"][0]["reference"] = reference
    draft = UserServingDraft.model_validate(d)
    target = old.target
    program = ServingProgram.prepare(
        target,
        draft,
        options_sha256=digest(draft.options.model_dump(mode="json")),
        runtime_environment={
            "LWS_WORKER_INDEX": str(target.rank),
            "LWS_GROUP_SIZE": "2",
            "PATH": "/usr/bin:/bin",
        },
    )
    body = program_fixture.spec(target, mapped, program)
    body["root"]["path"] = pin.root
    body["linux"]["cgroupsPath"] = old.oci_deadline.group
    raw = canonical(body)
    target = replace(target, spec_sha256=hashlib.sha256(raw).hexdigest())
    approval = GPUSpec(
        target.sha256,
        target.binding.run_as_user,
        target.binding.run_as_group,
        pin.root,
        canonical(body["mounts"]).decode(),
        None,
        mapped,
        tuple(g for g, _ in mapped.gpus),
        program,
        pin,
    )
    approval.spec(raw, target)
    # This is a fresh test fixture before native effects, NOT production adoption.
    original.close()
    Path(old.bundle, "config.json").write_bytes(raw)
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
        binary=old.binary,
        binary_sha256=old.binary_sha256,
        root=old.root,
        root_pin=old.root_pin,
        bundle=old.bundle,
        bundle_pin=old.bundle_pin,
        oci_deadline=replace(old.oci_deadline, plan=plan),
        gpu_spec=approval,
    )
    a = RuntimeDispatchAuthority(
        tmp_path / "image-journal",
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
    key = tmp_path / "image-key"
    key.write_bytes(bytes.fromhex(a.journal.key))
    key.chmod(0o600)
    receipt = bootstrap.retain(handler, key_file=str(key))
    try:
        yield handler, current, receipt, s[-1], pin, archive
    finally:
        a.close()


def calls(path):
    return program_fixture.fixtures.fixtures.native_fixture.calls(path)


def test_32_competitors_original_image_bootstrap_and_Known_without_rootfs(image_native):
    h, current, receipt, counter, pin, archive = image_native
    with ThreadPoolExecutor(max_workers=16) as pool:
        results = list(pool.map(lambda _: h.invoke("create"), range(32)))
    assert sum(r["native_invoked"] for r in results) == 1
    assert calls(counter) == ["create"]
    Path(archive).unlink()
    Path(pin.root).rename(Path(pin.root).with_name("retained-rootfs"))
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
        assert restored.native.gpu_spec.image.record() == pin.record()
        assert not restored.invoke("create")["native_invoked"]
        assert calls(counter) == ["create"]
        assert restored.invoke("kill")["native_invoked"]
    assert not bootstrap.inspect(directory, receipt)["physical_release_verified"]


def test_changed_image_before_effect_never_retries_after_repair(image_native):
    h, current, receipt, counter, pin, _ = image_native
    path = Path(pin.root, "bin/program")
    original = path.read_bytes()
    path.write_bytes(b"unapproved rootfs executable")
    with pytest.raises(RuntimeHandlerError):
        h.invoke("create")
    assert calls(counter) == []
    path.write_bytes(original)
    pin.current()
    with pytest.raises(RuntimeHandlerError):
        h.invoke("create")
    assert calls(counter) == []
    assert h.authority.journal.state()["operations"]["create"]["exit_code"] is None


def test_image_rechecked_after_effect_and_Unresolved_survives_original_restart(
    image_native, monkeypatch
):
    h, current, receipt, counter, pin, _ = image_native
    original = ImageRootfs.current
    checks = [0]

    def after_effect(self):
        checks[0] += 1
        if calls(counter):
            Path(pin.root, "bin/program").write_bytes(b"changed during native effect")
        return original(self)

    with monkeypatch.context() as patch:
        patch.setattr(ImageRootfs, "current", after_effect)
        with pytest.raises(RuntimeHandlerError):
            h.invoke("create")
    assert checks[0] >= 2 and calls(counter) == ["create"]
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
        assert restored.native.gpu_spec.image.record() == pin.record()
        with pytest.raises(RuntimeHandlerError):
            restored.invoke("create")
        assert calls(counter) == ["create"]


@pytest.mark.parametrize(
    "change", ["drop-image", "drop-program", "v2-image", "reference", "architecture", "root"]
)
def test_v3_image_record_downgrade_or_rehashed_OCI_does_not_select_new_image(image_native, change):
    h, _, _, counter, _, _ = image_native
    record = deepcopy(h.native.gpu_spec.record())
    if change == "drop-image":
        record.pop("image")
    elif change == "drop-program":
        record.pop("program")
    elif change == "v2-image":
        record["profile"] = "runtime-gpu-device-spec/v2"
    elif change == "reference":
        record["image"]["reference"] = "local.test/other@sha256:" + "a" * 64
    elif change == "architecture":
        record["image"]["architecture"] = "arm64"
    else:
        record["root"] = "/different/rootfs"
    with pytest.raises((GPUSpecError, RuntimeHandlerError)):
        candidate = GPUSpec.from_record(record)
        candidate.spec(Path(h.native.bundle, "config.json").read_bytes(), h.native.target)
    assert calls(counter) == []


def test_start_receipt_loss_cannot_regenerate_image_or_native_custody(image_native, monkeypatch):
    h, current, receipt, counter, pin, archive = image_native
    h.invoke("create")
    append = h.authority.journal.append

    def lost(kind, *args):
        if kind == "Receipt" and args[-1].get("operation") == "start":
            raise OSError("fixture lost StartReceipt")
        return append(kind, *args)

    with monkeypatch.context() as patch:
        patch.setattr(h.authority.journal, "append", lost)
        with pytest.raises(RuntimeHandlerError):
            h.invoke("start")
    assert calls(counter) == ["create", "start"]
    Path(archive).unlink()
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
        assert restored.native.gpu_spec.image.record() == pin.record()
        with pytest.raises(RuntimeHandlerError):
            restored.invoke("start")
        assert calls(counter) == ["create", "start"]
