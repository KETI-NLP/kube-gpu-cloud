"""Real original custody/pidfds; transition/manager positives TEST, no node/GPU."""

import json
import os
import subprocess
import sys
from contextlib import ExitStack
from dataclasses import asdict
from pathlib import Path

import pytest
from gpu_platform_agent import runtime_gpu_host_bootstrap as bootstrap
from gpu_platform_agent import runtime_kubelet_route as route
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from test_runtime_kubelet_checked_activation import (
    activation as activation,
)
from test_runtime_kubelet_manager import (
    bound as bound,
)
from test_runtime_kubelet_manager import (
    bridge_binary as bridge_binary,
)
from test_runtime_kubelet_manager import (
    coordinator as coordinator,
)
from test_runtime_kubelet_manager import (
    declaration as declaration,
)
from test_runtime_kubelet_manager import (
    envelope as envelope,
)
from test_runtime_kubelet_manager import (
    pending_parent as pending_parent,
)
from test_runtime_kubelet_manager import (
    prepared as prepared,
)
from test_runtime_kubelet_manager import (
    target as target,
)
from test_runtime_kubelet_manager import (
    whole as whole,
)
from test_runtime_kubelet_preflight import (
    first as first,
)
from test_runtime_kubelet_resources import custody

from scripts import runtime_first_kubelet as module


def test_retire_unstarted_route_requires_observed_exit_and_denies_missing_frontend_proof(
    driver, monkeypatch
):
    owner, _, _ = driver
    calls = []
    monkeypatch.setattr(
        module, "retire", lambda path: calls.append(path) or {"route_leaf_absent": True}
    )
    owner.activation_attempted = True
    monkeypatch.setattr(owner, "observe_activation", lambda: {"original_process_exited": False})
    with pytest.raises(ValueError):
        owner.retire_unstarted_route()
    assert not calls

    monkeypatch.setattr(owner, "observe_activation", lambda: {"original_process_exited": True})
    assert owner.retire_unstarted_route() == {"route_leaf_absent": True}
    assert calls == [owner.route_directory]
    owner.start_attempted = True
    with pytest.raises(ValueError):
        owner.retire_unstarted_route()
    assert calls == [owner.route_directory]


def test_retire_route_after_frontend_exits_before_publication(driver, monkeypatch):
    from types import SimpleNamespace

    owner, _, _ = driver
    owner.activation_attempted = owner.start_attempted = True
    monkeypatch.setattr(owner, "observe_activation", lambda: {"original_process_exited": True})
    calls = []

    def reject():
        raise ValueError("FrontendPublicationUncertain")

    monkeypatch.setattr(module, "OriginalKubeletManager", SimpleNamespace)
    owner.manager = SimpleNamespace(require_exit_before_publication=reject)
    monkeypatch.setattr(
        module, "retire", lambda path: calls.append(path) or {"route_leaf_absent": True}
    )
    with pytest.raises(ValueError, match="FrontendPublicationUncertain"):
        owner.retire_unstarted_route()
    assert not calls

    owner.manager.require_exit_before_publication = lambda: None
    assert owner.retire_unstarted_route() == {"route_leaf_absent": True}
    assert calls == [owner.route_directory]


def test_stopped_route_can_be_restored_without_a_live_replacement(driver, monkeypatch):
    from types import SimpleNamespace

    owner, _, _ = driver
    owner.activation_attempted = owner.start_attempted = True
    monkeypatch.setattr(owner, "observe_activation", lambda: {"original_process_exited": True})
    calls = []
    monkeypatch.setattr(
        module, "retire", lambda path: calls.append(path) or {"route_leaf_absent": True}
    )
    owner.manager = SimpleNamespace(observe=lambda: False)
    with pytest.raises(ValueError):
        owner.retire_stopped_route()
    assert not calls

    owner.manager = SimpleNamespace(observe=lambda: True)
    assert owner.retire_stopped_route() == {"route_leaf_absent": True}
    assert calls == [owner.route_directory]


