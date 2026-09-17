"""A failed earlier run must not trigger the next run's outage experiment."""

import importlib
from pathlib import Path


def test_historical_backlog_cannot_trigger_new_stage_outage(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    reporting = importlib.import_module("validate_pod_reports_live")
    runner = object.__new__(reporting.ReportingRun)
    runner.outage = True
    runner.injected = False
    runner.excluded_report_attempts = {"old-failed"}
    runner.report_checks = {"progress": []}
    runner.collect_process = lambda: {
        "items": [{"attempt_id": "old-failed", "complete": False, "collected_seq": 3, "pending": 2}]
    }
    runner.report_cycle()
    assert not runner.injected
    assert runner.report_checks == {"progress": []}
    assert runner.report_items({"items": [{"attempt_id": "new"}]}) == [{"attempt_id": "new"}]
