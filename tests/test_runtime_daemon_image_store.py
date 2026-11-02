"""Real own ELF/pidfd/flock; TEST daemon is not native/GPU/cache authority."""

import fcntl
import hashlib
import inspect
import json
import os
import subprocess
import sysconfig
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from functools import wraps
from pathlib import Path
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_daemon_process as module
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.runtime_gpu_host_daemon import recorded, request
from gpu_platform_agent.scoped_runc import DirectoryPin
from test_runtime_daemon_process import elf as elf
from test_runtime_daemon_process import installed as installed
from test_runtime_daemon_process import process, ready

_REAL_INVENTORY = module.image_store_inventory


@pytest.fixture
def store(installed, tmp_path):
    root = tmp_path / "preserved-cache"
    root.mkdir(mode=0o700)
    marker = root / "TEST-existing-content"
    marker.write_bytes(b"TEST immutable artifact, not a cache approval")
    marker.chmod(0o600)
    before = marker.stat()
    value = dict(
        root=str(root), root_pin=vars(DirectoryPin.capture(str(root))), helper_sha256="f" * 64
    )
    yield value
    candidates = [p for p in (marker, root.with_name("original") / marker.name) if p.exists()]
    assert len(candidates) == 1
    assert candidates[0].read_bytes() == b"TEST immutable artifact, not a cache approval"
    assert candidates[0].stat().st_ino == before.st_ino


def test_only_root_is_derived_existing_installed_config_unchanged(installed, store):
    path = Path(installed["config"])
    raw = path.read_bytes()
    changed = module.image_store_config(raw, installed["prefix"], store["root"])
    assert changed != raw and path.read_bytes() == raw
    import tomllib

    assert tomllib.loads(changed.decode()) == tomllib.loads(raw.decode()) | {"root": store["root"]}
    with process(installed | dict(image_store=store)) as daemon:
        assert daemon._inputs() == changed
        declared = recorded(daemon)
        assert declared["image_store"] == store and request(declared) == declared
        declared["image_store"]["root"] = "/foreign"
        assert daemon.image_store == store  # A metadata copy is not writable policy.


def test_legacy_request_and_config_have_no_new_field(installed):
    with process(installed) as daemon:
        assert "image_store" not in recorded(daemon)
        assert daemon._inputs() == Path(installed["config"]).read_bytes()


@pytest.mark.parametrize(
    "fault", ["extra", "relative", "traversal", "bool", "owner", "mode", "missing", "null"]
)
def test_closed_store_declaration_rejects_non_location_or_bad_pin(store, fault):
    value = deepcopy(store)
    if fault == "extra":
        value["native_authority"] = True
    elif fault == "relative":
        value["root"] = "relative/root"
    elif fault == "traversal":
        value["root"] += "/../foreign"
    elif fault == "bool":
        value["root_pin"]["inode"] = True
    elif fault == "owner":
        value["root_pin"]["owner"] = 42
    elif fault == "mode":
        value["root_pin"]["mode"] = 0o40777
    elif fault == "missing":
        del value["root_pin"]
    else:
        value = None
    with pytest.raises((ValueError, TypeError, KeyError)):
        module.image_store_request(value)


@pytest.mark.parametrize("fault", ["mode", "inode", "declaration", "policy", "pin-policy"])
def test_original_store_cannot_drift_or_rebase_before_spawn(installed, store, fault, monkeypatch):
    with process(installed | dict(image_store=store)) as daemon:
        root = Path(store["root"])
        if fault == "mode":
            root.chmod(0o755)
        elif fault == "inode":
            root.rename(root.with_name("original"))
            root.mkdir(mode=0o700)
            # The old fixture artifact is preserved, not deleted/adopted.
        elif fault == "declaration":
            daemon.image_store["root"] = "/foreign"
        elif fault == "policy":
            daemon.image_store_policy = "foreign"
        else:
            daemon.store_fd_pin = (999, 1, 1)
        monkeypatch.setattr(
            module.subprocess, "Popen", lambda *a, **k: pytest.fail("must reject before spawn")
        )
        with pytest.raises(module.DaemonProcessError):
            daemon.start()
        assert daemon.child is None


