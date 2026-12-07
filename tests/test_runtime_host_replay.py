import json
from subprocess import CompletedProcess

import pytest

from scripts.check_runtime_host_replay import observe
from scripts.runtime_host_relay_client import S1_PENDING


def replies(*values):
    replies = iter(values)

    def run(command, **kwargs):
        assert command == ["client", "--read-s1"]
        code, raw = next(replies)
        return CompletedProcess(command, code, stdout=raw)

    return run


def test_pending_frame_is_not_accepted_as_an_original():
    assert observe(["client"], run=replies((S1_PENDING, b""))) == {"state": "pending"}


def test_duplicate_requires_exact_bytes_even_if_json_is_equivalent():
    raw = json.dumps({"event": "NativeExecutionBootstrapRetained"}).encode()
    assert observe(["client"], run=replies((0, raw), (0, raw)))["state"] == "replayed"
    with pytest.raises(ValueError):
        observe(["client"], run=replies((0, raw), (0, raw + b"\n")))
    with pytest.raises(ValueError):
        observe(["client"], run=replies((0, raw), (S1_PENDING, b"")))


def test_connection_error_is_not_pending():
    with pytest.raises(ValueError):
        observe(["client"], run=replies((1, b"")))
