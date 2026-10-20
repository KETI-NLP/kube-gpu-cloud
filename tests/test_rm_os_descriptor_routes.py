"""Synthetic exact NVOS02 routing, not pinned-page or physical identity."""

import struct
from copy import deepcopy
from dataclasses import fields, replace

import pytest
from gpu_platform_agent import rm_native_graph_decode as graph
from gpu_platform_agent import rm_os_descriptor_routes as routes
from gpu_platform_agent import rm_task_lineage_decode as old
from gpu_platform_agent import rm_task_page_decode as decode
from test_rm_allocation_inventory import VM as AllocationVM
from test_rm_allocation_inventory import memory, scenario
from test_rm_large_task_lineage import tracescope
from test_rm_task_page_origins import material as task_material


def request(*, fd=-1, pointer=0xFEDCBA9876543000, coherency=1):
    raw = bytearray(memory(fd=fd, pointer=pointer, klass=0x71))
    struct.pack_into("<I", raw, 16, 0x40000010 | coherency << 12)
    return bytes(raw)


@pytest.mark.parametrize("fd", [-1, 0, 321, -2])
@pytest.mark.parametrize("pointer", [0, 0xFEDCBA9876543000])
@pytest.mark.parametrize("coherency", [0, 1, 5])
def test_exact_public_virtual_request_not_wrapper_FD_or_pointer_identity(fd, pointer, coherency):
    v = scenario(request(fd=fd, pointer=pointer, coherency=coherency))
    raw = deepcopy(v.projection())
    native = v.batch()
    (route,) = routes.classify(native)
    assert route.invocation == route.reference_generation == (v.scope.capture_epoch, 3)
    assert route.route == "legacy-NVOS02-virtual-registration-request"
    assert route.pointer_present is bool(pointer)
    assert route.wrapper_fd_state == native.descriptors[0].before.fd_state
    assert "pinned-pages-or-IO-fallback-unresolved" in route.unresolved
    assert "backing-release-and-deferred-completion-unresolved" in route.unresolved
    assert all(getattr(route, f.name) is False for f in fields(route) if not f.init)
    assert raw == v.projection() and type(route).__repr__ is object.__repr__


@pytest.mark.parametrize("fault", ["mapping", "location", "coherency", "limit", "pointer", "fd"])
def test_contradictory_successful_known_ABI_is_Gap_not_silent_import_fallback(fault):
    before = bytearray(request())
    after = bytearray(before)
    if fault in {"mapping", "location", "coherency"}:
        flags = {"mapping": 0x1010, "location": 0x40001210, "coherency": 0x40002010}[fault]
        struct.pack_into("<I", before, 16, flags)
        struct.pack_into("<I", after, 16, flags)
    elif fault == "limit":
        struct.pack_into("<Q", after, 32, 32767)
    elif fault == "pointer":
        struct.pack_into("<Q", after, 24, 0)
    else:
        struct.pack_into("<i", after, 48, 321)
    native = scenario(bytes(before), bytes(after)).batch()
    with pytest.raises(ValueError, match="rm-os-descriptor-route"):
        routes.classify(native)


@pytest.mark.parametrize("fault", ["command", "size", "kind", "entry-class", "failed"])
def test_unknown_or_failed_request_is_not_exempted_by_class_alone(fault):
    native = scenario(request()).batch()
    call = native.native.calls[2]
    changes = {
        "command": dict(command=0x2B),
        "size": dict(parameter_bytes=48),
        "kind": dict(kind=1),
        "entry-class": dict(before=(*call.before[:3], 0x3E, *call.before[4:])),
        "failed": dict(after=(*call.after[:6], 1, *call.after[7:])),
    }[fault]
    modified = replace(call, **changes)
    batch = replace(
        native.native, calls=(*native.native.calls[:2], modified, *native.native.calls[3:])
    )
    assert routes.classify(replace(native, native=batch)) == ()


def test_request_route_never_invents_an_unestablished_reference_generation():
    native = scenario(request()).batch()
    d = native.descriptors[0]
    (route,) = routes.classify(
        replace(native, descriptors=(replace(d, reference_generation=None),))
    )
    assert route.reference_generation is None and "reference-not-established" in route.unresolved
    assert not route.backing_identity_verified and not route.physical_authority


def test_duplicate_descriptor_is_not_a_choice_of_backing_identity():
    native = scenario(request()).batch()
    with pytest.raises(ValueError, match="rm-os-descriptor-route"):
        routes.classify(replace(native, descriptors=native.descriptors * 2))


def test_pointer_or_wrapper_FD_reuse_is_not_an_identity_edge():
    a = scenario(request(fd=321)).batch()
    b = scenario(request(fd=456, pointer=0xABCD123456780000)).batch()
    ra, rb = routes.classify(a)[0], routes.classify(b)[0]
    assert ra == rb and not ra.backing_identity_verified and not rb.physical_authority


class RequestVM(AllocationVM):
    def event(self, kind, data=None, **kw):
        kw.setdefault("worker", 300 << 32 | 300)
        return super().event(kind, data, **kw)


def material(scope=None, *, task_tag=True, _vm=RequestVM):
    scope = scope or tracescope()
    raw = task_material(scope)
    frames = list(raw["frames"])
    v = _vm(scope)
    v.parents()
    v.pair(request(), command=0x27)
    v.close_root()
    assert v.seal() == 1
    # Fresh four-call TEST BPF-model bytes, zero unused 1024-capacity slots.
    # No original/historical signed Raw is modified or re-signed here.
    native = v.projection()["frames"]
    frames[:3] = (native[0], native[1] + bytes(768 * 128), native[2] + bytes(768 * 64))
    for index in (5, 6, 7, 10, 11, 12, 13, 14, 15, 17, 18):
        frames[index] = bytes(len(frames[index]))
    frames[19] = frames[19][:-4100] + bytes(4100)  # no TEST buffer/file births
    if not task_tag:
        page = bytearray(frames[8])
        struct.pack_into("<I", page, 4, 3 << 12 | 27)
        frames[8] = bytes(page)
    return dict(raw, frames=tuple(frames))


def test_corrected_explicit_lane_keeps_unresolved_backing_and_zero_import_Raw():
    scope = tracescope()
    raw = material(scope)
    before = deepcopy(raw)
    value = decode.decode(raw, scope, current=lambda: scope)
    joined = value.lineage
    assert type(joined.files.buffers.graph) is graph.RoutedInventory
    assert not joined.imports and not joined.files.files and not joined.files.buffers.buffers
    (route,) = joined.files.buffers.graph.os_descriptors
    assert route.pointer_present and route.wrapper_fd_state == "absent"
    assert route.invocation == (scope.capture_epoch, 3) and route.unresolved
    assert all(getattr(value, f.name) is False for f in fields(value) if not f.init)
    assert raw == before


def test_old_lane_keeps_original_import_completeness_Gap_without_task_tag_conflict():
    scope = tracescope()
    raw = material(scope, task_tag=False)
    with pytest.raises(ValueError, match="rm-native-resource-chain"):
        old.decode(
            dict(raw, mode=old.LARGE_MODE, frames=raw["frames"][:20]), scope, current=lambda: scope
        )
    assert decode.decode(
        raw, scope, current=lambda: scope
    ).lineage.files.buffers.graph.os_descriptors
