"""A benign local schema probe stays fail-closed and leaves no persistent database."""

from scripts.probe_nri_s1_sqlite_boundary import probe


def test_benign_fts5_schema_rejected_without_mutating_database():
    result = probe()
    assert result["trusted_schema"] == 0
    assert result["benign_fts5_table_created"] is True
    assert result["reopen_rejected"] == "OutboxSchemaChanged"
    assert result["rejected_db_bytes_unchanged"] is True
    assert result["temporary_database_removed"] is True
    assert result["allocation_or_release_authority"] is False
