"""TEST BPF/Raw faults and actual local pidfd; not GPU/fence/settlement proof."""

import ctypes as c
import struct
from copy import deepcopy

import pytest
from gpu_platform_agent import rm_page_guard_decode as diagnostic
from gpu_platform_agent import rm_task_lineage_decode as inventory
from gpu_platform_agent import runtime_target_driver_trace as target
from gpu_platform_agent.runtime_rm_os_error_program import KINDS, REASONS
from test_rm_large_task_lineage import material, tracescope
from test_rm_native_graph import VM as GraphVM


class VM(GraphVM):
    def __init__(self, role=1):
        super().__init__(role, compact=True)
        self.diagnostics = {i: 0xD000 + i * 32 for i in range(64)}
        self.missing_diagnostic = False
        for value in self.diagnostics.values():
            self.write(value, bytes(24))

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
        )

    def guards(self):
        return b"".join(
            struct.pack("<3Q", *[self.get(p + i * 8) for i in range(3)])
            for p in self.diagnostics.values()
        )

    def sites(self):
        return [
            (KINDS[i // 16], REASONS[i % 16], self.get(p), self.get(p + 8))
            for i, p in self.diagnostics.items()
            if self.get(p)
        ]


@pytest.mark.parametrize("role", [1, 2])
def test_balanced_pages_keep_original_generation_CAS_and_native_admission(role):
    v = VM(role)
    v.enter()
    v.returned()
    v.release()
    assert v.compact() == (3 << 12 | 27)
    assert v.get(0x50000 + 32) == 0 and v.get(0x2000 + 48) == 0 and not v.sites()


@pytest.mark.parametrize("role", [1, 2])
@pytest.mark.parametrize("status", [1, 0x51, 0xFFFFFFFF])
def test_negative_return_still_rejects_and_is_not_missing_witness(role, status):
    v = VM(role)
    v.enter()
    v.event("create-return", tid=42, status=status)
    assert v.sites() == [("create-return", "allocation_status_nonzero", 1, status)]
    assert v.get(0x2000 + 48) == 1 and v.compact() == 0 and not v.objects
    assert v.get(0x50000 + 32) == 0


@pytest.mark.parametrize("fault", ["worker", "row", "CAS", "missing_site"])
def test_missing_witness_and_collision_keep_original_error_and_no_admission_leak(fault):
    v = VM()
    v.enter()
    if fault == "worker":
        v.put(0x52000 + 8, 1)
    elif fault == "row":
        v.test_arrays[31].clear()
    elif fault == "CAS":
        v.put(v.test_arrays[33][1], 1, 4)
    else:
        v.missing_diagnostic = True
    if fault == "missing_site":
        v.event("create-return", tid=42, status=0x51)
    else:
        v.returned()
    assert v.get(0x2000 + 48) > 0 and v.get(0x50000 + 32) == 0
    assert not v.sites() if fault == "missing_site" else v.sites()[0][1] == "unclassified_guard"


@pytest.mark.parametrize(
    "fault", ["no_graph", "legacy", "noncompact", "wrong_kind", "alias", "bool"]
)
def test_no_implicit_guard_optin_or_aliased_map(fault):
    s = tracescope()
    binding = (s, 30, 31, 32, 33, 1, 4, 1024)
    fd = 20
    if fault == "no_graph":
        binding = None
    elif fault == "legacy":
        binding = binding[:-1]
    elif fault == "noncompact":
        binding = binding[:6]
    elif fault == "wrong_kind":
        binding = (*binding[:5], 3, *binding[6:])
    elif fault == "alias":
        fd = 31
    else:
        fd = True
    with pytest.raises(ValueError):
        target.instructions(
            17,
            18,
            19,
            s.group_id,
            s.level,
            "create-return",
            rm=True,
            rm_system_pages=True,
            rm_resource_generation=(21, 19, 23),
            rm_native_graph=binding,
            rm_error_sites_fd=fd,
        )


def diagnostic_raw(status=0x51):
    scope = tracescope()
    raw = material(scope)
    frames = list(raw["frames"])
    header = bytearray(frames[3][:64])
    struct.pack_into("<Q", header, 48, 1)
    frames[3] = bytes(header) * 2
    table = bytearray(1536)
    struct.pack_into("<3Q", table, 23 * 24, 1, status, 0)
    return scope, dict(raw, frames=tuple(frames)), (bytes(table), bytes(1536))


def test_original_gap_and_raw_preserved_while_diagnostic_is_readable():
    scope, raw, tables = diagnostic_raw()
    before = deepcopy(raw)
    value = diagnostic.diagnose(raw, tables, scope, current=lambda: scope)
    assert value["resources"][0]["errors_accounted"] == 1
    assert value["resources"][0]["sites"][0]["public_NV_STATUS_bitwise_OR"] == 0x51
    assert value["physical_release_or_accounting_or_execution_authority"] is False
    with pytest.raises(ValueError):
        inventory.decode(raw, scope, current=lambda: scope)
    assert raw == before


@pytest.mark.parametrize(
    "fault",
    [
        "lost_current",
        "changed_current",
        "unstable",
        "scope",
        "short",
        "count",
        "reserved",
        "status",
        "phase",
        "header",
        "extra",
    ],
)
def test_guard_report_cannot_hide_loss_corruption_or_unaccounted_error(fault):
    scope, raw, tables = diagnostic_raw()
    tables = list(tables)

    def current():
        return scope

    if fault in {"lost_current", "changed_current"}:
        calls = []

        def current():
            calls.append(1)
            return None if fault == "lost_current" or len(calls) > 1 else scope
    elif fault in {"unstable", "scope"}:
        raw["status"] = dict(
            raw["status"], **{"stable" if fault == "unstable" else "scope_matches": False}
        )
    elif fault == "short":
        tables[0] = tables[0][:-1]
    elif fault == "extra":
        tables.append(bytes(1536))
    elif fault == "header":
        frames = list(raw["frames"])
        frames[3] = frames[3][:-1] + b"\1"
        raw["frames"] = tuple(frames)
    else:
        table = bytearray(tables[0])
        if fault == "count":
            struct.pack_into("<Q", table, 23 * 24, 2)
        elif fault == "reserved":
            struct.pack_into("<3Q", table, 63 * 24, 1, 0, 0)
        elif fault == "status":
            struct.pack_into("<Q", table, 23 * 24 + 8, 2**32)
        else:
            struct.pack_into("<Q", table, 23 * 24 + 16, 2)
        tables[0] = bytes(table)
    with pytest.raises(ValueError):
        diagnostic.diagnose(raw, tuple(tables), scope, current=current)


@pytest.mark.parametrize("unstable", [False, True])
def test_safe_guard_tables_read_inside_same_original_snapshot_without_decoding(unstable):
    from types import SimpleNamespace

    from gpu_platform_agent.rm_native_graph_capture import _NativeGraphCapture

    class Trace:
        map_fd, binding_fd, failure_fd = 1, 2, 3
        reads = 0

        def _fresh(self):
            pass

        def _coverage_rows(self):
            return []

        def _bpf(self, command, payload):
            assert command == 1
            fd, _, key, output, _ = struct.unpack("=IIQQQ", payload)
            index = c.c_uint32.from_address(key).value
            if fd == 1:
                self.reads += 1
                value = bytes(63) + bytes([unstable and self.reads == 2])
            elif fd == 2:
                value = bytes(4)
            else:
                assert 0 <= index < 64
                value = struct.pack("<3Q", 0, 0, 0)
            c.memmove(output, value, len(value))

    native = SimpleNamespace(
        _owned=lambda: None,
        _fresh=lambda: None,
        final_links=lambda: [],
        sample=lambda: (dict(frames=(b"raw",), status=dict(stable=True)), []),
    )
    graph = object.__new__(_NativeGraphCapture)
    graph.native, graph.traces = native, [Trace() for _ in range(5)]
    graph.guard_pages = graph.guard_pin = True
    graph.native_page_sites = graph.native_sites_pin = False
    graph.task_page_origins = graph.task_origins_pin = False
    graph.trace_pin = tuple(graph.traces)
    graph.closed = graph.sample_attempted = False
    graph.word_bytes = 4
    raw, links = graph.sample()
    assert graph.guard_rows == (bytes(1536), bytes(1536))
    assert raw["frames"][0] == b"raw" and raw["status"]["stable"] is not unstable
    assert links == []
    with pytest.raises(ValueError):
        graph.sample()


def test_product_profile_does_not_implicitly_adopt_private_guard_bytes():
    from gpu_platform_agent.runtime_rm_history_capture import PROFILES
    from gpu_platform_evidence.runtime_gsp_diagnostic import TASK_LINEAGE_LARGE_MODE, frame_sizes

    assert diagnostic.PROFILE not in PROFILES
    assert len(frame_sizes(TASK_LINEAGE_LARGE_MODE)) == 20
