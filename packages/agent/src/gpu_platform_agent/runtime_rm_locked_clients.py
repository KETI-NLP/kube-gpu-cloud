"""Explicit own-thread RM unfiltered shadow-list experiment, NOT authority.

Uses the original GET_PIDS traversal, never an autonomous kernel list walk.
Fixed public hooks, private ephemeral maps and original owned-FD cleanup only.
This measures traversal cardinality, NOT client privilege, GPU association,
backing, Unix lifetime or reentry fencing. It cannot arm release sources.
"""

import ctypes as c
import struct
from dataclasses import asdict, dataclass, field

from gpu_platform_agent import rm_locked_client_program as program
from gpu_platform_agent import runtime_rm_client_probe as user_probe
from gpu_platform_agent.runtime_rm_cleanup_probe import _context, check
from gpu_platform_agent.runtime_uvm_lifecycle_probe import _UVMTrace

PROFILE = "rm-original-locked-shadow-client-count/v1"


@dataclass(frozen=True)
class Sweep:
    ordinal: int
    query_class: int
    client_count: int
    status: int


@dataclass(frozen=True)
class Traversal:
    sweeps: tuple[Sweep, ...]
    # Even a NULL first result does NOT imply a physically idle GPU.
    complete_GPU_inventory: bool = field(default=False, init=False)
    original_source_authenticated: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


def decode(state, rows):
    """Pointer-free retained projection; replay never becomes a live witness."""
    check(
        type(state) is dict
        and set(state)
        == {
            "active",
            "entered",
            "completed",
            "first_seen",
            "next_pending",
            "previous_cell_present",
            "errors",
            "client_count",
        }
    )
    for k in set(state) - {"previous_cell_present"}:
        check(type(state[k]) is int and 0 <= state[k] < 2**64)
    check(type(state["previous_cell_present"]) is bool)
    check(state["active"] == state["next_pending"] == state["errors"] == 0)
    check(not state["previous_cell_present"] and state["first_seen"] == 1)
    check(0 < state["entered"] == state["completed"] <= program.MAX_SWEEPS)
    check(type(rows) is bytes and len(rows) == program.MAX_SWEEPS * program.ROW_BYTES)
    result = []
    for i in range(state["completed"]):
        ordinal, klass, count, status, returned = struct.unpack_from("<3Q2I", rows, i * 32)
        check(ordinal == i + 1 and klass == 0x2080 and returned == 1)
        check(count <= program.MAX_CLIENTS and status == 0)
        result.append(Sweep(ordinal, klass, count, status))
    check(not any(rows[state["completed"] * 32 :]))
    check(result[-1].client_count == state["client_count"])
    return Traversal(tuple(result))


class _LockedClientTrace(_UVMTrace):
    KERNEL_MODULE = "nvidia"

    def __init__(self, current):
        self.rows_fd = None
        self.sampled = False
        super().__init__(current, thread_bound=True)

    def kinds(self):
        return program.KINDS

    def function(self, kind):
        check(kind in self.kinds())
        return program.SYMBOLS[kind.rsplit("-", 1)[0]]

    def create_threads_map(self):
        return self._keep(
            self._bpf(
                0, struct.pack("=5I", 1, 16, 8, 2 * program.MAX_SWEEPS * program.MAX_CLIENTS, 0)
            )
        )

    def extra_maps(self):
        self.rows_fd = self._keep(
            self._bpf(0, struct.pack("=5I", 2, 4, program.ROW_BYTES, program.MAX_SWEEPS, 0))
        )

    def instructions(self, kind):
        check(self.rows_fd is not None)
        return program.instructions(self.map_fd, self.threads_fd, self.rows_fd, self.owner, kind)

    def _read(self, fd, index, size):
        self._fresh()
        key, data = c.c_uint32(index), c.create_string_buffer(size)
        self._bpf(1, struct.pack("=IIQQQ", fd, 0, c.addressof(key), c.addressof(data), 0))
        self._fresh()
        return data.raw

    def state(self):
        raw = struct.unpack("<8Q", self._read(self.map_fd, 0, 64))
        return dict(
            zip(
                (
                    "active",
                    "entered",
                    "completed",
                    "first_seen",
                    "next_pending",
                    "previous_cell_present",
                    "errors",
                    "client_count",
                ),
                (*raw[:5], bool(raw[5]), *raw[6:]),
                strict=True,
            )
        )

    def initial_state(self):
        return dict(
            active=0,
            entered=0,
            completed=0,
            first_seen=0,
            next_pending=0,
            previous_cell_present=False,
            errors=0,
            client_count=0,
        )

    def sample(self):
        self._owned()
        check(not self.sampled)
        self.sampled = True  # Never retry/rearm this original capture after a failed read.
        self._fresh()
        before_links = self.coverage()
        check(before_links == self.baseline_coverage)
        before = self.state()
        rows = b"".join(self._read(self.rows_fd, i, 32) for i in range(program.MAX_SWEEPS))
        check(self.state() == before)
        check(self.coverage() == before_links)
        return decode(before, rows)


def probe(*, boot_id, gpu_uuid, current):
    """Fresh explicit experiment, not installed/runtime/physical fallback.

    The old user-client probe still owns and frees its own metadata handles.
    This wrapper adds no GPU allocation, setters or application execution.
    Five thread-filtered hooks read at most 2*256 pointer cells in the normal
    two-sweep path. Extra/incomplete/recursive traversals are rejected.
    """
    original, _, _ = _context(boot_id, current, driver=True, thread_bound=True)
    with _LockedClientTrace(original) as trace:
        result = user_probe.probe(
            boot_id=boot_id,
            driver_version=user_probe.ABI_DRIVER,
            gpu_uuid=gpu_uuid,
            current=original,
        )
        traversal = trace.sample()
        check(len(traversal.sweeps) == 2)
        check(all(s.client_count >= len(result["user_clients"]) for s in traversal.sweeps))
        links = trace.coverage()
    original()
    check(trace.closed)
    return dict(
        profile=PROFILE,
        user_observation=result,
        traversal=asdict(traversal),
        links=links,
        owned_trace_fds_closed=True,
        physical_or_execution_or_accounting_authority=False,
    )
