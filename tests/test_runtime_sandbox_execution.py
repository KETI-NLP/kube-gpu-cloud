"""Real offline bytes/ELF/journal; synthetic central/store/Pod/native rights.

The ELF is NOT runc and no container, GPU, host namespace or pilot is changed.
"""

import hashlib
import shutil
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import replace
from datetime import timedelta

import pytest
import test_runtime_cri as cri
import test_runtime_image as images
import test_scoped_runc as native_fixture
from gpu_platform_agent import scoped_runtime_guard as guard
from gpu_platform_agent.runtime_dispatch_journal import (
    RuntimeDispatchAuthority,
    RuntimeDispatchError,
)
from gpu_platform_agent.runtime_image import ImageRootfs
from gpu_platform_agent.runtime_permission_reader import RuntimePermissionRemote
from gpu_platform_agent.runtime_sandbox_execution import (
    BASE_DEVICES,
    CurrentSandboxRuntime,
    SandboxExecutionError,
    prepare,
)
from gpu_platform_agent.runtime_sandbox_member import (
    OriginalSandboxMemberPreparation,
    SandboxMemberTarget,
)
from gpu_platform_agent.scoped_runc import DirectoryPin, NativeTransportError, ScopedRunc
from gpu_platform_evidence import canonical, generate
from runtime_member_fixture import member_fixture
from test_workload_compiler import NOW

target = native_fixture.target
elf = native_fixture.elf


@pytest.fixture
def setup(target, tmp_path, elf, cri_options=None, create_dispatch=True):
    if type(target) is SandboxMemberTarget:
        member = target  # Actual central CPU identity, no TEST GPU carrier needed.
    else:
        app = cri.class_target(target)
        member = SandboxMemberTarget(
            app.binding,
            app.group_id,
            app.generation,
            app.rank,
            app.boot_id,
            app.pod_uid,
            app.start_before,
        )
    graph, receipt, objects, _ = member_fixture(member)
    remote = object.__new__(RuntimePermissionRemote)  # TEST central transport, no grant
    remote.prepare_member = lambda *_a, **_k: graph.prepared
    mutex = threading.RLock()
    held = [0]

    @contextmanager
    def lease(_target):
        with mutex:
            held[0] += 1
            try:
                yield
            finally:
                held[0] -= 1

    original = OriginalSandboxMemberPreparation(
        member, remote, graph.upstream, creation_lease=lease, current=lambda: None
    )
    original.accept(receipt)
    bundle, root = tmp_path / "bundle", tmp_path / "runtime"
    bundle.mkdir(mode=0o700)
    root.mkdir(mode=0o700)
    rootfs = images.rootfs(bundle)

    def mutate(manifest, config, _bodies, add):
        config["config"] = {"Entrypoint": ["/command"], "Env": ["PATH=/usr/bin:/bin"]}
        manifest["config"] = add(canonical(config), images.CONFIG)

    archive, reference, _, _, config = images.make_archive(tmp_path, mutate=mutate)
    image = ImageRootfs.prepare(
        archive, reference=reference, architecture="amd64", root=str(rootfs)
    )
    body = {
        "ociVersion": "1.0.2",
        "root": {"path": "rootfs", "readonly": True},
        "process": {
            "terminal": False,
            "args": ["/command"],
            "env": ["PATH=/usr/bin:/bin"],
            "cwd": "/",
            "user": {"uid": 0, "gid": 0},
            "noNewPrivileges": True,
            "capabilities": {
                k: [] for k in ("bounding", "effective", "permitted", "inheritable", "ambient")
            },
        },
        "linux": {
            "cgroupsPath": "/gpu-platform/pause-" + receipt["container_id"],
            "devices": [],
            "namespaces": [{"type": k} for k in ("mount", "pid", "ipc", "uts", "cgroup")]
            + [{"type": "network", "path": "/run/netns/original-cni"}],
            "resources": {
                "cpu": {"period": 100000, "quota": 10000},
                "memory": {"limit": 32 * 1024**2},
                "devices": [{"allow": False, "access": "rwm"}]
                + [
                    {"allow": True, "type": "c", "major": a, "minor": b, "access": "rw"}
                    for a, b in sorted(BASE_DEVICES)
                ],
            },
        },
        "mounts": [],
    }
    inputs = dict(
        image=image,
        image_config=canonical(config),
        raw_spec=canonical(body),
        bundle=str(bundle),
        network_namespace="/run/netns/original-cni",
        cpu_milli=100,
        memory_bytes=32 * 1024**2,
    )
    executable, policy = prepare(original, **inputs)
    spec = bundle / "config.json"
    spec.write_bytes(inputs["raw_spec"])
    spec.chmod(0o600)
    binary = tmp_path / "binary"
    shutil.copyfile(elf, binary)
    binary.chmod(0o755)
    state = [
        CurrentSandboxRuntime(executable.sha256, executable.scope, True, True, True, True, False)
    ]
    options = dict(
        binary=str(binary),
        binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),
        root=str(root),
        root_pin=DirectoryPin.capture(str(root)),
        bundle=str(bundle),
        bundle_pin=DirectoryPin.capture(str(bundle)),
        sandbox_spec=policy,
        timeout=1,
    )
    if cri_options is not None:
        options["cri"] = cri_options
    key = generate()[0]  # TEST key, never an allocation or fence authority
    custody = ScopedRunc(executable, authority=object(), **options).custody_sha256
    authority = None
    if create_dispatch:
        authority = RuntimeDispatchAuthority(
            tmp_path / "journal",
            executable,
            custody,
            key,
            current_reader=lambda *_: state[0],
            sandbox_preparation=original,
            create=True,
        )
    adapter = ScopedRunc(
        executable, authority=object() if authority is None else authority, **options
    )
    data = dict(
        target=executable,
        policy=policy,
        original=original,
        objects=objects,
        inputs=inputs,
        body=body,
        adapter=adapter,
        authority=authority,
        state=state,
        options=options,
        key=key,
        root=root,
        bundle=bundle,
        held=held,
    )
    try:
        yield data
    finally:
        if type(adapter.authority) is RuntimeDispatchAuthority:
            adapter.authority.close()


