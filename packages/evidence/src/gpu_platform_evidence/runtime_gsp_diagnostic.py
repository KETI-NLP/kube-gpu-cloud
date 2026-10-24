"""Bounded opaque GSP diagnostics in the EXISTING native S1 journal, no grants.

Do not parse/checksum payload here: malformed captured bytes must remain durable
before interpretation. Original S1/ready linkage is not kernel attestation or
allocation/physical authority. No table, source/key, transport or accountant.
"""

import base64
import binascii
import hashlib

from gpu_platform_evidence import digest
from gpu_platform_evidence.node_observation import require, sha, shape, uuid

PROFILE = "runtime-original-gsp-diagnostic/v1"
KINDS = frozenset(
    {
        "GSPDiagnosticBegin",
        "GSPDiagnosticReady",
        "GSPDiagnosticRead",
        "GSPDiagnosticRaw",
        "GSPDiagnosticEnd",
        "GSPDiagnosticCleanup",
    }
)
MODES = {"allocation-request": (112, 112), "free-copies": (96, 96)}
HISTORY_MODE = "rm-dispatch-history"
JOINT_MODE = "rm-gsp-call-copies"
RECOGNITION_MODE = "rm-gsp-recognized-copies"
QUEUE_MODE = "rm-gsp-queue-custody"
RECEIPT_QUEUE_MODE = "rm-gsp-receipt-queue"
QUEUE_WINDOW_MODE = "rm-gsp-queue-window"
QUEUE_INCARNATION_MODE = "rm-gsp-queue-incarnation"
ALLOCATION_INVENTORY_MODE = "rm-native-allocation-descriptors"
IMPORT_INVOCATION_MODE = "rm-native-import-generations"
NATIVE_GRAPH_MODE = "rm-native-resource-chains"
BUFFER_CUSTODY_MODE = "rm-native-buffer-custody"
FILE_CUSTODY_MODE = "rm-native-file-custody"
TASK_GENERATIONS_MODE = "rm-native-task-generations"
TASK_FILE_MODE = "rm-native-task-file-custody"
TASK_LINEAGE_MODE = "rm-native-task-file-lineage"
TASK_LINEAGE_LARGE_MODE = "rm-native-task-file-lineage-1024"
PAGE_GUARD_MODE = "rm-native-task-page-guards-1024"
TASK_PAGE_MODE = "rm-native-task-page-origins-1024"
POLICY_COPY_MODE = "rm-native-task-inherited-policy-copy-1024"
UNIX_REGISTRATION_MODE = "rm-native-task-unix-registration-1024"
UNIX_FILE_MODE = "rm-native-task-unix-file-generations-1024"
CLIENT_CONTEXT_MODE = "rm-native-task-client-context-1024"
FIRMWARE_CONTROL_MODE = "rm-native-task-firmware-control-1024"
CONTROL_COPY_MODE = "rm-native-task-control-copies-1024"
CONTROL_QUEUE_MODE = "rm-native-task-control-queue-1024"
CONTROL_QUEUE_COMPACT_MODE = "rm-native-task-control-queue-1024-v2"
CLOSE_SPAN_MODE = "rm-native-task-private-close-span-1024"
OUTER_CLOSE_MODE = "rm-native-task-private-close-span-1024-v2"
ROOT_FREE_MODE = "rm-native-task-root-free-1024"
VMA_CUSTODY_MODE = "rm-native-task-vma-custody-1024"
VMA_JOINT_MODE = "rm-native-task-vma-joint-custody-1024"
VMA_CONTEXT_MODE = "rm-native-task-vma-context-1024"
CLIENT_STORAGE_MODE = "rm-native-client-storage-context-candidate-1024"
CLOSE_SPAN_MODES = frozenset({CLOSE_SPAN_MODE, OUTER_CLOSE_MODE})
LINK_CHUNK_MODES = frozenset(
    {
        *CLOSE_SPAN_MODES,
        ROOT_FREE_MODE,
        VMA_CUSTODY_MODE,
        VMA_JOINT_MODE,
        VMA_CONTEXT_MODE,
        CLIENT_STORAGE_MODE,
    }
)
CONTROL_QUEUE_MODES = frozenset({CONTROL_QUEUE_MODE, CONTROL_QUEUE_COMPACT_MODE})
BASE64_MODES = frozenset({CONTROL_COPY_MODE, *LINK_CHUNK_MODES, *CONTROL_QUEUE_MODES})
LARGE_CHUNK_MODES = frozenset(
    {
        TASK_LINEAGE_LARGE_MODE,
        PAGE_GUARD_MODE,
        TASK_PAGE_MODE,
        POLICY_COPY_MODE,
        UNIX_REGISTRATION_MODE,
        UNIX_FILE_MODE,
        CLIENT_CONTEXT_MODE,
        FIRMWARE_CONTROL_MODE,
        CONTROL_COPY_MODE,
        CONTROL_QUEUE_MODE,
        CONTROL_QUEUE_COMPACT_MODE,
        CLOSE_SPAN_MODE,
        OUTER_CLOSE_MODE,
        ROOT_FREE_MODE,
        VMA_CUSTODY_MODE,
        VMA_JOINT_MODE,
        VMA_CONTEXT_MODE,
        CLIENT_STORAGE_MODE,
    }
)
CHUNK_MODES = frozenset(
    {
        HISTORY_MODE,
        JOINT_MODE,
        RECOGNITION_MODE,
        QUEUE_MODE,
        RECEIPT_QUEUE_MODE,
        QUEUE_WINDOW_MODE,
        QUEUE_INCARNATION_MODE,
        ALLOCATION_INVENTORY_MODE,
        IMPORT_INVOCATION_MODE,
        NATIVE_GRAPH_MODE,
        BUFFER_CUSTODY_MODE,
        FILE_CUSTODY_MODE,
        TASK_GENERATIONS_MODE,
        TASK_FILE_MODE,
        TASK_LINEAGE_MODE,
        TASK_LINEAGE_LARGE_MODE,
        PAGE_GUARD_MODE,
        TASK_PAGE_MODE,
        POLICY_COPY_MODE,
        UNIX_REGISTRATION_MODE,
        UNIX_FILE_MODE,
        CLIENT_CONTEXT_MODE,
        FIRMWARE_CONTROL_MODE,
        CONTROL_COPY_MODE,
        CONTROL_QUEUE_MODE,
        CONTROL_QUEUE_COMPACT_MODE,
        CLOSE_SPAN_MODE,
        OUTER_CLOSE_MODE,
        ROOT_FREE_MODE,
        VMA_CUSTODY_MODE,
        VMA_JOINT_MODE,
        VMA_CONTEXT_MODE,
        CLIENT_STORAGE_MODE,
    }
)
FALSE = "accounting_eligible release_verified execution_enabled physical_authority original_source_authenticated generation_established all_target_GPU_resources_proven"
BASE = "profile mode capture_epoch " + FALSE


