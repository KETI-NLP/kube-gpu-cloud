"""Real signatures/fragment replay, synthetic opaque payload not kernel proof."""

import hashlib
from copy import deepcopy

import pytest
from gpu_platform_agent.runtime_gsp_observation import projection_rows
from gpu_platform_evidence import canonical, digest, generate
from gpu_platform_evidence import gsp_observation as original
from gpu_platform_evidence import gsp_observation_chunks as chunks
from gpu_platform_evidence import runtime_dispatch as native
from gpu_platform_evidence import runtime_gsp_diagnostic as gsp
from gpu_platform_evidence.boundary_events import signed as native_signed
from gpu_platform_evidence.observation import MAX_BYTES, signed, verify
from test_gsp_observation import diagnostics, rechain
from test_observation_ingest import registration


def coverage(mode=gsp.JOINT_MODE):
    if mode == gsp.CLIENT_STORAGE_MODE:
        original = coverage(gsp.VMA_CONTEXT_MODE)
        extra = [
            dict(
                kind="client-storage:" + kind,
                link_id=7000000 + i,
                program_id=8000000 + i,
                program_tag="f" * 16,
                kernel_probe_missed=0,
                BPF_recursion_missed=0,
            )
            for i, kind in enumerate(("free-return", "free-entry"))
        ]
        return original[:41] + extra + original[41:]
    if mode == gsp.VMA_CONTEXT_MODE:
        names = [
            f"vma-{event}:{kind}"
            for event in ("setter", "resolver")
            for kind in ("return", "entry")
        ]
        return coverage(gsp.VMA_JOINT_MODE) + [
            dict(
                kind=kind,
                link_id=5000000 + i,
                program_id=6000000 + i,
                program_tag="e" * 16,
                kernel_probe_missed=0,
                BPF_recursion_missed=0,
            )
            for i, kind in enumerate(names)
        ]
    if mode in {gsp.VMA_CUSTODY_MODE, gsp.VMA_JOINT_MODE}:
        names = [
            f"vma-{event}:{kind}"
            for event in (
                ("mmap", "close", "open", "dup", "free")
                if mode == gsp.VMA_JOINT_MODE
                else ("mmap", "close", "open")
            )
            for kind in ("return", "entry")
        ]
        return coverage(gsp.ROOT_FREE_MODE) + [
            dict(
                kind=kind,
                link_id=3000000 + i,
                program_id=4000000 + i,
                program_tag="d" * 16,
                kernel_probe_missed=0,
                BPF_recursion_missed=0,
            )
            for i, kind in enumerate(names)
        ]
    if mode == gsp.ROOT_FREE_MODE:
        names = [
            "close-span:destroy-return",
            "close-span:destroy-entry",
            "file-close:destroy-return",
            "file-close:destroy-entry",
            "root-free:return",
            "root-free:entry",
            "root-free:receipt",
        ]
        return coverage(gsp.CLIENT_CONTEXT_MODE) + [
            dict(
                kind=k,
                link_id=1000000 + i,
                program_id=2000000 + i,
                program_tag="c" * 16,
                kernel_probe_missed=0,
                BPF_recursion_missed=0,
            )
            for i, k in enumerate(names)
        ]
    if mode == gsp.OUTER_CLOSE_MODE:
        return coverage(gsp.CLOSE_SPAN_MODE) + [
            dict(
                kind="file-close:" + kind,
                link_id=1490 + i,
                program_id=1590 + i,
                program_tag="b" * 16,
                kernel_probe_missed=0,
                BPF_recursion_missed=0,
            )
            for i, kind in enumerate(("destroy-return", "destroy-entry"))
        ]
    if mode == gsp.CLOSE_SPAN_MODE:
        return coverage(gsp.CONTROL_QUEUE_COMPACT_MODE) + [
            dict(
                kind="close-span:" + kind,
                link_id=1290 + i,
                program_id=1390 + i,
                program_tag="a" * 16,
                kernel_probe_missed=0,
                BPF_recursion_missed=0,
            )
            for i, kind in enumerate(("destroy-return", "destroy-entry"))
        ]
    if mode in gsp.CONTROL_QUEUE_MODES:
        return coverage(gsp.CONTROL_COPY_MODE) + [
            dict(
                kind="control-queue:" + kind,
                link_id=1090 + i,
                program_id=1190 + i,
                program_tag="e" * 16,
                kernel_probe_missed=0,
                BPF_recursion_missed=0,
            )
            for i, kind in enumerate(("recognition-entry", "queue-memset", "queue-free"))
        ]
    if mode == gsp.CONTROL_COPY_MODE:
        return coverage(gsp.CLIENT_CONTEXT_MODE) + [
            dict(
                kind="control-copy:" + kind,
                link_id=890 + i,
                program_id=990 + i,
                program_tag="f" * 16,
                kernel_probe_missed=0,
                BPF_recursion_missed=0,
            )
            for i, kind in enumerate(("return", "entry"))
        ]
    if mode == gsp.FIRMWARE_CONTROL_MODE:
        return coverage(gsp.CLIENT_CONTEXT_MODE) + [
            dict(
                kind="firmware-control:" + kind,
                link_id=880 + i,
                program_id=980 + i,
                program_tag="e" * 16,
                kernel_probe_missed=0,
                BPF_recursion_missed=0,
            )
            for i, kind in enumerate(("return", "entry"))
        ]
    if mode == gsp.CLIENT_CONTEXT_MODE:
        return coverage(gsp.UNIX_FILE_MODE) + [
            dict(
                kind="client-process:" + kind,
                link_id=870 + i,
                program_id=970 + i,
                program_tag="d" * 16,
                kernel_probe_missed=0,
                BPF_recursion_missed=0,
            )
            for i, kind in enumerate(("pid-return", "pid-entry", "name-return", "name-entry"))
        ]
    if mode == gsp.UNIX_FILE_MODE:
        return coverage(gsp.UNIX_REGISTRATION_MODE) + [
            dict(
                kind=k,
                link_id=850 + i,
                program_id=950 + i,
                program_tag="c" * 16,
                kernel_probe_missed=0,
                BPF_recursion_missed=0,
            )
            for i, k in enumerate(
                (
                    "unix-file-free:destroy-return",
                    "unix-file-free:destroy-entry",
                    "unix-file-open:open-return",
                    "unix-file-open:open-entry",
                )
            )
        ]
    if mode in {gsp.POLICY_COPY_MODE, gsp.UNIX_REGISTRATION_MODE}:
        return coverage(gsp.TASK_PAGE_MODE) + [
            dict(
                kind=k,
                link_id=832 + i,
                program_id=932 + i,
                program_tag="b" * 16,
                kernel_probe_missed=0,
                BPF_recursion_missed=0,
            )
            for i, k in enumerate(("policy-copy-return", "policy-copy-entry"))
        ]
    if mode == gsp.TASK_PAGE_MODE:
        return coverage(gsp.PAGE_GUARD_MODE)
    if mode in {
        gsp.TASK_FILE_MODE,
        gsp.TASK_LINEAGE_MODE,
        gsp.TASK_LINEAGE_LARGE_MODE,
        gsp.PAGE_GUARD_MODE,
    }:
        return coverage(gsp.FILE_CUSTODY_MODE) + [
            dict(
                kind="task-birth",
                link_id=831,
                program_id=931,
                program_tag="a" * 16,
                kernel_probe_missed=0,
                BPF_recursion_missed=0,
            )
        ]
    if mode == gsp.TASK_GENERATIONS_MODE:
        rows = coverage(gsp.ALLOCATION_INVENTORY_MODE)
        return rows + [
            dict(
                kind="task-birth",
                link_id=805,
                program_id=905,
                program_tag="a" * 16,
                kernel_probe_missed=0,
                BPF_recursion_missed=0,
            )
        ]
    if mode == gsp.FILE_CUSTODY_MODE:
        rows = coverage(gsp.BUFFER_CUSTODY_MODE)
        return rows + [
            dict(
                kind="buffer-file-release:" + k,
                link_id=829 + i,
                program_id=929 + i,
                program_tag="a" * 16,
                kernel_probe_missed=0,
                BPF_recursion_missed=0,
            )
            for i, k in enumerate(("destroy-return", "destroy-entry"))
        ]
    if mode == gsp.BUFFER_CUSTODY_MODE:
        rows = coverage(gsp.NATIVE_GRAPH_MODE)
        kinds = [
            f"buffer-{event}:{kind}"
            for event in ("birth", "get", "release")
            for kind in (
                ("destroy-return", "destroy-entry")
                if event == "release"
                else ("create-return", "create-entry")
            )
        ]
        return rows + [
            dict(
                kind=k,
                link_id=823 + i,
                program_id=923 + i,
                program_tag="a" * 16,
                kernel_probe_missed=0,
                BPF_recursion_missed=0,
            )
            for i, k in enumerate(kinds)
        ]
    if mode == gsp.NATIVE_GRAPH_MODE:
        kinds = (
            "call-exit",
            "call-entry",
            *[
                f"{resource}:{kind}"
                for resource in ("system-pages", "contiguous-pages", "import", "SGT", "DMA")
                for kind in ("destroy-return", "destroy-entry", "create-return", "create-entry")
            ],
        )
        return [
            dict(
                kind=k,
                link_id=801 + i,
                program_id=901 + i,
                program_tag="a" * 16,
                kernel_probe_missed=0,
                BPF_recursion_missed=0,
            )
            for i, k in enumerate(kinds)
        ]
    if mode == gsp.IMPORT_INVOCATION_MODE:
        kinds = (
            "call-exit",
            "call-entry",
            "destroy-return",
            "destroy-entry",
            "create-return",
            "create-entry",
        )
        return [
            dict(
                kind=k,
                link_id=801 + i,
                program_id=901 + i,
                program_tag="a" * 16,
                kernel_probe_missed=0,
                BPF_recursion_missed=0,
            )
            for i, k in enumerate(kinds)
        ]
    if mode == gsp.ALLOCATION_INVENTORY_MODE:
        return [row for row in coverage() if row["kind"] in {"call-exit", "call-entry"}]
    if mode in {gsp.QUEUE_WINDOW_MODE, gsp.QUEUE_INCARNATION_MODE}:
        rows = coverage(gsp.RECEIPT_QUEUE_MODE)
        kinds = ["queue-memset", "queue-free", *[r["kind"] for r in rows]]
        return [
            dict(
                kind=k,
                link_id=801 + i,
                program_id=901 + i,
                program_tag="a" * 16,
                kernel_probe_missed=0,
                BPF_recursion_missed=0,
            )
            for i, k in enumerate(kinds)
        ]
    return [
        dict(
            kind=kind,
            link_id=801 + i,
            program_id=901 + i,
            program_tag="a" * 16,
            kernel_probe_missed=0,
            BPF_recursion_missed=0,
        )
        for i, kind in enumerate(
            (
                ("recognition-entry",)
                if mode in {gsp.RECOGNITION_MODE, gsp.QUEUE_MODE, gsp.RECEIPT_QUEUE_MODE}
                else ()
            )
            + ("copy-return", "copy-entry", "call-exit", "call-entry")
        )
    ]


