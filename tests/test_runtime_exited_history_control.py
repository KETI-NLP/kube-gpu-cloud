"""Local signed S1/outbox and mTLS; GPU/OCI/cgroup/BPF positives are TEST ports."""

from copy import deepcopy
from types import SimpleNamespace

import pytest
import test_runtime_user_task_window as f
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent import runtime_control_transport as control
from gpu_platform_agent import runtime_gsp_origin as origin
from gpu_platform_agent import runtime_target_driver as driver
from gpu_platform_agent.runtime_gsp_observer import OriginalGSPObserverRelay
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import runtime_gsp_diagnostic as wire
from gpu_platform_evidence.boundary_events import signed
from test_exited_client_storage_window import install_exit_port, stop
from test_runtime_control_transport import certificates as certificates
from test_runtime_gpu_node import request
from test_runtime_gpu_process_observation import invoke
from test_runtime_gsp_observation import box_for
from test_runtime_gsp_raw import begin_ready
from test_runtime_gsp_recovery import private

target = f.target
elf = f.elf
native_setup = f.native_setup
native_os = f.native_os
head = f.head
handler_setup = f.handler_setup
gpu_setup = f.gpu_setup
image_native = f.image_native
inputs = f.inputs
prepared = f.prepared
setup = f.setup
linked = f.linked
window = f.window

OP = "rm-history-finish-exited"
FLAGS = (
    "allocation_authority_verified independent_deadline_verified physical_release_verified "
    "settlement_authorized accounting_eligible release_verified execution_enabled"
).split()


@pytest.fixture
def installed(setup, monkeypatch, tmp_path):
    # Same original prospective fixture publication as test_runtime_gsp_recovery;
    # not a new source/key enrollment or a post-Create bootstrap replacement.
    body = bootstrap.receipt(str(setup[1].handler.authority.journal.directory), setup[-1])
    original, pin = driver.OriginalTargetDriverLifecycle, {}

    def create(node, **kwargs):
        monkeypatch.setattr(driver, "OriginalTargetDriverLifecycle", original)
        journal = node.handler.authority.journal
        value = deepcopy(body)
        from gpu_platform_agent.scoped_runc import DirectoryPin

        value.update(
            directory=str(journal.directory),
            directory_pin=DirectoryPin.capture(str(journal.directory)).__dict__,
        )
        raw = canonical(signed(journal.key, bootstrap.DOMAIN, value))
        with bootstrap.opened(str(journal.directory), directory=True) as fd:
            bootstrap.publish(fd, raw)
        import hashlib

        pin["sha256"] = hashlib.sha256(raw).hexdigest()
        return original(node, **kwargs)

    monkeypatch.setattr(driver, "OriginalTargetDriverLifecycle", create)
    gen = f.installed.__wrapped__(setup, monkeypatch, tmp_path, SimpleNamespace(param=True))
    value = next(gen)
    value[2]["TEST_bootstrap_sha256"] = pin["sha256"]
    try:
        yield value
    finally:
        next(gen, None)


@pytest.fixture
def terminal(window, monkeypatch, tmp_path):
    s, capture = window, window["capture"]
    install_exit_port(s, monkeypatch)
    # Existing selected scope before Create; no actual kernel origin is loaded.
    gsp = origin.OriginalGSPOriginCapture(capture)
    capture.gsp_origin = capture.gsp_origin_pin = gsp
    begin_ready((gsp.recorder,))
    gsp.started = True  # Explicit TEST sensor port, not actual origin authority.
    box = box_for((gsp.recorder,), tmp_path)
    value = dict(
        directory=str(box.directory),
        registration_file=private(tmp_path / "registration", canonical(box.registered)),
        registration_sha256=digest(box.registered),
        key_file=private(tmp_path / "key", bytes.fromhex(box.private_key)),
        transport=dict(server="http://127.0.0.1", token_file=private(tmp_path / "token", b"TEST")),
    )
    relay = OriginalGSPObserverRelay(gsp.recorder, value, s["control"]["TEST_bootstrap_sha256"])
    capture.gsp_relay = capture.gsp_relay_pin = relay
    relay.bind(expected_head=gsp.recorder.journal.state()["head"])
    try:
        yield s | dict(box=box, relay=relay)
    finally:
        box.close()


def launch(s):
    invoke(s, "create")
    invoke(s, "start")
    stop(s)


def finish(s):
    return s["node"].dispatch(request(s["node"], OP))


@pytest.mark.parametrize("window", [wire.CLIENT_STORAGE_MODE], indirect=True)
def test_same_original_node_finishes_and_replays_Planned_mode_without_second_read(
    terminal, monkeypatch
):
    s, history = terminal, terminal["history"]
    launch(s)
    result = finish(s)
    control.result_valid(result, request(s["node"], OP))
    entry = history.recorder._entry(history.MODE)
    assert entry["end"]["reason"] == "Planned" and entry["cleanup"]["resources_closed"]
    assert history.closed and result["raw_payload_sha256"] == digest(entry["raw"])
    assert all(result[k] is False for k in FLAGS) and result["native_invoked"] is False
    before, view = history.recorder.journal.bundle(), history.last_user_task_view
    copied = s["box"].c.execute("SELECT raw,envelope FROM batches ORDER BY seq").fetchall()
    assert copied
    monkeypatch.setattr(history, "_sample", lambda: pytest.fail("no second sensor read"))
    s["reader"].custody.close()
    assert finish(s) == result and history.last_user_task_view is view
    assert history.recorder.journal.bundle() == before
    assert copied == s["box"].c.execute("SELECT raw,envelope FROM batches ORDER BY seq").fetchall()
    assert not history.recorder.journal.state()["release_verified"]