def record_id(binding, kind, value):
    return digest({"scope": binding, "kind": kind, "payload": digest(value)})


def frame_sizes(mode):
    if mode == CLIENT_STORAGE_MODE:
        return (*frame_sizes(VMA_CONTEXT_MODE), 64, 2048)
    if mode == VMA_CONTEXT_MODE:
        return (*frame_sizes(VMA_JOINT_MODE), 64, 3072)
    if mode == VMA_JOINT_MODE:
        return (*frame_sizes(ROOT_FREE_MODE), 64, 2048, 192, 2048, 2048, 2048)
    if mode == VMA_CUSTODY_MODE:
        return (*frame_sizes(ROOT_FREE_MODE), 64, 2048, 64, 2048)
    if mode == ROOT_FREE_MODE:
        return (*frame_sizes(CLIENT_CONTEXT_MODE), 64, 1024, 64, 512, 128, 384 * 224, 128 * 24)
    if mode == OUTER_CLOSE_MODE:
        return (*frame_sizes(CLOSE_SPAN_MODE), 64, 512)
    if mode == CLOSE_SPAN_MODE:
        return (*frame_sizes(CONTROL_QUEUE_COMPACT_MODE), 64, 1024)
    if mode in CONTROL_QUEUE_MODES:
        return (*frame_sizes(CONTROL_COPY_MODE)[:26], 512 * 8, 16, 384 * 4, 64, 64, 128 * 24)
    if mode == CONTROL_COPY_MODE:
        return (*frame_sizes(CLIENT_CONTEXT_MODE), 128, 384 * 304, 384 * 16)
    if mode == FIRMWARE_CONTROL_MODE:
        return frame_sizes(CLIENT_CONTEXT_MODE)
    if mode == CLIENT_CONTEXT_MODE:
        return frame_sizes(UNIX_FILE_MODE)
    if mode == UNIX_FILE_MODE:
        return (*frame_sizes(UNIX_REGISTRATION_MODE), 64, 1024)
    if mode in {TASK_PAGE_MODE, POLICY_COPY_MODE, UNIX_REGISTRATION_MODE}:
        return frame_sizes(PAGE_GUARD_MODE)
    if mode == PAGE_GUARD_MODE:
        return (*frame_sizes(TASK_LINEAGE_LARGE_MODE), 3072, 3072)
    if mode == TASK_LINEAGE_LARGE_MODE:
        return (
            112,
            131072,
            65536,
            *(128,) * 5,
            *(4100,) * 5,
            392,
            4100,
            8192,
            56,
            128,
            4100,
            14468,
        )
    require(type(mode) is str and (mode in MODES or mode in CHUNK_MODES))
    if mode == TASK_LINEAGE_MODE:
        return (*frame_sizes(FILE_CUSTODY_MODE), 11396)
    if mode == TASK_FILE_MODE:
        return (*frame_sizes(FILE_CUSTODY_MODE), 9348)
    if mode == TASK_GENERATIONS_MODE:
        return (*frame_sizes(ALLOCATION_INVENTORY_MODE), 5248)
    if mode == FILE_CUSTODY_MODE:
        return (*frame_sizes(BUFFER_CUSTODY_MODE), 128, 4100)
    if mode == BUFFER_CUSTODY_MODE:
        return (112, 32768, 16384, *(128,) * 5, *(4100,) * 5, 392, 4100, 2048, 56)
    if mode == NATIVE_GRAPH_MODE:
        return (112, 32768, 16384, *(128,) * 5, *(8200,) * 5)
    if mode == IMPORT_INVOCATION_MODE:
        return (112, 32768, 16384, 128, 32800)
    if mode == ALLOCATION_INVENTORY_MODE:
        return (112, 32768, 16384)
    if mode == QUEUE_INCARNATION_MODE:
        return (208, 32768, 36864, 8256, 1040, 1024, 4160, 4096, 2048)
    if mode == QUEUE_WINDOW_MODE:
        return (208, 32768, 36864, 8256, 1040, 1024, 64)
    if mode == RECEIPT_QUEUE_MODE:
        return (208, 32768, 36864, 8256, 1040, 1024)
    if mode == QUEUE_MODE:
        return (208, 32768, 36864, 8256, 1040)
    if mode == RECOGNITION_MODE:
        return (208, 32768, 36864, 8256)
    if mode == JOINT_MODE:
        return (208, 32768, 36864)
    return (80, 65536) if mode == HISTORY_MODE else MODES[mode]