def joint(reg, *, material=None, mode=gsp.JOINT_MODE, end_reason="Planned"):
    _, old, key = diagnostics(reg)
    frames = material or tuple(bytes(n) for n in gsp.frame_sizes(mode))
    records, previous = [], "0" * 64
    for record in old["records"]:
        body = deepcopy(record["body"])
        value = body["payload"]
        value["mode"] = mode
        if "links" in value:
            value["links"] = coverage(mode)
        if body["kind"] == "GSPDiagnosticBegin":
            begin = value
        else:
            value["begin_sha256"] = digest(begin)
        if body["kind"] == "GSPDiagnosticRaw":
            value.update(
                frames=gsp.encode_frames(mode, frames),
                raw_sha256=hashlib.sha256(b"".join(frames)).hexdigest(),
                status=dict(scope_matches=True, stable=True, sealed=True),
            )
        if body["kind"] == "GSPDiagnosticEnd":
            value["reason"] = end_reason
        body.update(
            previous_hash=previous,
            payload_sha256=digest(value),
            operation_id=gsp.record_id(old["scope"], body["kind"], value),
        )
        copied = native_signed(key, native.JOURNAL, body)
        records.append(copied)
        previous = digest(copied)
    bundle = old | dict(records=records)
    (rows,) = projection_rows(bundle, reg["pod_uids"][0], reg).values()
    return rows, bundle, key


