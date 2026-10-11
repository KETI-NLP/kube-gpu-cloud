"""Actual local O_PATH/inode/Unix/pidfd/S1; authority/native/Pod are TEST.

No node kubelet/GPU/allocation/fence/settlement acceptance is claimed. Only
TEST code creates packets/files; production never invents a future log leaf.
"""

import base64
import os
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy

import pytest
import test_runtime_deferred_run as run
from gpu_platform_agent import runtime_gpu_host_execution as execution
from gpu_platform_agent import runtime_termination_mount as mount
from gpu_platform_evidence import canonical
from gpu_platform_evidence.runtime_cri_wire import create_opaque, message
from test_runtime_cri_request_order import reordered

target = run.target
image = run.image
bridge_binary = run.bridge_binary
pipeline = run.pipeline
wire = run.wire


@pytest.fixture
def tree(tmp_path):
    root = tmp_path / "pods"
    root.mkdir(mode=0o750)
    i = root.stat()
    policy = dict(
        profile=mount.PROFILE,
        pods_directory=str(root),
        pods_directory_pin=dict(device=i.st_dev, inode=i.st_ino, owner=i.st_uid, mode=i.st_mode),
    )
    return root, policy


def leaf_for(root, uid):
    parent = root / uid / "containers" / "engine"
    for directory in (root / uid, root / uid / "containers", parent):
        directory.mkdir(mode=0o700)
    leaf = parent / "93e6456e"
    leaf.write_bytes(b"TEST writable log, not source/native authority")
    leaf.chmod(0o666)
    return leaf


def packet(path):
    value = message("CreateContainerRequest")()
    value.config.mounts.add(
        container_path=mount.DESTINATION, host_path=str(path), selinux_relabel=True
    )
    value.config.annotations["independent"] = "TEST exact"
    return value


@pytest.fixture
def local(tree):
    uid = "aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee"
    root, policy = tree
    leaf = leaf_for(root, uid)
    return policy, uid, leaf, packet(leaf)


def test_one_explicit_field_only_no_future_file_io(local, monkeypatch):
    policy, uid, leaf, value = local
    approved = deepcopy(value)
    approved.config.mounts[0].ClearField("host_path")
    monkeypatch.setattr(mount.os, "open", lambda *_a, **_kw: pytest.fail("policy IO"))
    result = mount.residue(wire(value), policy, uid)
    assert result == create_opaque(wire(approved))
    assert mount.residue(result, policy, uid, approved=True) == result
    assert str(leaf).encode() not in result
    assert value.config.mounts[0].host_path == str(leaf)


@pytest.mark.parametrize(
    "change",
    [
        "uid",
        "engine",
        "leaf",
        "traversal",
        "relative",
        "empty",
        "root",
        "destination",
        "duplicate",
        "missing",
        "readonly",
        "recursive",
    ],
)
def test_wrong_file_class_never_becomes_opaque_policy(local, change):
    policy, uid, leaf, value = local
    m = value.config.mounts[0]
    if change == "uid":
        m.host_path = str(leaf).replace(uid, "f" * 36)
    elif change == "engine":
        m.host_path = str(leaf).replace("/engine/", "/foreign/")
    elif change == "leaf":
        m.host_path = str(leaf.with_name("93E6456E"))
    elif change == "traversal":
        m.host_path = str(leaf.parent) + "/../engine/93e6456e"
    elif change == "relative":
        m.host_path = str(leaf).lstrip("/")
    elif change == "empty":
        m.host_path = ""
    elif change == "root":
        m.host_path = "/foreign/" + uid + "/containers/engine/93e6456e"
    elif change == "destination":
        m.container_path = "/foreign"
    elif change == "duplicate":
        value.config.mounts.add().CopyFrom(m)
    elif change == "missing":
        value.config.ClearField("mounts")
    elif change == "readonly":
        m.readonly = True
    else:
        m.recursive_read_only = True
    with pytest.raises(ValueError):
        mount.residue(wire(value), policy, uid)


