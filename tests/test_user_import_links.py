"""Fresh synthetic file/getter Raw. Callback return is never FD/VMA closure."""

import json
import os
import struct
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import asdict, fields, replace

import pytest
from gpu_platform_agent.runtime_rm_user_backings import _imports
from test_user_backing_selection import decode, view
from test_user_resource_selection import material as resource_material
from test_user_root_selection import cut, tracescope


def material(
    scope=None,
    *,
    known=True,
    file_returned=False,
    exporter_returned=False,
    birth_task=1,
    second=False,
    reuse=False,
    **options,
):
    """All rows are composed BEFORE COMMIT, never repair an actual saved Raw."""
    scope = scope or tracescope()
    raw = resource_material(scope, **options)
    fs = [bytearray(f) for f in raw["frames"]]
    origin = 7 if options.get("policy") else 6
    count = 2 if reuse else 1
    file_phases = [27 if reuse or file_returned else 3]
    exporter_phases = [27 if reuse or exporter_returned else 3]
    if reuse:
        file_phases.append(27 if file_returned else 3)
        exporter_phases.append(27 if exporter_returned else 3)
    # Birth count and separate getter/exporter-return counters are original
    # per-kind observations, NOT one clock or a global FD count.
    fs[13][:128] = struct.pack("<8Q", 0, count, count, count, 0, 0, 0, 0) * 2
    released = sum(p == 27 for p in exporter_phases)
    fs[13][256:384] = struct.pack("<8Q", 0, 0, released, released, 0, 0, 0, 0) * 2
    struct.pack_into("<Q", fs[13], 384, count)
    fs[14] = bytearray(
        struct.pack("<" + "I" * (count + 1), 0, *exporter_phases) + bytes(4 * (1024 - count))
    )
    closed = sum(p == 27 for p in file_phases)
    fs[17] = bytearray(struct.pack("<8Q", 0, 0, closed, closed, 0, 0, 0, 0) * 2)
    fs[18] = bytearray(
        struct.pack("<" + "I" * (count + 1), 0, *file_phases) + bytes(4 * (1024 - count))
    )
    for generation in range(1, count + 1):
        struct.pack_into("<I", fs[19], 10368 + generation * 4, birth_task)
    struct.pack_into("<Q", fs[15], (origin - 1) * 8, (1 << 8 | 3) if known else 3)
    if second or reuse:
        # Another ordinary import, not a duplicate of the first RM reference.
        # Shared file birth must NOT merge the two native backing obligations.
        seq = struct.unpack_from("<Q", fs[0], 8)[0]
        off = (seq - 1) * 128
        struct.pack_into("<4I", fs[1], off + 32, 0x2B, 32, 1, 0)
        words = (404, 404, 4001, 0x71, 0, 0, 0, 0)
        for at in (48, 80):
            struct.pack_into("<8I", fs[1], off + at, *words)
        n = struct.unpack_from("<Q", fs[5], 8)[0]
        struct.pack_into("<I", fs[10], (n + 1) * 4, seq << 12 | 3)
        returned = struct.unpack_from("<Q", fs[5], 40)[0]
        fs[5] = bytearray(struct.pack("<8Q", 0, n + 1, n + 1, n + 1, returned, returned, 0, 0) * 2)
        struct.pack_into("<Q", fs[15], (seq - 1) * 8, ((2 if reuse else 1) << 8) | 3)
        header = list(struct.unpack_from("<8Q", fs[13], 128))
        header[2] += 1
        header[3] += 1
        for at in (128, 192):
            struct.pack_into("<8Q", fs[13], at, *header)
    return dict(raw, frames=tuple(bytes(f) for f in fs))


def selected(raw=None, scope=None, count=0):
    roots, i, raw, s = decode(raw or material(scope), scope)
    return view(roots, i, count), roots, i, raw, s