def links(rows, prior=None, *, mode=None):
    if mode == CLIENT_STORAGE_MODE:
        require(type(rows) is list and len(rows) == 64 and all(type(r) is dict for r in rows))
        require(
            prior is None
            or type(prior) is list
            and len(prior) == 64
            and all(type(r) is dict for r in prior)
        )
        # Same getter4, then free2, then the original Root/VMA suffix. This is
        # NOT an old62 relabel, appended old Raw or alternate physical profile.
        kinds = ["client-storage:free-return", "client-storage:free-entry"]
        require([r.get("kind") for r in rows[41:43]] == kinds)
        require(prior is None or [r.get("kind") for r in prior[41:43]] == kinds)
        links(
            rows[:41] + rows[43:],
            None if prior is None else prior[:41] + prior[43:],
            mode=VMA_CONTEXT_MODE,
        )
        for i in (41, 42):
            links(
                [dict(rows[i], kind="completion")],
                None if prior is None else [dict(prior[i], kind="completion")],
                mode=HISTORY_MODE,
            )
        require(len({r["program_id"] for r in rows}) == len({r["link_id"] for r in rows}) == 64)
        return
    if mode == VMA_CONTEXT_MODE:
        require(type(rows) is list and len(rows) == 62 and all(type(r) is dict for r in rows))
        require(
            prior is None
            or type(prior) is list
            and len(prior) == 62
            and all(type(r) is dict for r in prior)
        )
        links(rows[:58], None if prior is None else prior[:58], mode=VMA_JOINT_MODE)
        names = [
            f"vma-{event}:{kind}"
            for event in ("setter", "resolver")
            for kind in ("return", "entry")
        ]
        require([r.get("kind") for r in rows[58:]] == names)
        require(prior is None or [r.get("kind") for r in prior[58:]] == names)
        for i in range(58, 62):
            links(
                [dict(rows[i], kind="completion")],
                None if prior is None else [dict(prior[i], kind="completion")],
                mode=HISTORY_MODE,
            )
        require(len({r["program_id"] for r in rows}) == len({r["link_id"] for r in rows}) == 62)
        return
    if mode in {VMA_CUSTODY_MODE, VMA_JOINT_MODE}:
        count = 58 if mode == VMA_JOINT_MODE else 54
        require(type(rows) is list and len(rows) == count and all(type(r) is dict for r in rows))
        require(
            prior is None
            or type(prior) is list
            and len(prior) == count
            and all(type(r) is dict for r in prior)
        )
        links(rows[:48], None if prior is None else prior[:48], mode=ROOT_FREE_MODE)
        events = (
            ("mmap", "close", "open", "dup", "free")
            if mode == VMA_JOINT_MODE
            else ("mmap", "close", "open")
        )
        names = [f"vma-{event}:{kind}" for event in events for kind in ("return", "entry")]
        require([r.get("kind") for r in rows[48:]] == names)
        require(prior is None or [r.get("kind") for r in prior[48:]] == names)
        for i in range(48, count):
            links(
                [dict(rows[i], kind="completion")],
                None if prior is None else [dict(prior[i], kind="completion")],
                mode=HISTORY_MODE,
            )
        require(len({r["program_id"] for r in rows}) == len({r["link_id"] for r in rows}) == count)
        return
    if mode == ROOT_FREE_MODE:
        require(type(rows) is list and len(rows) == 48 and all(type(r) is dict for r in rows))
        require(
            prior is None
            or type(prior) is list
            and len(prior) == 48
            and all(type(r) is dict for r in prior)
        )
        links(rows[:41], None if prior is None else prior[:41], mode=CLIENT_CONTEXT_MODE)
        names = [
            "close-span:destroy-return",
            "close-span:destroy-entry",
            "file-close:destroy-return",
            "file-close:destroy-entry",
            "root-free:return",
            "root-free:entry",
            "root-free:receipt",
        ]
        require([r.get("kind") for r in rows[41:]] == names)
        require(prior is None or [r.get("kind") for r in prior[41:]] == names)
        for i in range(41, 48):
            links(
                [dict(rows[i], kind="completion")],
                None if prior is None else [dict(prior[i], kind="completion")],
                mode=HISTORY_MODE,
            )
        require(len({r["program_id"] for r in rows}) == len({r["link_id"] for r in rows}) == 48)
        return
    if mode == OUTER_CLOSE_MODE:
        require(type(rows) is list and len(rows) == 50 and all(type(r) is dict for r in rows))
        require(prior is None or type(prior) is list and len(prior) == 50)
        require(prior is None or all(type(r) is dict for r in prior))
        links(rows[:48], None if prior is None else prior[:48], mode=CLOSE_SPAN_MODE)
        names = ["file-close:destroy-return", "file-close:destroy-entry"]
        require([r.get("kind") for r in rows[48:]] == names)
        require(prior is None or [r.get("kind") for r in prior[48:]] == names)

        def outer_normalized(values):
            return [dict(r, kind=k) for r, k in zip(values, ("return", "entry"), strict=True)]

        links(outer_normalized(rows[48:]), None if prior is None else outer_normalized(prior[48:]))
        require(len({r["program_id"] for r in rows}) == len({r["link_id"] for r in rows}) == 50)
        return
    if mode == CLOSE_SPAN_MODE:
        require(type(rows) is list and len(rows) == 48 and all(type(r) is dict for r in rows))
        require(prior is None or type(prior) is list and len(prior) == 48)
        require(prior is None or all(type(r) is dict for r in prior))
        links(rows[:46], None if prior is None else prior[:46], mode=CONTROL_QUEUE_COMPACT_MODE)
        names = ["close-span:destroy-return", "close-span:destroy-entry"]
        require([r.get("kind") for r in rows[46:]] == names)
        require(prior is None or [r.get("kind") for r in prior[46:]] == names)

        def close_normalized(values):
            return [dict(r, kind=k) for r, k in zip(values, ("return", "entry"), strict=True)]

        links(close_normalized(rows[46:]), None if prior is None else close_normalized(prior[46:]))
        require(len({r["program_id"] for r in rows}) == len({r["link_id"] for r in rows}) == 48)
        return
    if mode in CONTROL_QUEUE_MODES:
        require(type(rows) is list and len(rows) == 46 and all(type(r) is dict for r in rows))
        require(prior is None or type(prior) is list and len(prior) == 46)
        require(prior is None or all(type(r) is dict for r in prior))
        links(rows[:43], None if prior is None else prior[:43], mode=CONTROL_COPY_MODE)
        names = ["control-queue:" + k for k in ("recognition-entry", "queue-memset", "queue-free")]
        require([r.get("kind") for r in rows[43:]] == names)
        require(prior is None or [r.get("kind") for r in prior[43:]] == names)
        for i in range(43, 46):
            pair = [dict(rows[41], kind="return"), dict(rows[i], kind="entry")]
            old = (
                None
                if prior is None
                else [dict(prior[41], kind="return"), dict(prior[i], kind="entry")]
            )
            links(pair, old)
        require(len({r["program_id"] for r in rows}) == len({r["link_id"] for r in rows}) == 46)
        return
    if mode == CONTROL_COPY_MODE:
        require(type(rows) is list and len(rows) == 43)
        require(prior is None or type(prior) is list and len(prior) == 43)
        require(all(type(r) is dict for r in rows))
        require(prior is None or all(type(r) is dict for r in prior))
        links(rows[:41], None if prior is None else prior[:41], mode=CLIENT_CONTEXT_MODE)
        kinds = ["control-copy:return", "control-copy:entry"]
        require([r.get("kind") for r in rows[41:]] == kinds)
        require(prior is None or [r.get("kind") for r in prior[41:]] == kinds)
        normalized = [
            dict(r, kind="return" if i == 0 else "entry") for i, r in enumerate(rows[41:])
        ]
        previous = (
            None
            if prior is None
            else [dict(r, kind="return" if i == 0 else "entry") for i, r in enumerate(prior[41:])]
        )
        links(normalized, previous)
        require(len({r["program_id"] for r in rows}) == len({r["link_id"] for r in rows}) == 43)
        return
    if mode == FIRMWARE_CONTROL_MODE:
        require(type(rows) is list and len(rows) == 43)
        require(prior is None or type(prior) is list and len(prior) == 43)
        require(all(type(r) is dict for r in rows))
        require(prior is None or all(type(r) is dict for r in prior))
        links(rows[:41], None if prior is None else prior[:41], mode=CLIENT_CONTEXT_MODE)
        names = ["firmware-control:return", "firmware-control:entry"]
        require([r.get("kind") for r in rows[41:]] == names)
        require(prior is None or [r.get("kind") for r in prior[41:]] == names)
        normalized = [
            dict(r, kind="return" if i == 0 else "entry") for i, r in enumerate(rows[41:])
        ]
        old = (
            None
            if prior is None
            else [dict(r, kind="return" if i == 0 else "entry") for i, r in enumerate(prior[41:])]
        )
        links(normalized, old)
        require(len({r["program_id"] for r in rows}) == len({r["link_id"] for r in rows}) == 43)
        return
    if mode == CLIENT_CONTEXT_MODE:
        require(type(rows) is list and len(rows) == 41)
        require(prior is None or type(prior) is list and len(prior) == 41)
        require(all(type(r) is dict for r in rows))
        require(prior is None or all(type(r) is dict for r in prior))
        links(rows[:37], None if prior is None else prior[:37], mode=UNIX_FILE_MODE)
        names = [
            "client-process:" + k for k in ("pid-return", "pid-entry", "name-return", "name-entry")
        ]
        require([r.get("kind") for r in rows[37:]] == names)
        require(prior is None or [r.get("kind") for r in prior[37:]] == names)
        normalized = [
            dict(r, kind="return" if i % 2 == 0 else "entry") for i, r in enumerate(rows[37:])
        ]
        old = (
            None
            if prior is None
            else [
                dict(r, kind="return" if i % 2 == 0 else "entry") for i, r in enumerate(prior[37:])
            ]
        )
        for i in (0, 2):
            links(normalized[i : i + 2], None if old is None else old[i : i + 2])
        require(len({r["program_id"] for r in rows}) == len({r["link_id"] for r in rows}) == 41)
        return
    if mode == UNIX_FILE_MODE:
        require(type(rows) is list and len(rows) == 37)
        require(prior is None or type(prior) is list and len(prior) == 37)
        require(all(type(r) is dict for r in rows))
        require(prior is None or all(type(r) is dict for r in prior))
        links(rows[:33], None if prior is None else prior[:33], mode=UNIX_REGISTRATION_MODE)
        base = [dict(r, kind="return" if i % 2 == 0 else "entry") for i, r in enumerate(rows[33:])]
        old = (
            None
            if prior is None
            else [
                dict(r, kind="return" if i % 2 == 0 else "entry") for i, r in enumerate(prior[33:])
            ]
        )
        for i, r in enumerate(rows[33:]):
            require(
                r.get("kind")
                == (
                    "unix-file-free:destroy-return",
                    "unix-file-free:destroy-entry",
                    "unix-file-open:open-return",
                    "unix-file-open:open-entry",
                )[i]
            )
            if prior is not None:
                require(prior[33 + i].get("kind") == r.get("kind"))
        links(base[:2], None if old is None else old[:2])
        links(base[2:], None if old is None else old[2:])
        require(len({r["program_id"] for r in rows}) == len({r["link_id"] for r in rows}) == 37)
        return
    policy_copy = mode in {POLICY_COPY_MODE, UNIX_REGISTRATION_MODE}
    if policy_copy:
        mode = PAGE_GUARD_MODE
    if mode == TASK_PAGE_MODE:
        mode = PAGE_GUARD_MODE
    kinds = ["completion"] if mode == HISTORY_MODE else ["return", "entry"]
    if mode in {
        NATIVE_GRAPH_MODE,
        BUFFER_CUSTODY_MODE,
        FILE_CUSTODY_MODE,
        TASK_FILE_MODE,
        TASK_LINEAGE_MODE,
        TASK_LINEAGE_LARGE_MODE,
        PAGE_GUARD_MODE,
    }:
        # The large lane changes call capacity only, never hook coverage.
        kinds = [
            "call-exit",
            "call-entry",
            *[
                f"{resource}:{kind}"
                for resource in ("system-pages", "contiguous-pages", "import", "SGT", "DMA")
                for kind in ("destroy-return", "destroy-entry", "create-return", "create-entry")
            ],
        ]
        if mode in {
            BUFFER_CUSTODY_MODE,
            FILE_CUSTODY_MODE,
            TASK_FILE_MODE,
            TASK_LINEAGE_MODE,
            TASK_LINEAGE_LARGE_MODE,
            PAGE_GUARD_MODE,
        }:
            kinds += [
                f"buffer-{event}:{kind}"
                for event in ("birth", "get", "release")
                for kind in (
                    ("destroy-return", "destroy-entry")
                    if event == "release"
                    else ("create-return", "create-entry")
                )
            ]
        if mode in {
            FILE_CUSTODY_MODE,
            TASK_FILE_MODE,
            TASK_LINEAGE_MODE,
            TASK_LINEAGE_LARGE_MODE,
            PAGE_GUARD_MODE,
        }:
            kinds += ["buffer-file-release:destroy-return", "buffer-file-release:destroy-entry"]
        if mode in {TASK_FILE_MODE, TASK_LINEAGE_MODE, TASK_LINEAGE_LARGE_MODE, PAGE_GUARD_MODE}:
            kinds += ["task-birth"]
    if mode == ALLOCATION_INVENTORY_MODE:
        kinds = ["call-exit", "call-entry"]
    if mode == TASK_GENERATIONS_MODE:
        kinds = ["call-exit", "call-entry", "task-birth"]
    if mode == IMPORT_INVOCATION_MODE:
        kinds = [
            "call-exit",
            "call-entry",
            "destroy-return",
            "destroy-entry",
            "create-return",
            "create-entry",
        ]
    if mode == JOINT_MODE:
        kinds = ["copy-return", "copy-entry", "call-exit", "call-entry"]
    if mode in {RECOGNITION_MODE, QUEUE_MODE, RECEIPT_QUEUE_MODE}:
        kinds = ["recognition-entry", "copy-return", "copy-entry", "call-exit", "call-entry"]
    if mode in {QUEUE_WINDOW_MODE, QUEUE_INCARNATION_MODE}:
        kinds = [
            "queue-memset",
            "queue-free",
            "recognition-entry",
            "copy-return",
            "copy-entry",
            "call-exit",
            "call-entry",
        ]
    if policy_copy:
        kinds += ["policy-copy-return", "policy-copy-entry"]
    require(type(rows) is list and len(rows) == len(kinds))
    require([r.get("kind") if type(r) is dict else None for r in rows] == kinds)
    for index, row in enumerate(rows):
        shape(row, "kind link_id program_id program_tag kernel_probe_missed BPF_recursion_missed")
        for name in ("link_id", "program_id"):
            require(type(row[name]) is int and 0 < row[name] < 2**32)
        tag = row["program_tag"]
        require(type(tag) is str and len(tag) == 16 and all(c in "0123456789abcdef" for c in tag))
        for name in ("kernel_probe_missed", "BPF_recursion_missed"):
            require(type(row[name]) is int and 0 <= row[name] < 2**64)
            require(row[name] >= (prior[index][name] if prior else 0))
        if prior:
            require(
                {k: v for k, v in row.items() if not k.endswith("missed")}
                == {k: v for k, v in prior[index].items() if not k.endswith("missed")}
            )
    require(len({r["link_id"] for r in rows}) == len({r["program_id"] for r in rows}) == len(kinds))


