"""Collect user SDK frames from independently pinned Pods; run with python -m."""

import json
import sqlite3
from urllib.error import URLError

from gpu_platform_sdk.user_reporting import (
    CONTRACT,
    PROFILE,
    SOURCE,
    UserReportSpool,
    frames,
    identity,
)

from gpu_platform_agent.journal import ProtocolError, digest
from gpu_platform_agent.kubernetes_http import KubernetesError
from gpu_platform_agent.pod_reports import Collector, expected_container, main
from gpu_platform_agent.user_training_jobs import UserTrainingJobs


class UserTrainingCollector(Collector):
    spool_class = UserReportSpool
    completion_reason = "all declared reports confirmed"

    def __init__(self, directory, config, api, **kwargs):
        if config.values.get("report_profile") != PROFILE:
            raise ProtocolError("explicit user reporting configuration required")
        super().__init__(directory, config, api, **kwargs)
        if not isinstance(self.backend, UserTrainingJobs):
            self.__exit__()
            raise ProtocolError("dedicated user training runtime required")
        with self.c:
            if "sealed_seq" not in {r[1] for r in self.c.execute("PRAGMA table_info(producers)")}:
                self.c.execute("ALTER TABLE producers ADD COLUMN sealed_seq INTEGER")

    @staticmethod
    def expected_count(row):
        return row["sealed_seq"] if row["sealed_seq"] is not None else -1

    @staticmethod
    def registration(row):
        return {**Collector.registration(row), "source": SOURCE}

    def validate_source(self, state, rank, pod):
        backend = self.backend
        cfg = self.config
        for path, uid in (
            ("/api/v1/namespaces/kube-system", cfg["cluster_uid"]),
            ("/api/v1/namespaces/" + cfg["namespace"], cfg["namespace_uid"]),
            (
                "/apis/scheduling.volcano.sh/v1beta1/queues/" + cfg["queue"]["name"],
                cfg["queue"]["uid"],
            ),
        ):
            obj = self.api.request("GET", path)
            if obj["metadata"]["uid"] != uid or obj["metadata"].get("deletionTimestamp"):
                raise ProtocolError("source cluster/namespace/queue replaced")
        backend.validate_controls(state)
        part, kernel = state["ranks"][rank], backend.ranks[rank]
        kernel.expected, kernel.job_uid = part["manifest"], part["job_uid"]
        job = kernel.get(kernel.jobs + "/" + part["manifest"]["metadata"]["name"])
        if (
            not job
            or job["metadata"]["uid"] != part["job_uid"]
            or not kernel.valid_pod_spec(
                part["manifest"]["spec"]["template"]["spec"], job["spec"]["template"]["spec"]
            )
        ):
            raise ProtocolError("source Job replaced or changed")
        # RankAPI validates the full Pod owner graph, labels, annotations and finalizers.
        listed = kernel.list_pods()
        if not any(p["metadata"]["uid"] == pod["metadata"]["uid"] for p in listed):
            raise ProtocolError("source Pod not owned")
        from gpu_platform_agent.cpu_jobs import FINALIZER, subset

        template = part["manifest"]["spec"]["template"]
        meta = pod["metadata"]
        if (
            meta["uid"] not in part["pod_uids"]
            or meta.get("namespace") != self.config["namespace"]
            or meta.get("ownerReferences")
            != [
                {
                    "apiVersion": "batch/v1",
                    "kind": "Job",
                    "name": part["manifest"]["metadata"]["name"],
                    "uid": part["job_uid"],
                    "controller": True,
                    "blockOwnerDeletion": True,
                }
            ]
            or not subset(
                {k: v for k, v in template["metadata"].items() if k != "finalizers"}, meta
            )
            or len(meta.get("finalizers", [])) != len(set(meta.get("finalizers", [])))
            or set(meta.get("finalizers", [])) - {FINALIZER, "batch.kubernetes.io/job-tracking"}
            or FINALIZER not in meta.get("finalizers", [])
            or not kernel.valid_pod_spec(template["spec"], pod["spec"])
        ):
            raise ProtocolError("source Pod changed")

    def collect(self):
        with sqlite3.connect(
            (self.directory / "journal.sqlite3").as_uri() + "?mode=ro", uri=True
        ) as source:
            binding = source.execute("SELECT value FROM meta WHERE key='cpu_config'").fetchone()
            if not binding or binding[0] != digest(self.config.values):
                raise ProtocolError("execution configuration mismatch")
            rows = source.execute(
                "SELECT attempt_id,state FROM executions ORDER BY rowid DESC LIMIT 50"
            ).fetchall()
        for attempt, raw in rows:
            state = json.loads(raw)
            if state.get("binding", {}).get("report_profile") != PROFILE:
                continue
            for rank, part in enumerate(state.get("ranks", [])):
                if not part.get("job_uid") or len(part.get("pod_uids", [])) != 1:
                    continue
                pod_uid = part["pod_uids"][0]
                expected = identity(attempt, pod_uid, rank)
                row = self.registry(expected, pod_uid, PROFILE, CONTRACT)
                if row["complete"] or row["lifecycle"] != "Active":
                    continue
                uid = row["id"]
                try:
                    if (
                        sum(p.stat().st_size for p in self.root.iterdir() if p.is_file())
                        >= self.max_bytes
                    ):
                        raise BufferError("collector storage limit")
                    kernel = self.backend.ranks[rank]
                    kernel.expected, kernel.job_uid = part["manifest"], part["job_uid"]
                    pod = next(
                        (p for p in kernel.list_pods() if p["metadata"]["uid"] == pod_uid), None
                    )
                    if pod is None:
                        raise ProtocolError("retained source Pod missing")
                    path = f"/api/v1/namespaces/{self.config['namespace']}/pods/{pod['metadata']['name']}"
                    before = self.api.request("GET", path)
                    self.validate_source(state, rank, before)
                    text = self.api.logs(
                        self.config["namespace"], pod["metadata"]["name"], expected_container(part)
                    )
                    after = self.api.request("GET", path)
                    self.validate_source(state, rank, after)
                    _, reports, sealed = frames(text, attempt, pod_uid, rank)
                    if row["sealed_seq"] is not None and row["sealed_seq"] != sealed:
                        raise ProtocolError("sealed stream changed")
                    with self.spool_class(self.root / (uid + ".sqlite"), expected) as spool:
                        for report in reports:
                            spool.accept(report)
                        head = int(dict(spool.c.execute("SELECT key,value FROM meta"))["head"])
                        if head != len(reports):
                            raise ProtocolError("retained log prefix lost")
                    with self.c:
                        self.c.execute(
                            "UPDATE producers SET sealed_seq=? WHERE id=?", (sealed, uid)
                        )
                    terminal = after.get("status", {}).get("phase") in {"Succeeded", "Failed"}
                    self.status(
                        uid, "InvalidEvidence" if terminal and sealed is None else "Healthy"
                    )
                except (KubernetesError, URLError, OSError):
                    self.status(uid, "LogsUnavailable")
                except BufferError:
                    self.status(uid, "CapacityExceeded")
                except (ProtocolError, ValueError, KeyError, TypeError):
                    self.status(uid, "InvalidEvidence")


if __name__ == "__main__":
    main(UserTrainingCollector)
