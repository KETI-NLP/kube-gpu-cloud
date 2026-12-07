"""Validation workload protocol only; does not exercise CUDA or platform authority."""

import json

import pytest

from scripts import pilot_user_lws_program as app


def test_two_partial_completion_has_bounded_openai_shape_without_prompt_echo():
    value = app.request_body(b'{"prompt":"private verification prompt","max_tokens":8}')
    result = app.completion(value, [3.5, 5.5])
    assert result["choices"][0]["text"] == "two-rank-gpu-result=9.0"
    assert result["usage"] == {"prompt_tokens": 3, "completion_tokens": 1, "total_tokens": 4}
    assert "private" not in json.dumps(result)


@pytest.mark.parametrize(
    "value",
    [
        [],
        {},
        {"prompt": "x", "max_tokens": True},
        {"prompt": "x", "max_tokens": 0},
        {"prompt": "x", "max_tokens": 33},
        {"prompt": 1, "max_tokens": 1},
        {"prompt": "x", "max_tokens": 1, "stream": True},
        {"prompt": "x", "max_tokens": 1, "credential": "private"},
        {"prompt": "x" * 1025, "max_tokens": 1},
    ],
)
def test_invalid_or_unbounded_requests_rejected(value):
    with pytest.raises(ValueError):
        app.request_body(json.dumps(value).encode())


@pytest.mark.parametrize(
    "parts", [[3.5], [3.5, 5], [True, 5.5], [float("nan"), 5.5], [float("inf"), 5.5], [3.5, -1.0]]
)
def test_absent_or_invalid_rank_partial_cannot_mint_a_completion(parts):
    with pytest.raises(ValueError):
        app.completion({"prompt": "x"}, parts)


def test_wire_body_bound_is_checked_before_json_decode():
    with pytest.raises(ValueError):
        app.request_body(b" " * (app.MAX_BODY + 1))


def test_worker_can_register_after_slow_leader_allocation(monkeypatch):
    from unittest.mock import Mock

    stopped = Mock()
    stopped.is_set.return_value = False
    post = Mock(side_effect=[ConnectionRefusedError()] * 45 + [{"registered": True}])
    monkeypatch.setattr(app, "post", post)
    app.register_worker("leader", stopped)
    assert post.call_count == 46
    assert stopped.wait.call_count == 45