def missed(rows):
    return any(r["kernel_probe_missed"] or r["BPF_recursion_missed"] for r in rows)


def capture_status(mode, value):
    frame_sizes(mode)
    if mode in CHUNK_MODES:
        shape(value, "scope_matches stable sealed")
        require(all(type(v) is bool for v in value.values()))
        return
    shape(
        value,
        "scope_matches armed phase depth errors pending_fields_clear last_copy_matches worker_ids",
    )
    for name in ("scope_matches", "armed", "pending_fields_clear", "last_copy_matches"):
        require(type(value[name]) is bool)
    for name, limit in (("phase", 4), ("depth", 8), ("errors", 1)):
        require(type(value[name]) is int and 0 <= value[name] <= limit)
    ids = value["worker_ids"]
    require(type(ids) is list and len(ids) == (1 if mode == "allocation-request" else 2))
    require(
        all(
            type(w) is int
            and 0 <= w < 2**64
            and (w >> 32) < 2**31
            and (w & 0xFFFFFFFF) < 2**31
            and (w == 0 or w >> 32 > 0 and w & 0xFFFFFFFF > 0)
            for w in ids
        )
    )


def complete_copy_metadata(mode, value):
    capture_status(mode, value)
    if mode in CHUNK_MODES:
        # Copy metadata only. Do NOT parse kernel bytes before durable Raw or
        # mistake stable/sealed for full RM coverage, native or physical end.
        return all(value.values())
    return (
        all(
            value[n] is True
            for n in ("scope_matches", "armed", "pending_fields_clear", "last_copy_matches")
        )
        and value["phase"] == (2 if mode == "allocation-request" else 4)
        and value["depth"] == value["errors"] == 0
        and (mode != "allocation-request" or all(value["worker_ids"]))
    )


