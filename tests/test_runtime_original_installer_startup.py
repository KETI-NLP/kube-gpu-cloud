"""Real CPU Popen/pipe handshake. All native identity/authority replies are TEST."""

import copy
import hashlib
import inspect
import io
import json
import os
import select
import subprocess
import sys
import time
from dataclasses import asdict
from types import SimpleNamespace
from uuid import uuid4

import pytest
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.runtime_cri_peer import ShimIdentity
from gpu_platform_evidence import canonical, digest

from scripts import runtime_original_installer_startup as module
from scripts import runtime_original_native_frame as native

PEER = """import json,sys,time
mode=sys.argv[1];report=json.loads(sys.argv[2])
sys.stdout.buffer.write(b'TEST-bootstrap-pipe\\n');sys.stdout.buffer.flush()
if mode=='no-read':time.sleep(60)
loader=json.loads(sys.stdin.buffer.readline());wire=json.loads(sys.stdin.buffer.readline())
if mode=='delay':time.sleep(.2)
raw=json.dumps(report).encode()+b'\\n'
if mode=='duplicate':raw=b'{"event":"a","event":"b"}\\n'
if mode=='EOF':sys.exit(0)
if mode=='fragment':
 sys.stdout.buffer.write(raw[:24]);sys.stdout.buffer.flush();time.sleep(.15);raw=raw[24:]
sys.stdout.buffer.write(raw);sys.stdout.buffer.flush()
for line in sys.stdin.buffer:
 op=json.loads(line)['operation']
 result=dict(event='OriginalFirstInstaller',operation=op,authority=False)
 if op=='read-s1':
  if mode=='replay-delay':time.sleep(.2)
  if mode=='replay-rejected':result.update(failed=True,same_originals_retained=True)
  else:
   sys.stdout.buffer.write((b' ' if mode=='replay-changed' else b'') + raw)
   sys.stdout.buffer.flush()
   continue
 if op=='poll':result.update(activation_attempted=False,frontend_attempted=False)
 if op=='close':result.update(original_frame_closed=True,restored_ready_checked=False,no_runtime_attempt=True)
 if op=='close' and mode=='close-EOF':sys.exit(0)
 if op=='close' and mode=='close-delay':time.sleep(.2)
 if op=='close' and mode=='close-fragment':
  closing=json.dumps(result).encode()+b'\\n'
  sys.stdout.buffer.write(closing[:24]);sys.stdout.buffer.flush();time.sleep(.2)
  sys.stdout.buffer.write(closing[24:]);sys.stdout.buffer.flush()
 else:print(json.dumps(result),flush=True)
 if op=='close':
  print(json.dumps(dict(event='NativeExecutionCredentialsClosed',original_FDs_closed=True,original_namespace_restored=True,private_credentials_removed=True,authority=False)),flush=True)
  break
"""


