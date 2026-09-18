"""Reviewed bootstrap -> actual SA allow/deny -> optional API/CLI/worker GPU DDP.

Prepare the exact manifest with `plan` before a mutating mode. GPU runs use a
fresh DB, two pinned cached-image nodes and the existing 60-second smoke limit.
Unfinished product runs retain evidence and permissions; no forced refund/GC.
"""

import argparse
import json
import re
from pathlib import Path

from gateway_live_scope import save
from gpu_platform_agent.cpu_journal import CpuJournal
from gpu_platform_agent.journal import digest
from gpu_platform_agent.kubernetes_http import KubernetesError
from gpu_platform_agent.volcano_jobs import VolcanoConfig, VolcanoJobs
from training_volcano_scope import TrainingScope, manifest_hash, manifests
from validate_ddp_live import DdpRun
from validate_gpu_live import ROOT
from validate_training_volcano_live import require


class VolcanoRun(DdpRun):
    config_type = VolcanoConfig
    runtime = VolcanoJobs.runtime
    profile = "ddp-volcano-smoke"
    spec_path = ROOT / "examples/ddp-volcano-workload.json"
    retry_key = None

    def cli(self, *args, actor="operator"):
        if self.retry_key:
            args = tuple("ddp-cancel-" + self.retry_key if v == "ddp-cancel" else v for v in args)
        return super().cli(*args, actor=actor)

    def finish_cleanup(self, record, output):
        super().finish_cleanup(record, output)
        path = f"/apis/scheduling.volcano.sh/v1beta1/namespaces/{self.cfg['namespace']}/podgroups/gp-{record['final']['attempt_id']}"
        try:
            self.api.request("GET", path)
        except KubernetesError as error:
            require(error.status == 404, "PodGroup cleanup GET failed")
        else:
            raise ValueError("PodGroup remains after rank cleanup")
        record["cleanup"]["podgroups"] = 0
        save(output, record)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["plan", "permissions", "gpu", "resume-cancel"])
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--kubeconfig", type=Path)
    parser.add_argument("--stack-record", type=Path)
    parser.add_argument("--retry-key")
    args = parser.parse_args()
    bodies = manifests(args.tag)
    plan = {
        "manifest_sha256": manifest_hash(bodies),
        "items": bodies,
        "gpu_limit": 2,
        "per_attempt_max_allocated_ms": 60000,
        "scenarios": ["normal", "cancel"],
        "credit_grant_microcredits": 1000000,
    }
    here = args.directory.resolve()
    if args.mode == "plan":
        here.mkdir(mode=0o700, parents=True, exist_ok=False)
        save(here / "plan.json", plan)
        print(
            f"Reviewed plan: {here / 'plan.json'}; objects={len(bodies)}; sha256={plan['manifest_sha256']}"
        )
        return
    require(
        args.kubeconfig is not None and args.stack_record is not None,
        "explicit credential and stack record required",
    )
    require(json.loads((here / "plan.json").read_text()) == plan, "reviewed plan changed")
    retry = args.mode == "resume-cancel"
    require(
        not retry or bool(re.fullmatch(r"[a-z0-9-]{1,40}", args.retry_key or "")),
        "bounded retry key required",
    )
    require(
        retry or (not (here / "scope.json").exists() and not (here / "postgres").exists()),
        "fresh scope and DB required; inspect existing evidence",
    )
    scope = TrainingScope(args.kubeconfig, here, args.tag)
    run = None
    completed = False
    opened = not retry
    try:
        if retry:
            scope.restore()
            opened = True
        scope.preflight(
            json.loads(args.stack_record.read_text()), gpu=args.mode in {"gpu", "resume-cancel"}
        )
        if not retry:
            scope.prepare()
        scope.permission_check()
        print("Actual agent SA permission checks passed", flush=True)
        if args.mode in {"gpu", "resume-cancel"}:
            run = VolcanoRun(here, args.kubeconfig)
            if retry:
                previous = json.loads((here / "cancel-result.json").read_text())
                require(
                    previous["final"]["phase"] == "Finished"
                    and previous["final"]["release_state"] == "ReleaseVerified"
                    and previous["final"]["stop_reason"] == "StartWindowExpired"
                    and previous["final"]["time"]["consumed_ms"] == 0
                    and not previous.get("jobs")
                    and not previous.get("pods"),
                    "only verified pre-start expiry can retry",
                )
                archived = here / "cancel-start-window-result.json"
                require(not archived.exists(), "retry archive already exists; inspect evidence")
                with CpuJournal(
                    run.directory, VolcanoJobs(run.api, run.cfg), inventory=True
                ) as journal:
                    scan = journal.inventory()
                    require(not scan["issues"], "inventory issues unresolved")
                    review = journal.clear_quarantine(
                        digest(journal.scope_status()),
                        "Reviewed core ServiceList TypeMeta omission; fresh inventory has no issues",
                    )
                    save(here / "inventory-review.json", {"scan": scan, "review": review})
                (here / "cancel-result.json").rename(archived)
                run.retry_key = args.retry_key
            run.open()
            for scenario in ["cancel"] if retry else plan["scenarios"]:
                run.run(scenario)
            scope.record["gpu_jobs"] = 4
        completed = True
    except BaseException as error:
        if opened:
            scope.record["error_type"] = type(error).__name__
            scope.save()
        raise
    finally:
        if run:
            try:
                observed = {kind: run.objects(kind) for kind in ("jobs", "pods")}
                save(here / "last-objects.json", observed)
                job_uids = {j["metadata"]["uid"] for j in observed["jobs"]}
                for result_path in here.glob("*-result.json"):
                    result = json.loads(result_path.read_text())
                    job_uids.update(j["metadata"]["uid"] for j in result.get("jobs", []))
                scope.record["gpu_jobs"] = len(job_uids)
                scope.save()
            finally:
                if (run.db.data / "postmaster.pid").exists():
                    run.close()
        try:
            if not opened:
                pass  # Failed restore must not overwrite/delete retained evidence.
            elif completed or run is None:
                scope.cleanup()
            else:
                scope.record["retained_for_review"] = True
                scope.save()
        finally:
            scope.admin.close()


if __name__ == "__main__":
    main()