@pytest.mark.parametrize(
    "file_returned,exporter_returned", [(False, False), (True, False), (True, True)]
)
@pytest.mark.parametrize("foreign_origin", [False, True])
def test_known_original_file_and_exporter_callbacks_stay_distinct_and_foreign_import_not_adopted(
    file_returned, exporter_returned, foreign_origin
):
    v, r, i, raw, s = selected(
        material(
            file_returned=file_returned,
            exporter_returned=exporter_returned,
            foreign_origin=foreign_origin,
        )
    )
    before = deepcopy(raw)
    (link,) = v.import_observations
    assert link.original is i.imports[0] and link.lookup is i.files.buffers.imports[0]
    life = link.lifetime
    assert life.birth is i.births[0] and life.file is i.files.files[0]
    assert life.exporter is i.files.buffers.buffers[0]
    assert life.file.file_release_callback_returned is file_returned
    assert life.exporter.release_callback_returned is exporter_returned
    assert life.birth.task_generation == (s.capture_epoch, 1)
    assert link.native_invocation_selected is (not foreign_origin)
    assert link.backing_selected and v.backing_observations[0].import_observations == (link,)
    if foreign_origin:
        assert not v.import_lifetimes and not v.imports
    else:
        assert v.import_lifetimes[0].file_release_callback_returned is file_returned
        assert v.import_lifetimes[0].exporter_release_callback_returned is exporter_returned
    assert all(
        getattr(value, f.name) is False
        for value in (link, life)
        for f in fields(value)
        if not f.init
    )
    assert v.backing_observations[0].obligation.unresolved and raw == before


@pytest.mark.parametrize("birth_task", [1, 2, 3])
@pytest.mark.parametrize("count", [0, 6, 11])
def test_same_original_birth_is_context_not_caller_ownership_or_current_user_selection(
    birth_task, count
):
    v, _, i, _, s = selected(material(birth_task=birth_task), count=count)
    (link,) = v.import_observations
    assert link.original.same_creator_task is (birth_task == 2)
    assert link.lifetime.birth.task_generation == (s.capture_epoch, birth_task)
    assert link.native_invocation_selected is (count < 6)
    assert not link.delegation_closed and not link.complete_FD_VMA_history
    assert link.lifetime.file.generation == link.original.buffer_generation


def test_later_birth_or_callback_never_fills_original_unknown_getter():
    v, _, i, _, _ = selected(material(known=False, file_returned=True, exporter_returned=True))
    assert i.births and i.files.files[0].file_release_callback_returned
    assert v.import_observations[0].original.buffer_generation is None
    assert v.import_observations[0].lifetime is None
    assert "buffer-birth-not-observed" in v.import_observations[0].unresolved
    assert v.import_lifetimes[0].file_release_callback_returned is None


@pytest.mark.parametrize("reuse", [False, True])
def test_shared_file_lifetime_never_merges_native_origins_and_new_generation_stays_separate(
    reuse,
):
    v, _, _, _, _ = selected(material(second=True, reuse=reuse))
    a, b = v.import_observations
    assert a.backing_origin != b.backing_origin and len(v.backing_observations) == 2
    assert (a.lifetime is b.lifetime) is (not reuse)
    assert a.original.invocation != b.original.invocation
    if reuse:
        assert a.lifetime.file.generation != b.lifetime.file.generation
    else:
        assert a.lifetime.file is b.lifetime.file
    assert all(
        backing.obligation.unresolved and not backing.physical_authority
        for backing in v.backing_observations
    )


def test_failed_native_import_preserves_known_file_without_inventing_backing():
    v, _, _, _, _ = selected(material(failed=True))
    assert v.import_observations[0].lifetime is not None
    assert v.import_observations[0].backing_origin is None and not v.backing_observations
    assert "native-call-failed" in v.import_observations[0].unresolved
    assert not v.accounting_eligible


def test_copied_policy_original_getter_binds_to_refined_not_legacy_reference():
    v, _, i, _, s = selected(material(policy=True))
    assert not i.tasks.allocations.backing_obligations
    assert v.import_observations[0].backing_origin == (s.capture_epoch, 7)
    assert v.backing_observations[0].import_observations[0] is v.import_observations[0]


def test_exporter_callback_without_original_file_return_is_rejected_not_repaired():
    with pytest.raises(ValueError):
        selected(material(file_returned=False, exporter_returned=True))