@pytest.mark.parametrize("operation", ["cleanup_original", "recover_original_raw"])
def test_original_recovery_delegation_has_no_new_admission_or_creation_gate(
    driver, monkeypatch, operation
):
    from types import SimpleNamespace

    owner, _, _ = driver
    calls = []
    owner.manager = SimpleNamespace(
        cleanup_original=lambda: calls.append("Owned") or {"physical_release_verified": False},
        recover_original_raw=lambda **kw: calls.append(kw) or {"physical_release_verified": False},
    )
    monkeypatch.setattr(owner, "_activation_owner", lambda: pytest.fail("new admission"))
    if operation == "recover_original_raw":
        result = owner.recover_original_raw(capability="physical_release", flush=False)
        assert calls == [dict(capability="physical_release", flush=False)]
    else:
        result = owner.cleanup_original()
        assert calls == ["Owned"]
    assert not result["physical_release_verified"]


@pytest.mark.parametrize("stage", ["activate", "start"])
def test_original_pre_native_denial_blocks_new_frontend_not_owned_cleanup(
    driver, monkeypatch, stage
):
    from types import SimpleNamespace

    from gpu_platform_agent.incident_native_retirement import NAME
    from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
    from gpu_platform_agent.runtime_gpu_host_runtime import _journal_inputs

    old, _, construct = driver
    args = _journal_inputs(module.inputs(old.value)[1])
    writer = S1InstallJournal(**args)
    reader = S1InstallJournal(**args, read_only=True)
    owner = construct(original_s1=reader)
    effects = []
    monkeypatch.setattr(module, "run", lambda *_a, **_k: effects.append("TEST route") or 0)
    try:
        if stage == "start":
            owner.activate()  # TEST only; no real node/frontend effect.
        before = list(effects)
        marker = Path(args["directory"]) / NAME
        marker.write_bytes(b"TEST incomplete deny marker; not authority")
        with pytest.raises(ValueError, match="IncidentNativeAdmissionRetired"):
            owner.activate() if stage == "activate" else owner.start(owner.kubelet)
        assert effects == before and not owner.start_attempted
        owner.manager = SimpleNamespace(
            cleanup_original=lambda: dict(physical_release_verified=False), close=lambda: None
        )
        assert owner.cleanup_original() == dict(physical_release_verified=False)
    finally:
        # Only simulated route state above; no original kernel restoration claim.
        owner.restoration_checked = True
        owner.close()
        reader.close()
        writer.close()


@pytest.fixture
def driver(pending_parent, first, prepared, whole, tmp_path):
    s = pending_parent
    value = json.loads(module.canonical(s["value"]))
    # TEST bootstrap declaration only; the pending central member is unchanged.
    value["startup"].update(
        {k: first[0]["startup"][k] for k in ("profile", "journal", "bootstrap_credentials")}
    )
    kwargs = dict(
        kubelet=prepared["values"]["kubelet"],
        primary=whole[2],
        route_directory=str(tmp_path / "route"),
        activation_file=str(tmp_path / "activate.json"),
        publication_path=str(tmp_path / "publication.sock"),
        child_inputs_file=str(tmp_path / "child.json"),
    )

    def construct(**changes):
        return module.OriginalFirstKubelet(value, s["guard"], **{**kwargs, **changes})

    result = construct()
    return result, s, construct


def test_constructor_preserves_pending_inputs_and_retains_originals(driver):
    value, s, _ = driver
    assert "member_selector" in s["value"]["startup"]["execution"]
    assert "binding" in value.value["startup"]["execution"]
    assert value.custody is s["guard"]
    assert [c[0] for c in s["calls"]] == ["resolve", "prepare"]
    assert not Path(value.activation_file).exists()
    assert not Path(value.publication_path).exists()
    assert not Path(value.child_inputs_file).exists()
    value.close()
    s["guard"].current()
    value.kubelet.inspect()
    value.primary[1].inspect()


def test_prepared_original_reader_is_forwarded_to_same_manager(driver, monkeypatch):
    from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
    from gpu_platform_agent.runtime_gpu_host_runtime import _journal_inputs

    old, _, construct = driver
    args = _journal_inputs(module.inputs(old.value)[1])
    writer, reader = S1InstallJournal(**args), None
    try:
        reader = S1InstallJournal(**args, read_only=True)
        owner = construct(original_s1=reader)
        monkeypatch.setattr(module, "run", lambda *_a, **_k: 0)  # TEST route/native transport only.
        owner.activate()
        calls = []

        class Handoff:
            def __init__(self, *_):
                pass

            def bind(self, *_):
                pass

            def current(self):
                pass

            def close(self):
                pass

        class Manager:
            def __init__(self, value, custody, **kwargs):
                assert kwargs["original_s1"] is reader
                assert kwargs["original_s1"].read_view_pin == owner.original_s1_pin
                calls.append("original-reader")

            def start(self):
                return dict(TEST=True)

        monkeypatch.setattr(module, "OriginalKubeletRouteHandoff", Handoff)
        monkeypatch.setattr(module, "OriginalKubeletManager", Manager)
        assert owner.start(owner.kubelet) == dict(TEST=True)
        assert calls == ["original-reader"] and reader.host_read()["operations"] == {}
    finally:
        if reader is not None:
            reader.close()
        writer.close()


