"""Fixed native-call layouts; task/resource generation limits stay unchanged."""

from gpu_platform_agent.runtime_rm_cleanup_probe import check


def frames(kind, capacity=256):
    check(type(capacity) is int and capacity in {256, 1024})
    allocation = (112, capacity * 128, capacity * 64)
    buffer = (*allocation, *(128,) * 5, *(4100,) * 5, 392, 4100, capacity * 8, 56)
    file = (*buffer, 128, 4100)
    task = 128 + 256 * 16 + capacity * 4
    layouts = {
        "allocation": allocation,
        "graph": (*allocation, *(128,) * 5, *(8200,) * 5),
        "buffer": buffer,
        "file": file,
        "tasks": (*allocation, task),
        "task-file": (*file, task + 4100),
        "lineage": (*file, task + 4100 + 256 * 8),
    }
    check(kind in layouts)
    return layouts[kind]
