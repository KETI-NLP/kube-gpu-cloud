"""TEST rooted initial-wake object lineage; no host/GPU/source authority."""

from gpu_platform_agent import rm_task_generations_program as p
from test_rm_task_generations import TASK, VM

ROOT = 41 << 32 | 42
CHILD = 51 << 32 | 51
GRANDCHILD = 61 << 32 | 61


def wake(v, worker, task, *, parent=ROOT, start=100, owner=41, group=987):
    v.worker_tasks[worker] = task
    v.put(task + p.PID_OFFSET, worker)
    v.put(task + p.START_OFFSET, start)
    v.task_public_reads.update({(task + p.PID_OFFSET, 8), (task + p.START_OFFSET, 8)})
    v.task_current_pointer = v.worker_tasks.get(parent, TASK + 65536)
    v.put(v.CONTEXT, task)
    v.pointer, v.command, v.parameter_bytes = task, 0x2B, 32
    v.group = group
    v.run(p.instructions(24, 21, 22, v.scope, (17, 18, 19), owner=owner), parent)


def test_rooted_descendants_survive_cgroup_movement_without_collecting_foreign_roots():
    v = VM()
    wake(v, CHILD, TASK)  # Parent lives outside target anchor.
    wake(v, GRANDCHILD, TASK + 4096, parent=CHILD, start=101, group=1234)
    wake(v, 71 << 32 | 71, TASK + 8192, parent=99 << 32 | 99, group=v.scope.group_id)
    assert v.get(0x50000000 + 16) == 2 and len(v.task_hashes[21][0]) == 2
    assert not v.get(0x50000000 + 48)
    # Native calls still require the original TARGET ancestor, not parent lineage alone.
    v.group = v.scope.group_id + 1
    v.begin(worker=GRANDCHILD, command=0x5C)
    assert not v.get(v.STATE + 16)
    v.group = v.scope.group_id
    v.pair(bytes(4), command=0x5C, worker=GRANDCHILD)
    assert v.get(v.STATE + 16) == 1


def test_reused_parent_pointer_or_start_cannot_root_a_new_child():
    v = VM()
    wake(v, CHILD, TASK)
    v.put(TASK + p.START_OFFSET, 101)
    wake(v, GRANDCHILD, TASK + 4096, parent=CHILD, start=102)
    assert v.get(0x50000000 + 48) and v.get(0x50000000 + 16) == 1


def test_missing_parent_is_not_adopted_even_in_target_cgroup():
    v = VM()
    wake(v, CHILD, TASK, parent=88 << 32 | 88, group=v.scope.group_id)
    assert not v.task_hashes[21][0] and not v.get(0x50000000 + 16)
