"""Offline pinned-public-header C oracle; never load a module or read host memory.

Explicit source root is required. Hashes pin the original MIT vendor headers;
selected declarations/checksum are compiled unchanged, with their MIT notice.
Only the unused generic flexible-array element is an explicit alignment stub.
This local native-layout oracle does NOT qualify a loaded ARM64 driver or hook.
"""

import argparse
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

from gpu_platform_agent import gsp_free_diagnostic as decoder

PINNED = {
    "src/nvidia/generated/g_rpc-message-header.h": "33c7938331caf100923fcec0d8791f1f9366bdd35f3eee2971bf0c755031f6aa",
    "src/nvidia/generated/g_sdk-structures.h": "3bdf2f3ce7d4c28b6dd32317d44a67daefb70c38be7c14f6449ffe5f8be9a970",
    "src/nvidia/generated/g_rpc-structures.h": "9e48ed60fe0a74782b4fa725298832d5f18b54be65b025085f39aaa885402fd7",
    "src/nvidia/inc/kernel/gpu/gsp/message_queue_priv.h": "cbb3aa6001524c75ba3f570dc0e92523f042a293aa6e3779ac00162c100a2980",
    "src/nvidia/inc/kernel/vgpu/rpc_headers.h": "710ffefbf5e2dedcaef61386ac634ef14dfa36881e7fd67da8364a6c39e794f4",
    "src/nvidia/inc/kernel/vgpu/rpc_global_enums.h": "624ccee20f6a6bfbc5d88e571834f3255f327fec34f2a77753899a7b38b938a9",
    "src/nvidia/src/kernel/rmapi/rpc_common.c": "af711be5a3cfa2608d537426290f26429152d63b897f15711a8b32dc52053e5b",
    "src/common/sdk/nvidia/inc/nvtypes.h": "57bf6ee0fc9f604e7d6f224a3b861521526bb0b115e99a33e5704d881daca708",
    "src/common/sdk/nvidia/inc/cpuopsys.h": "92114293c250b87a0c78d1bbfe52c3c132eba1c03ceef110a0e8b0ba6a80aca1",
}


