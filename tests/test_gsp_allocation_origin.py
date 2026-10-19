"""CPU bytecode model, fake addresses/cgroup/packets; NOT original source proof."""

import dataclasses
import struct

import pytest
from gpu_platform_agent import gsp_allocation_origin as m
from gpu_platform_agent.gsp_free_diagnostic import DiagnosticError
from test_gsp_free_copy_program import VM as CopyVM
from test_gsp_free_diagnostic import binding

ACTOR = 41 << 32 | 42


def scope(**changes):
    value = binding()
    return dataclasses.replace(
        m.Scope(
            value.cluster_uid,
            value.node_uid,
            value.boot_id,
            value.source_uid,
            value.execution_uid,
            value.capture_epoch,
            value.source_revision,
            17,
            1234,
            3,
            0x1000000,
        ),
        **changes,
    )


def packet(**changes):
    values = dict(
        queue=7,
        count=1,
        version=0x03000000,
        signature=0x43505256,
        length=320,
        function=103,
        result=0xFFFFFFFF,
        private=0xFFFFFFFF,
        sequence=99,
        gfid=0,
        client=0x11223344,
        parent=0x2211,
        object=0x55667788,
        klass=0x902D,
        status=0,
        size=256,
        flags=1,
        reserved=0,
    )
    values.update(changes)
    raw = bytes(32) + struct.pack("<3I", 0, values["queue"], values["count"]) + bytes(4)
    raw += struct.pack(
        "<8I",
        *(
            values[n]
            for n in (
                "version",
                "signature",
                "length",
                "function",
                "result",
                "private",
                "sequence",
                "gfid",
            )
        ),
    )
    return raw + struct.pack(
        "<8I",
        *(
            values[n]
            for n in ("client", "parent", "object", "klass", "status", "size", "flags", "reserved")
        ),
    )


class VM(CopyVM):
    def __init__(self, selected=None, **addresses):
        super().__init__(selected or scope(), program_module=m, **addresses)

    def event(self, kind, direction="tx", *, owner=ACTOR, raw=None, **kwargs):
        return super().event(
            kind, direction, owner=owner, raw=packet() if raw is None else raw, **kwargs
        )

    def snapshot(self, **kwargs):
        return m.decode_snapshot(
            self.seed, self.raw, current=kwargs.get("current", lambda: self.seed)
        )


def test_actual_issued_handle_metadata_is_discovered_not_a_manual_seed_or_alloc_success():
    vm = VM()
    vm.tx()
    result = vm.snapshot()
    assert result.client == 0x11223344 and result.parent == 0x2211
    assert result.object == 0x55667788 and result.klass == 0x902D
    assert result.actor == ACTOR and result.params_size == 256 and result.flags == 1
    assert result.prefix == packet() and result.copied_request_only
    assert not result.original_source_authenticated and not result.generation_established
    assert not result.checksum_verified and not result.successful_allocation
    assert not result.physical_authority and not result.accounting_eligible
    assert [size for _, size in vm.reads] == [4, 60, 48, 112]
    assert vm.state(16) == 2 and all(vm.state(n) == 0 for n in (24, 32, 40, 48, 56))
    assert {"client", "parent", "object", "klass", "actor"}.isdisjoint(m.Scope.__dataclass_fields__)
    assert "11223344" not in repr(result) and "prefix" not in repr(result)
    assert "0x" not in repr(vm.seed)


@pytest.mark.parametrize(
    "field,value",
    [
        ("client", 11),
        ("parent", 0),
        ("object", 22),
        ("klass", 0x41),
        ("status", 0xFFFFFFFF),
        ("size", 0xFFFFFFFF),
        ("flags", 0xFFFFFFFF),
        ("queue", 0xFFFFFFFF),
        ("sequence", 0xFFFFFFFF),
        ("count", 3),
        ("length", 0xFFFFFFFF),
    ],
)
def test_observed_metadata_is_not_reinterpreted_as_complete_validated_allocation(field, value):
    vm = VM()
    raw = packet(**{field: value})
    vm.event("entry", raw=raw)
    vm.event("return", raw=raw)
    result = vm.snapshot()
    assert result.prefix == raw and not result.checksum_verified
    assert not result.successful_allocation and not result.generation_established


