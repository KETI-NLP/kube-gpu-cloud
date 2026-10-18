"""Real local fork/threads; synthetic Free frames, NO kernel/GPU authority."""

import multiprocessing
import os

import pytest
from gpu_platform_agent import gsp_free_diagnostic as m
from test_gsp_free_diagnostic import binding, copy, observe, session


@pytest.mark.parametrize("held", [False, True], ids=["unlocked", "locked"])
@pytest.mark.parametrize("operation", ["state", "observe", "finish"])
def test_child_rejects_inherited_session_BEFORE_lock_callback_or_response(held, operation):
    original = session()
    observe(original)
    before = original.state
    ctx = multiprocessing.get_context("fork")
    parent, child = ctx.Pipe(duplex=False)

    def run():
        parent.close()
        calls = []

        def current():
            calls.append(True)
            return binding()

        try:
            if operation == "state":
                value = original.state
            elif operation == "observe":
                value = original.observe(copy("rx"), expected_revision=1, current=current)
            else:
                value = original.finish(expected_revision=1)
            answer = ("accepted", value.phase)
        except Exception as error:
            answer = (type(error).__name__, str(error))
        # A fresh child's session is permitted, but cannot adopt the parent's TX.
        fresh = session()
        try:
            observe(fresh, copy("rx"))
            restarted = "adopted"
        except m.DiagnosticError:
            restarted = fresh.state.phase
        child.send((answer, len(calls), restarted, original._state is before))
        child.close()

    process = ctx.Process(target=run)
    if held:
        original._lock.acquire()
    try:
        process.start()
        child.close()
        assert parent.poll(2), "child blocked on inherited lock instead of rejecting ownership"
        answer, calls, restarted, unchanged = parent.recv()
        assert answer == ("DiagnosticError", "session-owner")
        assert calls == 0 and restarted == "gap" and unchanged
        process.join(2)
        assert process.exitcode == 0
    finally:
        if held:
            original._lock.release()
        if process.is_alive():
            process.terminate()  # Only this TEST's own bounded local child.
        process.join(2)
        parent.close()
        child.close()
    assert original.state is before
    assert observe(original, copy("rx")).phase == "matched-copies"


@pytest.mark.parametrize("fork_at", [1, 2], ids=["before-decode", "after-decode"])
def test_fork_inside_current_callback_cannot_resume_parent_observe(fork_at):
    original = session()
    observe(original)
    before, last = original.state, original._last
    ctx = multiprocessing.get_context("fork")
    parent, child = ctx.Pipe(duplex=False)
    spawned, calls = None, 0

    def current():
        nonlocal spawned, calls
        calls += 1
        if calls == fork_at:
            spawned = os.fork()
        return binding()

    try:
        value = original.observe(copy("rx"), expected_revision=1, current=current)
        answer = ("accepted", value.phase)
    except Exception as error:
        answer = (type(error).__name__, str(error))
    if spawned == 0:
        parent.close()
        child.send((answer, original._state is before, original._last is last, calls))
        child.close()
        os._exit(0)
    assert spawned is not None and spawned > 0
    child.close()
    try:
        assert parent.poll(2)
        answer, unchanged, last_unchanged, child_calls = parent.recv()
        assert answer == ("DiagnosticError", "session-owner")
        assert unchanged and last_unchanged and child_calls == fork_at
    finally:
        parent.close()
        _, status = os.waitpid(spawned, 0)
        assert os.waitstatus_to_exitcode(status) == 0
    assert original.state.phase == "matched-copies" and calls == 2
