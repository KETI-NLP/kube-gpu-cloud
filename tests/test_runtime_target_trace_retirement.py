"""Real private inodes/renameat2/unlink/threads; BPF/bpffs positives TEST only."""

import os
from concurrent.futures import ThreadPoolExecutor

import pytest
from gpu_platform_agent import runtime_kubelet_route as move_port
from gpu_platform_agent import runtime_target_trace_pins as m
from test_runtime_target_trace_pins import assert_closed, retained
from test_runtime_target_trace_pins import fixture as fixture


def opened(f):
    receipt = retained(f)
    return f.owner.restore(receipt, before_read=lambda: None)


def test_known_planned_stop_removes_only_originals_no_authority_or_map_write(fixture):
    f = fixture
    r = opened(f)
    unrelated = f.directory / "unrelated-private-data"
    unrelated.write_bytes(b"TEST retained")
    try:
        out = r.retire(before_remove=lambda: None)
        assert out["planned_observation_stop"] and not out["continuity_verified"]
        assert set(out["removed_roles"]) == set(r._fds)
        assert all(out[k] is False for k in m.FALSE)
        assert unrelated.read_bytes() == b"TEST retained"
        assert list(f.directory.iterdir()) == [unrelated]
        for operation in [r.current, r.sample, lambda: r.retire(before_remove=lambda: None)]:
            with pytest.raises(ValueError):
                operation()
    finally:
        r.close()
    assert_closed(list(r._fds.values()))


def test_competing_callers_one_retirement_and_no_retry(fixture):
    f = fixture
    r = opened(f)

    def run(_):
        try:
            return r.retire(before_remove=lambda: None)
        except ValueError:
            return None

    try:
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(run, range(32)))
        assert sum(x is not None for x in results) == 1 and not list(f.directory.iterdir())
    finally:
        r.close()


@pytest.mark.parametrize("when", ["before", "after-rename", "after-unlink"])
def test_revocation_at_effect_boundaries_retains_partial_and_rejects_retry(fixture, when):
    f = fixture
    r = opened(f)
    original_count = len(list(f.directory.iterdir()))

    def current():
        names = [p.name for p in f.directory.iterdir()]
        if (
            when == "before"
            or (when == "after-rename" and any(n.startswith("retired_") for n in names))
            or (when == "after-unlink" and len(names) < original_count)
        ):
            raise ValueError("TEST current delete permission revoked")

    try:
        with pytest.raises(ValueError):
            r.retire(before_remove=current)
        after = sorted(p.name for p in f.directory.iterdir())
        with pytest.raises(ValueError):
            r.retire(before_remove=lambda: None)
        assert sorted(p.name for p in f.directory.iterdir()) == after
        if when == "before":
            assert len(after) == original_count
        elif when == "after-rename":
            assert len(after) == original_count and any(n.startswith("retired_") for n in after)
        else:
            assert len(after) == original_count - 1
    finally:
        r.close()


def test_no_replace_quarantine_collision_preserves_both(fixture):
    f = fixture
    r = opened(f)
    role = r.receipt["pins"][-1]["role"]
    port, _ = r._ports[role]
    q = f.directory / ("retired_" + port.leaf)
    q.write_bytes(b"TEST never overwrite")
    try:
        with pytest.raises(OSError):
            r.retire(before_remove=lambda: None)
        assert q.read_bytes() == b"TEST never overwrite" and (f.directory / port.leaf).exists()
    finally:
        r.close()


def test_raced_foreign_original_after_precheck_is_quarantined_never_deleted(fixture, monkeypatch):
    f = fixture
    r = opened(f)
    original = move_port.move
    replaced = []

    def race(source, name, destination, saved):
        os.rename(name, "original-retained", src_dir_fd=source, dst_dir_fd=source)
        fd = os.open(name, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600, dir_fd=source)
        os.write(fd, b"TEST foreign bytes")
        os.close(fd)
        replaced.append(saved)
        return original(source, name, destination, saved)

    monkeypatch.setattr(move_port, "move", race)
    try:
        with pytest.raises(ValueError):
            r.retire(before_remove=lambda: None)
        assert len(replaced) == 1
        assert (f.directory / replaced[0]).read_bytes() == b"TEST foreign bytes"
        assert (f.directory / "original-retained").exists()
    finally:
        r.close()


def test_post_rename_identity_mode_loss_never_unlinks(fixture, monkeypatch):
    f = fixture
    r = opened(f)
    original = move_port.move
    names = []

    def changed(*args):
        original(*args)
        names.append(args[-1])
        os.chmod(args[-1], 0o640, dir_fd=args[2])

    monkeypatch.setattr(move_port, "move", changed)
    try:
        with pytest.raises(ValueError):
            r.retire(before_remove=lambda: None)
        assert len(names) == 1 and (f.directory / names[0]).exists()
    finally:
        r.close()


def test_fresh_holder_and_fork_never_adopt_consumed_paths(fixture):
    f = fixture
    receipt = retained(f)
    r = f.owner.restore(receipt, before_read=lambda: None)
    pid = os.fork()
    if pid == 0:
        try:
            r.retire(before_remove=lambda: None)
        except ValueError:
            os._exit(91)
        os._exit(92)
    assert os.waitpid(pid, 0)[1] == 91 << 8
    try:
        r.retire(before_remove=lambda: None)
    finally:
        r.close()
    # New holder cannot infer success/adopt an absent original pin.
    with pytest.raises((ValueError, FileNotFoundError)):
        f.fresh().restore(receipt, before_read=lambda: None)
    assert not list(f.directory.iterdir())
