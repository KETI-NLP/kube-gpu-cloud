"""TEST host/ioctl/collector ports only: no actual BPF, allocation or authority."""

import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from types import SimpleNamespace

import pytest
from client_storage_fixtures import material
from test_rm_task_page_origins import tracescope
from test_runtime_client_storage_qualification import rows

from scripts import runtime_client_storage_window as m

GPU = "GPU-11111111-1111-4111-8111-111111111111"


def backend(monkeypatch, fault=None):
    scope, events = tracescope(), []
    state = dict(closed=False, current=True)
    links = rows()

    def fresh():
        if not state["current"]:
            raise ValueError("TEST private authority lost")

    def guard(selected, current):
        assert selected is scope
        current()
        return fresh

    class Capture:
        def __init__(self, current, selected):
            assert selected is scope
            self.closed, self.close_result = False, None
            events.append("constructor")
            if fault == "constructor":
                raise ValueError("TEST private")

        def __enter__(self):
            events.append("entry")
            if fault == "entry":
                raise ValueError("TEST private")

        def final_links(self):
            events.append("coverage")
            value = deepcopy(links)
            if fault == "miss":
                value[0]["kernel_probe_missed"] = 1
            return value

        def arm(self):
            events.append("arm")
            if fault == "arm":
                raise OSError("TEST ambiguous arm")

        def seal(self):
            events.append("seal")
            if fault == "seal":
                raise OSError("TEST seal")

        def sample(self):
            events.append("sample")
            if fault == "sample":
                raise OSError("TEST partial read")
            value, final = material(scope), deepcopy(links)
            if fault == "drift":
                final[0]["program_tag"] = "1" * 16
            if fault == "shape":
                value["frames"] = ()
            if fault == "sample-current":
                state["current"] = False
            return value, final

        def close(self):
            events.append("close")
            self.closed = state["closed"] = True
            self.close_result = fault != "close"
            if fault == "close":
                raise OSError("TEST close")
            if fault == "post-current":
                state["current"] = False

    def workload(selected, gpu_uuid, current, capture, deadline):
        assert selected is scope and deadline > 0
        assert gpu_uuid == GPU
        events.append("workload")
        current()
        if fault == "workload":
            raise ValueError("TEST private")
        if fault == "work-current":
            state["current"] = False

    def descriptors():
        return {0: (1, 2 if not state["closed"] or fault != "FD-reuse" else 9, 3)}

    monkeypatch.setattr(m, "_guard", guard)
    monkeypatch.setattr(m, "_ClientStorageCapture", Capture)
    monkeypatch.setattr(m, "_run_workload", workload)
    monkeypatch.setattr(m, "_descriptors", descriptors)
    return scope, events, state


def test_one_original_capture_then_fixed_workload_seal_raw_and_cleanup(monkeypatch):
    scope, events, _ = backend(monkeypatch)
    result = m.collect(scope, gpu_uuid=GPU, current=lambda: None)
    assert events == [
        "constructor",
        "entry",
        "coverage",
        "arm",
        "workload",
        "seal",
        "sample",
        "close",
    ]
    assert result.report["raw_window_collected"]
    assert len(result.projection["frames"]) == 41
    assert not result.report["decoded"] and not result.report["durably_retained"]
    assert "projection" not in repr(result) and "frames" not in repr(result)
    assert not result.report["physical_authority"]
    assert not result.report["source_S1_or_accounting_authority"]
    assert result.report["synthetic_unqualified_scope"]


@pytest.mark.parametrize(
    "fault",
    [
        "constructor",
        "entry",
        "miss",
        "arm",
        "workload",
        "work-current",
        "seal",
        "sample",
        "drift",
        "shape",
        "sample-current",
        "close",
        "post-current",
        "FD-reuse",
    ],
)
def test_failure_never_exports_partial_raw_retries_or_releases(monkeypatch, fault):
    scope, events, _ = backend(monkeypatch, fault)
    result = m.collect(scope, gpu_uuid=GPU, current=lambda: None)
    assert not result.report["raw_window_collected"]
    assert result.projection is None
    assert events.count("arm") <= 1 and events.count("sample") <= 1
    assert events.count("close") == int(fault != "constructor")
    assert not result.report["physical_authority"]
    assert "private" not in repr(result)


@pytest.mark.parametrize("invalid", [None, "", "GPU-not-a-uuid", GPU.upper(), 3])
def test_invalid_gpu_never_enters_guard_or_capture(monkeypatch, invalid):
    scope, events, _ = backend(monkeypatch)
    if invalid == GPU.upper():
        invalid = "GPU-ABCDEFAB-1111-4111-8111-111111111111"
    with pytest.raises(ValueError):
        m.collect(scope, gpu_uuid=invalid, current=lambda: None)
    assert not events


def test_deadline_expires_before_arm_but_still_closes_owned_capture(monkeypatch):
    scope, events, _ = backend(monkeypatch)
    ticks = iter([0, 0, 46, 47])
    monkeypatch.setattr(m.time, "monotonic", lambda: next(ticks))
    result = m.collect(scope, gpu_uuid=GPU, current=lambda: None)
    assert not result.report["raw_window_collected"]
    assert "arm" not in events and events[-1] == "close"


