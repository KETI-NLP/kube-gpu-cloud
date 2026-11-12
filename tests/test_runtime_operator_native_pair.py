"""CPU-only operator authentication to existing paired native bootstrap.

No actual sudo/SSH, S1, allocation, GPU, physical return or accounting proof.
The diagnostic sessions are not promoted into new native execution owners.
"""

import copy
import json
import subprocess
import sys
from types import SimpleNamespace
from uuid import uuid4

import pytest
from test_runtime_sudo_authentication import plan as ssh_plan

from scripts import runtime_ssh_installer_transport as transport
from scripts.runtime_first_pilot_driver import FirstPilotDriver
from scripts.runtime_kubelet_control_session import KubeletControlSession
from scripts.runtime_original_installer_startup import OriginalInstallerStartup
from scripts.runtime_sudo_authentication import markers


@pytest.fixture
def plan(tmp_path):
    return ssh_plan.__wrapped__(tmp_path)


@pytest.mark.parametrize(
    "mode",
    ["normal", "pending", "stage", "node", "attempt", "namespace", "diagnostic"],
)
def test_authenticated_original_pair_preserves_startup_guards(plan, tmp_path, monkeypatch, mode):
    children, owners, starts, inputs = [], [], {}, {}
    reads, events = [], []
    actual = subprocess.Popen

    def spawn(argv, **kwargs):
        owner = owners[len(children)]
        prompt, ready = markers(owner.sudo_token)
        code = (
            "import os,sys,time\n"
            f"os.write(2,{prompt!r})\n"
            "assert sys.stdin.buffer.readline()==b'TEST-pair-password\\n'\n"
            + ("time.sleep(.15)\n" if mode == "pending" else "")
            + f"os.write(1,{ready!r})\n"
            "raw=sys.stdin.buffer.read()\n"
            "assert raw.count(b'\\n') in (0,2)\n"
        )
        child = actual([sys.executable, "-I", "-B", "-u", "-c", code], **kwargs)
        children.append(child)
        return child

    monkeypatch.setattr(transport, "_spawn", spawn)
    try:
        for index in range(2):
            declaration = copy.deepcopy(plan)
            declaration.update(attempt_id=str(uuid4()))
            owner = transport.OriginalSSHInstallerTransport(
                declaration,
                lambda: True,
                tmp_path / f"node-{index}",
                sudo_password_reader=lambda _: reads.append(1) or "TEST-pair-password",
            )
            owners.append(owner)
            expected = dict(
                cluster_uid=str(uuid4()),
                node_uid=str(uuid4()),
                boot_id=declaration["boot_id"],
                namespace="TEST-user",
                namespace_uid=str(uuid4()),
                executor_subject="TEST-executor",
                attempt_id=declaration["attempt_id"],
            )
            if mode == "pending":
                with pytest.raises(TimeoutError):
                    owner.launch_once(lambda: None, expected, timeout=0.03)
                child = owner.child
                start = owner.finish_authentication(timeout=3)
                assert owner.child is child
            else:
                start = owner.launch_once(lambda: None, expected, timeout=3)
            assert type(start) is OriginalInstallerStartup
            assert start.port.child is owner.child and not start.write_attempted
            assert start.before_send.__self__ is owner
            uid = expected["node_uid"]
            starts[uid] = start
            inputs[uid] = dict(
                target={k: expected[k] for k in ("cluster_uid", "node_uid", "boot_id")},
                attempt_id=expected["attempt_id"],
                executor_subject=expected["executor_subject"],
                user_runtime=dict(namespace=dict(name="TEST-user", uid=expected["namespace_uid"])),
                stage=owner.remote["stage"],
                bootstrap_token="TEST-not-a-real-credential",
            )
        assert reads == [1, 1] and len(children) == 2
        boots = {uid: s.expected["boot_id"] for uid, s in starts.items()}
        observer = SimpleNamespace(
            preflight=lambda: events.append("preflight"),
            prepare=lambda: None,
            ready=lambda: False,
            advance_once=lambda uid: None,
        )
        if mode == "diagnostic":
            replacement = dict(starts)
            replacement[next(iter(starts))] = KubeletControlSession(children[0], lambda: True)
            with pytest.raises(ValueError):
                FirstPilotDriver(replacement, observer, boots, tmp_path / "rejected-pair")
            assert all(not s.write_attempted for s in starts.values())
            return
        driver = FirstPilotDriver(starts, observer, boots, tmp_path / "native-pair")
        second = inputs[list(inputs)[1]]
        if mode == "stage":
            second["stage"] += "-foreign"
        elif mode == "node":
            second["target"]["node_uid"] = str(uuid4())
        elif mode == "attempt":
            second["attempt_id"] = str(uuid4())
        elif mode == "namespace":
            second["user_runtime"]["namespace"]["uid"] = str(uuid4())
        if mode not in {"normal", "pending"}:
            with pytest.raises(ValueError):
                driver.bootstrap_pair_once(inputs)
            assert all(not s.write_attempted for s in starts.values()) and not events
        else:
            driver.bootstrap_pair_once(inputs)
            assert all(s.sent and s.ready is None for s in starts.values())
            assert events == ["preflight"] and not driver.admission_attempted
            with pytest.raises(ValueError):
                driver.bootstrap_pair_once(inputs)
        for owner in owners:
            with pytest.raises(ValueError):
                owner.finish_authentication()
            raw = (owner.directory / "launch-intent.json").read_bytes()
            assert b"TEST-pair-password" not in raw
            assert json.loads(raw)["interactive_sudo"] is True
    finally:
        for child in children:
            child.stdin.close()
            assert child.wait(timeout=5) == 0
            child.stdout.close()
            child.stderr.close()
        for owner in owners:
            if owner.authentication and owner.authentication.drainer:
                owner.authentication.drainer.join(timeout=3)
