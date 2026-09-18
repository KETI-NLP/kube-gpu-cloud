"""Generate/check synthetic checkpoint vectors against pinned, unmodified upstream Go code."""

import argparse
import base64
import json
import random
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "tests/fixtures/device-checkpoint-vectors.json"


def inputs():
    values = []
    for entries in (None, []):
        for devices in (None, {}):
            values.append({"PodDeviceEntries": entries, "RegisteredDevices": devices})
    rng = random.Random(4535)
    for number in range(28):
        entries = []
        registered = {"vendor.example/other": None, "nvidia.com/gpu": []}
        for rank in range(1 + number % 4):
            uid = f"00000000-0000-4000-8000-{number * 10 + rank:012d}"
            gpu = "GPU-" + uid
            topology = {"10": [gpu], "2": [], "-1": [gpu]}
            if number % 7 == 0:
                topology = None
            elif number % 7 == 1:
                topology = {}
            response = (
                None
                if number % 5 == 0
                else base64.b64encode(
                    bytes(range(256)) if number % 5 == 1 else rng.randbytes(number)
                ).decode()
            )
            entries.append(
                {
                    "PodUID": uid,
                    "ContainerName": f"rank-{rank}",
                    "ResourceName": "nvidia.com/gpu",
                    "DeviceIDs": topology,
                    "AllocResp": response,
                }
            )
            registered["nvidia.com/gpu"].append(gpu)
        values.append({"PodDeviceEntries": entries, "RegisteredDevices": registered})
    return [{"Data": value, "Checksum": 0} for value in values]


def run(oracle, values):
    result = subprocess.run(
        [str(oracle.resolve())],
        input="".join(json.dumps(v) + "\n" for v in values),
        text=True,
        capture_output=True,
        check=True,
        timeout=30,
    )
    return [json.loads(line) for line in result.stdout.splitlines()]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--oracle", type=Path, required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    vectors = [
        {"case": i, "checkpoint": r["checkpoint"], "hash_input": r["hash_input"]}
        for i, r in enumerate(run(args.oracle, inputs()))
    ]
    value = {
        "source": "k8s.io/kubernetes@v1.35.5; k8s.io/apimachinery@v0.35.5; go-spew@v1.1.1",
        "synthetic": True,
        "vectors": vectors,
    }
    if args.check:
        assert json.loads(TARGET.read_text()) == value
        assert all(
            r["input_checksum_valid"] for r in run(args.oracle, [v["checkpoint"] for v in vectors])
        )
    else:
        TARGET.parent.mkdir(parents=True, exist_ok=True)
        TARGET.write_text(json.dumps(value, indent=2) + "\n")
    print(f"Upstream Go checkpoint vectors: {len(vectors)} matched")


if __name__ == "__main__":
    main()
