"""Official root recovery CLI: real S1/signatures, TEST PID1/BPF/central rights.

Never actual GPU return/settlement or reconstruction of missing old records.
"""

import io
import json
import sqlite3
from dataclasses import asdict
from pathlib import Path

import pytest
import test_runtime_gpu_root_recovery as original
from gpu_platform_agent import runtime_gpu_host_runtime as runtime
from gpu_platform_agent import runtime_host_owned_command as command
from gpu_platform_agent import runtime_root_owned_command as root_command
from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
from gpu_platform_evidence import canonical, digest, runtime_permissions

elf = original.elf
gpu_setup = original.gpu_setup
handler_setup = original.handler_setup
head = original.head
image_native = original.image_native
inputs = original.inputs
members = original.members
native_os = original.native_os
native_setup = original.native_setup
prepared = original.prepared
ready = original.ready
retained = original.retained
setup = original.setup
shared = original.shared
target = original.target


@pytest.fixture
def declared(ready, tmp_path, monkeypatch):
    s = ready
    gs = s["s"]
    journal = gs["s1"]
    earlier = digest(journal.host_read())
    original.stopped(s)
    token = tmp_path / "TEST-root-cleanup-token"
    token.write_text("TEST-only-not-an-actual-credential")
    token.chmod(0o600)
    manager = gs["installation"].manager
    value = dict(
        profile=command.PROFILE,
        startup=dict(
            journal=journal.read_view_args,
            manager={
                k: getattr(manager, k) for k in ("manager_sha256", "library", "library_sha256")
            },
            daemon=journal.host_read()["operations"]["daemon"]["request"],
        ),
        actor=asdict(s["actor"]),
        expected_snapshot_sha256=digest(journal.host_read()),
        permissions=dict(
            origin="http://127.0.0.1",
            kind="allocation",
            token_file=str(token),
            ca_file=None,
            ca_sha256=None,
            connect_address=None,
        ),
    )
    path = tmp_path / "TEST-root-cleanup.json"

    def write():
        path.write_bytes(canonical(value))
        path.chmod(0o600)

    write()
    port = dict(calls=[], allowed=True, hook=lambda _q: None)

    class HTTP:
        def open(self, request, timeout):
            query = json.loads(request.data)
            runtime_permissions.request(query)
            assert query["operation"] == "state" and query["phase"] == "Owned"
            port["calls"].append(query)
            port["hook"](query)
            ref = query["reference"]
            return io.BytesIO(
                canonical(
                    dict(
                        profile=query["profile"],
                        request_sha256=digest(query),
                        target_sha256=ref["target_sha256"],
                        custody_sha256=ref["custody_sha256"],
                        observed_at=gs["factory"]["clock"]().isoformat(),
                        permission_current=port["allowed"],
                        ownership_current=port["allowed"],
                        **runtime_permissions.CEILING,
                    )
                )
            )

    init = command.AuthorityRemote.__init__

    def remote_init(self, *args, **kwargs):
        init(self, *args, **kwargs, opener=HTTP())

    monkeypatch.setattr(command.AuthorityRemote, "__init__", remote_init)
    monkeypatch.setattr(command, "now", gs["factory"]["clock"])
    monkeypatch.setattr(command, "_link_port", lambda _inventory: s["pin_fixture"]["port"])
    return dict(
        s=s,
        journal=journal,
        value=value,
        path=path,
        token=token,
        write=write,
        port=port,
        earlier_snapshot_sha256=earlier,
    )


def call(d, capfd):
    code = runtime.main(["--detach-owned-root", str(d["path"])])
    out, err = capfd.readouterr()
    assert "TEST-only-not-an-actual-credential" not in out + err
    return code, out, err


@pytest.mark.parametrize("retained", ["pin-ready"], indirect=True)
@pytest.mark.parametrize("self_actor", [False, True])
def test_official_original_root_detach_then_new_CLI_known_replay_without_kernel_or_writer(
    declared, monkeypatch, capfd, self_actor
):
    d = declared
    if self_actor:
        d["value"]["actor"] = "current-self"
        d["write"]()
    before = d["journal"].host_read()
    code, out, err = call(d, capfd)
    assert code == 0 and not err
    result = json.loads(out)
    assert result["current_owned_verified"] and result["root_detached"]
    assert result["root_cleanup"]["native_invoked"]
    assert not result["root_cleanup"]["historical_metadata_only"]
    assert not result["physical_release_verified"] and not result["settlement_authorized"]
    after = d["journal"].host_read()
    assert {k: v for k, v in after["operations"].items() if k != "root_detach"} == before[
        "operations"
    ]
    assert d["s"]["pin_fixture"]["native"].state["calls"].count(34) == 1
    # Replay identical input: no new snapshot approval after output loss.
    monkeypatch.setattr(
        command, "_link_port", lambda *_: pytest.fail("Known replay must not open a kernel pin")
    )
    init = S1InstallJournal.__init__

    def no_writer(self, *args, **kwargs):
        assert kwargs.get("read_only") is True
        return init(self, *args, **kwargs)

    monkeypatch.setattr(S1InstallJournal, "__init__", no_writer)
    d["port"]["calls"].clear()
    code, out, err = call(d, capfd)
    assert code == 0 and not err
    replay = json.loads(out)
    assert replay["root_cleanup"]["historical_metadata_only"]
    assert not replay["root_cleanup"]["native_invoked"]
    assert len(d["port"]["calls"]) == len(d["s"]["member_refs"])
    assert d["journal"].host_read() == after


