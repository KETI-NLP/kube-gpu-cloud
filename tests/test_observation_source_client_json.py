"""Source head/receipt transport must reject ambiguous JSON before outbox ACK."""

import httpx
import pytest
from gpu_platform_client.observations import ObservationSourceClient


@pytest.mark.parametrize(
    "raw",
    [
        b'{"items":[],"items":[{}]}',
        b'{"items":[{"sequence":1,"sequence":2}]}',
        b'{"items":[{"sequence":NaN}]}',
        b'{"items":[{"sequence":1e999}]}',
        b'{"items":\xff}',
        b'{"items":',
        pytest.param(b'{"items":[]}' + b" " * 131072, id="oversized"),
    ],
)
def test_source_client_rejects_ambiguous_or_oversized_head(raw):
    transport = httpx.MockTransport(lambda request: httpx.Response(200, content=raw))
    source = ObservationSourceClient("https://source.example", "test-token", transport=transport)
    try:
        with pytest.raises(ValueError):
            source.list_sessions()
    finally:
        source.close()


def test_source_client_valid_head_and_missing_receipt():
    def reply(request):
        if request.url.path.endswith("/receipts/1"):
            return httpx.Response(404, json={"error": {"code": "Missing"}})
        return httpx.Response(200, content=b'{"items":[]}')

    source = ObservationSourceClient(
        "https://source.example", "test-token", transport=httpx.MockTransport(reply)
    )
    try:
        assert source.list_sessions() == {"items": []}
        assert source.get_receipt("session", 1) is None
    finally:
        source.close()
