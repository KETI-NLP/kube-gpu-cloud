"""Real local SQLite interruption/reopen; no runtime or physical authority."""

import pytest
from gpu_platform_agent.journal import Journal, initialize
from test_agent_transport import command


@pytest.mark.parametrize("after_commit", [False, True])
@pytest.mark.parametrize("error_type", [RuntimeError, KeyboardInterrupt])
def test_commit_interruption_keeps_original_failure_and_durable_history(
    tmp_path, after_commit, error_type
):
    directory = tmp_path / "journal"
    identity = initialize(directory)
    prepared = command(identity)
    failure = error_type("TEST original commit interruption")
    statements = []

    with Journal(directory) as journal:
        connection = journal.c

        class InterruptedCommit:
            def __getattr__(self, name):
                return getattr(connection, name)

            def execute(self, statement, *args):
                statements.append(statement)
                if statement == "COMMIT":
                    if after_commit:
                        connection.execute(statement, *args)
                    raise failure
                return connection.execute(statement, *args)

        journal.c = InterruptedCommit()
        try:
            with pytest.raises(error_type) as caught:
                journal.apply(prepared)
            assert caught.value is failure
            assert statements.count("BEGIN IMMEDIATE") == statements.count("COMMIT") == 1
            assert statements.count("ROLLBACK") == (0 if after_commit else 1)
            assert not connection.in_transaction
            assert connection.execute("SELECT count(*) FROM commands").fetchone()[0] == int(
                after_commit
            )
            assert connection.execute("SELECT count(*) FROM executions").fetchone()[0] == int(
                after_commit
            )
            pending = journal.pending()
            assert len(pending) == int(after_commit)
            with pytest.raises(BlockingIOError):
                Journal(directory)
        finally:
            journal.c = connection

    with Journal(directory) as reopened:
        assert reopened.pending() == pending
        # Explicit caller redelivery after reopen, never automatic retry on failure.
        result = reopened.apply(prepared)
        assert result["result"]["allocations"] == []
        assert reopened.c.execute("SELECT count(*) FROM commands").fetchone()[0] == 1
        assert reopened.c.execute("SELECT count(*) FROM executions").fetchone()[0] == 1
