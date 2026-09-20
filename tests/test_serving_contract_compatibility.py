"""The contract extraction must preserve schemas and legacy model identity."""

import hashlib
import importlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

BASELINE = json.loads(
    (Path(__file__).parent / "fixtures/serving_contract_schema_v073.json").read_text()
)


@pytest.mark.parametrize("name,expected", BASELINE.items())
def test_v073_schema_and_legacy_import_compatibility(name, expected):
    module, attribute = name.split(".")
    shared = getattr(importlib.import_module("gpu_platform_contracts." + module), attribute)
    legacy = getattr(importlib.import_module("gpu_platform.domain." + module), attribute)
    assert shared is legacy
    schema = json.dumps(shared.model_json_schema(), sort_keys=True, separators=(",", ":"))
    assert hashlib.sha256(schema.encode()).hexdigest() == expected


def test_serving_contracts_can_load_without_server_or_evidence():
    modules = sorted({name.split(".")[0] for name in BASELINE})
    subprocess.run(
        [
            sys.executable,
            "-c",
            "import importlib, sys; "
            f"[importlib.import_module('gpu_platform_contracts.'+m) for m in {modules!r}]; "
            "assert not any(m == 'gpu_platform' or m.startswith('gpu_platform.') "
            "or m == 'gpu_platform_evidence' for m in sys.modules)",
        ],
        check=True,
    )
