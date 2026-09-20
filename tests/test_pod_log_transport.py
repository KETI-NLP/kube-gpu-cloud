"""Actual local TLS log provider and strict content envelope decoder."""

# ruff: noqa: F811
import asyncio
import json

import pytest
from gpu_platform.adapters.object_provider import KubernetesObjectProvider, ProviderConfig
from gpu_platform.adapters.pod_logs import log_chunks
from gpu_platform.domain.models import Problem
from gpu_platform_client.logs import decode
from test_reader_provider_https import tls  # noqa: F401


def provider(tls):
    tls.values["contract"] = "restricted-log-v1"
    return KubernetesObjectProvider(ProviderConfig.load(tls.values))


@pytest.mark.parametrize("container", ["cpu", "workload"])
def test_dedicated_tls_log_identity_permissions_and_bounded_path(tls, container):
    logger = provider(tls)
    proof = logger.verify()
    assert proof["permission_checks"] == 23 and logger.account_name == "access-logger"
    tls.log_raw = b"cpu-smoke\n"

    async def read():
        return b"".join([v async for v in log_chunks(logger, "pod-name", container, False, 100)])

    assert asyncio.run(read()) == tls.log_raw
    assert tls.log_accept == "*/*"
    path = tls.calls[-1][1]
    assert "/pods/pod-name/log?" in path and "previous=false" in path
    assert "insecureSkipTLSVerifyBackend=false" in path and "tailLines=100" in path


@pytest.mark.parametrize(
    "fault", ["too-large", "redirect", "html", "gzip", "wrong-identity", "overprivileged"]
)
def test_log_provider_rejects_unsafe_inputs(tls, fault):
    logger = provider(tls)
    if fault in {"wrong-identity", "overprivileged"}:
        tls.fault = "identity" if fault == "wrong-identity" else fault
        with pytest.raises(Problem):
            logger.verify()
        return
    tls.log_raw = b"x" * (262145 if fault == "too-large" else 1)
    tls.log_status = 302 if fault == "redirect" else 200
    tls.log_type = "text/html" if fault == "html" else "text/plain"
    tls.log_encoding = "gzip" if fault == "gzip" else "identity"

    async def read():
        return [v async for v in log_chunks(logger, "pod-name", "cpu", True, 100)]

    with pytest.raises(Problem):
        asyncio.run(read())


def test_summary_identity_cannot_open_log_path(tls):
    async def read():
        return [v async for v in log_chunks(tls.provider, "pod-name", "cpu", False, 100)]

    with pytest.raises(Problem, match="InvalidLogTarget"):
        asyncio.run(read())
    assert not tls.calls


@pytest.mark.parametrize(
    "fault",
    [
        "none",
        "missing-end",
        "scope",
        "sequence",
        "container",
        "container-shape",
        "reason-shape",
        "type",
        "version",
        "oversize",
        "tail",
    ],
)
def test_strict_log_decoder(fault):
    base = {"version": 1, "sequence": 0, "pod_uid": "pinned", "container": "cpu"}
    chunk = {**base, "type": "chunk", "text": "\x1b[31m안녕"}
    end = {**base, "sequence": 1, "type": "end", "reason": "SourceClosed"}
    if fault == "scope":
        chunk["pod_uid"] = "other"
    if fault == "sequence":
        chunk["sequence"] = True
    if fault == "container":
        end["container"] = "gpu"
    if fault == "container-shape":
        chunk["container"] = []
    if fault == "reason-shape":
        end["reason"] = {}
    if fault == "type":
        del chunk["type"]
    if fault == "version":
        chunk["version"] = True
    if fault == "oversize":
        chunk["text"] = "x" * 65536
    raw = (
        json.dumps(chunk) + "\n" + ("" if fault == "missing-end" else json.dumps(end) + "\n")
    ).encode()
    if fault == "tail":
        raw += b"partial"
    if fault == "none":
        assert list(decode([raw[:7], raw[7:]], "pinned"))[-1] == end
    else:
        with pytest.raises(ValueError):
            list(decode([raw], "pinned"))