@pytest.mark.parametrize(
    "field,value",
    [("client", 0), ("object", 0), ("klass", 0), ("count", 0), ("length", 63), ("reserved", 1)],
)
def test_copied_but_invalid_metadata_cannot_be_projected(field, value):
    vm = VM()
    raw = packet(**{field: value})
    vm.event("entry", raw=raw)
    vm.event("return", raw=raw)
    with pytest.raises(DiagnosticError, match="origin-metadata"):
        vm.snapshot()


@pytest.mark.parametrize("status,size", [(0, 120), (0xFFFFFFFF, 0), (1, 0xFFFFFFFF)])
def test_root_client_request_zero_class_and_object_are_metadata_not_missing_capture(status, size):
    # R580 NV01_ROOT is class zero. The actual initial CUDA request had
    # parent/object/class all zero, length64 and paramsSize120; retain only its
    # public shape here, never its real handles or claimed source identity.
    raw = packet(parent=0, object=0, klass=0, length=64, size=size, status=status)
    vm = VM()
    vm.event("entry", raw=raw)
    vm.event("return", raw=raw)
    result = vm.snapshot()
    assert result.parent == result.object == result.klass == 0
    assert result.rpc_length == 64 and result.params_size == size
    assert result.request_status == status and result.prefix == raw
    assert result.copied_request_only
    assert not any(
        getattr(result, name)
        for name in (
            "original_source_authenticated",
            "checksum_verified",
            "successful_allocation",
            "generation_established",
            "physical_authority",
            "accounting_eligible",
        )
    )
    assert [size for _, size in vm.reads] == [4, 60, 48, 112]
    before = vm.raw
    vm.tx()
    assert vm.raw == before  # no later request/generation adoption


@pytest.mark.parametrize(
    "changes",
    [
        {"client": 0},
        {"parent": 1},
        {"object": 1},
        {"klass": 1},
        {"count": 0},
        {"length": 63},
        {"reserved": 1},
    ],
)
def test_root_shape_exception_does_not_allow_partial_or_invalid_identity(changes):
    values = dict(parent=0, object=0, klass=0, length=64, size=120)
    values.update(changes)
    raw = packet(**values)
    vm = VM()
    vm.event("entry", raw=raw)
    vm.event("return", raw=raw)
    with pytest.raises(DiagnosticError, match="origin-metadata"):
        vm.snapshot()


@pytest.mark.parametrize("group", [0, 1233, 1235, 2**63])
@pytest.mark.parametrize("when", ["entry", "after-read", "return"])
def test_original_cgroup_rechecked_and_foreign_issuer_cannot_publish(group, when):
    vm = VM()
    if when == "entry":
        vm.ancestor_group = group
    elif when == "after-read":
        vm.before_read = lambda inst, _address, size: (
            setattr(inst, "ancestor_group", group) if size == 48 else None
        )
    vm.event("entry")
    if when == "return":
        vm.ancestor_group = group
    vm.event("return")
    if when == "entry":
        assert not vm.reads and vm.raw[96:] == bytes(232)
    with pytest.raises(DiagnosticError, match="origin-incomplete-or-gap"):
        vm.snapshot()


@pytest.mark.parametrize(
    "lr,index,length",
    [
        (0x1000000 + 504, 0, 4096),
        (0x1000000 + 292, 0, 4096),
        (0x1000000 + 296, 1, 4096),
        (0x1000000 + 296, 2**32, 4096),
        (0x1000000 + 296, 0, 4095),
    ],
)
def test_wrong_CALL_LR_CC_continuation_or_size_reads_nothing(lr, index, length):
    vm = VM()
    vm.event("entry", lr=lr, element_index=index, length=length)
    assert not vm.reads


@pytest.mark.parametrize("function", [0, 10, 102, 104, 0xFFFFFFFF])
def test_unrelated_RPC_reads_only_function_not_metadata_or_parameters(function):
    vm = VM()
    vm.event("entry", raw=packet(function=function))
    assert [size for _, size in vm.reads] == [4] and vm.raw[96:] == bytes(232)


@pytest.mark.parametrize(
    "field,value", [("version", 0), ("signature", 0), ("result", 0), ("private", 0), ("gfid", 1)]
)
def test_wrong_abi_or_not_pending_request_sticky_gap(field, value):
    vm = VM()
    vm.event("entry", raw=packet(**{field: value}))
    assert vm.state(48) == 1 and vm.raw[96:] == bytes(232)
    vm.tx()
    with pytest.raises(DiagnosticError):
        vm.snapshot()