@pytest.fixture
def factory():
    owned = []

    def make(
        mode="normal",
        fault=None,
        *,
        legacy=False,
        checkpoint=None,
        measurements=None,
        node_preparation=None,
    ):
        boot = str(uuid4())
        expected = dict(
            cluster_uid=str(uuid4()),
            node_uid=str(uuid4()),
            boot_id=boot,
            namespace="TEST-user",
            namespace_uid=str(uuid4()),
            executor_subject="system:serviceaccount:TEST-user:agent-execution",
            attempt_id=str(uuid4()),
        )
        if checkpoint is not None:
            startup, _ = checkpoint
            expected.update(
                {
                    k: startup["journal"]["host_bootstrap"]["target"][k]
                    for k in ("cluster_uid", "node_uid", "boot_id")
                }
            )
            expected["attempt_id"] = startup["journal"]["attempt_id"]
            boot = expected["boot_id"]

        def process(pid):
            return asdict(
                ShimIdentity(pid, 1, pid, boot, 0, 0, "a" * 64, "/", ((1, 2), (3, 4), (5, 6)))
            )

        template = dict(TEST_only=True)
        originals = dict(
            actor=process(120),
            init=process(1),
            kubelet=process(121),
            primary=process(122),
            original_route_prepared_before_reserve=True,
            original_child_images_prepared_before_reserve=True,
            startup=dict(
                journal=dict(
                    directory="/TEST/private/" + expected["attempt_id"],
                    attempt_id=expected["attempt_id"],
                    host_bootstrap=dict(
                        target={k: expected[k] for k in ("cluster_uid", "node_uid", "boot_id")}
                        | dict(context="TEST-not-a-top-level-S1-field")
                    ),
                )
            ),
            native_kubernetes={
                k: expected[k] for k in ("cluster_uid", "namespace", "namespace_uid")
            },
            executor_subject=expected["executor_subject"],
            prepared_template=template,
            prepared_template_sha256=digest(template),
        )
        journal = originals["startup"]["journal"]
        if measurements is not None:
            originals["prepared_images"] = measurements
            journal["host_bootstrap"]["target"]["trial_namespace_uid"] = expected["namespace_uid"]
        if node_preparation is not None:
            originals["node_preparation"] = node_preparation
        originals["bootstrap_journal"] = dict(
            contract=module.bootstrap_journal.PROFILE,
            directory=journal["directory"],
            directory_pin=dict(device=1, inode=2, owner=0, mode=0o40700),
            header_sha256=digest(
                dict(
                    attempt_id=journal["attempt_id"],
                    manifest_digest=digest(journal["host_bootstrap"]),
                    **{k: expected[k] for k in ("cluster_uid", "node_uid", "boot_id")},
                    host_bootstrap=journal["host_bootstrap"],
                )
            ),
            event_head="a" * 64,
            runtime_attempted=False,
            allocation_fence_release_accounting_authority=False,
        )
        if checkpoint is not None:
            originals["startup"] = copy.deepcopy(checkpoint[0])
            originals["bootstrap_journal"] = copy.deepcopy(checkpoint[1])
        report = dict(
            event="NativeExecutionBootstrapRetained",
            originals=originals,
            originals_sha256=digest(originals),
            same_private_FDs=True,
            originals_alive=True,
            prepared_before_reserve=True,
            bootstrap_journal_prepared=True,
            no_runtime_attempt=True,
            physical_or_settlement_authority=False,
        )
        if legacy:
            report["event"] = "NativeExecutionCredentialsRetained"
            report.pop("bootstrap_journal_prepared")
            report.pop("no_runtime_attempt")
            report["no_S1_or_runtime_attempt"] = True
            originals.pop("bootstrap_journal")
            originals.pop("original_child_images_prepared_before_reserve")
        if fault == "images-missing":
            originals.pop("original_child_images_prepared_before_reserve")
        elif fault == "images-false":
            originals["original_child_images_prepared_before_reserve"] = False
        if fault in {
            "journal-contract",
            "journal-path",
            "journal-pin",
            "journal-header",
            "journal-expanded-target",
            "journal-target-context",
            "journal-head",
            "journal-authority",
            "journal-runtime",
            "journal-extra",
        }:
            receipt = originals["bootstrap_journal"]
            if fault == "journal-contract":
                receipt["contract"] = "foreign"
            if fault == "journal-path":
                receipt["directory"] += "-foreign"
            if fault == "journal-pin":
                receipt["directory_pin"]["mode"] = 0o40755
            if fault == "journal-header":
                receipt["header_sha256"] = "e" * 64
            if fault == "journal-expanded-target":
                declared = originals["startup"]["journal"]
                receipt["header_sha256"] = digest(
                    dict(
                        attempt_id=declared["attempt_id"],
                        manifest_digest=digest(declared["host_bootstrap"]),
                        **declared["host_bootstrap"]["target"],
                        host_bootstrap=declared["host_bootstrap"],
                    )
                )
            if fault == "journal-target-context":
                originals["startup"]["journal"]["host_bootstrap"]["target"]["context"] = "foreign"
            if fault == "journal-head":
                receipt["event_head"] = "Z" * 64
            if fault == "journal-authority":
                receipt["allocation_fence_release_accounting_authority"] = True
            if fault == "journal-runtime":
                receipt["runtime_attempted"] = True
            if fault == "journal-extra":
                receipt["foreign"] = True
        if fault == "authority":
            report["physical_or_settlement_authority"] = True
        if fault == "unprepared":
            report["prepared_before_reserve"] = False
        if fault == "node":
            originals["startup"]["journal"]["host_bootstrap"]["target"]["node_uid"] = str(uuid4())
        if fault == "namespace":
            originals["native_kubernetes"]["namespace_uid"] = str(uuid4())
        if fault == "attempt":
            originals["startup"]["journal"]["attempt_id"] = str(uuid4())
        if fault == "executor":
            originals["executor_subject"] = "foreign"
        if fault == "template":
            originals["prepared_template_sha256"] = "e" * 64
        if fault == "boot":
            originals["primary"]["boot_id"] = str(uuid4())
        if fault == "PID":
            originals["actor"]["pid"] = 1
        if fault == "root":
            originals["actor"]["uid"] = 10001
        if fault != "digest":
            report["originals_sha256"] = digest(originals)
        else:
            report["originals_sha256"] = "e" * 64
        child = subprocess.Popen(
            [sys.executable, "-I", "-B", "-u", "-c", PEER, mode, json.dumps(report)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            bufsize=0,
        )
        owned.append(child)
        assert select.select([child.stdout.fileno()], [], [], 5)[0]
        assert child.stdout.readline() == b"TEST-bootstrap-pipe\n"
        start = module.OriginalInstallerStartup(child, lambda: process(121), expected, timeout=2)
        inputs = dict(
            target={k: expected[k] for k in ("cluster_uid", "node_uid", "boot_id")},
            attempt_id=expected["attempt_id"],
            executor_subject=expected["executor_subject"],
            user_runtime=dict(
                namespace=dict(name=expected["namespace"], uid=expected["namespace_uid"])
            ),
            bootstrap_token="TEST-private-only-input",
        )
        return SimpleNamespace(start=start, child=child, inputs=inputs, expected=expected)

    try:
        yield make
    finally:
        for child in owned:
            if not child.stdin.closed:
                child.stdin.close()
            try:
                child.wait(timeout=1)
            except subprocess.TimeoutExpired:
                child.terminate()
                child.wait(timeout=5)
            for stream in (child.stdin, child.stdout, child.stderr):
                if not stream.closed:
                    stream.close()


def test_exact_packet_without_input_mutation_or_private_input_retention(factory):
    s = factory()
    before = copy.deepcopy(s.inputs)
    wire = module.packet(s.inputs)
    s.start.send(wire)
    port = s.start.receive_ready()
    assert s.inputs == before and port is s.start.port
    assert "TEST-private-only-input" not in repr(vars(s.start))
    assert port.current()["activation_attempted"] is False
    port.close()
    s.child.wait(timeout=5)
    assert port.observe_closed()["terminal_exit_code"] == 0
    assert not port.observe_closed()["GPU_return_or_settlement"]
    with pytest.raises(ValueError):
        s.start.send(wire)


def test_validation_only_does_not_consume_original_packet_or_write_private_wire(factory):
    s = factory()
    raw = module.packet(s.inputs)
    for _ in range(2):
        assert s.start.validate_packet(raw) is None
        assert not s.start.sent and not s.start.write_attempted and s.start.ready is None
        assert s.start.port.pending == "startup" and not s.start.port.buffer
        assert s.child.poll() is None
        assert "TEST-private-only-input" not in repr(vars(s.start))
    s.start.send(raw)
    assert s.start.receive_ready() is s.start.port


@pytest.mark.parametrize("mode", ["delay", "fragment"])
def test_startup_timeout_keeps_same_pipe_partial_reply_and_never_resends(factory, mode):
    s = factory(mode)
    s.start.send(module.packet(s.inputs))
    s.start.port.timeout = 0.03
    with pytest.raises(TimeoutError):
        s.start.receive_ready()
    assert s.child.poll() is None and s.start.port.pending == "startup"
    with pytest.raises(ValueError):
        s.start.port.current()
    with pytest.raises(ValueError):
        s.start.send(module.packet(s.inputs))
    time.sleep(0.25)
    assert s.start.receive_ready() is s.start.port and s.start.port.pending is None


@pytest.mark.parametrize(
    "fault",
    [
        "authority",
        "unprepared",
        "node",
        "namespace",
        "attempt",
        "executor",
        "template",
        "boot",
        "PID",
        "root",
        "digest",
        "journal-contract",
        "journal-path",
        "journal-pin",
        "journal-header",
        "journal-expanded-target",
        "journal-target-context",
        "journal-head",
        "journal-authority",
        "journal-runtime",
        "journal-extra",
    ],
)
def test_unbound_or_forged_startup_reply_rejects_without_restart_or_close(factory, fault):
    s = factory(fault=fault)
    s.start.send(module.packet(s.inputs))
    with pytest.raises(ValueError):
        s.start.receive_ready()
    assert s.child.poll() is None and s.start.port.transport_rejected
    assert not s.child.stdin.closed and not s.child.stdout.closed


@pytest.mark.parametrize("fault", [None, "journal-expanded-target", "journal-target-context"])
def test_actual_S1_header_with_full_target_crosses_CPU_checkpoint_only(tmp_path, factory, fault):
    from test_runtime_first_bootstrap_journal import case

    startup, parent, pin = case(tmp_path)
    original = module.bootstrap_journal.FirstBootstrapJournal(startup, pin, lambda: None)
    receipt = original.receipt()
    header = copy.deepcopy(original.reader.header)
    original.close()
    target = startup["journal"]["host_bootstrap"]["target"]
    assert set(target) > {"cluster_uid", "node_uid", "boot_id"}
    assert set(header) == {
        "attempt_id",
        "manifest_digest",
        "cluster_uid",
        "node_uid",
        "boot_id",
        "host_bootstrap",
    }
    assert receipt["header_sha256"] == digest(header)
    directory = parent / startup["journal"]["attempt_id"]
    before = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in directory.iterdir()}
    # Only the header/receipt bytes are real local S1. The privileged directory
    # and all process/current/namespace reports are TEST, never native authority.
    receipt["directory_pin"] = dict(device=1, inode=2, owner=0, mode=0o40700)
    s = factory(fault=fault, checkpoint=(startup, receipt))
    s.start.send(module.packet(s.inputs))
    if fault is None:
        port = s.start.receive_ready()
        assert s.start.ready["physical_or_settlement_authority"] is False
        assert s.start.current_bootstrap()["activation_attempted"] is False
        port.close()
        s.child.wait(timeout=5)
        assert port.observe_closed()["terminal_exit_code"] == 0
    else:
        with pytest.raises(ValueError):
            s.start.receive_ready()
        assert s.child.poll() is None and s.start.port.transport_rejected
        with pytest.raises(ValueError):
            s.start.port.bind({})
    assert {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in directory.iterdir()
    } == before


