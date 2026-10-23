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


@pytest.mark.parametrize("stage", ["before", "active", "after"])
def test_revocation_never_returns_report_and_owned_cleanup_survives(port, stage):
    s, current = port
    s.revoke = stage
    with pytest.raises(PermissionError):
        m.probe(boot_id="TEST-boot", gpu_uuid="TEST-GPU", current=current)
    if stage != "before":
        assert s.closed
