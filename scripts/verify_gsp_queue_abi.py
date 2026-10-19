"""Explicit pinned PUBLIC ARM module DATA; no module/library execution."""

import argparse
import hashlib
import json
import struct
from pathlib import Path

from scripts.verify_gsp_free_decoder_abi import verify_public_calls
from scripts.verify_gsp_reply_recognition_abi import verify as verify_recognition


def verify(path):
    baseline = verify_recognition(path)  # Whole exact module SHA/type/branch oracle.
    calls = verify_public_calls(path)  # Complete port tail body and all named relocations.
    raw = Path(path).read_bytes()
    offset = struct.unpack_from("<Q", raw, 40)[0]
    count = struct.unpack_from("<H", raw, 60)[0]
    sections = [struct.unpack_from("<IIQQQQIIQQ", raw, offset + i * 64) for i in range(count)]

    def data(i):
        return raw[sections[i][4] : sections[i][4] + sections[i][5]]

    table = next(i for i, section in enumerate(sections) if section[1] == 2)
    strings = data(sections[table][6])
    symbols = [
        (strings[n : strings.index(b"\0", n)].decode(), info & 15, section, at, size)
        for n, info, _, section, at, size in struct.iter_unpack("<IBBHQQ", data(table))
    ]
    proof = {}
    for name, size, sha, register in (
        (
            "GspMsgQueueSendCommand",
            904,
            "379a21d59ff730ecda49bab5289ef99b88d68392b203bc4a034aa9e7ea55e2e5",
            20,
        ),
        (
            "GspMsgQueueReceiveStatus",
            1000,
            "8ea3d0fa7190f9d0ddd9afa76faab7a3a44fd413b4e690230cb72b0e3634f9b8",
            21,
        ),
    ):
        selected = [s for s in symbols if s[0] == name and s[1] == 2]
        if len(selected) != 1:
            raise ValueError("public-queue-ABI")
        _, _, section, at, actual_size = selected[0]
        code = data(section)[at : at + actual_size]
        if actual_size != size or hashlib.sha256(code).hexdigest() != sha:
            raise ValueError("public-queue-ABI")
        if struct.unpack_from("<I", code, 12)[0] != 0xAA0003E0 + register:
            raise ValueError("public-queue-register")
        proof[name] = dict(bytes=size, sha256=sha, original_MQI_callee_saved_register=register)
    return dict(
        public_module_sha256=baseline["public_module_sha256"],
        functions=proof,
        same_pinned_AAPCS64_port_tail_and_copy_call_sites=calls,
        TX_copy_return=296,
        RX_copy_return=120,
        new_private_kernel_payload_reads=0,
        opaque_observation_ID_not_queue_lifetime_or_pointer_reuse_proof=True,
        live_source_GPU_physical_fence_or_accounting_authority=False,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("public_module", type=Path)
    print(json.dumps(verify(parser.parse_args().public_module), sort_keys=True))