@pytest.mark.parametrize(
    "change",
    [
        "security",
        "annotation",
        "mount-extra",
        "relabel",
        "device",
        "resource",
        "log",
        "image-extra",
    ],
)
def test_all_other_opaque_fields_stay_independently_exact(local, change):
    policy, uid, _, value = local
    old = mount.residue(wire(value), policy, uid)
    if change == "security":
        value.config.linux.security_context.seccomp.profile_type = 1
    elif change == "annotation":
        value.config.annotations["foreign"] = "TEST"
    elif change == "mount-extra":
        value.config.mounts.add(host_path="/foreign", container_path="/foreign")
    elif change == "relabel":
        value.config.mounts[0].selinux_relabel = False
    elif change == "device":
        value.config.devices.add(host_path="/dev/foreign", container_path="/dev/foreign")
    elif change == "resource":
        value.config.linux.resources.oom_score_adj = 17
    elif change == "log":
        value.config.log_path = "foreign"
    else:
        value.config.image.annotations["foreign"] = "TEST"
    assert mount.residue(wire(value), policy, uid) != old


@pytest.mark.parametrize(
    "change", ["profile", "extra", "root-mode", "root-owner", "root-inode", "bool", "slash"]
)
def test_declaration_closed_no_wildcard_or_pin_rebase(local, change):
    policy, uid, _, value = local
    policy = deepcopy(policy)
    if change == "profile":
        policy["profile"] = "foreign"
    elif change == "extra":
        policy["adopt_current"] = True
    elif change == "root-mode":
        policy["pods_directory_pin"]["mode"] |= 0o020
    elif change == "root-owner":
        policy["pods_directory_pin"]["owner"] += 1
    elif change == "root-inode":
        policy["pods_directory_pin"]["inode"] = 0
    elif change == "bool":
        policy["pods_directory_pin"]["device"] = True
    else:
        policy["pods_directory"] += "/"
    with pytest.raises(ValueError):
        mount.residue(wire(value), policy, uid)


@pytest.mark.parametrize(
    "change", ["symlink", "hardlink", "fifo", "directory", "mode", "parent-mode", "root-pin"]
)
def test_capture_denies_wrong_actual_file_before_any_effect(local, change):
    policy, uid, leaf, value = local
    if change in {"symlink", "fifo", "directory"}:
        leaf.unlink()
        if change == "symlink":
            leaf.symlink_to(leaf.parent / "foreign")
        elif change == "fifo":
            os.mkfifo(leaf, 0o666)
        else:
            leaf.mkdir()
    elif change == "hardlink":
        os.link(leaf, leaf.with_name("other"))
    elif change == "mode":
        leaf.chmod(0o600)
    elif change == "parent-mode":
        leaf.parent.chmod(0o770)
    else:
        policy["pods_directory_pin"]["inode"] += 1
    with pytest.raises((ValueError, OSError)):
        mount.OriginalTerminationMount(policy, uid, wire(value))


def test_original_path_inode_not_contents_and_unlink_metadata_close(local):
    policy, uid, leaf, value = local
    held = mount.OriginalTerminationMount(policy, uid, wire(value))
    fd = held.fd
    leaf.write_bytes(b"TEST program writes normally; bytes/size/mtime are mutable")
    held.current()
    leaf.unlink()
    with pytest.raises((ValueError, OSError)):
        held.current()
    held.close()
    held.close()
    with pytest.raises(OSError):
        os.fstat(fd)


@pytest.mark.parametrize("changed", ["leaf-mode", "parent-mode"])
def test_changed_mode_denies_creation_but_same_inode_metadata_can_close(local, changed):
    policy, uid, leaf, value = local
    held = mount.OriginalTerminationMount(policy, uid, wire(value))
    fd = held.fd
    (leaf if changed == "leaf-mode" else leaf.parent).chmod(0o777)
    with pytest.raises(ValueError):
        held.current()
    held.close()
    with pytest.raises(OSError):
        os.fstat(fd)


def test_actual_fork_cannot_revalidate_or_dispose_parent_owner(local):
    policy, uid, _, value = local
    held = mount.OriginalTerminationMount(policy, uid, wire(value))
    child = os.fork()
    if child == 0:
        try:
            for action in (held.current, held.close):
                try:
                    action()
                except ValueError:
                    continue
                os._exit(1)
            os.fstat(held.fd)
            os._exit(0)
        except BaseException:
            os._exit(2)
    assert os.waitpid(child, 0)[1] == 0
    held.current()
    held.close()


