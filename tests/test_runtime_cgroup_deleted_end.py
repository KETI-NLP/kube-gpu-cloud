"""Synthetic original kernfs unlink markers, never path-absence or GPU authority."""

import pytest
from gpu_platform_agent import runtime_kernel_end as end
from test_runtime_kernel_end import group as group


def test_original_deleted_cgroup_with_nonzero_nlink_is_retired_without_path_adoption(
    group, monkeypatch
):
    held, state = group
    state["nlink"] = 2
    monkeypatch.setattr(end.os, "readlink", lambda _: "/sys/fs/cgroup/original (deleted)")
    held.inspect = lambda: pytest.fail("must not adopt a recreated pathname for original unlink")
    assert end.cgroup_end(held) == {"state": "Retired", "identity": held.original.__dict__}


@pytest.mark.parametrize(
    "link",
    [
        "/sys/fs/cgroup/foreign (deleted)",
        "/sys/fs/cgroup/original-other (deleted)",
        "(unreachable)/sys/fs/cgroup/original (deleted)",
        "/sys/fs/cgroup/original (deleted)\n",
        "/sys/fs/cgroup/original (deleted) (deleted)",
        "/sys/fs/cgroup/original/ (deleted)",
        "anon_inode:[pidfd]",
        "",
        None,
        b"/sys/fs/cgroup/original (deleted)",
    ],
)
def test_opaque_foreign_or_nonexact_link_cannot_be_retirement(group, monkeypatch, link):
    held, state = group
    state["nlink"] = 2
    monkeypatch.setattr(end.os, "readlink", lambda _: link)
    with pytest.raises(ValueError):
        end.cgroup_end(held)


@pytest.mark.parametrize("error", [FileNotFoundError(), PermissionError(), OSError("TEST secret")])
def test_unreadable_original_magiclink_is_not_path_absence_success(group, monkeypatch, error):
    held, state = group
    state["nlink"] = 2

    def unreadable(_):
        raise error

    monkeypatch.setattr(end.os, "readlink", unreadable)
    with pytest.raises(OSError):
        end.cgroup_end(held)


@pytest.mark.parametrize("link", ["/sys/fs/cgroup/original", "/sys/fs/cgroup/original (deleted)"])
def test_link_transition_during_end_is_not_a_cached_positive(group, monkeypatch, link):
    held, state = group
    state["nlink"] = 2
    calls = []

    def drifting(_):
        calls.append(None)
        return link if len(calls) == 1 else "/sys/fs/cgroup/foreign"

    monkeypatch.setattr(end.os, "readlink", drifting)
    with pytest.raises(ValueError):
        end.cgroup_end(held)
    assert len(calls) == 2


@pytest.mark.parametrize("fault", ["owner", "group", "original", "policy", "FD"])
def test_final_original_handle_policy_rechecked_after_kernel_reads(group, monkeypatch, fault):
    held, state = group
    state["nlink"] = 2
    calls = []

    def changed(_):
        calls.append(None)
        if len(calls) == 2:
            if fault == "owner":
                held.owner_pid += 1
            elif fault == "group":
                held.group = "/foreign"
            elif fault == "original":
                held.original = None
            elif fault == "policy":
                held.policy = None
            else:
                held.fd += 1
        return "/sys/fs/cgroup/original (deleted)"

    monkeypatch.setattr(end.os, "readlink", changed)
    with pytest.raises(ValueError):
        end.cgroup_end(held)


def test_live_group_with_literal_deleted_suffix_is_empty_not_retired(group, monkeypatch):
    held, state = group
    state["nlink"] = 2
    held.group += " (deleted)"
    held.policy = held.group, held.original, held.owner_pid
    monkeypatch.setattr(end.os, "readlink", lambda _: "/sys/fs/cgroup" + held.group)
    assert end.cgroup_end(held)["state"] == "Empty"


def test_legacy_zero_link_count_positive_does_not_require_a_new_proc_read(group, monkeypatch):
    held, _ = group
    monkeypatch.setattr(end.os, "readlink", lambda _: pytest.fail("legacy kernel-positive path"))
    assert end.cgroup_end(held)["state"] == "Retired"