@pytest.mark.parametrize("mode", ["EOF", "duplicate"])
def test_invalid_startup_transport_cannot_be_reconstructed(factory, mode):
    s = factory(mode)
    s.start.send(module.packet(s.inputs))
    with pytest.raises((ValueError, EOFError, ProtocolError)):
        s.start.receive_ready()
    assert s.start.port.transport_rejected
    with pytest.raises(ValueError):
        s.start.receive_ready()


@pytest.mark.parametrize(
    "fault",
    [
        "code",
        "driver",
        "driver-sha",
        "journal-code",
        "journal-sha",
        "probe-code",
        "probe-sha",
        "node",
        "namespace",
        "attempt",
        "executor",
        "duplicate",
        "extra-line",
    ],
)
def test_private_wire_or_binding_tamper_rejected_before_write(factory, fault):
    s = factory()
    raw = module.packet(s.inputs)
    code, wire, _ = raw.split(b"\n")
    code = json.loads(code)
    wire = json.loads(wire)
    if fault == "code":
        code["code"] += "\n# changed"
    if fault == "driver":
        wire["first_driver_code"] += "\n# changed"
    if fault == "driver-sha":
        wire["first_driver_sha256"] = "e" * 64
    if fault == "journal-code":
        wire["bootstrap_journal_code"] = inspect.getsource(module.bootstrap_journal)
    if fault == "journal-sha":
        wire["bootstrap_journal_sha256"] = "e" * 64
    if fault == "probe-code":
        wire["driver_probe_code"] += "\n# changed"
    if fault == "probe-sha":
        wire["driver_probe_sha256"] = "e" * 64
    if fault == "node":
        wire["target"]["node_uid"] = str(uuid4())
    if fault == "namespace":
        wire["user_runtime"]["namespace"]["uid"] = str(uuid4())
    if fault == "attempt":
        wire["attempt_id"] = str(uuid4())
    if fault == "executor":
        wire["executor_subject"] = "foreign"
    raw = canonical(code) + b"\n" + canonical(wire) + b"\n"
    if fault == "duplicate":
        raw = b'{"code":"a","code":"b"}\n' + canonical(wire) + b"\n"
    if fault == "extra-line":
        raw += b"{}\n"
    with pytest.raises((ValueError, ProtocolError)):
        s.start.send(raw)
    assert not s.start.write_attempted and s.child.poll() is None