@pytest.mark.parametrize(
    "method",
    ["restore", "restored_ready", "observe_activation", "stop_frontend", "observe_frontend"],
)
def test_no_old_operation_or_metadata_can_be_adopted_before_this_attempt(driver, method):
    value, _, _ = driver
    args = {
        "restore": (value.kubelet,),
        "restored_ready": (object(), value.kubelet),
    }.get(method, ())
    with pytest.raises(ValueError):
        getattr(value, method)(*args)
    assert not value.activation_attempted
    value.close()


def test_intervening_leaf_preserved_without_attempt_or_signal(driver, monkeypatch):
    value, _, _ = driver
    leaf = Path(value.activation_file)
    leaf.write_bytes(b"TEST foreign file, never overwrite")
    monkeypatch.setattr(module, "run", lambda *a, **k: pytest.fail("transition"))
    with pytest.raises(FileExistsError):
        value.activate()
    assert not value.activation_attempted
    assert leaf.read_bytes() == b"TEST foreign file, never overwrite"
    value.close()


def test_activation_inputs_remain_in_same_private_custody_after_attempt(driver, monkeypatch):
    value, s, _ = driver
    monkeypatch.setattr(module, "run", lambda *a, **k: 1)
    assert value.activate() == 1
    assert any(p == value.activation_file for p, *_ in s["guard"].files)
    Path(value.activation_file).write_bytes(b"TEST replaced input")
    with pytest.raises(ValueError):
        s["guard"].current()
    with pytest.raises(ValueError):
        value.close()


@pytest.mark.parametrize("operation", ["observe", "stop", "restore", "ready"])
def test_lost_old_fd_denies_new_start_but_not_same_original_cleanup(driver, monkeypatch, operation):
    value, _, _ = driver
    monkeypatch.setattr(module, "run", lambda *a, **k: 0)
    value.activate()
    events = []

    class TESTManager:
        def observe(self, **kw):
            events.append("observe-original")
            return True  # TEST has no real frontend/native producer.

        def stop(self):
            events.append("stop-original")
            return True

        def close(self):
            events.append("close-original")

    original = TESTManager()
    value.manager = original
    value.kubelet.close()  # Lose only our fixture's original held pidfd.
    with pytest.raises((ValueError, OSError)):
        value.start(value.primary[1])
    monkeypatch.setattr(module, "restore", lambda *a: events.append("minimal-restore") or {})
    monkeypatch.setattr(module, "check_ready", lambda *a: events.append("normal-ready") or {})
    if operation == "observe":
        assert value.observe_frontend()
    elif operation == "stop":
        assert value.stop_frontend()
    elif operation == "restore":
        value.restore(value.primary[1])
    else:
        value.restored_ready(object(), value.primary[1])
        value.close()
    assert events and value.manager is original


@pytest.mark.parametrize("fault", ["existing", "alias", "parent", "long", "foreign-thread"])
def test_preflight_rejects_before_effects(driver, tmp_path, fault):
    value, s, construct = driver
    before = len(s["calls"])
    changes = {}
    if fault == "existing":
        Path(value.activation_file).write_bytes(b"TEST original")
    elif fault == "alias":
        changes["publication_path"] = value.activation_file
    elif fault == "parent":
        changes["activation_file"] = str(tmp_path / "other" / "file")
    elif fault == "long":
        changes["publication_path"] = str(tmp_path / ("x" * 108))
    else:
        from concurrent.futures import ThreadPoolExecutor

        with ThreadPoolExecutor(max_workers=1) as pool:
            with pytest.raises(ValueError):
                pool.submit(value.activate).result()
        assert len(s["calls"]) == before
        return
    with pytest.raises(ValueError):
        construct(**changes)
    assert len(s["calls"]) == before