def test_all_observed_callbacks_returned_still_not_external_FD_VMA_or_physical_closure():
    v, _, _, _, _ = selected(material(file_returned=True, exporter_returned=True, released=True))
    assert all(row.native_release_observed for row in v.backing_observations[0].resources)
    lifetime = v.import_observations[0].lifetime
    assert (
        lifetime.file.file_release_callback_returned and lifetime.exporter.release_callback_returned
    )
    assert not lifetime.complete_FD_VMA_history and not lifetime.delegation_closed
    assert not lifetime.physical_authority and not v.accounting_eligible
    assert v.backing_observations[0].obligation.unresolved


@pytest.mark.parametrize(
    "fault",
    [
        "missing-file",
        "missing-birth",
        "duplicate-birth",
        "missing-getter",
        "duplicate-getter",
        "missing-import",
        "wrong-task",
        "creator",
        "birth-epoch",
        "return-type",
    ],
)
def test_changed_lifetime_projection_rejected_before_filter_even_for_foreign_scope(fault):
    v, r, i, _, s = selected()
    files = i.files
    births = i.births
    imports = i.imports
    if fault == "missing-file":
        files = replace(files, files=())
    elif fault == "missing-birth":
        births = ()
    elif fault == "duplicate-birth":
        births = (*births, births[0])
    elif fault in {"missing-getter", "duplicate-getter"}:
        values = (
            () if fault == "missing-getter" else (*files.buffers.imports, files.buffers.imports[0])
        )
        files = replace(files, buffers=replace(files.buffers, imports=values))
    elif fault == "missing-import":
        imports = ()
    elif fault == "wrong-task":
        imports = (replace(imports[0], task_generation=(s.capture_epoch, 3)),)
    elif fault == "creator":
        imports = (replace(imports[0], same_creator_task=True),)
    elif fault == "birth-epoch":
        births = (
            replace(births[0], buffer_generation=("00000000-0000-4000-8000-000000000009", 1)),
        )
    else:
        files = replace(files, files=(replace(files.files[0], file_release_callback_returned=1),))
    changed = replace(i, original=replace(i.original, files=files, births=births, imports=imports))
    with pytest.raises(ValueError):
        _imports(
            changed,
            r.original.original.original.original.allocations,
            set(),
            (),
            v.resource_observations,
        )


def test_concurrent_readers_share_only_original_lifetime_records_without_checkpoint_mutation():
    r, i, raw, _ = decode(material(second=True))
    before = deepcopy(raw)
    with ThreadPoolExecutor(max_workers=4) as pool:
        values = list(pool.map(lambda _: view(r, i), range(4)))
    assert all(v == values[0] for v in values)
    assert all(v.import_observations[0].lifetime.file is i.files.files[0] for v in values)
    assert raw == before


def test_new_process_rebuilds_original_lifetimes_without_late_birth_or_FD_adoption(tmp_path):
    v, _, _, raw, s = selected(material(second=True, reuse=True))
    expected = json.loads(json.dumps(asdict(v)))
    code = """
import json,sys
from dataclasses import asdict
from gpu_platform_agent.rm_dispatch_windows import Scope
from gpu_platform_agent.rm_root_free_decode import decode
from gpu_platform_agent.runtime_rm_user_tasks import select
v=json.load(sys.stdin);s=Scope(**v['scope'])
r=decode(dict(mode=v['mode'],frames=tuple(bytes.fromhex(f) for f in v['frames']),status=v['status']),s,current=lambda:s)
i=r.original.original.original.original.original.lineage
print(json.dumps(asdict(select(i,v['cut'],dict(pid=200),'a'*64,root_inventory=r))),flush=True)
"""
    payload = dict(
        scope=asdict(s),
        mode=raw["mode"],
        status=raw["status"],
        frames=[f.hex() for f in raw["frames"]],
        cut=cut(),
    )
    p = subprocess.run(
        [sys.executable, "-I", "-B", "-c", code],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        cwd=tmp_path,
        env={"PATH": os.defpath},
    )
    assert p.returncode == 0, p.stderr
    assert json.loads(p.stdout) == expected and not list(tmp_path.iterdir())
