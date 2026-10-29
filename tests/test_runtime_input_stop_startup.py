"""Real original manager/CPU child; Root/native/GPU positives remain TEST."""

import os
import signal
from pathlib import Path

import pytest
from gpu_platform_agent import runtime_kubelet_manager as module
from test_runtime_first_kubelet import activation as activation
from test_runtime_first_kubelet import driver as driver
from test_runtime_first_kubelet import first as first
from test_runtime_first_kubelet import pending_parent as pending_parent
from test_runtime_input_stop import control as control
from test_runtime_kubelet_manager import bound as bound
from test_runtime_kubelet_manager import bridge_binary as bridge_binary
from test_runtime_kubelet_manager import coordinator as coordinator
from test_runtime_kubelet_manager import declaration as declaration
from test_runtime_kubelet_manager import envelope as envelope
from test_runtime_kubelet_manager import managed as managed
from test_runtime_kubelet_manager import prepared as prepared
from test_runtime_kubelet_manager import target as target
from test_runtime_kubelet_manager import whole as whole

from scripts import runtime_first_kubelet as first_module


@pytest.fixture
def watched(managed, control):
    old = managed["manager"]
    old.close()  # No child/effect or metadata leaf exists yet.
    with module.OriginalInstallerInputLifetime(control[0]) as watch:
        manager = module.OriginalKubeletManager(
            managed["value"],
            managed["guard"],
            kubelet=managed["kubelet"],
            primary=managed["primary"],
            publication_path=old.publication_path,
            child_inputs_file=old.child_inputs_file,
            input_lifetime=watch,
        )
        try:
            yield manager, watch, control[1]
        finally:
            if (
                not manager.closed
                and manager.child is not None
                and not manager.observe(milliseconds=100)
            ):
                signal.pidfd_send_signal(manager.raw_pidfd, signal.SIGTERM)
                manager.child.wait(10)  # Own disposable CPU fixture only.
            manager.close()


def test_original_manager_binds_before_spawn_and_retains_publication_after_EOF(
    watched, monkeypatch
):
    manager, watch, writer = watched
    assert watch.manager is watch.original_manager is manager
    assert manager.child is None and not manager.attempted
    # Keep the real CPU child alive AFTER the existing unprivileged native
    # rejection. This never turns that rejection into successful native startup.
    tail = "raise SystemExit(serve_original_child(*sys.argv[1:]))"
    assert tail in module._BOOTSTRAP
    monkeypatch.setattr(
        module,
        "_BOOTSTRAP",
        module._BOOTSTRAP.replace(
            tail, "TEST_result=serve_original_child(*sys.argv[1:])\nimport signal\nsignal.pause()"
        ),
    )
    popen = module.subprocess.Popen

    def spawn(*args, **kwargs):
        assert watch.manager is manager and manager.attempted
        assert watch.fd not in kwargs["pass_fds"]
        assert watch.borrowed not in kwargs["pass_fds"]
        return popen(*args, **kwargs)

    monkeypatch.setattr(module.subprocess, "Popen", spawn)
    manager.start()
    resources = manager.resources
    assert resources is not None and manager.native_receiver.held is None
    resources.current()
    assert not manager.observe()
    leaves = {path: Path(path).read_bytes() for path in (manager.child_inputs_file,)}
    with manager.lock:  # Same lock used by blocked frame metadata/native IO.
        writer.close()
        assert manager.stop_requested.wait(3)
        assert manager.observe(milliseconds=5000)
    assert watch.input_lost and not watch.failed and manager.stop_attempted
    assert manager.child.returncode == -signal.SIGTERM
    assert not resources.closed
    resources.current()
    assert manager.native_receiver.held is None
    assert all(Path(path).read_bytes() == raw for path, raw in leaves.items())
    with pytest.raises(ValueError):
        manager.current()
    assert manager.stop()  # Terminal observation, no fresh admission needed.
    manager.close()
    assert resources.closed
    managed_guard = manager.custody
    managed_guard.current()  # Borrowed originals were not closed by the watcher.


