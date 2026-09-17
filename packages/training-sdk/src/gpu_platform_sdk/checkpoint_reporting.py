"""Versioned checkpoint progress contract; stdlib-only and embedded in template v4."""

import datetime
import json
import os
import uuid

CHECKPOINT_REPORT_MARKER = "GPU_PLATFORM_REPORT_V4 "


def checkpoint_progress(mode):
    if mode not in {"baseline", "save", "restore"}:
        raise ValueError("invalid checkpoint progress mode")
    return {
        "baseline": 2 if mode == "restore" else 0,
        "end": 2 if mode == "save" else 6,
        "total": 6,
    }


class CheckpointReporter:
    def __init__(self, attempt, rank, mode, pod_uid=None, stream=None):
        import sys

        self.pod_uid = pod_uid or os.environ["GPU_PLATFORM_POD_UID"]
        uuid.UUID(attempt)
        uuid.UUID(self.pod_uid)
        if type(rank) is not int or rank not in (0, 1):
            raise ValueError("invalid rank")
        boot = uuid.uuid5(
            uuid.NAMESPACE_URL, f"gpu-platform:pod-log-v1:{attempt}:{self.pod_uid}:{rank}"
        )
        self.identity = {
            "attempt_id": attempt,
            "epoch": 1,
            "rank": rank,
            "producer_boot_id": str(boot),
        }
        self.contract = checkpoint_progress(mode)
        self.stream, self.seq = stream or sys.stdout, 0

    def report(self, completed):
        if (
            type(completed) is not int
            or completed != self.contract["baseline"] + self.seq
            or completed > self.contract["end"]
        ):
            raise ValueError("invalid checkpoint step sequence")
        self.seq += 1
        body = {
            **self.identity,
            "schema_version": 1,
            "seq": self.seq,
            "phase_revision": 1,
            "phase": "train",
            "unit": "step",
            "completed": completed,
            "total": self.contract["total"],
            "observed_at": datetime.datetime.now(datetime.UTC).isoformat(),
        }
        frame = {"profile": "ddp-checkpoint-v4", "pod_uid": self.pod_uid, "report": body}
        self.stream.write(
            "\n"
            + CHECKPOINT_REPORT_MARKER
            + json.dumps(frame, sort_keys=True, separators=(",", ":"))
            + "\n"
        )
        self.stream.flush()
        return body
