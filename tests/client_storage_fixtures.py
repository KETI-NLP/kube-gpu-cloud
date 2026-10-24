"""NEW synthetic41 only; never append to/relabel a historical39 or signed Raw."""

from gpu_platform_agent import rm_client_storage_decode as storage
from mapping_context_fixtures import material as original39
from test_rm_client_storage_program import VM


def material(scope=None, *, phase=7):
    assert phase in {0, 1, 3, 7}
    raw = original39(scope)
    vm = VM()
    if phase:
        vm.born()
    if phase in {3, 7}:
        vm.free()
    if phase == 7:
        vm.free("free-return")
    return dict(
        mode=storage.MODE,
        frames=(
            *raw["frames"],
            vm.read(vm.STORAGE_COUNTERS, 32) * 2,
            vm.read(vm.STORAGE_ROWS, 2048),
        ),
        status=raw["status"],
    )
