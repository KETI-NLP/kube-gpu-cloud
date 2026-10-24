"""Pinned PUBLIC C declarations for a read-only ARM64 compiler qualification.

No compiler execution, node IO, source/key/journal or physical authority here.
Only hash-verified public files can become the fixed, headerless stdin unit.
"""

import hashlib
import os
import re
import stat
from pathlib import Path

from gpu_platform_agent.runtime_rm_cleanup_probe import check

SDK = "src/common/sdk/nvidia/inc/"
RESOURCE = "src/nvidia/inc/libraries/resserv/rs_resource.h"
ALIASES = "src/nvidia/inc/libraries/resserv/resserv.h"
SERVER = "src/nvidia/src/libraries/resserv/src/rs_server.c"
PINS = (
    (RESOURCE, "62cef9a92ae227f887bddd7df6bbb6a176f69e66ced961ecece9b7a3c0f74eff"),
    (ALIASES, "995792d024397cc47bc5aa524e83b3db086540c4050f9e05155d8b8cdf17fd91"),
    (SERVER, "246b6011cc34230765eccbdda040ce5a305f4f429f57b759f74f830aaa41b2dd"),
    (SDK + "nvtypes.h", "57bf6ee0fc9f604e7d6f224a3b861521526bb0b115e99a33e5704d881daca708"),
    (SDK + "nvstatus.h", "e8267172a1f7a56420d612c6734b3554b9ff6a3d33fdda21b1371ff4ce4b8675"),
    (SDK + "cpuopsys.h", "92114293c250b87a0c78d1bbfe52c3c132eba1c03ceef110a0e8b0ba6a80aca1"),
    (SDK + "rs_access.h", "ee3174aa565a08594f66c325b06d24bd8e798d933bf74ff12c803cf3614bb117"),
    (SDK + "nvmisc.h", "6e02e315b3c5e715fc615c30db031a98303b09bd1f07b693095ee6bad82d199f"),
    (SDK + "nvstatuscodes.h", "143fa91191a368e4fad0eae2a5ec533bcdbd41895184c46c7e2865ebfe6107a8"),
)
ALLOC_FIELDS = (("hClient", 0), ("hParent", 4), ("hResource", 8), ("externalClassId", 12))
FREE_FIELDS = (
    ("hClient", 0),
    ("hResource", 4),
    ("bInvalidateOnly", 8),
    ("bHiPriOnly", 16),
    ("bDisableOnly", 17),
    ("freeFlags", 32),
    ("freeState", 36),
    ("status", 48),
)
ALLOC_HEADER_BYTES, FREE_HEADER_BYTES = 16, 20
FREE_FLAGS_OFFSET, FREE_STATUS_OFFSET = dict(FREE_FIELDS)["freeFlags"], dict(FREE_FIELDS)["status"]
ASSERTIONS = 16
COMPILER_ARGS = ("-std=c11", "-Werror", "-nostdinc", "-fsyntax-only", "-x", "c", "-")
FUNCTIONS = ("serverAllocClient", "serverFreeResourceTree")
PERF_CONFIG = "/boot/config-7.0.0-1019-nvidia"
PERF_CONFIG_SHA256 = "2f1e5c968baa001a34c47bf95dcf2b0b83e0cc93228c809637ef8035c5f50e23"


def _perf_notrace_policy(text):
    """Perf events have an additional notrace policy beyond core kprobes.

    Parse only hash-pinned config in production. Missing/ambiguous policy is
    NOT permission. No caller flag, address/offset or kernel setting fallback.
    """
    values = {}
    for key in ("CONFIG_DYNAMIC_FTRACE", "CONFIG_KPROBE_EVENTS_ON_NOTRACE"):
        rows = [
            row
            for row in text.splitlines()
            if row.startswith(key + "=") or row == "# " + key + " is not set"
        ]
        check(len(rows) == 1 and rows[0] in {key + "=y", key + "=n", "# " + key + " is not set"})
        values[key] = rows[0] == key + "=y"
    return values["CONFIG_DYNAMIC_FTRACE"] and not values["CONFIG_KPROBE_EVENTS_ON_NOTRACE"]


def _perf_sites():
    protected = _perf_notrace_policy(_verified(PERF_CONFIG, PERF_CONFIG_SHA256))
    if protected:
        found: dict[str, list[list[str]]] = {name: [] for name in FUNCTIONS}
        with Path("/sys/kernel/tracing/available_filter_functions").open() as stream:
            for i, line in enumerate(stream):
                check(i < 2_000_000 and len(line) < 4096)
                fields = line.split()
                if fields and fields[0] in found:
                    found[fields[0]].append(fields[1:])
        if not all(rows == [["[nvidia]"]] for rows in found.values()):
            raise ValueError("RMClientPerfNotraceProtected")
    return protected


