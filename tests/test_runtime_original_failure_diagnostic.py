"""Real local exceptions/pipes; TEST failures are never native authority."""

import json
import time

import pytest
from test_runtime_original_installer_port import factory as factory

from scripts.runtime_original_installer_port import OriginalInstallerOperationRejected
from scripts.runtime_original_native_frame import (
    FAILURE_PROFILE,
    failure_diagnostic,
    validate_failure_diagnostic,
)


def diagnostic():
    return dict(
        profile=FAILURE_PROFILE,
        error_type="ValueError",
        locations=[dict(component="member-resolution", line=42)],
        authority=False,
    )


def test_hidden_context_reports_only_fixed_components_lines_and_no_private_data():
    secret = "TEST-private-token-and-request-secret-never-export"
    try:
        try:
            exec(
                compile(
                    "raise ValueError(secret)",
                    "/TEST/private-path/runtime_member_resolution.py",
                    "exec",
                ),
                {"secret": secret},
            )
        except ValueError:
            raise RuntimeError(secret + "-wrapper") from None
    except RuntimeError as error:
        result = failure_diagnostic(error)
    assert result["error_type"] == "RuntimeError"
    assert result["locations"] == [dict(component="member-resolution", line=1)]
    assert not result["authority"]
    wire = json.dumps(result)
    assert all(
        value not in wire
        for value in (secret, "private-path", "raise ValueError", "secret", "request")
    )


def test_unknown_filename_and_exception_name_are_not_reflected():
    private = "TEST_SECRET_CLASS"
    exception = type(private, (Exception,), {})
    try:
        exec(
            compile("raise exception('TEST-private-body')", "/TEST/secret-filename.py", "exec"),
            {"exception": exception},
        )
    except exception as error:
        result = failure_diagnostic(error)
    assert result == dict(
        profile=FAILURE_PROFILE, error_type="OtherError", locations=[], authority=False
    )


@pytest.mark.parametrize(
    ("filename", "component"),
    [
        ("<official-original-native-frame>", "frame"),
        ("<committed-first-driver573>", "first-driver"),
    ],
)
def test_actual_embedded_code_tags_map_to_fixed_public_components(filename, component):
    try:
        exec(compile("raise AssertionError('TEST-private-body')", filename, "exec"), {})
    except AssertionError as error:
        value = failure_diagnostic(error)
    assert value["error_type"] == "AssertionError"
    assert value["locations"] == [dict(component=component, line=1)]
    assert filename not in json.dumps(value) and "TEST-private-body" not in json.dumps(value)


def test_cycle_deep_stack_and_broken_exception_cannot_expand_or_suppress_reply():
    try:
        exec(
            compile(
                "def recurse(n):\n if n:recurse(n-1)\n else:raise ValueError('TEST-secret')\nrecurse(100)",
                "runtime_member_resolution.py",
                "exec",
            ),
            {},
        )
    except ValueError as error:
        error.__cause__ = error
        value = failure_diagnostic(error)
    assert 0 < len(value["locations"]) <= 12 and len(json.dumps(value)) < 4096

    class Broken(Exception):
        def __getattribute__(self, name):
            if name == "__traceback__":
                raise RuntimeError("TEST-private-property")
            return super().__getattribute__(name)

    assert failure_diagnostic(Broken()) == dict(
        profile=FAILURE_PROFILE, error_type="OtherError", locations=[], authority=False
    )


@pytest.mark.parametrize(
    "fault",
    ["extra", "authority", "type", "component", "boolean-line", "large-line", "many", "profile"],
)
def test_diagnostic_wire_rejects_unbounded_private_or_authority_fields(fault):
    value = diagnostic()
    if fault == "extra":
        value["message"] = "TEST-private"
    elif fault == "authority":
        value["authority"] = True
    elif fault == "type":
        value["error_type"] = ["ValueError"]
    elif fault == "component":
        value["locations"][0]["component"] = "TEST-private-path"
    elif fault == "boolean-line":
        value["locations"][0]["line"] = True
    elif fault == "large-line":
        value["locations"][0]["line"] = 20001
    elif fault == "many":
        value["locations"] *= 13
    else:
        value["profile"] = "TEST-foreign"
    with pytest.raises(ValueError):
        validate_failure_diagnostic(value)


def test_failed_original_bind_retains_validated_metadata_and_cannot_resend(factory, monkeypatch):
    port, child = factory("failed")
    original = port._line

    def line():
        return original() | dict(failure_diagnostic=diagnostic())

    monkeypatch.setattr(port, "_line", line)
    pin = port._policy()
    with pytest.raises(OriginalInstallerOperationRejected) as caught:
        port.bind({"TEST-member": True})
    error = caught.value
    assert error.operation == "bind" and error.diagnostic == diagnostic()
    changed = error.diagnostic
    changed["locations"].clear()
    assert error.diagnostic == diagnostic() and port._policy() == pin and child.poll() is None
    assert port.pending is None and not port.transport_rejected and port.effects == {"bind"}
    with pytest.raises(ValueError):
        port.bind({"TEST-member": True})


def test_legacy_failed_reply_does_not_invent_a_cause(factory):
    port, _ = factory("failed")
    with pytest.raises(OriginalInstallerOperationRejected) as caught:
        port.current()
    assert caught.value.diagnostic is None and port.pending is None


@pytest.mark.parametrize("success", [False, True])
def test_malformed_or_success_attached_diagnostic_keeps_same_pending_unknown(
    factory, monkeypatch, success
):
    port, _ = factory("normal" if success else "failed")
    original = port._line

    def line():
        value = diagnostic()
        if not success:
            value["raw"] = "TEST-private"
        return original() | dict(failure_diagnostic=value)

    monkeypatch.setattr(port, "_line", line)
    with pytest.raises(ValueError):
        port.current()
    assert port.transport_rejected and port.pending == "poll"


def test_timeout_observes_only_the_same_late_failed_reply(factory, monkeypatch):
    port, child = factory("delay", timeout=0.02)
    original = port._line

    def line():
        answer = original()
        answer.update(failed=True, same_originals_retained=True, failure_diagnostic=diagnostic())
        return answer

    monkeypatch.setattr(port, "_line", line)
    with pytest.raises(TimeoutError):
        port.bind({"TEST-member": True})
    pin = port._policy()
    time.sleep(0.2)
    with pytest.raises(OriginalInstallerOperationRejected) as caught:
        port.receive_pending()
    assert caught.value.diagnostic == diagnostic() and port._policy() == pin
    assert child.poll() is None and port.pending is None and port.effects == {"bind"}
