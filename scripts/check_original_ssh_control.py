"""Operator-terminal SSH/sudo check, no bootstrap, GPU or service changes.

Uses the existing original SSH transport/root wrapper, then closes its own
input BEFORE sending any native bootstrap. SSH exit is never an original-child
terminal receipt. Existing remote session/stage and private stderr are retained.
"""

import argparse
import hashlib
import json
import os
import re
import select
import stat
import subprocess
from pathlib import Path
from uuid import UUID

from gpu_platform_agent.strict_json import decode_json
from gpu_platform_evidence import canonical

from scripts.release_pilot_kubernetes_bundle import _write_new
from scripts.runtime_evidence_directory import create_directory, current_directory, directory_pin
from scripts.runtime_host_relay_transport import validate_plan as validate_relay_plan
from scripts.runtime_ssh_installer_transport import OriginalSSHInstallerTransport, command, file_pin
from scripts.runtime_sudo_authentication import SudoAuthenticationPending, terminal_password

PROFILE = "gpu-platform-original-ssh-no-bootstrap-check/v1"
HOST_RELAY_PROFILE = "gpu-platform-original-host-relay-current/v1"
_transport = OriginalSSHInstallerTransport
_query = subprocess.run
AUTHORITY = dict(
    native_bootstrap_sent=False,
    service_changed=False,
    GPU_invoked=False,
    original_child_terminal_verified=False,
    kubelet_restart_survival_verified=False,
    physical_return_verified=False,
    settlement_authorized=False,
)
PROJECTION = (
    '{range .items[*]}{.kind}{"\\t"}{.metadata.name}{"\\t"}{.metadata.uid}{"\\t"}'
    '{.status.nodeInfo.bootID}{"\\t"}{.metadata.deletionTimestamp}{"\\n"}{end}'
)


def require(value):
    if not value:
        raise ValueError("OriginalSSHCheckRejected")


def read_plan(path, expected_sha256):
    path = Path(path)
    require(re.fullmatch(r"[a-f0-9]{64}", expected_sha256) is not None)
    before = file_pin(path, private=True)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        info = os.fstat(fd)
        require(
            before
            == (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_size, info.st_mtime_ns)
        )
        require(0 < info.st_size <= 65536)
        raw = os.read(fd, 65537)
        require(len(raw) == info.st_size and file_pin(path, private=True) == before)
        after = os.fstat(fd)
        require(
            before
            == (
                after.st_dev,
                after.st_ino,
                after.st_mode,
                after.st_uid,
                after.st_size,
                after.st_mtime_ns,
            )
        )
    finally:
        os.close(fd)
    require(hashlib.sha256(raw).hexdigest() == expected_sha256)
    value = decode_json(raw, "SSH check plan")
    require(
        type(value) is dict
        and set(value) == {"profile", "kubectl", "kubectl_sha256", "kubeconfig", "nodes"}
    )
    require(
        value["profile"] in {PROFILE, HOST_RELAY_PROFILE}
        and type(value["nodes"]) is list
        and len(value["nodes"]) in {1, 2}
    )
    require(len({row["name"] for row in value["nodes"]}) == len(value["nodes"]))
    require(len({row["expected"]["attempt_id"] for row in value["nodes"]}) == len(value["nodes"]))
    for row in value["nodes"]:
        require(type(row) is dict and set(row) == {"name", "plan", "expected"})
        require(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", row["name"]) is not None)
        if value["profile"] == HOST_RELAY_PROFILE:
            validate_relay_plan(row["plan"])
        else:
            require(row["plan"]["sudo"] is True and row["plan"]["user"] != "root")
            command(row["plan"])
        expected = row["expected"]
        require(
            set(expected)
            == {
                "cluster_uid",
                "node_uid",
                "boot_id",
                "namespace",
                "namespace_uid",
                "executor_subject",
                "attempt_id",
            }
        )
        require(
            re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", expected["namespace"]) is not None
        )
        require(expected["namespace"] != "kube-system")
        require(
            type(expected["executor_subject"]) is str
            and 0 < len(expected["executor_subject"]) <= 256
        )
        for key in ("cluster_uid", "node_uid", "boot_id", "namespace_uid", "attempt_id"):
            require(str(UUID(expected[key])) == expected[key])
        require(
            expected["boot_id"] == row["plan"]["boot_id"]
            and expected["attempt_id"] == row["plan"]["attempt_id"]
        )
    binary = Path(value["kubectl"])
    require(binary.is_absolute() and binary.resolve() == binary and binary.name == "kubectl")
    info = binary.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_uid == 0 and not info.st_mode & 0o022)
    require(hashlib.sha256(binary.read_bytes()).hexdigest() == value["kubectl_sha256"])
    credentials = (
        *file_pin(value["kubeconfig"], private=True),
        Path(value["kubeconfig"]).lstat().st_ctime_ns,
    )
    return value, before, credentials


