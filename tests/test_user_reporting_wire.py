"""Untrusted SDK stdout boundaries independent of PostgreSQL or Kubernetes."""

import io
import json
from uuid import uuid4

import pytest
from gpu_platform_sdk.user_reporting import MARKER, Reporter, frames


@pytest.mark.parametrize(
    "fault",
    ["boolean-seal", "seal-identity", "after-seal", "report-gap", "oversize", "foreign-profile"],
)
def test_malformed_user_stream_is_never_complete(fault):
    stream = io.StringIO()
    reporter = Reporter(str(uuid4()), 0, str(uuid4()), stream=stream)
    reporter.report(1, None)
    reporter.close()
    values = [
        json.loads(line[len(MARKER) :])
        for line in stream.getvalue().splitlines()
        if line.startswith(MARKER)
    ]
    if fault == "boolean-seal":
        values[1]["complete"]["final_seq"] = True
    elif fault == "seal-identity":
        values[1]["complete"]["producer_id"] = str(uuid4())
    elif fault == "after-seal":
        values.append(values[0])
    elif fault == "report-gap":
        values[0]["report"]["seq"] = 2
    elif fault == "oversize":
        values[0]["report"]["phase"] = "x" * 2048
    else:
        values[0]["profile"] = "ddp-report-v2"
    text = "\n".join(MARKER + json.dumps(value) for value in values)
    with pytest.raises(ValueError):
        frames(text, reporter.identity["attempt_id"], reporter.pod_uid, 0)


@pytest.mark.parametrize(
    "env,value", [("LOCAL_RANK", "1"), ("GPU_PLATFORM_REPORT_PROFILE", "pod-log-v1")]
)
def test_only_supported_node_leader_may_construct_reporter(monkeypatch, env, value):
    monkeypatch.setenv(env, value)
    with pytest.raises(ValueError):
        Reporter(str(uuid4()), 0, str(uuid4()))