def test_known_input_loss_before_start_never_binds_or_spawns(watched, monkeypatch):
    manager, watch, writer = watched
    writer.close()
    monkeypatch.setattr(module.subprocess, "Popen", lambda *_a, **_k: pytest.fail("spawn"))
    with pytest.raises(ValueError):
        manager.start()
    assert watch.input_lost and not manager.attempted and manager.child is None
    assert not Path(manager.publication_path).exists()
    assert not Path(manager.child_inputs_file).exists()


@pytest.mark.parametrize("stage", ["Popen-return", "private-inputs-before-gate"])
def test_input_loss_during_start_never_opens_original_child_gate(watched, monkeypatch, stage):
    manager, watch, writer = watched
    if stage == "Popen-return":
        original = module.subprocess.Popen

        def spawn(*args, **kwargs):
            child = original(*args, **kwargs)
            writer.close()  # Child exists but has not yet been published/pinned.
            return child

        monkeypatch.setattr(module.subprocess, "Popen", spawn)
    else:
        original = manager._private_inputs

        def inputs(value):
            result = original(value)
            writer.close()  # Same existing stdin gate is still closed.
            return result

        monkeypatch.setattr(manager, "_private_inputs", inputs)
    with pytest.raises(ValueError):
        manager.start()
    assert watch.input_lost and manager.attempted and manager.child is not None
    assert manager.observe(milliseconds=5000)
    assert manager.child.stdin.closed
    assert manager.resources is None and manager.native_receiver is None
    assert not list(Path(manager.value["startup"]["journal"]["directory"]).glob("*.sqlite"))
    if stage == "Popen-return":
        assert not Path(manager.child_inputs_file).exists()
    else:
        assert Path(manager.child_inputs_file).exists()  # Preserve metadata, do not unlink.
    with pytest.raises(ValueError):
        manager.start()  # Never retries a failed original attempt.


def test_constructor_rejects_unwatched_or_closed_input_before_metadata_IO(control, monkeypatch):
    read, writer = control
    with module.OriginalInstallerInputLifetime(read) as watch:
        writer.close()
        monkeypatch.setattr(module, "canonical", lambda *_: pytest.fail("metadata IO"))
        with pytest.raises(ValueError):
            module.OriginalKubeletManager(
                {},
                None,
                kubelet=None,
                primary=None,
                publication_path="TEST",
                child_inputs_file="TEST",
                input_lifetime=watch,
            )
        assert os.read(read, 1) == b""


@pytest.mark.parametrize("stage", ["constructor", "activate", "start-then-restore"])
def test_first_driver_input_loss_denies_new_effect_but_not_original_restore(
    driver, control, monkeypatch, stage
):
    old, _, construct = driver
    old.close()
    with module.OriginalInstallerInputLifetime(control[0]) as watch:
        writer = control[1]
        if stage == "constructor":
            writer.close()
            monkeypatch.setattr(first_module, "canonical", lambda *_: pytest.fail("metadata IO"))
            with pytest.raises(ValueError):
                construct(input_lifetime=watch)
            return
        owner = construct(input_lifetime=watch)
        calls = []
        monkeypatch.setattr(
            first_module, "run", lambda *_a, **_k: calls.append("TEST activation") or 0
        )
        if stage == "start-then-restore":
            owner.activate()  # TEST route transport only, no actual node/service mutation.
        writer.close()
        with pytest.raises(ValueError):
            if stage == "activate":
                owner.activate()
            else:
                owner.start(owner.kubelet)
        assert owner.manager is None and not owner.start_attempted
        assert calls == ([] if stage == "activate" else ["TEST activation"])
        if stage == "start-then-restore":
            monkeypatch.setattr(first_module, "restore", lambda *_: "TEST original restore")
            monkeypatch.setattr(first_module, "check_ready", lambda *_: "TEST original ready")
            assert owner.restore(owner.kubelet) == "TEST original restore"
            assert owner.restored_ready(None, owner.kubelet) == "TEST original ready"
        owner.close()