def test_partial_startup_write_uncertain_preserves_process_and_descriptor_policy(factory):
    s = factory("no-read")
    s.inputs["TEST-large"] = "x" * 900000
    raw = module.packet(s.inputs)
    s.start.port.timeout = 0.03
    before = os.get_blocking(s.child.stdin.fileno())
    with pytest.raises(TimeoutError):
        s.start.send(raw)
    assert s.start.write_attempted and not s.start.sent and s.start.port.transport_rejected
    assert s.child.poll() is None and os.get_blocking(s.child.stdin.fileno()) == before
    with pytest.raises(ValueError):
        s.start.send(raw)


@pytest.mark.parametrize("raw", [b"[]\n", b"{}", b'{"a":1,"a":2}\n', b"x" * 33 + b"\n"])
def test_native_packet_reader_rejects_non_object_duplicate_unbounded_or_unterminated(raw):
    with pytest.raises((ValueError, ProtocolError)):
        native.read_packet(io.BytesIO(raw), 32)


def test_native_packet_reader_current_exact_and_EOF():
    stream = io.BytesIO(b'{"operation":"poll"}\n')
    assert native.read_packet(stream, 32) == dict(operation="poll")
    assert native.read_packet(stream, 32) is None


def test_public_native_module_import_has_no_runtime_effects_and_rejects_optimized_main():
    code = inspect.getsource(native)
    plain = subprocess.run(
        [
            sys.executable,
            "-I",
            "-B",
            "-c",
            "v={'__name__':'import_only'};exec(compile("
            + repr(code)
            + ",'<public-native-frame>','exec'),v);print('TEST-import-only')",
        ],
        capture_output=True,
    )
    assert plain.returncode == 0 and plain.stdout == b"TEST-import-only\n"
    optimized = subprocess.run(
        [
            sys.executable,
            "-O",
            "-I",
            "-B",
            "-c",
            "v={'__name__':'import_only'};exec(compile("
            + repr(code)
            + ",'<public-native-frame>','exec'),v);v['main']()",
        ],
        capture_output=True,
    )
    assert (
        optimized.returncode != 0
        and b"OriginalNativeOptimizedInterpreterRejected" in optimized.stderr
    )


