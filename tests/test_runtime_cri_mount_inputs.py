"""Actual local image/kernel/first factory; mounts/creator/current are fixtures."""

import hashlib
import io
import json
import os
import select
import sys
import time
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest
import test_runtime_cri_control as control_f
import test_runtime_cri_first_create as f
import test_runtime_cri_genesis as g
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent import runtime_cri_mount_inputs as deferred
from gpu_platform_agent import runtime_cri_peer as peer
from gpu_platform_agent.runtime_allocation_head import RuntimeAllocationHeadReader
from gpu_platform_agent.runtime_cri import CRIInvocation
from gpu_platform_agent.runtime_cri_inputs import CRIInputsError
from gpu_platform_agent.runtime_handler import RuntimeHandlerError
from gpu_platform_agent.runtime_program import ServingProgram
from gpu_platform_agent.systemd_deadline import DeadlinePlan
from gpu_platform_evidence import canonical, digest, runtime_permissions
from gpu_platform_evidence import runtime_program_preparation as contract
from runtime_member_fixture import member_fixture

target = g.target
elf = g.elf
native_setup = g.native_setup
native_os = g.native_os
head = g.head
handler_setup = g.handler_setup
gpu_setup = g.gpu_setup
image_native = g.image_native
inputs = g.inputs
incoming = g.incoming
genesis = g.genesis
original_manager_children = f.original_manager_children


class ProgramFixture:
    """Explicit CENTRAL program/current fixture, not deployed API/authority."""

    def __init__(self, original, target, program):
        self.original, self.target, self.program = original, target, program
        self.calls, self.hook = [], lambda *_: None

    def open(self, request, timeout):
        if not request.full_url.endswith(contract.PATH):
            return self.original.open(request, timeout)
        query = json.loads(request.data)
        contract.request(query)
        self.calls.append(query)
        self.hook(query)
        value = {
            "profile": contract.PROFILE,
            "request_sha256": digest(query),
            "target_sha256": query["reference"]["target_sha256"],
            "deployment_id": str(uuid4()),
            "observed_at": self.original.clock().isoformat(),
            "draft": self.program.draft.model_dump(mode="json"),
            "program_intent_sha256": self.program.intent_sha256(self.target),
            "program_options_sha256": self.program.options_sha256,
            "permission_current": True,
            "ownership_current": True,
            **runtime_permissions.CEILING,
        }
        return io.BytesIO(canonical(contract.response(value, query)))


