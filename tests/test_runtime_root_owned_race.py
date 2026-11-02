"""Two official CLI actors compete on the SAME original S1/member locks.

OS/BPF/HTTP are TEST ports; only original local durable storage/locking is real.
"""

import threading
from concurrent.futures import ThreadPoolExecutor

import pytest
from gpu_platform_agent import runtime_host_owned_command as command
from test_runtime_root_owned_command import (
    declared as declared,
)
from test_runtime_root_owned_command import (
    elf as elf,
)
from test_runtime_root_owned_command import (
    gpu_setup as gpu_setup,
)
from test_runtime_root_owned_command import (
    handler_setup as handler_setup,
)
from test_runtime_root_owned_command import (
    head as head,
)
from test_runtime_root_owned_command import (
    image_native as image_native,
)
from test_runtime_root_owned_command import (
    inputs as inputs,
)
from test_runtime_root_owned_command import (
    members as members,
)
from test_runtime_root_owned_command import (
    native_os as native_os,
)
from test_runtime_root_owned_command import (
    native_setup as native_setup,
)
from test_runtime_root_owned_command import (
    prepared as prepared,
)
from test_runtime_root_owned_command import (
    ready as ready,
)
from test_runtime_root_owned_command import (
    retained as retained,
)
from test_runtime_root_owned_command import (
    setup as setup,
)
from test_runtime_root_owned_command import (
    shared as shared,
)
from test_runtime_root_owned_command import (
    target as target,
)


@pytest.mark.parametrize("retained", ["pin-ready"], indirect=True)
def test_competing_official_root_cleanup_keeps_one_original_intent_and_native_call(declared):
    d = declared
    barrier = threading.Barrier(2)
    entered = threading.local()

    def simultaneous(_query):
        if not getattr(entered, "checked", False):
            entered.checked = True
            barrier.wait(timeout=30)

    d["port"]["hook"] = simultaneous

    def invoke(_index):
        try:
            return command.execute("--detach-owned-root", str(d["path"]))
        except ValueError:
            return None

    before = d["journal"].host_read()
    with ThreadPoolExecutor(max_workers=2) as pool:
        answers = list(pool.map(invoke, range(2)))
    completed = [r for r in answers if r is not None]
    assert len(completed) == 1 and completed[0]["root_cleanup"]["native_invoked"]
    assert not completed[0]["physical_release_verified"]
    after = d["journal"].host_read()
    assert after["operations"]["root_detach"]["response"] is not None
    assert {k: v for k, v in after["operations"].items() if k != "root_detach"} == before[
        "operations"
    ]
    assert d["s"]["pin_fixture"]["native"].state["calls"].count(34) == 1
