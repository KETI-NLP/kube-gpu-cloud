"""Same original task/native/file/typed window, no PID adoption or authority."""

from gpu_platform_agent import rm_file_custody_program as file
from gpu_platform_agent.rm_task_generations_program import current_task
from gpu_platform_agent.runtime_rm_cleanup_probe import check

MODE = "rm-native-task-file-custody"


class _TaskFileProgram(file._FileProgram):
    task_binding: tuple[int, int, int]
    birth_tasks: int

    def select_actor(self, owner):
        current_task(self, self.task_binding, stack=-336, incarnations=True)

    def actor_frame(self):
        self.emit(0x61, dst=1, src=10, off=-336)
        self.emit(0x7B, dst=10, src=1, off=-88)  # original 48-byte frame's final word

    def actor_return(self):
        self.emit(0x61, dst=1, src=10, off=-336)
        self.emit(0x79, dst=2, src=9, off=40)
        self.branch(0x5D, "error", dst=1, src=2)

    def born(self):
        super().born()
        e, b = self.emit, self.branch
        e(0x79, dst=1, src=10, off=-216)  # SAME newly published buffer stamp
        e(0x77, dst=1, imm=8)
        e(0x63, dst=10, src=1, off=-332)
        self.lookup(self.birth_tasks, -332)
        b(0x15, "error", dst=0, imm=0)
        e(0xBF, dst=3, src=0)
        e(0xB7, imm=0)
        e(0x61, dst=1, src=10, off=-336)
        e(0xC3, dst=3, src=1, imm=0xF1)
        b(0x55, "error", dst=0, imm=0)


def instructions(
    state,
    threads,
    scope,
    native,
    shared,
    imported,
    owner,
    ops,
    event,
    kind,
    task_binding,
    *,
    capacity=256,
):
    owned = (state, threads, *native, *shared, imported, *task_binding)
    check(len(shared) == 7 and len(task_binding) == 3)
    check(all(type(f) is int and 0 <= f < 2**31 for f in owned))
    check(len(set(owned)) == len(owned))

    def factory(args):
        p = _TaskFileProgram(args)
        p.birth_tasks, p.task_binding = shared[6], task_binding
        return p

    return file.instructions(
        state,
        threads,
        scope,
        native,
        shared[:6],
        imported,
        owner,
        ops,
        event,
        kind,
        _factory=factory,
        capacity=capacity,
    )
