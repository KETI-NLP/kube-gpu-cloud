"""Real S1 SQLite; original host/PID1/root lifecycle metadata is TEST ONLY."""

import json
from dataclasses import asdict, replace
from uuid import uuid4

from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
from gpu_platform_agent.runtime_gpu_host_plan import GPUHostPlan
from gpu_platform_evidence import canonical
from test_nri_s1_install_journal import response
from test_nri_s1_review import candidate
from test_observation_ingest import registration


def retained(tmp_path, scope, controller, *, init=None):
    _, reg = registration()
    reg["registration"]["scope"] = asdict(scope)
    directory = tmp_path / "s1-reference-TEST"
    directory.mkdir(mode=0o700)
    journal = S1InstallJournal(directory, reg, candidate(reg), str(uuid4()))
    controller = replace(controller, uid=0, gid=0, boot_id=scope.boot_id)
    init = replace(controller, pid=1, parent_pid=0, cgroup="/") if init is None else init
    plan = GPUHostPlan(
        scope, journal.header["attempt_id"], journal.header["manifest_digest"], controller, init
    )
    for row in journal.items:
        journal.begin_create(row)
        journal.record_response(row, response(row))
    creator = replace(controller, cgroup=plan.group("creator"))
    for index, role in enumerate(("parent", "creator"), 1):
        journal.begin_host_install(plan.record(), role)
        value = dict(
            unit=plan.unit(role),
            invocation=str(index) * 32,
            cgroup=plan.group(role),
            cgroup_identity=dict(
                device=17, inode=222 if role == "parent" else 333, owner=0, group=0, mode=0o40755
            ),
        )
        if role == "creator":
            value["controller"] = json.loads(canonical(asdict(creator)))
        journal.record_host_response(plan.record(), role, value)
    prefix = tmp_path / "daemon-TEST"
    prefix.mkdir(mode=0o700)
    request = dict(
        binary=str(prefix / "bin/containerd"),
        binary_sha256="a" * 64,
        config=str(prefix / "runtime.toml"),
        config_sha256="b" * 64,
        prefix=str(prefix),
        prefix_pin=dict(device=17, inode=900, owner=0, mode=0o40700),
        timeout=5,
        execution_profile="metadata-only",
    )
    from gpu_platform_agent.runtime_daemon_process import METADATA_ONLY

    request["execution_profile"] = METADATA_ONLY
    journal.host_daemon_event(plan.record(), request, "HostDaemonIntent")
    daemon = replace(
        creator, pid=creator.pid + 10000, parent_pid=creator.pid, executable_sha256="a" * 64
    )
    journal.host_daemon_event(
        plan.record(),
        request,
        "HostDaemonKnown",
        dict(daemon=json.loads(canonical(asdict(daemon)))),
    )
    return journal, plan
