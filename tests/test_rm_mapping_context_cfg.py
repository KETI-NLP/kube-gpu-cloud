"""Public bytecode CFG regression only, never kernel/source acceptance."""

import hashlib
import struct

import pytest

from scripts import runtime_vma_verifier_probe as probe


def _cfg(raw):
    """Walk instruction boundaries, not the unused second half of LDIMM64."""
    code = list(struct.iter_unpack("=BBhi", raw))
    valid = set()
    pc = 0
    while pc < len(code):
        valid.add(pc)
        if code[pc][0] == 0x18:
            assert pc + 1 < len(code) and code[pc + 1][:3] == (0, 0, 0)
            pc += 2
        else:
            assert code[pc][0] != 0
            pc += 1
    seen, pending = set(), [0]
    while pending:
        pc = pending.pop()
        assert pc in valid, "branch or fallthrough outside an instruction boundary"
        if pc in seen:
            continue
        seen.add(pc)
        op, _, off, _ = code[pc]
        if op == 0x95:
            continue
        if op == 0x18:
            targets = (pc + 2,)
        elif op == 0x05:
            targets = (pc + 1 + off,)
        elif op & 7 in {5, 6} and op != 0x85:
            targets = (pc + 1, pc + 1 + off)
        else:
            targets = (pc + 1,)
        assert all(target > pc for target in targets), "these fixed programs are loop-free"
        pending.extend(targets)
    return valid - seen


CASES = [
    (profile, row)
    for profile, options in (
        ("six", {}),
        ("ten", dict(joint=True)),
        ("fourteen", dict(joint=True, mapping_context=True)),
    )
    for row in probe.plan(**options)["programs"]
]


@pytest.mark.parametrize("profile,row", CASES, ids=[p + ":" + r["name"] for p, r in CASES])
def test_every_instruction_in_each_production_plan_is_reachable(profile, row):
    assert not _cfg(bytes.fromhex(row["instructions"])), (profile, row["name"])


def _old_duplicate_exit(raw):
    """Reconstruct the exact rejected bytes, including relocated branch offsets."""
    code = list(struct.iter_unpack("=BBhi", raw))
    jump = max(i for i, ins in enumerate(code) if ins[0] == 0x05)
    insert = jump + 1
    destination = jump + 1 + code[jump][2]
    result = []
    for pc, (op, bits, off, imm) in enumerate(code):
        if pc == insert:
            result.append((0x05, 0, destination - insert, 0))
        if op & 7 in {5, 6} and op not in {0x85, 0x95}:
            target = pc + 1 + off
            off = target + (target >= insert) - (pc + (pc >= insert)) - 1
        result.append((op, bits, off, imm))
    return b"".join(struct.pack("=BBhi", *ins) for ins in result)


@pytest.mark.parametrize(
    "name,size,unreachable,old_sha",
    [
        (
            "resolver:return",
            299,
            289,
            "7ec5fd2954aeaa7777d2d08a45b95fb9139fe90396f08253aadee7877ffb3090",
        ),
        (
            "resolver:entry",
            217,
            207,
            "3eb8ecf08ecdc5888d80203beacbd998899b94f2876a2aee857d8420c1881745",
        ),
    ],
)
def test_exact_rejected_resolver_programs_have_one_unreachable_exit(
    name, size, unreachable, old_sha
):
    row = next(
        r for r in probe.plan(joint=True, mapping_context=True)["programs"] if r["name"] == name
    )
    raw = bytes.fromhex(row["instructions"])
    assert len(raw) == size * 8 and not _cfg(raw)
    original = _old_duplicate_exit(raw)
    assert hashlib.sha256(original).hexdigest() == old_sha
    assert _cfg(original) == {unreachable}


def test_other_twelve_programs_are_byte_identical_to_the_actual_accepted_inputs():
    expected = (
        "cebacea616234e42f2bc1cadc844631dc3322cd7c04df9a9d5621fde3a6749fb",
        "0aa2825d904802e6ef212c9b232f2a50f797f7a8423efe309dd6c94a49721389",
        "4b14e25a4bf21322bb9a24ebbc98e3fb29226435cef7ff2d90056293fa5e605f",
        "dfef34ac9b036b7f256b922b5562d262e016bb55d882696a572e21045956b864",
        "41e88eba8857ec903d579a7e29b8a38039cd11f6d5caded35a36f76ed8c40164",
        "a2bc0134d5ac69bc2d93d734358c38455eefe36439fa9762fc91346e215c24cb",
        "d79ffeec246b684b42f02d93c851d942835e82f39ab6eb8478aae08c7c3e0827",
        "b1467c13e74a5db30ef869be17ab7c08ed759ea0d802bb06ab9647bd70308f67",
        "8d3f7bf82f2e8b95789f8128d63ffdbed3d31672d1b3973b8977560d83c3a37c",
        "d53d1cde8f68350da23eeb6c5e84fa0968830f3a5faf4de99aa162de59ac1c2c",
        "b728ff498377d16add3c7db3cd91400b3a8d53699d799da0bed50bb71af43fa9",
        "a59d4a1e9b56aaf888fcce1da87cb7449f29f430cd6c2fe25726984247cde085",
    )
    assert (
        tuple(r["sha256"] for r in probe.plan(joint=True, mapping_context=True)["programs"][:12])
        == expected
    )


@pytest.mark.parametrize(
    "code",
    [
        [(0x05, 0, 2, 0), (0x95, 0, 0, 0)],  # out of bounds
        [(0x05, 0, 1, 0), (0x18, 1, 0, 1), (0, 0, 0, 0), (0x95, 0, 0, 0)],
        [(0xB7, 0, 0, 0)],  # no terminal EXIT
    ],
)
def test_cfg_check_does_not_accept_bad_edges_or_imm64_second_halves(code):
    with pytest.raises(AssertionError, match="instruction boundary"):
        _cfg(b"".join(struct.pack("=BBhi", *ins) for ins in code))
