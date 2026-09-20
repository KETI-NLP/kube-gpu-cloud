"""Reviewed RWO probes then three API/CLI Volcano checkpoint attempts; preserve failures."""

import argparse
import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path

from gateway_live_scope import save
from gpu_platform_agent.journal import initialize
from gpu_platform_agent.kubernetes_http import KubernetesError
from gpu_platform_agent.volcano_jobs import VolcanoConfig, VolcanoJobs
from plan_volcano_checkpoint import build
from recover_volcano_nonexecution import renew
from validate_checkpoint_reports_live import CheckpointReportingRun
from validate_checkpoints_live import CheckpointRun
from validate_gpu_live import PROJECT, ROOT
from validate_training_volcano_live import require
from volcano_checkpoint_scope import CheckpointScope, probe_manifest


class VolcanoCheckpointRun(CheckpointReportingRun):
    config_type = VolcanoConfig
    runtime = VolcanoJobs.runtime
    profile = "ddp-volcano-smoke"
    spec_path = ROOT / "examples/ddp-volcano-checkpoint-workload.json"
    label = ""

    def open(self, *, start_worker=True):
        require(
            not self.directory.exists() and not self.db.data.exists(), "fresh agent and DB required"
        )
        initialize(self.directory, self.runtime, volcano_checkpoint_profile="rank-pvc-report-v1")
        super().open(start_worker=start_worker)

    def stage(self, name, submitted=None):
        require(name in {"baseline", "save", "restore"}, "bounded checkpoint stage required")
        # Each collect_process invocation is a new process reading durable spool/ACK.
        # Do not invoke the legacy DDP-only crash injection tool on a Volcano identity.
        self.outage = False
        self.injected = False
        self.report_checks = {
            "snapshots": [],
            "progress": [],
            "outage": False,
            "collector_process_restart_each_cycle": True,
        }
        self.excluded_report_attempts = set()
        registry = self.directory / "pod-reports/registry.sqlite"
        if registry.exists():
            with sqlite3.connect(f"file:{registry}?mode=ro", uri=True) as c:
                self.excluded_report_attempts = {
                    json.loads(r[0])["attempt_id"]
                    for r in c.execute("SELECT identity FROM producers")
                }
        self.start_execution()
        try:
            return CheckpointRun.stage(self, name, submitted)
        finally:
            self.stop_execution()
            save(self.here / (name + "-report-observations.json"), self.report_checks)

    def finish_cleanup(self, record, output):
        # Legacy checkpoint acceptance checks report ACK/credential retirement and
        # exact model/optimizer/RNG equivalence; execution CLI selects Volcano.
        super().finish_cleanup(record, output)
        path = f"/apis/scheduling.volcano.sh/v1beta1/namespaces/{self.cfg['namespace']}/podgroups/gp-{record['final']['attempt_id']}"
        try:
            self.api.request("GET", path)
        except KubernetesError as error:
            require(error.status == 404, "PodGroup cleanup GET failed")
        else:
            raise ValueError("PodGroup remains")
        record["cleanup"]["podgroups"] = 0
        save(output, record)


def reviewed_plan(tag, *, cpu_storage_only=False):
    value = build(tag)
    namespace = value["items"][0]["metadata"]["name"]
    value["cpu_probe_manifests"] = [
        probe_manifest(namespace, tag, rank, mode)[0]
        for rank in (0, 1)
        for mode in ("write", "read")
    ]
    if cpu_storage_only:
        value["limits"]["gpu_attempts_max"] = 0
        value["execution_limit"] = {"cpu_probes": 4, "gpu_attempts": 0, "database_instances": 0}
    return value


def close_scope(scope, run, complete):
    """Keep cleanup/process-stop errors reviewable and always close operator transport."""
    try:
        if run:
            run.close()
        if complete:
            scope.cleanup()
            scope.record["retained_for_review"] = False
            scope.save()
    except BaseException as error:
        scope.record.update(cleanup_error_type=type(error).__name__, retained_for_review=True)
        scope.save()
        raise
    finally:
        scope.admin.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["plan", "run"])
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--kubeconfig", type=Path)
    parser.add_argument("--stack-record", type=Path)
    parser.add_argument("--cpu-storage-only", action="store_true")
    args = parser.parse_args()
    here = args.directory.resolve()
    expected = reviewed_plan(args.tag, cpu_storage_only=args.cpu_storage_only)
    if args.mode == "plan":
        here.mkdir(parents=True, mode=0o700, exist_ok=False)
        save(here / "plan.json", expected)
        print(
            "Plan written;18 bootstrap objects +4 named storage RBAC objects +4 CPU probes;"
            + ("no GPU or database" if args.cpu_storage_only else "3 GPU attempts maximum"),
            flush=True,
        )
        return
    require(
        args.kubeconfig is not None and args.stack_record is not None, "explicit cluster required"
    )
    require(json.loads((here / "plan.json").read_text()) == expected, "plan changed")
    require(
        not (here / "scope.json").exists() and not (here / "postgres").exists(),
        "fresh scope/DB required; inspect retained evidence",
    )
    scope = CheckpointScope(args.kubeconfig, here, args.tag)
    run, complete = None, False
    try:
        scope.preflight(json.loads(args.stack_record.read_text()), gpu=not args.cpu_storage_only)
        scope.prepare_storage()
        print("Owned storage Bound and named SA read permissions verified", flush=True)
        scope.probe_all()
        if args.cpu_storage_only:
            save(
                here / "summary.json",
                {
                    "finished_at": datetime.now(UTC).isoformat(),
                    "cpu_gate": "Passed",
                    "gpu_attempts": 0,
                    "gpu_rank_jobs": 0,
                    "database_instances": 0,
                    "scope": "RWO fsync/read-back and new-Pod remount only; not host repair or HA",
                },
            )
            print("Four CPU write/remount probes passed; cleaning owned scope", flush=True)
            complete = True
            return
        print("Four CPU write/remount probes passed; GPU gate open", flush=True)
        scope.preflight(json.loads(args.stack_record.read_text()), gpu=True)
        renew(scope)
        run = VolcanoCheckpointRun(here, args.kubeconfig)
        run.open()
        run.run_checkpoint()
        balance = run.cli("credit", "balance", PROJECT)
        usage = run.cli("usage", PROJECT, actor="alice")
        save(
            here / "summary.json",
            {
                "finished_at": datetime.now(UTC).isoformat(),
                "cpu_gate": "Passed",
                "gpu_attempts": 3,
                "gpu_rank_jobs": 6,
                "comparison": json.loads((here / "comparison.json").read_text()),
                "balance": balance,
                "usage": usage,
            },
        )
        scope.record["gpu_jobs"] = 6
        complete = True
    except BaseException as error:
        scope.record.update(error_type=type(error).__name__, retained_for_review=True)
        scope.save()
        raise
    finally:
        close_scope(scope, run, complete)


if __name__ == "__main__":
    main()