@pytest.fixture
def planned(genesis, image_native):
    target, handoff, factory, _, _, policy, values = genesis
    directory = Path(handoff["directory"])
    root = directory / "rootfs"
    Path(handoff["image"].root).rename(root)
    path = directory / "config.json"
    body = json.loads(path.read_bytes())
    body["root"]["path"] = "rootfs"
    path.write_bytes(canonical(body))  # TEST original creator, not product rewriting.
    handoff["expected_spec_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    final = replace(target, spec_sha256=handoff["expected_spec_sha256"])
    old_head = factory["head_reader"]
    factory["head_reader"] = RuntimeAllocationHeadReader(
        old_head.box,
        old_head.remote,
        final,
        registration_sha256=old_head.registration_sha256,
        session_id=old_head.session_id,
        max_age=old_head.max_age,
        clock=old_head.clock,
        pending=True,
    )
    factory["os_reader"].plan = DeadlinePlan(final, handoff["anchor_sha256"])
    program = handoff.pop("program")
    handoff.pop("image")
    source = ProgramFixture(policy, target, program)
    factory["permission_remote"].transport.http = source
    state = values[3]
    # Explicit provider fixture; pending/final target are the SAME original scope.
    factory["current_reader"] = lambda t, _op: replace(state[0], target_sha256=t.sha256)
    args = dict(
        remote=factory["permission_remote"],
        creation_lease=factory["creation_lease"],
        current_reader=factory["current_reader"],
        clock=factory["clock"],
        runtime_environment=json.loads(program.runtime_environment_json),
        archive=str(image_native[-1]),
        bundle=str(directory),
        bundle_pin=handoff["directory_pin"],
    )
    pending = directory.with_name("pending-original-root")
    root.rename(pending)  # Model pre-mount, NEVER actual mount/allocation evidence.
    plan = deferred.capture(target, **args)
    assert not root.exists() and len(source.calls) == 1
    return genesis, plan, root, pending, source, state, args


def mount(planned):
    planned[3].rename(planned[2])  # Only exact TEST-owned tree, not a system mount.


@pytest.mark.parametrize("stage", ["after-capture", "program-IO", "pre-claim", "post-claim"])
def test_same_member_graph_is_rechecked_through_first_factory_not_adopted(planned, stage):
    genesis, _, _, _, source, _, args = planned
    graph, receipt, objects, _ = member_fixture(genesis[0])
    graph.accept(receipt)
    plan = deferred.capture(genesis[0], membership=graph, **args)
    pod = objects["/api/v1/namespaces/" + receipt["pod_namespace"] + "/pods/original-pod"]
    claim = Path(genesis[1]["directory"], "initial-custody.json")
    changed = []

    def replace_pod(_):
        if stage == "post-claim" and not claim.exists():
            return
        pod["metadata"]["uid"] = "22222222-2222-4222-8222-222222222222"
        changed.append(True)

    with f.child(genesis) as (pid, prefix):
        a = f.first(genesis, prefix, input_plan=plan)
        mount(planned)
        if stage == "after-capture":
            replace_pod(None)
        elif stage == "program-IO":
            source.hook = replace_pod
        else:
            source.original.hook = replace_pod
        try:
            with (
                pytest.raises(peer.CRIPeerError),
                f.scope(a, pid, CRIInvocation.parse(f.argv(genesis))),
            ):
                pytest.fail("stale member reached first factory")
            assert changed and a.started and a.node is None
            if stage == "post-claim":
                assert claim.exists()
                assert (genesis[2]["journal_directory"] / "boundary.sqlite3").exists()
                original = claim.read_bytes()
            else:
                f.unclaimed(genesis)
                original = None
            pod["metadata"]["uid"] = receipt["pod_uid"]
            source.hook = source.original.hook = lambda *_: None
            with (
                pytest.raises(peer.CRIPeerError),
                f.scope(a, pid, CRIInvocation.parse(f.argv(genesis))),
            ):
                pytest.fail("failed genesis was retried after identity returned")
            assert (claim.read_bytes() if claim.exists() else None) == original
        finally:
            f.finish(a)


def test_owned_state_uses_original_journal_not_creation_graph_after_pod_404(planned):
    genesis, _, _, _, _, _, args = planned
    graph, receipt, objects, _ = member_fixture(genesis[0])
    graph.accept(receipt)
    plan = deferred.capture(genesis[0], membership=graph, **args)
    with f.child(genesis) as (pid, prefix):
        a = f.first(genesis, prefix, input_plan=plan)
        mount(planned)
        try:
            with f.scope(a, pid, CRIInvocation.parse(f.argv(genesis))) as (handler, current):
                current()
            history = canonical(handler.authority.journal.state())
            del objects["/api/v1/namespaces/" + receipt["pod_namespace"] + "/pods/original-pod"]
            with pytest.raises(ValueError):
                graph.current()
            state = f.argv(genesis, "state")
            with f.child(genesis, args=state) as (state_pid, _):
                with f.scope(a, state_pid, CRIInvocation.parse(state)) as (same, current):
                    assert same is handler
                    current()
            assert canonical(handler.authority.journal.state()) == history
            assert genesis[5].calls[-1]["phase"] == "Owned"
        finally:
            f.finish(a)


def test_deferred_member_graph_cannot_be_removed_or_replaced(planned):
    graph, receipt, _, _ = member_fixture(planned[0][0])
    graph.accept(receipt)
    plan = deferred.capture(planned[0][0], membership=graph, **planned[-1])
    for substitute in (None, lambda: True, member_fixture(planned[0][0])[0]):
        with pytest.raises(CRIInputsError):
            replace(plan, membership=substitute).admission_current()


def test_original_mount_then_authenticated_first_factory_retains_same_program_image(planned):
    genesis, plan, root, _, source, _, _ = planned
    assert repr(plan) == "DeferredCRIInputs()" and not root.exists()
    with f.child(genesis) as (pid, prefix):
        a = f.first(genesis, prefix, input_plan=plan)
        try:
            assert not root.exists() and not a.started
            f.unclaimed(genesis)
            mount(planned)
            with f.scope(a, pid, CRIInvocation.parse(f.argv(genesis))) as (handler, current):
                assert handler.native.gpu_spec.program == plan.program
                assert handler.native.gpu_spec.image.root == str(root)
                assert handler.authority.journal.state()["sequence"] == 0
                with pytest.raises(RuntimeHandlerError):
                    handler.invoke("create")  # NOT allocation/head/OS/GPU authority.
                current()
            raw = bootstrap.load(str(genesis[2]["journal_directory"]), a.receipt)[0]
            assert bootstrap.shim_identity(raw) == a.original
            assert len(source.calls) == 3  # capture + original materialization's 2 fresh reads.
            with f.scope(a, pid, CRIInvocation.parse(f.argv(genesis))) as (same, current):
                assert same is handler
                current()
            assert len(source.calls) == 3  # Owned calls never re-prepare/mount.
        finally:
            f.finish(a)


@pytest.mark.parametrize("bad", ["uid", "cid", "parent", "argv", "plan"])
def test_foreign_caller_cannot_materialize_or_harden_original_root(planned, bad):
    genesis, plan, _, _, source, _, _ = planned
    with f.child(genesis) as (pid, prefix):
        a = f.first(genesis, prefix, input_plan=plan)
        identity = pid, os.getuid(), os.getgid()
        call = CRIInvocation.parse(f.argv(genesis))
        if bad == "uid":
            identity = pid, os.getuid() + 1, os.getgid()
        elif bad == "cid":
            call = CRIInvocation.parse([*f.argv(genesis)[:-1], "f" * 64])
        elif bad == "parent":
            identity = genesis[4].pid, os.getuid(), os.getgid()
        elif bad == "argv":
            call = CRIInvocation.parse(f.argv(genesis, "state"))
        else:
            a.input_plan = None
        before = Path(genesis[1]["directory"], "config.json").stat().st_mode
        try:
            with pytest.raises(peer.CRIPeerError), f.scope(a, pid, call, identity=identity):
                pytest.fail("untrusted caller selected materialization")
            assert len(source.calls) == 1 and not a.started
            assert Path(genesis[1]["directory"], "config.json").stat().st_mode == before
            f.unclaimed(genesis)
        finally:
            f.finish(a)


@pytest.mark.parametrize("loss", ["not-mounted", "image", "archive", "central", "current", "claim"])
def test_mount_input_loss_never_claims_and_same_first_attempt_cannot_retry(planned, loss):
    genesis, plan, root, _, source, state, _ = planned
    with f.child(genesis) as (pid, prefix):
        a = f.first(genesis, prefix, input_plan=plan)
        if loss != "not-mounted":
            mount(planned)
        if loss == "image":
            (root / "bin/program").write_bytes(b"not original image")
        elif loss == "archive":
            Path(plan.archive).write_bytes(b"different original archive")
        elif loss == "central":
            source.hook = lambda _: (_ for _ in ()).throw(ValueError("private rejection"))
        elif loss == "current":
            state[0] = replace(state[0], permission_current=False)
        elif loss == "claim":
            Path(plan.bundle, "initial-custody.json").write_bytes(b"retained claim")
        try:
            with (
                pytest.raises(peer.CRIPeerError),
                f.scope(a, pid, CRIInvocation.parse(f.argv(genesis))),
            ):
                pytest.fail("lost input claimed execution")
            assert a.started and a.node is None
            assert not genesis[2]["journal_directory"].exists()
            if loss != "claim":
                f.unclaimed(genesis)
            else:
                assert Path(plan.bundle, "initial-custody.json").read_bytes() == b"retained claim"
            with (
                pytest.raises(peer.CRIPeerError),
                f.scope(a, pid, CRIInvocation.parse(f.argv(genesis))),
            ):
                pytest.fail("same first attempt retried")
        finally:
            f.finish(a)


@pytest.mark.parametrize(
    "loss", ["child", "image", "archive", "permission", "plan", "program", "view"]
)
def test_original_peer_and_image_are_rechecked_across_materialization_IO(
    planned, loss, monkeypatch
):
    genesis, plan, root, _, source, state, _ = planned
    with f.child(genesis) as (pid, prefix):
        a = f.first(genesis, prefix, input_plan=plan)
        mount(planned)

        def mutate(_):
            if loss == "child":
                os.kill(pid, 9)  # Exact disposable TEST child.
            elif loss == "image":
                (root / "bin/program").write_bytes(b"changed image")
            elif loss == "archive":
                Path(plan.archive).write_bytes(b"changed archive")
            elif loss == "permission":
                state[0] = replace(state[0], permission_current=False)
            elif loss == "program":
                draft = source.program.draft
                draft = draft.model_copy(
                    update={
                        "options": draft.options.model_copy(
                            update={"worker_argv": ["different original worker"]}
                        )
                    }
                )
                source.program = ServingProgram.prepare(
                    plan.target,
                    draft,
                    options_sha256=digest(draft.options.model_dump(mode="json")),
                    runtime_environment=json.loads(source.program.runtime_environment_json),
                )
            elif loss == "view":
                original = deferred.os.stat

                def wrong_view(path, *args, **kwargs):
                    if path == "/proc/thread-self/ns/mnt":
                        return SimpleNamespace(st_dev=0, st_ino=0)
                    return original(path, *args, **kwargs)

                monkeypatch.setattr(deferred.os, "stat", wrong_view)
            else:
                a.input_plan = None

        source.hook = mutate
        try:
            with (
                pytest.raises(peer.CRIPeerError),
                f.scope(a, pid, CRIInvocation.parse(f.argv(genesis))),
            ):
                pytest.fail("IO preserved stale caller/image")
            f.unclaimed(genesis)
            assert a.started and a.node is None
        finally:
            f.finish(a)


@pytest.mark.parametrize("bad", ["no-class", "no-lease", "no-remote", "spec", "claim", "pin"])
def test_capture_has_no_sandbox_legacy_warm_or_default_provider_fallback(planned, bad):
    genesis, plan, _, _, source, _, original = planned
    kwargs = dict(original)
    target = plan.target
    if bad == "no-class":
        target = replace(target, binding=target.binding.model_copy(update={"runtime_class": None}))
    elif bad == "no-lease":
        kwargs["creation_lease"] = None
    elif bad == "no-remote":
        kwargs["remote"] = lambda *_: True
    elif bad == "spec":
        target = replace(target, spec_sha256="a" * 64)
    elif bad == "claim":
        Path(plan.bundle, "initial-custody.json").write_bytes(b"retained original claim")
    else:
        kwargs["bundle_pin"] = replace(kwargs["bundle_pin"], inode=1)
    with pytest.raises(CRIInputsError):
        deferred.capture(target, **kwargs)
    assert len(source.calls) == 1 and not genesis[2]["journal_directory"].exists()
    if bad == "claim":
        assert Path(plan.bundle, "initial-custody.json").read_bytes() == b"retained original claim"


def test_original_archive_loss_during_capture_is_not_adopted(planned):
    genesis, plan, _, _, source, _, kwargs = planned
    source.hook = lambda _: Path(plan.archive).write_bytes(b"replaced archive during central IO")
    with pytest.raises(CRIInputsError):
        deferred.capture(plan.target, **kwargs)
    f.unclaimed(genesis)


def test_pinned_upstream_mount_order_is_not_daemon_activation_or_precreate_tree_ready():
    repo = Path(__file__).resolve().parents[1]
    cache = Path(
        os.environ.get(
            "GPU_PLATFORM_NATIVE_GO_MODCACHE", str(repo / ".local/runtime-native-go-mod")
        )
    )
    upstream = cache / "github.com/containerd/containerd/v2@v2.2.3"
    manager = (upstream / "core/runtime/v2/task_manager.go").read_bytes()
    assert (
        hashlib.sha256(manager).hexdigest()
        == "487e2f78b4ae51b0163f35e48d006e7a889b4a6d3ea86e1bcf8530b5a25a3f35"
    )
    positions = [
        manager.index(s)
        for s in [
            b"bundle, err := NewBundle",
            b"m.mounts.Activate(",
            b"opts.Rootfs = ai.System",
            b"m.manager.Start(",
            b"shimTask.Create(ctx, opts)",
        ]
    ]
    assert positions == sorted(positions)
    task = (upstream / "cmd/containerd-shim-runc-v2/task/service.go").read_bytes()
    create = task[task.index(b"func (s *service) Create(") : task.index(b"// Start a process")]
    assert create.index(b"s.mu.Lock()") < create.index(b"runc.NewContainer(")
    container = (upstream / "cmd/containerd-shim-runc-v2/runc/container.go").read_bytes()
    positions = [
        container.index(s)
        for s in [
            b"func NewContainer(",
            b"mount.All(mounts, rootfs)",
            b"p, err := newInit(",
            b"p.Create(ctx, config)",
        ]
    ]
    assert positions == sorted(positions)


@pytest.mark.parametrize(
    "bad", ["lease", "reader", "remote", "clock", "program", "image", "target"]
)
def test_installation_plan_cannot_be_rebound_to_other_factory_or_shadow_inputs(planned, bad):
    genesis, plan, _, _, _, _, _ = planned
    target, handoff, factory, origin, *_ = genesis
    handoff, factory = dict(handoff), dict(factory)
    if bad in {"lease", "reader", "remote", "clock"}:
        name = {
            "lease": "creation_lease",
            "reader": "current_reader",
            "remote": "permission_remote",
            "clock": "clock",
        }[bad]
        factory[name] = lambda *_: True
    elif bad in {"program", "image"}:
        handoff[bad] = plan.program
    else:
        target = replace(target)
    with pytest.raises(peer.CRIPeerError):
        peer.CRIFirstCreateAuthorizer(
            origin,
            origin.identity.executable_sha256,
            ("/fixture",),
            target=target,
            handoff=handoff,
            factory=factory,
            input_plan=plan,
        )
    f.unclaimed(genesis)


def test_plan_requires_held_authenticated_scope_not_truthy_callback(planned):
    genesis, plan, _, _, source, _, _ = planned
    mount(planned)
    with pytest.raises(CRIInputsError, match="^RuntimeCRIInputsRejected$"):
        plan.materialize(lambda: None)
    assert len(source.calls) == 1
    f.unclaimed(genesis)


def test_32_first_competitors_share_one_original_materialization_and_claim(planned):
    genesis, plan, _, _, source, _, _ = planned
    with f.child(genesis) as (pid, prefix):
        a = f.first(genesis, prefix, input_plan=plan)
        mount(planned)

        def run(_):
            with f.scope(a, pid, CRIInvocation.parse(f.argv(genesis))) as (handler, current):
                current()
                return handler

        try:
            with ThreadPoolExecutor(max_workers=16) as pool:
                values = list(pool.map(run, range(32)))
            assert all(h is a.node.handler for h in values)
            assert (
                len(source.calls) == 3 and a.node.handler.authority.journal.state()["sequence"] == 0
            )
        finally:
            f.finish(a)


oracle = control_f.oracle


@pytest.mark.parametrize("replay", [False, True])
def test_Go_precreate_returns_before_root_then_same_owner_materializes_after_mount(
    incoming, image_native, tmp_path, monkeypatch, oracle, replay
):
    # Same official ABI/compiler/Go->Python/kernel path. Root arrival is an
    # explicit filesystem fixture, not actual containerd mount/GPU evidence.
    with monkeypatch.context() as patch:
        control_f.original_go_manager.__wrapped__(oracle, patch)
        manager = g.genesis.__wrapped__(incoming, tmp_path, patch)
        genesis = next(manager)
        try:
            values = planned.__wrapped__(genesis, image_native)
            _, plan, root, _, source, _, _ = values
            with control_f.installed(genesis, group_origin=genesis[3], input_plan=plan) as (
                server,
                listener,
                path,
                receipt,
            ):
                with ThreadPoolExecutor(max_workers=1) as pool:
                    control_f.command(genesis[4], operation="control", path=path)
                    channel, _ = listener.accept()
                    with channel:
                        task = pool.submit(server.handle, channel)
                        try:
                            control_f.state(genesis[4], "prepared")
                            assert not root.exists() and not server.first.started
                            assert server.first.node is None and len(source.calls) == 1
                            mount(values)
                            control_f.dispatch(genesis, receipt)
                            until = time.monotonic() + 65  # TEST response observation only.
                            while server.owner.completed < 1:
                                assert time.monotonic() < until
                                select.select([], [], [], 0.005)
                            assert server.first.node is not None and server.owner.rejected == 1
                            assert len(source.calls) == 3
                        finally:
                            # A failed TEST observation must still finish this
                            # original control before ThreadPoolExecutor joins.
                            # No deadline extension, native cancellation or
                            # inference of physical return/accounting authority.
                            observation_failure = sys.exception()
                            control_f.command(genesis[4], operation="finish")
                            try:
                                task.result(timeout=65)
                            except (control_f.control.CRIControlError, TimeoutError) as error:
                                if observation_failure is None:
                                    raise
                                observation_failure.add_note(
                                    (
                                        "TEST cleanup: original control drain observation expired; "
                                        if isinstance(error, TimeoutError)
                                        else "TEST cleanup: original control rejected Finish; "
                                    )
                                    + "no successful native or physical return inferred"
                                )
                            else:
                                control_f.state(genesis[4], "finished")
                    original = server.first
                    history = original.node.handler.authority.journal.bundle()
                    if replay:
                        import socket

                        from gpu_platform_agent.runtime_cri_control import CRIControlError

                        with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as client:
                            client.connect(path)
                            again, _ = listener.accept()
                            with again, pytest.raises(CRIControlError):
                                server.handle(again)
                    assert server.first is original and server.thread.is_alive()
                    assert original.node.handler.authority.journal.bundle() == history
                    assert len(source.calls) == 3
        finally:
            manager.close()


@pytest.mark.parametrize("after_dispatch", [False, True])
def test_Go_precreate_failed_observation_finishes_original_control(
    incoming, image_native, tmp_path, monkeypatch, oracle, after_dispatch
):
    class ObservationFailure(Exception):
        pass

    dispatched, finished = [], []
    original_dispatch, original_command = control_f.dispatch, control_f.command

    def dispatch(*args):
        if after_dispatch:
            original_dispatch(*args)
            dispatched.append(True)
        raise ObservationFailure("TEST observation failed")

    def command(process, **value):
        result = original_command(process, **value)
        if value["operation"] == "finish":
            finished.append(process)
        return result

    monkeypatch.setattr(control_f, "dispatch", dispatch)
    monkeypatch.setattr(control_f, "command", command)
    with pytest.raises(ObservationFailure, match="TEST observation failed") as failure:
        test_Go_precreate_returns_before_root_then_same_owner_materializes_after_mount(
            incoming, image_native, tmp_path, monkeypatch, oracle, False
        )
    assert dispatched == ([True] if after_dispatch else [])
    assert len(finished) == 1 and finished[0].returncode == 0
    assert finished[0].stdin.closed and finished[0].stdout.closed
    assert all(
        note
        in (
            "TEST cleanup: original control rejected Finish; "
            "no successful native or physical return inferred",
            "TEST cleanup: original control drain observation expired; "
            "no successful native or physical return inferred",
        )
        for note in getattr(failure.value, "__notes__", ())
    )


def test_Go_precreate_TEST_drain_timeout_preserves_primary_and_original_cleanup(
    incoming, image_native, tmp_path, monkeypatch, oracle
):
    original_result = Future.result
    primary = []

    def unavailable(self, *args, **kwargs):
        if kwargs.get("timeout") == 65 and not primary:
            primary.append(sys.exception())
            raise TimeoutError("TEST private observation context must not escape")
        return original_result(self, *args, **kwargs)

    monkeypatch.setattr(Future, "result", unavailable)
    test_Go_precreate_failed_observation_finishes_original_control(
        incoming, image_native, tmp_path, monkeypatch, oracle, True
    )
    assert len(primary) == 1 and primary[0].args == ("TEST observation failed",)
    assert getattr(primary[0], "__notes__", ()) == [
        "TEST cleanup: original control drain observation expired; "
        "no successful native or physical return inferred"
    ]
