"""Exact historical schema067 -> 068, fresh /tmp DB only."""

from types import SimpleNamespace

import pytest
from gpu_platform.adapters.postgres.bootstrap import seed
from gpu_platform.adapters.postgres.database import migrate
from gpu_platform.entrypoints.restore_database_upgrade import (
    historical_database_snapshot,
    verify_upgraded_database,
)
from test_restore_database_audit import drop, private
from test_restore_database_upgrade import apply_migration, create_database, migrate_to_053


@pytest.fixture
def schema067(postgres):
    name, dsn = create_database(postgres, "incident_067_")
    try:
        migrate_to_053(dsn)
        for version in range(54, 68):
            apply_migration(dsn, version)
        seed(dsn, dict(alice="TEST-alice", bob="TEST-bob", operator="TEST-operator"), "local")
        yield SimpleNamespace(dsn=dsn)
    finally:
        drop(postgres, name)


def test_exact_067_upgrade_preserves_seeded_history_and_keeps_restore_quarantined(
    schema067, tmp_path
):
    credential = private(tmp_path / "source.dsn", schema067.dsn)
    snapshot = tmp_path / "source067.json"
    before = historical_database_snapshot(credential, snapshot, source_schema_version=67)
    migrate(schema067.dsn)
    result = verify_upgraded_database(credential, snapshot, before["snapshot_sha256"])
    assert result["historical_state_preserved"] and result["migrations_appended"] == 1
    assert result["restore_quarantined"] and not result["unknown_state_release_authorized"]
    migrate(schema067.dsn)
    assert verify_upgraded_database(credential, snapshot, before["snapshot_sha256"]) == result