def test_original_worker_is_captured_from_helper_not_scope_and_foreign_return_cannot_steal():
    vm = VM()
    other = 99 << 32 | 101
    vm.event("entry", owner=other)
    before = vm.raw
    vm.event("return", owner=ACTOR)
    assert vm.raw == before
    vm.event("return", owner=other)
    assert vm.snapshot().actor == other


def test_nested_unrelated_copy_and_missing_nested_return():
    vm = VM()
    vm.event("entry")
    vm.event("entry", lr=0x6000000, destination=0x7000000)
    vm.event("return", result=0x7000000, copy_head=False)
    vm.event("return")
    assert vm.snapshot().copied_request_only
    missing = VM()
    missing.event("entry")
    missing.event("entry", lr=0x6000000, destination=0x7000000)
    missing.event("return")
    with pytest.raises(DiagnosticError):
        missing.snapshot()
    missing.event("entry")
    assert missing.state(48) == 1


@pytest.mark.parametrize(
    "fault",
    [
        "read4",
        "read60",
        "read48",
        "read112",
        "different-return",
        "changed-prefix",
        "entry-CAS",
        "return-CAS",
    ],
)
def test_read_partial_return_and_competitor_fail_closed(fault):
    vm = VM()
    if fault.startswith("read"):
        vm.before_read = lambda inst, _address, size: (
            setattr(inst, "read_failure", True) if size == int(fault[4:]) else None
        )
    if fault == "entry-CAS":
        vm.before_cas = lambda inst, _address: inst.set_state(16, 7)
    vm.event("entry")
    if fault == "return-CAS":
        vm.before_cas = lambda inst, _address: inst.set_state(16, 7)
    vm.event(
        "return",
        raw=packet(object=123) if fault == "changed-prefix" else None,
        result=0 if fault == "different-return" else None,
    )
    with pytest.raises(DiagnosticError):
        vm.snapshot()
    assert vm.state(48) == 1


@pytest.mark.parametrize("offset,value", [(0, 18), (8, 0), (64, 0)])
@pytest.mark.parametrize("when", ["before", "after-read", "late-CAS"])
def test_revoke_epoch_or_stamp_races_are_not_exported(offset, value, when):
    vm = VM()
    vm.event("entry")
    if when == "before":
        vm.set_state(offset, value)
    elif when == "after-read":
        vm.before_read = lambda inst, _address, _size: inst.set_state(offset, value)
    else:
        vm.before_cas = lambda inst, _address: inst.set_state(offset, value)
    vm.event("return")
    with pytest.raises(DiagnosticError):
        vm.snapshot()


def test_missing_return_restart_disarmed_and_completed_witness_not_overwritten():
    vm = VM()
    vm.event("entry")
    with pytest.raises(DiagnosticError):
        vm.snapshot()
    restarted = VM()
    restarted.event("return")
    with pytest.raises(DiagnosticError):
        restarted.snapshot()
    restarted.write(restarted.STATE, m.initial_state(restarted.seed))
    restarted.tx()
    assert not restarted.reads
    good = VM()
    good.tx()
    before, read_count = good.raw, len(good.reads)
    # Completed discovery is immutable, NOT continuity over later traffic or a
    # requirement to race the next RPC with userspace detach. No new generation.
    good.event("entry", raw=packet(object=123))
    good.event("return", raw=packet(object=123))
    assert good.raw == before and len(good.reads) == read_count
    assert good.snapshot().object == 0x55667788
    assert not good.snapshot().generation_established


@pytest.mark.parametrize(
    "field,value",
    [
        ("group_id", 0),
        ("group_id", True),
        ("level", -1),
        ("level", True),
        ("level", 33),
        ("send_function", 1),
        ("send_function", 2**64 - 4),
        ("epoch", 0),
        ("source_uid", "not-uuid"),
    ],
)
def test_scope_strict_bounds(field, value):
    with pytest.raises(DiagnosticError):
        scope(**{field: value})


def test_high64_scope_and_addresses_no_truncation():
    s = scope(group_id=2**63 + 1234, send_function=0xFFFF800001000000)
    vm = VM(s, tx_page=0xFFFF800003000000, workspace=0xFFFF800004000000)
    vm.tx()
    assert vm.snapshot().actor == ACTOR