@pytest.mark.parametrize("failure", ["return-denied", "response-loss", "interrupt"])
def test_checked_attempt_once_and_failed_effect_cannot_close(driver, monkeypatch, failure):
    value, s, _ = driver
    calls = []

    def run(command, path, **kwargs):
        calls.append((command, kwargs))
        assert json.loads(Path(path).read_bytes()) == value.value
        assert command == module.ACTIVATE_CHECKED
        assert kwargs["kubelet_fd"] == value.kubelet.fd
        if failure == "response-loss":
            raise OSError("TEST uncertain effect")
        if failure == "interrupt":
            raise KeyboardInterrupt()
        return 2

    monkeypatch.setattr(module, "run", run)
    if failure == "return-denied":
        assert value.activate() == 2
    else:
        with pytest.raises((OSError, KeyboardInterrupt)):
            value.activate()
    with pytest.raises(ValueError):
        value.activate()
    with pytest.raises(ValueError):
        value.close()
    assert len(calls) == 1
    s["guard"].current()
    value.kubelet.inspect()


def test_same_original_observation_and_minimal_restore_are_not_admission(driver, monkeypatch):
    value, s, _ = driver
    monkeypatch.setattr(module, "run", lambda *args, **kwargs: 0)
    assert value.activate() == 0
    observations = []
    monkeypatch.setattr(
        module,
        "observe",
        lambda path, direction, fd: (
            observations.append((path, direction, fd)) or {"original_process_exited": False}
        ),
    )
    assert value.observe_activation() == {"original_process_exited": False}
    assert observations == [(value.route_directory, "activate", value.kubelet.fd)]
    restored = []
    monkeypatch.setattr(
        module,
        "restore",
        lambda path, handle: restored.append((path, handle)) or {"TEST": "retired-not-ready"},
    )
    # TEST creator denial: no fresh privilege/Ready test may be added to existing
    # original minimal rollback. The real transition validates its own FD/history.
    monkeypatch.setattr(s["guard"], "current", lambda: pytest.fail("new creator authorization"))
    assert value.restore(value.kubelet) == {"TEST": "retired-not-ready"}
    assert restored == [(value.route_directory, value.kubelet)]
    with pytest.raises(ValueError):
        value.close()
    monkeypatch.setattr(module, "check_ready", lambda *args: {"TEST": "baseline-checked"})
    assert value.restored_ready(object(), value.kubelet) == {"TEST": "baseline-checked"}
    value.close()


def test_restore_observes_same_pidfd_until_delayed_exit(driver, monkeypatch):
    value, _, _ = driver
    monkeypatch.setattr(module, "run", lambda *args, **kwargs: 0)
    value.activate()
    calls = []
    pending = {"signal_intent_durable": True, "original_process_exited": False}
    exited = pending | {"original_process_exited": True}
    observations = iter((pending, exited))

    def restore_once(path, handle):
        calls.append(("signal", path, handle.fd))
        return pending

    def observe_exit(path, direction, fd):
        calls.append((direction, path, fd))
        return next(observations)

    monkeypatch.setattr(module, "restore", restore_once)
    monkeypatch.setattr(module, "observe", observe_exit)
    assert value.restore(value.kubelet) == exited
    assert calls == [
        (operation, value.route_directory, value.kubelet.fd)
        for operation in ("signal", "restore", "restore")
    ]
    assert not value.restoration_checked


def test_actual_handoff_is_required_before_publication(driver, monkeypatch):
    value, _, _ = driver
    monkeypatch.setattr(module, "run", lambda *args, **kwargs: 0)
    value.activate()
    monkeypatch.setattr(
        module,
        "OriginalKubeletManager",
        lambda *args, **kwargs: pytest.fail("publication before handoff"),
    )
    with pytest.raises((ValueError, FileNotFoundError)):
        value.start(value.kubelet)
    assert not Path(value.publication_path).exists()
    assert not Path(value.child_inputs_file).exists()


