"""Exact PUBLIC ARM ELF DATA oracle; no module/driver execution."""

import argparse
import hashlib
import json
import struct
from pathlib import Path

from scripts.verify_gsp_queue_abi import verify as verify_queue


def verify(path):
    prior = verify_queue(path)  # Whole module SHA and complete existing frame/copy oracles.
    raw = Path(path).read_bytes()
    at = struct.unpack_from("<Q", raw, 40)[0]
    count = struct.unpack_from("<H", raw, 60)[0]
    sections = [struct.unpack_from("<IIQQQQIIQQ", raw, at + i * 64) for i in range(count)]

    def data(i):
        return raw[sections[i][4] : sections[i][4] + sections[i][5]]

    table = next(i for i, s in enumerate(sections) if s[1] == 2)
    names = data(sections[table][6])
    symbols = [
        (names[n : names.index(b"\0", n)].decode(), info & 15, s, p, size)
        for n, info, _, s, p, size in struct.iter_unpack("<IBBHQQ", data(table))
    ]
    words = {
        "_kgspRpcRecvPoll": {28: 0xAA0103F6},  # original pRpc x1 -> x22
        "_kgspCompleteRpcHistoryEntry": {8: 0xA9025BF5, 12: 0x52800516},
        "_kgspRpcSendMessage": {12: 0xAA0103F3, 108: 0xF9428A60, 116: 0x94000000},
    }
    selected = {}
    for name, entries in words.items():
        matches = [s for s in symbols if s[0] == name and s[1] == 2]
        if len(matches) != 1:
            raise ValueError("public-receipt-queue-ABI")
        _, _, section, start, size = selected[name] = matches[0]
        code = data(section)[start : start + size]
        if any(struct.unpack_from("<I", code, p)[0] != w for p, w in entries.items()):
            raise ValueError("public-receipt-queue-ABI")
        if name == "_kgspRpcSendMessage" and (
            size != 384
            or hashlib.sha256(code).hexdigest()
            != "56790abf28e490eb901c4a67bce7e80d42c0b1850e87e6a720127343520a3503"
        ):
            raise ValueError("public-receipt-queue-ABI")
    _, _, section, start, _ = selected["_kgspRpcSendMessage"]
    targets = []
    for i, s in enumerate(sections):
        if s[1] != 4 or s[6] != table or s[7] != section:
            continue
        for p, info, addend in struct.iter_unpack("<QQq", data(i)):
            if p == start + 116 and info & 0xFFFFFFFF == 283:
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
    if targets != ["GspMsgQueueSendCommand"]:
        raise ValueError("public-receipt-queue-ABI")
    return dict(
        public_module_sha256=prior["public_module_sha256"],
        public_field="OBJRPC.pMessageQueueInfo",
        public_field_offset=1296,
        poll_saved_x22_helper_FP_offset=40,
        live_x22_clobbered_to=40,
        fixed_extra_read_bytes_per_classified_receipt=16,
        total_fixed_read_bytes_per_classified_receipt=48,
        MQI_dereference_or_export=False,
        queue_lifetime_or_physical_authority=False,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("public_module", type=Path)
    print(json.dumps(verify(parser.parse_args().public_module), sort_keys=True))
