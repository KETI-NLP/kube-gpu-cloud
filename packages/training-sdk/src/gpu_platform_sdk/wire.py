"""Version 1 stdout wire SDK. This source is embedded in immutable template v2.

Do not change wire semantics in place: new behavior requires a new template version.
No credential is placed in the workload or its output.
"""

import datetime
import json
import os
import uuid

MARKER = "GPU_PLATFORM_REPORT_V1 "


def wire_identity(attempt, pod_uid, rank):
    uuid.UUID(attempt)
    uuid.UUID(pod_uid)
    boot = uuid.uuid5(uuid.NAMESPACE_URL, f"gpu-platform:pod-log-v1:{attempt}:{pod_uid}:{rank}")
    return {
        "producer_id": str(uuid.uuid5(boot, "producer")),
        "attempt_id": attempt,
        "epoch": 1,
        "rank": rank,
        "producer_boot_id": str(boot),
    }


class WireReporter:
    def __init__(self, attempt, rank, pod_uid=None, stream=None):
        import sys

        self.pod_uid = pod_uid or os.environ["GPU_PLATFORM_POD_UID"]
        self.identity = wire_identity(attempt, self.pod_uid, rank)
        if type(rank) is not int or rank not in (0, 1):
            raise ValueError("invalid rank")
        self.stream, self.seq, self.completed = stream or sys.stdout, 0, -1

    def report(self, completed, total):
        if (
            type(completed) is not int
            or type(total) is not int
            or not 0 <= completed <= total <= 10000
            or completed < self.completed
            or self.seq >= 10000
        ):
            raise ValueError("invalid fixed-profile progress")
        self.seq += 1
        self.completed = completed
        body = {
            **{k: v for k, v in self.identity.items() if k != "producer_id"},
            "schema_version": 1,
            "seq": self.seq,
            "phase_revision": 1,
            "phase": "train",
            "unit": "step",
            "completed": completed,
            "total": total,
            "observed_at": datetime.datetime.now(datetime.UTC).isoformat(),
        }
        frame = {"profile": "ddp-report-v2", "pod_uid": self.pod_uid, "report": body}
        self.stream.write(
            "\n" + MARKER + json.dumps(frame, sort_keys=True, separators=(",", ":")) + "\n"
        )
        self.stream.flush()
        return body
