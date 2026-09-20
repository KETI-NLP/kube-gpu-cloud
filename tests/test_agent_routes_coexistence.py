"""One project can retain its Volcano trial agent and add an explicit user CPU scope."""

from uuid import uuid4

from gpu_platform.adapters.agent_runtime import RoutedRuntime
from gpu_platform.application.worker import Worker
from gpu_platform_agent.cpu_journal import CpuJournal
from gpu_platform_agent.main import cycle
from gpu_platform_agent.user_cpu_jobs import UserCpuConfig
from test_agent_routes import make_route
from test_agent_transport import ready
from test_cpu_jobs import cpu as cpu
from test_cpu_jobs import enroll
from test_ddp_jobs import ddp as ddp
from test_user_cpu_execution import cpu_spec, start
from test_user_submissions import POOL, configure_credit, create, installed, sql
from test_volcano_jobs import spec as volcano_spec
from test_volcano_jobs import volcano as volcano


def test_legacy_volcano_and_routed_cpu_have_separate_durable_commands(
    h, tmp_path, cpu, volcano, submit
):
    legacy_http = enroll(h, volcano)
    installed(h)
    configure_credit(h)
    cfg = UserCpuConfig(
        {
            **{k: v for k, v in cpu[2].values.items() if k != "image"},
            "project_id": h.project,
            "pool_id": POOL,
            "scope_id": str(uuid4()),
            "architecture": "amd64",
            "service_account": {"name": "workload", "uid": str(uuid4())},
            "agent_service_account_uid": str(uuid4()),
            "network": {
                "profile": "project-private",
                "contract": "attempt-peers-dns-v1",
                "dns_addresses": ["10.43.0.10"],
            },
        }
    )
    base = (*cpu[:2], cfg, *cpu[3:])
    routed = make_route(h, tmp_path, (base, None))
    legacy = submit(body=volcano_spec(h))
    assert legacy.status_code == 202, legacy.text
    row = create(h, cpu_spec(h)).json()
    result = start(h, row)
    assert result.status_code == 200, result.text
    bindings = sql(
        h,
        "SELECT w.coordinator,a.agent_id::text FROM control.workloads w JOIN control.attempts a ON a.workload_id=w.id ORDER BY w.coordinator",
    )
    assert bindings == [
        ("batch", volcano[1]["agent_id"]),
        ("user-cpu", routed.identity["agent_id"]),
    ]
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    worker.once()
    legacy_commands = legacy_http.request("/commands")["items"]
    with CpuJournal(volcano[0], volcano[5], clock=lambda: volcano[3][0]) as journal:
        cycle(journal, legacy_http)
    # Acknowledge the older Prepare before repeatedly making its delivery eligible.
    for _ in range(2):
        ready(h)
        worker.once()
    cpu_commands = routed.http.request("/commands")["items"]
    assert legacy_commands and cpu_commands
    assert all(
        c["body"]["agent_id"] == volcano[1]["agent_id"]
        and "user_workload" not in c["body"]["payload"]
        for c in legacy_commands
    )
    assert all(
        c["body"]["agent_id"] == routed.identity["agent_id"]
        and c["body"]["payload"]["user_workload"]["route"]["scope_id"] == routed.cfg["scope_id"]
        for c in cpu_commands
    )
    assert not sql(h, "SELECT * FROM fake_runtime.executions")
