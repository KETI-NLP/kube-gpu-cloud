"""Actual loopback TLS transport, using a synthetic engine and witness."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from gpu_platform.adapters.completion_backend import PinnedCompletionBackend
from gpu_platform.application.serving_invocations import ServingInvocationService
from gpu_platform.domain.models import Problem
from test_reader_provider_https import tls as tls
from test_serving_groups import group_row, prepared_group, worker
from test_serving_invocations import Engine, answer


def backend(tls):
    values = tls.values
    group = {
        "id": uuid4(),
        "lws_uid": uuid4(),
        "deadline": datetime.now(UTC) + timedelta(seconds=60),
    }
    engine = PinnedCompletionBackend(
        values["server"],
        values["ca_file"],
        values["ca_sha256"],
        values["token_file"],
        str(group["id"]),
        str(group["lws_uid"]),
        lambda g: {},
    )
    tls.snapshot = lambda path: answer()
    return engine, group


def complete(engine, group):
    return engine.complete(
        group, str(uuid4()), {"prompt": "test"}, datetime.now(UTC) + timedelta(seconds=5)
    )


def test_tls_single_fixed_request_with_dedicated_credential(tls, monkeypatch):
    monkeypatch.setenv("HTTPS_PROXY", "http://outside.invalid:1")
    monkeypatch.setenv("SSL_CERT_FILE", "/missing")
    engine, group = backend(tls)
    try:
        assert complete(engine, group) == answer()
        assert tls.calls == [("POST", "/v1/completions", "Bearer fixture-dedicated-reader-secret")]
        tls.token.chmod(0o644)
        with pytest.raises(ValueError, match="private"):
            complete(engine, group)
        assert len(tls.calls) == 1
    finally:
        engine.close()


def test_service_to_real_tls_engine_and_durable_replay(h, tls):
    row, binding, _ = prepared_group(h)
    w, _ = worker(h, binding)
    assert w.once()
    group = group_row(h, row)
    values = tls.values
    backend = PinnedCompletionBackend(
        values["server"],
        values["ca_file"],
        values["ca_sha256"],
        values["token_file"],
        str(group["id"]),
        str(group["lws_uid"]),
        Engine().witness,
    )
    tls.snapshot = lambda path: answer()
    try:
        manager = ServingInvocationService(h.db.uow, backend)
        value = manager.complete(h.token, row["id"], {"prompt": "test"}, "tls-once")
        assert value["state"] == "Succeeded"
        assert manager.complete(h.token, row["id"], {"prompt": "test"}, "tls-once") == value
        assert len(tls.calls) == 1
    finally:
        backend.close()


@pytest.mark.parametrize(
    "fault",
    ["redirect", "denied", "invalid-json", "array", "large", "chunked-large", "gzip", "html"],
)
def test_tls_untrusted_response_is_not_retried(tls, fault):
    engine, group = backend(tls)
    try:
        tls.fault = fault
        with pytest.raises((Problem, ValueError)):
            complete(engine, group)
        assert len(tls.calls) == 1
    finally:
        engine.close()


@pytest.mark.parametrize("fault", ["group", "lws", "expired", "long", "input"])
def test_identity_deadline_and_input_rejected_before_io(tls, fault):
    engine, group = backend(tls)
    deadline = datetime.now(UTC) + timedelta(seconds=5)
    body = {"prompt": "test"}
    if fault in {"group", "lws"}:
        group["id" if fault == "group" else "lws_uid"] = uuid4()
    elif fault == "input":
        body["url"] = "https://outside.invalid/"
    else:
        deadline += timedelta(seconds=-10 if fault == "expired" else 31)
    try:
        with pytest.raises((Problem, ValueError)):
            engine.complete(group, str(uuid4()), body, deadline)
        assert not tls.calls
    finally:
        engine.close()
