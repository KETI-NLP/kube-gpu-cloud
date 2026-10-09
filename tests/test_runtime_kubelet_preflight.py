"""Real /tmp pidfds/Unix/ELF checks. Bootstrap/root/execution positives TEST.

No actual node route/restart, source/native/GPU or settlement acceptance.
"""

import copy
import fcntl
import json
import os
import socket
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest
from gpu_platform_agent import runtime_gpu_host_bootstrap as bootstrap
from gpu_platform_agent import runtime_gpu_host_runtime as runtime
from gpu_platform_agent import runtime_kubelet_command as module
from gpu_platform_agent.runtime_gpu_host_execution import _target
from test_nri_s1_review import pilot_target
from test_runtime_kubelet_whole_resources import (
    bound as bound,
)
from test_runtime_kubelet_whole_resources import (
    bridge_binary as bridge_binary,
)
from test_runtime_kubelet_whole_resources import (
    coordinator as coordinator,
)
from test_runtime_kubelet_whole_resources import custody
from test_runtime_kubelet_whole_resources import (
    declaration as declaration,
)
from test_runtime_kubelet_whole_resources import (
    envelope as envelope,
)
from test_runtime_kubelet_whole_resources import (
    prepared as prepared,
)
from test_runtime_kubelet_whole_resources import (
    target as target,
)
from test_runtime_kubelet_whole_resources import (
    whole as whole,
)


def snapshot(value, primary):
    return (
        tuple(sorted(os.listdir(Path(value["listener"]["path"]).parent))),
        os.fstat(primary[0].fileno()),
        os.fstat(primary[1].fd),
        primary[0].getblocking(),
        os.get_blocking(primary[0].fileno()),
        primary[1].inspect(),
    )


def test_check_is_readonly_repeatable_and_does_not_lease_absence(whole):
    value, write, primary, calls = whole
    with ExitStack() as stack:
        guard = custody(stack, value, write)
        before = snapshot(value, primary)
        for _ in range(3):
            assert module.check_first_inputs(value, guard, primary=primary) is None
            assert snapshot(value, primary) == before
        assert not calls
        leaf = Path(value["listener"]["path"])
        leaf.write_bytes(b"TEST intervening inode, never adopt/remove")
        with pytest.raises(OSError):
            module.OriginalKubeletResources(value, guard, primary=primary)
        assert leaf.read_bytes() == b"TEST intervening inode, never adopt/remove"


@pytest.mark.parametrize("kind", ["file", "directory", "socket", "dangling-symlink"])
def test_existing_leaf_is_rejected_without_repair_or_removal(whole, kind):
    value, write, primary, _ = whole
    with ExitStack() as stack:
        guard = custody(stack, value, write)
        leaf = Path(value["listener"]["path"])
        if kind == "file":
            leaf.write_bytes(b"TEST")
        elif kind == "directory":
            leaf.mkdir()
        elif kind == "socket":
            stack.enter_context(socket.socket(socket.AF_UNIX)).bind(str(leaf))
        else:
            leaf.symlink_to("TEST absent target")
        pin = leaf.lstat()
        with pytest.raises(ValueError):
            module.check_first_inputs(value, guard, primary=primary)
        assert leaf.lstat() == pin