def test_packet_seals_current_native_and_first_driver_sources():
    raw = module.packet({"TEST": True})
    loader, wire, _ = raw.split(b"\n")
    loader = json.loads(loader)
    wire = json.loads(wire)
    assert loader["code"] == inspect.getsource(native)
    assert (
        hashlib.sha256(wire["first_driver_code"].encode()).hexdigest()
        == wire["first_driver_sha256"]
    )
    assert "def main()" in loader["code"] and "first_driver_sha256" in loader["code"]
    assert "bootstrap_journal_code" not in wire
    assert wire["driver_probe_code"] == inspect.getsource(module.driver_probe)
    assert (
        wire["driver_probe_sha256"]
        == hashlib.sha256(wire["driver_probe_code"].encode()).hexdigest()
    )
    assert (
        wire["bootstrap_journal_sha256"]
        == hashlib.sha256(inspect.getsource(module.bootstrap_journal).encode()).hexdigest()
    )


def test_opt_in_compatibility_and_ALL_preflight_precede_bootstrap_and_ready():
    code = inspect.getsource(native)
    compatibility = code.index('probe_namespace["probe_template"](')
    bootstrap = code.index("bootstrap_journal = journal_type.for_preparation(")
    ready = code.index("bootstrap_journal.first_ready(originals)")
    assert compatibility < bootstrap < ready
    assert "\n            document,\n" in code[compatibility:bootstrap]


