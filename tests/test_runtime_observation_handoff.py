"""Real local original child/FD/TLS checks; host/bootstrap/native/GPU are TEST.

No deployed observer, source enrollment, actual rootful daemon or physical grant.
"""

# ruff: noqa: F401,F811
import fcntl
import json
import os
import signal
import socket
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from copy import deepcopy
from pathlib import Path

import pytest
from gpu_platform_agent import runtime_gsp_origin as origin
from gpu_platform_agent import runtime_kubelet_command as command
from gpu_platform_agent import runtime_kubelet_fd_custody as publication
from gpu_platform_agent import runtime_kubelet_manager as manager_module
from gpu_platform_agent import runtime_observation_lifetime as lifetime
from gpu_platform_agent.runtime_rm_history_capture import CLIENT_STORAGE_PROFILE
from gpu_platform_evidence import canonical
from gpu_platform_evidence.runtime_target_driver import V6
from test_gsp_official_observer import descriptor as observer_descriptor
from test_runtime_control_transport import certificates
from test_runtime_kubelet_manager import (
    TEST_first_publication_child,
    bound,
    bridge_binary,
    coordinator,
    declaration,
    envelope,
    prepared,
    target,
    whole,
)
from test_runtime_kubelet_preflight import first
from test_runtime_kubelet_resources import custody
from test_runtime_observation_lifetime import descriptor


@pytest.fixture
def installation(whole, prepared, certificates, tmp_path, monkeypatch):
    original, write, primary, _ = whole
    value = deepcopy(original)
    TEST_first_publication_child(monkeypatch)  # Only the first metadata envelope is TEST.
    os.chmod(primary[0].getpeername(), 0o600)
    managers = []
    with socket.socket() as listener, ExitStack() as stack:
        listener.bind(("127.0.0.1", 0))  # TEST installer owns this one local listener.
        listener.listen(8)
        listener.setblocking(False)
        control = descriptor(listener, certificates)
        # Private TEST file copies isolate mutation cases from session TLS fixtures.
        for name in ("ca", "certificate", "key"):
            path = tmp_path / ("observation-" + name)
            path.write_bytes(Path(control[name]["path"]).read_bytes())
            path.chmod(0o600)
            control[name]["path"] = str(path)
        value["startup"]["execution"].update(
            target_driver_observation=V6,
            gsp_origin_observation=origin.PROFILE,
            rm_history_observation=CLIENT_STORAGE_PROFILE,
            gsp_observer=observer_descriptor(),
            observation_control=control,
        )
        guard = custody(stack, value, write)
        kubelet = prepared["values"]["kubelet"]

        def construct(raw=None):
            manager = manager_module.OriginalKubeletManager(
                value if raw is None else raw,
                guard,
                kubelet=kubelet,
                primary=primary,
                publication_path=str(tmp_path / "observe-publish.sock"),
                child_inputs_file=str(tmp_path / "observe-child.json"),
            )
            managers.append(manager)
            return manager

        try:
            yield dict(
                value=value,
                write=write,
                guard=guard,
                listener=listener,
                primary=primary,
                kubelet=kubelet,
                construct=construct,
                control=control,
            )
        finally:
            for manager in managers:
                if manager.child is not None and not manager.closed and not manager.observe():
                    # Only our disposable TEST child; never a cluster/native process.
                    if manager.raw_pidfd is not None:
                        signal.pidfd_send_signal(manager.raw_pidfd, signal.SIGTERM)
                    else:
                        manager.child.stdin.close()
                    manager.child.wait(timeout=10)
                manager.close()


def no_native(s):
    assert not list(Path(s["value"]["startup"]["journal"]["directory"]).glob("*.sqlite"))


