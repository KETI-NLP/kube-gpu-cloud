"""Real private /tmp S1 bytes; TEST bootstrap/kernel declarations, no host effects."""

import ast
import copy
import hashlib
import inspect
import io
import json
import os
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
from threading import Barrier
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_first_bootstrap_journal as module
from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
from gpu_platform_agent.runtime_gpu_host_runtime import _journal_inputs
from gpu_platform_agent.scoped_runc import DirectoryPin
from test_runtime_gpu_host_bootstrap import inputs, plan
from test_runtime_kubelet_images import image_inputs as image_inputs

from scripts import runtime_original_native_frame as native


def case(tmp_path):
    value = inputs(tmp_path)
    parent = tmp_path / "original-parent"
    parent.mkdir(mode=0o700)
    value["journal"]["directory"] = str(parent / value["journal"]["attempt_id"])
    return value, parent, DirectoryPin.capture(str(parent))


def test_actual_frame_passes_original_prepared_reader_not_a_serialized_pin():
    tree = ast.parse(inspect.getsource(native._main))
    calls = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "Driver"
    ]
    assert len(calls) == 1
    values = [kw.value for kw in calls[0].keywords if kw.arg == "original_s1"]
    assert len(values) == 1 and ast.unparse(values[0]) == "bootstrap_journal.reader"


@pytest.mark.parametrize("flags", [None, (False, False), (True, False), (True, True)])
def test_native_closure_keeps_prepared_S1_distinct_from_runtime_attempts(tmp_path, flags):
    # Execute the actual terminal emitter, not the privileged native frame.
    # Driver/FD/namespace declarations are TEST only; the S1 bytes are real local files.
    value, parent, pin = case(tmp_path)
    original = module.FirstBootstrapJournal(value, pin, lambda: None)
    original.close()
    directory = parent / value["journal"]["attempt_id"]
    before = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in directory.iterdir()}
    assert "s1-install.sqlite" in before
    driver = (
        None
        if flags is None
        else SimpleNamespace(activation_attempted=flags[0], start_attempted=flags[1])
    )
    main = ast.parse(inspect.getsource(native._main)).body[0]
    emission = main.body[-1]
    assert isinstance(emission, ast.Expr) and isinstance(emission.value, ast.Call)
    assert isinstance(emission.value.func, ast.Name) and emission.value.func.id == "print"
    output = io.StringIO()
    with redirect_stdout(output):
        eval(
            compile(ast.Expression(emission.value), "<actual-terminal-emitter-TEST>", "eval"),
            {"json": json, "driver": driver, "restored": False},
        )
    record = json.loads(output.getvalue())
    assert record["event"] == "NativeExecutionCredentialsClosed"
    assert record["no_S1_or_GPU_effects"] is False
    assert record["bootstrap_journal_prepared"] is True
    assert record["no_runtime_attempt"] is (flags is None or not flags[0])
    assert record["authority"] is False
    assert record["native_root_preserved"] is True
    assert record["normal_route_restoration_checked"] is False
    assert {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in directory.iterdir()
    } == before
    with pytest.raises(FileExistsError):
        module.FirstBootstrapJournal(value, pin, lambda: None)
    assert {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in directory.iterdir()
    } == before


def test_exclusive_pre_admission_metadata_uses_existing_S1_without_authority(tmp_path):
    value, parent, pin = case(tmp_path)
    calls = []
    original = module.FirstBootstrapJournal(value, pin, lambda: calls.append("current"))
    receipt = original.receipt()
    assert receipt["contract"] == module.PROFILE and len(calls) >= 5
    assert not receipt["runtime_attempted"]
    assert not receipt["allocation_fence_release_accounting_authority"]
    directory = parent / value["journal"]["attempt_id"]
    assert directory.stat().st_mode == 0o40700
    assert original.reader.read_only
    assert original.current(require_empty=True)["operations"] == {}
    with pytest.raises(FileExistsError):
        module.FirstBootstrapJournal(value, pin, lambda: None)
    original.close()
    reader = S1InstallJournal(**_journal_inputs(value), read_only=True)
    assert reader.host_read()["event_head"] == receipt["event_head"]
    reader.close()
    assert directory.is_dir()  # Closing own reader does not erase durable history.
    with pytest.raises(ValueError):
        original.current()