def run(s, op="create"):
    return s["adapter"].invoke(op, clock=lambda: NOW)


def reopen(s):
    s["adapter"].authority.close()
    authority = RuntimeDispatchAuthority(
        s["authority"].journal.directory,
        s["target"],
        s["adapter"].custody_sha256,
        s["key"],
        current_reader=lambda *_: s["state"][0],
        sandbox_preparation=s["original"],
    )
    s["adapter"].authority = authority
    return authority


def test_original_receipt_cpu_image_same_dispatch_and_known_restart(setup):
    s = setup
    assert s["target"].container_id == "e" * 64
    assert not set(s["target"].record()) & {"allocation_id", "allocation_sha256"}
    assert not hasattr(s["state"][0], "allocation_current")
    result = run(s)
    assert result["native_invoked"] and result["native_exit_code"] == 0
    assert result["allocation_authority_verified"] is result["physical_release_verified"] is False
    before = s["authority"].journal.bundle()
    with reopen(s) as authority:
        assert authority.journal.bundle() == before
        assert not run(s)["native_invoked"]
        assert run(s, "start")["native_exit_code"] == 0
    assert native_fixture.calls(s["root"]) == ["create", "start"]


@pytest.mark.parametrize(
    "field",
    [
        "permission_current",
        "ownership_current",
        "source_current",
        "independent_deadline_current",
        "launch_fenced",
    ],
)
def test_explicit_current_denials_before_any_intent_or_process(setup, field):
    s = setup
    s["state"][0] = replace(s["state"][0], **{field: field == "launch_fenced"})
    with pytest.raises(guard.RuntimeGuardError):
        run(s)
    assert s["authority"].journal.state()["sequence"] == 0
    assert native_fixture.calls(s["root"]) == []


@pytest.mark.parametrize("operation", ["kill", "delete", "state"])
def test_owned_cleanup_not_new_admission_or_gpu_release(setup, operation):
    s = setup
    s["state"][0] = replace(
        s["state"][0], source_current=False, independent_deadline_current=False, launch_fenced=True
    )
    (s["bundle"] / "config.json").unlink()
    s["original"].lost = True
    assert run(s, operation)["physical_release_verified"] is False


