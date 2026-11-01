"""Real local kernel pidfd/isolated TLS DB; synthetic CRI, never GPU authority."""

import copy
import hashlib
import os
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo

from scripts import pilot_cpu_consumer as consumer
from scripts.release_pilot_kubernetes_bundle import _signed_server_certificate
from scripts.serving_composition_db_tls import DatabaseTLS


def target():
    return dict(
        contract=consumer.CONTRACT,
        namespace="gpu-platform-pilot-release-test",
        pod_name=consumer.NAME + "-test",
        pod_uid=str(uuid4()),
        node="worker-one",
        node_uid=str(uuid4()),
        boot_id=str(uuid4()),
        pod_spec_sha256="a" * 64,
        runtime_image_id="sha256:" + "b" * 64,
        containers=dict(product="c" * 64, **{"refresh-route-token": "d" * 64}),
    )


def cpu_pod():
    value = target()
    pod = dict(
        metadata=dict(name=value["pod_name"], namespace=value["namespace"], uid=value["pod_uid"]),
        spec=dict(
            nodeName=value["node"],
            serviceAccountName="gpu-platform-scope-provisioner",
            containers=[dict(name=n) for n in sorted(consumer.CONTAINERS)],
            initContainers=[dict(name="init")],
        ),
        status=dict(
            phase="Running",
            initContainerStatuses=[dict(state=dict(terminated=dict(exitCode=0)))],
            containerStatuses=[
                dict(
                    name=n,
                    ready=True,
                    imageID=value["runtime_image_id"],
                    containerID="containerd://" + cid,
                    state=dict(running={}),
                    restartCount=6,
                )
                for n, cid in value["containers"].items()
            ],
        ),
    )
    node = dict(
        metadata=dict(name=value["node"], uid=value["node_uid"]),
        status=dict(nodeInfo=dict(bootID=value["boot_id"])),
    )
    return value, pod, node


def test_capture_pins_original_CPU_containers_without_erasing_historical_restarts():
    value, pod, node = cpu_pod()
    actual = consumer.capture(pod, node, value["runtime_image_id"])
    assert actual["containers"] == value["containers"] and actual["pod_uid"] == value["pod_uid"]
    assert all(r["restartCount"] == 6 for r in pod["status"]["containerStatuses"])


@pytest.mark.parametrize(
    "fault",
    [
        "GPU",
        "privileged",
        "capability",
        "hostPath",
        "hostPID",
        "init",
        "sidecar",
        "image",
        "deleting",
        "SA",
    ],
)
def test_capture_rejects_non_CPU_or_unbound_execution(fault):
    value, pod, node = cpu_pod()
    if fault == "GPU":
        pod["spec"]["containers"][0]["resources"] = dict(limits={"nvidia.com/gpu": 1})
    elif fault == "privileged":
        pod["spec"]["containers"][0]["securityContext"] = dict(privileged=True)
    elif fault == "capability":
        pod["spec"]["initContainers"][0]["securityContext"] = dict(
            capabilities=dict(add=["SYS_ADMIN"])
        )
    elif fault == "hostPath":
        pod["spec"]["volumes"] = [dict(hostPath=dict(path="/"))]
    elif fault == "hostPID":
        pod["spec"]["hostPID"] = True
    elif fault == "init":
        pod["status"]["initContainerStatuses"] = []
    elif fault == "sidecar":
        pod["status"]["containerStatuses"].pop()
    elif fault == "image":
        pod["status"]["containerStatuses"][0]["imageID"] = "sha256:" + "f" * 64
    elif fault == "deleting":
        pod["metadata"]["deletionTimestamp"] = "now"
    else:
        pod["spec"]["serviceAccountName"] = "foreign"
    with pytest.raises(ValueError, match="NotOriginalCPUWorker"):
        consumer.capture(pod, node, value["runtime_image_id"])


@pytest.mark.parametrize("root", ["/", "/host"])
def test_native_CRI_uses_fixed_read_only_command_and_explicit_host_root(monkeypatch, root):
    import json

    value = target()
    cid = value["containers"]["product"]
    observed = []

    def run(argv, **kwargs):
        observed.append(argv)
        return subprocess.CompletedProcess(
            argv,
            0,
            json.dumps(
                dict(
                    status=dict(
                        id=cid,
                        state="CONTAINER_RUNNING",
                        imageRef=value["runtime_image_id"],
                        metadata=dict(name="product"),
                        labels={
                            "io.kubernetes.pod.uid": value["pod_uid"],
                            "io.kubernetes.pod.namespace": value["namespace"],
                        },
                    ),
                    info=dict(pid=1234, secret_environment="MUST_NOT_LEAVE_HELPER"),
                )
            ).encode(),
        )

    monkeypatch.setattr(consumer.subprocess, "run", run)
    row = consumer.native_inspect(cid, host_root=root)
    assert row["pid"] == 1234 and "secret_environment" not in row
    assert observed[0] == (["chroot", "/host"] if root == "/host" else []) + [
        "/var/lib/rancher/rke2/bin/crictl",
        "--runtime-endpoint",
        "unix:///run/k3s/containerd/containerd.sock",
        "inspect",
        "--output=json",
        cid,
    ]
    with pytest.raises(ValueError, match="HostRootInvalid"):
        consumer.native_inspect(cid, host_root="/arbitrary")
    for invalid in ("--help", "../foreign", "a" * 63):
        with pytest.raises(ValueError, match="ContainerIDInvalid"):
            consumer.native_inspect(invalid, host_root=root)
    for invalid in (True, 1, "../foreign"):
        with pytest.raises(ValueError, match="ProcessInvalid"):
            consumer.native_identity(invalid, host_root=root)