def test_real_original_child_holds_explicit_store_without_new_permission(installed, store):
    with process(installed | dict(image_store=store)) as daemon:
        held = daemon.start()
        assert ready(daemon)["test_ready"] and held is daemon.daemon_handle
        assert daemon.store_fd is not None
        parent = os.fstat(daemon.store_fd)
        child = os.stat(f"/proc/{held.inspect().pid}/fd/{daemon.store_fd}")
        assert (parent.st_dev, parent.st_ino) == (child.st_dev, child.st_ino)
        with module.opened(store["root"], directory=True) as fd:
            with pytest.raises(BlockingIOError):
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        daemon.current()
        assert daemon.stop() == 0
        # Own parent still retains its lock until explicit known-terminal close.
        daemon.close()
        with module.opened(store["root"], directory=True) as fd:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)


def test_store_busy_rejects_before_log_spawn_and_leaks_no_FD(installed, store, monkeypatch):
    before = len(os.listdir("/proc/self/fd"))
    with module.opened(store["root"], directory=True) as fd:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with process(installed | dict(image_store=store)) as daemon:
            monkeypatch.setattr(
                module.subprocess, "Popen", lambda *a, **k: pytest.fail("locked store")
            )
            with pytest.raises(module.DaemonProcessError):
                daemon.start()
            assert daemon.child is None and daemon.store_fd is None
            assert daemon.attempted
            assert not list(Path(installed["prefix"]).glob("original-daemon*.private.log"))
    assert len(os.listdir("/proc/self/fd")) == before


@pytest.mark.parametrize("failure", ["dup", "set_inheritable"])
def test_store_FD_setup_failure_keeps_no_foreign_FD_or_retry(
    installed, store, monkeypatch, failure
):
    before = len(os.listdir("/proc/self/fd"))
    with process(installed | dict(image_store=store)) as daemon:

        def failed(*args):
            raise OSError("TEST own descriptor setup failure")

        monkeypatch.setattr(module.os, failure, failed)
        with pytest.raises(module.DaemonProcessError):
            daemon.start()
        assert daemon.child is None and daemon.store_fd is None and daemon.attempted
        with pytest.raises(module.DaemonProcessError):
            daemon.start()
    assert len(os.listdir("/proc/self/fd")) == before


def test_only_one_original_start_across_32_competitors(installed, store):
    with process(installed | dict(image_store=store)) as daemon:

        def start(_):
            try:
                return daemon.start()
            except module.DaemonProcessError:
                return None

        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(start, range(32)))
        assert sum(r is not None for r in results) == 1
        assert ready(daemon)["test_ready"]
        assert daemon.stop() == 0


def test_default_store_and_explicit_alias_share_the_same_exclusive_lock(installed, monkeypatch):
    with process(installed) as original:
        original.start()
        ready(original)
        root = installed["prefix"] + "/root"
        selection = dict(
            root=root, root_pin=vars(DirectoryPin.capture(root)), helper_sha256="f" * 64
        )
        monkeypatch.setattr(
            module, "image_store_inventory", lambda *a: pytest.fail("busy before inventory")
        )
        monkeypatch.setattr(
            module.subprocess, "Popen", lambda *a, **k: pytest.fail("no second daemon")
        )
        with process(installed | dict(image_store=selection)) as contender:
            with pytest.raises(module.DaemonProcessError):
                contender.start()
            assert contender.child is None
        assert original.stop() == 0


def test_revoked_store_does_not_block_original_stop_or_terminal_close(installed, store):
    with process(installed | dict(image_store=store)) as daemon:
        daemon.start()
        ready(daemon)
        Path(store["root"]).chmod(0o755)
        with pytest.raises(module.DaemonProcessError):
            daemon.current()
        assert daemon.stop() == 0
        daemon.close()


