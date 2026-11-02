"""Real local ELF/exec/pidfd/caps/FDs; config and service/member are TEST.

No actual node/pilot/daemon readiness, native/OS/GPU/settlement acceptance.
"""

import fcntl
import hashlib
import json
import os
import signal
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, contextmanager
from dataclasses import asdict, replace
from pathlib import Path

import pytest
from gpu_platform_agent import runtime_daemon_process as module
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_agent.scoped_runc import DirectoryPin, NativeTransportError, file_bytes
from gpu_platform_evidence import digest


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture(scope="module")
def elf(tmp_path_factory):
    directory = tmp_path_factory.mktemp("original-daemon-ELF")
    output = directory / "daemon"
    subprocess.run(
        [
            "cc",
            "-Wall",
            "-Wextra",
            "-Werror",
            "-O2",
            "-o",
            str(output),
            str(Path(__file__).parent / "fixtures/original_daemon_process.c"),
        ],
        capture_output=True,
        check=True,
        timeout=30,
    )
    output.chmod(0o755)
    return output


@pytest.fixture
def installed(tmp_path, elf):
    prefix = tmp_path / "prefix"
    prefix.mkdir(mode=0o700)
    for name in ("root", "state", "tmp", "bin"):
        (prefix / name).mkdir(mode=0o700)
    binary = prefix / "bin/containerd"
    binary.write_bytes(elf.read_bytes())
    binary.chmod(0o755)
    config = prefix / "runtime.toml"
    config.write_text(
        f'version = 3\nroot = "{prefix}/root"\nstate = "{prefix}/state"\n'
        f'[grpc]\naddress = "{prefix}/state/containerd.sock"\n'
    )
    config.chmod(0o600)
    with KernelProcessHandle(ShimIdentity.inspect_kernel(os.getpid())) as creator:
        values = dict(
            creator=creator,
            binary=str(binary),
            binary_sha256=sha(binary),
            config=str(config),
            config_sha256=sha(config),
            prefix=str(prefix),
            prefix_pin=DirectoryPin.capture(str(prefix)),
            timeout=10,
        )
        yield values
        assert creator.fd is not None


@contextmanager
def process(values):
    daemon = module.OriginalDaemonProcess(**values)
    try:
        yield daemon
    finally:
        if daemon.child is not None:
            # Own original TEST object ONLY; do not touch unrelated processes.
            if daemon.raw_pidfd is not None:
                if daemon.child.poll() is None:
                    signal.pidfd_send_signal(daemon.raw_pidfd, signal.SIGKILL)
                daemon.child.wait(timeout=10)
            else:
                daemon.child.wait(timeout=10)
        daemon.close()


def ready(daemon):
    log = Path(daemon.prefix) / daemon.log_leaf
    expires = time.monotonic() + 5
    while not log.read_bytes():
        assert daemon.child.poll() is None and time.monotonic() < expires
        time.sleep(0.01)
    return json.loads(log.read_bytes())


def test_original_child_zero_caps_no_ambient_and_same_borrowed_handles(installed, monkeypatch):
    monkeypatch.setenv("TEST_SENSITIVE_AMBIENT_VALUE", "TEST value never passed to child")
    with process(installed) as daemon:
        held = daemon.start()
        proof = ready(daemon)
        assert proof == {"test_ready": True, "original_creator": os.getpid(), "ambient_present": 0}
        assert held is daemon.daemon_handle and held.inspect().parent_pid == os.getpid()
        assert held.inspect().executable_sha256 == installed["binary_sha256"]
        daemon.current()
        assert daemon.stop() == 0
        assert installed["creator"].inspect().pid == os.getpid()
        assert (Path(daemon.prefix) / daemon.log_leaf).stat().st_mode & 0o777 == 0o600
        with pytest.raises(module.DaemonProcessError):
            daemon.start()
        with pytest.raises(module.DaemonProcessError):
            daemon.current()
        daemon.close()
        daemon.close()


def test_32_start_contenders_one_child_and_no_original_poison(installed):
    with process(installed) as daemon:

        def start(_):
            try:
                return daemon.start()
            except module.DaemonProcessError:
                return None

        with ThreadPoolExecutor(32) as workers:
            results = list(workers.map(start, range(32)))
        assert daemon.daemon_handle is not None
        assert sum(result is daemon.daemon_handle for result in results) == 1
        ready(daemon)
        daemon.current()
        assert daemon.stop() == 0