@pytest.fixture
def processes():
    children = [
        subprocess.Popen(
            [sys.executable, "-I", "-B", "-c", "import sys;sys.stdin.buffer.read(1)"],
            stdin=subprocess.PIPE,
        )
        for _ in range(2)
    ]
    try:
        yield children
    finally:
        for child in children:
            if child.poll() is None:
                child.stdin.close()
            child.wait(timeout=10)


def inputs(value, processes):
    by_id = {
        cid: (name, child)
        for (name, cid), child in zip(sorted(value["containers"].items()), processes, strict=True)
    }

    def inspect(cid):
        name, child = by_id[cid]
        return dict(
            id=cid,
            state="CONTAINER_RUNNING",
            image_id=value["runtime_image_id"],
            name=name,
            pod_uid=value["pod_uid"],
            namespace=value["namespace"],
            pid=child.pid,
        )

    def identity(pid):
        raw = Path(f"/proc/{pid}/stat").read_text()
        cid = next(cid for cid, (_, child) in by_id.items() if child.pid == pid)
        return dict(start_ticks=raw.rsplit(")", 1)[1].split()[19], cgroup="0::/TEST/" + cid)

    return inspect, identity


def test_kernel_pidfds_pin_both_processes_and_cleanup_descriptors(processes):
    value = target()
    inspect, identity = inputs(value, processes)
    rows = []

    def emit(row):
        rows.append(row)
        if row["phase"] == "armed":
            for child in processes:
                child.stdin.close()

    answer = consumer.watch(
        value, emit, inspect=inspect, identity=identity, boot=lambda: value["boot_id"], seconds=5
    )
    assert answer == rows[1] and consumer.verify_exit(value, *rows)["cpu_process_exit_observed"]
    assert (
        rows[0]["processes"] == rows[1]["processes"]
        and answer["physical_release_or_fence_authority"] is False
    )


@pytest.mark.parametrize(
    "fault",
    [
        "boot",
        "namespace",
        "pod",
        "image",
        "container",
        "pid",
        "cgroup",
        "reuse",
        "exited-before-arm",
    ],
)
def test_wrong_running_identity_or_reuse_never_arms(processes, fault):
    value = target()
    inspect, identity = inputs(value, processes)
    reads = [0]

    def changed(cid):
        row = inspect(cid)
        if fault == "namespace":
            row["namespace"] = "foreign"
        elif fault == "pod":
            row["pod_uid"] = str(uuid4())
        elif fault == "image":
            row["image_id"] = "sha256:" + "e" * 64
        elif fault == "container":
            row["id"] = "e" * 64
        elif fault == "pid":
            row["pid"] = 1
        elif fault == "exited-before-arm":
            row["state"] = "CONTAINER_EXITED"
        return row

    def process(pid):
        reads[0] += 1
        row = identity(pid)
        if fault == "cgroup":
            row["cgroup"] = "0::/foreign"
        elif fault == "reuse" and reads[0] > 1:
            row["start_ticks"] = str(int(row["start_ticks"]) + 1)
        return row

    rows = []
    with pytest.raises(ValueError):
        consumer.watch(
            value,
            rows.append,
            inspect=changed,
            identity=process,
            boot=lambda: str(uuid4()) if fault == "boot" else value["boot_id"],
            seconds=1,
        )
    assert rows == []


def test_timeout_is_not_process_exit_and_closes_original_pidfds(processes):
    value = target()
    inspect, identity = inputs(value, processes)
    descriptors = []

    def opened(pid, flags):
        fd = os.pidfd_open(pid, flags)
        descriptors.append(fd)
        return fd

    rows = []
    with pytest.raises(ValueError, match="ExitNotObserved"):
        consumer.watch(
            value,
            rows.append,
            inspect=inspect,
            identity=identity,
            boot=lambda: value["boot_id"],
            pidfd_open=opened,
            seconds=1,
        )
    assert len(rows) == 1 and rows[0]["phase"] == "armed"
    for fd in descriptors:
        with pytest.raises(OSError):
            os.fstat(fd)


