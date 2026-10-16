"""Original signed S1 + real actor/locks/inodes. BPF/driver/bpffs TEST ONLY."""

import os
import threading
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from types import SimpleNamespace

import pytest
import test_runtime_target_driver as f
from gpu_platform_agent import runtime_target_driver as lifecycle
from gpu_platform_agent import runtime_target_trace_pins as ports
from gpu_platform_agent.boundary_journal import SignedDispatchJournal
from gpu_platform_agent.cgroup_device_link import BpfCgroupDeviceLink
from gpu_platform_agent.cgroup_device_link_pin import OriginalLinkPinPort
from gpu_platform_agent.cgroup_devices import BpfDeviceKernel
from gpu_platform_agent.scoped_runc import DirectoryPin
from gpu_platform_evidence import digest
from gpu_platform_evidence import runtime_target_driver as c
from gpu_platform_evidence import runtime_target_trace_pins as contract
from test_runtime_target_driver_capture import clone_prefix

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


@pytest.fixture
def pin_setup(setup, monkeypatch, tmp_path):
    directory = tmp_path / "TEST-bpffs"
    directory.mkdir(mode=0o700)
    state = dict(byfd={}, byinode={}, effects=[], opened=[], pin_loss=None, gates=[], failure=None)
    monkeypatch.setattr(OriginalLinkPinPort, "_filesystem", lambda *_: None)
    root = OriginalLinkPinPort(
        BpfCgroupDeviceLink(BpfDeviceKernel()),
        str(directory),
        DirectoryPin.capture(str(directory)),
        "b" * 64,
    )
    original = lifecycle.OriginalTargetDriverLifecycle

    def info(self, fd, category, *, max_maps=3):
        value = deepcopy(state["byfd"][fd])
        assert value["kind"] == category
        return value

    def bpf(self, command, path, *, fd=0, read_only=False):
        if command == 6:
            out = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            os.close(out)
            st = os.stat(path)
            state["byinode"][st.st_ino] = deepcopy(state["byfd"][fd])
            state["effects"].append(self.leaf)
            if state["pin_loss"] == len(state["effects"]):
                raise OSError("TEST pin response lost")
            return 0
        assert command == 7
        value = state["byinode"][os.stat(path).st_ino]
        assert read_only == (value["kind"] == "map")
        fd = os.open("/dev/null", os.O_RDONLY | os.O_CLOEXEC)
        state["byfd"][fd] = deepcopy(value)
        state["opened"].append(fd)
        return fd

    monkeypatch.setattr(ports.OriginalTargetTracePins, "_info", info)
    monkeypatch.setattr(OriginalLinkPinPort, "_object", bpf)

    def create(node, **kwargs):
        # Existing TEST fixture constructs its trace class immediately before
        # capture. Restore the real lifecycle symbol before its exact-type guards.
        monkeypatch.setattr(lifecycle, "OriginalTargetDriverLifecycle", original)
        base = lifecycle.TargetTrace
        from gpu_platform_agent import runtime_target_driver_actor as actor

        class Extended(base):
            pass

        enter, close = base.__enter__, base.close

        def entered(tr):
            enter(tr)
            tr.group_id = setup[
                1
            ].handler.authority.gpu_deadline_kernel_custody.group.original.inode
            tr.level = (
                len(setup[1].handler.authority.gpu_deadline_kernel_custody.group.group.split("/"))
                - 1
            )
            tr.tid = threading.get_native_id()
            tr.fds = []
            tr.links = []

            def fd(value):
                n = os.open("/dev/null", os.O_RDONLY | os.O_CLOEXEC)
                state["byfd"][n] = value
                tr.fds.append(n)
                return n

            mids = []
            for i, (field, kind, key, value, maximum) in enumerate(
                [
                    ("map_fd", 2, 4, 88 if tr.release else 64, 1),
                    ("threads_fd", 1, 16 if tr.release else 8, 16, 64),
                    ("objects_fd", 1, 8, 40 if tr.release else 8, 1024),
                ]
            ):
                identity = 1000 + (10 if tr.rm else 20) + i
                mids.append(identity)
                setattr(
                    tr,
                    field,
                    fd(
                        dict(
                            kind="map",
                            id=identity,
                            type=kind,
                            key_size=key,
                            value_size=value,
                            max_entries=maximum,
                            flags=0,
                        )
                    ),
                )
            for i, row in enumerate(tr.baseline_coverage):
                program = fd(
                    dict(
                        kind="program",
                        id=row["program_id"],
                        type=2,
                        tag=row["program_tag"],
                        uid=os.getuid(),
                        map_ids=mids,
                        recursion_missed=0,
                    )
                )
                operation, phase = row["kind"].split("-")
                names = (
                    {"create": "os_alloc_mem", "destroy": "os_free_mem"}
                    if tr.rm
                    else {
                        "create": "uvm_va_space_create",
                        "destroy": "uvm_va_space_destroy",
                        "deferred": "uvm_release_deferred",
                    }
                )
                link = fd(
                    dict(
                        kind="link",
                        id=row["link_id"],
                        type=7,
                        program_id=row["program_id"],
                        probe_type=4 if phase == "return" else 3,
                        name=names[operation],
                        cookie=i + 1,
                        probe_missed=0,
                    )
                )
                tr.links.append((program, link, row["kind"], i + 1))

            def fresh():
                assert threading.get_native_id() == tr.tid and not tr.closed
                tr.current()

            tr._fresh = fresh
            return tr

        def closed(tr):
            was = tr.closed
            try:
                close(tr)
            finally:
                if not was:
                    for fd in getattr(tr, "fds", []):
                        os.close(fd)

        monkeypatch.setattr(base, "__enter__", entered)
        monkeypatch.setattr(base, "close", closed)
        monkeypatch.setattr(
            actor,
            "TargetUVMReleaseTrace",
            lambda current, inode, level, **kw: Extended(
                current, inode, level, rm=False, release=True, **kw
            ),
        )
        from gpu_platform_agent import runtime_uvm_release_trace

        monkeypatch.setattr(
            runtime_uvm_release_trace, "TargetUVMReleaseTrace", actor.TargetUVMReleaseTrace
        )
        monkeypatch.setattr(ports, "TargetTrace", base)
        monkeypatch.setattr(ports, "TargetUVMReleaseTrace", Extended)
        if "generation_setup" in state:
            state["generation_setup"]()
        kwargs["trace_pin_port"] = root
        if "before_capture" in state:
            state["before_capture"](node)
        return original(node, **kwargs)

    monkeypatch.setattr(lifecycle, "OriginalTargetDriverLifecycle", create)
    return SimpleNamespace(
        setup=setup,
        state=state,
        root=root,
        directory=directory,
        start=lambda profile=c.V2: f.installed.__wrapped__(
            setup, monkeypatch, tmp_path, SimpleNamespace(param=profile)
        ),
    )


