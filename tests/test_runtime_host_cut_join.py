"""Positive cut joins, explicit TEST scalar frames; never GPU authority."""

import stat
from dataclasses import replace

import pytest
from gpu_platform_agent import runtime_host_metadata as m
from gpu_platform_agent import runtime_host_metadata_programs as code
from gpu_platform_agent.runtime_task_file_layout import TaskFileObservationError
from test_runtime_host_metadata import end, fd, vma
from test_runtime_host_metadata import session as session


def known(*rows):
    initial = m.Task(1, 1, 10, False, True, False, True)
    return {(row.pid, row.tid): row for row in (initial, *rows)}


USER = m.Task(100, 100, 20, True, True, True, True)


def observed(*, pid=100, tid=100, birth=20, gpu=False, file=True, mapping=True):
    file_row = fd(pid, tid, birth, mode=(stat.S_IFCHR if gpu else stat.S_IFREG) | 0o600)
    vma_row = vma(pid, tid, birth, anonymous=not gpu)
    files = m.decode_tables(
        (file_row if file else b"") + end(m.RECORD, m.MAGIC, sid=2, count=int(file)),
        None,
        {195},
    )
    vmas = m.decode_tables(
        (vma_row if mapping else b"")
        + end(code.VMA_RECORD, code.VMA_MAGIC, sid=3, count=int(mapping)),
        None,
        {195},
        vma=True,
    )
    return files, vmas


def joined(before, after, **options):
    return m.assemble_cut(before, after, *observed(**options), {195})


@pytest.mark.parametrize("coverage", ["opening", "closing", "both", "direct-only"])
def test_new_or_departed_non_GPU_task_requires_positive_complete_object_tables(coverage):
    before = known(USER) if coverage in {"opening", "both"} else known()
    after = known(USER) if coverage in {"closing", "both"} else known()
    result, holders, births, tasks, counts = joined(before, after)
    assert result[100, 100] == m.Metadata((), (), 1, 1)
    assert holders == {} and births[100, 100] == 20 and counts == (2, 1, 1)
    assert ((100, 100) in tasks) == (coverage != "direct-only")


def test_transient_private_thread_uses_its_own_tables_never_guessed_leader_alias():
    result, holders, births, tasks, counts = joined(known(), known(), tid=101, birth=21)
    assert result[100, 101] == m.Metadata((), (), 1, 1)
    assert (100, 100) not in result and (100, 101) not in tasks
    assert births[100, 101] == 21 and holders == {} and counts == (2, 1, 1)


def test_new_shared_thread_uses_positive_closing_pointer_equality():
    child = replace(USER, tid=101, birth_ns=21)
    result, holders, *_ = joined(known(USER), known(USER, child))
    assert result[100, 100] == result[100, 101] == m.Metadata((), (), 1, 1)
    assert not holders


@pytest.mark.parametrize("missing", ["file", "mapping", "both"])
def test_unbound_rows_preserve_UNKNOWN_opposite_kind_not_positive_empty_or_exit(missing):
    # Missing both rows is not a known task: no result is manufactured for it.
    files, vmas = observed(
        file=missing not in {"file", "both"}, mapping=missing not in {"mapping", "both"}
    )
    if missing == "both":
        result, *_ = m.assemble_cut(known(), known(), files, vmas, {195})
        assert (100, 100) not in result
    else:
        result, holders, births, tasks, _ = m.assemble_cut(known(), known(), files, vmas, {195})
        value = result[100, 100]
        assert value.fd_table_observed == (missing != "file")
        assert value.vma_table_observed == (missing != "mapping")
        assert (value.fd_count, value.vma_count) == (
            int(missing != "file"),
            int(missing != "mapping"),
        )
        assert births[100, 100] == 20 and (100, 100) not in tasks and not holders


@pytest.mark.parametrize("coverage", ["opening", "direct-only"])
def test_GPU_holder_without_positive_closing_incarnation_is_never_accepted(coverage):
    before = known(USER) if coverage == "opening" else known()
    with pytest.raises(TaskFileObservationError):
        joined(before, known(), gpu=True)


def test_new_GPU_holder_is_metadata_only_and_keeps_exact_closing_identity():
    result, holders, *_ = joined(known(), known(USER), gpu=True)
    assert result[100, 100].fds and result[100, 100].vmas
    assert holders[100, 100] == (20, result[100, 100].fds, result[100, 100].vmas, USER)


@pytest.mark.parametrize("change", ["birth", "files", "mm", "shared-files", "shared-mm"])
def test_different_incarnation_or_sharing_flags_are_not_reconciled_by_absence(change):
    field = {"birth": "birth_ns", "shared-files": "shared_files", "shared-mm": "shared_mm"}.get(
        change, change
    )
    after = replace(USER, **{field: 21 if change == "birth" else False})
    with pytest.raises(TaskFileObservationError):
        joined(known(USER), known(after))


@pytest.mark.parametrize("change", ["FD-birth", "VMA-birth", "task-birth", "other-tgid-same-tid"])
def test_all_deferred_rows_are_bound_not_filtered_to_the_opening_task_set(change):
    files, vmas = observed()
    after = known(USER)
    if change in {"FD-birth", "VMA-birth"}:
        stream = files if change == "FD-birth" else vmas
        stream[3][100, 100] = 99
    elif change == "task-birth":
        after = known(replace(USER, birth_ns=99))
    else:
        after[200, 100] = replace(USER, pid=200)
    with pytest.raises(TaskFileObservationError):
        m.assemble_cut(known(), after, files, vmas, {195})


def test_missing_known_mm_cannot_be_completed_by_anonymous_or_empty_EOF(monkeypatch):
    monkeypatch.setattr(m, "device_descriptors", lambda *_args, **_kw: ([], 0))
    with pytest.raises(TaskFileObservationError):
        joined(known(USER), known(USER), file=False, mapping=False)