@pytest.mark.parametrize("change", ["file", "engine", "root", "policy", "foreign-fd", "fork-owner"])
def test_original_handles_never_rebased_to_replacement(local, change):
    policy, uid, leaf, value = local
    held = mount.OriginalTerminationMount(policy, uid, wire(value))
    foreign = None
    old_pid, old_fd = held.pid, held.fd
    try:
        if change == "file":
            leaf.rename(leaf.with_name("saved"))
            leaf.write_bytes(b"TEST replacement")
            leaf.chmod(0o666)
        elif change == "engine":
            leaf.parent.rename(leaf.parent.with_name("saved"))
            leaf.parent.mkdir(mode=0o700)
        elif change == "root":
            root = leaf.parents[3]
            root.rename(root.with_name("saved"))
            root.mkdir(mode=0o750)
        elif change == "policy":
            held.policy["pods_directory_pin"]["inode"] += 1
        elif change == "foreign-fd":
            other = leaf.with_name("foreign")
            other.write_bytes(b"TEST foreign")
            other.chmod(0o666)
            foreign = os.open(other, os.O_PATH | os.O_CLOEXEC)
            held.fd = foreign
        else:
            held.pid += 1
        with pytest.raises((ValueError, OSError)):
            held.current()
        if change in {"policy", "foreign-fd", "fork-owner"}:
            with pytest.raises(ValueError):
                held.close()
        if foreign is not None:
            os.fstat(foreign)
    finally:
        held.pid, held.fd = old_pid, old_fd
        held.policy = deepcopy(policy)
        held.close()
        if foreign is not None:
            os.close(foreign)


@pytest.fixture
def case(target, image, tree):
    c = run.custody.deferred.approved_case(
        run.custody.deferred.ingress.declaration.__wrapped__(target), image
    )
    root, _ = tree
    leaf = leaf_for(root, c["target"].pod_uid)
    create = message("CreateContainerRequest").FromString(c["pair"][1])
    create.config.mounts.add(
        host_path=str(leaf), container_path=mount.DESTINATION, selinux_relabel=True
    )
    c["pair"] = c["pair"][0], wire(create)
    c["termination_leaf"] = leaf
    return c


@pytest.fixture
def declaration(target, case, tree, tmp_path_factory):
    value = run.declaration.__wrapped__(target, case, tmp_path_factory)
    value["rpc"]["termination_mount"] = tree[1]
    approved = message("CreateContainerRequest").FromString(create_opaque(case["pair"][1]))
    next(m for m in approved.config.mounts if m.container_path == mount.DESTINATION).ClearField(
        "host_path"
    )
    value["rpc"]["create_opaque_base64"] = base64.b64encode(wire(approved)).decode()
    return value


@pytest.fixture
def coordinator(declaration, case, image, tmp_path, monkeypatch):
    fixture = run.coordinator.__wrapped__(declaration, case, image, tmp_path, monkeypatch)
    try:
        yield next(fixture)
    finally:
        fixture.close()


def test_optin_declaration_pure_and_legacy_remains_exact(declaration, case, monkeypatch):
    monkeypatch.setattr(mount.os, "open", lambda *_a, **_kw: pytest.fail("policy IO"))
    assert canonical(execution.inputs(declaration)) == canonical(declaration)
    for name in ("request_custody", "create_mode"):
        bad = deepcopy(declaration)
        del bad["rpc"][name]
        with pytest.raises(execution.GPUHostExecutionError):
            execution.inputs(bad)
    bad = deepcopy(declaration)
    bad["rpc"]["create_opaque_base64"] = base64.b64encode(create_opaque(case["pair"][1])).decode()
    with pytest.raises(execution.GPUHostExecutionError):
        execution.inputs(bad)


def begin(pipeline, case):
    assert "raw" in pipeline[5](run.METHODS[0], case["pair"][0])
    return run.custody.deferred.actual_create(pipeline[1], case)


