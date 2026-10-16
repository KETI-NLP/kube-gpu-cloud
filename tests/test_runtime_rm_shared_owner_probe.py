"""Real CPU child/pipe/pidfd; TEST trace counters are NOT GPU evidence."""

import copy
import json
import os
import stat
import subprocess
from types import SimpleNamespace

import pytest

from scripts import runtime_rm_shared_owner_probe as m

GPU = "GPU-217a6f07-bd96-2280-dd89-46bf9f274bab"
REPORT = dict(
    profile="own-rm-shared-sysmem-lifecycle/v1",
    owned_trace_FDs_closed=True,
    whole_physical_release_verified=False,
    accounting_or_execution_authority=False,
    component_balanced=False,
    GPU_compute=False,
    GPU_VA_or_mmap=False,
    after_last_FD_close={"pending_blocks": 1},
)


def coverage():
    return [
        dict(
            kind=kind,
            link_id=i + 1,
            program_id=i + 10,
            program_tag="0123456789abcdef",
            kernel_probe_missed=0,
            BPF_recursion_missed=0,
        )
        for i, kind in enumerate(
            ("destroy-return", "destroy-entry", "create-return", "create-entry")
        )
    ]


@pytest.fixture
def port(monkeypatch):
    state = SimpleNamespace(children=[], pidfds=[], traces=[], checks=0, stage="binding")

    def current():
        state.checks += 1
        if getattr(state, "revoke", None) == state.stage:
            raise PermissionError("TEST-current-revoked")

    monkeypatch.setattr(
        m,
        "_binding",
        lambda boot, callback: (
            current,
            dict(path="/TEST-not-a-real-cgroup", device=9, inode=17, level=1),
        ),
    )

    class Trace:
        def __init__(self, callback, inode, level):
            assert inode == 17 and level == 1
            self.current = callback
            self.closed = False
            self.reads = 0
            state.traces.append(self)

        def __enter__(self):
            try:
                self.current()
            except BaseException:
                self.closed = True
                raise
            return self

        def __exit__(self, *exc):
            self.closed = True

        def sample(self):
            self.reads += 1
            state.stage = "held" if self.reads == 1 else "exited"
            self.current()
            if self.reads == 1:
                assert state.children[-1].poll() is None
            else:
                assert state.children[-1].returncode == 0
            row = dict(
                captured_blocks=70,
                created_entries=70,
                created_returns=70,
                destroy_entries=69 if self.reads == 1 else 70,
                destroy_returns=69 if self.reads == 1 else 70,
                pending_blocks=1 if self.reads == 1 else 0,
                errors=0,
            )
            row.update(getattr(state, "held" if self.reads == 1 else "after", {}))
            return row

        def coverage(self):
            self.current()
            rows = coverage()
            if getattr(state, "miss_at", None) == state.stage:
                rows[0]["kernel_probe_missed"] = 1
            return rows

    monkeypatch.setattr(m, "RMOSBlockTrace", Trace)
    original_popen, original_pidfd = subprocess.Popen, os.pidfd_open

    def popen(*args, **kwargs):
        assert args[0][:4] == [m.sys.executable, "-I", "-B", "-u"]
        assert kwargs["close_fds"] is True
        assert not set(kwargs["env"]) & {
            "LD_PRELOAD",
            "LD_LIBRARY_PATH",
            "LD_AUDIT",
            "PYTHONPATH",
            "PYTHONHOME",
        }
        p = original_popen(*args, **kwargs)
        state.children.append(p)
        return p

    def pidfd(pid, flags):
        assert pid == state.children[-1].pid and flags == 0
        fd = original_pidfd(pid, flags)
        state.pidfds.append(fd)
        return fd

    monkeypatch.setattr(m.subprocess, "Popen", popen)
    monkeypatch.setattr(m.os, "pidfd_open", pidfd)
    state.sources = dict.fromkeys(m.PROVIDERS, "# reviewed TEST-only source")
    state.report = copy.deepcopy(REPORT)

    def child(code=None):
        monkeypatch.setattr(
            m,
            "CHILD",
            "import json,sys,time\nv=json.loads(sys.stdin.buffer.readline())\n"
            + (
                code
                if code is not None
                else "print(" + repr(json.dumps(state.report)) + ",flush=True)\n"
                "assert sys.stdin.buffer.read(1)==b'X'\n"
            ),
        )

    state.child = child
    child()
    yield state
    for p in state.children:
        assert p.poll() is not None
        assert p.stdin.closed and p.stdout.closed and p.stderr.closed
    for fd in state.pidfds:
        with pytest.raises(OSError):
            os.fstat(fd)
    assert all(t.closed for t in state.traces)


