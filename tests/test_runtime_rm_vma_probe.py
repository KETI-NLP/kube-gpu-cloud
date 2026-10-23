"""Local fixed probe orchestration with a fake VMA port; not pilot evidence."""

from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_rm_vma_probe as m


@pytest.fixture
def port(monkeypatch):
    s = SimpleNamespace(events=[], revoke=None, active=False, closed=False)

    def original():
        s.events.append("current")
        if s.revoke == ("active" if s.active else "after" if s.closed else "before"):
            raise PermissionError

    def context(boot, current, *, driver, thread_bound):
        assert boot == "TEST-boot" and current is original and driver and thread_bound
        original()
        return original, 1, 2

    class Owned:
        def __init__(self, GPU, current):
            assert GPU == "TEST-GPU"
            self.current = current

        def __enter__(self):
            self.current()
            s.active = True
            return self

        def __exit__(self, *_):
            s.active = False
            s.closed = True

        def report(self):
            assert s.closed
            return dict(whole_return_or_fence_or_accounting_authority=False)

    monkeypatch.setattr(m, "_context", context)
    monkeypatch.setattr(m, "_compiled_profile", lambda current: s.events.append("compiled"))
    monkeypatch.setattr(m, "_loaded_profile", lambda current: s.events.append("loaded"))
    monkeypatch.setattr(m, "OwnRMUserMapping", Owned)
    return s, original


def test_existing_pinned_context_then_exact_owned_mapping_and_final_current(port):
    s, current = port
    assert m.probe(boot_id="TEST-boot", gpu_uuid="TEST-GPU", current=current) == {
        "whole_return_or_fence_or_accounting_authority": False
    }
    assert s.closed and s.events.count("compiled") == 1 and s.events.count("loaded") == 4


def test_default_mapping_does_not_require_or_execute_clone_preflight(port, monkeypatch):
    from gpu_platform_agent import runtime_rm_vma_clone as clone

    s, current = port
    monkeypatch.setattr(clone, "preflight", lambda: pytest.fail("default never clones"))
    assert m.probe(boot_id="TEST-boot", gpu_uuid="TEST-GPU", current=current) == {
        "whole_return_or_fence_or_accounting_authority": False
    }
    assert s.closed and s.events.count("compiled") == 1


@pytest.mark.parametrize("stage", ["before", "active", "after"])
def test_revocation_never_returns_report_and_owned_cleanup_survives(port, stage):
    s, current = port
    s.revoke = stage
    with pytest.raises(PermissionError):
        m.probe(boot_id="TEST-boot", gpu_uuid="TEST-GPU", current=current)
    if stage != "before":
        assert s.closed


@pytest.mark.parametrize("value", [None, 0, 1, "yes", [], {}])
def test_clone_opt_in_requires_explicit_bool_before_any_context_or_GPU_port(port, value):
    s, current = port
    with pytest.raises(ValueError):
        m.probe(boot_id="TEST-boot", gpu_uuid="TEST-GPU", current=current, clone=value)
    assert not s.events and not s.closed


def test_clone_closes_parent_while_original_alias_is_held_then_checks_final_current(
    port, monkeypatch
):
    from gpu_platform_agent import runtime_rm_vma_clone as clone

    s, current = port
    old = m.OwnRMUserMapping

    class Parent(old):
        def close(self):
            s.closed = True
            s.events.append("parent-close")

    class Alias:
        def __init__(self, parent):
            assert type(parent) is Parent
            self.parent = parent
            self.closed = False

        def __enter__(self):
            s.events.append("alias-held")
            return self

        def parent_closed(self):
            assert s.closed and not self.closed
            s.events.append("parent-closed-alias-held")

        def __exit__(self, *_):
            self.closed = True
            s.events.append("alias-close")

        def report(self):
            assert self.closed and s.events[-2:] == ["current", "loaded"]
            return dict(complete_FD_VMA_or_physical_or_accounting_authority=False)

    monkeypatch.setattr(m, "OwnRMUserMapping", Parent)
    monkeypatch.setattr(clone, "OwnedVMAClone", Alias)
    result = m.probe(boot_id="TEST-boot", gpu_uuid="TEST-GPU", current=current, clone=True)
    assert result["clone"]["complete_FD_VMA_or_physical_or_accounting_authority"] is False
    events = [
        e
        for e in s.events
        if e in {"alias-held", "parent-close", "parent-closed-alias-held", "alias-close"}
    ]
    assert events == ["alias-held", "parent-close", "parent-closed-alias-held", "alias-close"]


@pytest.mark.parametrize("unsupported", ["threaded", "pidfd-open", "pidfd-signal"])
def test_clone_environment_rejected_before_context_or_owned_GPU_mapping(
    port, monkeypatch, unsupported
):
    import os
    import signal
    import threading

    from gpu_platform_agent import runtime_rm_vma_clone as clone

    s, current = port
    release = threading.Event()
    worker = None
    if unsupported == "threaded":
        worker = threading.Thread(target=release.wait)
        worker.start()
    elif unsupported == "pidfd-open":
        monkeypatch.setattr(
            clone,
            "os",
            SimpleNamespace(**{n: getattr(os, n) for n in dir(os)} | {"pidfd_open": None}),
        )
    else:
        monkeypatch.setattr(
            clone,
            "signal",
            SimpleNamespace(
                **{n: getattr(signal, n) for n in dir(signal)} | {"pidfd_send_signal": None}
            ),
        )
    try:
        with pytest.raises(ValueError):
            m.probe(boot_id="TEST-boot", gpu_uuid="TEST-GPU", current=current, clone=True)
        assert s.events == []
        assert not s.active and not s.closed
    finally:
        release.set()
        if worker is not None:
            worker.join()
