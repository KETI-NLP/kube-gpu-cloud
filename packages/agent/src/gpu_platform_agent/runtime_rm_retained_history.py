"""One owned/read-only retained history consumer; not physical authority."""

import ctypes as c

from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_target_driver_trace import LIMIT


def snapshot(os_row, history):
    from gpu_platform_evidence import runtime_rm_generation as contract

    keys = contract.COUNTS.split()
    value = {k: history[k] for k in contract.NUMBERS.split()}
    value.update(
        profile=contract.PROFILE,
        OS={k: os_row[k] for k in keys},
        RW={k: history["RW_original_counters"][k] for k in keys},
        metadata_history_verified=True,
        whole_GPU_or_fence_or_accounting_or_execution_authority=False,
    )
    contract.validate(value)
    return value


def verify(os_sample, rw_sample, read, next_key, link):
    before, rw = os_sample(), rw_sample()
    check(before["errors"] == rw["errors"] == 0)
    check(before["created_entries"] == before["created_returns"])
    check(rw["created_entries"] == rw["created_returns"])
    counter, master, history_fd, _ = link
    count = read(counter, c.c_uint32(0), 8)[0]
    check(count <= LIMIT and count == before["captured_blocks"])
    latest: dict[int, tuple[int, int]]
    latest, stages, typed = {}, [], []
    for token in range(1, count + 1):
        pointer, initial, flags = read(history_fd, c.c_uint32(token), 24)
        check(pointer != 0 and initial >> 4 == token and initial & 15 in {1, 9})
        check(flags in ({3, 11, 27} if initial & 8 == 0 else {7, 15, 31}))
        if pointer in latest:
            check(latest[pointer][1] in {27, 31})  # no older generation left active
        latest[pointer] = initial, flags
        stages.append(flags)
        if initial & 8:
            typed.append(flags)
    check(sum(bool(f & 8) for f in stages) == before["destroy_entries"])
    check(sum(bool(f & 16) for f in stages) == before["destroy_returns"])
    check(len(typed) == rw["captured_blocks"] == rw["created_returns"])
    check(sum(bool(f & 8) for f in typed) == rw["destroy_entries"])
    check(sum(bool(f & 16) for f in typed) == rw["destroy_returns"])
    found: set[int]
    found, previous = set(), None
    while True:
        pointer = next_key(previous)
        if pointer is None:
            break
        check(pointer in latest and pointer not in found and len(found) < LIMIT)
        initial, flags = latest[pointer]
        phase = 3 if flags & 16 else 2 if flags & 8 else 1
        check(read(master, c.c_uint64(pointer), 8)[0] == initial + phase - 1)
        found.add(pointer)
        previous = pointer
    check(found == set(latest))
    check(count == read(counter, c.c_uint32(0), 8)[0])
    check(before == os_sample() and rw == rw_sample())
    return dict(
        profile="runtime-rm-positive-free-generation-history/v1",
        generations=count,
        retained_address_rows=len(latest),
        retained_prior_generations=count - len(latest),
        positive_ordinary_free_returns=sum(f == 27 for f in stages),
        positive_RW_free_returns=sum(f == 31 for f in stages),
        pending_generations=sum(not f & 16 for f in stages),
        RW_original_counters=rw,
        metadata_history_verified=True,
        whole_GPU_or_fence_or_accounting_or_execution_authority=False,
    )