@pytest.mark.parametrize("failure", ["bind", "current", "interrupt"])
def test_failed_start_before_fresh_assignment_keeps_explicit_original_restore(
    driver, monkeypatch, failure
):
    value, _, _ = driver
    monkeypatch.setattr(module, "run", lambda *args, **kwargs: 0)
    value.activate()
    events = []

    class TESTHandoff:
        def __init__(self, *args):
            pass

        def bind(self, *args):
            if failure == "bind":
                raise OSError("TEST lost handoff response")
            if failure == "interrupt":
                raise KeyboardInterrupt()

        def current(self):
            raise ValueError("TEST current admission denied")

        def close(self):
            events.append("handoff-closed")

    monkeypatch.setattr(module, "OriginalKubeletRouteHandoff", TESTHandoff)
    monkeypatch.setattr(
        module, "OriginalKubeletManager", lambda *a, **k: pytest.fail("frontend published")
    )
    with pytest.raises((OSError, ValueError, KeyboardInterrupt)):
        value.start(value.kubelet)
    assert value.fresh is value.manager is None and not value.start_attempted
    with pytest.raises(ValueError):
        value.close()
    # Real handle in this SAME original frame, not discovery from an old record.
    held = value.primary[1]
    monkeypatch.setattr(
        module, "restore", lambda path, current: events.append(current) or {"TEST": "restored"}
    )
    assert value.restore(held) == {"TEST": "restored"}
    assert events == ["handoff-closed", held]
    with pytest.raises(ValueError):
        value.close()  # Minimal rollback alone is not normal Ready or physical return.
    monkeypatch.setattr(module, "check_ready", lambda *args: {"TEST": "normal-ready"})
    value.restored_ready(object(), held)
    value.close()


def test_start_loss_retains_original_manager_and_never_restarts(driver, monkeypatch):
    value, _, _ = driver
    monkeypatch.setattr(module, "run", lambda *args, **kwargs: 0)
    value.activate()
    events = []

    class TESTHandoff:
        def __init__(self, *args):
            events.append("handoff")

        def bind(self, *args):
            events.append("bind")

        def current(self):
            events.append("current")

        def close(self):
            events.append("handoff-close")

    class TESTManager:
        def __init__(self, *args, **kwargs):
            events.append("manager")

        def start(self):
            events.append("start")
            raise OSError("TEST response lost")

        def observe(self):
            return False

        def stop(self):
            events.append("original-stop")
            return False

        def close(self):
            pytest.fail("live original discarded")

    monkeypatch.setattr(module, "OriginalKubeletRouteHandoff", TESTHandoff)
    monkeypatch.setattr(module, "OriginalKubeletManager", TESTManager)
    with pytest.raises(OSError):
        value.start(value.kubelet)
    assert events == ["handoff", "bind", "current", "handoff-close", "manager", "start"]
    original = value.manager
    with pytest.raises(ValueError):
        value.start(value.kubelet)
    with pytest.raises(ValueError):
        value.restore(value.kubelet)
    with pytest.raises(ValueError):
        value.close()
    assert value.manager is original and value.stop_frontend() is False


def test_uncertain_preface_write_does_not_repeat_start_and_allows_original_restore(
    driver, monkeypatch
):
    from gpu_platform_agent import runtime_kubelet_images

    original, _, construct = driver

    class TESTImage:
        state = "ready"
        parent_identity = original.custody.actor

        def current(self):
            pass

    class TESTHandoff:
        def __init__(self, *_):
            pass

        def bind(self, *_):
            pass

        def current(self):
            pass

        def close(self):
            pass

    monkeypatch.setattr(runtime_kubelet_images, "PreparedKubeletChild", TESTImage)
    owner = construct(image_child=TESTImage())
    monkeypatch.setattr(module, "run", lambda *_a, **_kw: 0)
    owner.activate()
    monkeypatch.setattr(module, "OriginalKubeletRouteHandoff", TESTHandoff)
    monkeypatch.setattr(
        module, "OriginalKubeletManager", lambda *_a, **_kw: pytest.fail("launched a manager")
    )
    held = owner.kubelet
    writes = []

    def partial_write(listener, kubelet):
        assert listener is owner.route_listener.socket and kubelet is held
        writes.append(kubelet.fd)
        raise OSError("TEST unknown transport write result")

    monkeypatch.setattr(module, "accept_startup_connection", partial_write)
    try:
        with pytest.raises(OSError, match="unknown transport write result"):
            owner.start(held)
        assert owner.start_attempted and owner.fresh is held and owner.manager is None
        with pytest.raises(ValueError):
            owner.start(held)
        assert writes == [held.fd]
        assert owner.stop_frontend()
        monkeypatch.setattr(owner, "observe_activation", lambda: {"original_process_exited": True})
        monkeypatch.setattr(module, "retire", lambda path: {"retired": path})
        assert owner.retire_unstarted_route() == {"retired": owner.route_directory}
        monkeypatch.setattr(module, "restore", lambda _path, held: {"restore": held.fd})
        assert owner.restore(held) == {"restore": held.fd}
    finally:
        monkeypatch.setattr(module, "check_ready", lambda *_args: {})
        owner.restored_ready(object(), held)
        owner.close()


