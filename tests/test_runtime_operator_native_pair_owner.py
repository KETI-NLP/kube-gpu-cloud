"""Real local CPU pipes; synthetic auth/native replies, no cluster or GPU."""

import copy
import os
import subprocess
import sys
import threading
from types import SimpleNamespace
from uuid import uuid4

import pytest
from test_runtime_sudo_authentication import plan as ssh_plan

from scripts import runtime_operator_native_pair as module
from scripts import runtime_ssh_installer_transport as ssh
from scripts.runtime_original_installer_startup import OriginalInstallerStartup
from scripts.runtime_sudo_authentication import SudoAuthenticationPending, markers


@pytest.fixture
def rows(tmp_path):
    plan = ssh_plan.__wrapped__(tmp_path)
    common = dict(
        cluster_uid=str(uuid4()),
        namespace="test-user",
        namespace_uid=str(uuid4()),
        executor_subject="TEST-executor",
    )
    result = []
    for index in range(2):
        value = copy.deepcopy(plan)
        value.update(host=f"192.0.2.{10 + index}", boot_id=str(uuid4()), attempt_id=str(uuid4()))
        result.append(
            dict(
                name=f"node-{index}",
                plan=value,
                expected=dict(
                    common,
                    node_uid=str(uuid4()),
                    boot_id=value["boot_id"],
                    attempt_id=value["attempt_id"],
                ),
            )
        )
    return result


@pytest.fixture
def cpu(rows, tmp_path, monkeypatch):
    children, calls, reads = [], [], []
    allowed, mode = [True], ["normal"]
    owner = None
    actual = subprocess.Popen

    def launch(argv, **kwargs):
        index = len(children)
        calls.append(argv)
        transport = list(owner.transports.values())[-1]
        prompt, ready = markers(transport.sudo_token)
        code = (
            "import os,sys,time\n"
            + f"os.write(2,{prompt!r})\nassert sys.stdin.buffer.readline()==b'TEST-password\\n'\n"
        )
        if mode[0] == "failure" and index == 1:
            code += "sys.exit(1)\n"
        else:
            if mode[0] == "pending" and index == 1:
                code += "time.sleep(.2)\n"
            code += f"os.write(1,{ready!r})\nraw=sys.stdin.buffer.read()\nassert raw.count(b'\\n') in (0,2)\n"
        child = actual([sys.executable, "-I", "-B", "-u", "-c", code], **kwargs)
        children.append(child)
        return child

    monkeypatch.setattr(ssh, "_spawn", launch)
    observer = SimpleNamespace(
        preflight=lambda: None,
        prepare=lambda: None,
        ready=lambda: False,
        advance_once=lambda uid: None,
    )
    owner = module.OriginalOperatorNativePair(
        rows,
        lambda row: allowed[0],
        lambda row: None,
        observer,
        tmp_path / "pair",
        password_reader=lambda prompt: reads.append(prompt) or "TEST-password",
    )
    value = SimpleNamespace(
        owner=owner, children=children, calls=calls, reads=reads, allowed=allowed, mode=mode
    )
    yield value
    for child in children:
        if not child.stdin.closed:
            child.stdin.close()
        child.wait(timeout=5)
        child.stdout.close()
        child.stderr.close()
    for transport in owner.transports.values():
        if transport.authentication and transport.authentication.drainer:
            transport.authentication.drainer.join(timeout=3)


def inputs(owner):
    return {
        r["expected"]["node_uid"]: dict(
            target={k: r["expected"][k] for k in ("cluster_uid", "node_uid", "boot_id")},
            attempt_id=r["expected"]["attempt_id"],
            executor_subject=r["expected"]["executor_subject"],
            user_runtime=dict(
                namespace=dict(name=r["expected"]["namespace"], uid=r["expected"]["namespace_uid"])
            ),
            stage=owner.transports[r["expected"]["node_uid"]].remote["stage"],
        )
        for r in owner.rows
    }