@pytest.fixture
def pinned(pin_setup):
    gen = pin_setup.start()
    capture, setup, counters = next(gen)
    try:
        yield capture, setup, counters, pin_setup
    finally:
        next(gen, None)


def test_signed_intent_complete_pin_receipt_ready_before_grant_and_same_actor(pinned):
    capture, setup, counters, p = pinned
    j = capture.authority.journal
    kinds = [r["body"]["kind"] for r in j.bundle()["records"]]
    assert kinds[-4:] == [
        "GPUDriverCaptureStart",
        "GPUDriverCapturePinIntent",
        "GPUDriverCapturePins",
        "GPUDriverCaptureReady",
    ]
    assert len(p.state["effects"]) == 26 and not setup[3].gpu_claims
    state = j.state()
    start = state["gpu_driver_capture_start"]
    known = state["gpu_driver_capture_pins"]
    assert start["trace_pins_required"] is True
    assert state["gpu_driver_capture_ready"]["pins_sha256"] == digest(known)
    assert known["receipt"]["token"] == contract.token(j.binding, start)
    assert not any(known[k] for k in contract.FALSE.split())

    def current(_):
        with capture.owner.metadata, capture.authority.lease(capture.target, "state"):
            capture._ready()

    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(current, range(6)))
    actor = capture.actor
    setup[2].allocate()
    capture.retain()
    assert capture.actor is actor and actor.thread.is_alive() and len(p.state["effects"]) == 26
    assert counters["observations"] > 0
    capture.close()
    assert len(list(p.directory.iterdir())) == 26
    for fd in capture.retained_pins._fds.values():
        with pytest.raises(OSError):
            os.fstat(fd)


@pytest.mark.parametrize(
    "phase", ["GPUDriverCapturePinIntent", "GPUDriverCapturePins", "GPUDriverCaptureReady"]
)
@pytest.mark.parametrize("committed", [False, True])
def test_signed_append_response_loss_never_repin_rearm_or_grant(
    pin_setup, monkeypatch, phase, committed
):
    append = SignedDispatchJournal.append

    def lost(j, kind, *args):
        if kind == phase:
            if committed:
                append(j, kind, *args)
            raise OSError("TEST append result lost")
        return append(j, kind, *args)

    monkeypatch.setattr(SignedDispatchJournal, "append", lost)
    gen = pin_setup.start()
    with pytest.raises(OSError):
        next(gen)
    issuer = pin_setup.setup[1].handler.authority.gpu_allocation_issuer
    capture = issuer.driver_lifecycle
    assert capture.failed and capture.closed and capture.actor.finished.is_set()
    assert len(pin_setup.state["effects"]) == (0 if phase == "GPUDriverCapturePinIntent" else 26)
    raw = capture.authority.journal.bundle()
    effects = list(pin_setup.state["effects"])
    with pytest.raises(ValueError):
        issuer.allocate()
    with pytest.raises(ValueError):
        lifecycle.OriginalTargetDriverLifecycle(
            pin_setup.setup[1], threaded=True, profile=c.V2, trace_pin_port=pin_setup.root
        )
    assert (
        capture.authority.journal.bundle() == raw
        and pin_setup.state["effects"] == effects
        and not pin_setup.setup[3].gpu_claims
    )


