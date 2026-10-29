"""Independent original S1 recovery: real local storage/process faults.

Root/PID1/unit/cgroup/JobRemoved positives remain TEST ports, never GPU/fence
or actual pilot acceptance. No missing original is manufactured on recovery.
"""

import json
import os
import select
import signal
import sqlite3
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, closing
from pathlib import Path

import pytest
from gpu_platform_agent import runtime_gpu_host_stop as stop
from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
from gpu_platform_agent.runtime_gpu_host_runtime import _journal_inputs
from gpu_platform_evidence import canonical
from test_runtime_gpu_host_bootstrap import inputs
from test_runtime_node_parent_stop import ready as ready


@pytest.mark.parametrize("ready", [("rootful-cni-v1", "original-exit0")], indirect=True)
@pytest.mark.parametrize("operation", ["--stop-creator", "--stop-node-parent"])
@pytest.mark.parametrize("replacement", ["missing", "empty"])
def test_independent_CLI_connect_race_never_creates_or_initializes_a_replacement(
    ready, tmp_path, monkeypatch, capfd, operation, replacement
):
    s = ready
    value = s.value
    path = Path(value["journal"]["directory"], "s1-install.sqlite")
    original = path.read_bytes()
    s.journal.close()  # Original runtime owner is gone; only its durable S1 remains.
    private = tmp_path / "TEST-original-stop.json"
    private.write_bytes(canonical(value))
    private.chmod(0o600)
    retained = path.with_name("TEST-retained-original.sqlite")
    connect, calls = sqlite3.connect, []

    def replaced(database, *args, **kwargs):
        if not str(database).endswith("?mode=ro"):
            assert not retained.exists()
            path.rename(retained)
            if replacement == "empty":
                path.touch(mode=0o600)
            calls.append((str(database), kwargs))
        return connect(database, *args, **kwargs)

    monkeypatch.setattr(sqlite3, "connect", replaced)
    assert stop.main([operation, str(private)]) == 1
    assert capfd.readouterr() == ("", "RuntimeGPUHostStopUnavailable\n")
    assert len(calls) == 1 and s.controls["dispatched"] == 0
    assert retained.read_bytes() == original
    assert (path.read_bytes() if path.exists() else None) == (
        b"" if replacement == "empty" else None
    )
    assert not path.with_name(path.name + "-journal").exists()


def read_event(fd):
    until = time.monotonic() + 10
    raw = b""
    while not raw.endswith(b"\n"):
        assert select.select([fd], [], [], max(0, until - time.monotonic()))[0], raw
        block = os.read(fd, 1)
        assert block and len(raw) < 4096
        raw += block
    return json.loads(raw)