def test_official_pair_owns_both_originals_and_reuses_existing_driver(cpu):
    p = cpu.owner
    with pytest.raises(ValueError):
        p.create_driver_once()
    for row in p.rows:
        uid = p.authenticate_next(timeout=3)
        assert uid == row["expected"]["node_uid"]
        assert type(p.startups[uid]) is OriginalInstallerStartup
        assert not p.startups[uid].write_attempted
    driver = p.create_driver_once()
    assert driver is p.driver and driver.startups == p.startups
    assert len(cpu.children) == len(cpu.reads) == 2
    driver.bootstrap_pair_once(inputs(p))
    assert all(s.sent and s.ready is None for s in p.startups.values())
    assert not driver.admission_attempted
    with pytest.raises(ValueError):
        p.create_driver_once()
    with pytest.raises(ValueError):
        p.authenticate_next()
    assert len(cpu.calls) == 2


def test_second_auth_timeout_retains_first_and_same_pending_child(cpu):
    cpu.mode[0] = "pending"
    p = cpu.owner
    first = p.authenticate_next(timeout=3)
    with pytest.raises(SudoAuthenticationPending):
        p.authenticate_next(timeout=0.04)
    child = cpu.children[1]
    assert list(p.startups) == [first] and not p.rejected
    second = p.authenticate_next(timeout=3)
    assert p.transports[second].child is child and len(cpu.calls) == 2
    assert all(not s.write_attempted for s in p.startups.values())


def test_second_auth_failure_retains_first_no_relaunch_no_packet(cpu):
    cpu.mode[0] = "failure"
    p = cpu.owner
    first = p.authenticate_next(timeout=3)
    with pytest.raises(ValueError):
        p.authenticate_next(timeout=3)
    assert p.rejected and len(cpu.calls) == 2
    assert p.startups[first].port.child is cpu.children[0] and cpu.children[0].poll() is None
    assert all(not s.write_attempted for s in p.startups.values())
    with pytest.raises(ValueError):
        p.authenticate_next()
    assert len(cpu.calls) == 2


@pytest.mark.parametrize("fault", ["node", "stage", "attempt", "namespace"])
def test_bad_second_packet_cannot_send_first(cpu, fault):
    p = cpu.owner
    p.authenticate_next(timeout=3)
    p.authenticate_next(timeout=3)
    driver = p.create_driver_once()
    values = inputs(p)
    second = values[p.rows[1]["expected"]["node_uid"]]
    if fault == "node":
        second["target"]["node_uid"] = str(uuid4())
    elif fault == "namespace":
        second["user_runtime"]["namespace"]["uid"] = str(uuid4())
    else:
        second["stage" if fault == "stage" else "attempt_id"] += "-foreign"
    with pytest.raises(ValueError):
        driver.bootstrap_pair_once(values)
    assert all(not s.write_attempted for s in p.startups.values())
    assert not driver.pair_bootstrap_attempted and not driver.admission_attempted


@pytest.mark.parametrize(
    "field",
    ["cluster_uid", "namespace_uid", "executor_subject", "node_uid", "attempt_id", "host", "name"],
)
def test_wrong_pair_scope_rejected_before_output_or_launch(rows, tmp_path, monkeypatch, field):
    if field in {"host", "name"}:
        if field == "name":
            rows[1][field] = rows[0][field]
        else:
            rows[1]["plan"][field] = rows[0]["plan"][field]
    else:
        rows[1]["expected"][field] = (
            rows[0]["expected"][field]
            if field in {"node_uid", "attempt_id"}
            else ("foreign" if field == "executor_subject" else str(uuid4()))
        )
        if field == "attempt_id":
            rows[1]["plan"][field] = rows[1]["expected"][field]
    monkeypatch.setattr(ssh, "_spawn", lambda *a, **k: pytest.fail("must not launch"))
    with pytest.raises(ValueError):
        module.OriginalOperatorNativePair(
            rows, lambda row: True, lambda row: None, object(), tmp_path / "rejected"
        )
    assert not (tmp_path / "rejected").exists()