@pytest.mark.parametrize("lost", [1, 13, 26])
def test_partial_pin_result_loss_keeps_intent_unknown_no_ready_or_grant(pin_setup, lost):
    pin_setup.state["pin_loss"] = lost
    with pytest.raises(ValueError):
        next(pin_setup.start())
    issuer = pin_setup.setup[1].handler.authority.gpu_allocation_issuer
    capture = issuer.driver_lifecycle
    state = capture.authority.journal.state()
    assert (
        state["gpu_driver_capture_pin_intent"]
        and "gpu_driver_capture_pins" not in state
        and "gpu_driver_capture_ready" not in state
    )
    assert len(pin_setup.state["effects"]) == lost
    with pytest.raises(ValueError):
        issuer.allocate()
    assert len(list(pin_setup.directory.iterdir())) == lost and not pin_setup.setup[3].gpu_claims


@pytest.mark.parametrize("fault", ["known", "intent", "retained", "file", "object"])
def test_ready_rechecks_exact_signed_pins_and_current_objects_before_claim(
    pinned, monkeypatch, fault
):
    capture, setup, _, p = pinned
    if fault in {"known", "intent"}:
        state = capture.authority.journal.state()
        state[
            "gpu_driver_capture_pins" if fault == "known" else "gpu_driver_capture_pin_intent"
        ] = None
        monkeypatch.setattr(capture.authority.journal, "state", lambda: state)
    elif fault == "retained":
        capture.retained_pins = None
    elif fault == "file":
        (p.directory / p.state["effects"][0]).chmod(0o644)
    else:
        fd = next(iter(capture.retained_pins._fds.values()))
        p.state["byfd"][fd]["id"] += 99
    with pytest.raises(ValueError):
        setup[2].allocate()
    assert not setup[3].gpu_claims


@pytest.mark.parametrize("fault", ["token", "group", "coverage", "directory", "authority", "extra"])
def test_signed_pin_intent_substitution_rejected_atomically(pinned, tmp_path, fault):
    capture, _, _, _ = pinned
    value = deepcopy(capture.authority.journal.state()["gpu_driver_capture_pin_intent"])
    if fault == "token":
        value["destination"]["token"] = "f" * 64
    elif fault == "group":
        value["declaration"]["cgroup_id"] += 1
        value["declaration_sha256"] = digest(value["declaration"])
    elif fault == "coverage":
        value["capture"]["RM_coverage"][0]["program_tag"] = "f" * 16
        value["capture_sha256"] = digest(value["capture"])
    elif fault == "directory":
        value["destination"]["directory_pin"]["mode"] = 0o40755
    elif fault == "authority":
        value["execution_enabled"] = True
    else:
        value["complete"] = True
    with clone_prefix(capture, tmp_path, "GPUDriverCapturePinIntent") as j:
        before = j.bundle()
        with pytest.raises(ValueError):
            j.append(
                "GPUDriverCapturePinIntent",
                contract.record_id(j.binding, "GPUDriverCapturePinIntent", value),
                value,
            )
        assert j.bundle() == before


@pytest.mark.parametrize("missing", ["GPUDriverCapturePinIntent", "GPUDriverCapturePins"])
def test_ready_cannot_skip_required_original_pin_records(pinned, tmp_path, missing):
    capture, _, _, _ = pinned
    # Replay up to intent, then try the original ready without sufficient pins.
    with clone_prefix(
        capture,
        tmp_path,
        "GPUDriverCapturePinIntent"
        if missing == "GPUDriverCapturePinIntent"
        else "GPUDriverCapturePins",
    ) as j:
        value = capture.authority.journal.state()["gpu_driver_capture_ready"]
        before = j.bundle()
        with pytest.raises(ValueError):
            j.append(
                "GPUDriverCaptureReady",
                c.capture_record_id(j.binding, "GPUDriverCaptureReady", value),
                value,
            )
        assert j.bundle() == before
