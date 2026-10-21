"""Synthetic NEW declared Root-Free Raw, never rewriting an actual saved Raw."""

from copy import deepcopy
from dataclasses import fields

import pytest
from gpu_platform_agent import rm_root_free_decode as m
from gpu_platform_evidence import runtime_gsp_diagnostic as wire
from test_rm_close_free_decode import material as free_material
from test_rm_task_page_origins import tracescope


def material(scope=None):
    original, extra, _ = free_material(scope)
    fs = original["frames"]
    return dict(
        mode=wire.ROOT_FREE_MODE, frames=(*fs[:24], *fs[-4:], *extra), status=original["status"]
    )


def test_declared_full_provenance_in_one_Raw_keeps_original_Root_and_never_authority():
    scope = tracescope()
    raw = material(scope)
    before = deepcopy(raw)
    value = m.decode(raw, scope, current=lambda: scope)
    assert len(raw["frames"]) == 31 and sum(map(len, raw["frames"])) == 347408
    assert raw == before and len(value.copies) == 2 and len(value.receipts) == 1
    assert value.copies[1].original_Root_invocation == (scope.capture_epoch, 1)
    assert value.copies[1].typed_response_matched and value.copies[1].expected_consumer_observed
    assert (
        not value.close_spans
        and len(value.outer_spans) == 2
        and value.roots[0].source_close_return_observed
    )
    assert all(getattr(value, f.name) is False for f in fields(value) if not f.init)


@pytest.mark.parametrize(
    "fault", ["mode", "short", "order", "native", "inner", "outer", "Free", "current"]
)
def test_every_original_component_and_current_is_checked_after_COMMIT(fault):
    scope = tracescope()
    raw = material(scope)
    fs = list(raw["frames"])
    if fault == "mode":
        raw["mode"] = wire.OUTER_CLOSE_MODE
    elif fault == "short":
        fs.pop()
    elif fault == "order":
        fs[-1], fs[-2] = fs[-2], fs[-1]
    elif fault in {"native", "inner", "outer", "Free"}:
        index = {"native": 0, "inner": 24, "outer": 26, "Free": 28}[fault]
        data = bytearray(fs[index])
        data[-1] ^= 1
        fs[index] = bytes(data)
    with pytest.raises(ValueError):
        m.decode(
            dict(raw, frames=tuple(fs)),
            scope,
            current=lambda: None if fault == "current" else scope,
        )