def test_later_same_header_history_is_readable_but_not_empty_checkpoint(tmp_path):
    value, _, pin = case(tmp_path)
    original = module.FirstBootstrapJournal(value, pin, lambda: None)
    head = original.receipt()["event_head"]
    writer = S1InstallJournal(**_journal_inputs(value))
    writer.begin_host_install(plan(writer).record(), "parent")  # TEST intent, no host effect.
    writer.close()
    assert original.current()["event_head"] != head
    with pytest.raises(ValueError):
        original.current(require_empty=True)
    with pytest.raises(ValueError):
        original.receipt()
    original.close()


@pytest.mark.parametrize("response", [True, False, {}, {"ready": True}])
def test_cached_permission_is_not_original_current_callback(tmp_path, response):
    value, parent, pin = case(tmp_path)
    with pytest.raises(ValueError):
        module.FirstBootstrapJournal(value, pin, lambda: response)
    assert list(parent.iterdir()) == []


@pytest.mark.parametrize("existing", ["directory", "file", "symlink"])
def test_existing_partial_or_foreign_attempt_never_adopted(tmp_path, existing):
    value, parent, pin = case(tmp_path)
    leaf = parent / value["journal"]["attempt_id"]
    if existing == "directory":
        leaf.mkdir(mode=0o700)
    elif existing == "file":
        leaf.touch(mode=0o600)
    else:
        leaf.symlink_to(tmp_path / "install", target_is_directory=True)
    before = leaf.lstat()
    with pytest.raises(FileExistsError):
        module.FirstBootstrapJournal(value, pin, lambda: None)
    assert leaf.lstat() == before
    assert not (leaf / "s1-install.sqlite").exists()


def test_original_loss_after_exclusive_mkdir_preserves_partial_and_refuses_restart(tmp_path):
    value, parent, pin = case(tmp_path)
    calls = []

    def current():
        calls.append(1)
        if len(calls) == 2:
            raise ValueError("TEST-original-lost")

    with pytest.raises(ValueError, match="TEST-original-lost"):
        module.FirstBootstrapJournal(value, pin, current)
    leaf = parent / value["journal"]["attempt_id"]
    assert leaf.is_dir() and list(leaf.iterdir()) == []
    with pytest.raises(FileExistsError):
        module.FirstBootstrapJournal(value, pin, lambda: None)
    assert list(leaf.iterdir()) == []


def test_reader_creation_failure_preserves_existing_engine_bytes(tmp_path, monkeypatch):
    value, parent, pin = case(tmp_path)
    real = module.S1InstallJournal

    def store(**kw):
        if kw.get("read_only"):
            raise ValueError("TEST-reader-failure")
        return real(**kw)

    monkeypatch.setattr(module, "S1InstallJournal", store)
    with pytest.raises(ValueError, match="TEST-reader-failure"):
        module.FirstBootstrapJournal(value, pin, lambda: None)
    assert (parent / value["journal"]["attempt_id"] / "s1-install.sqlite").is_file()
    with pytest.raises(FileExistsError):
        module.FirstBootstrapJournal(value, pin, lambda: None)


@pytest.mark.parametrize(
    "fault", ["parent", "child", "args", "callback", "cached-none", "pid", "thread"]
)
def test_retained_reader_denies_identity_changes_without_repair(tmp_path, fault):
    value, parent, pin = case(tmp_path)
    original = module.FirstBootstrapJournal(value, pin, lambda: None)
    if fault == "parent":
        parent.rename(tmp_path / "preserved-parent")
        parent.mkdir(mode=0o700)
    if fault == "child":
        leaf = parent / value["journal"]["attempt_id"]
        leaf.rename(parent / "preserved-attempt")
        leaf.mkdir(mode=0o700)
    if fault == "args":
        original.args["attempt_id"] = "foreign"
    if fault == "callback":
        original.current_originals = lambda: True
    if fault == "cached-none":
        original.current_originals = lambda: None
    if fault == "pid":
        original.pid += 1
    if fault == "thread":
        original.tid += 1
    with pytest.raises((ValueError, OSError)):
        original.current()
    original.pid = os.getpid()
    original.close()