@pytest.mark.parametrize(
    "change",
    ["actor", "primary-peer", "primary-pin", "primary-flags", "primary-fd", "parent", "ELF"],
)
def test_changed_inputs_deny_before_any_bind_and_do_not_close_borrowed_fds(whole, change):
    value, write, primary, _ = whole
    with ExitStack() as stack:
        guard = custody(stack, value, write)
        bad = copy.deepcopy(value)
        if change == "actor":
            bad["actor"]["start_ticks"] += 1
        elif change == "primary-peer":
            bad["primary"]["identity"]["start_ticks"] += 1
        elif change == "primary-pin":
            bad["primary"]["descriptor_pin"]["inode"] += 1
        elif change == "primary-flags":
            primary[0].setblocking(True)
        elif change == "primary-fd":
            # Low-level checks receive the concrete already-held pair, not FD
            # numbers. The CLI verifies the original FD wire before this frame.
            primary = (stack.enter_context(socket.socket(socket.AF_UNIX)), primary[1])
        elif change == "parent":
            bad["listener"]["parent_pin"]["inode"] += 1
        else:
            bad["frontend"]["binary_sha256"] = "0" * 64
        with pytest.raises((ValueError, OSError)):
            module.check_first_inputs(bad, guard, primary=primary)
        os.fstat(primary[0].fileno())
        primary[1].inspect()
        assert not os.path.lexists(value["listener"]["path"])


def test_second_absence_read_detects_intervening_inode(whole, monkeypatch):
    value, write, primary, _ = whole
    leaf = Path(value["listener"]["path"])
    real_stat, calls = os.stat, []

    def TEST_stat(path, *args, **kwargs):
        if path == leaf.name and "dir_fd" in kwargs:
            calls.append(path)
            if len(calls) == 2:
                leaf.write_bytes(b"TEST race")
        return real_stat(path, *args, **kwargs)

    with ExitStack() as stack:
        guard = custody(stack, value, write)
        monkeypatch.setattr(os, "stat", TEST_stat)
        with pytest.raises(ValueError):
            module.check_first_inputs(value, guard, primary=primary)
        assert len(calls) == 2 and leaf.read_bytes() == b"TEST race"


def test_concurrent_checks_never_create_listener_or_change_primary(whole):
    value, write, primary, _ = whole
    with ExitStack() as stack:
        guard = custody(stack, value, write)
        before = snapshot(value, primary)
        with ThreadPoolExecutor(max_workers=8) as pool:
            assert (
                list(
                    pool.map(
                        lambda _: module.check_first_inputs(value, guard, primary=primary),
                        range(16),
                    )
                )
                == [None] * 16
            )
        assert snapshot(value, primary) == before


@pytest.mark.parametrize("error", [ValueError, KeyboardInterrupt])
def test_partial_preflight_closes_only_own_duplicates_even_on_interrupt(whole, monkeypatch, error):
    value, write, primary, _ = whole
    with ExitStack() as stack:
        guard = custody(stack, value, write)
        real = module.KernelProcessHandle
        created = []

        def retain(*args, **kwargs):
            handle = real(*args, **kwargs)
            created.append((handle, handle.fd))
            return handle

        def reject(*args):
            raise error("TEST seal interruption")

        monkeypatch.setattr(module, "KernelProcessHandle", retain)
        monkeypatch.setattr(module, "sealed_binary", reject)
        with pytest.raises(error):
            module.check_first_inputs(value, guard, primary=primary)
        assert len(created) == 1
        with pytest.raises(OSError):
            os.fstat(created[0][1])
        primary[1].inspect()
        os.fstat(primary[0].fileno())
        assert not os.path.lexists(value["listener"]["path"])


@pytest.fixture
def first(whole, tmp_path, monkeypatch):
    value, write, primary, calls = whole
    startup = value["startup"]
    from dataclasses import asdict

    declared = dict(
        profile=bootstrap.PROFILE,
        target=pilot_target(
            dict(registration=dict(scope=asdict(_target(startup["execution"]).scope)))
        ),
        expected_subject="TEST-operator",
        **{k: startup[k] for k in ("manager", "daemon", "link_pin")},
    )
    token = tmp_path / "TEST.token"
    token.write_text("TEST-not-a-credential")
    token.chmod(0o600)
    startup.update(
        profile=runtime.BOOTSTRAP_STARTUP_PROFILE,
        journal=dict(
            directory=startup["journal"]["directory"],
            attempt_id=str(uuid4()),
            host_bootstrap=declared,
        ),
        bootstrap_credentials=dict(ca_file="/TEST/ca.pem", token_file=str(token)),
    )
    events = []

    class TEST_Bootstrap:
        def __init__(self, d, c):
            assert d == declared and c == startup["bootstrap_credentials"]
            events.append("current")

        def current(self):
            events.append("current")

    monkeypatch.setattr(bootstrap, "OriginalGPUNodeBootstrap", TEST_Bootstrap)
    for name in (
        "_configured",
        "OriginalGPUHostRuntime",
        "OriginalGPUHostExecution",
        "OriginalKubeletResources",
    ):
        monkeypatch.setattr(module, name, lambda *a, **k: pytest.fail("writable startup"))
    return value, write, primary, calls, events