def run(port, **kw):
    return m.observe(
        boot_id="TEST-boot",
        gpu_uuid=GPU,
        sources=port.sources,
        current=lambda: None,
        timeout_seconds=kw.pop("timeout_seconds", 2),
        **kw,
    )


def test_same_live_child_barrier_and_original_pidfd_positive_exit(port):
    result = run(port)
    assert result["original_Popen_terminal"] == 0
    assert result["original_pidfd_exit_verified"] and result["observer_FDs_closed"]
    assert result["while_child_retained"]["pending_blocks"] == 1
    assert result["after_child_exit"]["pending_blocks"] == 0
    assert result["additional_free_returns"] == 1
    assert result["OS_block_component_balanced"]
    assert not result["physical_release_verified"]
    assert not result["accounting_or_execution_authority"] and not result["GPU_compute"]
    assert result["child_report"]["component_balanced"] is False


def test_exit_without_counter_progress_never_implies_balanced_or_return(port):
    port.after = dict(destroy_entries=69, destroy_returns=69, pending_blocks=1)
    result = run(port)
    assert not result["OS_block_component_balanced"]
    assert result["additional_free_returns"] == 0
    assert not result["physical_release_verified"]


@pytest.mark.parametrize("stage", ["binding", "held", "exited"])
def test_current_revocation_closes_only_own_resources_without_success(port, stage):
    port.revoke = stage
    with pytest.raises(PermissionError):
        run(port)


@pytest.mark.parametrize("stage", ["held", "exited"])
def test_missing_probe_coverage_is_denied_even_if_counters_balance(port, stage):
    port.miss_at = stage
    with pytest.raises(ValueError):
        run(port)


@pytest.mark.parametrize(
    "field,value",
    [
        ("profile", "other"),
        ("owned_trace_FDs_closed", False),
        ("whole_physical_release_verified", True),
        ("accounting_or_execution_authority", True),
        ("GPU_compute", True),
        ("GPU_VA_or_mmap", True),
        ("component_balanced", 0),
        ("after_last_FD_close", []),
    ],
)
def test_malformed_child_report_cannot_request_exit_or_become_authority(port, field, value):
    port.report[field] = value
    port.child()
    with pytest.raises(ValueError):
        run(port)
    assert port.traces[0].reads == 0


@pytest.mark.parametrize(
    "code",
    [
        "time.sleep(10)",
        "sys.exit(2)",
        "print('not JSON',flush=True);time.sleep(10)",
        "print('x'*140000,flush=True);time.sleep(10)",
        "print('{}\\nextra',flush=True);time.sleep(10)",
    ],
)
def test_hang_early_exit_invalid_or_oversize_stream_is_not_completion(port, code):
    port.child(code)
    with pytest.raises((ValueError, OSError)):
        run(port, timeout_seconds=0.2)


@pytest.mark.parametrize("code", ["sys.exit(3)", "print('extra',flush=True)"])
def test_nonzero_exit_or_unexpected_trailing_stdout_is_denied(port, code):
    port.child(
        "print(" + repr(json.dumps(REPORT)) + ",flush=True)\n"
        "assert sys.stdin.buffer.read(1)==b'X'\n" + code
    )
    with pytest.raises(ValueError):
        run(port)


def test_original_pidfd_open_failure_reaps_original_child_without_adoption(port, monkeypatch):
    def fail(*args):
        raise OSError("TEST-pidfd-open")

    monkeypatch.setattr(m.os, "pidfd_open", fail)
    with pytest.raises(OSError):
        run(port)
    assert len(port.children) == 1 and not port.pidfds


def test_spawn_failure_closes_original_trace_without_discovering_another_pid(port, monkeypatch):
    def fail(*args, **kwargs):
        raise OSError("TEST-spawn")

    monkeypatch.setattr(m.subprocess, "Popen", fail)
    with pytest.raises(OSError):
        run(port)
    assert not port.children and not port.pidfds


@pytest.mark.parametrize(
    "field",
    ["captured_blocks", "created_entries", "created_returns", "destroy_entries", "destroy_returns"],
)
def test_counter_regression_denied_without_resampling_or_new_capture(port, field):
    port.after = {field: 0}
    with pytest.raises(ValueError):
        run(port)
    assert len(port.traces) == 1 and port.traces[0].reads == 2


@pytest.mark.parametrize("stage", ["held", "after"])
def test_counter_error_denied_without_retry(port, stage):
    setattr(port, stage, {"errors": 1})
    with pytest.raises(ValueError):
        run(port)


@pytest.mark.parametrize("value", [True, 0, 31, None, float("nan")])
def test_invalid_deadline_has_no_child_or_trace_effect(port, value):
    with pytest.raises(ValueError):
        run(port, timeout_seconds=value)
    assert not port.children and not port.traces