@pytest.mark.parametrize("retained", ["pin-ready"], indirect=True)
@pytest.mark.parametrize("known", [False, True])
def test_current_Owned_revocation_denies_both_effect_and_known_replay(declared, capfd, known):
    d = declared
    if known:
        assert call(d, capfd)[0] == 0
        d["value"]["expected_snapshot_sha256"] = digest(d["journal"].host_read())
        d["write"]()
    before = d["journal"].host_read()
    calls = list(d["s"]["pin_fixture"]["native"].state["calls"])
    d["port"]["allowed"] = False
    code, out, err = call(d, capfd)
    assert code == 1 and out == "" and err == "RuntimeHostOwnedCommandRejected\n"
    assert d["journal"].host_read() == before
    assert d["s"]["pin_fixture"]["native"].state["calls"] == calls


@pytest.mark.parametrize("retained", ["pin-ready"], indirect=True)
@pytest.mark.parametrize("fault", ["snapshot", "unknown", "missing-parent", "optional-cri"])
def test_ineligible_original_history_denies_before_credentials_or_kernel(
    declared, monkeypatch, capfd, fault
):
    d = declared
    snapshot = d["journal"].host_read()
    if fault == "snapshot":
        d["value"]["expected_snapshot_sha256"] = "f" * 64
        d["write"]()
    elif fault == "optional-cri":
        d["value"]["cri_execution_sha256"] = "f" * 64
        d["write"]()
    else:
        original_prerequisites = root_command.prerequisites

        def invalid(value):
            # Pure gate mutation only; original signed S1 is never rewritten.
            value = json.loads(canonical(value))
            if fault == "unknown":
                value["operations"]["root_detach"] = dict(response=None)
            else:
                value["operations"].pop("parent_stop")
            return original_prerequisites(value)

        monkeypatch.setattr(root_command, "prerequisites", invalid)
    retain = command._Custody.retain

    def no_credential(self, path, *args, **kwargs):
        assert path != str(d["token"])
        return retain(self, path, *args, **kwargs)

    monkeypatch.setattr(command._Custody, "retain", no_credential)
    monkeypatch.setattr(command, "_link_port", lambda *_: pytest.fail("no pin open"))
    assert call(d, capfd) == (1, "", "RuntimeHostOwnedCommandRejected\n")
    assert d["journal"].host_read() == snapshot and not d["port"]["calls"]


@pytest.mark.parametrize("retained", ["pin-ready"], indirect=True)
@pytest.mark.parametrize("loss", ["intent", "native", "result"])
def test_CLI_restart_preserves_actual_Unknown_root_history_and_never_resends(
    declared, monkeypatch, capfd, loss
):
    d = declared
    append = S1InstallJournal.host_root_detach_event

    def lost(self, plan, operator, proof, phase, answer=None):
        if loss == "result" and phase.endswith("Result"):
            raise OSError("TEST original result lost")
        result = append(self, plan, operator, proof, phase, answer)
        if loss == "intent" and phase.endswith("Intent"):
            raise OSError("TEST original durable intent reply lost")
        return result

    monkeypatch.setattr(S1InstallJournal, "host_root_detach_event", lost)
    if loss == "native":
        d["s"]["pin_fixture"]["native"].state["loss"] = True
    assert call(d, capfd) == (1, "", "RuntimeHostOwnedCommandRejected\n")
    snapshot = d["journal"].host_read()
    assert snapshot["operations"]["root_detach"]["response"] is None
    effects = list(d["s"]["pin_fixture"]["native"].state["calls"])
    assert effects.count(34) == (0 if loss == "intent" else 1)
    # Replay identical input after Unknown: no reissue or refreshed approval.
    d["port"]["calls"].clear()
    monkeypatch.setattr(command, "_link_port", lambda *_: pytest.fail("Unknown no reopen"))
    assert call(d, capfd) == (1, "", "RuntimeHostOwnedCommandRejected\n")
    assert d["journal"].host_read() == snapshot and not d["port"]["calls"]
    assert d["s"]["pin_fixture"]["native"].state["calls"] == effects