@pytest.mark.parametrize(
    "fault",
    ["missing-container", "same-CID", "bad-CID", "foreign-name", "foreign-namespace", "boot-UUID"],
)
def test_target_cannot_escape_scope_worker_or_mask_sidecar(fault):
    value = target()
    if fault == "missing-container":
        value["containers"].pop("refresh-route-token")
    elif fault == "same-CID":
        value["containers"]["product"] = value["containers"]["refresh-route-token"]
    elif fault == "bad-CID":
        value["containers"]["product"] = "--other"
    elif fault == "foreign-name":
        value["pod_name"] = "user-program"
    elif fault == "foreign-namespace":
        value["namespace"] = "kube-system"
    else:
        value["boot_id"] = "not-a-UUID"
    with pytest.raises(ValueError):
        consumer.validate(value)


@pytest.fixture
def database(h, tmp_path):
    role = "cpu_stop_" + uuid4().hex[:16]
    with psycopg.connect(h.dsn, autocommit=True) as admin:
        admin.execute(sql.SQL("CREATE ROLE {} LOGIN").format(sql.Identifier(role)))
        admin.execute(sql.SQL("GRANT USAGE ON SCHEMA control TO {}").format(sql.Identifier(role)))
        admin.execute(
            sql.SQL("GRANT SELECT ON control.user_serving_scope_commands TO {}").format(
                sql.Identifier(role)
            )
        )
    ca, cert, key = _signed_server_certificate("consumer-db", ["consumer-db.example.test"])
    ca_path, cert_path, key_path = (tmp_path / n for n in ("ca.pem", "cert.pem", "key.pem"))
    for path, raw in ((ca_path, ca), (cert_path, cert), (key_path, key)):
        path.write_bytes(raw)
        path.chmod(0o600)
    origin = conninfo_to_dict(h.dsn)
    proxy = DatabaseTLS(
        "127.0.0.1", Path(origin["host"]) / ".s.PGSQL.5432", cert_path, key_path, {"127.0.0.1"}
    )
    dsn = make_conninfo(
        host="consumer-db.example.test",
        hostaddr="127.0.0.1",
        port=proxy.port,
        user=role,
        dbname=origin["dbname"],
        sslmode="verify-full",
        sslrootcert=str(ca_path),
    )
    try:
        with psycopg.connect(dsn, autocommit=True) as connection:
            yield connection, role, ca_path, hashlib.sha256(ca).hexdigest(), dsn
    finally:
        proxy.close()


def test_fresh_read_only_TLS_DB_sample_observes_connection_close_without_cached_absence(database):
    connection, role, ca, sha, dsn = database

    def sample():
        return consumer.database_sample(connection, role, "consumer-db.example.test", ca, sha)

    assert sample()["other_sessions"] == []
    peer = psycopg.connect(dsn, autocommit=True)
    try:
        assert [p["pid"] for p in sample()["other_sessions"]] == [peer.info.backend_pid]
    finally:
        peer.close()
    assert sample()["other_sessions"] == [] and sample()["active_scope_commands"] == 0
    assert connection.info.transaction_status == psycopg.pq.TransactionStatus.IDLE


@pytest.mark.parametrize("fault", ["role", "server", "CA", "active-transaction"])
def test_DB_sample_rejects_wrong_identity_or_cached_transaction(database, fault):
    connection, role, ca, sha, _ = database
    if fault == "role":
        role = "foreign_role"
    elif fault == "server":
        server = "foreign.example.test"
    elif fault == "CA":
        sha = "a" * 64
    else:
        connection.execute("BEGIN")
    with pytest.raises(ValueError):
        consumer.database_sample(
            connection, role, server if fault == "server" else "consumer-db.example.test", ca, sha
        )
    if fault == "active-transaction":
        connection.rollback()


def test_kernel_exit_alone_does_not_satisfy_DB_consumer_barrier(processes):
    value = target()
    inspect, identity = inputs(value, processes)
    rows = []

    def emit(row):
        rows.append(row)
        if row["phase"] == "armed":
            for child in processes:
                child.stdin.close()

    consumer.watch(
        value, emit, inspect=inspect, identity=identity, boot=lambda: value["boot_id"], seconds=5
    )
    db = dict(
        verify_full_TLS=True,
        read_only_transaction=True,
        other_sessions=[],
        active_scope_commands=0,
        physical_release_or_fence_authority=False,
    )
    assert consumer.verify_quiet(value, *rows, db)["cpu_process_and_DB_consumers_quiet"]
    for changed in (dict(db, other_sessions=[{"pid": 1}]), dict(db, active_scope_commands=1)):
        with pytest.raises(ValueError, match="DatabaseConsumersRemain"):
            consumer.verify_quiet(value, *rows, changed)
    foreign = copy.deepcopy(rows[1])
    foreign["target"]["boot_id"] = str(uuid4())
    with pytest.raises(ValueError):
        consumer.verify_exit(value, rows[0], foreign)
