"""Regressions from actual native NCCL/Python stdout interleaving."""

import importlib.util
import json
import sys
from pathlib import Path


def test_nccl_partial_lines_do_not_hide_training_reports(monkeypatch):
    directory = Path(__file__).resolve().parents[1] / "scripts"
    monkeypatch.syspath_prepend(str(directory))
    spec = importlib.util.spec_from_file_location(
        "ddp_live_parser_test", directory / "validate_ddp_live.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    report = {"profile": "ddp-smoke-v1", "rank": 1, "world_size": 2, "weights": [1.75, 1.75]}
    text = (
        "NCCL INFO TUNER/Plugin: Failed to find ncclTune"
        + json.dumps(report)
        + "\nrPlugin_v3 symbol.\n"
    )
    assert module.training_results(text) == [report]
    assert module.training_results("NCCL INFO Init COMPLETE\n") == []
    sys.modules.pop("ddp_live_parser_test", None)