def test_joint_has_explicit_three_frames_and_four_links_never_old_mode_or_global_limit_lift():
    observer, reg = registration()
    rows, bundle, _ = joint(reg)
    assert gsp.frame_sizes(gsp.JOINT_MODE) == (208, 32768, 36864)
    assert gsp.frame_sizes(gsp.HISTORY_MODE) == (80, 65536)
    assert len(rows) == 23 and chunks.MAX_CHUNKS == 24 and MAX_BYTES == 32768
    assert all(
        len(canonical(signed(observer, reg, row))) <= MAX_BYTES
        and verify(signed(observer, reg, row), reg) == row
        for row in rows
    )
    pieces = [
        r["projection"][0]["record_fragment"]
        for r in rows
        if "record_fragment" in r["projection"][0]
    ]
    assert b"".join(bytes.fromhex(p["data"]) for p in pieces) == canonical(bundle["records"][3])
    result = original.prefix(rows, reg)
    assert result["raw"] == bundle["records"][3]["body"]["payload"]
    assert result["end"]["reason"] == "Planned" and result["cleanup"]["resources_closed"]
    assert all(result["raw"][name] is False for name in gsp.FALSE.split())


def test_every_partial_piece_ACK_has_no_native_raw_or_end_and_keeps_same_capture():
    _, reg = registration()
    rows, *_ = joint(reg)
    for stop in range(4, len(rows) - 2):
        entry = original.prefix(rows[:stop], reg)
        assert "transport_pending" in entry and not entry.keys() & {"raw", "end", "cleanup"}
        assert entry["begin"]["mode"] == gsp.JOINT_MODE


