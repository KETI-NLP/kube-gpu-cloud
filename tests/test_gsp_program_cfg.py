"""Static CFG regression, NOT an actual ARM verifier or attached capture."""

import struct

import pytest
from gpu_platform_agent import gsp_allocation_origin as origin
from gpu_platform_agent import gsp_free_copy_program as free
from gpu_platform_agent.gsp_origin_trace import arm_instructions
from test_gsp_allocation_origin import scope
from test_gsp_free_copy_program import seed


def unreachable(code):
    """Explore both conditional edges; LD_IMM64's second word is not an insn.

    The CPU event interpreter follows one path and can miss dead instructions
    rejected by the real kernel before symbolic verification begins.
    """
    words = list(struct.iter_unpack("=BBhi", code))
    starts, index = set(), 0
    while index < len(words):
        starts.add(index)
        if words[index][0] == 0x18:
            assert index + 1 < len(words) and words[index + 1][:3] == (0, 0, 0)
            index += 2
        else:
            index += 1
    seen, pending = set(), [0]
    while pending:
        index = pending.pop()
        assert index in starts
        if index in seen:
            continue
        seen.add(index)
        op, _, offset, _ = words[index]
        if op == 0x95:
            continue
        if op & 7 == 5 and op != 0x85:
            pending.append(index + 1 + offset)
            if op == 0x05:
                continue
        pending.append(index + (2 if op == 0x18 else 1))
    return starts - seen


def programs():
    selected = scope()
    return [
        pytest.param(origin.instructions(17, selected, "entry"), id="origin-entry"),
        pytest.param(origin.instructions(17, selected, "return"), id="origin-return"),
        pytest.param(arm_instructions(17, selected), id="origin-arm"),
        pytest.param(free.instructions(17, seed(), "entry"), id="free-entry"),
        pytest.param(free.instructions(17, seed(), "return"), id="free-return"),
    ]


@pytest.mark.parametrize("code", programs())
def test_every_emitted_instruction_is_cfg_reachable(code):
    assert unreachable(code) == set()


@pytest.mark.parametrize("kind", ["entry", "return"])
def test_cfg_check_rejects_unreachable_instruction_after_exit(kind):
    code = free.instructions(17, seed(), kind)
    assert unreachable(code + struct.pack("=BBhi", 0x95, 0, 0, 0)) >= {len(code) // 8}