def test_official_check_reports_snapshot_only_and_rechecks_current_bootstrap(first, capfd):
    value, write, primary, calls, events = first
    path = write(value)
    before = snapshot(value, primary)
    assert runtime.main(["--check-kubelet", path]) == 0
    report = json.loads(capfd.readouterr().out)
    assert events == ["current", "current"] and not calls
    assert report["first_start_inputs_checked"] and report["current_bootstrap_checked"]
    assert all(
        report[k] is False
        for k in (
            "listener_created",
            "readiness_lease",
            "execution_authority_verified",
            "physical_release_verified",
            "settlement_authorized",
        )
    )
    assert snapshot(value, primary) == before


@pytest.mark.parametrize("failure", ["bootstrap", "late-bootstrap", "actor", "FD", "ELF", "leaf"])
def test_official_check_fails_closed_without_effect_or_secret_output(
    first, monkeypatch, capfd, failure
):
    value, write, primary, calls, _ = first
    if failure in {"bootstrap", "late-bootstrap"}:

        class TEST_Reject:
            def __init__(self, *args):
                if failure == "bootstrap":
                    raise ValueError("TEST secret must not print")

            def current(self):
                raise ValueError("TEST late secret must not print")

        monkeypatch.setattr(bootstrap, "OriginalGPUNodeBootstrap", TEST_Reject)
    elif failure == "actor":
        value["actor"]["start_ticks"] += 1
    elif failure == "FD":
        value["primary"]["fd"] = 900000
    elif failure == "ELF":
        value["frontend"]["binary_sha256"] = "0" * 64
    else:
        Path(value["listener"]["path"]).write_bytes(b"TEST existing leaf")
    assert module.run("--check-kubelet", write(value)) == 1
    result = capfd.readouterr()
    assert result.err == "RuntimeOriginalKubeletStartupRejected\n" and result.out == ""
    assert not calls
    os.fstat(primary[0].fileno())
    primary[1].inspect()
    assert os.path.lexists(value["listener"]["path"]) == (failure == "leaf")


def test_host_view_check_restores_after_late_failure(first, monkeypatch, capfd):
    value, write, _, _, events = first
    startup = value["startup"]
    policy = dict(
        boot_id=startup["journal"]["host_bootstrap"]["target"]["boot_id"],
        manager_sha256=startup["manager"]["manager_sha256"],
        namespace=[4, 999],
    )
    value["startup"] = dict(profile=module.HOST_PROFILE, startup=startup, cgroup_view=policy)

    def TEST_enter(s, p, **kwargs):
        assert kwargs == dict(admission=True)
        events.append("enter")

        def reject():
            events.append("view-current")
            raise ValueError("TEST view unavailable")

        return SimpleNamespace(current=reject, __exit__=lambda *a: events.append("restore"))

    monkeypatch.setattr(module, "enter", TEST_enter)
    assert module.run("--check-kubelet", write(value)) == 1
    assert events == ["enter", "current", "current", "view-current", "restore"]
    assert capfd.readouterr().err == "RuntimeOriginalKubeletStartupRejected\n"


@pytest.mark.parametrize("profile", [module.PROFILE, module.BOUND_PROFILE, module.WHOLE_PROFILE])
def test_preflight_only_accepts_explicit_first_whole_wire(first, profile, capfd):
    value, write, _, _, events = first
    value["profile"] = profile
    assert module.run("--check-kubelet", write(value)) == 1
    assert not events and capfd.readouterr().out == ""


