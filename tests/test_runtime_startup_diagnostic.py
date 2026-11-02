"""Diagnostic introspection only; no host/current/ownership positive fixture."""

import json
import runpy
from types import FunctionType, SimpleNamespace

import pytest
from gpu_platform_agent.runtime_gpu_host_runtime import OriginalGPUHostRuntime
from gpu_platform_agent.runtime_startup_diagnostic import failure_locations


def product_error():
    try:
        OriginalGPUHostRuntime._local(SimpleNamespace(pid=-1, private_secret="NOT_FOR_OUTPUT"))
    except Exception as error:
        return error
    raise AssertionError("TEST deny check expected")


def test_original_product_fault_without_message_filename_locals_or_caller_frame():
    error = product_error()
    value = failure_locations(error)
    assert len(value) == 1 and value[0]["component"] == "runtime:_local"
    assert type(value[0]["line"]) is int and value[0]["line"] > 0
    assert set(value[0]) == {"component", "line"}
    raw = json.dumps(value)
    assert not any(
        s in raw for s in ("NOT_FOR_OUTPUT", ".py", "/home/", "Rejected", "product_error")
    )


def test_wrapped_from_None_retains_original_deny_location_without_text():
    try:
        raise product_error()
    except Exception:
        try:
            raise ValueError("TEST secret credential/exception text") from None
        except Exception as wrapped:
            assert failure_locations(wrapped) == failure_locations(wrapped.__context__)
            assert "credential" not in json.dumps(failure_locations(wrapped))


@pytest.mark.parametrize("kind", ["none", "external", "self-cycle", "two-cycle", "long-context"])
def test_unknown_or_cyclic_or_oversized_exception_context_is_bounded(kind):
    if kind == "none":
        error = None
    elif kind == "external":
        try:
            raise ValueError("TEST private argument")
        except Exception as caught:
            error = caught
    else:
        error = product_error()
        if kind == "self-cycle":
            error.__context__ = error
        elif kind == "two-cycle":
            other = ValueError("TEST private")
            error.__context__, other.__context__ = other, error
        else:
            for _ in range(100):
                other = ValueError("TEST private")
                other.__context__ = error
                error = other
    value = failure_locations(error)
    assert len(value) <= 1 and "private" not in json.dumps(value)
    if kind in {"none", "external", "long-context"}:
        assert value == []


def test_hostile_exception_attribute_override_never_runs():
    class ExternalError(ValueError):
        def __getattribute__(self, name):
            if name in {"__context__", "__traceback__", "args"}:
                raise AssertionError("TEST caller attribute override must not run")
            return super().__getattribute__(name)

    error = ExternalError("TEST secret")
    error.__context__ = product_error()
    assert failure_locations(error)[0]["component"] == "runtime:_local"


def test_same_function_name_in_caller_code_is_not_product_provenance():
    def _local():
        raise ValueError("TEST private")

    try:
        _local()
    except Exception as error:
        assert failure_locations(error) == []


def test_equal_but_distinct_code_object_is_not_product_provenance():
    original = OriginalGPUHostRuntime._local
    copied = original.__code__.replace()
    assert copied == original.__code__ and copied is not original.__code__
    caller = FunctionType(copied, original.__globals__)
    try:
        caller(SimpleNamespace(pid=-1))
    except Exception as error:
        assert failure_locations(error) == []


@pytest.mark.parametrize(
    "delivery", ["fault", "introspection-error", "census-error", "census", "stderr-error"]
)
def test_CLI_diagnostic_failure_never_prevents_original_owned_abort(delivery, monkeypatch, capfd):
    from gpu_platform_agent import nri_s1_pilot_admission
    from gpu_platform_agent import runtime_gpu_host_runtime as runtime
    from gpu_platform_agent import runtime_startup_diagnostic as diagnostic

    value = dict(profile=runtime.BOOTSTRAP_STARTUP_PROFILE, execution=None)
    monkeypatch.setattr(nri_s1_pilot_admission, "_private_json", lambda *_: value)
    monkeypatch.setattr(runtime, "_startup_inputs", lambda _: (value, {}))
    monkeypatch.setattr(
        runtime,
        "_configured",
        lambda *_, **__: (SimpleNamespace(close=lambda: None), None, None, {}),
    )
    stopped = []

    class TESTRejectedRuntime:
        def __init__(self, *_, **__):
            self.startup_stage, self.execution = "admission", None
            self.process = SimpleNamespace(child=object())

        def start(self, **_):
            raise ValueError("TEST token/password must not be printable")

        def stop(self):
            stopped.append("original_owned_abort")

    def locations(_):
        if delivery == "introspection-error":
            raise RuntimeError("TEST private diagnostic problem")
        return [{"component": "runtime:_admission", "line": 1}]

    census = [{"component": "census:FD-cut", "line": 1, "error_kind": "missing-entry"}]

    def census_locations(_):
        if delivery == "census-error":
            raise RuntimeError("TEST private census diagnostic problem")
        return census if delivery == "census" else []

    original_write = runtime.os.write
    writes = []

    def write(fd, raw):
        writes.append(raw)
        if delivery == "stderr-error" and b"RuntimeGPUHostStartupDiagnostic" in raw:
            raise OSError("TEST private delivery failure")
        return original_write(fd, raw)

    monkeypatch.setattr(runtime, "OriginalGPUHostRuntime", TESTRejectedRuntime)
    monkeypatch.setattr(diagnostic, "failure_locations", locations)
    monkeypatch.setattr(diagnostic, "census_failure_locations", census_locations)
    monkeypatch.setattr(runtime.os, "write", write)
    assert runtime.main(["--serve-bootstrap", "/TEST/private-startup.json"]) == 1
    assert stopped == ["original_owned_abort"]
    rows = capfd.readouterr()
    assert not rows.out and "token/password" not in rows.err and "private" not in rows.err
    if delivery in {"fault", "census"}:
        row = json.loads(rows.err.splitlines()[0])
        assert row["fault_locations"] == [{"component": "runtime:_admission", "line": 1}]
        assert row["authority"] is False and row["stage"] == "admission"
        assert row.get("census_failure_locations", []) == (census if delivery == "census" else [])
    assert rows.err.endswith("RuntimeGPUHostStartupUnavailable\n")


@pytest.mark.parametrize("code", [0, 1])
def test_module_entry_uses_same_canonical_runtime_class_and_main(monkeypatch, code):
    from gpu_platform_agent import runtime_gpu_host_runtime as runtime

    original = runtime.OriginalGPUHostRuntime
    called = []

    def canonical_main():
        from gpu_platform_agent.runtime_gpu_host_runtime import OriginalGPUHostRuntime as current

        assert current is original
        called.append(current)
        return code

    monkeypatch.setattr(runtime, "main", canonical_main)
    with pytest.warns(RuntimeWarning, match="found in sys.modules"):
        with pytest.raises(SystemExit) as result:
            runpy.run_module(runtime.__name__, run_name="__main__", alter_sys=True)
    assert result.value.code == code and called == [original]