class Current:
    """Live GET/self identity guard, NOT central execution authorization."""

    def __init__(self, path, digest):
        self.path, self.digest = Path(path), digest
        self.value, self.plan_pin, self.credentials_pin = read_plan(path, digest)
        self.record = canonical(self.value)
        self.parent_pin = directory_pin(self.path.parent)
        self.cache = self.path.parent / "kubectl-cache"
        if not self.cache.exists():
            create_directory(self.cache)
        self.cache_pin = directory_pin(self.cache)

    def native_current(self, row):
        """Recheck MANAGEMENT identity for a separately bound native row.

        The original plan's diagnostic namespace/subject are not execution
        credentials. Keep its live checks unchanged; translate only an exact
        transport/host binding, allowing the new native attempt's own UUID.
        Native namespace/subject/token authorization stays in the native frame.
        This method neither authenticates that subject nor sends any packet.
        """
        require(type(row) is dict and set(row) == {"name", "plan", "expected"})
        before = canonical(row)
        matches = [v for v in self.value["nodes"] if v["name"] == row["name"]]
        require(len(matches) == 1)
        original = matches[0]
        if self.value["profile"] == HOST_RELAY_PROFILE:
            validate_relay_plan(row["plan"])
        else:
            command(row["plan"], purpose="native")
        require(
            {k: v for k, v in row["plan"].items() if k != "attempt_id"}
            == {k: v for k, v in original["plan"].items() if k != "attempt_id"}
        )
        expected = row["expected"]
        require(type(expected) is dict and set(expected) == set(original["expected"]))
        require(
            all(
                expected[k] == original["expected"][k]
                for k in ("cluster_uid", "node_uid", "boot_id")
            )
            and expected["attempt_id"] == row["plan"]["attempt_id"]
            and type(expected["namespace"]) is str
            and re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", expected["namespace"])
            is not None
            and expected["namespace"] != "kube-system"
            and type(expected["executor_subject"]) is str
            and 0 < len(expected["executor_subject"]) <= 256
        )
        require(str(UUID(expected["namespace_uid"])) == expected["namespace_uid"])
        # __call__ reopens/rechecks the pinned plan and credential, authenticates
        # its ORIGINAL subject and reads its ORIGINAL node/namespace/cluster.
        result = self(original)
        require(result is True and canonical(row) == before)
        return True

    def __call__(self, row):
        current_directory(self.path.parent, self.parent_pin)
        current_directory(self.cache, self.cache_pin)
        require(canonical(self.value) == self.record)
        value, pin, credentials = read_plan(self.path, self.digest)
        require(
            canonical(value) == self.record
            and pin == self.plan_pin
            and credentials == self.credentials_pin
        )
        require(row in value["nodes"])
        base = [
            value["kubectl"],
            "--kubeconfig",
            value["kubeconfig"],
            "--cache-dir=" + str(self.cache),
            "--request-timeout=10s",
        ]

        def query(args):
            result = _query(
                base + args,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                timeout=40,
                env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"},
            )
            require(result.returncode == 0 and len(result.stdout) <= 16384)
            return result.stdout

        expected = row["expected"]
        who = decode_json(query(["auth", "whoami", "-o", "json"]), "current SSH-check subject")
        require(who["status"]["userInfo"]["username"] == expected["executor_subject"])
        raw = query(
            [
                "get",
                "node/" + row["name"],
                "namespace/" + expected["namespace"],
                "namespace/kube-system",
                "-o=jsonpath=" + PROJECTION,
            ]
        )
        lines = [line.split("\t") for line in raw.decode().splitlines()]
        require(len(lines) == 3 and all(len(line) == 5 and not line[4] for line in lines))
        observed = {(line[0], line[1]): (line[2], line[3]) for line in lines}
        require(
            observed
            == {
                ("Node", row["name"]): (expected["node_uid"], expected["boot_id"]),
                ("Namespace", expected["namespace"]): (expected["namespace_uid"], ""),
                ("Namespace", "kube-system"): (expected["cluster_uid"], ""),
            }
        )
        if value["profile"] == HOST_RELAY_PROFILE:
            addresses = (
                query(
                    [
                        "get",
                        "node/" + row["name"],
                        "-o=jsonpath={.status.addresses[?(@.type=='InternalIP')].address}",
                    ]
                )
                .decode()
                .split()
            )
            require(row["plan"]["host"] in addresses)
        again, pin, credentials = read_plan(self.path, self.digest)
        require(
            canonical(again) == self.record
            and canonical(self.value) == self.record
            and row in again["nodes"]
            and pin == self.plan_pin
            and credentials == self.credentials_pin
        )
        current_directory(self.path.parent, self.parent_pin)
        current_directory(self.cache, self.cache_pin)
        return True


def save(directory, name, value, pin):
    current_directory(directory, pin)
    _write_new(directory / name, canonical(value) + b"\n", 0o600)
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    current_directory(directory, pin)


