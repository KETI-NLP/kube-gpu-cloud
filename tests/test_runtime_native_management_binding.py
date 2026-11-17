"""Original management guard + native pair with real CPU pipes, TEST replies.

No SSH/sudo, kernel native execution, GPU, physical return or accounting proof.
"""

import copy
import json
import subprocess
import sys
from types import SimpleNamespace
from uuid import uuid4

import pytest
from test_check_original_ssh_control import job as job
from test_runtime_native_pair_inputs import inputs as inputs

from scripts import check_original_ssh_control as management
from scripts import runtime_ssh_installer_transport as ssh
from scripts.runtime_operator_native_pair import OriginalOperatorNativePair
from scripts.runtime_sudo_authentication import SudoAuthenticationPending, markers


@pytest.fixture
def rows(job):
    originals = []
    for index in range(2):
        row = copy.deepcopy(job.row)
        row["name"] = f"node-{index}"
        row["plan"].update(
            host=f"192.0.2.{10 + index}", boot_id=str(uuid4()), attempt_id=str(uuid4())
        )
        row["expected"].update(
            boot_id=row["plan"]["boot_id"],
            attempt_id=row["plan"]["attempt_id"],
            node_uid=str(uuid4()),
        )
        originals.append(row)
    job.value["nodes"] = originals
    job.digest = job.write()
    native = copy.deepcopy(originals)
    for row in native:
        row["plan"]["attempt_id"] = row["expected"]["attempt_id"] = str(uuid4())
    return native


@pytest.mark.parametrize("mode", ["normal", "pending", "revoked"])
def test_original_guard_native_pair_and_existing_driver_on_same_cpu_pipes(
    job, rows, inputs, tmp_path, monkeypatch, mode
):
    queries, children, prompts = [], [], []
    allowed = [True]
    actual = subprocess.Popen
    owner = None

    def query(argv, **kwargs):
        queries.append(argv)
        expected = job.value["nodes"][0]["expected"]
        if "whoami" in argv:
            value = dict(status=dict(userInfo=dict(username=expected["executor_subject"])))
            raw = json.dumps(value).encode()
        else:
            row = next(r for r in job.value["nodes"] if "node/" + r["name"] in argv)
            expected = row["expected"]
            raw = (
                f"Node\t{row['name']}\t{expected['node_uid']}\t{expected['boot_id']}\t\n"
                f"Namespace\t{expected['namespace']}\t{expected['namespace_uid']}\t\t\n"
                f"Namespace\tkube-system\t{expected['cluster_uid']}\t\t\n"
            ).encode()
        return SimpleNamespace(returncode=0 if allowed[0] else 1, stdout=raw)

    def spawn(argv, **kwargs):
        transport = list(owner.transports.values())[-1]
        prompt, ready = markers(transport.sudo_token)
        code = (
            "import os,sys,time\n"
            f"os.write(2,{prompt!r})\n"
            "assert sys.stdin.buffer.readline()==b'TEST-password\\n'\n"
            + ("time.sleep(.2)\n" if mode == "pending" and len(children) == 1 else "")
            + f"os.write(1,{ready!r})\n"
            "raw=sys.stdin.buffer.read()\nassert raw.count(b'\\n') in (0,2)\n"
        )
        child = actual([sys.executable, "-I", "-B", "-u", "-c", code], **kwargs)
        children.append(child)
        return child

    monkeypatch.setattr(management, "_query", query)
    monkeypatch.setattr(ssh, "_spawn", spawn)
    guard = management.Current(job.path, job.digest)
    observer = SimpleNamespace(
        preflight=lambda: None,
        prepare=lambda: None,
        ready=lambda: False,
        advance_once=lambda _: None,
    )
    owner = OriginalOperatorNativePair.from_inputs(
        rows,
        inputs,
        guard.native_current,
        lambda _: None,
        observer,
        tmp_path / "native",
        password_reader=lambda prompt: prompts.append(prompt) or "TEST-password",
    )
    try:
        first = owner.authenticate_next(timeout=3)
        if mode == "revoked":
            allowed[0] = False
            with pytest.raises(ValueError):
                owner.authenticate_next(timeout=3)
            assert len(children) == 1 and owner.rejected
            assert not owner.startups[first].write_attempted and children[0].poll() is None
            return
        if mode == "pending":
            with pytest.raises(SudoAuthenticationPending):
                owner.authenticate_next(timeout=0.04)
            pending = children[1]
        second = owner.authenticate_next(timeout=3)
        if mode == "pending":
            assert owner.transports[second].child is pending
        driver = owner.create_driver_once()
        driver.bootstrap_pair_once({r["expected"]["node_uid"]: inputs[r["name"]] for r in rows})
        assert driver is owner.driver and driver.startups == owner.startups
        assert all(s.sent and s.ready is None for s in driver.startups.values())
        assert len(children) == len(prompts) == 2 and not driver.admission_attempted
        assert queries and all("namespace/test-current-native" not in argv for argv in queries)
        assert all(
            r["expected"]["executor_subject"].startswith("system:serviceaccount:")
            for r in owner.rows
        )
        assert guard.value["nodes"][0]["expected"]["executor_subject"] == "TEST-operator"
        assert "TEST-memory-only-token" not in repr(vars(owner))
    finally:
        for child in children:
            child.stdin.close()
            assert child.wait(timeout=5) == 0
            child.stdout.close()
            child.stderr.close()
        for transport in owner.transports.values():
            if transport.authentication and transport.authentication.drainer:
                transport.authentication.drainer.join(timeout=3)