def test_preflight_reuses_private_custody_and_does_not_leak_FDs_or_bind(installation):
    s = installation
    flags = fcntl.fcntl(s["listener"].fileno(), fcntl.F_GETFL)
    with ExitStack() as stack:
        held = lifetime.retain_installation(stack, s["value"]["startup"]["execution"], s["guard"])
        before = set(os.listdir("/proc/self/fd"))
        for _ in range(3):
            with ExitStack() as attempt:
                current = lifetime.retain_installation(
                    attempt, s["value"]["startup"]["execution"], s["guard"]
                )
                current.current()
            assert set(os.listdir("/proc/self/fd")) == before
        for _ in range(3):
            assert (
                command.check_first_inputs(
                    s["value"], s["guard"], primary=s["primary"], kubelet_handle=s["kubelet"]
                )
                is None
            )
        # Existing preflight separately retains daemon config in custody.
        # Check observation paths, not those pre-existing unrelated FD holds.
        for name in ("ca", "certificate", "key"):
            assert sum(row[0] == s["control"][name]["path"] for row in s["guard"].files) == 1
        held.current()
        assert {row[0] for row in s["guard"].files} >= {
            s["control"][n]["path"] for n in ("ca", "certificate", "key")
        }
    assert not Path(s["value"]["listener"]["path"]).exists()
    assert fcntl.fcntl(s["listener"].fileno(), fcntl.F_GETFL) == flags
    no_native(s)


def test_inspection_is_pure_and_never_opens_missing_observation_FD_or_TLS(
    installation, monkeypatch, capfd
):
    s = installation
    value = deepcopy(s["value"])
    control = value["startup"]["execution"]["observation_control"]
    control["listener"]["fd"] = 900000
    control["key"]["path"] = "/TEST/missing-observation-key"
    monkeypatch.setattr(lifetime, "retain_installation", lambda *_: pytest.fail("private IO"))
    assert command.run("--inspect-kubelet", s["write"](value)) == 0
    report = json.loads(capfd.readouterr().out)
    assert report["inherited_descriptors_validated"] is False
    no_native(s)


def test_real_gated_child_receives_only_owned_duplicate_and_same_TLS_before_native_denial(
    installation, monkeypatch
):
    from gpu_platform_agent import runtime_native_fd_keeper as keeper_module

    s = installation
    original = canonical(s["value"])
    manager = s["construct"]()
    listener = manager.observation.listener
    descriptor_pin = os.fstat(listener.fileno())
    assert listener.fileno() != s["listener"].fileno()
    popen, spawned = manager_module.subprocess.Popen, []

    def spawn(*args, **kwargs):
        assert kwargs["close_fds"] is True
        child = popen(*args, **kwargs)
        spawned.append((child, args[0], kwargs["pass_fds"]))
        return child

    monkeypatch.setattr(manager_module.subprocess, "Popen", spawn)
    s["listener"].close()  # Prove no later adoption of the original numeric FD.
    held = manager.start()
    assert held is manager.resources and manager.observe(milliseconds=5000)
    assert manager.child.returncode == 1  # Real rootful/native preflight STILL denies.
    # subprocess is shared by the original manager and its independent keeper.
    # Bind each observation to the actual returned child, not a global spawn count.
    assert len(spawned) == 2
    forwarded = [fds for child, _, fds in spawned if child is manager.child]
    assert len(forwarded) == 1 and len(forwarded[0]) == 6
    assert listener.fileno() in forwarded[0]
    assert not {row[1] for row in s["guard"].files} & set(forwarded[0])
    keeper = manager.native_receiver.keeper
    kept = [(argv, fds) for child, argv, fds in spawned if child is keeper.child]
    assert len(kept) == 1 and kept[0][0][4] == keeper_module._BOOTSTRAP
    assert len(kept[0][1]) == 1 and kept[0][0][-1] == str(kept[0][1][0])
    assert listener.fileno() not in kept[0][1]
    assert not {row[1] for row in s["guard"].files} & set(kept[0][1])
    assert not keeper.retained  # Native preflight denial never hands off a GPU pair.
    first = json.loads(Path(manager.child_inputs_file).read_bytes())
    changed = json.loads(manager.record)["startup"]
    changed["execution"]["observation_control"]["listener"]["fd"] = listener.fileno()
    assert first["startup"] == changed and manager.record == original
    assert canonical(s["value"]) == original
    assert (
        os.fstat(listener.fileno()) == descriptor_pin
        and os.get_blocking(listener.fileno()) is False
    )
    held.current()
    manager.close()
    assert listener.fileno() == -1 and keeper.closed and keeper.child.returncode == 0
    no_native(s)