def test_lost_store_lock_descriptor_does_not_become_a_live_current_grant(installed, store):
    with process(installed | dict(image_store=store)) as daemon:
        daemon.start()
        ready(daemon)
        original = daemon.store_fd, daemon.store_fd_pin
        daemon.store_fd = daemon.store_fd_pin = None
        try:
            with pytest.raises(module.DaemonProcessError):
                daemon.current()
        finally:
            daemon.store_fd, daemon.store_fd_pin = original
        assert daemon.stop() == 0


def test_foreign_reused_store_FD_is_not_closed_by_cleanup(installed, store, tmp_path):
    with process(installed | dict(image_store=store)) as daemon:
        daemon.start()
        ready(daemon)
        assert daemon.stop() == 0
        original = daemon.store_fd
        saved = os.dup(original)
        foreign = tmp_path / "foreign"
        foreign.mkdir(mode=0o700)
        try:
            with module.opened(str(foreign), directory=True) as replacement:
                os.dup2(replacement, original)
                with pytest.raises(module.DaemonProcessError):
                    daemon.close()
                assert os.fstat(original).st_ino == foreign.stat().st_ino
        finally:
            os.dup2(saved, original)
            os.close(saved)
        daemon.close()


def test_unknown_inventory_never_spawns_adopts_or_retries(installed, store, monkeypatch):
    calls = []

    def denied(*args):
        calls.append(args)
        raise OSError("TEST incomplete/foreign inventory")

    monkeypatch.setattr(module, "image_store_inventory", denied)
    with process(installed | dict(image_store=store)) as daemon:
        with pytest.raises(module.DaemonProcessError):
            daemon.start()
        with pytest.raises(module.DaemonProcessError):
            daemon.start()
        assert len(calls) == 1 and daemon.attempted and daemon.child is None
        assert not list(Path(installed["prefix"]).glob("original-daemon*.private.log"))


@pytest.mark.parametrize(
    "fault",
    [
        None,
        "authority",
        "plan",
        "unknown",
        "bool",
        "count",
        "extra",
        "exit",
        "oversize",
        "duplicate",
        "legacy-profile",
        "view-bool",
        "view-negative",
        "view-overflow",
    ],
)
def test_inventory_wire_is_deny_only_and_bound_to_same_original_plan(
    installed, store, monkeypatch, fault
):
    helper = Path(installed["prefix"]) / "bin/containerd-shim-gpu-platform-v1"
    helper.write_bytes(Path(installed["binary"]).read_bytes())
    helper.chmod(0o755)
    value = store | dict(helper_sha256=hashlib.sha256(helper.read_bytes()).hexdigest())

    def result(*args, input, **kwargs):
        reply = dict(
            profile="gpu-platform-offline-image-store-inventory/v2",
            plan_sha256=hashlib.sha256(input).hexdigest(),
            cache_only=True,
            namespace="k8s.io",
            images=2,
            committed_snapshots=1,
            retained_readonly_views=2,
            native_authority=False,
        )
        if fault == "authority":
            reply["native_authority"] = True
        elif fault == "plan":
            reply["plan_sha256"] = "f" * 64
        elif fault == "unknown":
            reply["cache_only"] = False
        elif fault == "bool":
            reply["committed_snapshots"] = True
        elif fault == "count":
            reply["images"] = 3
        elif fault == "extra":
            reply["settlement_authorized"] = True
        elif fault == "legacy-profile":
            reply["profile"] = "gpu-platform-offline-image-store-inventory/v1"
        elif fault == "view-bool":
            reply["retained_readonly_views"] = True
        elif fault == "view-negative":
            reply["retained_readonly_views"] = -1
        elif fault == "view-overflow":
            reply["retained_readonly_views"] = 257
        raw = json.dumps(reply).encode()
        if fault == "oversize":
            raw += b" " * 4096
        elif fault == "duplicate":
            raw = b'{"cache_only":false,' + raw[1:]
        return SimpleNamespace(returncode=int(fault == "exit"), stdout=raw)

    monkeypatch.setattr(module.subprocess, "run", result)
    with module.opened(store["root"], directory=True) as fd:
        if fault is None:
            assert _REAL_INVENTORY(value, installed["prefix"], fd) is None
        else:
            with pytest.raises((ValueError, ProtocolError)):
                _REAL_INVENTORY(value, installed["prefix"], fd)