def declaration(body, kind, name):
    matches = re.findall(
        r"typedef " + kind + " " + name + r"\s*\{.*?\} " + name + ";", body, flags=re.S
    )
    if len(matches) != 1:
        raise ValueError("public declaration mismatch")
    return matches[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True, help="New private directory")
    args = parser.parse_args()
    source = args.source_root.resolve(strict=True)
    bodies = {}
    for name, digest in PINNED.items():
        raw = (source / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError("pinned public source mismatch")
        bodies[Path(name).name] = raw.decode()
    args.output.mkdir(mode=0o700)  # Never overwrite an old oracle/evidence run.
    inputs = args.output / "public-inputs"
    inputs.mkdir(mode=0o700)
    for name, body in bodies.items():
        (inputs / name).write_text(body)
    rpc_header = bodies["g_rpc-message-header.h"]
    queue = bodies["message_queue_priv.h"]
    notice = rpc_header[: rpc_header.index("/*\n * WARNING")]
    declarations = [
        declaration(rpc_header, "union", "rpc_message_rpc_union_field_v03_00"),
        "typedef rpc_message_rpc_union_field_v03_00 rpc_message_rpc_union_field_v;",
        declaration(rpc_header, "struct", "rpc_message_header_v03_00"),
        "typedef rpc_message_header_v03_00 rpc_message_header_v;",
        declaration(bodies["g_sdk-structures.h"], "struct", "NVOS00_PARAMETERS_v03_00"),
        declaration(bodies["g_rpc-structures.h"], "struct", "rpc_free_v03_00"),
        declaration(queue, "struct", "GSP_MSG_QUEUE_ELEMENT"),
    ]
    start = queue.index("static NV_INLINE NvU32 _checkSum32(")
    checksum = queue[start : queue.index("\n}", start) + 2]
    defines = []
    for name in (
        "NV_VGPU_MSG_SIGNATURE_VALID",
        "NV_VGPU_MSG_RESULT_RPC_PENDING",
        "NV_VGPU_MSG_HEADER_VERSION_MAJOR_TOT",
        "NV_VGPU_MSG_HEADER_VERSION_MINOR_TOT",
    ):
        matches = re.findall(
            r"^#define " + name + r"\s+0x[0-9A-Fa-f]+.*$", bodies["rpc_headers.h"], re.M
        )
        if len(matches) != 1:
            raise ValueError("public constant mismatch")
        defines += matches
    # Actual NvHandle/NvV32/NvU32, alignment macros and function numbers are
    # included, not manually replicated model status/type definitions.
    c = (
        notice
        + r"""
#define NVTYPES_USE_STDINT 1
#include "nvtypes.h"
#include "rpc_global_enums.h"
#include <assert.h>
#include <stddef.h>
#include <stdio.h>
#define NV_ASSERT_CHECKED(c) assert(c)
typedef union { NvU64 unused_alignment_only; } rpc_generic_union;
"""
    )
    c += (
        "\n".join(defines + declarations)
        + "\n"
        + checksum
        + r"""
_Static_assert(sizeof(NvHandle) == 4 && sizeof(NvV32) == 4, "SDK scalar");
_Static_assert(offsetof(GSP_MSG_QUEUE_ELEMENT, rpc) == 48, "queue prefix");
_Static_assert(sizeof(GSP_MSG_QUEUE_ELEMENT) == 80, "queue header");
_Static_assert(sizeof(rpc_message_header_v03_00) == 32, "RPC header");
_Static_assert(offsetof(rpc_message_header_v03_00, rpc_message_data) == 32, "payload");
_Static_assert(sizeof(rpc_free_v03_00) == 16, "Free payload");
_Static_assert(offsetof(NVOS00_PARAMETERS_v03_00, status) == 12, "parameter status");
_Static_assert(NV_VGPU_MSG_FUNCTION_FREE == 10, "Free function");
_Static_assert(NV_VGPU_MSG_SIGNATURE_VALID == 0x43505256, "signature");
_Static_assert(NV_VGPU_MSG_RESULT_RPC_PENDING == 0xffffffffU, "pending");
_Static_assert(NV_VGPU_MSG_HEADER_VERSION_MAJOR_TOT == 3 &&
               NV_VGPU_MSG_HEADER_VERSION_MINOR_TOT == 0, "header version");
int main(void) {
    _Alignas(8) unsigned char raw[96] = {0};
    GSP_MSG_QUEUE_ELEMENT *q = (void *)raw;
    rpc_free_v03_00 *f = (void *)(raw + 80);
    q->seqNum = 7; q->elemCount = 1;
    q->rpc.header_version = NV_VGPU_MSG_HEADER_VERSION_MAJOR_TOT << 24;
    q->rpc.signature = NV_VGPU_MSG_SIGNATURE_VALID;
    q->rpc.length = sizeof(q->rpc) + sizeof(*f);
    q->rpc.function = NV_VGPU_MSG_FUNCTION_FREE;
    q->rpc.rpc_result = q->rpc.rpc_result_private = NV_VGPU_MSG_RESULT_RPC_PENDING;
    q->rpc.sequence = 99;
    f->params.hRoot = 0x11223344; f->params.hObjectOld = 0x55667788;
    q->checkSum = _checkSum32(raw, sizeof(raw));
    assert(_checkSum32(raw, sizeof(raw)) == 0);
    if (fwrite(raw, 1, sizeof(raw), stdout) != sizeof(raw)) return 2;
    q->seqNum = 11; q->rpc.rpc_result = 0; q->checkSum = 0;
    q->checkSum = _checkSum32(raw, sizeof(raw));
    assert(_checkSum32(raw, sizeof(raw)) == 0);
    return fwrite(raw, 1, sizeof(raw), stdout) == sizeof(raw) ? 0 : 2;
}
"""
    )
    c_path = args.output / "public-abi.c"
    c_path.write_text(c)
    command = [
        "/usr/bin/cc",
        "-std=c11",
        "-Wall",
        "-Wextra",
        "-Werror",
        "-UNDEBUG",
        "-fsanitize=address,undefined",
        "-fno-omit-frame-pointer",
        "-I",
        str(inputs),
        str(c_path),
        "-o",
        str(args.output / "public-abi"),
    ]
    compiled = subprocess.run(command, capture_output=True, check=False)
    (args.output / "compile.stdout").write_bytes(compiled.stdout)
    (args.output / "compile.stderr").write_bytes(compiled.stderr)
    (args.output / "compile.json").write_text(
        json.dumps(dict(command=command, exit_code=compiled.returncode))
    )
    if compiled.returncode != 0:
        raise ValueError("public ABI compile failed; private stderr retained")
    env = {
        **os.environ,
        "ASAN_OPTIONS": "detect_leaks=1:halt_on_error=1",
        "UBSAN_OPTIONS": "halt_on_error=1",
    }
    run = subprocess.run(
        [str(args.output / "public-abi")], capture_output=True, env=env, check=False
    )
    (args.output / "oracle.bin").write_bytes(run.stdout)
    (args.output / "run.stderr").write_bytes(run.stderr)
    (args.output / "execution.json").write_text(json.dumps(dict(exit_code=run.returncode)))
    if run.returncode != 0 or run.stderr or len(run.stdout) != 192:
        raise ValueError("public ABI execution failed; raw retained")
    # These are synthetic fixed test handles, NOT host payload or credentials.
    ids = [f"00000000-0000-0000-0000-{n:012d}" for n in range(1, 8)]
    b = decoder.Binding(
        cluster_uid=ids[0],
        node_uid=ids[1],
        boot_id=ids[2],
        source_uid=ids[3],
        execution_uid=ids[4],
        capture_epoch=ids[5],
        queue_epoch=ids[6],
        source_revision=1,
        process_birth=100,
        client_generation=1,
        object_generation=1,
        client=0x11223344,
        parent=0,
        object=0x55667788,
    )
    session = decoder.FreeCopySession(b, tx_queue=7, rx_queue=11, rpc_sequence=99)
    for index, direction in enumerate(("tx", "rx")):
        copied = decoder.Copy(
            b,
            index,
            direction,
            decoder.CALLSITES[direction],
            run.stdout[index * 96 : (index + 1) * 96],
        )
        session.observe(copied, expected_revision=index, current=lambda: b)
    if session.state.phase != "matched-copies" or session.state.physical_authority:
        raise ValueError("Python/native oracle mismatch")
    result = dict(
        pinned_source_sha256=PINNED,
        unchanged_declarations=5,
        unchanged_checksum_helper=True,
        native_layout_static_assertions=11,
        synthetic_C_frames=2,
        python_pair_matched=True,
        compile_exit=compiled.returncode,
        run_exit=run.returncode,
        compiler_command=command,
        oracle_sha256=hashlib.sha256(run.stdout).hexdigest(),
        actual_GPU=False,
        loaded_ARM64_ABI_qualified=False,
        physical_authority=False,
    )
    (args.output / "result.json").write_text(json.dumps(result, indent=2) + "\n")
    print(
        json.dumps(
            {
                k: v
                for k, v in result.items()
                if k not in ("pinned_source_sha256", "compiler_command")
            }
        )
    )


if __name__ == "__main__":
    main()
