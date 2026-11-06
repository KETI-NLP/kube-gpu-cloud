"""Bounded real-size HTTP; signed host/CUDA facts remain TEST fixtures."""

# ruff: noqa: F811
import asyncio
import base64
import copy
import hashlib
import json

import pytest
from gpu_platform.transport.api import BodyLimit
from gpu_platform_evidence import canonical, digest
from test_incident_pre_native_api import sample as sample
from test_incident_pre_native_resolution import append_qualification, original_bytes
from test_serving_incidents import accounting
from test_serving_incidents import incident_case as incident_case
from test_user_serving_routes import route_case as route_case


@pytest.fixture
def originals():
    return []


@pytest.fixture
def original_custody_factory(originals, tmp_path):
    def prepare(custody, target):
        for node in custody["nodes"]:
            directory = tmp_path / node["native_attempt_id"]
            directory.mkdir(mode=0o700)
            proof = original_bytes(node, target, directory)
            ready = json.loads(base64.b64decode(proof["ready_base64"]))
            # Real v4 startup includes considerably more metadata than the
            # minimal TEST template. Hash/sign the larger TEST ORIGINAL before
            # custody is retained; never pad or re-sign an actual source record.
            ready["originals"]["TEST_original_metadata_padding"] = "x" * 24000
            ready["originals_sha256"] = digest(ready["originals"])
            raw = canonical(ready)
            assert len(raw) < 65536
            node["bootstrap_ready_sha256"] = hashlib.sha256(raw).hexdigest()
            proof["ready_base64"] = base64.b64encode(raw).decode()
            originals.append(proof)

    return prepare


def test_large_qualified_HTTP_retention_keeps_auth_validation_and_idempotency(h, sample, originals):
    f = sample
    body = dict(
        journals=[
            append_qualification(j, k, p)
            for j, k, p in zip(f.journals, f.keys, originals, strict=True)
        ],
        reason="TEST complete original metadata at production-scale request size",
    )
    assert 65536 < len(canonical(body)) < 266240
    headers = {
        "Authorization": "Bearer " + h.operator,
        "If-Match": f'"{f.revision}"',
        "Idempotency-Key": "large-qualified",
    }
    before = accounting(h)
    unsigned = h.client.post(f.path, json=body)
    assert unsigned.status_code == 401
    damaged = copy.deepcopy(body)
    damaged["journals"][0]["records"][3]["body"]["payload"]["ready_base64"] = "eA=="
    invalid = h.client.post(
        f.path, json=damaged, headers=dict(headers, **{"Idempotency-Key": "damaged"})
    )
    assert invalid.status_code == 409
    assert accounting(h) == before and f.manager.read(h.operator, f.row["id"])["probe"] is None
    answer = h.client.post(f.path, json=body, headers=headers)
    assert answer.status_code == 200, answer.text
    assert answer.headers["cache-control"] == "no-store"
    assert answer.json()["journals"] == body["journals"]
    assert not answer.json()["device_reaccepted"] and not answer.json()["settlement_approved"]
    assert h.client.post(f.path, json=body, headers=headers).json() == answer.json()
    assert accounting(h) == before


def exchange(path, raw, *, method="POST", chunks=1, disconnect=False, limit=None, opt_in=True):
    sent, received = [], []
    messages = []
    width = max(1, (len(raw) + chunks - 1) // chunks)
    for offset in range(0, len(raw), width):
        part = raw[offset : offset + width]
        messages.append(dict(type="http.request", body=part, more_body=offset + width < len(raw)))
    if disconnect:
        messages = [
            dict(type="http.request", body=raw, more_body=True),
            dict(type="http.disconnect"),
        ]

    async def receive():
        return messages.pop(0)

    async def send(message):
        sent.append(message)

    async def app(scope, receive, send):
        while True:
            message = await receive()
            received.append(message["body"])
            if not message.get("more_body", False):
                break
        await send(dict(type="http.response.start", status=200, headers=[]))
        await send(dict(type="http.response.body", body=b"ok"))

    from gpu_platform_contracts.incident_pre_native import MAX_REQUEST_BYTES

    options = dict(incident_pre_native_limit=MAX_REQUEST_BYTES) if opt_in else {}
    if limit is not None:
        options["limit"] = limit
    middleware = BodyLimit(app, **options)
    scope = dict(type="http", path=path, method=method, headers=[(b"content-length", b"1")])
    asyncio.run(middleware(scope, receive, send))
    status = next((m["status"] for m in sent if m["type"] == "http.response.start"), None)
    return status, b"".join(received), sent


PATH = "/api/v1/user-serving-deployments/11111111-1111-4111-8111-111111111111/incident/pre-native-probe"


def document(size):
    return b'{"x":"' + b"x" * (size - 8) + b'"}'


@pytest.mark.parametrize("chunks", [1, 2, 7])
@pytest.mark.parametrize("size", [65537, 266240])
def test_only_exact_retention_route_accepts_bounded_streamed_json(size, chunks):
    raw = document(size)
    status, received, _ = exchange(PATH, raw, chunks=chunks)
    assert status == 200 and received == raw


@pytest.mark.parametrize("chunks", [1, 2, 7])
def test_stream_overflow_is_rejected_without_calling_application(chunks):
    status, received, _ = exchange(PATH, document(266241), chunks=chunks)
    assert status == 413 and not received


@pytest.mark.parametrize(
    "path,method",
    [
        (PATH, "GET"),
        (PATH, "PUT"),
        (PATH + ":review", "POST"),
        (PATH + ":delegate-source-read", "POST"),
        (PATH + "/", "POST"),
        (PATH.replace("/incident/", "//incident/"), "POST"),
        (PATH.replace(PATH.split("/")[4], "not-a-uuid"), "POST"),
        ("/api/v1/workloads", "POST"),
        ("/api/v1/user-workloads", "POST"),
    ],
)
def test_other_routes_and_methods_keep_original_64KiB_cap(path, method):
    status, received, _ = exchange(path, document(65537), method=method)
    assert status == 413 and not received


@pytest.mark.parametrize("raw", [b'{"x":1,"x":2}', b'{"x":NaN}', b'{"x":1e999}', b"[]"])
def test_strict_JSON_validation_still_applies(raw):
    status, received, _ = exchange(PATH, raw)
    assert status == 422 and not received


def test_disconnected_request_is_not_forwarded():
    status, received, _ = exchange(PATH, b"{}", disconnect=True)
    assert status is None and not received


def test_default_middleware_does_not_implicitly_raise_custom_global_cap():
    # The exception is configured explicitly only by the product application.
    status, received, _ = exchange(PATH, document(16), limit=8, opt_in=False)
    assert status == 413 and not received
