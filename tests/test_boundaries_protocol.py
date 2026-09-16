import ast
from pathlib import Path
from uuid import uuid4

import pytest
from gpu_platform_agent.commands import CommandIdentity, ContiguousAck
from gpu_platform_sdk.report import Progress

ROOT = Path(__file__).resolve().parents[1]


def test_action_specific_effect_keys():
    common = dict(cluster_id=uuid4(), attempt_id=uuid4(), epoch=1, generation=1)
    a = CommandIdentity(**common, action="Checkpoint", request_id=uuid4())
    b = CommandIdentity(**common, action="Checkpoint", request_id=uuid4())
    assert a.effect_key() != b.effect_key() and a.effect_key() == a.effect_key()
    assert (
        CommandIdentity(**common, action="Authorize", grant_revision=1).effect_key()
        != CommandIdentity(**common, action="Authorize", grant_revision=2).effect_key()
    )
    with pytest.raises(ValueError):
        CommandIdentity(**common, action="Checkpoint").effect_key()
    with pytest.raises(ValueError):
        CommandIdentity(**common, action="ExecuteAnything").effect_key()


def test_contiguous_ack_preserves_holes_and_duplicates():
    ack = ContiguousAck(9)
    assert ack.stored(10) == 10
    assert ack.stored(12) == 10
    assert ack.stored(10) == 10
    assert ack.stored(11) == 12
    assert not ack.pending


def test_package_import_boundaries():
    for file in (ROOT / "packages").rglob("*.py"):
        tree = ast.parse(file.read_text())
        imports = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imports += [n.name for n in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                imports.append(node.module)
        part = file.relative_to(ROOT / "packages").parts
        if part[0] != "server":
            assert not any(i == "gpu_platform" or i.startswith("gpu_platform.") for i in imports), (
                file
            )
        elif "domain" in part or "modules" in part:
            assert not any(
                i.split(".")[0] in {"fastapi", "pydantic", "psycopg", "kubernetes", "sqlalchemy"}
                for i in imports
            ), file
            assert not any(
                i.startswith(("gpu_platform.adapters", "gpu_platform.transport")) for i in imports
            ), file
        elif "application" in part:
            assert not any(
                i.startswith(("gpu_platform.adapters", "gpu_platform.transport")) for i in imports
            ), file
        elif "transport" in part:
            assert not any(i.startswith("gpu_platform.adapters") for i in imports), file


def test_progress_rejects_invalid_values():
    with pytest.raises(ValueError):
        Progress(uuid4(), uuid4(), 1, 10, 5)
