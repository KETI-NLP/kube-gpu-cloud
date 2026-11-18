"""GPU-free acceptance for the installed socket and a single RKE2 kubelet change."""

import hashlib
import inspect
import json

from scripts import runtime_kubelet_control_peer as peer

_PROBE = """
PHASE = "Identity"


def find_child(agent, name):
    results = []
    for row in Path("/proc").iterdir():
        if not row.name.isdecimal():
            continue
        try:
            if (row / "comm").read_text().strip() != name:
                continue
            value = identity(int(row.name), with_digest=False)
        except (OSError, ValueError, StopIteration):
            continue
        if value["parent_pid"] == agent and value["cgroup"] == CGROUP:
            results.append(value)
    require(len(results) == 1)
    return results[0]


def read_record(path, seconds=10):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        try:
            return json.loads(path.read_bytes())
        except (FileNotFoundError, json.JSONDecodeError):
            time.sleep(0.1)
    raise TimeoutError("HostSocketProbeObservationTimeout")


def probe(config):
    import socket
    import subprocess
    from contextlib import ExitStack
    from uuid import UUID

    global PHASE
    require(os.getresuid() == (0, 0, 0))
    prefix = Path(config["prefix"])
    require(
        hashlib.sha256((prefix / "manifest.json").read_bytes()).hexdigest()
        == config["manifestSHA"]
    )
    require(Path("/etc/hostname").read_text().strip() == config["name"])
    boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    require(boot == config["bootID"])
    attempt = UUID(config["attempt"])
    session = prefix / "state" / ("service-control-" + attempt.hex)
    require(not os.path.lexists(session))
    PHASE = "Connect"
    with ExitStack() as stack:
        sock = stack.enter_context(socket.socket(socket.AF_UNIX, socket.SOCK_STREAM))
        sock.settimeout(10)
        sock.connect("/run/gpu-platform-runtime/session.sock")
        sock.sendall(f"{attempt} {boot}\\n".encode())
        PHASE = "ObserveOwner"
        launch = read_record(session / "launched.json")
        intent = read_record(session / "stream-intent.json")
        for pidname in ("original_wrapper_pid", "original_child_pid"):
            require(launch[pidname] == intent[pidname])
        owner_fds = [
            os.pidfd_open(launch["original_wrapper_pid"]),
            os.pidfd_open(launch["original_child_pid"]),
        ]
        for fd in owner_fds:
            stack.callback(os.close, fd)
        require(not select.select(owner_fds, [], [], 0)[0])
        result = {"state": "SameHostSocket"}
        original = {}
        if config["restart"]:
            PHASE = "ReadAgentPID"
            agent_pid = int(subprocess.check_output([
                "/usr/bin/systemctl", "show", "-P", "MainPID", "rke2-agent.service"
            ], timeout=8))
            PHASE = "IdentifyHostProcesses"
            agent = identity(agent_pid, with_digest=False)
            containerd = find_child(agent_pid, "containerd")
            original = find_child(agent_pid, "kubelet")
            PHASE = "HoldKubeletPidfd"
            agent_handle = Held(agent_pid, agent["start_ticks"], "rke2", 1)
            stack.callback(agent_handle.close)
            daemon_handle = Held(containerd["pid"], containerd["start_ticks"], "containerd", agent_pid)
            stack.callback(daemon_handle.close)
            kubelet_handle = Held(original["pid"], original["start_ticks"], "kubelet", agent_pid)
            stack.callback(kubelet_handle.close)
            marker = prefix / "state" / ("service-probe-" + attempt.hex)
            marker.mkdir(mode=0o700)
            token = hashlib.sha256(encoded(launch)).hexdigest()
            PHASE = "AwaitReplacement"
            result = restart_once(marker, token, agent_handle, daemon_handle, kubelet_handle)
            require(result["state"] == "ReplacementObserved")
        PHASE = "ChallengeOriginal"
        require(not select.select(owner_fds, [], [], 0)[0])
        require(read_record(session / "launched.json") == launch)
        # Challenge the same installed parser with known invalid code. It must
        # reject before executing any native frame or contacting the GPU.
        sock.sendall(b'{"code":"pass"}\\n{}\\n')
        sock.shutdown(socket.SHUT_WR)
        require(sock.recv(1) == b"")
        terminal = read_record(session / "terminal.json")
        require(terminal["original_child_exit_code"] == 1 and terminal["replies"] == 0)
        stderr = (session / "stderr.private.log").read_bytes()
        require(b"InstalledNativeBootstrapRejected" in stderr)
    return {
        "node": config["name"], "boot_matches": True,
        "state": result["state"], "original_kubelet_pid": original.get("pid"),
        "replacement_kubelet_pid": result.get("replacement", {}).get("pid"),
        "same_wrapper_pid": launch["original_wrapper_pid"],
        "same_child_pid": launch["original_child_pid"],
        "challenge_rejected_after_original_continuity": True,
        **AUTHORITY,
    }


if __name__ == "__main__":
    os.umask(0o077)
    try:
        print(json.dumps(probe(json.loads(sys.argv[1]))), flush=True)
    except (OSError, ValueError, KeyError, StopIteration, subprocess.SubprocessError) as exc:
        print(json.dumps(dict(state="HostSocketProbeRejectedOrUncertain", phase=PHASE,
              error=type(exc).__name__, errno=getattr(exc, "errno", None))), flush=True)
        raise SystemExit(1) from None
"""


def payload(config):
    """Produce the standalone source and pin its exact bytes for one Job."""
    source = inspect.getsource(peer) + "\nimport subprocess\n" + _PROBE
    compile(source, "<runtime-host-socket-probe>", "exec")
    return source, json.dumps(config, sort_keys=True), hashlib.sha256(source.encode()).hexdigest()