@pytest.mark.parametrize("window", [wire.CLIENT_STORAGE_MODE], indirect=True)
@pytest.mark.parametrize("fault", ["live", "relay", "binding", "configuration", "history"])
def test_bad_or_unselected_original_inputs_do_not_consume_Read(terminal, fault):
    from gpu_platform_agent.runtime_gpu_node import GPUNodeError

    s, history = terminal, terminal["history"]
    invoke(s, "create")
    if fault != "live":
        stop(s)
    capture, relay = s["capture"], s["relay"]
    original_bound = relay.bound
    if fault == "relay":
        capture.gsp_relay = None
    elif fault == "binding":
        relay.bound = None
    elif fault == "configuration":
        relay.value["transport"]["server"] = "http://localhost"
    elif fault == "history":
        capture.rm_history = None
    before = history.recorder.journal.bundle()
    try:
        with pytest.raises(GPUNodeError):
            finish(s)
        assert history.recorder.journal.bundle() == before
        assert "read" not in history.recorder._entry(history.MODE)
    finally:
        capture.gsp_relay = relay
        relay.bound = original_bound
        relay.value["transport"]["server"] = "http://127.0.0.1"
        capture.rm_history = history


def response():
    return dict(
        operation=OP,
        target_sha256="a" * 64,
        native_invoked=False,
        mode=wire.CLIENT_STORAGE_MODE,
        raw_payload_sha256="c" * 64,
        history_closed=True,
        observation_copied=True,
        **dict.fromkeys(FLAGS, False),
    )


@pytest.mark.parametrize(
    "fault", [None, *FLAGS, "raw", "mode", "native", "closed", "copied", "extra"]
)
def test_closed_transport_result_never_exports_Raw_or_grants_authority(fault):
    req = dict(operation=OP, target_sha256="a" * 64, custody_sha256="b" * 64)
    control.request_valid(req)
    result = response()
    if fault in FLAGS:
        result[fault] = True
    elif fault == "raw":
        result["raw_payload_sha256"] = False
    elif fault == "mode":
        result["mode"] = wire.HISTORY_MODE
    elif fault == "native":
        result["native_invoked"] = True
    elif fault == "closed":
        result["history_closed"] = 1
    elif fault == "copied":
        result["observation_copied"] = False
    elif fault == "extra":
        result["frames"] = []
    if fault is None:
        control.result_valid(result, req)
    else:
        with pytest.raises(ValueError):
            control.result_valid(result, req)


@pytest.mark.parametrize("window", [wire.CLIENT_STORAGE_MODE], indirect=True)
@pytest.mark.parametrize("committed", [False, True])
def test_End_reply_uncertainty_never_resamples_or_relabels_missing_End(
    terminal, monkeypatch, committed
):
    from gpu_platform_agent.runtime_gpu_node import GPUNodeError

    s, history = terminal, terminal["history"]
    launch(s)
    append = history.recorder.journal.append

    def lost(kind, *args):
        if kind == "GSPDiagnosticEnd":
            if committed:
                append(kind, *args)
            raise OSError("TEST End reply lost")
        return append(kind, *args)

    with monkeypatch.context() as patch:
        patch.setattr(history.recorder.journal, "append", lost)
        with pytest.raises(GPUNodeError):
            finish(s)
    entry, before = history.recorder._entry(history.MODE), history.recorder.journal.bundle()
    assert history.closed and history.close_result is True and "raw" in entry
    assert ("end" in entry) is committed
    if committed:
        assert finish(s)["raw_payload_sha256"] == digest(entry["raw"])
        assert history.recorder._entry(history.MODE)["cleanup"]["resources_closed"]
    else:
        with pytest.raises(GPUNodeError):
            finish(s)
        assert history.recorder.journal.bundle() == before


@pytest.mark.parametrize("window", [wire.CLIENT_STORAGE_MODE], indirect=True)
def test_local_outbox_copy_reply_loss_keeps_same_Planned_Raw_and_retries_metadata(
    terminal, monkeypatch
):
    from gpu_platform_agent.runtime_gpu_node import GPUNodeError

    s, history = terminal, terminal["history"]
    launch(s)
    copy = OriginalGSPObserverRelay.copy

    def lost(self):
        copy(self)
        raise OSError("TEST local outbox COMMIT reply lost")

    with monkeypatch.context() as patch:
        patch.setattr(OriginalGSPObserverRelay, "copy", lost)
        with pytest.raises(GPUNodeError):
            finish(s)
    before, view = history.recorder.journal.bundle(), history.last_user_task_view
    rows = s["box"].c.execute("SELECT raw,envelope FROM batches ORDER BY seq").fetchall()
    assert finish(s)["observation_copied"] is True
    assert history.last_user_task_view is view and history.recorder.journal.bundle() == before
    assert rows == s["box"].c.execute("SELECT raw,envelope FROM batches ORDER BY seq").fetchall()


