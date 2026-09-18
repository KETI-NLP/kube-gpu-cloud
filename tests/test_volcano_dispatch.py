"""Authorization must still be current after the remote Queue/PodGroup checks."""

# ruff: noqa: F811
from uuid import uuid4

import pytest
from gpu_platform_agent.cpu_journal import CpuJournal
from gpu_platform_agent.journal import ProtocolError
from test_cpu_jobs import cpu  # noqa: F401
from test_ddp_jobs import ddp  # noqa: F401
from test_volcano_jobs import posts, start, volcano  # noqa: F401


@pytest.mark.parametrize("stage", ["root", "rank"])
def test_remote_creation_guard_latency_cannot_start_after_grant(volcano, stage):
    directory, _, _, now, api, backend = volcano
    original = api.request
    queue_reads = [0]
    ready = [False]
    if stage == "rank":
        api.after_service = lambda: ready.__setitem__(0, True)

    def delayed(method, path, body=None, *, patch=False):
        obj = original(method, path, body, patch=patch)
        if "/queues/" in path:
            queue_reads[0] += 1
            if (stage == "root" and queue_reads[0] == 2) or (stage == "rank" and ready[0]):
                ready[0] = False
                now[0] += 31000
        return obj

    api.request = delayed
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        with pytest.raises(ProtocolError):
            start(volcano, journal, uuid4())
        assert not posts(api, "/jobs")
        if stage == "root":
            assert not posts(api, "/podgroups")
