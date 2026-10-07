"""Local syscall fixtures only: no host mount/GPU/authority acceptance."""

import copy
import hashlib
import io
import json
import os
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from uuid import uuid4

import pytest
from gpu_platform_agent import runtime_link_mount as m

REAL_ALIVE = m.OriginalRuntimeLinkMount._alive
REAL_PRIVILEGES = m._privileges
REAL_NAMESPACE = m._host_namespace


@pytest.fixture
def local(tmp_path, monkeypatch):
    parent = tmp_path / "var/lib/gpu-platform"
    parent.mkdir(parents=True)
    for path in (tmp_path, tmp_path / "var", tmp_path / "var/lib", parent):
        path.chmod(0o700)
    real_pin = m.pin

    def test_pin(fd):
        value = real_pin(fd)
        value["owner"] = 0  # Explicit TEST ownership, never actual authority.
        return value

    monkeypatch.setattr(m, "pin", test_pin)
    fd = os.open(parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        parent_pin = test_pin(fd)
    finally:
        os.close(fd)
    init = dict(start_ticks=1, executable_sha256="a" * 64, user_namespace=11, mount_namespace=12)
    value = dict(
        profile=m.PROFILE,
        scope=dict(
            cluster_uid=str(uuid4()),
            node_uid=str(uuid4()),
            boot_id=open("/proc/sys/kernel/random/boot_id").read().strip(),
        ),
        host_init=init,
        platform_parent_pin=parent_pin,
    )
    effects = dict(mounts=0, entered=0, restored=0)

    @contextmanager
    def root():
        fd = os.open(tmp_path, os.O_PATH | os.O_DIRECTORY)
        try:
            yield fd
        finally:
            os.close(fd)

    @contextmanager
    def namespace(expected):
        assert expected == 12
        effects["entered"] += 1
        try:
            yield
        finally:
            effects["restored"] += 1

    def mount(fd):
        assert test_pin(fd)["inode"] == os.stat(parent / m.LEAF).st_ino
        effects["mounts"] += 1

    monkeypatch.setattr(m, "_host_root", root)
    monkeypatch.setattr(m, "_privileges", lambda: None)
    monkeypatch.setattr(m, "_pid1", lambda: copy.deepcopy(init))
    monkeypatch.setattr(m.os, "pidfd_open", lambda pid, flags: os.open("/dev/null", os.O_RDONLY))
    monkeypatch.setattr(m.OriginalRuntimeLinkMount, "_alive", lambda self: None)
    monkeypatch.setattr(m, "_host_namespace", namespace)
    monkeypatch.setattr(m, "_mount", mount)
    monkeypatch.setattr(m, "_mount_record", lambda: 123)
    monkeypatch.setattr(m, "_filesystem", lambda fd: m.BPF_FS_MAGIC if effects["mounts"] else 0)
    return parent, value, effects


def test_PID1_tick0_is_exact_metadata_birth_not_missing_identity(local):
    _, value, effects = local
    value["host_init"]["start_ticks"] = 0  # TEST original PID1, not actual authority.
    receipt = m.OriginalRuntimeLinkMount(value).install()
    assert receipt["plan"]["host_init"]["start_ticks"] == 0
    assert m.OriginalRuntimeLinkMount(value).verify(receipt) == receipt
    assert effects == dict(mounts=1, entered=2, restored=2)
    assert receipt["allocation_authority_verified"] is receipt["physical_release_verified"] is False


def test_PID1_tick0_replacement_still_rejected_before_effect(local, monkeypatch):
    parent, value, effects = local
    value["host_init"]["start_ticks"] = 0
    controller = m.OriginalRuntimeLinkMount(value)
    monkeypatch.setattr(m, "_pid1", lambda: dict(value["host_init"], start_ticks=1))
    with pytest.raises(m.LinkMountError):
        controller.install()
    assert effects["mounts"] == 0 and not (parent / m.LEAF).exists()


@pytest.mark.parametrize(
    "field,bad",
    [("start_ticks", -1), ("start_ticks", 2**64), ("user_namespace", 0), ("mount_namespace", 0)],
)
def test_PID1_birth_bounds_and_positive_namespace_inodes(local, field, bad):
    _, value, effects = local
    value["host_init"][field] = bad
    with pytest.raises(m.LinkMountError):
        m.OriginalRuntimeLinkMount(value)
    assert effects["mounts"] == 0


def test_install_check_and_context_loss_are_metadata_only(local):
    parent, value, effects = local
    controller = m.OriginalRuntimeLinkMount(value)
    receipt = controller.install()
    assert receipt["host_mount_namespace"] is True
    assert all(
        receipt[k] is False
        for k in (
            "allocation_authority_verified",
            "physical_release_verified",
            "settlement_authorized",
        )
    )
    assert m.OriginalRuntimeLinkMount(value).verify(receipt) == receipt
    assert effects == dict(mounts=1, entered=2, restored=2)
    assert (parent / m.LEAF / m.PRIVATE).stat().st_mode == 0o40700
    assert not controller.init_fds
    with pytest.raises(m.LinkMountError):
        controller.install()
    with pytest.raises(m.LinkMountError):
        m.OriginalRuntimeLinkMount(value).install()
    assert effects["mounts"] == 1


@pytest.mark.parametrize(
    "mutation", ["profile", "extra", "uuid", "bool", "owner", "writable", "sha"]
)
def test_closed_plan_rejects_before_effect(local, mutation):
    _, value, effects = local
    if mutation == "profile":
        value["profile"] = "tenant"
    if mutation == "extra":
        value["authorize"] = True
    if mutation == "uuid":
        value["scope"]["node_uid"] = "../node"
    if mutation == "bool":
        value["host_init"]["start_ticks"] = True
    if mutation == "owner":
        value["platform_parent_pin"]["owner"] = 1000
    if mutation == "writable":
        value["platform_parent_pin"]["mode"] |= 0o020
    if mutation == "sha":
        value["host_init"]["executable_sha256"] = "A" * 64
    with pytest.raises((m.LinkMountError, ValueError)):
        m.OriginalRuntimeLinkMount(value)
    assert effects["mounts"] == 0


@pytest.mark.parametrize("kind", ["directory", "symlink", "partial"])
def test_existing_output_never_adopted_or_removed(local, kind):
    parent, value, effects = local
    leaf = parent / m.LEAF
    if kind == "symlink":
        leaf.symlink_to(parent)
    else:
        leaf.mkdir(mode=0o700)
        if kind == "partial":
            (leaf / "partial").write_bytes(b"unknown")
    with pytest.raises(m.LinkMountError):
        m.OriginalRuntimeLinkMount(value).install()
    assert leaf.exists() and effects["mounts"] == 0
    if kind == "partial":
        assert (leaf / "partial").read_bytes() == b"unknown"


def test_32_competitors_only_one_exclusive_effect(local):
    parent, value, effects = local

    def compete(_):
        try:
            return m.OriginalRuntimeLinkMount(value).install()
        except m.LinkMountError:
            return None

    with ThreadPoolExecutor(max_workers=8) as pool:
        outputs = list(pool.map(compete, range(32)))
    assert len([v for v in outputs if v is not None]) == effects["mounts"] == 1
    assert (parent / m.LEAF / m.PRIVATE).exists()


@pytest.mark.parametrize("phase", ["namespace", "mount", "readback", "private", "receipt"])
def test_partial_effect_is_retained_without_retry(local, monkeypatch, phase):
    parent, value, effects = local

    def fail(*args, **kwargs):
        raise OSError("TEST lost response")

    if phase == "namespace":
        monkeypatch.setattr(m, "_host_namespace", fail)
    if phase == "mount":

        def lost(fd):
            effects["mounts"] += 1
            fail()

        monkeypatch.setattr(m, "_mount", lost)
    if phase == "readback":
        monkeypatch.setattr(m, "_filesystem", fail)
    if phase == "private":
        real_mkdir = os.mkdir

        def mkdir(name, *args, **kwargs):
            if name == m.PRIVATE:
                fail()
            return real_mkdir(name, *args, **kwargs)

        monkeypatch.setattr(m.os, "mkdir", mkdir)
    if phase == "receipt":
        monkeypatch.setattr(m.OriginalRuntimeLinkMount, "verify", fail)
    controller = m.OriginalRuntimeLinkMount(value)
    with pytest.raises(m.LinkMountError):
        controller.install()
    mounted = effects["mounts"]
    assert (parent / m.LEAF).exists() is (phase != "namespace")
    assert not controller.init_fds
    with pytest.raises(m.LinkMountError):
        controller.install()
    with pytest.raises(m.LinkMountError):
        m.OriginalRuntimeLinkMount(value).install()
    assert effects["mounts"] == mounted and effects["restored"] == effects["entered"]


@pytest.mark.parametrize("kind", ["birth", "boot", "actor", "plan", "parent"])
def test_current_drift_before_mutation(local, monkeypatch, kind):
    parent, value, effects = local
    controller = m.OriginalRuntimeLinkMount(value)
    if kind == "birth":
        monkeypatch.setattr(m, "_pid1", lambda: dict(value["host_init"], start_ticks=2))
    if kind == "boot":
        controller.plan["scope"]["boot_id"] = str(uuid4())
        controller.plan_sha256 = m.digest(controller.plan)
    if kind == "actor":
        controller.pid += 1
    if kind == "plan":
        controller.plan["host_init"]["start_ticks"] += 1
    if kind == "parent":
        parent.rename(parent.with_name("old"))
        parent.mkdir()
    with pytest.raises(m.LinkMountError):
        controller.install()
    assert effects["mounts"] == 0 and not (parent / m.LEAF).exists()


@pytest.mark.parametrize("kind", ["private", "root", "mount", "flag", "mode", "symlink"])
def test_verify_rechecks_original_paths_after_slow_io(local, monkeypatch, kind):
    parent, value, effects = local
    controller = m.OriginalRuntimeLinkMount(value)
    receipt = controller.install()
    original = controller._parent_current

    def slow(fd):
        original(fd)
        if kind == "private":
            child = parent / m.LEAF / m.PRIVATE
            child.rename(child.with_name("old"))
            child.mkdir(mode=0o700)
        if kind == "root":
            root = parent / m.LEAF
            root.rename(root.with_name("old"))
            root.mkdir(mode=0o700)
        if kind == "mount":
            monkeypatch.setattr(m, "_mount_record", lambda: 456)
        if kind == "mode":
            (parent / m.LEAF / m.PRIVATE).chmod(0o755)
        if kind == "symlink":
            child = parent / m.LEAF / m.PRIVATE
            child.rename(child.with_name("old"))
            child.symlink_to(child.with_name("old"))

    monkeypatch.setattr(controller, "_parent_current", slow)
    if kind == "flag":
        receipt["physical_release_verified"] = True
    with pytest.raises(m.LinkMountError):
        controller.verify(receipt)
    assert effects["mounts"] == 1


def test_cli_independent_hash_and_duplicate_fields(local, monkeypatch, capsys):
    _, value, effects = local
    raw = m.canonical(value)
    monkeypatch.setattr(m.sys, "stdin", io.TextIOWrapper(io.BytesIO(raw)))
    assert m.main(["install", "--input-sha256", "0" * 64]) == 1
    assert effects["mounts"] == 0
    assert capsys.readouterr().err.strip() == "RuntimeLinkMountRejected"
    duplicate = b'{"profile":"secret","profile":"secret"}'
    monkeypatch.setattr(m.sys, "stdin", io.TextIOWrapper(io.BytesIO(duplicate)))
    assert m.main(["install", "--input-sha256", hashlib.sha256(duplicate).hexdigest()]) == 1
    assert "secret" not in capsys.readouterr().err
    monkeypatch.setattr(m.sys, "stdin", io.TextIOWrapper(io.BytesIO(raw)))
    assert m.main(["install", "--input-sha256", hashlib.sha256(raw).hexdigest()]) == 0
    receipt = json.loads(capsys.readouterr().out)
    assert receipt["allocation_authority_verified"] is False


def test_real_pidfd_liveness_rejects_exited_init(local, monkeypatch):
    _, value, _ = local
    controller = m.OriginalRuntimeLinkMount(value)
    # Restore real guard without opening or signalling PID1 in this TEST.
    read, write = os.pipe()
    controller.init_fds.add(read)
    try:
        REAL_ALIVE(controller)
        os.write(write, b"TEST")
        with pytest.raises(m.LinkMountError):
            REAL_ALIVE(controller)
    finally:
        os.close(read)
        os.close(write)


@pytest.mark.parametrize("missing", [18, 19, 21, None])
def test_original_capability_requirement_includes_chroot(local, monkeypatch, missing):
    from types import SimpleNamespace

    real_stat = os.stat

    def namespace_stat(path, *args, **kwargs):
        if path in {"/proc/thread-self/ns/user", "/proc/1/ns/user"}:
            return SimpleNamespace(st_ino=11)  # TEST, no root PID1 access.
        return real_stat(path, *args, **kwargs)

    monkeypatch.setattr(m.os, "stat", namespace_stat)
    for name in ("getuid", "geteuid", "getgid", "getegid"):
        monkeypatch.setattr(m.os, name, lambda: 0)
    caps = m.CAP_REQUIRED if missing is None else m.CAP_REQUIRED & ~(1 << missing)
    import builtins

    original = builtins.open

    def status(path, *args, **kwargs):
        if path == "/proc/thread-self/status":
            return io.StringIO(f"CapEff:\t{caps:016x}\n")
        return original(path, *args, **kwargs)

    monkeypatch.setattr(builtins, "open", status)
    if missing is None:
        REAL_PRIVILEGES()
    else:
        with pytest.raises(m.LinkMountError):
            REAL_PRIVILEGES()


@pytest.mark.parametrize("failure", ["none", "body", "entry", "wrong"])
def test_original_namespace_restore_and_no_effect_probe(monkeypatch, failure):
    from types import SimpleNamespace

    state = dict(inode=22, calls=[], closed=[])
    monkeypatch.setattr(m.os, "open", lambda path, flags: 101 if path == "/proc/1/ns/mnt" else 202)
    monkeypatch.setattr(m.os, "fstat", lambda fd: SimpleNamespace(st_ino={101: 11, 202: 22}[fd]))
    monkeypatch.setattr(m.os, "stat", lambda path: SimpleNamespace(st_ino=state["inode"]))
    monkeypatch.setattr(m.os, "close", lambda fd: state["closed"].append(fd))

    def setns(fd, flags):
        assert flags == 0
        state["calls"].append(fd)
        if failure == "entry" and fd == 101:
            raise PermissionError("TEST namespace denied")
        state["inode"] = {101: 11, 202: 22}[fd]

    monkeypatch.setattr(m.os, "setns", setns)

    def probe():
        with REAL_NAMESPACE(33 if failure == "wrong" else 11):
            assert state["inode"] == 11
            if failure == "body":
                raise RuntimeError("TEST lost receipt")

    if failure == "none":
        probe()
    else:
        with pytest.raises((m.LinkMountError, PermissionError, RuntimeError)):
            probe()
    assert state["inode"] == 22
    assert state["closed"] == [202, 101]
    assert state["calls"] == (
        [] if failure == "wrong" else [101] if failure == "entry" else [101, 202]
    )


def test_native_mount_uses_original_fd_and_safe_flags(monkeypatch):
    from types import SimpleNamespace

    calls = []

    def mount(*args):
        calls.append([v.value for v in args])
        return 0

    monkeypatch.setattr(m.ctypes, "CDLL", lambda *args, **kwargs: SimpleNamespace(mount=mount))
    m._mount(123)
    assert calls == [[b"bpf", b"/proc/self/fd/123", b"bpf", 14, b"mode=0700"]]
    for value in (True, -1, "/sys/fs/bpf"):
        with pytest.raises(m.LinkMountError):
            m._mount(value)
    assert len(calls) == 1


@pytest.mark.parametrize("kind", ["valid", "duplicate", "wrong_fs", "unsafe_flags", "wrong_root"])
def test_mountinfo_exact_host_destination(monkeypatch, kind):
    import builtins

    line = f"123 4 0:42 / {m.POINT} rw,nosuid,nodev,noexec - bpf bpf rw\n"
    if kind == "duplicate":
        line += line
    if kind == "wrong_fs":
        line = line.replace("- bpf", "- tmpfs")
    if kind == "unsafe_flags":
        line = line.replace(",noexec", "")
    if kind == "wrong_root":
        line = line.replace("0:42 / ", "0:42 /sub ")
    monkeypatch.setattr(builtins, "open", lambda *args, **kwargs: io.StringIO(line))
    if kind == "valid":
        assert m._mount_record() == 123
    else:
        with pytest.raises(m.LinkMountError):
            m._mount_record()
