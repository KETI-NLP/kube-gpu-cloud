"""Original-pidfd task birth cuts, including FD-less/shared-table threads.

Public task fields only. No files_struct/private pointer dereference, table
alias/emptiness guess, process stop, device call, physical or release claim.
"""

import struct
from dataclasses import astuple, dataclass

from gpu_platform_agent.runtime_task_file_layout import TaskLayout, check
from gpu_platform_agent.runtime_task_file_observation import RECORD

MAGIC = 0x31544B5047
MAX_TASKS = 65536


@dataclass(frozen=True)
class TaskRow:
    pid: int
    tid: int
    birth_ns: int


@dataclass(frozen=True)
class TaskObservation:
    session_id: int
    rows: tuple[TaskRow, ...]


def decode_tasks(raw, pid):
    check(type(pid) is int and 0 < pid < 2**31)
    check(type(raw) is bytes and RECORD.size <= len(raw) <= (MAX_TASKS + 1) * RECORD.size)
    check(len(raw) % RECORD.size == 0)
    rows: list[TaskRow] = []
    seen: set[int] = set()
    session = None
    for index, value in enumerate(RECORD.iter_unpack(raw)):
        magic, kind, sid, seq, tgid, tid, birth, *tail = value
        check(magic == MAGIC and sid > 0 and not any(tail))
        if session is None:
            session = sid
        check(sid == session)
        if kind == 2:
            check(index == len(raw) // RECORD.size - 1 and not any(value[4:]))
            check(seq == max(0, len(rows) - 1))
            check(rows and pid in seen)  # Empty transport cannot attest a process.
            return TaskObservation(session, tuple(rows))
        check(kind == 1 and seq == len(rows) and len(rows) < MAX_TASKS)
        check(tgid == pid and 0 < tid < 2**31 and tid not in seen)
        seen.add(tid)
        rows.append(TaskRow(tgid, tid, birth))
    check(False)


def task_instructions(layout):
    check(type(layout) is TaskLayout)
    check(all(type(v) is int and 0 <= v <= 32767 for v in astuple(layout)[1:]))
    rows, jumps, labels = [], [], {}

    def emit(code, dst=0, src=0, off=0, imm=0):
        rows.append((code, dst, src, off, imm))

    def jump(code, dst, label):
        jumps.append((len(rows), label))
        emit(code, dst)

    emit(0xBF, 6, 1)
    for offset in range(-96, 0, 8):
        emit(0x7A, 10, off=offset)
    emit(0x18, imm=MAGIC & 0xFFFFFFFF)
    emit(0, imm=MAGIC >> 32)
    emit(0x7B, 10, 0, -96)
    emit(0x7A, 10, off=-88, imm=1)
    emit(0x79, 2, 6, 0)
    emit(0x79, 7, 2, 0)
    emit(0x79, 0, 2, 8)
    emit(0x7B, 10, 0, -80)
    emit(0x79, 0, 2, 16)
    emit(0x7B, 10, 0, -72)
    emit(0x79, 8, 6, 8)
    jump(0x15, 8, "end")
    for field, width, dest in (
        (layout.task_tgid, 4, -64),
        (layout.task_pid, 4, -56),
        (layout.task_birth, 8, -48),
    ):
        emit(0xBF, 1, 10)
        emit(0x07, 1, imm=dest)
        emit(0xB7, 2, imm=width)
        emit(0xBF, 3, 8)
        emit(0x07, 3, imm=field)
        emit(0x85, imm=113)
        jump(0x55, 0, "error")
    jump(0x05, 0, "write")
    labels["end"] = len(rows)
    emit(0x7A, 10, off=-88, imm=2)
    jump(0x05, 0, "write")
    labels["error"] = len(rows)
    emit(0x7A, 10, off=-88, imm=3)
    labels["write"] = len(rows)
    emit(0xBF, 1, 7)
    emit(0xBF, 2, 10)
    emit(0x07, 2, imm=-96)
    emit(0xB7, 3, imm=RECORD.size)
    emit(0x85, imm=127)
    emit(0xB7, 0)
    emit(0x95)
    for i, label in jumps:
        code, dst, src, _, imm = rows[i]
        off = labels[label] - i - 1
        check(0 <= off <= 32767)
        rows[i] = code, dst, src, off, imm
    return b"".join(
        struct.pack("<BBhi", code, dst | src << 4, off, imm) for code, dst, src, off, imm in rows
    )
