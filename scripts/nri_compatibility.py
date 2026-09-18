"""Drive Python observation against the pinned upstream Go fake runtime, no live sockets."""

import argparse
import json
import socket
import subprocess
import tempfile
import time
from pathlib import Path

from gpu_platform_agent.nri_observer import NriObserverSession
from gpu_platform_evidence import canonical, digest


class Sink:
    def __init__(self):
        self.records = []

    def append(self, record):
        self.records.append(record)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--oracle", required=True, type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="nri-peer-") as directory:
        path = Path(directory) / "runtime.sock"
        pod_uid = "11111111-1111-4111-8111-111111111111"
        process = subprocess.Popen(
            [str(args.oracle.resolve()), str(path), pod_uid],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        connection = socket.socket(socket.AF_UNIX)
        try:
            deadline = time.monotonic() + 5
            while not path.exists() and process.poll() is None and time.monotonic() < deadline:
                time.sleep(0.01)
            connection.settimeout(2)
            connection.connect(str(path))
            sink = Sink()
            session = NriObserverSession(
                connection,
                sink,
                frozenset({pod_uid}),
                runtime_name="containerd",
                runtime_version="2.2.3-k3s1",
            )
            session.start()
            while session.state != "Closed":
                session.poll(timeout=3)
            stdout, stderr = process.communicate(timeout=5)
            assert process.returncode == 0, stderr
            oracle = json.loads(stdout)
            assert oracle["status"] == "passed" and oracle["mutation_responses"] == 0
            assert len(sink.records) == 9
            previous = "0" * 64
            for number, record in enumerate(sink.records, 1):
                body = record["body"]
                assert body["sequence"] == number and body["previous_hash"] == previous
                assert record["head"] == digest(body)
                assert not body["accounting_eligible"] and not body["release_verified"]
                previous = record["head"]
            assert b"secret" not in canonical(sink.records) and b"never-store" not in canonical(
                sink.records
            )
            assert sink.records[1]["body"]["projection"][0]["assessment"] == "RecoveredUnproven"
            print(
                json.dumps(
                    {
                        "go_peer": oracle,
                        "projection_records": len(sink.records),
                        "chain": "verified",
                        "sensitive_fields": "excluded",
                        "live_connections": 0,
                    }
                )
            )
        finally:
            connection.close()
            if process.poll() is None:
                process.terminate()
                process.communicate(timeout=5)


if __name__ == "__main__":
    main()
