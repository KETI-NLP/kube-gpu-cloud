"""Operator-terminal GPU-free, exact kubelet-only original SSH survival check.

Default is hold/close without a signal. --restart-kubelet-once explicitly
selects the one-shot diagnostic, not a whole RKE2/containerd service restart.
No native/GPU ownership, route change, execution admission or settlement.
"""

import argparse
import hashlib
import json
import os
import subprocess
import time
from pathlib import Path

from gpu_platform_agent.strict_json import decode_json

from scripts.check_original_ssh_control import Current, save
from scripts.runtime_evidence_directory import create_directory, directory_pin
from scripts.runtime_kubelet_control_peer import AUTHORITY, PROFILE, require
from scripts.runtime_ssh_installer_transport import OriginalSSHInstallerTransport, file_pin
from scripts.runtime_sudo_authentication import SudoAuthenticationPending, terminal_password


def read_targets(path, digest, rows):
    before = file_pin(path, private=True)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        require(os.fstat(fd).st_size <= 16384)
        raw = os.read(fd, 16385)
        require(len(raw) == before[4] and file_pin(path, private=True) == before)
    finally:
        os.close(fd)
    require(hashlib.sha256(raw).hexdigest() == digest)
    value = decode_json(raw, "exact kubelet diagnostic targets")
    require(type(value) is dict and set(value) == {row["name"] for row in rows})
    for row in rows:
        target = value[row["name"]]
        require(
            type(target) is dict and set(target) == {"boot_id", "agent", "containerd", "kubelet"}
        )
        require(target["boot_id"] == row["expected"]["boot_id"])
        for name in ("agent", "containerd", "kubelet"):
            require(type(target[name]) is dict and set(target[name]) == {"pid", "start_ticks"})
            require(all(type(v) is int and v > 1 for v in target[name].values()))
        require(len({target[n]["pid"] for n in ("agent", "containerd", "kubelet")}) == 3)
    return value


def await_reply(session):
    while True:
        try:
            return session.receive()
        except TimeoutError:
            print(
                json.dumps(
                    dict(state="SameOriginalReplyPending", automatic_retry=False, **AUTHORITY)
                ),
                flush=True,
            )


def ready(current, row):
    """Current named metadata only; not physical, storage or allocation proof."""
    current(row)
    result = subprocess.run(
        [
            current.value["kubectl"],
            "--kubeconfig",
            current.value["kubeconfig"],
            "--cache-dir=" + str(current.cache),
            "--request-timeout=10s",
            "get",
            "node/" + row["name"],
            '-o=jsonpath={range .status.conditions[?(@.type=="Ready")]}{.status}{end}',
        ],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        timeout=40,
        env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"},
    )
    require(result.returncode == 0 and result.stdout == b"True")
    current(row)


def check_node(row, target, current, directory, *, restart):
    ready(current, row)
    owner = OriginalSSHInstallerTransport(
        row["plan"],
        lambda: current(row),
        directory,
        sudo_password_reader=lambda _: terminal_password(
            row["name"] + " sudo 비밀번호 (저장 안 함): "
        ),
        purpose="kubelet-control",
    )
    try:
        try:
            session = owner.launch_once(lambda: None, row["expected"])
        except SudoAuthenticationPending:
            while True:
                try:
                    session = owner.finish_authentication()
                    break
                except SudoAuthenticationPending:
                    print(
                        json.dumps(
                            dict(node=row["name"], state="SameAuthenticationPending", **AUTHORITY)
                        ),
                        flush=True,
                    )
        session.send(target)
        assert owner.child is not None
        held = await_reply(session)
        save(directory, "held.json", held, owner.evidence_pin)
        owner.current()
        session.send(
            dict(operation="restart-once" if restart else "close", held_sha256=held["held_sha256"])
        )
        reply = await_reply(session)
        save(directory, "reply.json", reply, owner.evidence_pin)
        while True:
            try:
                terminal = session.receive_terminal()
                break
            except TimeoutError:
                print(
                    json.dumps(dict(node=row["name"], state="SameTerminalPending", **AUTHORITY)),
                    flush=True,
                )
        save(directory, "retained-terminal.json", terminal, owner.evidence_pin)
        owner.child.stdin.close()
        # Only wait on the SAME SSH process. No signal, reconnect or relaunch.
        while True:
            try:
                code = owner.child.wait(timeout=30)
                break
            except subprocess.TimeoutExpired:
                print(
                    json.dumps(dict(node=row["name"], state="SameSSHExitPending", **AUTHORITY)),
                    flush=True,
                )
        require(code == 0)
        owner.current()  # Named node identity/boot still current, not a Ready claim.
        # Read-only recovery polling, never another signal or SSH launch.
        deadline = time.monotonic() + 45
        while True:
            try:
                ready(current, row)
                break
            except ValueError:
                if time.monotonic() >= deadline:
                    raise
                time.sleep(1)
        return dict(
            node=row["name"],
            state=reply["state"],
            same_original_SSH_exit=code,
            same_peer_pid=held["peer_pid"] == reply["peer_pid"],
            kubelet_signal_requested=restart,
            remote_session=owner.remote["session"],
            node_ready_verified=False,
            node_ready_metadata_observed=True,
            native_bootstrap_sent=False,
            retained_remote_terminal_inspected=True,
            **AUTHORITY,
        )
    finally:
        if owner.child is not None and not owner.child.stdin.closed:
            owner.child.stdin.close()  # Only this GPU-free diagnostic's input.


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", required=True, type=Path)
    parser.add_argument("--plan-sha256", required=True)
    parser.add_argument("--targets", required=True, type=Path)
    parser.add_argument("--targets-sha256", required=True)
    parser.add_argument("--directory", required=True, type=Path)
    parser.add_argument("--restart-kubelet-once", action="store_true")
    args = parser.parse_args(argv)
    try:
        current = Current(args.plan, args.plan_sha256)
        targets = read_targets(args.targets, args.targets_sha256, current.value["nodes"])
        for row in current.value["nodes"]:
            current(row)
        with open("/dev/tty", "w") as tty:
            require(tty.isatty())
        directory = create_directory(args.directory)
        pin = directory_pin(directory)
        save(
            directory,
            "check-intent.json",
            dict(
                profile=PROFILE,
                plan_sha256=args.plan_sha256,
                targets_sha256=args.targets_sha256,
                kubelet_signal_requested=args.restart_kubelet_once,
                automatic_retry=False,
                **AUTHORITY,
            ),
            pin,
        )
        results = []
        for row in current.value["nodes"]:
            # Re-read the target pin immediately before each distinct node.
            require(
                read_targets(args.targets, args.targets_sha256, current.value["nodes"]) == targets
            )
            result = check_node(
                row,
                targets[row["name"]],
                current,
                directory / row["name"],
                restart=args.restart_kubelet_once,
            )
            save(directory, row["name"] + "-result.json", result, pin)
            results.append(result)
            print(json.dumps(result, sort_keys=True), flush=True)
            require(
                result["state"]
                == ("ReplacementObserved" if args.restart_kubelet_once else "ClosedWithoutRestart")
            )
        save(directory, "result.json", dict(profile=PROFILE, results=results, **AUTHORITY), pin)
        return 0
    except (Exception, KeyboardInterrupt):
        print(
            json.dumps(dict(state="RejectedOrUncertain", automatic_retry=False, **AUTHORITY)),
            flush=True,
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
