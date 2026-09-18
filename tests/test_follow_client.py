import json

import httpx
import pytest
from gpu_platform_client.client import ApiError, Client
from gpu_platform_client.follow import decode


def frames():
    return [
        {
            "version": 1,
            "type": "snapshot",
            "sequence": 0,
            "resource": "pods",
            "items": [],
            "live_observation": True,
        },
        {
            "version": 1,
            "type": "end",
            "sequence": 1,
            "resource": "pods",
            "reason": "DurationReached",
        },
    ]


def encoded(values):
    return b"".join(json.dumps(v).encode() + b"\n" for v in values)


def test_decoder_accepts_split_utf8_and_coalesced_frames():
    data = encoded(frames())
    assert list(decode([bytes([v]) for v in data], "pods")) == frames()
    assert list(decode([data], "pods")) == frames()


@pytest.mark.parametrize(
    "fault",
    [
        "eof",
        "partial",
        "scope",
        "sequence",
        "after-end",
        "oversize",
        "type",
        "end-first",
        "version-bool",
    ],
)
def test_decoder_rejects_incomplete_or_unbounded_response(fault):
    values = frames()
    if fault == "eof":
        values.pop()
    elif fault == "version-bool":
        values[0]["version"] = True
    elif fault == "scope":
        values[0]["resource"] = "jobs"
    elif fault == "sequence":
        values[0]["sequence"] = True
    elif fault == "after-end":
        values.append(values[0])
    elif fault == "type":
        values[0]["items"] = {}
    elif fault == "end-first":
        values = [{**values[1], "sequence": 0}]
    data = encoded(values)
    if fault == "partial":
        data = data[:-1]
    elif fault == "oversize":
        data = b"a" * 65537
    with pytest.raises(ValueError):
        list(decode([data], "pods"))


@pytest.mark.parametrize("broken", [False, True])
def test_client_issues_once_and_never_reconnects_or_sends_login_to_reader(broken):
    requests = []

    def handle(request):
        requests.append(request)
        if request.method == "POST":
            assert request.headers["Authorization"] == "Bearer login"
            return httpx.Response(200, json={"token": "cluster-secret"})
        assert request.headers["Authorization"] == "Bearer cluster-secret"
        assert request.headers["Accept-Encoding"] == "identity"

        class Body(httpx.SyncByteStream):
            def __iter__(self):
                yield encoded(frames()[:1] if broken else frames())

        return httpx.Response(200, stream=Body(), headers={"Content-Type": "application/x-ndjson"})

    with Client("https://localhost", "login", transport=httpx.MockTransport(handle)) as c:
        if broken:
            with pytest.raises(ApiError, match="StreamInterrupted"):
                list(c.follow_cluster_objects("lease", "attempt", "pods", 1))
        else:
            assert list(c.follow_cluster_objects("lease", "attempt", "pods", 1)) == frames()
    assert len(requests) == 2
