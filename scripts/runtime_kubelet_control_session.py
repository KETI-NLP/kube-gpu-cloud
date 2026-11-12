"""Distinct GPU-free session on original pipes, never OriginalInstallerStartup."""

import hashlib
import os

from gpu_platform_agent.strict_json import decode_json
from gpu_platform_evidence import canonical

from scripts.runtime_kubelet_control_peer import AUTHORITY, PROFILE, require
from scripts.runtime_original_installer_port import OriginalInstallerPort
from scripts.runtime_retained_installer_stream import encoded


class KubeletControlSession:
    def __init__(self, child, current, *, timeout=30):
        self.port = OriginalInstallerPort(child, lambda: None, timeout=timeout)
        self.current = current
        self.policy = id(current)
        self.port_policy = id(self.port)
        self.pending = None
        self.poisoned = False
        self.held = None
        self.held_pin = None
        self.finished = False
        self.reply_hashes = []
        self.terminal = None

    def send(self, value):
        self.port._owner()
        require(id(self.port) == self.port_policy)
        require(not self.poisoned and self.pending is None and not self.finished)
        require(id(self.current) == self.policy)
        self.current()
        self.port._owner()
        require(id(self.current) == self.policy and id(self.port) == self.port_policy)
        if self.held is None:
            require(
                type(value) is dict and set(value) == {"boot_id", "agent", "containerd", "kubelet"}
            )
            for name in ("agent", "containerd", "kubelet"):
                require(type(value[name]) is dict and set(value[name]) == {"pid", "start_ticks"})
                require(all(type(v) is int and v > 1 for v in value[name].values()))
            operation = "Held"
        else:
            require(canonical(self.held) == self.held_pin)
            require(
                value == dict(operation="close", held_sha256=self.held["held_sha256"])
                or value == dict(operation="restart-once", held_sha256=self.held["held_sha256"])
            )
            operation = value["operation"]
        self.pending = operation  # Consumed before any write, including partial failure.
        self.request = canonical(value)
        try:
            raw = self.request + b"\n"
            require(os.write(self.port.stdin.fileno(), raw) == len(raw))
        except BaseException:
            self.poisoned = True
            raise

    def receive(self):
        self.port._owner()
        require(id(self.port) == self.port_policy)
        require(not self.poisoned and self.pending is not None and id(self.current) == self.policy)
        self.current()
        try:
            wire, value = self.port._line_with_raw()
            require(type(value) is dict and value["profile"] == PROFILE)
            require(all(value.get(k) is v for k, v in AUTHORITY.items()))
            if self.pending == "Held":
                require(
                    value["state"] == "Held"
                    and type(value["peer_pid"]) is int
                    and value["peer_pid"] > 1
                )
                record = dict(boot_id=value["boot_id"], identities=value["identities"])
                request = decode_json(self.request, "control target")
                require(record["boot_id"] == request["boot_id"] and len(record["identities"]) == 3)
                for actual, name, comm in zip(
                    record["identities"],
                    ("agent", "containerd", "kubelet"),
                    ("rke2", "containerd", "kubelet"),
                    strict=True,
                ):
                    require(all(actual[k] == request[name][k] for k in ("pid", "start_ticks")))
                    require(
                        actual["comm"] == comm
                        and actual["cgroup"] == "0::/system.slice/rke2-agent.service"
                    )
                    require(
                        actual["parent_pid"] == (1 if name == "agent" else request["agent"]["pid"])
                    )
                require(hashlib.sha256(canonical(record)).hexdigest() == value["held_sha256"])
                self.held = decode_json(canonical(value), "held control reply")
                self.held_pin = canonical(self.held)
            else:
                assert self.held is not None
                require(canonical(self.held) == self.held_pin)
                require(
                    value["peer_pid"] == self.held["peer_pid"]
                    and value["held_sha256"] == self.held["held_sha256"]
                )
                require(
                    value["state"]
                    in (
                        {"ClosedWithoutRestart"}
                        if self.pending == "close"
                        else {"ReplacementObserved", "RestartUncertain"}
                    )
                )
                self.finished = True
            self.current()
        except TimeoutError:
            raise  # Same pending frame and buffer only; never resend.
        except BaseException:
            self.poisoned = True
            raise
        self.pending = None
        self.reply_hashes.append(hashlib.sha256(wire).hexdigest())
        return value

    def receive_terminal(self):
        """Same wrapper's post-relay inspection; metadata, never GPU terminal."""
        self.port._owner()
        require(id(self.port) == self.port_policy and id(self.current) == self.policy)
        require(self.finished and not self.poisoned and self.terminal is None)
        self.current()
        try:
            answer = self.port._line()
            require(type(answer) is dict and set(answer) == {"event", "inspection"})
            require(answer["event"] == "RetainedControlTerminal")
            value = answer["inspection"]
            require(value["profile"] == "gpu-platform-retained-installer-inspection/v1")
            require(
                value["state"] == "TerminalRecorded" and value["historical_metadata_only"] is True
            )
            require(value["original_child_exit_code_recorded"] == 0 and value["reply_count"] == 2)
            require(value["directory_matches_original_pin"] is True)
            require(
                value["reply_inventory_sha256"]
                == hashlib.sha256(encoded(self.reply_hashes)).hexdigest()
            )
            require(
                all(
                    value.get(k) is False
                    for k in (
                        "execution_enabled",
                        "original_process_live_verified",
                        "original_process_end_verified",
                        "physical_return_verified",
                        "settlement_authorized",
                    )
                )
            )
            require(value["transport_flags_recorded"]["delivery_lost"] is False)
            require(value["transport_flags_recorded"]["input_uncertain"] is False)
            self.current()
        except TimeoutError:
            raise
        except BaseException:
            self.poisoned = True
            raise
        self.terminal = canonical(value)
        return value
