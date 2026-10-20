"""TEST-only resolver inputs: no /proc addresses or kernel access."""

from io import StringIO

import pytest
from gpu_platform_agent import rm_client_context_capture as capture
from gpu_platform_agent import runtime_rm_history_capture as history
from gpu_platform_evidence.runtime_gsp_diagnostic import CLIENT_CONTEXT_MODE, frame_sizes


def resolve(monkeypatch, lines, current=lambda: None):
    monkeypatch.setattr(capture.Path, "open", lambda self: StringIO(lines))
    return capture.resolve(current)


def test_exact_public_callsite_return_addresses_private_only(monkeypatch):
    assert resolve(
        monkeypatch,
        "ffff000050000000 t rmclientConstruct_IMPL [nvidia]\n",
    ) == (0xFFFF000050000084, 0xFFFF0000500000A4)


@pytest.mark.parametrize(
    "lines",
    [
        "",
        "ffff000050000000 t rmclientConstruct_IMPL.isra.0 [nvidia]\n",
        "ffff000050000000 t rmclientConstruct_IMPL [foreign]\n",
        "0000000000000000 t rmclientConstruct_IMPL [nvidia]\n",
        "ffff000050000001 t rmclientConstruct_IMPL [nvidia]\n",
        "ffff000050000000 d rmclientConstruct_IMPL [nvidia]\n",
        "ffff000050000000 t rmclientConstruct_IMPL\n",
        "ffff000050000000 t rmclientConstruct_IMPL [nvidia] trailing\n",
        "ffff000050000000 t rmclientConstruct_IMPL [nvidia]\n" * 2,
        "ffff00005000000G t rmclientConstruct_IMPL [nvidia]\n",
    ],
)
def test_no_missing_hidden_foreign_duplicate_or_guessed_symbol(monkeypatch, lines):
    with pytest.raises(ValueError):
        resolve(monkeypatch, lines)


@pytest.mark.parametrize("values", [(1,), (None, 1)])
def test_current_rechecked_before_and_after_resolution(monkeypatch, values):
    values = iter(values)
    with pytest.raises(ValueError):
        resolve(
            monkeypatch,
            "ffff000050000000 t rmclientConstruct_IMPL [nvidia]\n",
            lambda: next(values),
        )


def test_explicit_profile_uses_exact_native_capacity_without_Raw_growth():
    assert history.PROFILES[history.CLIENT_CONTEXT_PROFILE] == CLIENT_CONTEXT_MODE
    assert capture._ClientContextCapture.MODE == CLIENT_CONTEXT_MODE
    assert capture._ClientContextNative.ACTIVE_RECORD_BYTES == 128
    assert len(frame_sizes(CLIENT_CONTEXT_MODE)) == 24
    assert sum(frame_sizes(CLIENT_CONTEXT_MODE)) == 256528