@pytest.mark.parametrize(
    "fault",
    [
        "missing",
        "duplicate",
        "reorder",
        "early-end",
        "identity",
        "cross-session",
        "data",
        "total",
        "offset",
        "hash",
    ],
)
def test_loss_mix_reordering_and_tamper_cannot_complete_even_with_rechained_transport(fault):
    _, reg = registration()
    rows, *_ = joint(reg)
    if fault == "missing":
        del rows[4]
    elif fault == "duplicate":
        rows.insert(4, deepcopy(rows[3]))
    elif fault == "reorder":
        rows[3], rows[4] = rows[4], rows[3]
    elif fault == "early-end":
        rows[4] = deepcopy(rows[-2])
    elif fault == "identity":
        rows[4]["projection"][0]["journal_key"] = generate()[1]
    elif fault == "cross-session":
        rows[4]["session_id"] = "00000000-0000-0000-0000-000000000099"
    else:
        fragment = rows[4]["projection"][0]["record_fragment"]
        if fault == "data":
            fragment["data"] = ("00" if fragment["data"][:2] != "00" else "01") + fragment["data"][
                2:
            ]
        elif fault == "total":
            fragment["record_bytes"] += 1
        elif fault == "offset":
            fragment["offset"] = 0
        else:
            fragment["record_sha256"] = "a" * 64
    with pytest.raises(ValueError):
        original.prefix(rechain(rows), reg)


def test_original_whole_signature_not_replaced_by_valid_observer_or_new_fragment_hash():
    _, reg = registration()
    rows, bundle, _ = joint(reg)
    raw = deepcopy(bundle["records"][3])
    raw["signature"] = "0" * 128
    encoded = canonical(raw)
    offset = 0
    for row in rows:
        part = row["projection"][0].get("record_fragment")
        if part:
            size = len(bytes.fromhex(part["data"]))
            part.update(
                record_sha256=hashlib.sha256(encoded).hexdigest(),
                data=encoded[offset : offset + size].hex(),
            )
            offset += size
    assert offset == len(encoded)
    original.prefix(rechain(rows[:4]), reg)
    with pytest.raises(ValueError, match="InvalidNativeDiagnosticSignature"):
        original.prefix(rechain(rows), reg)


@pytest.mark.parametrize(
    "which",
    [
        "legacy-mode",
        "legacy-frames",
        "legacy-links",
        "missing-link",
        "duplicate-link",
        "reordered-link",
        "flag",
    ],
)
def test_closed_new_shape_cannot_launder_legacy_or_attest_source(which):
    _, reg = registration()
    _, bundle, _ = joint(reg)
    value = deepcopy(bundle["records"][3]["body"]["payload"])
    if which == "legacy-mode":
        value["mode"] = gsp.HISTORY_MODE
    elif which == "legacy-frames":
        value["frames"] = ["00" * 80, "00" * 65536]
    elif which == "legacy-links":
        value["links"] = value["links"][:1]
        value["links"][0]["kind"] = "completion"
    elif which == "missing-link":
        value["links"].pop()
    elif which == "duplicate-link":
        value["links"][1]["link_id"] = value["links"][0]["link_id"]
    elif which == "reordered-link":
        value["links"].reverse()
    else:
        value["original_source_authenticated"] = True
    with pytest.raises(ValueError):
        gsp.raw_value(value)