def test_empty_files_still_require_existing_positive_empty_reader(monkeypatch):
    monkeypatch.setattr(m, "device_descriptors", lambda *_args, **_kw: ([], 1))
    with pytest.raises(TaskFileObservationError):
        joined(known(USER), known(USER), file=False)
    calls = []

    def empty(pid, tid, protected, **_kw):
        calls.append((pid, tid, protected))
        return [], 0

    monkeypatch.setattr(m, "device_descriptors", empty)
    result, *_ = joined(known(USER), known(USER), file=False)
    assert result[100, 100] == m.Metadata((), (), 0, 1) and calls == [(100, 100, {195})]


@pytest.mark.parametrize("kind", ["fd", "vma"])
def test_deferred_decoder_still_rejects_intra_stream_birth_reuse(kind):
    if kind == "fd":
        raw = fd(number=4) + fd(birth=99, number=5, seq=1) + end(m.RECORD, m.MAGIC, sid=2, count=2)
    else:
        raw = (
            vma(total=2)
            + vma(birth=99, start=8192, stop=12288, total=2, seq=1)
            + end(code.VMA_RECORD, code.VMA_MAGIC, sid=3, count=2)
        )
    with pytest.raises(TaskFileObservationError):
        m.decode_tables(raw, None, {195}, vma=kind == "vma")


def test_finish_uses_full_fresh_cut_after_permission_IO_not_just_task_equality(session):
    with m.HostMetadataObservation({195}) as held:
        initial = held.collect()
        assert session["captures"] == 4 and initial[100, 100].fds
        session["fault"] = "protected-FD"
        with pytest.raises(TaskFileObservationError):
            held.finish()
        assert session["captures"] == 8 and not held.finished


def test_join_failure_retains_fixed_code_label_not_task_values_or_exception_text():
    from gpu_platform_agent.runtime_startup_diagnostic import census_failure_locations

    with pytest.raises(TaskFileObservationError) as caught:
        joined(known(USER), known(), gpu=True)
    locations = census_failure_locations(caught.value)
    assert locations and {row["component"] for row in locations} == {"census:global-coverage-join"}
    assert all(set(row) == {"component", "line", "error_kind"} for row in locations)


@pytest.mark.parametrize(
    "change",
    [
        "non-GPU-new",
        "non-GPU-exit",
        "non-GPU-between-cuts",
        "direct-only",
        "new-GPU",
        "lost-GPU",
        "birth",
        "uncovered",
    ],
)
def test_two_complete_cuts_only_allow_fully_observed_non_GPU_churn(session, monkeypatch, change):
    kernel = session["kernel"]
    original_iterator = kernel.iterator

    def iterator(link):
        descriptor = original_iterator(link)
        _, _, n = kernel.streams[descriptor]
        user = (
            replace(USER, pid=200, tid=200) if change == "non-GPU-between-cuts" and n >= 5 else USER
        )
        if change == "birth" and n >= 5:
            user = replace(user, birth_ns=21)
        gpu = change == "new-GPU" and n >= 5 or change == "lost-GPU" and n <= 4
        if n in {1, 4, 5, 8}:
            include = not (
                change == "direct-only"
                or change == "non-GPU-new"
                and n == 1
                or change == "non-GPU-exit"
                and n == 8
            )
            rows = list(known(user).values() if include else known().values())
            wire = b"".join(
                code.TASK_RECORD.pack(
                    code.TASK_MAGIC,
                    1,
                    n,
                    i,
                    task.pid,
                    task.tid,
                    task.birth_ns,
                    int(task.files),
                    int(task.shared_files),
                    int(task.mm),
                    int(task.shared_mm),
                    0,
                )
                for i, task in enumerate(rows)
            ) + end(sid=n, count=len(rows))
        elif n in {2, 6}:
            wire = fd(
                user.pid,
                user.tid,
                user.birth_ns,
                sid=n,
                mode=(stat.S_IFCHR if gpu else stat.S_IFREG) | 0o600,
            ) + end(m.RECORD, m.MAGIC, sid=n)
        else:
            wire = (
                b""
                if change == "uncovered" and n == 7
                else vma(user.pid, user.tid, user.birth_ns, sid=n, anonymous=not gpu)
            ) + end(
                code.VMA_RECORD,
                code.VMA_MAGIC,
                sid=n,
                count=0 if change == "uncovered" and n == 7 else 1,
            )
        kernel.streams[descriptor] = [wire, 0, n]
        return descriptor

    monkeypatch.setattr(kernel, "iterator", iterator)
    with m.HostMetadataObservation({195}) as held:
        initial = held.collect()
        assert session["captures"] == 4 and (100, 100) in initial
        if change.startswith("non-GPU-") or change == "direct-only":
            held.finish()
            assert held.finished and held.final_counts == (2, 1, 1)
        else:
            with pytest.raises(TaskFileObservationError):
                held.finish()
            assert not held.finished
        assert session["captures"] == 8


def test_failed_finish_cannot_recapture_until_green_or_reuse_partial_results(session):
    with m.HostMetadataObservation({195}) as held:
        held.collect()
        session["fault"] = "read"
        # Select the closed product read port after first cut, not an invented
        # missing PID. This failure must consume the single finish attempt.
        original = held._capture

        def denied(kind):
            if kind == "task_file":
                raise OSError("TEST read failure")
            return original(kind)

        held._capture = denied
        with pytest.raises(TaskFileObservationError):
            held.finish()
        count = session["captures"]
        held._capture = original
        with pytest.raises(TaskFileObservationError):
            held.finish()
        assert session["captures"] == count and held.finish_attempted and not held.finished