@pytest.fixture
def independent(tmp_path, request):
    startup = inputs(tmp_path)
    private = tmp_path / "TEST-original-recovery.json"
    group = tmp_path / "TEST-cgroup"
    group.mkdir()
    (group / "cgroup.events").write_bytes(b"populated 0\nfrozen 0\n")
    effects = tmp_path / "TEST-only-control-effects"
    effects.touch(mode=0o600)
    with ExitStack() as owned:
        status_r, status_w = os.pipe()
        release_r, release_w = os.pipe()
        for fd in (status_r, status_w, release_r, release_w):
            owned.callback(os.close, fd)
        controller = subprocess.Popen(
            [sys.executable, "-B", "-u", "-m", "runtime_independent_stop_fixture", "controller"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            pass_fds=(status_w, release_r),
        )
        controller_fd = os.pidfd_open(controller.pid)
        owned.callback(os.close, controller_fd)
        worker_fd = None
        try:
            controller.stdin.write(
                canonical(
                    dict(
                        startup=startup,
                        private=str(private),
                        status=status_w,
                        release=release_r,
                        original_unknown=getattr(request, "param", False),
                    )
                )
                + b"\n"
            )
            controller.stdin.flush()
            assert select.select([controller.stdout], [], [], 10)[0]
            raw = controller.stdout.readline()
            assert raw, controller.stderr.read()
            worker = json.loads(raw)["worker"]
            worker_fd = os.pidfd_open(worker)
            owned.callback(os.close, worker_fd)
            assert read_event(status_r) == dict(event="Blocked", pid=worker)
            startup = json.loads(private.read_bytes())
            with closing(S1InstallJournal(**_journal_inputs(startup), read_only=True)) as journal:
                snapshot = journal.host_status()

            def run(operation, mode="normal"):
                return subprocess.run(
                    [
                        sys.executable,
                        "-B",
                        "-m",
                        "runtime_independent_stop_fixture",
                        "cli",
                        str(private),
                        operation,
                        str(group),
                        str(effects),
                        mode,
                    ],
                    capture_output=True,
                    timeout=20,
                )

            yield dict(
                controller=controller,
                controller_fd=controller_fd,
                worker_fd=worker_fd,
                status=status_r,
                release=release_w,
                run=run,
                startup=startup,
                snapshot=snapshot,
                effects=effects,
                group=group,
            )
        finally:
            for fd in (worker_fd, controller_fd):
                if fd is None:
                    continue
                poll = select.poll()
                poll.register(fd, select.POLLIN)
                if not poll.poll(0):
                    signal.pidfd_send_signal(fd, signal.SIGKILL)
            controller.wait(timeout=10)
            for stream in (controller.stdin, controller.stdout, controller.stderr):
                stream.close()


@pytest.mark.parametrize("loss", ["SIGKILL", "EOF"])
@pytest.mark.parametrize("reply", ["normal", "lost-output", "lost-job"])
def test_real_controller_loss_and_blocked_writer_then_independent_original_CLI(
    independent, loss, reply
):
    s = independent
    path = Path(s["startup"]["journal"]["directory"], "s1-install.sqlite")
    before = path.read_bytes()
    if loss == "SIGKILL":
        signal.pidfd_send_signal(s["controller_fd"], signal.SIGKILL)
        assert s["controller"].wait(timeout=10) == -signal.SIGKILL
    else:
        s["controller"].stdin.close()
    event = read_event(s["status"])
    assert event == dict(event="Stopped", owner_exited=loss == "SIGKILL", failed=False)
    poll = select.poll()
    poll.register(s["worker_fd"], select.POLLIN)
    assert not poll.poll(100)  # Stop Event cannot cancel the accepted CPU IO stand-in.
    blocked = s["run"]("--stop-creator")
    assert blocked.returncode == 1 and not blocked.stdout
    assert blocked.stderr == b"RuntimeGPUHostStopUnavailable\n"
    assert not s["effects"].read_bytes() and path.read_bytes() == before
    os.write(s["release"], b"R")
    assert read_event(s["status"]) == dict(event="Drained", original_S1_unchanged=True)
    assert poll.poll(10000)  # Positive original worker exit, never GPU return.
    creator = s["run"]("--stop-creator", reply)
    assert creator.returncode == (0 if reply == "normal" else 1)
    assert s["effects"].read_bytes() == b"creator\n"
    if reply == "normal":
        assert not json.loads(creator.stdout)["physical_release_verified"]
    replay = s["run"]("--stop-creator", "missing")
    assert replay.returncode == (1 if reply == "lost-job" else 0)
    assert s["effects"].read_bytes() == b"creator\n"  # No second Stop or observer adoption.
    parent = s["run"]("--stop-node-parent")
    assert parent.returncode == (1 if reply == "lost-job" else 0)
    with closing(S1InstallJournal(**_journal_inputs(s["startup"]), read_only=True)) as journal:
        host = journal.host_status()
    assert host["operations"]["daemon"] == s["snapshot"]["operations"]["daemon"]
    assert host["operations"]["daemon"]["exited"] is False  # No invented original daemon exit.
    if reply == "lost-job":
        assert host["unknown_request_outcome"] and "node_parent_stop" not in host["operations"]
        assert s["effects"].read_bytes() == b"creator\n"
    else:
        assert host["operations"]["node_parent_stop"]["response"]["result"] == "done"
        assert s["effects"].read_bytes() == b"creator\nparent\n"
        result = json.loads(parent.stdout)
        assert not any(
            result[k]
            for k in (
                "allocation_authority_verified",
                "physical_release_verified",
                "settlement_authorized",
            )
        )
        assert s["run"]("--stop-node-parent", "missing").returncode == 0
        assert s["effects"].read_bytes() == b"creator\nparent\n"


def drain_after_loss(s, loss):
    if loss == "SIGKILL":
        signal.pidfd_send_signal(s["controller_fd"], signal.SIGKILL)
        assert s["controller"].wait(timeout=10) == -signal.SIGKILL
    else:
        s["controller"].stdin.close()
    assert read_event(s["status"]) == dict(
        event="Stopped", owner_exited=loss == "SIGKILL", failed=False
    )
    os.write(s["release"], b"R")
    assert read_event(s["status"]) == dict(event="Drained", original_S1_unchanged=True)
    poll = select.poll()
    poll.register(s["worker_fd"], select.POLLIN)
    assert poll.poll(10000)


@pytest.mark.parametrize("loss", ["SIGKILL", "EOF"])
def test_two_independent_processes_CAS_one_creator_and_one_empty_parent_stop(independent, loss):
    s = independent
    drain_after_loss(s, loss)
    for operation, expected in [
        ("--stop-creator", b"creator\n"),
        ("--stop-node-parent", b"creator\nparent\n"),
    ]:
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _, op=operation: s["run"](op), range(2)))
        assert all(r.returncode in {0, 1} for r in results)
        assert any(r.returncode == 0 for r in results)
        assert s["effects"].read_bytes() == expected
        replay = s["run"](operation, "missing")
        assert replay.returncode == 0 and not json.loads(replay.stdout)["stop_dispatched"]
        assert s["effects"].read_bytes() == expected


@pytest.mark.parametrize("independent", [True], indirect=True)
@pytest.mark.parametrize("loss", ["SIGKILL", "EOF"])
def test_recorded_creator_stop_never_clears_original_daemon_Unknown_after_owner_loss(
    independent, loss
):
    s = independent
    drain_after_loss(s, loss)
    assert s["snapshot"]["unknown_request_outcome"]
    assert s["run"]("--stop-creator").returncode == 0
    assert s["run"]("--stop-node-parent").returncode == 1
    with closing(S1InstallJournal(**_journal_inputs(s["startup"]), read_only=True)) as journal:
        host = journal.host_status()
    assert host["unknown_request_outcome"]
    assert host["operations"]["daemon"] == s["snapshot"]["operations"]["daemon"]
    assert "node_parent_stop" not in host["operations"]
    assert s["effects"].read_bytes() == b"creator\n"


@pytest.mark.parametrize("loss", ["SIGKILL", "EOF"])
def test_creator_job_done_and_current_nonempty_parent_are_not_empty_proof(independent, loss):
    s = independent
    drain_after_loss(s, loss)
    assert s["run"]("--stop-creator").returncode == 0
    (s["group"] / "cgroup.events").write_bytes(b"populated 1\nfrozen 0\n")
    assert s["run"]("--stop-node-parent").returncode == 1
    assert s["effects"].read_bytes() == b"creator\n"
    with closing(S1InstallJournal(**_journal_inputs(s["startup"]), read_only=True)) as journal:
        assert "node_parent_stop" not in journal.host_status()["operations"]
