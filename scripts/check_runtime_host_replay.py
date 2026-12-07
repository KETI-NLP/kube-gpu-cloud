"""Read the same original S1 twice from each selected relay. No start operation."""

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

from scripts.runtime_host_relay_client import S1_PENDING
from scripts.runtime_s1_publication import check


def observe(command, *, run=subprocess.run):
    previous = None
    for _ in range(2):
        result = run([*command, "--read-s1"], capture_output=True, timeout=30)
        if result.returncode == S1_PENDING:
            check(previous is None)
            return {"state": "pending"}
        check(result.returncode == 0 and result.stdout)
        record = json.loads(result.stdout)
        check(record["event"] == "NativeExecutionBootstrapRetained")
        if previous is not None:
            check(result.stdout == previous)
        previous = result.stdout
    return {"state": "replayed", "sha256": hashlib.sha256(previous).hexdigest()}


def main():
    plan = Path("/plan/management-plan.json").read_bytes()
    check(hashlib.sha256(plan).hexdigest() == os.environ["PLAN_SHA"])
    request = json.loads(os.environ["S1_REQUEST"])
    tls = json.loads(os.environ["TLS_PINS"])
    rows = json.loads(plan)["nodes"]
    check(len(rows) == 2 and set(tls) == {row["name"] for row in rows})
    result = {}
    for row in rows:
        node = row["name"]
        info = row["plan"]
        uid = row["expected"]["node_uid"]
        check(
            info["attempt_id"] == request["attempts"][uid]
            and info["boot_id"] == request["nodes"][uid]
        )
        prefix = "/relay-client/" + node
        command = [
            sys.executable,
            "-B",
            "-m",
            "scripts.runtime_host_relay_client",
            "--address",
            info["host"],
            "--port",
            str(tls[node]["port"]),
            "--hostname",
            tls[node]["hostname"],
            "--server-sha256",
            tls[node]["server_sha256"],
            "--attempt",
            info["attempt_id"],
            "--boot",
            info["boot_id"],
            "--ca",
            prefix + ".ca.crt",
            "--certificate",
            prefix + ".client.crt",
            "--key",
            prefix + ".client.key",
        ]
        status = subprocess.run(
            [*command, "--inspect-s1"], capture_output=True, timeout=30, check=True
        )
        state = status.stdout.decode("ascii").strip()
        check(state in {"inactive", "pending", "ready"})
        result[node] = observe(command) if state == "ready" else {"state": state}
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