@pytest.mark.parametrize("window", [wire.CLIENT_STORAGE_MODE], indirect=True)
@pytest.mark.parametrize("reason", ["Gap", "ScopeLost"])
def test_original_Gap_is_not_Planned_and_does_not_gate_owned_native_Delete(terminal, reason):
    from gpu_platform_agent.runtime_gpu_node import GPUNodeError

    s, history = terminal, terminal["history"]
    launch(s)
    history.retain_exited(expected_head=history.recorder.journal.state()["head"])
    history.close(reason=reason, expected_head=history.recorder.journal.state()["head"])
    before = history.recorder.journal.bundle()
    with pytest.raises(GPUNodeError):
        finish(s)
    assert history.recorder.journal.bundle() == before
    assert invoke(s, "delete")["native_invoked"]
    assert history.recorder._entry(history.MODE)["end"]["reason"] == reason
    assert not history.recorder.journal.state()["release_verified"]


@pytest.mark.parametrize("window", [wire.CLIENT_STORAGE_MODE], indirect=True)
def test_mutual_TLS_authorizes_before_Read_and_lost_reply_replays_original_completed_interval(
    terminal, certificates, monkeypatch
):
    import threading
    from concurrent.futures import ThreadPoolExecutor

    from test_runtime_control_transport import endpoint

    s, history = terminal, terminal["history"]
    launch(s)
    write = control.write_frame
    finished = threading.Event()

    def drop(channel, value, limit, end):
        if "result" in value:
            finished.set()  # Dispatch and local durable copy already completed.
            raise OSError("TEST controller response lost")
        return write(channel, value, limit, end)

    with endpoint(s["node"], certificates) as (client, _, calls, _):
        with monkeypatch.context() as patch, ThreadPoolExecutor(max_workers=1) as pool:
            patch.setattr(control, "write_frame", drop)
            task = pool.submit(client.dispatch, request(s["node"], OP))
            # The client's original IO timeout is not a sensor/native deadline.
            assert finished.wait(240)
            with pytest.raises(control.RuntimeControlError):
                task.result(timeout=15)
        before, view = history.recorder.journal.bundle(), history.last_user_task_view
        result = client.dispatch(request(s["node"], OP))
        assert result["history_closed"] is True and history.last_user_task_view is view
        assert history.recorder.journal.bundle() == before and len(calls) == 2
    assert history.recorder._entry(history.MODE)["end"]["reason"] == "Planned"


@pytest.mark.parametrize("window", [wire.CLIENT_STORAGE_MODE], indirect=True)
def test_TLS_denied_controller_does_not_read_close_or_copy(terminal, certificates):
    from test_runtime_control_transport import endpoint

    s, history = terminal, terminal["history"]
    launch(s)
    before = history.recorder.journal.bundle()
    with endpoint(s["node"], certificates, client="stranger") as (client, _, _, _):
        with pytest.raises(control.RuntimeControlError):
            client.dispatch(request(s["node"], OP))
    assert history.recorder.journal.bundle() == before and not history.closed
    assert "read" not in history.recorder._entry(history.MODE)


@pytest.mark.parametrize("window", [wire.CLIENT_STORAGE_MODE], indirect=True)
def test_controller_Planned_Raw_uses_existing_API_archive_ACK_recovery_and_preserves_Credit(
    terminal, h, submit, tmp_path, monkeypatch
):
    from test_client_storage_user_window import storage_delivery

    s, history = terminal, terminal["history"]

    def retained():
        stop(s)
        result = finish(s)
        value = history.recorder._entry(history.MODE)["raw"]
        assert result["raw_payload_sha256"] == digest(value)
        return value

    storage_delivery(s, h, submit, tmp_path, monkeypatch, retain_raw=retained, bound_box=s["box"])


@pytest.mark.parametrize("window", [wire.CLIENT_STORAGE_MODE], indirect=True)
def test_final_coverage_loss_is_copied_as_Gap_but_never_returned_as_Planned(terminal, monkeypatch):
    from gpu_platform_agent.runtime_gpu_node import GPUNodeError

    s, history = terminal, terminal["history"]
    launch(s)
    trace = history._trace_factory()
    original = trace.final_links

    def missed(self):
        links = deepcopy(original(self))
        links[0]["kernel_probe_missed"] = 1
        return links

    monkeypatch.setattr(trace, "final_links", missed)
    with pytest.raises(GPUNodeError):
        finish(s)
    entry = history.recorder._entry(history.MODE)
    assert "raw" in entry and entry["end"]["reason"] == "Gap"
    assert entry["cleanup"]["resources_closed"] and history.close_result is True
    assert s["box"].c.execute("SELECT COUNT(*) FROM batches").fetchone()[0] > 0
    before = history.recorder.journal.bundle()
    with pytest.raises(GPUNodeError):
        finish(s)
    assert history.recorder.journal.bundle() == before
