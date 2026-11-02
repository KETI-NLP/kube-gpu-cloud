"""Fixed original-cut failure branches, no task data or authority in diagnostics."""

from dataclasses import replace
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_host_metadata as m
from gpu_platform_agent.runtime_startup_diagnostic import census_failure_locations
from gpu_platform_agent.runtime_task_file_layout import TaskFileObservationError
from test_runtime_host_cut_join import USER, joined, known
from test_runtime_host_metadata import end, fd, vma
from test_runtime_host_metadata import session as session


@pytest.mark.parametrize("kind", ["opening", "closing", "leader", "shared", "private", "null"])
def test_mm_failure_branch_is_closed_and_reports_no_task_values(kind):
    task = m.Task(123456, 123456, 987654321, True, True, True, True)
    if kind in {"shared", "private"}:
        task = replace(task, tid=123457, shared_mm=kind == "shared")
    if kind == "null":
        task = replace(task, mm=False)
    key = task.pid, task.tid
    before = {} if kind == "closing" else {key: task}
    after = {} if kind == "opening" else {key: task}
    with pytest.raises(TaskFileObservationError) as caught:
        m.require_vma_coverage(task, int(kind == "null"), before, after)
    result = census_failure_locations(caught.value)
    assert {r["component"] for r in result} == {f"census:mm-{kind}-gap"}
    assert all(set(r) == {"component", "line", "error_kind"} for r in result)
    assert "123456" not in str(result) and "987654321" not in str(result)


@pytest.mark.parametrize("mm,count", [(True, 1), (True, 9), (False, 0)])
def test_positive_mm_contract_is_unchanged(mm, count):
    task = m.Task(123, 123, 10, True, True, mm, True)
    m.require_vma_coverage(task, count, {(123, 123): task}, {(123, 123): task})


@pytest.mark.parametrize("kind", ["file", "mapping"])
def test_unbound_protected_rows_never_gain_permission_from_unknown_opposite_kind(kind):
    with pytest.raises(TaskFileObservationError):
        joined(known(), known(), gpu=True, file=kind == "file", mapping=kind == "mapping")


@pytest.mark.parametrize("kind", ["file", "mapping"])
def test_complete_global_stream_retains_transient_row_and_unknown_opposite_provenance(
    session, monkeypatch, kind
):
    kernel = session["kernel"]
    original = kernel.iterator

    def iterator(link):
        descriptor = original(link)
        wire, _, n = kernel.streams[descriptor]
        if kind == "file" and n == 2:
            import stat

            wire = (
                wire[: -m.RECORD.size]
                + fd(200, 200, 30, sid=n, seq=2, mode=stat.S_IFREG | 0o600)
                + end(m.RECORD, m.MAGIC, sid=n, count=3)
            )
        if kind == "mapping" and n == 3:
            from gpu_platform_agent import runtime_host_metadata_programs as code

            wire = (
                wire[: -code.VMA_RECORD.size]
                + vma(200, 200, 30, sid=n, seq=3, anonymous=True)
                + end(code.VMA_RECORD, code.VMA_MAGIC, sid=n, count=4)
            )
        kernel.streams[descriptor] = [wire, 0, n]
        return descriptor

    monkeypatch.setattr(kernel, "iterator", iterator)
    with m.HostMetadataObservation({195}) as observation:
        value = observation.collect()[200, 200]
        assert value.fd_table_observed == (kind == "file")
        assert value.vma_table_observed == (kind == "mapping")
        assert value.fd_count + value.vma_count == 1
        assert not value.fds and not value.vmas and (200, 200) not in observation.tasks
        observation.finish()
        assert observation.finished and session["captures"] == 8


@pytest.mark.parametrize(
    "damage", [None, "opening-only", "known-task", "protected", "count", "flag", "empty"]
)
def test_admission_consumer_does_not_turn_partial_rows_into_task_or_permission(monkeypatch, damage):
    from gpu_platform_agent import runtime_gpu_kernel_custody as custody

    key, calls = (200, 200), []
    value = m.Metadata((), (), 1, 0, True, False)
    if damage == "opening-only":
        value = m.Metadata((), (), 0, 0, False, False)
    if damage == "protected":
        value = replace(value, fds=((4, 1, 2, 195, 255),))
    elif damage == "count":
        value = replace(value, vma_count=1)
    elif damage == "flag":
        value = replace(value, fd_table_observed=1)
    elif damage == "empty":
        value = replace(value, fd_count=0)

    class ExplicitTESTObservation:
        def __init__(self, _protected):
            self.tasks = {key: USER} if damage in {"known-task", "opening-only"} else {}
            self.closing_tasks = {key: USER} if damage == "known-task" else {}

        def collect(self):
            return {key: value}

        def finish(self):
            calls.append("finish")

        def current(self):
            calls.append("current")

        def __enter__(self):
            return self

        def __exit__(self, *_):
            calls.append("close")

    monkeypatch.setattr(m, "HostMetadataObservation", ExplicitTESTObservation)
    monkeypatch.setattr(custody, "original_infrastructure", lambda *_: None)
    monkeypatch.setattr(
        custody, "bounded_read", lambda *_: pytest.fail("No inferred task or permission")
    )
    owner = SimpleNamespace(
        creator_identity=SimpleNamespace(pid=1), daemon_identity=SimpleNamespace(pid=2)
    )
    if damage in {None, "opening-only"}:
        assert custody._foreign_fds(owner, object(), {195}, None) is None
        assert calls == ["finish", "current", "close"]
    else:
        with pytest.raises(custody.GPUKernelCustodyError):
            custody._foreign_fds(owner, object(), {195}, None)
        assert calls == ["close"]


@pytest.mark.parametrize("kind", ["none", "file", "mapping"])
def test_opening_only_task_facts_do_not_invent_a_current_or_empty_opposite_table(kind):
    result, holders, _, tasks, _ = joined(
        known(USER), known(), file=kind == "file", mapping=kind == "mapping"
    )
    value = result[100, 100]
    assert value.fd_table_observed == (kind == "file")
    assert value.vma_table_observed == (kind == "mapping")
    assert tasks[100, 100] == USER and not holders and not value.fds and not value.vmas


def test_product_capture_keeps_opening_only_task_with_two_unknown_tables(session, monkeypatch):
    from gpu_platform_agent import runtime_host_metadata_programs as code
    from test_runtime_host_metadata import task

    kernel = session["kernel"]
    original = kernel.iterator

    def iterator(link):
        descriptor = original(link)
        wire, _, n = kernel.streams[descriptor]
        if n == 1:
            wire = (
                wire[: -code.TASK_RECORD.size]
                + task(200, 200, 30, 1, 1, 1, 1, sid=n, seq=5)
                + end(sid=n, count=6)
            )
        kernel.streams[descriptor] = [wire, 0, n]
        return descriptor

    monkeypatch.setattr(kernel, "iterator", iterator)
    with m.HostMetadataObservation({195}) as observation:
        value = observation.collect()[200, 200]
        assert (200, 200) in observation.tasks and (200, 200) not in observation.closing_tasks
        assert value == m.Metadata((), (), 0, 0, False, False)
        observation.finish()
        assert observation.finished and session["captures"] == 8
