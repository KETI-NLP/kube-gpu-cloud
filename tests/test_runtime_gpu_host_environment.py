"""/tmp S1 is real; namespace/root/unit/network positives below are TEST only.

No actual GPU, allocation, fence, physical return or central settlement.
"""

import copy
from types import SimpleNamespace
from uuid import uuid4

import pytest
from gpu_platform_agent import nri_s1_pilot_admission as private
from gpu_platform_agent import runtime_gpu_host_bootstrap as bootstrap
from gpu_platform_agent import runtime_gpu_host_environment as environment
from gpu_platform_agent import runtime_gpu_host_runtime as runtime
from gpu_platform_agent import runtime_gpu_host_stop as stop
from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
from test_runtime_gpu_host_bootstrap import inputs, journal_args, plan


def envelope(tmp_path):
    value = inputs(tmp_path)
    return dict(
        profile=environment.PROFILE,
        startup=value,
        cgroup_view=dict(
            boot_id=value["journal"]["host_bootstrap"]["target"]["boot_id"],
            manager_sha256=value["manager"]["manager_sha256"],
            namespace=[4, 123456],  # TEST independent installer pin, not Pod metadata.
        ),
    )


def test_closed_envelope_detaches_inputs_without_discovery_or_effect(tmp_path, monkeypatch):
    value = envelope(tmp_path)
    monkeypatch.setattr(environment, "OriginalCgroupView", lambda *_: pytest.fail("view effect"))
    monkeypatch.setattr(bootstrap, "OriginalGPUNodeBootstrap", lambda *_: pytest.fail("network"))
    startup, options, policy = environment.inputs(value)
    assert startup == value["startup"] and policy.namespace == (4, 123456)
    assert options["link_pin_directory"] == "/TEST/pin"
    value["startup"]["bootstrap_credentials"]["token_file"] = "/TEST/replacement"
    value["cgroup_view"]["namespace"][1] += 1
    assert startup["bootstrap_credentials"]["token_file"] == "/TEST/operator.token"
    assert policy.namespace == (4, 123456)


@pytest.mark.parametrize(
    "bad",
    ["profile", "extra", "legacy", "boot", "manager", "namespace", "bool", "zero", "extra-view"],
)
def test_bad_envelope_has_no_journal_network_or_namespace_effect(tmp_path, monkeypatch, bad):
    value = envelope(tmp_path)
    view = value["cgroup_view"]
    if bad == "profile":
        value["profile"] = "unapproved"
    elif bad == "extra":
        value["authority"] = True
    elif bad == "legacy":
        value["startup"]["profile"] = runtime.STARTUP_PROFILE
    elif bad == "boot":
        view["boot_id"] = str(uuid4())
    elif bad == "manager":
        view["manager_sha256"] = "f" * 64
    elif bad == "namespace":
        view["namespace"] = "matching-Pod-metadata"
    elif bad == "bool":
        view["namespace"][0] = True
    elif bad == "zero":
        view["namespace"][1] = 0
    else:
        view["mount_namespace"] = [4, 1]
    monkeypatch.setattr(private, "_private_json", lambda *_: value)
    monkeypatch.setattr(runtime, "_configured", lambda *_a, **_k: pytest.fail("S1 effect"))
    monkeypatch.setattr(environment, "OriginalCgroupView", lambda *_: pytest.fail("view effect"))
    monkeypatch.setattr(bootstrap, "OriginalGPUNodeBootstrap", lambda *_: pytest.fail("network"))
    assert runtime.main(["--serve-bootstrap-host", "/TEST/envelope"]) == 1


def test_current_subject_rejection_precedes_namespace_and_writable_store(tmp_path, monkeypatch):
    value = envelope(tmp_path)
    monkeypatch.setattr(private, "_private_json", lambda *_: value)

    def revoked(*_):
        raise ValueError("TEST credential intentionally secret")

    monkeypatch.setattr(bootstrap, "OriginalGPUNodeBootstrap", revoked)
    monkeypatch.setattr(environment, "OriginalCgroupView", lambda *_: pytest.fail("namespace"))
    monkeypatch.setattr(runtime, "_configured", lambda *_a, **_k: pytest.fail("S1"))
    assert runtime.main(["--serve-bootstrap-host", "/TEST/envelope"]) == 1


def test_enter_uses_original_primitive_and_owned_cleanup_needs_no_admission(tmp_path, monkeypatch):
    startup, _, policy = environment.inputs(envelope(tmp_path))
    events = []

    class TESTView:
        def __init__(self, p):
            assert p is policy

        def __enter__(self):
            events.append("enter")

    monkeypatch.setattr(environment, "OriginalCgroupView", TESTView)
    monkeypatch.setattr(bootstrap, "OriginalGPUNodeBootstrap", lambda *_: events.append("review"))
    assert type(environment.enter(startup, policy, admission=True)) is TESTView
    assert events == ["review", "enter"]
    events.clear()
    monkeypatch.setattr(
        bootstrap, "OriginalGPUNodeBootstrap", lambda *_: pytest.fail("revoked token")
    )
    environment.enter(startup, policy, admission=False)
    assert events == ["enter"]