def test_offline_cache_rejection_precedes_credentials_and_bootstrap():
    code = inspect.getsource(native._main)
    inventory = code.index("image_store_inventory(store, str(prefix), fd)")
    first_private_write = code.index("stage_write(")
    bootstrap = code.index("bootstrap_journal = journal_type.for_preparation(")
    assert inventory < first_private_write < bootstrap


@pytest.mark.parametrize("fault", ["images-missing", "images-false"])
def test_current_first_ready_requires_same_original_child_image_preparation(factory, fault):
    value = factory(fault=fault)
    value.start.send(module.packet(value.inputs))
    with pytest.raises(ValueError):
        value.start.receive_ready()
    assert value.start.ready is None


def test_same_future_child_image_preparation_and_fresh_bootstrap_precede_ready():
    code = inspect.getsource(native)
    prepare = code.index("image_child.prepare(report_images=True)")
    ready = code.index("bootstrap_journal.first_ready(originals)")
    assert code.index("bootstrap_journal = journal_type.for_preparation(") < prepare < ready
    assert "normal.current()" in code[prepare:ready]
    assert "image_child=image_child" in code[ready:]
    assert "image_child.check_images()" in code[ready:]


def test_legacy_ready_is_readable_but_not_new_bootstrap_checkpoint(factory):
    value = factory(legacy=True)
    value.start.send(module.packet(value.inputs))
    assert value.start.receive_ready() is value.start.port
    assert value.start.ready["event"] == "NativeExecutionCredentialsRetained"
    assert "bootstrap_journal_prepared" not in value.start.ready
    with pytest.raises(ValueError):
        value.start.current_bootstrap()


@pytest.mark.parametrize("fault", ["ready", "expected"])
def test_accepted_bootstrap_checkpoint_cannot_be_rebound(factory, fault):
    value = factory()
    value.start.send(module.packet(value.inputs))
    value.start.receive_ready()
    assert value.start.current_bootstrap()["activation_attempted"] is False
    if fault == "ready":
        value.start.ready["originals"]["bootstrap_journal"]["header_sha256"] = "e" * 64
    else:
        value.start.expected["attempt_id"] = str(uuid4())
    with pytest.raises(ValueError):
        value.start.current_bootstrap()
    assert value.child.poll() is None


@pytest.mark.parametrize(
    "key",
    [
        "first_driver_code",
        "first_driver_sha256",
        "bootstrap_journal_code",
        "bootstrap_journal_sha256",
        "driver_probe_code",
        "driver_probe_sha256",
    ],
)
def test_packet_rejects_caller_supplied_embedded_sources(key):
    with pytest.raises(ValueError):
        module.packet({key: "TEST-foreign"})


