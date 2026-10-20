"""Exact kernel-owned inherited-policy entry/return, SAME original native slot.

Reuse that slot's otherwise empty descriptor row and private active +24 word.
No user-memory helper, pointer export, map, lookup/adoption or READS whitelist.
Only the explicit diagnostic native class enables the descriptor extension.
"""

import struct

from gpu_platform_agent import rm_dispatch_history as history
from gpu_platform_agent.gsp_free_copy_program import _CopyProgram
from gpu_platform_agent.runtime_rm_cleanup_probe import check

SYMBOL = b"cliresCtrlCmdClientSetInheritedSharePolicy_IMPL\0"


def descriptor_branch(p, entry):
    e, b = p.emit, p.branch
    e(0x79, dst=1, src=10, off=-144)
    b(0x55, "policy-descriptor-done", dst=1, imm=6)
    e(0x61, dst=1, src=10, off=-120)
    b(0x55, "policy-descriptor-done", dst=1, imm=0xD04)
    for offset, value in ((-116, 0), (-112, 12)):
        e(0x61, dst=1, src=10, off=offset)
        b(0x55, "error", dst=1, imm=value)
    e(0x61, dst=1, src=10, off=-128)
    e(0x61, dst=2, src=10, off=-124)
    b(0x5D, "error", dst=1, src=2)
    if entry:
        for off in range(0, 56, 8):
            e(0x79, dst=1, src=9, off=off)
            b(0x55, "error", dst=1, imm=0)
        e(0x7A, dst=9, off=48, imm=2)
    else:
        for off, value in ((48, 2), (40, 15)):
            e(0x79, dst=1, src=9, off=off)
            b(0x55, "error", dst=1, imm=value)
        e(0x79, dst=1, src=9, off=32)
        e(0x61, dst=2, src=10, off=-104)
        b(0x5D, "error", dst=1, src=2)
    b(0x05, "descriptor-publish")
    p.label("policy-descriptor-done")


