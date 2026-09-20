"""Deterministic CPU-only lifecycle acceptance plan; no remote effects."""

import base64
import hashlib
import json
import zlib

from gpu_platform_contracts.workloads import WorkloadSpec
from user_training_live_plan import ROOT, program, workload
from user_training_live_plan import plan as normal_plan

CASES = {
    "cancel": "Cancelled",
    "deadline": "TimedOut",
    "rank-failure": "Failed",
    "restart": "Succeeded",
}


def fault_workload(case):
    if case not in CASES:
        raise ValueError("unknown lifecycle case")
    args = program()
    payload = json.loads(zlib.decompress(base64.b64decode("".join(args[2:]))))
    payload["program"] = (ROOT / "examples/user-workloads/cpu_training_fault_probe.py").read_text()
    packed = base64.b64encode(zlib.compress(json.dumps(payload).encode(), 9)).decode()
    spec = workload(2)
    spec["argv"] = args[:2] + [packed[i : i + 7000] for i in range(0, len(packed), 7000)]
    spec["environment"] = [e for e in spec["environment"] if e["name"] != "TRAINING_TARGET"]
    spec["environment"].append({"name": "TRAINING_CASE", "value": case})
    return WorkloadSpec.model_validate(spec).model_dump(mode="json")


def plan(tag, cases=None):
    selected = list(CASES) if cases is None else cases
    if not selected or len(selected) != len(set(selected)) or any(c not in CASES for c in selected):
        raise ValueError("explicit nonempty unique lifecycle cases required")
    body = normal_plan(tag)["body"]
    body["contract"] = "user-training-cpu-fault-acceptance-v1"
    body["workloads"] = [fault_workload(case) for case in selected]
    body["bounds"]["jobs_total"] = 2 * len(selected)
    body["expected_outcomes"] = {c: CASES[c] for c in selected}
    body["faults"] = [
        "API cancel",
        "native Job deadline",
        "user rank1 exception",
        "local agent SIGKILL and restart",
    ]
    body["report_retention"] = (
        "Archive before UID cleanup; unsealed terminal streams retire Quarantined, never Complete."
    )
    return {
        "body": body,
        "sha256": hashlib.sha256(
            json.dumps(body, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest(),
    }