def test_bootstrapped_same_ports_reach_sequence_preflight_and_explicit_close(
    factory, tmp_path, monkeypatch
):
    from scripts import runtime_first_serving as sequence

    first, second = factory(), factory()
    ports = {}
    for value in (first, second):
        value.start.send(module.packet(value.inputs))
        ports[value.expected["node_uid"]] = value.start.receive_ready()
    events = []
    observer = SimpleNamespace(
        preflight=lambda: events.append("preflight"),
        prepare=lambda *a: pytest.fail("no actual member"),
        ready=lambda *a: pytest.fail("no actual observer"),
    )
    boots = {s.expected["node_uid"]: s.expected["boot_id"] for s in (first, second)}
    order = sequence.OriginalServingSequence(ports, observer, boots, tmp_path / "original-order")

    def denied(*a, **kw):
        events.append("admission-denied")
        raise ValueError("TEST-no-reservation")

    monkeypatch.setattr(sequence, "admit", denied)
    with pytest.raises(ValueError, match="TEST-no-reservation"):
        order.request_admission(
            None,
            None,
            str(uuid4()),
            str(uuid4()),
            1,
            {},
            None,
            None,
            None,
            network=None,
            policy_hashes=None,
        )
    assert events == ["preflight", "admission-denied"] and order.phase == "uncertain"
    assert all(p is s.start.port for p, s in zip(ports.values(), (first, second), strict=True))
    order.close()
    for value in (first, second):
        value.child.wait(timeout=5)
        assert value.start.port.observe_closed()["terminal_exit_code"] == 0


@pytest.mark.parametrize("mode", ["normal", "replay-delay", "replay-rejected", "replay-changed"])
def test_port_replays_original_s1_without_resending_or_accepting_changed_bytes(factory, mode):
    from scripts.runtime_original_installer_port import OriginalInstallerOperationRejected

    run = factory(mode=mode)
    run.start.send(module.packet(run.inputs))
    port = run.start.receive_ready()
    original = run.start.s1_wire
    assert isinstance(original, bytes)
    if mode == "replay-delay":
        port.timeout = 0.03
        with pytest.raises(TimeoutError):
            port.replay_s1(original)
        assert port.pending == "read-s1"
        port.timeout = 1
        assert port.replay_s1(original) == original
        assert not port.current()[
            "activation_attempted"
        ]  # A second replay never went onto the pipe.
    elif mode == "replay-rejected":
        with pytest.raises(OriginalInstallerOperationRejected):
            port.replay_s1(original)
        assert not port.current()["activation_attempted"]
    elif mode == "replay-changed":
        with pytest.raises(ValueError):
            port.replay_s1(original)
        assert port.transport_rejected
    else:
        assert port.replay_s1(original) == port.replay_s1(original) == original
    assert port.pending is None or port.transport_rejected


@pytest.mark.parametrize("changed", [False, True, None])
def test_ready_requires_the_original_captured_cri_socket(factory, changed):
    source = factory()
    source.start.send(module.packet(source.inputs))
    source.start.receive_ready()
    report = copy.deepcopy(source.start.ready)
    pin = dict(device=9, inode=12, owner=0, group=0, mode=0o140660)
    selection = native.selected_primary_socket(
        dict(primary_endpoint="/run/test/cri.sock", primary_path_pin=pin)
    )
    if changed is not None:
        report["originals"]["primary_socket"] = copy.deepcopy(selection)
        if changed:
            report["originals"]["primary_socket"]["pin"]["inode"] += 1
    report["originals_sha256"] = digest(report["originals"])
    if changed is False:
        module.verify_ready_report(report, source.expected, None, None, primary_socket=selection)
    else:
        with pytest.raises(ValueError):
            module.verify_ready_report(
                report, source.expected, None, None, primary_socket=selection
            )