def check_node(row, current, directory):
    """No native packet is constructed or sent, including after auth errors."""
    owner = _transport(
        row["plan"],
        lambda: current(row),
        directory,
        sudo_password_reader=lambda _: terminal_password(
            row["name"] + " sudo 비밀번호 (저장 안 함): "
        ),
    )
    authenticated = False
    failure = False
    try:
        try:
            startup = owner.launch_once(lambda: None, row["expected"], timeout=30)
        except SudoAuthenticationPending:
            # The CLI stays alive on the original handle, never reconnects.
            while True:
                print(
                    json.dumps(dict(node=row["name"], state="AuthenticationPending", **AUTHORITY)),
                    flush=True,
                )
                try:
                    startup = owner.finish_authentication(timeout=30)
                    break
                except SudoAuthenticationPending:
                    continue
        require(not startup.write_attempted and not startup.sent and startup.ready is None)
        owner.current()
        authenticated = True
    except (Exception, KeyboardInterrupt):
        failure = True  # Do not persist/print exception text or auth diagnostics.
    finally:
        if owner.child is not None:
            owner.child.stdin.close()  # Only our input; never signal/restart a process.
    code = None
    if owner.child is not None:
        unexpected = False
        eof = False
        while code is None:
            if not eof:
                readable, _, _ = select.select([owner.child.stdout], [], [], 1)
                if readable:
                    raw = os.read(owner.child.stdout.fileno(), 4096)
                    unexpected = unexpected or bool(raw)
                    eof = not raw
                code = owner.child.poll()
            else:
                try:
                    code = owner.child.wait(timeout=30)
                except subprocess.TimeoutExpired:
                    print(
                        json.dumps(
                            dict(node=row["name"], state="OriginalSSHExitPending", **AUTHORITY)
                        ),
                        flush=True,
                    )
        # Drain available unexpected bytes without persisting or printing them.
        while not eof and select.select([owner.child.stdout], [], [], 0)[0]:
            raw = os.read(owner.child.stdout.fileno(), 4096)
            unexpected = unexpected or bool(raw)
            eof = not raw
        failure = failure or unexpected
        if owner.authentication is not None and owner.authentication.drainer is not None:
            owner.authentication.drainer.join(timeout=5)
        owner.child.stdout.close()
        if owner.child.stderr is not None:
            owner.child.stderr.close()
    # Native LAUNCHER intentionally receives EOF, not a packet: its local
    # SSH/wrapper exit is normally 1. This is NOT a native or GPU failure/success.
    state = (
        "AuthenticatedNoBootstrap" if authenticated and not failure and code == 1 else "Rejected"
    )
    return dict(
        node=row["name"],
        state=state,
        SSH_exit_code=code,
        remote_session=owner.remote["session"],
        remote_stage=owner.remote["stage"],
        retained_remote_original_terminal_not_read=True,
        **AUTHORITY,
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--plan-sha256", required=True)
    parser.add_argument("--directory", type=Path)
    parser.add_argument("--validate-only", action="store_true")
    args = parser.parse_args(argv)
    try:
        current = Current(args.plan, args.plan_sha256)
        require(args.validate_only or args.directory is not None)
        for row in current.value["nodes"]:
            current(row)
        if args.validate_only:
            print(
                json.dumps(
                    dict(
                        profile=PROFILE,
                        state="CurrentPlanChecked",
                        nodes=len(current.value["nodes"]),
                        SSH_launched=False,
                        **AUTHORITY,
                    )
                ),
                flush=True,
            )
            return 0
        with open("/dev/tty", "w") as tty:
            require(tty.isatty())
        directory = create_directory(args.directory)
        pin = directory_pin(directory)
        save(
            directory,
            "check-intent.json",
            dict(profile=PROFILE, plan_sha256=args.plan_sha256, automatic_retry=False, **AUTHORITY),
            pin,
        )
        results = []
        for row in current.value["nodes"]:
            current(row)
            result = check_node(row, current, directory / row["name"])
            save(directory, row["name"] + "-result.json", result, pin)
            print(json.dumps(result, sort_keys=True), flush=True)
            results.append(result)
            if result["state"] != "AuthenticatedNoBootstrap":
                break  # No other destination or credential fallback.
        ok = len(results) == len(current.value["nodes"]) and all(
            r["state"] == "AuthenticatedNoBootstrap" for r in results
        )
        save(
            directory,
            "result.json",
            dict(
                profile=PROFILE,
                all_nodes_authenticated_no_bootstrap=ok,
                results=results,
                **AUTHORITY,
            ),
            pin,
        )
        return 0 if ok else 2
    except (Exception, KeyboardInterrupt):
        print(
            json.dumps(
                dict(
                    profile=PROFILE, state="Rejected", code="OriginalSSHCheckRejected", **AUTHORITY
                )
            ),
            flush=True,
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
