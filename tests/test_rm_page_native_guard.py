"""TEST native-context faults; no live allocation, fence or accounting proof."""

import struct
from copy import deepcopy

import pytest
from gpu_platform_agent import rm_page_guard_decode as diagnostic
from gpu_platform_agent import rm_page_native_sites as sites
from gpu_platform_agent import runtime_target_driver_trace as target
from gpu_platform_agent.runtime_rm_os_error_program import KINDS
from test_rm_page_guard import VM as OldVM
from test_rm_page_guard import diagnostic_raw


class VM(OldVM):
    def __init__(self, role=1):
        super().__init__(role)
        self.diagnostics = {i: 0xD000 + i * 32 for i in range(128)}
        for p in self.diagnostics.values():
            self.write(p, bytes(24))

    def instructions(self, kind):
        return target.instructions(
            17,
            18,
            19,
            self.scope.group_id,
            self.scope.level,
            kind,
            rm=True,
            rm_system_pages=True,
            rm_resource_generation=(21, 19, 23),
            rm_native_graph=(self.scope, 30, 31, 32, 33, self.role, 4, 1024),
            rm_error_sites_fd=20,
            rm_native_page_sites=True,
        )

    def sites(self):
        return [
            (KINDS[i // 32], sites.SITE_REASONS[i % 32], self.get(p), self.get(p + 8))
            for i, p in self.diagnostics.items()
            if self.get(p)
        ]


@pytest.mark.parametrize(
    "reason",
    [
        "native_active_missing",
        "native_ordinal_zero",
        "native_generation_zero",
        "native_ordinal_out_of_range",
        "native_row_missing",
        "native_row_not_entered",
        "native_row_returned",
        "native_row_worker_mismatch",
    ],
)
@pytest.mark.parametrize("role", [1, 2])
def test_each_entry_witness_failure_partitioned_without_adoption_or_admission_leak(reason, role):
    v = VM(role)
    if reason == "native_active_missing":
        v.linked_tables[32][0].clear()
    elif reason == "native_ordinal_zero":
        v.put(0x52000, 0)
    elif reason == "native_generation_zero":
        v.put(0x52000 + 8, 0)
    elif reason == "native_ordinal_out_of_range":
        v.put(0x52000, 1025)
    elif reason == "native_row_missing":
        v.test_arrays[31].clear()
    elif reason == "native_row_not_entered":
        v.put(0x51000 + 112, 0)
    elif reason == "native_row_returned":
        v.put(0x51000 + 24, 1)
    else:
        v.put(0x51000 + 8, 1)
    v.enter()
    assert v.sites() == [("create-entry", reason, 1, 0)]
    assert v.get(0x2000 + 48) == 1 and not v.objects and v.get(0x50000 + 32) == 0


@pytest.mark.parametrize(
    "reason", ["native_epoch_mismatch", "native_scope_mismatch", "native_not_armed"]
)
def test_scope_or_seal_race_after_admission_still_rejects_with_same_counter_cleanup(reason):
    v = VM()

    def before(fd):
        if fd == 18:
            offset = {
                "native_epoch_mismatch": 0,
                "native_scope_mismatch": 64,
                "native_not_armed": 8,
            }[reason]
            v.put(0x50000 + offset, v.get(0x50000 + offset) + 1)

    v.before_linked_lookup = before
    v.enter()
    assert v.sites() == [("create-entry", reason, 1, 0)] and v.get(0x50000 + 32) == 0


@pytest.mark.parametrize(
    "reason",
    ["native_ordinal_changed", "native_generation_changed", "native_return_worker_changed"],
)
def test_entry_return_context_change_cannot_bind_a_new_call(reason):
    v = VM()
    v.enter()
    if reason == "native_ordinal_changed":
        v.put(0x52000, 4)
    elif reason == "native_generation_changed":
        v.put(0x52000 + 8, 4)
    else:
        (p,) = v.threads.values()
        v.put(p + 88, 1)
    v.returned()
    assert v.sites() == [("create-return", reason, 1, 0)] and v.get(0x50000 + 32) == 0


@pytest.mark.parametrize("role", [1, 2])
def test_successful_same_original_binding_and_free_remain_unchanged(role):
    v = VM(role)
    v.enter()
    v.returned()
    v.release()
    assert not v.sites() and v.compact() == 3 << 12 | 27 and v.get(0x50000 + 32) == 0


def test_public_return_status_retained_at_new_stride_not_a_native_pointer():
    v = VM()
    v.enter()
    v.event("create-return", tid=42, status=0x51)
    assert v.sites() == [("create-return", "allocation_status_nonzero", 1, 0x51)]


def test_fixed_v2_raw_and_v1_raw_cannot_substitute_or_mutate_each_other():
    scope, raw, old = diagnostic_raw()
    table = bytearray(3072)
    # Same original error count but explicit missing-active entry site.
    struct.pack_into("<3Q", table, sites.SITE_REASONS.index("native_active_missing") * 24, 1, 0, 0)
    tables = (bytes(table), bytes(3072))
    before = deepcopy(raw)
    report = diagnostic.diagnose_native(raw, tables, scope, current=lambda: scope)
    assert (
        report["profile"] == sites.PROFILE
        and report["resources"][0]["sites"][0]["reason"] == "native_active_missing"
    )
    assert report["physical_release_or_accounting_or_execution_authority"] is False
    with pytest.raises(ValueError):
        diagnostic.diagnose(raw, tables, scope, current=lambda: scope)
    with pytest.raises(ValueError):
        diagnostic.diagnose_native(raw, old, scope, current=lambda: scope)
    assert raw == before


@pytest.mark.parametrize("slot", [15, 31, 47, 63, 79, 95, 111, 127])
def test_reserved_old_and_native_slot_cannot_hide_an_error(slot):
    with pytest.raises(ValueError):
        sites.decode_site(slot, struct.pack("<3Q", 1, 0, 0))


@pytest.mark.parametrize("slot", range(128))
def test_zero_map_has_fixed_no_pointer_values(slot):
    count, helper, row = sites.decode_site(slot, bytes(24))
    assert count == 0 and row["count"] == 0
    if slot % 32 >= 16:
        assert helper is False