@pytest.mark.parametrize("mode", ["sleep", "signal"])
def test_real_native_loss_remains_unresolved_after_journal_reopen(setup, mode):
    s = setup
    (s["root"] / "behavior").write_text(mode)
    s["adapter"].timeout = 0.05
    with pytest.raises(guard.RuntimeGuardError, match="NativeOutcomeUnknown"):
        run(s)
    before = s["authority"].journal.bundle()
    with reopen(s) as authority:
        with pytest.raises(guard.RuntimeGuardError, match="ReconciliationRequired"):
            run(s)
        assert authority.journal.bundle() == before
    assert native_fixture.calls(s["root"]) == ["create"]


def test_32_competitors_one_original_signed_journal_effect(setup):
    barrier = threading.Barrier(32)

    def competitor(_):
        barrier.wait()
        return run(setup)

    with ThreadPoolExecutor(max_workers=32) as executor:
        results = list(executor.map(competitor, range(32)))
    assert sum(r["native_invoked"] for r in results) == 1
    assert native_fixture.calls(setup["root"]) == ["create"]


@pytest.mark.parametrize(
    "bad",
    [
        "cpu",
        "memory",
        "GPU",
        "wildcard",
        "mount",
        "cap",
        "network",
        "argv",
        "env",
        "writable",
        "unknown",
        "uid-bool",
        "quota-float",
        "readonly-int",
    ],
)
def test_unapproved_original_OCI_rejected_never_rewritten(setup, bad):
    s = setup
    body = deepcopy(s["body"])
    if bad == "cpu":
        body["linux"]["resources"]["cpu"]["quota"] *= 2
    elif bad == "memory":
        body["linux"]["resources"]["memory"]["limit"] *= 2
    elif bad in {"GPU", "wildcard"}:
        body["linux"]["resources"]["devices"].append(
            {
                "allow": True,
                "type": "c",
                "major": 195,
                "minor": 0 if bad == "GPU" else None,
                "access": "rwm",
            }
        )
    elif bad == "mount":
        body["mounts"] = [{"destination": "/dev/nvidia0", "source": "/dev/nvidia0", "type": "bind"}]
    elif bad == "cap":
        body["process"]["capabilities"]["effective"] = ["CAP_SYS_ADMIN"]
    elif bad == "network":
        body["linux"]["namespaces"][-1]["path"] = "/proc/1/ns/net"
    elif bad in {"argv", "env"}:
        body["process"]["args" if bad == "argv" else "env"].append("caller-input")
    elif bad == "writable":
        body["root"]["readonly"] = False
    elif bad == "uid-bool":
        body["process"]["user"]["uid"] = False
    elif bad == "quota-float":
        body["linux"]["resources"]["cpu"]["quota"] = 10000.0
    elif bad == "readonly-int":
        body["root"]["readonly"] = 1
    else:
        body["hooks"] = {}
    with pytest.raises(SandboxExecutionError):
        prepare(s["original"], **(s["inputs"] | {"raw_spec": canonical(body)}))
    assert s["original"].lost
    assert native_fixture.calls(s["root"]) == []


@pytest.mark.parametrize("bad", ["config", "rootfs", "member"])
def test_original_inputs_changed_no_new_identity_or_native(setup, bad):
    s = setup
    inputs = dict(s["inputs"])
    if bad == "config":
        inputs["image_config"] = canonical({"config": {"Entrypoint": ["/bin/sh"]}})
    elif bad == "rootfs":
        (s["bundle"] / "rootfs/bin/program").write_bytes(b"changed")
    else:
        path = next(p for p in s["objects"] if "/pods/" in p)
        s["objects"][path]["metadata"]["uid"] = s["target"].member.group_id
    with pytest.raises(SandboxExecutionError):
        prepare(s["original"], **inputs)
    assert s["original"].lost
    assert native_fixture.calls(s["root"]) == []


def test_no_gpu_reader_or_policy_or_unbound_cpu_adapter(setup):
    s = setup
    with pytest.raises(NativeTransportError):
        ScopedRunc(s["target"], authority=s["authority"], **(s["options"] | {"sandbox_spec": None}))
    with pytest.raises(RuntimeDispatchError):
        with s["authority"].lease(s["target"], "device-allow"):
            pytest.fail("GPU branch")
    s["state"][0] = guard.CurrentRuntime(
        s["target"].sha256, s["target"].scope, True, True, True, True, True, False
    )
    with pytest.raises(guard.RuntimeGuardError, match="CurrentStateInvalid"):
        run(s)