@pytest.mark.parametrize("lost", [False, True])
def test_real_original_transition_handoff_and_minimal_restore(
    activation, tmp_path, monkeypatch, capfd, lost
):
    """Real /tmp route, original child TERM/exit, fresh pidfd + primary bind.

    TEST manager produces NO frontend/native effects; normal Bootstrap/Ready is
    TEST-only. Production handoff and minimal original rollback are unchanged.
    """
    case = activation
    with ExitStack() as stack:
        guard = custody(stack, case.value, case.write)
        owner = module.OriginalFirstKubelet(
            case.value,
            guard,
            kubelet=case.held,
            primary=case.primary,
            route_directory=case.directory,
            activation_file=str(tmp_path / "a.json"),
            publication_path=str(tmp_path / "p.sock"),
            child_inputs_file=str(tmp_path / "c.json"),
        )
        assert owner.activate() == 0
        capfd.readouterr()
        assert owner.observe_activation()["original_process_exited"]
        assert (case.host / route.LEAF).is_file()
        assert route.snapshot(case.host) == case.before
        with pytest.raises(ValueError):
            owner.start(case.held)  # Same old FD is never the fresh incarnation.
        assert not owner.start_attempted
        fresh_children = []

        def fresh():
            child = subprocess.Popen(
                [
                    sys.executable,
                    "-I",
                    "-B",
                    "-c",
                    "import sys;print('TEST',flush=True);sys.stdin.read()",
                ],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            fresh_children.append(child)
            assert child.stdout.readline() == b"TEST\n"
            return stack.enter_context(KernelProcessHandle(ShimIdentity.inspect_kernel(child.pid)))

        events = []

        class TESTManager:
            def __init__(self, value, custody, **kw):
                assert custody is guard and kw["primary"] is case.primary
                assert value["kubelet"]["identity"] == json.loads(
                    module.canonical(asdict(held.original))
                )
                events.append("constructed-after-real-handoff")

            def start(self):
                events.append("start-once")
                if lost:
                    raise OSError("TEST response loss")
                return {"TEST": "metadata-only", "native_ready": False}

            def observe(self):
                return True  # TEST manager has NO actual child/native producer.

            def close(self):
                events.append("closed-after-restoration")

        try:
            held = fresh()
            monkeypatch.setattr(module, "OriginalKubeletManager", TESTManager)
            if lost:
                with pytest.raises(OSError):
                    owner.start(held)
            else:
                assert owner.start(held)["native_ready"] is False
            assert owner.start_attempted and owner.fresh is held
            assert events == ["constructed-after-real-handoff", "start-once"]
            with pytest.raises(ValueError):
                owner.start(held)
            # Even current creator denial does not authorize automatic disposal
            # and must not prevent the existing minimal original rollback.
            with monkeypatch.context() as denied:
                denied.setattr(
                    guard, "current", lambda: pytest.fail("new-admission during restore")
                )
                restored = owner.restore(held)
            assert restored["direction"] == "restore" and restored["signal_intent_durable"]
            assert not (case.host / route.LEAF).exists()
            assert route.snapshot(case.host) == case.before
            assert fresh_children[0].wait(timeout=5) == -15
            from gpu_platform_agent.runtime_kubelet_transition import observe

            assert observe(case.directory, "restore", held.fd)["original_process_exited"]
            with pytest.raises(ValueError):
                owner.close()
            baseline = fresh()
            normal = object.__new__(bootstrap.OriginalGPUNodeBootstrap)
            normal.declared = case.value["startup"]["journal"]["host_bootstrap"]
            from types import SimpleNamespace

            normal.transport = SimpleNamespace(
                request=lambda *_: {
                    "kubeletconfig": {"containerRuntimeEndpoint": "unix:///TEST/original.sock"}
                }
            )
            assert owner.restored_ready(normal, baseline)["metadata_route_and_Ready_checked"]
            owner.close()
            assert events[-1] == "closed-after-restoration"
            baseline.inspect()
            case.primary[1].inspect()
            assert os.fstat(case.primary[0].fileno())
            assert Path(owner.activation_file).is_file()  # Immutable inputs retained.
        finally:
            for child in fresh_children:
                if child.poll() is None:
                    child.terminate()  # Exact own disposable TEST child only.
                child.wait(timeout=5)
                for pipe in (child.stdin, child.stdout, child.stderr):
                    pipe.close()