@pytest.mark.parametrize(
    "fault",
    [
        None,
        "gpu-open",
        "register",
        "root",
        "gid",
        "allocate",
        "duplicate",
        "current",
        "free",
        "fd-close",
    ],
)
def test_own_workload_cleans_every_obligation_after_failure_without_retry(monkeypatch, fault):
    events = []
    roots = iter([101, 102])
    sessions = []
    revoked = False

    def fresh():
        if revoked:
            raise ValueError("TEST revoked")

    def device(path, minor):
        events.append(("open", minor))
        if fault == "gpu-open" and minor == 0:
            raise OSError("TEST open")
        return 10 if minor == 255 else 11

    class Session:
        def __init__(self, fd, current):
            self.fd = fd
            self.root = 0
            sessions.append(self)

        def alloc(self, parent, new, klass, body):
            if klass == 0x41:
                self.root = next(roots)
                if fault == "root":
                    raise ValueError("TEST root response lost after custody")

        def get(self, obj, command, body):
            encoded = GPU.encode()
            body.length = len(encoded)
            body.data[: len(encoded)] = encoded
            if fault == "gid":
                body.data[4] = ord("2")

    def register(*args):
        if fault == "register":
            raise OSError("TEST register")

    def allocate(*args):
        events.append(("allocate", m.shared.BYTES))
        if fault == "allocate":
            raise OSError("TEST allocation")

    def duplicate(*args):
        nonlocal revoked
        events.append(("duplicate",))
        if fault == "duplicate":
            raise OSError("TEST duplicate response lost")
        revoked = fault == "current"

    def ioctl(fd, command, value):
        events.append(("free", value.root))
        if fault == "free":
            raise OSError("TEST ambiguous free")

    def close(fd):
        events.append(("close", fd))
        if fault == "fd-close" and fd == 11:
            raise OSError("TEST ambiguous close")

    monkeypatch.setattr(m.shared, "_device", device)
    monkeypatch.setattr(m.shared, "_Session", Session)
    monkeypatch.setattr(m.shared, "_register_fd", register)
    monkeypatch.setattr(m.shared, "_allocate", allocate)
    monkeypatch.setattr(m.shared, "_duplicate", duplicate)
    monkeypatch.setattr(m.shared, "_ioctl", ioctl)
    monkeypatch.setattr(m.os, "close", close)
    if fault is None:
        m._workload(GPU, fresh)
    else:
        with pytest.raises((ValueError, OSError)):
            m._workload(GPU, fresh)
    assert all(session.root == 0 for session in sessions)
    assert events.count(("close", 10)) == 1
    assert events.count(("close", 11)) == int(fault != "gpu-open")
    frees = [v[1] for v in events if v[0] == "free"]
    assert len(frees) == len(set(frees))
    if fault in {"current", "free", "fd-close", None}:
        assert frees == [101, 102]
    elif fault in {"register", "gpu-open"}:
        assert frees == []
    elif fault in {"root", "gid"}:
        assert frees == [101]
    else:
        assert frees == [101, 102]


def test_independent_thread_windows_do_not_decode_before_durable_retention(monkeypatch):
    scope, _, _ = backend(monkeypatch)

    def deny(*args, **kw):
        pytest.fail("decode before durable raw retention")

    monkeypatch.setattr(m.decoder, "decode", deny)
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(
            pool.map(lambda _: m.collect(scope, gpu_uuid=GPU, current=lambda: None), range(8))
        )
    assert all(r.report["raw_window_collected"] for r in results)
    assert len({id(r.projection) for r in results}) == len(results)
    assert all(not r.report["physical_authority"] for r in results)


def test_cold_process_import_has_no_capture_or_gpu_effects():
    code = """
import sys
from scripts import runtime_client_storage_window as m
def deny(*a, **k):
    raise AssertionError('unexpected host access')
m._guard = deny
try:
    m.collect(None, gpu_uuid='GPU-invalid', current=lambda: None)
except ValueError:
    pass
else:
    raise AssertionError('invalid admission')
assert m.PROFILE == 'own-client-storage-shared-window/v1'
"""
    for _ in range(2):
        result = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, timeout=30)
        assert result.returncode == 0, result.stderr.decode()


def test_guard_refuses_scope_outside_own_cgroup_before_capture(monkeypatch):
    scope = tracescope()
    monkeypatch.setattr(m, "_context", lambda *a, **k: (lambda: None, None, None))
    monkeypatch.setattr(m, "_compiled_profile", lambda *a: None)
    monkeypatch.setattr(m.Path, "read_text", lambda *a: "0::/own\n")
    monkeypatch.setattr(
        m.os,
        "stat",
        lambda *a, **k: SimpleNamespace(
            st_mode=0o40700, st_uid=0, st_dev=1, st_ino=scope.group_id + 1
        ),
    )
    with pytest.raises(ValueError):
        m._guard(scope, lambda: None)