@pytest.mark.parametrize("fault", ["rows", "callback", "reader", "transport", "thread", "revoked"])
def test_owner_policy_drift_or_revocation_denies_before_native_send(cpu, fault):
    p = cpu.owner
    p.authenticate_next(timeout=3)
    if fault == "rows":
        p.rows[1]["plan"]["host"] = "192.0.2.99"
    elif fault == "callback":
        p.check_current = lambda row: True
    elif fault == "reader":
        p.password_reader = lambda _: "TEST-other"
    elif fault == "transport":
        p.transports.clear()
    elif fault == "revoked":
        cpu.allowed[0] = False
    if fault == "thread":
        result = []

        def work():
            try:
                p.authenticate_next()
            except ValueError:
                result.append(True)

        t = threading.Thread(target=work)
        t.start()
        t.join(timeout=3)
        assert result == [True]
    else:
        with pytest.raises(ValueError):
            p.authenticate_next()
    assert len(cpu.calls) == 1
    assert all(not s.write_attempted for s in p.startups.values())


def test_both_current_checks_repeated_before_driver_no_effect_on_revocation(cpu):
    p = cpu.owner
    p.authenticate_next(timeout=3)
    p.authenticate_next(timeout=3)
    cpu.allowed[0] = False
    with pytest.raises(ValueError):
        p.create_driver_once()
    assert not p.driver_attempted and p.driver is None
    assert all(not s.write_attempted for s in p.startups.values())


def test_existing_output_never_adopted(rows, tmp_path):
    folder = tmp_path / "existing"
    folder.mkdir(mode=0o700)
    observer = SimpleNamespace(
        preflight=lambda: None,
        prepare=lambda: None,
        ready=lambda: False,
        advance_once=lambda uid: None,
    )
    with pytest.raises(FileExistsError):
        module.OriginalOperatorNativePair(
            rows, lambda row: True, lambda row: None, observer, folder
        )
    assert list(folder.iterdir()) == [] and os.stat(folder).st_mode & 0o777 == 0o700


@pytest.mark.parametrize("fault", [None, "node", "boot", "attempt", "namespace", "subject"])
def test_bind_native_inputs_not_management_identity_or_old_diagnostic_namespace(
    rows, tmp_path, fault
):
    original = copy.deepcopy(rows)
    nsuid = str(uuid4())
    subject = "system:serviceaccount:test-native:agent-execution"
    declarations = {
        r["name"]: dict(
            target={k: r["expected"][k] for k in ("cluster_uid", "node_uid", "boot_id")},
            attempt_id=r["plan"]["attempt_id"],
            user_runtime=dict(namespace=dict(name="test-native", uid=nsuid)),
            executor_subject=subject,
            native_token="TEST-not-a-real-secret",
            prefix=r["plan"]["prefix"],
            manifest_sha256=r["plan"]["manifest_sha256"],
            stage="/run/gp-original-ssh-stage-" + r["plan"]["attempt_id"].replace("-", ""),
        )
        for r in rows
    }
    value = declarations[rows[1]["name"]]
    if fault in {"node", "boot"}:
        value["target"]["node_uid" if fault == "node" else "boot_id"] = str(uuid4())
    elif fault == "attempt":
        value["attempt_id"] = str(uuid4())
    elif fault == "namespace":
        value["user_runtime"]["namespace"]["uid"] = str(uuid4())
    elif fault == "subject":
        value["executor_subject"] = "different-native-subject"
    observer = SimpleNamespace(
        preflight=lambda: None,
        prepare=lambda: None,
        ready=lambda: False,
        advance_once=lambda uid: None,
    )
    if fault:
        with pytest.raises(ValueError):
            module.OriginalOperatorNativePair.from_inputs(
                rows, declarations, lambda row: True, lambda row: None, observer, tmp_path / "bound"
            )
        assert not (tmp_path / "bound").exists()
    else:
        pair = module.OriginalOperatorNativePair.from_inputs(
            rows, declarations, lambda row: True, lambda row: None, observer, tmp_path / "bound"
        )
        assert all(
            r["expected"]["executor_subject"] == subject
            and r["expected"]["namespace"] == "test-native"
            and r["expected"]["namespace_uid"] == nsuid
            for r in pair.rows
        )
        assert "TEST-not-a-real-secret" not in repr(vars(pair))
        assert not pair.transports and not pair.startups
    assert rows == original
