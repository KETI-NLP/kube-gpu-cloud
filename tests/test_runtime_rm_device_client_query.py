"""TEST public GET_PIDS scope/echo; no real GPU coverage or physical authority."""

import os

import pytest
from gpu_platform_agent import runtime_rm_client_probe as module


def test_original_wrapper_still_sends_only_the_supported_fixed_Subdevice_request():
    session = module._Session(-1, lambda: None)
    calls = []

    def get(obj, command, body):
        calls.append((obj, command, body.id_type, body.id, body.count))
        assert all(pid == 0 for pid in body.pids)
        body.count = 1
        body.pids[0] = os.getpid()

    session.get = get
    assert session.pids() == [os.getpid()]
    assert calls == [(0x1002, 0x2080018D, 0, 0x2080, 950)]


@pytest.mark.parametrize(
    "fault",
    [
        "Device",
        "memory",
        "channel",
        "kind",
        "empty",
        "partial",
        "overflow",
        "dirty-first",
        "dirty-last",
    ],
)
def test_low_level_GET_rejects_unqualified_or_partial_request_before_current_and_ioctl(
    fault, monkeypatch
):
    session = module._Session(-1, lambda: pytest.fail("invalid request reached current IO"))
    session.root = 1
    monkeypatch.setattr(
        module, "_ioctl", lambda *args: pytest.fail("invalid request reached ioctl")
    )
    body = module.Pids(0, 0x2080, 950)
    if fault in {"Device", "memory", "channel"}:
        body.id = {"Device": 0x80, "memory": 0x3E, "channel": 0xC56F}[fault]
    elif fault == "kind":
        body.id_type = 1
    elif fault in {"empty", "partial", "overflow"}:
        body.count = {"empty": 0, "partial": 949, "overflow": 951}[fault]
    else:
        body.pids[0 if fault == "dirty-first" else 949] = os.getpid()
    with pytest.raises(ValueError, match="RMClientProbeRejected"):
        session.get(0x1002, 0x2080018D, body)


def test_fixed_request_retains_original_current_bracketing_and_ioctl_echo(monkeypatch):
    events = []
    session = module._Session(-1, lambda: events.append("current"))
    session.root = 1

    def ioctl(fd, number, value):
        assert fd == -1 and number == 0x2A and value.cmd == 0x2080018D
        body = module.Pids.from_address(value.params)
        assert (body.id_type, body.id, body.count) == (0, 0x2080, 950)
        body.count = 1
        body.pids[0] = os.getpid()
        events.append("ioctl")

    monkeypatch.setattr(module, "_ioctl", ioctl)
    assert session.pids() == [os.getpid()]
    assert events == ["current", "ioctl", "current"]


@pytest.mark.parametrize(
    "fault",
    [
        "class",
        "kind",
        "empty",
        "saturated",
        "overflow",
        "duplicate",
        "zero",
        "missing-self",
        "high-pid",
    ],
)
def test_incomplete_or_relabelled_reply_never_becomes_success_or_other_class(fault):
    session = module._Session(-1, lambda: None)
    calls = []

    def get(obj, command, body):
        calls.append(body.id)
        body.count = 1
        body.pids[0] = os.getpid()
        if fault == "class":
            body.id = 0x80
        elif fault == "kind":
            body.id_type = 1
        elif fault in {"empty", "saturated", "overflow"}:
            body.count = {"empty": 0, "saturated": 950, "overflow": 951}[fault]
        elif fault == "duplicate":
            body.count = 2
            body.pids[1] = os.getpid()
        elif fault == "zero":
            body.count = 2
            body.pids[1] = 0
        elif fault == "missing-self":
            body.pids[0] = 1 if os.getpid() != 1 else 2
        else:
            body.count = 2
            body.pids[1] = 2**31

    session.get = get
    with pytest.raises(ValueError, match="RMClientProbeRejected"):
        session.pids()
    assert calls == [0x2080]


def test_current_loss_precedes_original_ioctl(monkeypatch):
    def current():
        raise OSError("TEST-current-lost")

    session = module._Session(-1, current)
    session.root = 1
    monkeypatch.setattr(module, "_ioctl", lambda *args: pytest.fail("lost current reached ioctl"))
    with pytest.raises(OSError, match="TEST-current-lost"):
        session.pids()


def test_uncertain_GET_is_not_retried_or_replaced_with_other_class():
    session = module._Session(-1, lambda: None)
    calls = []

    def get(obj, command, body):
        calls.append(body.id)
        raise OSError("TEST-response-lost")

    session.get = get
    with pytest.raises(OSError, match="TEST-response-lost"):
        session.pids()
    assert calls == [0x2080]


def test_unsupported_Device_selection_is_not_a_public_probe_option():
    session = module._Session(-1, lambda: pytest.fail("unsupported option reached IO"))
    with pytest.raises(TypeError):
        session.pids(query_class=0x80)