@pytest.mark.parametrize("retained", ["pin-ready"], indirect=True)
@pytest.mark.parametrize("replacement", ["missing", "empty"])
def test_writer_open_race_never_initializes_replacement_or_invokes_kernel(
    declared, monkeypatch, capfd, replacement
):
    d = declared
    path = Path(d["journal"].directory) / "s1-install.sqlite"
    old = path.read_bytes()
    saved = path.with_name("TEST-retained-original.sqlite")
    connect = sqlite3.connect

    def replaced(database, *args, **kwargs):
        if str(database) == path.as_uri() + "?mode=rw":
            assert not saved.exists()
            path.rename(saved)
            if replacement == "empty":
                path.touch(mode=0o600)
        return connect(database, *args, **kwargs)

    monkeypatch.setattr(sqlite3, "connect", replaced)
    effects = list(d["s"]["pin_fixture"]["native"].state["calls"])
    assert call(d, capfd) == (1, "", "RuntimeHostOwnedCommandRejected\n")
    assert saved.read_bytes() == old
    assert (path.read_bytes() if path.exists() else None) == (
        b"" if replacement == "empty" else None
    )
    assert d["s"]["pin_fixture"]["native"].state["calls"] == effects
    assert not path.with_name(path.name + "-journal").exists()


@pytest.mark.parametrize("retained", ["pin-ready"], indirect=True)
@pytest.mark.parametrize("changed", ["input", "token"])
def test_slow_current_permission_IO_rechecks_original_input_and_credential_before_writer(
    declared, capfd, changed
):
    d = declared
    snapshot = d["journal"].host_read()
    path = d["path"] if changed == "input" else d["token"]
    d["port"]["hook"] = lambda _q: path.write_text("TEST replaced during permission IO")
    assert call(d, capfd) == (1, "", "RuntimeHostOwnedCommandRejected\n")
    assert d["journal"].host_read() == snapshot
    assert 34 not in d["s"]["pin_fixture"]["native"].state["calls"]


@pytest.mark.parametrize("retained", ["pin-ready"], indirect=True)
def test_self_actor_is_explicitly_root_cleanup_only_not_other_owned_admission(declared):
    value = declared["value"] | {"actor": "current-self"}
    with pytest.raises(ValueError):
        command.inputs(value)
    assert command.inputs(value, root_cleanup=True)["actor"] == "current-self"


@pytest.mark.parametrize("retained", ["pin-ready"], indirect=True)
def test_completed_CLI_output_loss_replays_identical_approval_without_second_effect(
    declared, monkeypatch, capfd
):
    def lost_output(*_args, **_kwargs):
        raise OSError("TEST durable Result but output lost")

    with monkeypatch.context() as m:
        m.setattr("builtins.print", lost_output)
        assert runtime.main(["--detach-owned-root", str(declared["path"])]) == 1
    out, err = capfd.readouterr()
    assert out == "" and err == "RuntimeHostOwnedCommandRejected\n"
    before = declared["journal"].host_read()
    assert before["operations"]["root_detach"]["response"] is not None
    code, out, err = call(declared, capfd)
    assert code == 0 and not err and json.loads(out)["root_cleanup"]["historical_metadata_only"]
    assert declared["journal"].host_read() == before
    assert declared["s"]["pin_fixture"]["native"].state["calls"].count(34) == 1


@pytest.mark.parametrize("retained", ["pin-ready"], indirect=True)
@pytest.mark.parametrize("old", ["earlier-ancestor", "foreign"])
def test_Known_replay_does_not_refresh_an_unrelated_approval_or_arbitrary_ancestor(
    declared, monkeypatch, capfd, old
):
    d = declared
    assert call(d, capfd)[0] == 0
    before = d["journal"].host_read()
    # Exact parent->root completion is now an explicit supported handoff.
    # A still-earlier REAL ancestor before creator-stop must remain rejected.
    ancestor = json.loads(canonical(before))
    for operation in ("root_detach", "parent_stop", "creator_stop"):
        ancestor["operations"].pop(operation)
    ancestor["event_head"] = (
        d["journal"]
        .c.execute("SELECT previous_hash FROM events ORDER BY seq DESC LIMIT 1 OFFSET 7")
        .fetchone()[0]
    )
    d["value"]["expected_snapshot_sha256"] = (
        digest(ancestor) if old == "earlier-ancestor" else "f" * 64
    )
    d["write"]()
    retain = command._Custody.retain
    token_attempts = []

    def no_token(self, path, *args, **kwargs):
        if path == str(d["token"]):
            token_attempts.append(path)
        assert path != str(d["token"])
        return retain(self, path, *args, **kwargs)

    monkeypatch.setattr(command._Custody, "retain", no_token)
    assert call(d, capfd) == (1, "", "RuntimeHostOwnedCommandRejected\n")
    assert token_attempts == []  # Generic CLI error must not hide a failed TEST assertion.
    assert d["journal"].host_read() == before