def base(value):
    require(type(value) is dict)
    frame_sizes(value.get("mode"))
    require(value.get("profile") == PROFILE)
    uuid(value.get("capture_epoch"))
    require(all(value.get(k) is False for k in FALSE.split()))


def encode_frames(mode, frames):
    """Closed lossless transport codec. Legacy modes stay byte-identical hex."""
    sizes = frame_sizes(mode)
    require(type(frames) is tuple and len(frames) == len(sizes))
    require(all(type(f) is bytes and len(f) == n for f, n in zip(frames, sizes, strict=True)))
    return [
        base64.b64encode(f).decode("ascii") if mode in BASE64_MODES else f.hex() for f in frames
    ]


def decode_frames(mode, frames):
    sizes = frame_sizes(mode)
    require(type(frames) is list and len(frames) == len(sizes))
    result = []
    for frame, size in zip(frames, sizes, strict=True):
        require(type(frame) is str)
        if mode in BASE64_MODES:
            require(len(frame) == 4 * ((size + 2) // 3))
            try:
                raw = base64.b64decode(frame, validate=True)
            except (ValueError, binascii.Error):
                raise ValueError("InvalidControlCopyFrameEncoding") from None
            require(len(raw) == size and base64.b64encode(raw).decode("ascii") == frame)
        else:
            require(len(frame) == size * 2 and all(c in "0123456789abcdef" for c in frame))
            raw = bytes.fromhex(frame)
        result.append(raw)
    return tuple(result)


def raw_value(value, prior=None):
    base(value)
    mode = value["mode"]
    shape(value, BASE + " begin_sha256 links frames raw_sha256 current_after_read status")
    links(value["links"], prior, mode=mode)
    require(type(value["current_after_read"]) is bool)
    capture_status(mode, value["status"])
    frames = value["frames"]
    decoded = decode_frames(mode, frames)
    sha(value["raw_sha256"])
    require(hashlib.sha256(b"".join(decoded)).hexdigest() == value["raw_sha256"])
    if mode == "allocation-request" and value["status"]["last_copy_matches"]:
        require(frames[0] == frames[1])


def replay_event(kind, value, binding, opened, ready, operations, states):
    base(value)
    mode = value["mode"]
    if kind == "GSPDiagnosticBegin":
        shape(value, BASE + " open_sha256 ready_sha256")
        require(opened is not None and ready is not None and mode not in states)
        require(
            not operations.keys()
            & {"create", "start", "terminate", "kill", "delete", "device-deny"}
        )
        require(not any(k.startswith("deadline-stop-") for k in operations))
        require(value["open_sha256"] == digest(opened) and value["ready_sha256"] == digest(ready))
        require(
            {k: v for k, v in ready["capture"]["cgroup"].items() if k != "group"}
            == opened["cgroup"]
        )
        require(
            not any(s["begin"]["capture_epoch"] == value["capture_epoch"] for s in states.values())
        )
        states[mode] = {"begin": value}
        return
    continuation(kind, value, states)


def continuation(kind, value, states):
    """Closed diagnostic order after Begin; no Open/Ready custody attestation.

    The native replay validates Begin against its entire original S1 first.
    Transport replay cannot reconstruct that trust and must keep it FALSE.
    """
    base(value)
    mode = value["mode"]
    require(mode in states)
    entry = states[mode]
    require(value["capture_epoch"] == entry["begin"]["capture_epoch"])
    require(value.get("begin_sha256") == digest(entry["begin"]))
    if kind == "GSPDiagnosticCleanup":
        shape(value, BASE + " begin_sha256 resources_closed")
        require("end" in entry and "cleanup" not in entry)
        require(type(value["resources_closed"]) is bool)
        entry["cleanup"] = value
        return
    require("end" not in entry)
    if kind == "GSPDiagnosticReady":
        shape(value, BASE + " begin_sha256 links")
        require("ready" not in entry)
        links(value["links"], mode=mode)
        require(not missed(value["links"]))
        for old in states.values():
            if "ready" in old:
                for name in ("link_id", "program_id"):
                    require(
                        {r[name] for r in value["links"]}.isdisjoint(
                            r[name] for r in old["ready"]["links"]
                        )
                    )
        entry["ready"] = value
    elif kind == "GSPDiagnosticRead":
        shape(value, BASE + " begin_sha256")
        require("ready" in entry and "read" not in entry)
        entry["read"] = value
    elif kind == "GSPDiagnosticRaw":
        require("read" in entry and "raw" not in entry)
        raw_value(value, entry["ready"]["links"])
        entry["raw"] = value
    else:
        require(kind == "GSPDiagnosticEnd")
        shape(value, BASE + " begin_sha256 reason resources_closed links")
        require(value["reason"] in {"Planned", "ScopeLost", "ReadFailed", "OwnerLost", "Gap"})
        require(type(value["resources_closed"]) is bool)
        if "ready" in entry:
            links(value["links"], entry.get("raw", entry["ready"])["links"], mode=mode)
        else:
            require(value["links"] == [])
        if value["reason"] == "Planned":
            require("raw" in entry and entry["raw"]["current_after_read"] is True)
            require(complete_copy_metadata(mode, entry["raw"]["status"]))
            require(value["resources_closed"] is True and not missed(value["links"]))
        entry["end"] = value