def test_authenticated_actual_inode_full_original_S1_not_policy_residue(pipeline, case):
    ingress, frame, events, _, _, query, *_ = pipeline
    raw = begin(pipeline, case)
    first = reordered(raw, message("CreateContainerRequest").DESCRIPTOR)
    assert "raw" in query(run.METHODS[1], first)
    held = frame.termination_mount
    held.current()
    cap = frame.cri_capture
    assert cap.journal.host_cri_wire(cap.execution, "CreateContainer", "HostCRIIntent") == first
    assert str(case["termination_leaf"]).encode() in first
    assert "raw" in query(
        run.METHODS[2], wire(message("StartContainerRequest")(container_id=frame.created_id))
    )
    before = cap.journal.host_read()
    case["termination_leaf"].unlink()
    frame.restart_workers()  # SAME owners; disappearance is not release or grant.
    assert "raw" in query(run.METHODS[1], raw)  # Confirmed original ACK replay only.
    assert cap.journal.host_read() == before
    assert events.count("create.run") == events.count("start.run") == 1
    assert not frame.status()["physical_release_verified"]
    frame.close()  # Does not reopen a disappeared Pod/log path.
    assert held.closed


@pytest.mark.parametrize(
    "change", ["missing", "symlink", "mode", "hardlink", "root-pin", "Pod-race", "program"]
)
def test_denials_before_first_Create_intent_or_native_effect(pipeline, case, change):
    _, frame, events, _, _, query, *_ = pipeline
    raw = begin(pipeline, case)
    leaf = case["termination_leaf"]
    if change == "missing":
        leaf.unlink()
    elif change == "symlink":
        leaf.rename(leaf.with_name("saved"))
        leaf.symlink_to(leaf.with_name("saved"))
    elif change == "mode":
        leaf.chmod(0o600)
    elif change == "hardlink":
        os.link(leaf, leaf.with_name("other"))
    elif change == "root-pin":
        root = leaf.parents[3]
        root.rename(root.with_name("saved"))
        root.mkdir(mode=0o750)
    elif change == "Pod-race":
        case["pod"]["metadata"]["uid"] = "ffffffff-bbbb-4ccc-8ddd-eeeeeeeeeeee"
    else:
        v = message("CreateContainerRequest").FromString(raw)
        v.config.command.append("foreign")
        raw = wire(v)
    cap = frame.cri_capture
    before = cap.journal.host_read()
    assert "error" in query(run.METHODS[1], raw)
    assert frame.failed and events.count("create.run") == 0
    assert cap.journal.host_read() == before
    assert "error" in query(run.METHODS[1], raw) and events.count("create.run") == 0


def test_loss_after_Create_prevents_Start_without_erasing_original_intent(pipeline, case):
    _, frame, events, _, _, query, *_ = pipeline
    raw = begin(pipeline, case)
    assert "raw" in query(run.METHODS[1], raw)
    cap = frame.cri_capture
    before = cap.journal.host_read()
    case["termination_leaf"].unlink()
    assert "error" in query(
        run.METHODS[2], wire(message("StartContainerRequest")(container_id=frame.created_id))
    )
    assert frame.failed and events.count("start.run") == 0
    assert cap.journal.host_read() == before


@pytest.mark.parametrize("change", ["mount", "security", "annotation"])
def test_optin_does_not_adopt_remaining_opaque_or_poison_valid_request(pipeline, case, change):
    _, frame, events, _, _, query, *_ = pipeline
    raw = begin(pipeline, case)
    value = message("CreateContainerRequest").FromString(raw)
    if change == "mount":
        value.config.mounts.add(host_path="/foreign", container_path="/foreign")
    elif change == "security":
        value.config.linux.security_context.seccomp.profile_type = 1
    else:
        value.config.annotations["foreign"] = "TEST"
    cap = frame.cri_capture
    before = cap.journal.host_read()
    assert "error" in query(run.METHODS[1], wire(value))
    assert not frame.failed and events.count("create.run") == 0
    assert cap.journal.host_read() == before
    assert "raw" in query(run.METHODS[1], raw)


def test_native_uncertain_Create_preserves_full_Unknown_no_resend(pipeline, case, monkeypatch):
    _, frame, events, _, Port, query, *_ = pipeline
    raw = begin(pipeline, case)
    original = Port.run

    def lost(port):
        if port.name == "create":
            port.kwargs["cri_capture"].begin(
                "CreateContainer", port.kwargs["request"], port.kwargs["received_request"]
            )
            raise ValueError("TEST native outcome unknown, not a failed-allocation proof")
        return original(port)

    monkeypatch.setattr(Port, "run", lost)
    assert "error" in query(run.METHODS[1], raw)
    cap = frame.cri_capture
    before = cap.journal.host_read()
    assert before["unknown_request_outcome"] and frame.failed
    assert cap.journal.host_cri_wire(cap.execution, "CreateContainer", "HostCRIIntent") == raw
    assert "error" in query(run.METHODS[1], raw)
    assert cap.journal.host_read() == before and events.count("create.run") == 0