def test_repeated_close_and_worker_reference_do_not_respawn(installed):
    with process(installed) as daemon:
        held = daemon.start()
        ready(daemon)
        with pytest.raises(module.DaemonProcessError):
            daemon.close()  # A live child is retained, never silently killed/detached.
        daemon.current()
        assert daemon.daemon_handle is held
        daemon.stop()
        with pytest.raises(module.DaemonProcessError):
            daemon.start()
        with process(installed) as restarted:
            with pytest.raises(module.DaemonProcessError):
                restarted.start()
            assert restarted.child is None and restarted.attempted


@pytest.mark.parametrize(
    "bad",
    [
        "binary-sha",
        "config-sha",
        "binary-path",
        "config-path",
        "creator",
        "pin",
        "timeout-bool",
        "timeout-zero",
        "timeout-inf",
        "timeout-nan",
        "foreign-root",
        "imports",
        "tcp",
        "debug",
        "metrics",
        "bool-version",
    ],
)
def test_bad_installation_inputs_before_log_or_spawn(installed, bad):
    values = dict(installed)
    if bad in {"binary-sha", "config-sha"}:
        values[bad.replace("-sha", "_sha256")] = "0" * 64
    elif bad in {"binary-path", "config-path"}:
        values[bad.split("-")[0]] += "/../foreign"
    elif bad == "creator":
        values["creator"] = object()
    elif bad == "pin":
        values["prefix_pin"] = object()
    elif bad.startswith("timeout-"):
        values["timeout"] = {"bool": True, "zero": 0, "inf": float("inf"), "nan": float("nan")}[
            bad[8:]
        ]
    else:
        config = Path(values["config"])
        text = config.read_text()
        if bad == "foreign-root":
            text = text.replace(values["prefix"] + "/root", "/var/lib/containerd")
        elif bad == "bool-version":
            text = text.replace("version = 3", "version = true")
        elif bad == "imports":
            text = 'imports = ["/etc/containerd/config.toml"]\n' + text
        elif bad == "tcp":
            text += 'tcp_address = "127.0.0.1:9999"\n'
        else:
            text += f'[{bad}]\naddress = "/tmp/foreign.sock"\n'
        config.write_text(text)
        values["config_sha256"] = sha(config)
    with pytest.raises(module.DaemonProcessError, match="^RuntimeOriginalDaemonProcessRejected$"):
        with process(values) as daemon:
            daemon.start()
    assert not list(Path(values["prefix"]).glob("original-daemon*.private.log"))


@pytest.mark.parametrize("bad", ["binary", "config", "policy", "creator-closed"])
def test_drift_before_start_no_effect(installed, bad):
    with process(installed) as daemon:
        if bad in {"binary", "config"}:
            Path(installed[bad]).write_bytes(b"TEST changed approved input")
        elif bad == "policy":
            daemon.timeout = 11
        else:
            installed["creator"].close()
        with pytest.raises(module.DaemonProcessError):
            daemon.start()
        assert daemon.child is None
    if bad == "creator-closed":
        # Restore only the TEST fixture owner's handle, never production restore.
        installed["creator"].__init__(ShimIdentity.inspect_kernel(os.getpid()))


def test_explicit_stop_after_fresh_input_rejection_uses_owned_child_only(installed):
    with process(installed) as daemon:
        daemon.start()
        ready(daemon)
        daemon.timeout = 11  # New admission/current rejects policy drift.
        with pytest.raises(module.DaemonProcessError):
            daemon.current()
        assert daemon.stop() == 0  # Cleanup is not re-gated on fresh admission.
        assert installed["creator"].inspect().pid == os.getpid()


def test_existing_log_retained_no_spawn_and_no_retry(installed):
    with process(installed) as daemon:
        log = Path(installed["prefix"]) / daemon.log_leaf
        log.write_bytes(b"TEST prior immutable diagnostic")
        for _ in range(2):
            with pytest.raises(module.DaemonProcessError):
                daemon.start()
        assert daemon.child is None and daemon.attempted
    assert log.read_bytes() == b"TEST prior immutable diagnostic"