def test_preflight_does_not_allow_post_transition_transport_exception(first, capfd):
    value, write, _, _, events = first
    assert (
        module.run(
            "--check-kubelet",
            write(value),
            route_directory="/TEST",
            kubelet_fd=99,
            kubelet_identity=value["kubelet"]["identity"],
        )
        == 1
    )
    assert not events and capfd.readouterr().out == ""


def test_primary_frame_closes_duplicate_not_borrowed_socket(whole):
    value, _, primary, _ = whole
    before = snapshot(value, primary)
    with module._primary_channel(value["primary"]) as channel:
        fd = channel.fileno()
        assert fd != primary[0].fileno()
        # A new Python wrapper has its own timeout cache; current transport
        # checks use the held kernel FD. Do not set flags merely to sync caches.
        assert not os.get_blocking(fd)
        assert fcntl.fcntl(fd, fcntl.F_GETFL) == fcntl.fcntl(primary[0].fileno(), fcntl.F_GETFL)
    with pytest.raises(OSError):
        os.fstat(fd)
    assert snapshot(value, primary) == before


@pytest.mark.parametrize("matching_pin", [False, True])
def test_non_socket_duplicate_is_closed_before_socket_construction(
    whole, tmp_path, monkeypatch, matching_pin
):
    value, _, _, _ = whole
    path = tmp_path / "TEST file FD"
    path.write_bytes(b"TEST non-socket")
    created, original_dup = [], os.dup

    def duplicate(fd):
        result = original_dup(fd)
        created.append(result)
        return result

    with path.open("rb") as borrowed:
        raw = copy.deepcopy(value["primary"])
        raw["fd"] = borrowed.fileno()
        info = os.fstat(raw["fd"])
        if matching_pin:
            raw["descriptor_pin"] = dict(device=info.st_dev, inode=info.st_ino, mode=info.st_mode)
        monkeypatch.setattr(os, "dup", duplicate)
        with pytest.raises(ValueError), module._primary_channel(raw):
            pytest.fail("not a socket")
        assert len(created) == 1
        with pytest.raises(OSError):
            os.fstat(created[0])
        assert os.fstat(borrowed.fileno()) == info


@pytest.mark.parametrize("error", [ValueError, KeyboardInterrupt])
def test_socket_constructor_failure_or_interrupt_closes_own_duplicate(whole, monkeypatch, error):
    value, _, primary, _ = whole
    created, original_dup = [], os.dup

    def duplicate(fd):
        result = original_dup(fd)
        created.append(result)
        return result

    def reject(*args, **kwargs):
        raise error("TEST socket construction interrupted")

    monkeypatch.setattr(os, "dup", duplicate)
    monkeypatch.setattr(module.socket, "socket", reject)
    with pytest.raises(error), module._primary_channel(value["primary"]):
        pytest.fail("construction failed")
    assert len(created) == 1
    with pytest.raises(OSError):
        os.fstat(created[0])
    os.fstat(primary[0].fileno())
    primary[1].inspect()


def test_primary_cleanup_does_not_close_foreign_replacement_inode(whole, tmp_path):
    value, _, primary, _ = whole
    path = tmp_path / "TEST foreign FD"
    path.write_bytes(b"TEST replacement, original operator owns cleanup")
    replaced = None
    try:
        with path.open("rb") as foreign, module._primary_channel(value["primary"]) as channel:
            replaced = channel.fileno()
            os.dup2(foreign.fileno(), replaced)
            pin = os.fstat(replaced)
        assert os.fstat(replaced) == pin
        os.fstat(primary[0].fileno())
        primary[1].inspect()
    finally:
        if replaced is not None:
            os.close(replaced)  # TEST owns the exact dup2 destination, not product disposal.