def test_loss_at_same_S1_intent_boundary_before_native_is_rechecked(pipeline, case, monkeypatch):
    _, frame, events, _, Port, query, *_ = pipeline
    raw = begin(pipeline, case)
    cap = frame.cri_capture
    before = cap.journal.host_read()
    original = Port.run

    def lost(port):
        if port.name == "create":
            case["termination_leaf"].unlink()  # After frame gate, before original S1/native gate.
        return original(port)

    monkeypatch.setattr(Port, "run", lost)
    assert "error" in query(run.METHODS[1], raw)
    assert frame.failed and events.count("create.run") == 0
    assert cap.journal.host_read() == before
    # Result/read/metadata are not new creation permission and do not reopen
    # the missing path. Explicit creation checks still deny it.
    cap.current()
    cap.creation_mount_current("OwnedRead")
    with pytest.raises((ValueError, OSError)):
        cap.creation_mount_current("CreateContainer")


def test_file_replaced_after_confirmed_native_Create_not_ACKed_or_retried(
    pipeline, case, monkeypatch
):
    _, frame, events, _, Port, query, *_ = pipeline
    raw = begin(pipeline, case)
    original = Port.run

    def replace(port):
        result = original(port)
        if port.name == "create":
            leaf = case["termination_leaf"]
            leaf.unlink()
            leaf.write_bytes(b"TEST replacement after native confirmed result")
            leaf.chmod(0o666)
        return result

    monkeypatch.setattr(Port, "run", replace)
    assert "error" in query(run.METHODS[1], raw)
    cap = frame.cri_capture
    before = cap.journal.host_read()
    assert not before["unknown_request_outcome"]  # Native result recorded, client ACK withheld.
    assert frame.failed and events.count("create.run") == 1
    assert "error" in query(run.METHODS[1], raw)
    assert cap.journal.host_read() == before and events.count("create.run") == 1


def test_32_Create_race_one_original_file_one_full_intent_and_alternate_leaf_denied(pipeline, case):
    ingress, frame, events, *_ = pipeline
    raw = begin(pipeline, case)
    with ThreadPoolExecutor(max_workers=16) as pool:
        replies = list(pool.map(lambda _: ingress.dispatch(run.METHODS[1], raw), range(32)))
    assert len(set(replies)) == 1 and events.count("create.run") == 1
    cap = frame.cri_capture
    before = cap.journal.host_read()
    v = message("CreateContainerRequest").FromString(raw)
    next(m for m in v.config.mounts if m.container_path == mount.DESTINATION).host_path = str(
        case["termination_leaf"].with_name("abcd1234")
    )
    with pytest.raises(ValueError):
        ingress.dispatch(run.METHODS[1], wire(v))
    assert cap.journal.host_read() == before and events.count("create.run") == 1


def test_new_process_can_read_immutable_original_wire_without_adopting_log_pin(pipeline, case):
    _, frame, _, _, _, query, *_ = pipeline
    raw = begin(pipeline, case)
    assert "raw" in query(run.METHODS[1], raw)
    cap = frame.cri_capture
    case["termination_leaf"].unlink()
    # Reopen actual same S1 in a new process, with no log grant or replay RPC.
    import hashlib
    import subprocess
    import sys

    code = """import hashlib,json,sys
from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
v=json.load(sys.stdin);j=S1InstallJournal(**v['args'])
assert j.host_read()==v['snapshot']
assert hashlib.sha256(j.host_cri_wire(v['execution'],'CreateContainer','HostCRIIntent')).hexdigest()==v['sha']
j.close();print('OriginalWireReadOnlyNoRPC')
"""
    result = subprocess.run(
        [sys.executable, "-B", "-c", code],
        input=canonical(
            dict(
                args=cap.journal.read_view_args,
                snapshot=cap.journal.host_read(),
                execution=cap.execution,
                sha=hashlib.sha256(raw).hexdigest(),
            )
        ),
        capture_output=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr.decode()
    assert result.stdout.strip() == b"OriginalWireReadOnlyNoRPC"
