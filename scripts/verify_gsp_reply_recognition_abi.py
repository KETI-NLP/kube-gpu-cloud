"""Pinned PUBLIC ELF compiler-frame/branch oracle; never load ARM or host ELF.

No inferred dynamic authority: the real loader must independently pin the
loaded module and current execution. Disassembly names alone are insufficient.
"""

import argparse
import hashlib
import json
import struct
from pathlib import Path

MODULE_SHA256 = "b6ec4003f5cebfde5d45c21d94c0929a98bca89a28dd4ca326de32447da47719"
FUNCTIONS = {
    "_kgspRpcRecvPoll": (2156, "2ec09f1770092f07cd136d8467918fe6615598e2b2889462051bb758faa8bc38"),
    "_kgspCompleteRpcHistoryEntry": (
        156,
        "c0527c528dffaf3d521f9c3bd31cdbe408b99c1451f55e0edcfeda84adc2d283",
    ),
    "osGetTimestamp": (48, "36a962903f64058e89eb5338c29117673af9d2ab7dbed2c9366121a911578501"),
}


def verify(path):
    def require(value):
        if not value:
            raise ValueError("public-recognition-ABI-mismatch")

    raw = Path(path).read_bytes()
    require(len(raw) == 19237726 and hashlib.sha256(raw).hexdigest() == MODULE_SHA256)
    require(raw[:6] == b"\x7fELF\x02\x01" and struct.unpack_from("<HH", raw, 16) == (1, 183))
    offset = struct.unpack_from("<Q", raw, 40)[0]
    size, count, _ = struct.unpack_from("<HHH", raw, 58)
    require(size == 64 and 0 < count < 65536 and offset + size * count <= len(raw))
    sections = [struct.unpack_from("<IIQQQQIIQQ", raw, offset + i * 64) for i in range(count)]

    def blob(index):
        section = sections[index]
        require(section[4] + section[5] <= len(raw))
        return raw[section[4] : section[4] + section[5]]

    tables = [i for i, section in enumerate(sections) if section[1] == 2]
    require(len(tables) == 1)
    table = tables[0]
    strings = blob(sections[table][6])
    symbols = [
        (strings[n : strings.index(b"\0", n)].decode(), info & 15, section, value, length)
        for n, info, _, section, value, length in struct.iter_unpack("<IBBHQQ", blob(table))
    ]
    selected = {}
    code = {}
    for name, (length, sha) in FUNCTIONS.items():
        matches = [s for s in symbols if s[0] == name and s[1] == 2]
        require(len(matches) == 1)
        _, _, section, at, actual = matches[0]
        require(actual == length)
        material = blob(section)[at : at + actual]
        require(hashlib.sha256(material).hexdigest() == sha)
        selected[name] = matches[0]
        code[name] = material
    # Independent concrete words, not just trusted prose/disassembler labels.
    words = {
        "_kgspRpcRecvPoll": {
            40: 0x2A0203F4,
            44: 0x2A0303F8,
            216: 0x2A1803E3,
            220: 0x2A1403E2,
            236: 0x2A0003FC,
            240: 0x34000540,
            244: 0x528000A0,
            248: 0x72A00020,
            252: 0x6B00039F,
            256: 0x54000141,
            272: 0x5280001C,
            276: 0x94000000,
        },
        "_kgspCompleteRpcHistoryEntry": {
            0: 0xA9BD7BFD,
            4: 0x910003FD,
            20: 0xA90153F3,
            32: 0xB40002C0,
            40: 0x94000000,
        },
        "osGetTimestamp": {0: 0xA9BE7BFD, 4: 0x910003FD, 20: 0x94000000},
    }
    for name, entries in words.items():
        require(
            all(struct.unpack_from("<I", code[name], at)[0] == word for at, word in entries.items())
        )
    edges = [
        ("_kgspRpcRecvPoll", 276, "_kgspCompleteRpcHistoryEntry"),
        ("_kgspCompleteRpcHistoryEntry", 40, "osGetTimestamp"),
        ("osGetTimestamp", 20, "os_get_system_time"),
    ]
    for caller, relative, callee in edges:
        _, _, section, start, _ = selected[caller]
        matches = []
        for index, row in enumerate(sections):
            if row[1] != 4 or row[6] != table or row[7] != section:
                continue
            for at, info, addend in struct.iter_unpack("<QQq", blob(index)):
                if at != start + relative or info & 0xFFFFFFFF != 283:
                    continue
                target = symbols[info >> 32]
                matches.extend(
                    [target[0]]
                    if target[1] != 3
                    else [
                        n
                        for n, k, s, v, _ in symbols
                        if k == 2 and (s, v) == (target[2], target[3] + addend)
                    ]
                )
        require(matches == [callee])
    # B.NE at256 branches past the call to296. CBZ at240 goes to408, not success.
    require(256 + ((0x54000141 >> 5) & 0x7FFFF) * 4 == 296)
    require(240 + ((0x34000540 >> 5) & 0x7FFFF) * 4 == 408)
    return dict(
        public_module_sha256=MODULE_SHA256,
        functions=FUNCTIONS,
        call_edges=edges,
        poll_expected_function_saved_x20=True,
        poll_expected_sequence_preserved_x24=True,
        successful_expected_response_branch_status=0x10005,
        fixed_frames=dict(timestamp_bytes=32, helper_bytes=48, parent_LR=8, helper_saved_x20=24),
        fixed_kernel_read_bytes_per_selected_receipt=32,
        only_current_expected_response_not_prior_history_or_async_completion=True,
        live_source_queue_lifetime_GPU_fence_or_accounting_authority=False,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("public_module", type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.public_module), sort_keys=True))