def test_early_exit_consumes_attempt_retains_log_and_no_retry(installed):
    config = Path(installed["config"])
    config.write_text("test_exit = true\n" + config.read_text())
    installed["config_sha256"] = sha(config)
    with process(installed) as daemon:
        try:
            daemon.start()
        except module.DaemonProcessError:
            pass  # Exit can race capture; not readiness.
        assert daemon.child.wait(timeout=10) == 16
        with pytest.raises(module.DaemonProcessError):
            daemon.current()
        with pytest.raises(module.DaemonProcessError):
            daemon.start()
        assert (Path(daemon.prefix) / daemon.log_leaf).exists()


def test_stop_timeout_keeps_original_and_no_sigkill_or_respawn(installed):
    config = Path(installed["config"])
    config.write_text("test_ignore_term = true\n" + config.read_text())
    installed["config_sha256"] = sha(config)
    with process(installed) as daemon:
        daemon.start()
        ready(daemon)
        try:
            with pytest.raises(module.DaemonProcessError):
                daemon.stop(timeout=0.05)
            daemon.current()
            with pytest.raises(module.DaemonProcessError):
                daemon.start()
        finally:
            # Dispose ONLY own uncooperative TEST ELF by original pidfd.
            signal.pidfd_send_signal(daemon.raw_pidfd, signal.SIGKILL)
            daemon.child.wait(timeout=10)


def test_sealed_config_write_rejected_and_bytes_unchanged():
    with module._sealed_config(b"TEST approved config") as fd:
        with pytest.raises(OSError):
            os.write(fd, b"TEST overwrite")
        os.lseek(fd, 0, os.SEEK_SET)
        assert os.read(fd, 4096) == b"TEST approved config"


@pytest.mark.parametrize("seals", [0, 1, 2, 4, 8, 7, 14, 15])
def test_kernel_executable_accepts_only_complete_sealed_memfd(seals):
    fd = os.memfd_create("TEST-executable", os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
    try:
        os.write(fd, b"\x7fELFTEST no execution authority")
        os.fchmod(fd, 0o500)
        fcntl.fcntl(fd, fcntl.F_ADD_SEALS, seals)
        os.lseek(fd, 0, os.SEEK_SET)
        if seals == 15:
            assert file_bytes(fd, 1024, executable=True, sealed_executable=True).startswith(
                b"\x7fELF"
            )
        else:
            with pytest.raises(NativeTransportError):
                file_bytes(fd, 1024, executable=True, sealed_executable=True)
        os.lseek(fd, 0, os.SEEK_SET)
        with pytest.raises(NativeTransportError):
            file_bytes(fd, 1024, executable=True)  # Default inputs remain nlink1.
    finally:
        os.close(fd)


def test_deleted_regular_file_not_adopted_as_sealed_executable(tmp_path, elf):
    path = tmp_path / "deleted-TEST-ELF"
    path.write_bytes(elf.read_bytes())
    path.chmod(0o500)
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC)
    try:
        path.unlink()  # Own disposable TEST file only.
        with pytest.raises((NativeTransportError, OSError)):
            file_bytes(fd, 1048576, executable=True, sealed_executable=True)
    finally:
        os.close(fd)


@pytest.mark.parametrize("failure", ["spawn", "pidfd"])
def test_spawn_or_original_fd_failure_consumed_without_Go_exec_or_replay(
    installed, monkeypatch, failure
):
    def denied(*_args, **_kwargs):
        raise OSError("TEST private rejection detail")

    with process(installed) as daemon:
        if failure == "spawn":
            monkeypatch.setattr(module.subprocess, "Popen", denied)
        else:
            monkeypatch.setattr(module.os, "pidfd_open", denied)
        with pytest.raises(module.DaemonProcessError) as caught:
            daemon.start()
        assert "TEST private" not in str(caught.value) and daemon.attempted
        if daemon.child is not None:
            assert daemon.child.wait(timeout=5) != 0
            assert daemon.raw_pidfd is None and daemon.daemon_handle is None
            assert b"test_ready" not in (Path(daemon.prefix) / daemon.log_leaf).read_bytes()
        with pytest.raises(module.DaemonProcessError):
            daemon.start()


def test_close_borrowed_creator_after_start_does_not_block_owned_stop(installed):
    with process(installed) as daemon:
        daemon.start()
        ready(daemon)
        installed["creator"].close()
        with pytest.raises(module.DaemonProcessError):
            daemon.current()
        assert daemon.stop() == 0
    installed["creator"].__init__(ShimIdentity.inspect_kernel(os.getpid()))


