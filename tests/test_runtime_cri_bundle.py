"""Real local original files/journal/ELF; shim/OS/BPF/provider are fixtures."""

import hashlib
import json
import os
import shutil
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path

import pytest
import test_runtime_cri as io
import test_runtime_provision as f
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent import runtime_cri_bundle as handoff
from gpu_platform_agent import runtime_provision as provision
from gpu_platform_agent.gpu_device_spec import GPUSpecError
from gpu_platform_agent.runtime_cri import CRINativeOptions
from gpu_platform_agent.runtime_program import ServingProgram
from gpu_platform_agent.scoped_runc import DirectoryPin
from gpu_platform_evidence import canonical

target = f.target
elf = f.elf
native_setup = f.native_setup
native_os = f.native_os
head = f.head
handler_setup = f.handler_setup
gpu_setup = f.gpu_setup
image_native = f.image_native
inputs = f.inputs
cri_elf = io.cri_elf


@pytest.fixture
def incoming(inputs, native_os, tmp_path, monkeypatch):
    target, kwargs, *_ = inputs
    target = io.class_target(target)
    old = kwargs["program"]
    kwargs["program"] = ServingProgram.prepare(
        target,
        old.draft,
        options_sha256=old.options_sha256,
        runtime_environment=json.loads(old.runtime_environment_json),
    )
    first = provision.prepare_bundle(target, **kwargs)  # Existing approved fixture compiler.
    # Class is part of the original plan's resource name. Refresh ONLY TEST OS
    # metadata for this first approved class, not product checks or live units.
    _, reader, values, _, root, timer, helper = native_os
    plan = first.plan
    reader._path = {plan.service: root, plan.timer: timer, plan.stop_service: helper}.__getitem__
    values[(root, "Unit", "Id")]["data"] = plan.service
    values[(timer, "Unit", "Id")]["data"] = plan.timer
    values[(helper, "Unit", "Id")]["data"] = plan.stop_service
    values[(root, "Service", "ControlGroup")]["data"] = "/system.slice/" + plan.service
    values[(root, "Service", "ExecStart")]["data"][0][1] = plan.anchor_command
    values[(timer, "Timer", "Unit")]["data"] = plan.stop_service
    values[(helper, "Service", "ExecStart")]["data"][0][1] = plan.stop_command
    from gpu_platform_agent import runtime_device_install

    group = tmp_path / "handoff-cgroup-fixture"
    group.mkdir(mode=0o700)

    @contextmanager
    def opened(path, *, directory):
        assert path == "/sys/fs/cgroup/system.slice/" + plan.service and directory
        fd = os.open(group, os.O_RDONLY | os.O_DIRECTORY)
        try:
            yield fd
        finally:
            os.close(fd)

    monkeypatch.setattr(runtime_device_install, "opened", opened)
    path = Path(first.directory, "config.json")
    path.chmod(0o644)  # Model upstream bundle output, NOT actual shim deployment.
    lock = threading.RLock()  # Explicit fixture, not actual exclusive allocation.
    options = kwargs | {
        "directory_pin": first.directory_pin,
        "creation_lease": lambda _: lock,
        "expected_spec_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }
    monkeypatch.setattr(handoff, "network_pin", provision.network_pin)  # Only TEST fake netns.
    return target, options, inputs


def receive(incoming):
    target, options, _ = incoming
    return handoff.handoff_bundle(target, **options)


def rewrite(incoming, body):
    path = Path(incoming[1]["directory"], "config.json")
    path.write_bytes(canonical(body))
    incoming[1]["expected_spec_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()


def relative(incoming):
    options = incoming[1]
    root = str(Path(options["directory"], "rootfs"))
    shutil.move(options["image"].root, root)
    options["image"] = replace(options["image"], root=root)  # Same original inode/tree fixture.
    path = Path(options["directory"], "config.json")
    body = json.loads(path.read_bytes())
    body["root"]["path"] = "rootfs"
    rewrite(incoming, body)


def test_noncanonical_upstream_JSON_is_verified_and_kept_byte_exact_without_secret_record(incoming):
    path = Path(incoming[1]["directory"], "config.json")
    raw = json.dumps(json.loads(path.read_bytes()), indent=2, ensure_ascii=False).encode()
    path.write_bytes(raw)
    incoming[1]["expected_spec_sha256"] = hashlib.sha256(raw).hexdigest()
    p = receive(incoming)
    assert path.read_bytes() == raw
    assert p.target.spec_sha256 == hashlib.sha256(raw).hexdigest()
    assert f.PRIVATE_VALUE not in repr(p)
    assert f.PRIVATE_VALUE.encode() not in canonical(p.gpu_spec.record())


@pytest.mark.parametrize("root", ["absolute", "relative"])
@pytest.mark.parametrize("reverse_env", [False, True])
def test_same_original_bundle_raw_and_rootfs_no_new_OCI_or_container(
    incoming,
    tmp_path,
    cri_elf,
    root,
    reverse_env,
):
    if root == "relative":
        relative(incoming)
    path = Path(incoming[1]["directory"], "config.json")
    if reverse_env:
        body = json.loads(path.read_bytes())
        body["process"]["env"].reverse()
        rewrite(incoming, body)
    raw, inode = path.read_bytes(), path.stat().st_ino
    p = receive(incoming)
    assert path.read_bytes() == raw and path.stat().st_ino == inode
    assert path.stat().st_mode & 0o777 == 0o600
    assert p.target.spec_sha256 == hashlib.sha256(raw).hexdigest()
    assert p.gpu_spec.record()["profile"] == "runtime-gpu-device-spec/v3"
    factory = f.factory_kwargs(p, incoming[2], tmp_path)
    factory.update(
        binary=str(cri_elf), binary_sha256=hashlib.sha256(cri_elf.read_bytes()).hexdigest()
    )
    node, receipt = provision.create_node(
        p, **factory, cri=CRINativeOptions("/run/containerd/runc/k8s.io")
    )
    try:
        with pytest.raises(provision.ProvisionError):
            receive(incoming)  # Original claim now exists; cannot recapture.
        f.install(node, incoming[2])
        assert io.invoke(node.handler)[0]["native_invoked"]
        assert io.invoke(node.handler, "start")[0]["native_invoked"]
        assert (
            bootstrap.load(str(factory["journal_directory"]), receipt)[2].gpu_spec.record()
            == p.gpu_spec.record()
        )
        node.handler.authority.close()
        shutil.move(p.directory, p.directory + "-retained")
        with bootstrap.restore(
            str(factory["journal_directory"]),
            receipt,
            current_reader=factory["current_reader"],
            head_reader=factory["head_reader"],
            os_reader=factory["os_reader"],
            clock=factory["clock"],
        ) as restored:
            assert io.invoke(restored, "kill")[0]["native_invoked"]
            assert io.invoke(restored, "delete")[0]["native_invoked"]
        assert f.fixtures.calls(incoming[2][-1]) == ["create", "start", "kill", "delete"]
    finally:
        node.handler.authority.close()


@pytest.mark.parametrize(
    "bad",
    [
        "no-class",
        "old-spec",
        "no-lease",
        "no-program",
        "direct-program",
        "no-image",
        "wrong-pin",
        "wrong-hash",
        "init.pid",
        "initial-custody.json",
        "hardlink",
        "symlink",
        "writable",
        "directory",
        "bundle-public",
    ],
)
def test_untrusted_existing_or_uncertain_input_never_hardened_adopted_or_executed(
    incoming,
    tmp_path,
    bad,
):
    target, options, inputs = incoming
    path = Path(options["directory"], "config.json")
    if bad == "no-class":
        target = replace(target, binding=target.binding.model_copy(update={"runtime_class": None}))
    elif bad == "old-spec":
        target = replace(target, spec_sha256=options["expected_spec_sha256"])
    elif bad == "no-lease":
        options["creation_lease"] = None
    elif bad == "no-program":
        options["program"] = None
    elif bad == "direct-program":
        options["program"] = replace(options["program"], watchdog_sha256=None)
    elif bad == "no-image":
        options["image"] = None
    elif bad == "wrong-pin":
        other = tmp_path / "other-bundle"
        other.mkdir(mode=0o700)
        options["directory_pin"] = DirectoryPin.capture(str(other))
    elif bad == "wrong-hash":
        options["expected_spec_sha256"] = "f" * 64
    elif bad in {"init.pid", "initial-custody.json"}:
        Path(options["directory"], bad).write_bytes(b"original unknown bytes")
    elif bad == "hardlink":
        os.link(path, tmp_path / "other-link")
    elif bad == "symlink":
        other = tmp_path / "original-config"
        path.rename(other)
        path.symlink_to(other)
    elif bad == "writable":
        path.chmod(0o666)
    elif bad == "directory":
        path.unlink()
        path.mkdir()
    else:
        Path(options["directory"]).chmod(0o755)
    before = path.stat().st_mode
    with pytest.raises(provision.ProvisionError, match="^RuntimeInitialProvisionRejected$"):
        handoff.handoff_bundle(target, **options)
    assert path.stat().st_mode == before
    assert not f.fixtures.calls(inputs[-1])


@pytest.mark.parametrize(
    "change",
    [
        "argv",
        "deadline",
        "cgroup",
        "secret",
        "duplicate-env",
        "image",
        "root",
        "root-readwrite",
        "network",
        "mount",
        "terminal",
        "hook",
    ],
)
def test_rehash_does_not_approve_other_execution_or_CRI_resources(incoming, change):
    options = incoming[1]
    path = Path(options["directory"], "config.json")
    body = json.loads(path.read_bytes())
    if change == "argv":
        body["process"]["args"][5] = "unapproved"
    elif change == "deadline":
        body["process"]["args"][4] = "0"
    elif change == "cgroup":
        body["linux"]["cgroupsPath"] = "/"
    elif change == "secret":
        body["process"]["env"] = [
            e if not e.startswith("TOKEN=") else "TOKEN=not-original"
            for e in body["process"]["env"]
        ]
    elif change == "duplicate-env":
        body["process"]["env"].append(body["process"]["env"][0])
    elif change == "image":
        Path(options["image"].root, "bin/program").write_bytes(b"changed")
    elif change == "root":
        body["root"]["path"] = "/other-rootfs"
    elif change == "root-readwrite":
        body["root"]["readonly"] = False
    elif change == "network":
        next(n for n in body["linux"]["namespaces"] if n["type"] == "network")["path"] = (
            "/other-netns"
        )
    elif change == "mount":
        body["mounts"][0]["source"] = "/other-source"
    elif change == "terminal":
        body["process"]["terminal"] = True
    else:
        body["hooks"] = {"prestart": [{"path": "/unapproved-hook"}]}
    rewrite(incoming, body)
    with pytest.raises(provision.ProvisionError):
        receive(incoming)
    assert path.stat().st_mode & 0o777 == 0o644
    assert not f.fixtures.calls(incoming[2][-1])


@pytest.mark.parametrize("which", ["file", "parent"])
def test_fsync_failure_keeps_original_bytes_without_new_claim(incoming, monkeypatch, which):
    path = Path(incoming[1]["directory"], "config.json")
    raw = path.read_bytes()
    real = os.fsync

    def fail(fd):
        name = os.readlink(f"/proc/self/fd/{fd}")
        if name == str(path if which == "file" else path.parent):
            raise OSError("private test detail")
        return real(fd)

    monkeypatch.setattr(os, "fsync", fail)
    with pytest.raises(provision.ProvisionError):
        receive(incoming)
    assert path.read_bytes() == raw
    assert not Path(path.parent, "initial-custody.json").exists()


@pytest.mark.parametrize("change", ["same-inode", "replacement"])
def test_secret_IO_cannot_swap_config_before_permission_hardening(incoming, change):
    options = incoming[1]
    path = Path(options["directory"], "config.json")

    def swap(_):
        if change == "replacement":
            path.rename(path.with_name("retained-config"))
        path.write_bytes(b"changed during API read")
        path.chmod(0o644)

    options["api"].hook = swap
    with pytest.raises(provision.ProvisionError):
        receive(incoming)
    assert path.stat().st_mode & 0o777 == 0o644


def test_relative_root_requires_exact_bundle_not_cwd_or_another_verified_image(incoming):
    relative(incoming)
    p = receive(incoming)
    raw = Path(p.directory, "config.json").read_bytes()
    for directory in (None, "/other-bundle", p.directory + "/rootfs"):
        with pytest.raises(GPUSpecError):
            p.gpu_spec.spec(raw, p.target, bundle=directory)
    assert not p.gpu_spec.spec(raw, p.target, bundle=p.directory)["physical_release_verified"]


def test_creation_lease_covers_all_original_input_IO_and_32_claim_competitors(
    incoming,
    tmp_path,
):
    lock = threading.RLock()

    @contextmanager
    def lease(_):
        with lock:
            yield

    incoming[1]["creation_lease"] = lease
    incoming[1]["api"].hook = lambda _: (
        pytest.fail("input IO outside original lease") if not lock._is_owned() else None
    )
    p = receive(incoming)
    incoming[1]["api"].hook = lambda _: None
    factory = f.factory_kwargs(p, incoming[2], tmp_path)
    factory["creation_lease"] = lease

    def claim(_):
        try:
            return provision.create_node(
                p, **factory, cri=CRINativeOptions("/run/containerd/runc/k8s.io")
            )
        except provision.ProvisionError:
            return None

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(claim, range(32)))
    winners = [r for r in results if r is not None]
    assert len(winners) == 1
    winners[0][0].handler.authority.close()
    assert not f.fixtures.calls(incoming[2][-1])