@pytest.mark.parametrize("fault", ["quoted-root", "missing-root", "subtable-root"])
def test_ambiguous_config_format_never_rewrites_another_value(installed, store, fault):
    raw = Path(installed["config"]).read_bytes()
    if fault == "quoted-root":
        raw = raw.replace(b"root = ", b'"root" = ', 1)
    elif fault == "missing-root":
        raw = raw.replace((f'root = "{installed["prefix"]}/root"\n').encode(), b"", 1)
    else:
        raw += (f'\n[TEST]\nroot = "{installed["prefix"]}/root"\n').encode()
    with pytest.raises((ValueError, KeyError)):
        module.image_store_config(raw, installed["prefix"], store["root"])


# Positive root-owned storage checks run in a disposable TEST user namespace,
# not by pretending that a uid1000 directory is root-owned or elevating host
# privileges. Each child constructs its OWN kernel creator; none is adopted.
_NAMESPACE_CASE = r"""
import hashlib,inspect,json,os,site,sys
from pathlib import Path
site.addsitedir(sys.argv[1]);sys.path.insert(0,sys.argv[2])
sys.path.insert(0,sys.argv[4]);sys.path.append(sys.argv[5])
import pytest,test_runtime_daemon_image_store as tests
assert Path(tests.module.__file__).is_relative_to(Path(sys.argv[4]))
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle,ShimIdentity
from gpu_platform_agent.scoped_runc import DirectoryPin
v=json.loads(sys.argv[3]);assert os.getuid()==os.getgid()==0
prefix=Path(v['prefix']);root=Path(v['root'])
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
with KernelProcessHandle(ShimIdentity.inspect_kernel(os.getpid())) as creator:
 values=dict(creator=creator,binary=str(prefix/'bin/containerd'),binary_sha256=sha(prefix/'bin/containerd'),config=str(prefix/'runtime.toml'),config_sha256=sha(prefix/'runtime.toml'),prefix=str(prefix),prefix_pin=DirectoryPin.capture(str(prefix)),timeout=10)
 store=dict(root=str(root),root_pin=vars(DirectoryPin.capture(str(root))),helper_sha256='f'*64)
 with pytest.MonkeyPatch.context() as patch:
  # Explicit TEST inventory seam: these C-ELF/kernel tests do not prove an
  # actual completed cache. Real official-store rejection is tested in Go.
  patch.setattr(tests.module,'image_store_inventory',lambda *a:None)
  args=dict(installed=values,store=store,tmp_path=prefix.parent,monkeypatch=patch,**v['parameters'])
  test=getattr(tests,v['test'])
  test(**{k:args[k] for k in inspect.signature(test).parameters})
assert creator.fd is None
print(json.dumps(dict(TEST_user_namespace=True,host_root_or_GPU_authority=False,passed=True)))
"""