def test_foreign_calling_thread_view_rejected_before_log_or_spawn(installed, monkeypatch):
    with process(installed) as daemon:
        # Negative TEST only: no namespace entry/positive provider or host effect.
        monkeypatch.setattr(module, "thread_namespaces", lambda: ((0, 0),) * 3)
        with pytest.raises(module.DaemonProcessError):
            daemon.start()
        assert daemon.child is None and not daemon.attempted
        assert not list(Path(daemon.prefix).glob("original-daemon*.private.log"))


def test_diagnostic_leaf_is_derived_from_complete_original_identity(installed):
    original = installed["creator"].inspect()
    expected = "original-daemon-" + digest(asdict(original)) + ".private.log"
    assert module.diagnostic_leaf(original) == expected
    alternatives = [
        replace(original, pid=original.pid + 1),
        replace(original, start_ticks=original.start_ticks + 1),
        replace(original, boot_id="12345678-1234-4234-8234-123456789abc"),
        replace(original, cgroup=original.cgroup + "/TEST-other"),
        replace(original, parent_pid=original.parent_pid + 1),
        replace(original, executable_sha256="a" * 64),
        replace(original, namespaces=((4, 100), (4, 101), (4, 102))),
    ]
    assert len({module.diagnostic_leaf(v) for v in [original, *alternatives]}) == 8


@pytest.mark.parametrize("foreign", [None, {}, 1, True, "TEST arbitrary filename"])
def test_diagnostic_leaf_refuses_untyped_identity(foreign):
    with pytest.raises(module.DaemonProcessError):
        module.diagnostic_leaf(foreign)


def test_legacy_log_is_retained_but_is_not_new_owner_or_log_collision(installed):
    legacy = Path(installed["prefix"]) / "original-daemon.private.log"
    legacy.write_bytes(b"TEST immutable legacy diagnostics, not ownership")
    original = legacy.stat()
    with process(installed) as daemon:
        daemon.start()
        ready(daemon)
        daemon.current()
        assert daemon.stop() == 0
        assert daemon.log_leaf != legacy.name
    assert legacy.read_bytes() == b"TEST immutable legacy diagnostics, not ownership"
    assert (legacy.stat().st_dev, legacy.stat().st_ino) == (original.st_dev, original.st_ino)


@pytest.mark.parametrize("kind", ["file", "directory", "symlink"])
def test_same_original_log_collision_never_overwrites_spawns_or_retries(installed, kind):
    with process(installed) as daemon:
        log = Path(daemon.prefix) / daemon.log_leaf
        target = Path(daemon.prefix) / "TEST-original-diagnostic-target"
        target.write_bytes(b"TEST preserve destination")
        if kind == "file":
            log.write_bytes(b"TEST previous original diagnostics")
        elif kind == "directory":
            log.mkdir(mode=0o700)
        else:
            log.symlink_to(target)
        pin = log.lstat()
        for _ in range(2):
            with pytest.raises(module.DaemonProcessError):
                daemon.start()
        assert daemon.child is daemon.raw_pidfd is None and daemon.attempted
        assert (log.lstat().st_dev, log.lstat().st_ino) == (pin.st_dev, pin.st_ino)
        assert target.read_bytes() == b"TEST preserve destination"


def test_diagnostic_policy_drift_denies_current_but_owned_stop_still_works(installed):
    with process(installed) as daemon:
        daemon.start()
        ready(daemon)
        original = Path(daemon.prefix) / daemon.log_leaf
        daemon.log_leaf = "TEST-not-an-accepted-destination"
        with pytest.raises(module.DaemonProcessError):
            daemon.current()
        assert daemon.stop() == 0
        assert original.is_file()
        assert not (Path(daemon.prefix) / daemon.log_leaf).exists()


def test_32_separate_objects_same_original_can_create_only_one_log_and_child(installed):
    with ExitStack() as stack:
        daemons = [stack.enter_context(process(installed)) for _ in range(32)]

        def launch(daemon):
            try:
                return daemon, daemon.start()
            except module.DaemonProcessError:
                return None

        with ThreadPoolExecutor(32) as pool:
            accepted = [v for v in pool.map(launch, daemons) if v is not None]
        assert len(accepted) == 1
        daemon, child = accepted[0]
        assert child is daemon.daemon_handle
        ready(daemon)
        assert daemon.stop() == 0
        assert len(list(Path(daemon.prefix).glob("original-daemon-*.private.log"))) == 1
        assert all(d.child is None for d in daemons if d is not daemon)