def test_rootfs_changed_after_native_effect_retains_unknown(setup, monkeypatch):
    import gpu_platform_agent.scoped_runc as native

    s = setup
    popen = native.subprocess.Popen

    def changed(*args, **kwargs):
        child = popen(*args, **kwargs)
        (s["bundle"] / "rootfs/bin/program").write_bytes(b"after native effect")
        return child

    monkeypatch.setattr(native.subprocess, "Popen", changed)
    with pytest.raises(guard.RuntimeGuardError, match="NativeOutcomeUnknown"):
        run(s)
    with reopen(s) as authority:
        assert authority.journal.state()["operations"]["create"]["exit_code"] is None
        with pytest.raises(guard.RuntimeGuardError, match="ReconciliationRequired"):
            run(s)
    assert native_fixture.calls(s["root"]) == ["create"]


@pytest.mark.parametrize(
    "phase,committed",
    [("Dispatch", False), ("Dispatch", True), ("Receipt", False), ("Receipt", True)],
)
def test_signed_commit_response_loss_never_duplicates_cpu_effect(
    setup, monkeypatch, phase, committed
):
    s = setup
    append = s["authority"].journal.append

    def fail(kind, *args, **kwargs):
        if kind == phase:
            if committed:
                append(kind, *args, **kwargs)
            raise OSError("private journal credential")
        return append(kind, *args, **kwargs)

    monkeypatch.setattr(s["authority"].journal, "append", fail)
    with pytest.raises(guard.RuntimeGuardError) as caught:
        run(s)
    assert "private" not in str(caught.value)
    with reopen(s):
        if phase == "Dispatch" and not committed:
            assert run(s)["native_invoked"]
        elif phase == "Receipt" and committed:
            assert not run(s)["native_invoked"]
        else:
            with pytest.raises(guard.RuntimeGuardError, match="ReconciliationRequired"):
                run(s)
    assert native_fixture.calls(s["root"]) == (
        [] if phase == "Dispatch" and committed else ["create"]
    )


def test_current_member_revoked_after_intent_retains_unknown_without_native(setup, monkeypatch):
    s = setup
    append = s["authority"].journal.append

    def revoke(kind, *args, **kwargs):
        value = append(kind, *args, **kwargs)
        if kind == "Dispatch":
            s["original"].lost = True
        return value

    monkeypatch.setattr(s["authority"].journal, "append", revoke)
    with pytest.raises(guard.RuntimeGuardError):
        run(s)
    with reopen(s):
        with pytest.raises(guard.RuntimeGuardError, match="ReconciliationRequired"):
            run(s)
        assert run(s, "kill")["physical_release_verified"] is False
    assert native_fixture.calls(s["root"]) == ["kill"]


def test_original_start_window_and_owned_known_replay_after_expiry(setup):
    s = setup
    with pytest.raises(guard.RuntimeGuardError, match="LaunchExpiredOrFuture"):
        s["adapter"].invoke("create", clock=lambda: s["target"].start_before)
    assert run(s)["native_invoked"]
    s["original"].lost = True
    assert not s["adapter"].invoke("create", clock=lambda: NOW + timedelta(days=1))[
        "native_invoked"
    ]
    s["state"][0] = replace(s["state"][0], permission_current=False)
    with pytest.raises(guard.RuntimeGuardError, match="PermissionDenied"):
        run(s)
    assert native_fixture.calls(s["root"]) == ["create"]


def test_entire_native_effect_holds_original_creator_lease(setup, monkeypatch):
    import gpu_platform_agent.scoped_runc as native

    s = setup
    held = s["held"]
    popen = native.subprocess.Popen

    def checked(*args, **kwargs):
        assert held[0] == 1
        return popen(*args, **kwargs)

    monkeypatch.setattr(native.subprocess, "Popen", checked)
    assert run(s)["native_exit_code"] == 0
    assert held[0] == 0