def _root_namespace_test(function):
    @wraps(function)
    def run(*args, **kwargs):
        if os.getuid() == 0:
            with pytest.MonkeyPatch.context() as patch:
                # Same explicit TEST seam for an already-root TEST invoker.
                # The separate wire tests retain _REAL_INVENTORY.
                patch.setattr(module, "image_store_inventory", lambda *a: None)
                return function(*args, **kwargs)
        bound = inspect.signature(function).bind(*args, **kwargs).arguments
        if "store" in bound:
            root = Path(bound["store"]["root"])
            prefix = root.parent / "prefix"
        else:
            prefix = Path(bound["installed"]["prefix"])
            root = prefix.parent / "unused-TEST-store"
            root.mkdir(mode=0o700)
        request = dict(
            test=function.__name__,
            prefix=str(prefix),
            root=str(root),
            parameters={
                k: v
                for k, v in bound.items()
                if k not in {"installed", "store", "tmp_path", "monkeypatch"}
            },
        )
        # Keep the existing executable-owner gate too. System Python is
        # unmapped uid65534 in TEST userns; use an exact-byte own fixture copy.
        interpreter = prefix / "TEST-python"
        original = Path("/proc/self/exe").read_bytes()
        interpreter.write_bytes(original)
        interpreter.chmod(0o755)
        assert interpreter.read_bytes() == original
        result = subprocess.run(
            [
                "unshare",
                "--user",
                "--map-root-user",
                str(interpreter),
                "-I",
                "-S",
                "-B",
                "-c",
                _NAMESPACE_CASE,
                sysconfig.get_path("purelib"),
                str(Path(__file__).parent),
                json.dumps(request),
                str(Path(module.__file__).resolve().parents[1]),
                str(Path(pytest.__file__).resolve().parents[1]),
            ],
            capture_output=True,
            timeout=90,
        )
        assert result.returncode == 0, result.stderr.decode()[-4000:]
        assert json.loads(result.stdout)["passed"] is True

    return run


for _name, _function in tuple(globals().items()):
    if _name.startswith("test_") and inspect.isfunction(_function):
        globals()[_name] = _root_namespace_test(_function)


def test_explicit_store_is_bound_in_existing_immutable_bootstrap_history(tmp_path):
    from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
    from test_runtime_gpu_host_bootstrap import inputs, journal_args, plan

    value = inputs(tmp_path)
    selection = dict(
        root="/TEST/approved-image-cache",
        root_pin=dict(device=1, inode=2, owner=0, mode=0o40700),
        helper_sha256="f" * 64,
    )
    value["daemon"]["image_store"] = deepcopy(selection)
    args = journal_args(value)
    writer = S1InstallJournal(**args)
    p = plan(writer)
    assert writer.header["host_bootstrap"]["daemon"]["image_store"] == selection
    assert writer.begin_host_install(p.record(), "parent") == "IntentDurable"
    head = writer.host_status()["event_head"]
    writer.close()
    restored = S1InstallJournal(**args)
    assert restored.begin_host_install(p.record(), "parent") == "UnknownRequestOutcome"
    assert restored.host_status()["event_head"] == head
    assert restored.host_status()["unknown_request_outcome"] is True
    assert restored.host_status()["allocation_authority_verified"] is False
    assert restored.host_status()["settlement_authorized"] is False
    restored.close()
    value["daemon"]["image_store"]["root_pin"]["inode"] += 1
    with pytest.raises(ValueError):
        S1InstallJournal(**journal_args(value))


@pytest.mark.parametrize("fault", ["authority", "helper", "store-extra"])
def test_bad_store_declaration_cannot_reach_new_startup_effects(tmp_path, fault):
    from gpu_platform_agent import runtime_gpu_host_runtime as runtime
    from test_runtime_gpu_host_bootstrap import inputs

    value = inputs(tmp_path)
    selection = dict(
        root="/TEST/cache",
        root_pin=dict(device=1, inode=2, owner=0, mode=0o40700),
        helper_sha256="f" * 64,
    )
    if fault == "authority":
        selection["native_authority"] = True
    elif fault == "helper":
        selection["helper_sha256"] = "invalid"
    else:
        selection["root_pin"]["accepted"] = True
    value["daemon"]["image_store"] = selection
    with pytest.raises(ValueError):
        runtime._startup_inputs(value)