NEXT_CALLER = r"""
import json,os,sys,time
from pathlib import Path
sys.path[:0]=json.loads(sys.argv[1])
from gpu_platform_agent.runtime_daemon_process import OriginalDaemonProcess,DaemonProcessError
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle,ShimIdentity
from gpu_platform_agent.scoped_runc import DirectoryPin
values=json.loads(sys.argv[2]);blocked=sys.argv[3]=='blocked'
values['prefix_pin']=DirectoryPin(**values['prefix_pin'])
with KernelProcessHandle(ShimIdentity.inspect_kernel(os.getpid())) as creator:
 daemon=OriginalDaemonProcess(creator=creator,**values)
 try:
  if blocked:
   try: daemon.start();raise AssertionError('TEST concurrent store accepted')
   except DaemonProcessError: pass
   assert daemon.attempted and daemon.child is None
   assert not Path(daemon.prefix,daemon.log_leaf).exists()
   print(json.dumps(dict(blocked=True,log_leaf=daemon.log_leaf)))
  else:
   child=daemon.start();log=Path(daemon.prefix,daemon.log_leaf);until=time.monotonic()+5
   while not log.read_bytes():
    assert daemon.child.poll() is None and time.monotonic()<until
    time.sleep(.01)
   assert json.loads(log.read_bytes())['test_ready']
   daemon.current();assert daemon.stop()==0
   print(json.dumps(dict(log_leaf=daemon.log_leaf,creator=creator.inspect().__dict__,exit=0)))
 finally:
  if daemon.child is not None and daemon.child.poll() is None: daemon.stop()
  daemon.close()
"""


def next_caller(installed, *, blocked=False):
    values = {k: v for k, v in installed.items() if k != "creator"}
    values["prefix_pin"] = asdict(values["prefix_pin"])
    result = subprocess.run(
        [
            sys.executable,
            "-I",
            "-B",
            "-c",
            NEXT_CALLER,
            json.dumps(sys.path),
            json.dumps(values),
            "blocked" if blocked else "start-stop",
        ],
        capture_output=True,
        timeout=30,
        env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"},
    )
    assert result.returncode == 0, result.stderr.decode()
    assert not result.stderr
    return json.loads(result.stdout)


def test_next_explicit_creator_uses_same_install_without_erasing_previous_log(installed):
    first = next_caller(installed)
    log = Path(installed["prefix"]) / first["log_leaf"]
    saved, pin = log.read_bytes(), log.stat()
    second = next_caller(installed)
    assert first["exit"] == second["exit"] == 0
    assert first["creator"]["pid"] != second["creator"]["pid"]
    assert first["log_leaf"] != second["log_leaf"]
    assert log.read_bytes() == saved
    assert (log.stat().st_dev, log.stat().st_ino) == (pin.st_dev, pin.st_ino)
    assert len(list(log.parent.glob("original-daemon-*.private.log"))) == 2
    assert all(p.stat().st_mode & 0o777 == 0o600 for p in log.parent.glob("*.private.log"))


def test_new_creator_cannot_bypass_original_live_store_with_new_log_name(installed):
    with process(installed) as daemon:
        held = daemon.start()
        ready(daemon)
        rejected = next_caller(installed, blocked=True)
        assert rejected["blocked"] and rejected["log_leaf"] != daemon.log_leaf
        assert not (Path(daemon.prefix) / rejected["log_leaf"]).exists()
        daemon.current()
        assert held is daemon.daemon_handle
        assert daemon.stop() == 0


def test_terminal_original_cannot_replay_with_a_new_process_wrapper(installed):
    with process(installed) as first:
        first.start()
        ready(first)
        assert first.stop() == 0
        first.close()
        retained = (Path(first.prefix) / first.log_leaf).read_bytes()
        with process(installed) as another:
            assert another.log_leaf == first.log_leaf
            with pytest.raises(module.DaemonProcessError):
                another.start()
            assert another.child is None and another.attempted
        assert (Path(first.prefix) / first.log_leaf).read_bytes() == retained
