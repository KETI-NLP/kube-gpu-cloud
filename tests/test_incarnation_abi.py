"""Pinned ABI DATA and closed emitted recipes, not live lifetime authority."""

import struct

import pytest
from gpu_platform_agent import gsp_queue_incarnation_program as program
from gpu_platform_agent import gsp_reply_recognition as reply
from gpu_platform_agent import rm_gsp_call_copies as copies
from test_gsp_program_cfg import unreachable
from test_gsp_queue_incarnation import COPY_TARGETS, REPLY_TARGETS, TARGETS, VM

from scripts.verify_gsp_queue_incarnation_abi import verify


@pytest.mark.parametrize("raw", [b"", b"\x7fELF", bytes(64), b"\x7fELF\x02\x01" + bytes(100)])
def test_unpinned_module_never_selects_private_MQI_register_recipes(tmp_path, raw):
    path = tmp_path / "module-data"
    path.write_bytes(raw)
    with pytest.raises(ValueError):
        verify(path)


def test_new_program_stack_accesses_aligned_and_all_CFGs_reachable():
    vm = VM()
    codes = [
        program.instructions(17, (24, 25), (28, 29, 30), vm.scope, TARGETS, k)
        for k in ("queue-memset", "queue-free")
    ]
    codes += [
        copies.instructions(
            17,
            18,
            19,
            20,
            21,
            vm.scope,
            COPY_TARGETS,
            k,
            queue_maps=(24, 25, 26),
            incarnation_maps=(30, 31),
        )
        for k in ("copy-entry", "copy-return")
    ]
    codes += [
        reply.instructions(
            17,
            18,
            19,
            22,
            23,
            vm.scope,
            REPLY_TARGETS,
            queue_maps=(25, 27),
            incarnation_maps=(30, 32),
        )
    ]
    for code in codes:
        assert not unreachable(code)
        for op, regs, off, _ in struct.iter_unpack("=BBhi", code):
            if (op in {0x7B, 0x7A} and regs & 15 == 10) or (op == 0x79 and regs >> 4 == 10):
                assert off % 8 == 0


@pytest.mark.parametrize("maps", [None, (30,), (30, 30), (17, 31), (True, 31), (30, -1)])
def test_bad_or_aliased_extra_maps_do_not_emit_a_partial_program(maps):
    vm = VM()
    with pytest.raises(ValueError):
        copies.instructions(
            17,
            18,
            19,
            20,
            21,
            vm.scope,
            COPY_TARGETS,
            "copy-entry",
            incarnation_maps=(30, 31) if maps is None else maps,
        )
