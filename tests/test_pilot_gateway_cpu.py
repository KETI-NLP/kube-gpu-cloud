"""Synthetic host census and fresh local PG/TLS; never GPU/cluster authority."""

import json
import subprocess
from pathlib import Path
from uuid import uuid4

import pytest
from test_pilot_cpu_consumer import database as database

from scripts import pilot_gateway_cpu as cpu


def target():
    return dict(
        namespace="gpu-platform-serving-gateway-test",
        node_uid=str(uuid4()),
        boot_id=str(uuid4()),
        retired_uids=[str(uuid4()), str(uuid4())],
        retired_addresses=["10.42.1.20", "10.42.1.21"],
    )


def test_only_two_complete_current_host_censuses_can_report_CPU_quiet(monkeypatch):
    value = target()
    clock = [0.0]
    calls = []
    monkeypatch.setattr(cpu, "visibility", lambda: None)

    def read(_):
        calls.append(1)
        return dict(scanned=300, matching_CPU_processes=[dict(pid=23)] if len(calls) == 1 else [])

    result = cpu.observe(
        value,
        read=read,
        ready=lambda: None,
        boot=lambda: value["boot_id"],
        clock=lambda: clock[0],
        pause=lambda s: clock.__setitem__(0, clock[0] + s),
    )
    assert len(calls) == 3 and len(result["complete_host_CPU_cgroup_censuses"]) == 2
    assert not result["physical_release_fence_or_accounting_authority"]


@pytest.mark.parametrize("fault", ["busy", "empty", "boot", "runtime", "visibility"])
def test_incomplete_or_changed_host_view_never_proves_CPU_exit(monkeypatch, fault):
    value = target()
    clock = [0.0]

    def visibility():
        if fault == "visibility":
            raise PermissionError("TEST hidden process namespace")

    def ready():
        if fault == "runtime":
            raise ValueError("TEST runtime not ready")

    monkeypatch.setattr(cpu, "visibility", visibility)
    with pytest.raises((ValueError, PermissionError)):
        cpu.observe(
            value,
            read=lambda _: dict(
                scanned=0 if fault == "empty" else 300,
                matching_CPU_processes=[dict(pid=2)] if fault == "busy" else [],
            ),
            ready=ready,
            boot=lambda: str(uuid4()) if fault == "boot" else value["boot_id"],
            clock=lambda: clock[0],
            pause=lambda s: clock.__setitem__(0, clock[0] + s),
            seconds=1,
        )


@pytest.mark.parametrize("fault", ["namespace", "same-UID", "address", "missing", "UUID"])
def test_host_request_cannot_escape_exact_retired_CPU_pair(fault):
    value = target()
    if fault == "namespace":
        value["namespace"] = "kube-system"
    elif fault == "same-UID":
        value["retired_uids"][1] = value["retired_uids"][0]
    elif fault == "address":
        value["retired_addresses"][0] = "127.0.0.1/0"
    elif fault == "missing":
        value.pop("node_uid")
    else:
        value["boot_id"] = "unknown"
    with pytest.raises(ValueError):
        cpu.validate(value)


def test_census_matches_systemd_and_cgroupfs_Pod_UID_forms_and_no_foreign_process(
    tmp_path, monkeypatch
):
    value = target()
    for pid, group in [
        (12, value["retired_uids"][0]),
        (13, value["retired_uids"][1].replace("-", "_")),
        (14, str(uuid4())),
    ]:
        root = tmp_path / str(pid)
        root.mkdir()
        (root / "cgroup").write_text("0::/kubepods/pod" + group + "/container")
        (root / "stat").write_text(str(pid) + " (TEST process) " + " ".join(["1"] * 22))
    monkeypatch.setattr(cpu, "Path", lambda _: tmp_path)
    row = cpu.census(value["retired_uids"])
    assert row["scanned"] == 3 and {r["pid"] for r in row["matching_CPU_processes"]} == {12, 13}
    original = Path.read_text

    def hidden(path, *args, **kwargs):
        if path.name == "cgroup":
            raise PermissionError("TEST incomplete host view")
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", hidden)
    with pytest.raises(PermissionError):
        cpu.census(value["retired_uids"])


@pytest.mark.parametrize("ready", [True, False])
def test_CRI_info_is_bounded_whitelisted_and_never_prints_full_runtime_data(monkeypatch, ready):
    calls = []

    def run(args, **kwargs):
        calls.append(args)
        return subprocess.CompletedProcess(
            args,
            0,
            json.dumps(
                dict(
                    status=dict(conditions=[dict(type="RuntimeReady", status=ready)]),
                    private_runtime_configuration="DO NOT OUTPUT",
                )
            ).encode(),
        )

    monkeypatch.setattr(cpu.subprocess, "run", run)
    if ready:
        assert cpu.runtime_ready() is None
    else:
        with pytest.raises(ValueError, match="RuntimeNotReady"):
            cpu.runtime_ready()
    assert calls[0][-2:] == ["info", "--output=json"]


@pytest.mark.parametrize("fault", [None, "role", "SNI", "CA", "transaction"])
def test_fresh_own_role_SSL_DB_census_is_read_only_and_rejects_redacted_identity(database, fault):
    connection, role, ca, sha, dsn = database
    server = "consumer-db.example.test"
    if fault == "role":
        role = "foreign"
    elif fault == "SNI":
        server = "other.example.test"
    elif fault == "CA":
        sha = "0" * 64
    elif fault == "transaction":
        connection.execute("BEGIN")
    try:
        if fault:
            with pytest.raises(ValueError):
                cpu.peer_sample(connection, role, server, ca, sha, ["10.42.1.20", "10.42.1.21"])
        else:
            value = cpu.peer_sample(connection, role, server, ca, sha, ["10.42.1.20", "10.42.1.21"])
            assert value["consumers"] == [] and value["verify_full_read_only_own_role"]
            assert not value["physical_release_fence_or_accounting_authority"]
    finally:
        if fault == "transaction":
            connection.rollback()