def test_competing_first_attempts_have_one_exclusive_winner(tmp_path):
    value, _, pin = case(tmp_path)
    barrier = Barrier(2)

    def attempt():
        barrier.wait()
        try:
            original = module.FirstBootstrapJournal(copy.deepcopy(value), pin, lambda: None)
        except FileExistsError:
            return "preserved-existing"
        try:
            assert original.current(require_empty=True)["operations"] == {}
            return "prepared"
        finally:
            original.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(lambda _: attempt(), range(2))) == ["prepared", "preserved-existing"]


def test_parent_changed_during_original_check_is_rejected_before_header(tmp_path):
    value, parent, pin = case(tmp_path)
    calls = []

    def current():
        calls.append(1)
        if len(calls) == 2:
            parent.rename(tmp_path / "preserved-parent")
            parent.mkdir(mode=0o700)

    with pytest.raises(ValueError):
        module.FirstBootstrapJournal(value, pin, current)
    assert not list(parent.iterdir())
    assert not list((tmp_path / "preserved-parent").glob("*/s1-install.sqlite"))


def test_seal_once_and_replay_only_with_the_original_live_journal(tmp_path):
    value, _, pin = case(tmp_path)
    journal = module.FirstBootstrapJournal(value, pin, lambda: None)
    try:
        with pytest.raises(ValueError):
            journal.read_first_ready()
        originals = dict(
            startup=value,
            bootstrap_journal=journal.receipt(),
            original_route_prepared_before_reserve=True,
            original_child_images_prepared_before_reserve=True,
        )
        for altered in (
            dict(startup=value | {"profile": "different"}),
            dict(bootstrap_journal={}),
            dict(original_child_images_prepared_before_reserve=False),
        ):
            with pytest.raises(ValueError):
                journal.first_ready(originals | altered)
        wire = journal.first_ready(originals)
        report = json.loads(wire)
        assert wire.endswith(b"\n") and report["originals"] == originals
        assert report["originals_sha256"] == module.digest(originals)
        assert report["physical_or_settlement_authority"] is False
        with pytest.raises(ValueError):
            journal.first_ready(originals)
        originals.clear()
        assert journal.read_first_ready() == wire
        with ThreadPoolExecutor(max_workers=1) as pool, pytest.raises(ValueError):
            pool.submit(journal.read_first_ready).result()
    finally:
        journal.close()
    with pytest.raises(ValueError):
        journal.read_first_ready()


def test_preparation_owner_receives_only_journal_and_pins_image_evidence(tmp_path):
    startup, parent, pin = case(tmp_path)
    measurements = {"application": "test-application", "sandbox": "test-sandbox"}
    binding = {"request_sha256": "a" * 64, "images_sha256": module.digest(measurements)}
    first = module.FirstBootstrapJournal.for_preparation
    with pytest.raises(ValueError):
        first(
            startup["journal"],
            module.digest(startup),
            pin,
            lambda: None,
            node_preparation=binding | {"images_sha256": "invalid"},
        )
    assert not list(parent.iterdir())
    owner = first(
        startup["journal"], module.digest(startup), pin, lambda: None, node_preparation=binding
    )
    try:
        assert "bootstrap_credentials" not in owner.args
        original = dict(
            startup=startup,
            bootstrap_journal=owner.receipt(),
            node_preparation=dict(binding),
            prepared_images=measurements,
            original_route_prepared_before_reserve=True,
            original_child_images_prepared_before_reserve=True,
        )
        for changed in (
            {"prepared_images": {}},
            {"node_preparation": binding | {"request_sha256": "b" * 64}},
            {"startup": startup | {"execution": {}}},
        ):
            with pytest.raises(ValueError):
                owner.first_ready(original | changed)
        wire = owner.first_ready(original)
        assert wire == owner.read_first_ready() == owner.read_first_ready()
        with pytest.raises(FileExistsError):
            first(
                startup["journal"],
                module.digest(startup),
                pin,
                lambda: None,
                node_preparation=binding,
            )
    finally:
        owner.close()