def instructions(state, rows, active, descriptors, scope, kind):
    check(kind in {"policy-entry", "policy-return"})
    check(all(type(f) is int and 0 <= f < 2**31 for f in (state, rows, active, descriptors)))
    check(len({state, rows, active, descriptors}) == 4)
    p = _CopyProgram()
    e, b = p.emit, p.branch
    entry = kind == "policy-entry"
    e(0xBF, dst=6, src=1)
    e(0x7A, dst=10, off=-136, imm=0)
    e(0x62, dst=10, off=-4, imm=0)
    p.map(state)
    p.address(2, -4)
    e(0x85, imm=1)
    b(0x15, "exit", dst=0, imm=0)
    e(0xBF, dst=7, src=0)

    def current():
        history._guard(p, scope)
        e(0xB7, dst=1, imm=scope.level)
        e(0x85, imm=123)
        p.constant(1, scope.group_id)
        b(0x5D, "exit", dst=0, src=1)

    current()
    e(0xB7, dst=1, imm=1)
    e(0xDB, dst=7, src=1, off=32)
    e(0x7A, dst=10, off=-136, imm=1)
    current()
    e(0x85, imm=14)
    e(0x7B, dst=10, src=0, off=-16)
    p.map(active)
    p.address(2, -16)
    e(0x85, imm=1)
    b(0x15, "error", dst=0, imm=0)
    e(0xBF, dst=8, src=0)
    for off, value in ((16, 0x2A), (20, 32)):
        e(0x61, dst=1, src=8, off=off)
        b(0x55, "error", dst=1, imm=value)
    e(0x79, dst=1, src=8, off=8)
    b(0x15, "error", dst=1, imm=0)
    e(0x79, dst=1, src=8, off=0)
    b(0x15, "error", dst=1, imm=0)
    e(0x07, dst=1, imm=-1)
    b(0x35, "error", dst=1, imm=1024)
    e(0x63, dst=10, src=1, off=-4)
    p.map(rows)
    p.address(2, -4)
    e(0x85, imm=1)
    b(0x15, "error", dst=0, imm=0)
    for off, value in ((112, 1), (24, 0), (40, 6), (56, 0xD04), (60, 0), (64, 12)):
        e(0x61 if off in {40, 56, 60, 64} else 0x79, dst=1, src=0, off=off)
        b(0x55, "error", dst=1, imm=value)
    e(0x79, dst=1, src=0, off=8)
    e(0x79, dst=2, src=10, off=-16)
    b(0x5D, "error", dst=1, src=2)
    e(0x61, dst=1, src=0, off=48)
    e(0x61, dst=2, src=0, off=52)
    b(0x5D, "error", dst=1, src=2)
    p.map(descriptors)
    p.address(2, -4)
    e(0x85, imm=1)
    b(0x15, "error", dst=0, imm=0)
    e(0xBF, dst=9, src=0)
    for off, value in ((48, 2), (56, 1)):
        e(0x79, dst=1, src=9, off=off)
        b(0x55, "error", dst=1, imm=value)
    # Claim once, before reading kernel params. Reentry/repeated return is Gap.
    e(0xB7, imm=0 if entry else 3)
    e(0xB7, dst=1, imm=1 if entry else 7)
    e(0xDB, dst=9, src=1, off=40, imm=0xF1)
    b(0x55, "error", dst=0, imm=0 if entry else 3)
    if entry:
        e(0x79, dst=3, src=6, off=8)  # exact public kernel handler pParams
        b(0x15, "error", dst=3, imm=0)
        e(0xBF, dst=1, src=3)
        e(0x57, dst=1, imm=3)
        b(0x55, "error", dst=1, imm=0)
        e(0xB7, imm=0)
        e(0xDB, dst=8, src=3, off=24, imm=0xF1)
        b(0x55, "error", dst=0, imm=0)
    else:
        e(0x79, dst=3, src=8, off=24)
        b(0x15, "error", dst=3, imm=0)
    e(0x7B, dst=10, src=3, off=-24)
    e(0x7A, dst=10, off=-48, imm=0)
    e(0x7A, dst=10, off=-40, imm=0)
    p.read(-48, 8, 3, 0)
    e(0x79, dst=3, src=10, off=-24)
    p.read(-40, 3, 3, 8)  # NvU16 type + NvU8 action; NEVER padding byte11
    current()
    for source, dest in ((-48, 0 if entry else 16), (-40, 8 if entry else 24)):
        e(0x79, dst=1, src=10, off=source)
        e(0x7B, dst=9, src=1, off=dest)
    if not entry:
        e(0x61, dst=1, src=6, off=0)
        e(0x7B, dst=9, src=1, off=32)
        e(0x79, src=10, off=-24)
        e(0xB7, dst=1, imm=0)
        e(0xDB, dst=8, src=1, off=24, imm=0xF1)
        e(0x79, dst=1, src=10, off=-24)
        b(0x5D, "error", dst=0, src=1)
    e(0xB7, imm=1 if entry else 7)
    e(0xB7, dst=1, imm=3 if entry else 15)
    e(0xDB, dst=9, src=1, off=40, imm=0xF1)
    b(0x55, "error", dst=0, imm=1 if entry else 7)
    b(0x05, "exit")
    p.label("error")
    e(0xB7, dst=1, imm=1)
    e(0xDB, dst=7, src=1, off=48, imm=0x40)
    p.label("exit")
    e(0x79, dst=1, src=10, off=-136)
    b(0x15, "done", dst=1, imm=0)
    e(0xB7, dst=1, imm=-1)
    e(0xDB, dst=7, src=1, off=32)
    p.label("done")
    e(0xB7, imm=0)
    e(0x95)
    for i, name, op, dst, src, imm in p.branches:
        p.code[i] = struct.pack("=BBhi", op, dst | src << 4, p.labels[name] - i - 1, imm)
    check(len(p.code) < 512)
    return b"".join(p.code)
