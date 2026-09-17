"""Opt-in two-node checkpoint save/restore against separately prepared rank PVCs."""

import argparse
import json
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import psycopg
from gpu_platform.domain.accounting import union_ms
from psycopg.rows import dict_row
from validate_ddp_live import DdpRun
from validate_gpu_live import PROJECT, ROOT, save

MARKER = "GPU_PLATFORM_CHECKPOINT_RESULT "


def results(text):
    return json.JSONDecoder().raw_decode(text.split(MARKER, 1)[1])[0]


class CheckpointRun(DdpRun):
    spec_path = ROOT / "examples/ddp-checkpoint-workload.json"

    def stage(self, name, submitted=None):
        output = self.here / (self.label + name + "-result.json")
        assert not output.exists(), "completed or partial evidence must not be overwritten"
        if submitted is None:
            spec = json.loads(self.spec_path.read_text())
            spec["checkpoint"]["mode"] = name
            file = self.here / (name + "-workload.json")
            save(file, spec)
            submitted = self.cli(
                "workload", "submit", str(file), "--key", self.label + name, actor="alice"
            )
            assert (
                self.cli("workload", "submit", str(file), "--key", self.label + name, actor="alice")
                == submitted
            )
        record = {
            "scenario": name,
            "submission": submitted,
            "started_at": datetime.now(UTC).isoformat(),
            "transitions": [],
        }
        deadline = time.monotonic() + 150
        while True:
            assert time.monotonic() < deadline, "retain journal/volumes after timeout"
            self.agent()
            view = self.request("GET", "workloads/" + submitted["workload_id"], actor="alice")
            if not record["transitions"] or record["transitions"][-1] != view["phase"]:
                record["transitions"].append(view["phase"])
                print(name, view["phase"], flush=True)
            record["final"] = view
            pods = self.objects("pods")
            if pods:
                live = self.logs(pods)
                best = {x["rank"]: x for x in record.get("live_logs", [])}
                for log in live:
                    if log["available"] and len(log["text"]) >= len(
                        best.get(log["rank"], {}).get("text", "")
                    ):
                        best[log["rank"]] = log
                record["live_logs"] = list(best.values())
            save(output, record)
            if view["phase"] == "Finished":
                break
            time.sleep(0.3)
        record.update(jobs=self.objects("jobs"), pods=self.objects("pods"))
        record["logs"] = self.logs(record["pods"])
        for i, log in enumerate(record["logs"]):
            cached = next(
                (
                    x
                    for x in record.get("live_logs", [])
                    if x["rank"] == log["rank"] and x["pod_uid"] == log["pod_uid"]
                ),
                None,
            )
            if cached and (not log["available"] or len(cached["text"]) > len(log["text"])):
                record["logs"][i] = {**cached, "from_live_capture": True}
        save(output, record)
        assert view["outcome"] == "Succeeded" and view["release_state"] == "ReleaseVerified", view
        assert len(record["jobs"]) == len(record["pods"]) == 2
        record["training_results"] = sorted(
            [results(log["text"]) for log in record["logs"]], key=lambda r: r["rank"]
        )
        assert [r["rank"] for r in record["training_results"]] == [0, 1]
        with psycopg.connect(self.db.dsn, row_factory=dict_row) as c:
            record["ledger"] = c.execute(
                "SELECT gpu_ms,segment_start,segment_end FROM control.ledger WHERE attempt_id=%s ORDER BY segment_start",
                (view["attempt_id"],),
            ).fetchall()
            record["hold"] = c.execute(
                "SELECT state,initial_microcredits,finalized_microcredits FROM control.credit_holds WHERE attempt_id=%s",
                (view["attempt_id"],),
            ).fetchone()
        gpu_ms = sum(int(r["gpu_ms"]) for r in record["ledger"])
        elapsed = union_ms([(r["segment_start"], r["segment_end"]) for r in record["ledger"]])
        record["allocation_summary"] = {"gpu_ms_sum": gpu_ms, "elapsed_union_ms": elapsed}
        assert (
            record["hold"]["state"] == "Released"
            and int(record["hold"]["finalized_microcredits"]) == gpu_ms
        )
        assert view["time"]["consumed_ms"] == elapsed and not view["time"]["provisional"]
        assert (
            int(record["hold"]["initial_microcredits"])
            == (view["spec"]["limits"]["max_allocated_ms"] + 30000) * 2
        )
        record["usage"] = self.cli("usage", PROJECT, actor="alice")
        record["balance"] = self.cli("credit", "balance", PROJECT)
        record["reconciliation"] = self.cli("recovery", "reconcile", PROJECT)
        assert record["usage"]["reserved_gpu_units"] == 0 and record["reconciliation"]["consistent"]
        if name == "save":
            args = [
                sys.executable,
                "-m",
                "gpu_platform_agent.checkpoint_collector",
                "--directory",
                str(self.directory),
                "--kubernetes-config",
                str(self.here / "execution-config.json"),
                "--attempt",
                view["attempt_id"],
                "--url",
                self.url,
            ]
            for _ in range(2):
                process = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, timeout=40)
                assert process.returncode == 0, process.stderr
                checkpoint = json.loads(process.stdout)
                if "checkpoint" in record:
                    assert record["checkpoint"] == checkpoint
                record["checkpoint"] = checkpoint
            assert checkpoint["state"] == "Complete"
            assert self.cli("workload", "checkpoints", view["id"], actor="alice")["items"] == [
                checkpoint
            ]
        save(output, record)
        self.finish_cleanup(record, output)
        return record

    def run_checkpoint(self):
        baseline = self.stage("baseline")
        saved = self.stage("save")
        view = saved["final"]
        argv = [
            "workload",
            "resume",
            view["id"],
            saved["checkpoint"]["id"],
            "--revision",
            str(view["revision"]),
            "--key",
            self.label + "restore-source",
        ]
        child = self.cli(*argv, actor="alice")
        assert self.cli(*argv, actor="alice") == child
        restored = self.stage("restore", child)
        assert (
            restored["final"]["spec"]["limits"]["max_allocated_ms"] == view["time"]["remaining_ms"]
        )
        assert restored["final"]["attempt_id"] != view["attempt_id"]
        for rank in range(2):
            reference = baseline["training_results"][rank]
            partial = saved["training_results"][rank]
            resumed = restored["training_results"][rank]
            assert partial["start_step"] == 0 and partial["end_step"] == 2
            assert resumed["start_step"] == 2 and resumed["end_step"] == 6
            for actual, wanted in zip(
                partial["steps"] + resumed["steps"], reference["steps"], strict=True
            ):
                assert actual["step"] == wanted["step"] and actual["draws"] == wanted["draws"]
                assert all(abs(actual[k] - wanted[k]) < 1e-6 for k in ("weight", "momentum", "lr"))
            assert resumed["scheduler_last_epoch"] == reference["scheduler_last_epoch"] == 6
            assert all(
                abs(a - b) < 1e-6
                for a, b in zip(resumed["weights"], reference["weights"], strict=True)
            )
        save(
            self.here / (self.label + "comparison.json"),
            {
                "source_workload": view["id"],
                "source_attempt": view["attempt_id"],
                "resumed_workload": restored["final"]["id"],
                "resumed_attempt": restored["final"]["attempt_id"],
                "baseline_steps": 6,
                "saved_step": 2,
                "restored_start_step": 2,
                "ranks_verified": 2,
                "rng_draws_exact": True,
                "model_optimizer_scheduler_tolerance": 1e-6,
                "source_consumed_ms": view["time"]["consumed_ms"],
                "resumed_limit_ms": restored["final"]["spec"]["limits"]["max_allocated_ms"],
                "finished_at": datetime.now(UTC).isoformat(),
            },
        )
        print(
            "Both ranks restored model/optimizer/scheduler/RNG; baseline equivalence and new Credit attribution passed",
            flush=True,
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--label", default="")
    parser.add_argument("--kubeconfig", type=Path, required=True)
    args = parser.parse_args()
    runner = CheckpointRun(args.directory, args.kubeconfig)
    runner.label = args.label
    try:
        runner.open()
        runner.run_checkpoint()
    finally:
        runner.close()


if __name__ == "__main__":
    main()