@pytest.mark.parametrize("value", [None, "GPU-bad", "GPU-217A6F07-bd96-2280-dd89-46bf9f274bab"])
def test_invalid_gpu_has_no_child_or_trace_effect(port, value):
    with pytest.raises((ValueError, TypeError)):
        m.observe(boot_id="test", gpu_uuid=value, sources=port.sources, current=lambda: None)
    assert not port.children and not port.traces


@pytest.mark.parametrize("fault", ["missing", "extra", "empty", "nul", "type", "large"])
def test_closed_reviewed_provider_set_before_native_effect(port, fault):
    key = m.PROVIDERS[0]
    if fault == "missing":
        del port.sources[key]
    elif fault == "extra":
        port.sources["untrusted.module"] = "# test"
    else:
        port.sources[key] = {"empty": "", "nul": "\0", "type": 1, "large": "x" * (m.MAXIMUM + 1)}[
            fault
        ]
    with pytest.raises(ValueError):
        run(port)
    assert not port.children and not port.traces


def test_next_self_experiment_has_new_original_child_and_no_adoption(port):
    first, second = run(port), run(port)
    assert first["child_pid"] != second["child_pid"]
    assert len(port.children) == len(port.traces) == len(port.pidfds) == 2
    assert not second["physical_release_verified"]


def test_cleanup_kills_only_same_owned_child_after_bounded_terminate_timeout():
    calls = []

    class Child:
        stdin = stdout = stderr = None

        def poll(self):
            return None

        def terminate(self):
            calls.append("terminate")

        def wait(self, timeout):
            assert timeout == 3
            calls.append("wait")
            if len(calls) == 2:
                raise subprocess.TimeoutExpired("TEST", timeout)

        def kill(self):
            calls.append("kill")

    m._cleanup(Child())
    assert calls == ["terminate", "wait", "kill", "wait"]


def test_stream_cleanup_error_still_attempts_all_owned_streams_once():
    calls = []

    class Stream:
        closed = False

        def close(self):
            calls.append(self)
            self.closed = True
            raise OSError("TEST-close-consumed")

    streams = [Stream() for _ in range(3)]
    child = SimpleNamespace(poll=lambda: 0, stdin=streams[0], stdout=streams[1], stderr=streams[2])
    with pytest.raises(RuntimeError):
        m._cleanup(child)
    assert calls == streams
    m._cleanup(child)
    assert calls == streams


def test_reviewed_source_digest_is_canonical_and_not_aliased(port):
    first, sha = m._sources(port.sources)
    second, other = m._sources(dict(reversed(list(port.sources.items()))))
    assert first == second == port.sources and sha == other
    first[m.PROVIDERS[0]] = "# changed copy"
    assert first != port.sources


@pytest.mark.parametrize(
    "fault",
    [
        "none",
        "mode",
        "owner",
        "rows",
        "root",
        "depth",
        "inode-change",
        "device-change",
        "owner-change",
        "path-change",
        "loaded",
    ],
)
def test_parent_binding_requires_original_cgroup_and_loaded_driver_each_read(monkeypatch, fault):
    reads = []
    checks = []
    stats = []

    def current():
        checks.append("current")

    def loaded(callback):
        callback()
        if fault == "loaded":
            raise ValueError("TEST-loaded-profile-change")

    def read():
        reads.append(1)
        if fault == "rows":
            return "0::/test\n1::/other"
        if fault == "root":
            return "0::/"
        if fault == "depth":
            return "0::/" + "/".join(["x"] * 33)
        if fault == "path-change" and len(reads) > 1:
            return "0::/other"
        return "0::/test"

    def info(path, *, follow_symlinks):
        assert follow_symlinks is False
        stats.append(path)
        return SimpleNamespace(
            st_mode=stat.S_IFREG if fault == "mode" else stat.S_IFDIR,
            st_uid=1 if fault == "owner" or (fault == "owner-change" and len(stats) > 1) else 0,
            st_dev=8 if fault == "device-change" and len(stats) > 1 else 9,
            st_ino=18 if fault == "inode-change" and len(stats) > 1 else 17,
        )

    monkeypatch.setattr(m, "_context", lambda boot, callback, driver: (current, None, None))
    monkeypatch.setattr(m, "_compiled_profile", lambda callback: callback())
    monkeypatch.setattr(m, "_loaded_profile", loaded)
    monkeypatch.setattr(m, "Path", lambda path: SimpleNamespace(read_text=read))
    monkeypatch.setattr(m, "os", SimpleNamespace(stat=info))
    if fault == "none":
        fresh, group = m._binding("TEST-boot", current)
        assert group == dict(path="/test", device=9, inode=17, level=1)
        prior = len(checks)
        fresh()
        assert len(checks) > prior
    else:
        with pytest.raises(ValueError):
            m._binding("TEST-boot", current)