def test_committed_node_start_opens_only_its_journal_and_replays_while_live(tmp_path, image_inputs):
    from datetime import UTC, datetime, timedelta
    from uuid import uuid4

    from gpu_platform_agent.runtime_node_image_session import prepare_reviewed_start
    from gpu_platform_agent.runtime_prepared_images import PreparedExecutionImages

    startup, parent, pin = case(tmp_path)
    journal = startup["journal"]
    target = journal["host_bootstrap"]["target"]
    now = datetime.now(UTC)
    end = now + timedelta(minutes=1)
    start = dict(
        state="StartInputVerified",
        session_opened=False,
        attempt_id=journal["attempt_id"],
        request_uid=str(uuid4()),
        review_uid=str(uuid4()),
        valid_until=end.isoformat(),
    )
    prep = dict(
        runtime_class_uid=str(uuid4()),
        handler="test",
        issued_at=now.isoformat(),
        expires_at=end.isoformat(),
        attempt_id=start["attempt_id"],
        system_pod_create=False,
    )
    report = dict(
        deployment_id=str(uuid4()),
        scope_id=str(uuid4()),
        node=target["node"],
        node_uid=target["node_uid"],
        boot_id=target["boot_id"],
        cluster_uid=target["cluster_uid"],
        architecture="amd64",
        workload_namespace_uid=target["trial_namespace_uid"],
        service_account_uid=str(uuid4()),
        service_account="system:serviceaccount:ns:node",
        reporter_pod_uid=str(uuid4()),
        preparation=prep,
        start_input=start,
    )
    db = tmp_path / "preparation.db"
    live = dict(report)

    def clock():
        return now

    def current_report():
        return live

    req = prepare_reviewed_start(db, image_inputs, report, clock, current_report)
    args = dict(
        database=db,
        request=req,
        deployment_id=report["deployment_id"],
        scope_id=report["scope_id"],
        clock=clock,
        current_report=current_report,
    )

    def open_owner(**changes):
        return module.FirstBootstrapJournal.for_reviewed_node(
            journal, module.digest(startup), pin, lambda: None, **(args | changes)
        )

    with pytest.raises(ValueError):
        open_owner(scope_id=str(uuid4()))
    live["reporter_pod_uid"] = str(uuid4())
    with pytest.raises(ValueError):
        open_owner()
    assert not list(parent.iterdir())
    live.update(report)
    owner = open_owner()
    try:
        with pytest.raises(FileExistsError):
            open_owner()
        originals = dict(
            startup=startup,
            bootstrap_journal=owner.receipt(),
            original_route_prepared_before_reserve=True,
            original_child_images_prepared_before_reserve=True,
            prepared_images=PreparedExecutionImages(image_inputs).measurements(),
            node_preparation={
                "request_sha256": module.digest(req),
                "images_sha256": req["prepared_images_sha256"],
            },
        )
        wire = owner.first_ready(originals)
        assert owner.read_first_ready() == wire == owner.read_first_ready()
        live["service_account_uid"] = str(uuid4())
        with pytest.raises(ValueError):
            owner.read_first_ready()
        live.update(report)
        now = end
        with pytest.raises(ValueError):
            owner.read_first_ready()
    finally:
        owner.close()


def test_native_journal_rechecks_retained_runtime_on_first_and_replay(tmp_path):
    startup, _, pin = case(tmp_path)
    live = {"kubelet": {"pid": 31}, "primary": {"pid": 45}}
    journal = module.FirstBootstrapJournal.for_preparation(
        startup["journal"],
        module.digest(startup),
        pin,
        lambda: None,
        node_preparation=None,
        current_runtime=lambda: live,
    )
    try:
        originals = dict(
            **live,
            startup=startup,
            bootstrap_journal=journal.receipt(),
            original_route_prepared_before_reserve=True,
            original_child_images_prepared_before_reserve=True,
        )
        with pytest.raises(ValueError):
            journal.first_ready(dict(originals, primary={"pid": 46}))
        wire = journal.first_ready(originals)
        assert journal.read_first_ready() == wire
        live["primary"] = {"pid": 46}
        with pytest.raises(ValueError):
            journal.read_first_ready()
        # Subsequent runtime progress can inspect the journal after kubelet replacement.
        journal.current()
    finally:
        journal.close()
