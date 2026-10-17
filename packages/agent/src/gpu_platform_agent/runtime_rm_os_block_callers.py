"""Bounded own allocation call provenance; names only, NEVER return authority.

The fixed kernel BPF helper captures at most8 frames on the SAME selected
os_alloc_mem entry, attached to that exact successful output. Addresses stay
in owned transient maps/private observer memory; only reviewed-module symbol
names or unresolved markers leave this module. No stack/object memory walker,
notrace hook, user stack, host file, pin or release/accounting path is added.
"""

import bisect
import re
import struct
from pathlib import Path

from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_rm_os_block_sizes import RMOSBlockSizeTrace
from gpu_platform_agent.runtime_rm_root_lifecycle_probe import _loaded_profile
from gpu_platform_agent.runtime_target_driver_trace import instructions


def _text_base(current):
    _loaded_profile(current)
    value = Path("/sys/module/nvidia/sections/.text").read_text().strip()
    check(len(value) <= 18)
    address = int(value, 16)
    check(0 < address < 2**64)
    _loaded_profile(current)
    return address  # Private module anchor; never output or persisted.


def _symbols(current):
    _loaded_profile(current)
    values: dict[int, list[tuple[str, str]]] = {}
    with Path("/proc/kallsyms").open() as stream:
        for i, line in enumerate(stream):
            check(i < 2_000_000 and len(line) <= 4096)
            fields = line.split()
            if len(fields) != 4 or fields[3] != "[nvidia]":
                continue
            address = int(fields[0], 16)
            check(0 < address < 2**64 and len(values) < 200_000)
            name = fields[2]
            safe_name = (
                name
                if (
                    len(name) <= 256
                    and (
                        re.fullmatch(r"[A-Za-z_][A-Za-z_0-9.$]*", name)
                        or re.fullmatch(r"\$[dx](\.[0-9]+)?", name)
                    )
                )
                else ""
            )
            # ARM/GNU local data markers still bound intervals. Unknown names
            # (including assembler control suffixes) NEVER become function names.
            values.setdefault(address, []).append((fields[1], safe_name))
    check(values)
    _loaded_profile(current)
    return tuple((key, tuple(sorted(set(rows)))) for key, rows in sorted(values.items()))


def _names(frames, symbols):
    starts = [row[0] for row in symbols]
    names = []
    for i, frame in enumerate(frames):
        # Return PCs refer to the preceding call instruction, not the next symbol.
        point = frame - (i != 0)
        index = bisect.bisect_right(starts, point) - 1
        if index < 0 or index + 1 >= len(starts) or point >= starts[index + 1]:
            names.append("outside-reviewed-module")
            continue
        aliases = [
            name
            for kind, name in symbols[index][1]
            if kind in {"t", "T"} and re.fullmatch(r"[A-Za-z_][A-Za-z_0-9.$]*", name)
        ]
        names.append("nvidia:" + "|".join(aliases) if aliases else "unresolved-module-symbol")
    return tuple(names)


class RMOSBlockCallerTrace(RMOSBlockSizeTrace):
    THREAD_VALUE_BYTES = 96
    OBJECT_VALUE_BYTES = 88

    def __init__(self, current, group_id, level):
        super().__init__(current, group_id, level)
        self.text_base = _text_base(current)
        self.symbols = _symbols(current)  # Same loaded module; never printed/serialized.
        check(_text_base(current) == self.text_base)

    def _fresh(self):
        super()._fresh()
        check(_text_base(self.current) == self.text_base)

    def instructions(self, kind):
        return instructions(
            self.map_fd,
            self.threads_fd,
            self.objects_fd,
            self.group_id,
            self.level,
            kind,
            rm=True,
            all_rm_blocks=True,
            rm_block_sizes=True,
            rm_block_callers=True,
        )

    def _decode(self, raw):
        phase, size, length, *frames = struct.unpack("=QQQ8Q", raw)
        check(0 < length <= 64 and length % 8 == 0)
        count = length // 8
        check(all(frames[:count]) and not any(frames[count:]))
        return phase, size, _names(frames[:count], self.symbols)

    def _extra_fields(self, extra):
        return dict(call_chain=list(extra), call_chain_complete=False)

    def sample(self):
        _loaded_profile(self.current)
        result = super().sample()
        _loaded_profile(self.current)
        result["profile"] = "runtime-target-rm-os-block-callers/v1"
        result["call_chain_is_resource_identity_or_return_authority"] = False
        return result
