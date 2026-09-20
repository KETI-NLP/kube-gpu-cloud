"""Native deadline precedence, peer shutdown, and durable release barriers."""

from uuid import uuid4

import pytest
from gpu_platform_agent.user_training_jobs import UserTrainingJobs
from test_user_training_jobs import command, open_journal, state
from test_user_training_jobs import training as training


def finish(api, *, deadline=False):
    api.finish(False)
    if deadline:
        api.job["status"]["conditions"][0]["reason"] = "DeadlineExceeded"


@pytest.mark.parametrize("rank", [0, 1])
@pytest.mark.parametrize("first", ["TimedOut", "Failed"])
def test_first_rank_cause_survives_peer_deadline_and_restart(training, rank, first):
    bundle = training[0]
    now, api = bundle[3:5]
    attempt = uuid4()
    with open_journal(training) as journal:
        journal.apply(command(training, attempt))
        finish(api.apis[rank], deadline=first == "TimedOut")
        now[0] += 2000
        reply = journal.reconcile(str(attempt))["result"]
        assert not reply["release_verified"] and reply["outcome"] is None
        assert state(journal)["training_stop_cause"] == first
        assert api.apis[1 - rank].job["spec"]["activeDeadlineSeconds"] == 1
    # New process reads the same durable cause, including a later peer native timeout.
    with open_journal(training) as journal:
        finish(api.apis[1 - rank], deadline=True)
        now[0] += 2000
        reply = journal.reconcile(str(attempt))["result"]
        assert reply["release_verified"]
        assert reply["stop_reason"] == ("TimedOut" if first == "TimedOut" else None)
        assert reply["outcome"] == (None if first == "TimedOut" else "Failed")
        for _ in range(2):
            assert journal.reconcile(str(attempt))["result"] == reply


def test_explicit_cancel_never_becomes_natural_failed(training):
    now, api = training[0][3:5]
    attempt = uuid4()
    with open_journal(training) as journal:
        journal.apply(command(training, attempt))
        journal.apply(command(training, attempt, "Stop", 2))
        for rank in api.apis:
            finish(rank, deadline=True)
        now[0] += 2000
        reply = journal.reconcile(str(attempt))["result"]
        assert reply["desired"] == "Cancel" and reply["release_verified"]
        assert reply["outcome"] is None


@pytest.mark.parametrize("cause", ["Failed", "TimedOut", "StartWindowExpired"])
def test_partial_aggregate_does_not_publish_old_terminal_outcome(cause):
    value = {
        "ranks": [
            {
                "allocations": [],
                "pod_uids": [],
                "release_verified": True,
                "stop_reason": None,
                "outcome": "Succeeded",
            }
        ],
        "outcome": "Failed",
        "stop_reason": None,
        "desired": "Run",
        "training_stop_cause": cause,
    }
    UserTrainingJobs.aggregate(value, verified=False)
    assert not value["release_verified"] and value["outcome"] is None