def test_missing_inherited_copy_denies_before_publication_and_cannot_restart(
    installation, monkeypatch
):
    s = installation
    manager = s["construct"]()
    popen = manager_module.subprocess.Popen
    number = manager.observation.listener.fileno()

    def missing(*args, **kwargs):
        kwargs["pass_fds"] = tuple(fd for fd in kwargs["pass_fds"] if fd != number)
        return popen(*args, **kwargs)

    monkeypatch.setattr(manager_module.subprocess, "Popen", missing)
    with pytest.raises((OSError, ValueError)):
        manager.start()
    assert manager.observe(milliseconds=5000) and manager.child.returncode == 1
    assert manager.resources is None and manager.attempted
    assert not Path(s["value"]["listener"]["path"]).exists()
    manager.observation.current()
    with pytest.raises(ValueError):
        manager.start()
    assert s["listener"].fileno() >= 0
    no_native(s)


@pytest.mark.parametrize("name", ["ca", "certificate", "key"])
def test_TLS_replacement_after_constructor_rejects_before_bind_or_spawn(
    installation, monkeypatch, name
):
    s = installation
    manager = s["construct"]()
    path = Path(s["control"][name]["path"])
    raw = path.read_bytes()
    path.rename(path.with_suffix(".before"))
    path.write_bytes(raw)  # Even identical bytes are not the original inode.
    path.chmod(0o600)
    monkeypatch.setattr(manager_module.subprocess, "Popen", lambda *_a, **_kw: pytest.fail("spawn"))
    with pytest.raises(ValueError):
        manager.start()
    assert manager.child is None and not manager.attempted
    assert not Path(manager.publication_path).exists()
    assert not Path(manager.child_inputs_file).exists()
    no_native(s)


def test_shared_OFD_flag_loss_is_rejected_without_changing_it_back(installation):
    s = installation
    manager = s["construct"]()
    s["listener"].setblocking(True)
    try:
        with pytest.raises(ValueError):
            manager.start()
        assert os.get_blocking(manager.observation.listener.fileno()) is True
        assert not manager.attempted and manager.child is None
    finally:
        s["listener"].setblocking(False)  # TEST owner restores its own fixture only.
    no_native(s)


def test_lost_publication_ACK_keeps_same_observation_copy_and_no_second_child(
    installation, monkeypatch
):
    s = installation
    manager = s["construct"]()
    send = publication.send

    def lost(channel, value, limit, fds=()):
        if "metadata_only" in value:
            raise OSError("TEST lost ACK")
        return send(channel, value, limit, fds)

    monkeypatch.setattr(publication, "send", lost)
    with pytest.raises(OSError):
        manager.start()
    assert manager.resources is not None and manager.observe(milliseconds=5000)
    manager.observation.current()
    manager.resources.current()
    with pytest.raises(ValueError):
        manager.start()
    assert s["listener"].fileno() >= 0
    no_native(s)


def test_16_competing_starts_have_one_original_child_and_same_observation_copy(installation):
    s = installation
    manager = s["construct"]()

    def start(_):
        try:
            return manager.start()
        except ValueError:
            return None

    with ThreadPoolExecutor(16) as pool:
        results = list(pool.map(start, range(16)))
    assert sum(result is not None for result in results) == 1
    assert manager.observe(milliseconds=5000) and manager.child.returncode == 1
    manager.observation.current()
    no_native(s)