def test_current_source_scope_rechecked_and_error_redacted():
    vm = VM()
    vm.tx()
    for field, value in [
        ("source_revision", 2),
        ("execution_uid", binding().source_uid),
        ("group_id", 1235),
        ("epoch", 18),
    ]:
        changed = dataclasses.replace(vm.seed, **{field: value})
        with pytest.raises(DiagnosticError, match="origin-current"):
            vm.snapshot(current=lambda changed=changed: changed)
    reads = []

    def current():
        reads.append(1)
        if len(reads) == 2:
            raise RuntimeError("TEST-secret-pointer")
        return vm.seed

    with pytest.raises(DiagnosticError, match="^origin-current-reader-failed$"):
        vm.snapshot(current=current)
    assert len(reads) == 2


def test_prefix_is_not_a_checksummed_message_or_parameter_payload():
    vm = VM()
    # Fake secret serialized params begin EXACTLY at112 and are never read.
    vm.write(vm.workspace + 112, b"TEST-private-params")
    vm.tx()
    assert all(
        address + size <= vm.workspace + 112 or address == vm.tx_page for address, size in vm.reads
    )
    assert b"TEST-private" not in vm.snapshot().prefix
    assert not vm.snapshot().checksum_verified
    for flag in (
        "successful_allocation",
        "physical_authority",
        "generation_established",
        "original_source_authenticated",
        "accounting_eligible",
        "checksum_verified",
    ):
        with pytest.raises(ValueError):
            dataclasses.replace(vm.snapshot(), **{flag: True})


@pytest.mark.parametrize("kind", ["entry", "return"])
def test_bounded_program_only_existing_capture_and_cgroup_helpers(kind):
    code = m.instructions(17, scope(), kind)
    assert len(code) // 8 < 512
    helpers = {
        struct.unpack_from("=BBhi", code, n)[3] for n in range(0, len(code), 8) if code[n] == 0x85
    }
    assert helpers <= {1, 14, 113, 123} and 123 in helpers
    assert not hasattr(m, "main") and not hasattr(m, "probe")


@pytest.mark.parametrize("argument", ["source", "destination"])
@pytest.mark.parametrize("address", [0, 0x6000001])
def test_bad_copy_pointer_is_not_read(argument, address):
    vm = VM()
    vm.event("entry", **{argument: address})
    assert not vm.reads


@pytest.mark.parametrize("raw", [b"", bytes(327), bytes(329), bytearray(328)])
def test_malformed_snapshot_rejected_before_current_reader(raw):
    def forbidden():
        raise AssertionError("must not call current")

    with pytest.raises(DiagnosticError, match="^origin-snapshot-shape$"):
        m.decode_snapshot(scope(), raw, current=forbidden)


@pytest.mark.parametrize("offset", [0, 28, 44])
def test_noncanonical_CC_metadata_does_not_project_cleartext_origin(offset):
    vm = VM()
    raw = bytearray(packet())
    raw[offset] = 1
    vm.event("entry", raw=bytes(raw))
    vm.event("return", raw=bytes(raw))
    with pytest.raises(DiagnosticError, match="^origin-nonCC-subset$"):
        vm.snapshot()


def test_missing_map_new_epoch_pointer_shaped_actor_and_overflow_fail_closed():
    vm = VM()
    vm.missing_map = True
    vm.tx()
    assert not vm.reads
    with pytest.raises(DiagnosticError):
        vm.snapshot()
    good = VM()
    good.tx()
    with pytest.raises(DiagnosticError):
        m.decode_snapshot(
            dataclasses.replace(good.seed, epoch=18), good.raw, current=lambda: good.seed
        )
    good.put(good.STATE + m.WORKER, 0xFFFF800012340000)  # fake, not a host address
    with pytest.raises(DiagnosticError, match="^origin-actor$"):
        good.snapshot()
    nested = VM()
    nested.event("entry")
    for _ in range(m.MAX_DEPTH):
        nested.event("entry", lr=0x6000000)
    assert nested.state(48) == 1


@pytest.mark.parametrize(
    "fd,kind", [(True, "entry"), (-1, "return"), (2**31, "entry"), (17, "not-an-approved-kind")]
)
def test_native_argument_surface_closed(fd, kind):
    with pytest.raises(DiagnosticError):
        m.instructions(fd, scope(), kind)