def kprobe_sites(current):
    """Private address/blacklist preflight, NOT successful probe registration.

    Core kprobes and perf-event policy are separate. Respect BOTH, including
    ftrace membership when the pinned kernel protects notrace functions.
    Exact compiled/loaded build pin is the caller's additional prerequisite.
    Never return addresses or let caller choose another function/offset.
    """
    check(current() is None)
    protected = _perf_sites()
    found: dict[str, list[int]] = {name: [] for name in FUNCTIONS}
    with Path("/proc/kallsyms").open() as stream:
        for i, line in enumerate(stream):
            check(i < 2_000_000 and len(line) < 4096)
            fields = line.split()
            if len(fields) >= 3 and fields[2] in found:
                check(len(fields) == 4 and fields[1] in {"t", "T"} and fields[3] == "[nvidia]")
                check(re.fullmatch(r"[0-9a-f]{16}", fields[0]) is not None)
                address = int(fields[0], 16)
                check(2**32 <= address < 2**64 and address % 4 == 0)
                found[fields[2]].append(address)
    check(all(len(rows) == 1 for rows in found.values()))
    count = 0
    with Path("/sys/kernel/debug/kprobes/blacklist").open() as stream:
        for i, line in enumerate(stream):
            check(i < 2_000_000 and len(line) < 4096)
            match = re.match(r"^(?:0x)?([0-9a-fA-F]+)-(?:0x)?([0-9a-fA-F]+)\s", line)
            check(match is not None)
            assert match is not None
            start, end = (int(v, 16) for v in match.groups())
            check(0 <= start < end <= 2**64)
            check(not any(start <= address < end for rows in found.values() for address in rows))
            count += 1
    check(count > 0 and current() is None)
    return dict(
        functions=FUNCTIONS,
        blacklist_rows=count,
        perf_notrace_protected=protected,
        registration_proven=False,
    )


def _verified(path, digest):
    """Read once, bounded, no final symlink/special file or hash/read race."""
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        before = os.fstat(fd)
        check(stat.S_ISREG(before.st_mode) and 0 < before.st_size <= 2 * 1024 * 1024)
        data = bytearray()
        while len(data) < before.st_size:
            part = os.read(fd, min(65536, before.st_size - len(data)))
            check(part)
            data.extend(part)
        check(not os.read(fd, 1))
        after = os.fstat(fd)
        check(
            (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns)
            == (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns)
        )
        check(hashlib.sha256(data).hexdigest() == digest)
        return data.decode("utf-8")
    finally:
        os.close(fd)


def _one(pattern, text):
    found = re.findall(pattern, text, re.M | re.S)
    check(len(found) == 1)
    return found[0]


def _translation(public):
    """Private pure extractor, called only after ALL nine file pins match."""
    resource, types = public[RESOURCE], public[SDK + "nvtypes.h"]
    license = _one(r"\A(/\*.*?\*/)", resource)
    guard = """
#if !defined(__aarch64__) || !defined(__AARCH64EL__) || !defined(__LP64__) || !defined(__INT32_TYPE__)
#error RM_CLIENT_PARAMETERS_REQUIRE_NATIVE_AARCH64_LP64_LE
#endif
"""
    selected = [license, guard]
    for base, name in (
        ("unsigned char", "NvU8"),
        ("unsigned __INT32_TYPE__", "NvU32"),
        ("NvU32", "NvHandle"),
        ("NvU8", "NvBool"),
    ):
        selected.append(_one(r"^typedef\s+" + re.escape(base) + r"\s+" + name + r";", types))
    selected.append(_one(r"^typedef NvU32 NV_STATUS;", public[SDK + "nvstatus.h"]))
    access = public[SDK + "rs_access.h"]
    selected.extend(
        (
            _one(r"^typedef NvU32 RsAccessLimb;", access),
            _one(r"^#define SDK_RS_ACCESS_MAX_LIMBS 1$", access),
            _one(r"typedef struct RS_ACCESS_MASK \{.*?\} RS_ACCESS_MASK;", access),
        )
    )
    for name in ("RS_LOCK_INFO", "RsClient", "RsResourceRef", "API_SECURITY_INFO", "RsServer"):
        selected.append(f"typedef struct {name} {name};")  # opaque pointers ONLY
    for name in ("RS_RES_ALLOC_PARAMS_INTERNAL", "RS_RES_FREE_PARAMS_INTERNAL"):
        selected.append(_one(r"^struct " + name + r"\n\{.*?\n\};", resource))
        selected.append(f"typedef struct {name} {name};")
    selected.append(
        _one(r"^typedef struct RS_RES_FREE_PARAMS_INTERNAL RS_RES_FREE_PARAMS;$", public[ALIASES])
    )
    for name, typ in (
        ("serverAllocClient", "RS_RES_ALLOC_PARAMS_INTERNAL"),
        ("serverFreeResourceTree", "RS_RES_FREE_PARAMS"),
    ):
        signature = _one(r"NV_STATUS\s+" + name + r"\s*\([^)]*\)\s*\{", public[SERVER])
        selected.append(signature.rsplit("{", 1)[0] + ";")
        selected.append(
            f'_Static_assert(_Generic(&{name}, NV_STATUS (*)(RsServer *, {typ} *): 1, default: 0), "prototype");'
        )
    for typ, fields in (
        ("RS_RES_ALLOC_PARAMS_INTERNAL", ALLOC_FIELDS),
        ("RS_RES_FREE_PARAMS_INTERNAL", FREE_FIELDS),
    ):
        for name, offset in fields:
            selected.append(
                f'_Static_assert(__builtin_offsetof({typ}, {name}) == {offset}, "offset");'
            )
    selected.extend(
        (
            '_Static_assert(sizeof(RS_RES_FREE_PARAMS_INTERNAL) == 64, "free-size");',
            '_Static_assert(sizeof(NvBool) == 1 && sizeof(NvHandle) == 4 && sizeof(NV_STATUS) == 4 && sizeof(void *) == 8 && __CHAR_BIT__ == 8, "widths");',
        )
    )
    source = "\n".join(selected) + "\n"
    check(source.count("_Static_assert(") == ASSERTIONS and len(source.encode()) < 32768)
    check("#include" not in source)
    return source


def translation(public_tree):
    """Build fixed compiler input. No fallback or caller-selected offsets/code."""
    root = Path(public_tree)
    check(root.is_absolute())
    public = {name: _verified(root / name, digest) for name, digest in PINS}
    return _translation(public)