def bootstrap_value(s, first):
    value = deepcopy(s["value"])
    value["startup"].update(
        {
            name: first[0]["startup"][name]
            for name in ("profile", "journal", "bootstrap_credentials")
        }
    )
    return value


def test_host_envelope_child_relocates_same_descriptor_without_rewriting_policy(
    installation, first
):
    s = installation
    value = bootstrap_value(s, first)
    startup = value["startup"]
    namespace = os.stat("/proc/self/ns/cgroup")
    value["startup"] = dict(
        profile=command.HOST_PROFILE,
        startup=startup,
        cgroup_view=dict(
            boot_id=startup["journal"]["host_bootstrap"]["target"]["boot_id"],
            manager_sha256=startup["manager"]["manager_sha256"],
            namespace=[namespace.st_dev, namespace.st_ino],
        ),
    )
    manager = s["construct"](value)
    with pytest.raises((ValueError, OSError)):
        manager.start()
    assert manager.observe(milliseconds=5000) and manager.child.returncode == 1
    # TEST host/bootstrap credentials cannot enter the real host environment.
    assert manager.resources is None
    child = json.loads(Path(manager.child_inputs_file).read_bytes())
    expected = json.loads(manager.record)["startup"]
    expected["startup"]["execution"]["observation_control"]["listener"]["fd"] = (
        manager.observation.listener.fileno()
    )
    assert child["startup"] == expected
    manager.observation.current()
    no_native(s)


def test_first_driver_TLS_loss_denies_before_activation_record_or_route_change(
    installation, first, tmp_path, monkeypatch
):
    from scripts import runtime_first_kubelet as first_module

    s = installation
    activation = tmp_path / "first-activate.json"
    original = first_module.OriginalFirstKubelet(
        bootstrap_value(s, first),
        s["guard"],
        kubelet=s["kubelet"],
        primary=s["primary"],
        route_directory=str(tmp_path / "route"),
        activation_file=str(activation),
        publication_path=str(tmp_path / "first-publish.sock"),
        child_inputs_file=str(tmp_path / "first-child.json"),
    )
    try:
        key = Path(s["control"]["key"]["path"])
        key.write_bytes(b"TEST revoked original TLS material")
        monkeypatch.setattr(first_module, "run", lambda *_a, **_kw: pytest.fail("route effect"))
        with pytest.raises(ValueError):
            original.activate()
        assert not activation.exists() and not original.activation_attempted
        assert original.manager is None
    finally:
        original.close()
    no_native(s)


def test_close_cannot_discard_observation_copy_while_original_child_is_spawning(
    installation, monkeypatch
):
    s = installation
    manager = s["construct"]()
    entered, release, closing = threading.Event(), threading.Event(), threading.Event()
    popen = manager_module.subprocess.Popen

    def spawn(*args, **kwargs):
        entered.set()
        assert release.wait(10)
        return popen(*args, **kwargs)

    def close():
        closing.set()
        try:
            manager.close()
            return "closed"
        except ValueError:
            return "live"

    monkeypatch.setattr(manager_module.subprocess, "Popen", spawn)
    failed = False
    with ThreadPoolExecutor(2) as pool:
        start = pool.submit(manager.start)
        assert entered.wait(5)
        finish = pool.submit(close)
        assert closing.wait(5)
        try:
            with pytest.raises(TimeoutError):
                finish.result(timeout=0.2)  # Existing start lock, not a cleanup deadline.
            assert manager.observation.listener.fileno() >= 0 and not manager.closed
        finally:
            release.set()
            try:
                start.result(timeout=10)
            except (ValueError, OSError):
                failed = True
            outcome = finish.result(timeout=10)
    assert not failed and outcome in {"live", "closed"}
    if not manager.closed:
        assert manager.observe(milliseconds=5000)
        manager.close()
    assert manager.child.returncode == 1  # Native denial remains independent.
    assert s["listener"].fileno() >= 0
    no_native(s)
