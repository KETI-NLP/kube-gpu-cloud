"""Exact public ELF DATA oracle for LR-only queue transition invalidators."""

import argparse
import hashlib
import json
import struct
from pathlib import Path

from scripts.verify_gsp_receipt_queue_abi import verify as verify_receipts

FUNCTIONS = {
    "GspMsgQueuesInit": (1328, "06f36cb416ab628cf289c3efcdd1da1a2619f48a63f9934de5dd19344ba0fc0b"),
    "GspMsgQueuesCleanup": (
        148,
        "00600f956f2def830fcbc544e3dacd71dceb31002310fbffd2acf435589edbf9",
    ),
    "GspStatusQueueInit": (444, "ee7a352a559bb7d85489894f16e8386b64d9309b61ee121c0cba3f7cb5250f3d"),
    "portMemSet": (24, "82d1635319772b142e7ce6ab01318c77d82d5189134b1363ff357883794c14ae"),
    "portMemFree": (92, "8512a142f7adf200d5e4179d5195f5e42b66ba899e757be7b75280739e93419e"),
    "_portMemFreeUntracked": (
        12,
        "4842dcc3d31621e18480054efa54a7b0dd26d2a9a9adf22fa3bb18c838dbe526",
    ),
    "_portMemAllocatorFreeWrapper": (
        8,
        "9da343cb4cc431d0643a564ba841b5352cd4b032f96962fa2b77eb271c7a5278",
    ),
}
EDGES = (
    ("GspMsgQueuesInit", 64, "portMemSet", 283),
    ("GspMsgQueuesInit", 456, "portMemSet", 283),
    ("GspMsgQueuesInit", 572, "portMemSet", 283),
    ("GspMsgQueuesInit", 1160, "portMemFree", 283),
    ("GspMsgQueuesCleanup", 36, "portMemFree", 283),
    ("GspMsgQueuesCleanup", 120, "portMemFree", 283),
    ("GspStatusQueueInit", 352, "portMemFree", 283),
    ("portMemSet", 12, "os_mem_set", 282),
    ("_portMemAllocatorFreeWrapper", 4, "_portMemFreeUntracked", 282),
    ("_portMemFreeUntracked", 4, "os_free_mem", 282),
)


def verify(path):
    prior = verify_receipts(path)
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != prior["public_module_sha256"]:
        raise ValueError("public-queue-window-ABI")
    at = struct.unpack_from("<Q", raw, 40)[0]
    count = struct.unpack_from("<H", raw, 60)[0]
    sections = [struct.unpack_from("<IIQQQQIIQQ", raw, at + i * 64) for i in range(count)]

    def data(i):
        return raw[sections[i][4] : sections[i][4] + sections[i][5]]

    table = next(i for i, s in enumerate(sections) if s[1] == 2)
    strings = data(sections[table][6])
    symbols = [
        (strings[n : strings.index(b"\0", n)].decode(), info & 15, section, p, size)
        for n, info, _, section, p, size in struct.iter_unpack("<IBBHQQ", data(table))
    ]
    selected = {}
    for name, (length, sha) in FUNCTIONS.items():
        matches = [s for s in symbols if s[0] == name and s[1] == 2]
        if len(matches) != 1:
            raise ValueError("public-queue-window-ABI")
        _, _, section, start, size = selected[name] = matches[0]
        if size != length or hashlib.sha256(data(section)[start : start + size]).hexdigest() != sha:
            raise ValueError("public-queue-window-ABI")
    for name, offset, callee, relocation in EDGES:
        _, _, section, start, _ = selected[name]
        targets = []
        for i, s in enumerate(sections):
            if s[1] != 4 or s[6] != table or s[7] != section:
                continue
            for p, info, addend in struct.iter_unpack("<QQq", data(i)):
                if p != start + offset or info & 0xFFFFFFFF != relocation:
                    continue
                target = symbols[info >> 32]
                targets.extend(
                    [target[0]]
                    if target[1] != 3
                    else [
                        n
                        for n, k, j, p, _ in symbols
                        if k == 2 and (j, p) == (target[2], target[3] + addend)
                    ]
                )
        if targets != [callee]:
            raise ValueError("public-queue-window-ABI")
    return dict(
        public_module_sha256=prior["public_module_sha256"],
        functions=FUNCTIONS,
        call_edges=EDGES,
        selected_transition_sites=7,
        kernel_payload_pointer_PID_or_user_reads=0,
        allocator_callback_dispatch_is_indirect=True,
        exhaustive_lifecycle_or_queue_birth_proven=False,
        quiet_window_not_absence_of_every_possible_reset=True,
        physical_or_accounting_authority=False,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("public_module", type=Path)
    print(json.dumps(verify(parser.parse_args().public_module), sort_keys=True))
