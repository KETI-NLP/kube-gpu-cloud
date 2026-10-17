"""Shared live/readonly-pin decoder. Private identities never serialize.

The factory, not callers or wire data, must supply the ORIGINAL guarded map
ports. Stable positive metadata is not firmware/exporter/physical authority.
"""

import ctypes as c

from gpu_platform_evidence.runtime_target_driver import COUNTS, counts

from gpu_platform_agent.runtime_rm_cleanup_probe import check

MODES = {"rm_system_pages", "rm_dma", "rm_dmabuf_import", "rm_exported_private"}


def verify(sample, read, next_key, pin, mode, *, imported_dma=False):
    check(type(mode) is str and mode in MODES | {"rm_imported_sgt"})
    check(type(imported_dma) is bool and (not imported_dma or mode == "rm_dma"))
    check(type(pin) is tuple and len(pin) == 3 and len(set(pin)) == 3)
    check(all(type(fd) is int and 0 <= fd < 2**31 for fd in pin))
    counter, objects, history = pin

    def words(fd, key, size):
        result = read(fd, key, size)
        check(type(result) is tuple and len(result) == size // 8)
        check(all(type(v) is int and 0 <= v < 2**64 for v in result))
        return result

    before = sample()
    check(type(before) is dict)
    counts({key: before[key] for key in COUNTS.split()})
    check(before["created_entries"] == before["created_returns"])
    count = words(counter, c.c_uint32(0), 8)[0]
    check(type(before["captured_blocks"]) is int)
    check(count == before["captured_blocks"] == before["created_returns"] and count <= 1024)
    rows: dict[int, tuple[int, ...]]
    latest: dict[int, int]
    rows, latest = {}, {}
    for token in range(1, count + 1):
        row = words(history, c.c_uint32(token), 72)
        pointer, initial, flags, device, quantity, backing, stamp, kind, creator = row
        check(pointer > 0 and initial == token * 16 + 1 and flags in {3, 11, 27})
        check(pointer not in latest or rows[latest[pointer]][2] == 27)
        if mode in {"rm_dma", "rm_imported_sgt"}:
            kinds = ({0, 1, 2, 3} if imported_dma else {0, 1, 2}) if mode == "rm_dma" else {0, 3}
            check(device > 0 and quantity > 0 and creator == 0 and kind in kinds)
            check(stamp == 0 if kind == 0 else backing > 0 and stamp % 16 == 1)
        elif mode == "rm_dmabuf_import":
            check(device > 0 and quantity < 2**31 and creator > 0)
            check(backing == stamp == kind == 0)
        else:
            check(device == quantity == backing == stamp == kind == creator == 0)
        rows[token], latest[pointer] = row, token
    master: dict[int, int]
    master, previous = {}, None
    while True:
        key = next_key(previous)
        if key is None:
            break
        check(type(key) is int and 0 < key < 2**64 and key not in master and len(master) < 1024)
        master[key] = words(objects, c.c_uint64(key), 8)[0]
        previous = key
    check(set(master) == set(latest))
    for pointer, token in latest.items():
        row = rows[token]
        check(master[pointer] == row[1] + {3: 0, 11: 1, 27: 2}[row[2]])
    check(sum(row[2] in {11, 27} for row in rows.values()) == before["destroy_entries"])
    check(sum(row[2] == 27 for row in rows.values()) == before["destroy_returns"])
    check(count == words(counter, c.c_uint32(0), 8)[0])
    check(before == sample())
    return before, rows, latest  # private implementation data, not a wire report