def test_inspect_host_reopens_real_unknown_history_without_namespace_token_or_replay(
    tmp_path, monkeypatch, capsys
):
    value = envelope(tmp_path)
    writer = S1InstallJournal(**journal_args(value["startup"]))
    p = plan(writer)
    writer.begin_host_install(p.record(), "parent")
    before = writer.host_status()
    writer.close()
    monkeypatch.setattr(private, "_private_json", lambda *_: value)
    monkeypatch.setattr(environment, "enter", lambda *_a, **_k: pytest.fail("namespace"))
    monkeypatch.setattr(bootstrap, "OriginalGPUNodeBootstrap", lambda *_: pytest.fail("token"))
    assert runtime.main(["--inspect-bootstrap-host", "/TEST/envelope"]) == 0
    assert '"unknown_request_outcome": true' in capsys.readouterr().out
    reader = S1InstallJournal(**journal_args(value["startup"]), read_only=True)
    assert reader.host_status() == before
    reader.close()


@pytest.mark.parametrize(
    "failure", [None, "configured", "constructor", "start", "view-current", "close"]
)
def test_official_entry_restores_view_after_owned_abort_and_cleanup_even_on_failure(
    tmp_path, monkeypatch, failure
):
    value = envelope(tmp_path)
    events = []
    monkeypatch.setattr(private, "_private_json", lambda *_: value)

    def effect(name):
        events.append(name)
        if failure == name:
            raise ValueError("TEST rejected " + name)

    view = SimpleNamespace(
        current=lambda: effect("view-current"), __exit__=lambda *_: effect("restore")
    )

    def enter(*_a, admission):
        assert admission is True
        effect("enter")
        return view

    monkeypatch.setattr(environment, "enter", enter)

    def resource(name):
        return SimpleNamespace(close=lambda: effect(name))

    def configured(_value, *, readonly):
        assert _value == value["startup"] and not readonly
        effect("configured")
        return resource("journal-close"), resource("manager-close"), resource("close"), {}

    monkeypatch.setattr(runtime, "_configured", configured)

    class TESTRuntime:
        def __init__(self, *_a, **_k):
            effect("constructor")
            self.process = SimpleNamespace(child=object())
            self.execution = None
            self.startup_stage = "configured"

        def start(self, **_):
            effect("start")

        def status(self):
            return dict(allocation_authority_verified=False, physical_release_verified=False)

        def stop(self):
            effect("owned-stop")

        def close(self):
            effect("runtime-close")

    monkeypatch.setattr(runtime, "OriginalGPUHostRuntime", TESTRuntime)
    event = runtime.threading.Event()
    event.set()
    monkeypatch.setattr(runtime.threading, "Event", lambda: event)
    if failure == "close":
        with pytest.raises(ValueError, match="rejected close"):
            runtime.main(["--serve-bootstrap-host", "/TEST/envelope"])
    else:
        assert runtime.main(["--serve-bootstrap-host", "/TEST/envelope"]) == int(
            failure is not None
        )
    assert events[0] == "enter" and events[-1] == "restore"
    if failure in {None, "start", "view-current", "close"}:
        assert events.index("owned-stop") < events.index("restore")
    if failure != "configured":
        assert events.index("close") < events.index("restore")
    if failure not in {"configured", "close"}:
        assert events.index("journal-close") < events.index("restore")


def test_host_owned_stop_enters_without_token_and_retains_original_unknown(tmp_path, monkeypatch):
    value = envelope(tmp_path)
    writer = S1InstallJournal(**journal_args(value["startup"]))
    p = plan(writer)
    writer.begin_host_install(p.record(), "parent")
    before = copy.deepcopy(writer.host_status())
    writer.close()
    events = []

    def enter(*_a, admission):
        assert admission is False
        events.append("enter")
        return SimpleNamespace(__exit__=lambda *_: events.append("restore"))

    monkeypatch.setattr(private, "_private_json", lambda *_: value)
    monkeypatch.setattr(environment, "enter", enter)
    monkeypatch.setattr(bootstrap, "OriginalGPUNodeBootstrap", lambda *_: pytest.fail("token"))
    assert stop.main(["--stop-node-parent-host", "/TEST/envelope"]) == 1
    assert events == ["enter", "restore"]
    reader = S1InstallJournal(**journal_args(value["startup"]), read_only=True)
    assert reader.host_status() == before and before["unknown_request_outcome"]
    reader.close()


def test_host_parent_stop_rejects_execution_before_namespace_or_journal(tmp_path, monkeypatch):
    value = envelope(tmp_path)
    startup = value["startup"] | dict(execution={"TEST": "not metadata"})
    _, _, policy = environment.inputs(value)
    monkeypatch.setattr(private, "_private_json", lambda *_: value)
    monkeypatch.setattr(environment, "inputs", lambda _: (startup, {}, policy))
    monkeypatch.setattr(environment, "enter", lambda *_a, **_k: pytest.fail("namespace"))
    assert stop.main(["--stop-node-parent-host", "/TEST/envelope"]) == 1
