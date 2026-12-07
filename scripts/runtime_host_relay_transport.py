"""One original binary session through an independently hosted, pinned TLS relay."""

import hashlib
import hmac
import ipaddress
import json
import os
import re
import socket
import ssl
import stat
import subprocess
import sys
from contextlib import ExitStack
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import UUID

from gpu_platform_agent.runtime_gpu_host_plan import identity
from gpu_platform_evidence import canonical, digest

from scripts.release_pilot_kubernetes_bundle import _write_new
from scripts.runtime_evidence_directory import create_directory, current_directory, directory_pin
from scripts.runtime_host_relay_client import S1_PENDING
from scripts.runtime_original_installer_startup import (
    OriginalInstallerStartup,
    verify_prepared_images,
)


class OriginalHostS1Pending(ValueError):
    """The pinned relay has an active stream whose first S1 is still pending."""


class HostPreparationEnded(ValueError):
    def __init__(self, record):
        super().__init__("HostPreparationEnded")
        self.record = record


def require(value):
    if not value:
        raise ValueError("OriginalHostRelayTransportRejected")


def pin_file(path):
    path = Path(path)
    require(path.is_absolute() and path.resolve() == path)
    info = path.lstat()
    require(
        stat.S_ISREG(info.st_mode)
        and info.st_uid == os.geteuid()
        and not info.st_mode & 0o077
        and info.st_nlink == 1
        and 0 < info.st_size <= 65536
    )
    return info.st_dev, info.st_ino, info.st_ctime_ns, info.st_mtime_ns, info.st_size


def validate_plan(plan):
    require(
        type(plan) is dict
        and set(plan) == {"host", "prefix", "manifest_sha256", "boot_id", "attempt_id"}
    )
    require(str(ipaddress.ip_address(plan["host"])) == plan["host"])
    require(re.fullmatch(r"/var/lib/gpu-platform/runtime-pilot-[a-f0-9]{32}", plan["prefix"]))
    require(re.fullmatch(r"[a-f0-9]{64}", plan["manifest_sha256"]))
    for field in ("attempt_id", "boot_id"):
        require(str(UUID(plan[field])) == plan[field])


def command(plan, relay):
    validate_plan(plan)
    require(
        type(relay) is dict
        and set(relay) == {"port", "hostname", "server_sha256", "ca", "certificate", "key"}
    )
    require(type(relay["port"]) is int and 0 < relay["port"] < 65536)
    require(re.fullmatch(r"[a-z0-9][a-z0-9.-]{1,251}[a-z0-9]", relay["hostname"]))
    require(re.fullmatch(r"[a-f0-9]{64}", relay["server_sha256"]))
    files = tuple(pin_file(relay[k]) for k in ("ca", "certificate", "key"))
    program = Path(__file__).with_name("runtime_host_relay_client.py")
    options = {
        "address": plan["host"],
        "attempt": plan["attempt_id"],
        "boot": plan["boot_id"],
        **relay,
    }
    argv = [sys.executable, "-I", "-B", str(program)]
    for key, value in options.items():
        argv.extend(("--" + key.replace("_", "-"), str(value)))
    return tuple(argv), files


def read_s1(plan, relay, pinned):
    """Read one retained frame without opening a launch stream or providing stdin."""
    require(command(plan, relay) == pinned)
    result = subprocess.run(
        [*pinned[0], "--read-s1"],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        timeout=30,
        env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"},
    )
    require(command(plan, relay) == pinned)
    if result.returncode == S1_PENDING and not result.stdout:
        raise OriginalHostS1Pending("OriginalHostS1Pending")
    require(result.returncode == 0)
    wire = result.stdout
    require(0 < len(wire) <= 2 * 1024**2 + 1 and wire.endswith(b"\n") and wire.count(b"\n") == 1)
    return wire


def preparation_receipt(plan, offer, wire):
    require(0 < len(wire) <= (65536 if "host_inputs" in offer else 4096))
    receipt = json.loads(wire)
    peer = receipt.get("cri_peer_sha256")
    require(isinstance(peer, str) and re.fullmatch(r"[a-f0-9]{64}", peer))
    journal = receipt["journal"]
    require(
        set(journal)
        == {
            "contract",
            "directory",
            "directory_pin",
            "header_sha256",
            "event_head",
            "runtime_attempted",
            "allocation_fence_release_accounting_authority",
        }
    )
    require(journal["contract"] == "gpu-platform-first-bootstrap-journal/v1")
    require(
        journal["directory"]
        == str(Path(plan["prefix"]) / "state/journal/host" / plan["attempt_id"])
    )
    require(
        journal["runtime_attempted"] is False
        and journal["allocation_fence_release_accounting_authority"] is False
    )
    require(all(re.fullmatch(r"[a-f0-9]{64}", journal[k]) for k in ("header_sha256", "event_head")))
    pin = journal["directory_pin"]
    require(
        set(pin) == {"device", "inode", "owner", "mode"}
        and all(type(v) is int for v in pin.values())
    )
    require(
        pin["device"] >= 0 and pin["inode"] > 0 and pin["owner"] == 0 and pin["mode"] == 0o40700
    )
    extra = (
        {"execution_input_sha256": digest(offer["execution_input"])}
        if "execution_input" in offer
        else {}
    )
    if "host_inputs" in offer:
        source = receipt["host_originals"]
        require(
            set(source)
            == {
                "actor",
                "init",
                "kubelet",
                "primary",
                "startup",
                "prepared_route",
                "prepared_images",
            }
        )
        require(
            source["init"] == offer["host_inputs"]["init"] and source["kubelet"] == offer["kubelet"]
        )
        processes = [identity(source[k]) for k in ("init", "kubelet", "primary", "actor")]
        require(processes[0].pid == 1 and len({p.pid for p in processes}) == 4)
        require(all(p.boot_id == plan["boot_id"] and p.uid == p.gid == 0 for p in processes))
        require(
            digest(source["primary"]) == peer
            and digest(source["prepared_images"]) == offer["request"]["prepared_images_sha256"]
        )
        verify_prepared_images(source["prepared_images"], offer["images"])
        route = source["prepared_route"]
        attempt = UUID(plan["attempt_id"])
        require(
            set(route) == {"directory", "listener", "plan_sha256", "baseline_sha256"}
            and route["baseline_sha256"] == digest(offer["host_inputs"]["route_expected"])
            and re.fullmatch(r"[a-f0-9]{64}", route["plan_sha256"])
        )
        require(
            route["directory"]
            == "/var/lib/rancher/rke2/agent/etc/kubelet.conf.d/.gpu-platform-route-" + str(attempt)
        )
        require(
            route["listener"]
            == str(Path(plan["prefix"]) / "state" / ("k-" + attempt.hex[:16] + ".sock"))
        )
        from gpu_platform_agent.runtime_gpu_host_runtime import _startup_inputs

        startup, _ = _startup_inputs(source["startup"])
        j = startup["journal"]
        require(
            startup["execution"] is None
            and j["directory"] == journal["directory"]
            and j["attempt_id"] == str(attempt)
        )
        declaration = j["host_bootstrap"]
        inputs = offer["journal_inputs"]
        require(
            all(
                declaration[k] == inputs[k]
                for k in ("target", "expected_subject", "manager", "link_pin")
            )
        )
        require(
            startup["daemon"]["prefix"] == plan["prefix"]
            and startup["daemon"]["image_store"] == inputs["image_store"]
        )
        stage = Path("/run") / ("gp-original-ssh-stage-preparation-" + attempt.hex)
        require(
            startup["bootstrap_credentials"]
            == {
                "ca_file": str(stage / "bootstrap-ca.pem"),
                "token_file": str(stage / "bootstrap.token"),
                "connect_address": inputs["connect_address"],
            }
        )
        target = declaration["target"]
        require(
            all(target[k] == offer["request"][k] for k in ("node_uid", "boot_id", "cluster_uid"))
        )
        require(target["trial_namespace_uid"] == offer["request"]["namespace_uid"])
        header = dict(
            attempt_id=str(attempt),
            manifest_digest=digest(declaration),
            host_bootstrap=declaration,
            **{k: target[k] for k in ("cluster_uid", "node_uid", "boot_id")},
        )
        require(digest(header) == journal["header_sha256"])
        extra["host_originals"] = source
    require(
        receipt
        == {
            **extra,
            "journal": journal,
            "event": "ReviewedHostHandlesRetained",
            "request_sha256": digest(offer["request"]),
            "attempt_id": plan["attempt_id"],
            "boot_id": plan["boot_id"],
            "kubelet_sha256": digest(offer["kubelet"]),
            "cri_peer_sha256": peer,
            "socket": offer["socket"],
            "prepared_images_sha256": offer["request"]["prepared_images_sha256"],
        }
        and wire == canonical(receipt) + b"\n"
    )
    return receipt


class ReviewedHostSession:
    """A reviewed attempt owns one mutually authenticated preparation stream."""

    def __init__(self, plan, config, pinned, packet, *, kubelet_binary=None):
        self.resources = ExitStack()
        self.plan, self.config, self.pinned = plan, config, pinned
        self.offer = json.loads(packet)
        self.deadline = datetime.fromisoformat(self.offer["request"]["valid_until"])
        self.current()
        require(
            "images" in self.offer
            and len(packet) <= 16384
            and packet == canonical(self.offer) + b"\n"
        )
        address = ipaddress.ip_address(plan["host"])
        require(not (address.is_link_local or address.is_multicast or address.is_unspecified))
        context = ssl.create_default_context(cafile=config["ca"])
        context.minimum_version = ssl.TLSVersion.TLSv1_3
        context.load_cert_chain(config["certificate"], config["key"])
        try:
            raw = self.resources.enter_context(
                socket.create_connection((str(address), config["port"]), timeout=8)
            )
            self.channel = self.resources.enter_context(
                context.wrap_socket(
                    raw, server_hostname=config["hostname"], suppress_ragged_eofs=False
                )
            )
            cert = self.channel.getpeercert(binary_form=True)
            require(hmac.compare_digest(hashlib.sha256(cert).hexdigest(), config["server_sha256"]))
            self.reader = self.resources.enter_context(self.channel.makefile("rb"))
            self.current()
            header = f"prepare {plan['attempt_id']} {plan['boot_id']}\n".encode("ascii")
            if kubelet_binary is None:
                self.channel.sendall(header + packet)
            else:
                require(kubelet_binary["sha256"] == self.offer["kubelet"]["executable_sha256"])
                proposal = (
                    canonical(
                        dict(
                            operation="InspectReviewedKubelet",
                            offer=self.offer,
                            path=kubelet_binary["path"],
                        )
                    )
                    + b"\n"
                )
                require(len(proposal) <= 16384)
                self.channel.sendall(header + proposal)
                self.confirm_kubelet()
            self.s1_wire = None
            self.bound_execution = None
            self.original = None  # Both approved nodes can now measure their images concurrently.
        except BaseException:
            self.resources.close()
            raise

    def current(self):
        require(
            command(self.plan, self.config) == self.pinned and datetime.now(UTC) < self.deadline
        )

    def confirm_kubelet(self):
        from scripts.runtime_reviewed_host_preparation import check_kubelet_incarnation

        raw = self.line()
        reply = json.loads(raw)
        require(
            set(reply) == {"event", "offer_sha256", "kubelet"}
            and reply["event"] == "ReviewedCurrentKubelet"
        )
        check_kubelet_incarnation(identity(self.offer["kubelet"]), identity(reply["kubelet"]))
        offer = {**self.offer, "kubelet": reply["kubelet"]}
        require(reply["offer_sha256"] == digest(offer) and raw == canonical(reply) + b"\n")
        self.current()
        self.channel.sendall(b"confirm " + digest(offer).encode() + b"\n")
        self.offer = offer

    def line(self, *, original_s1=False, expect_terminal=False, closing_deadline=None):
        # Closing an already-open stream can race with expiry of its launch permission.
        # Only close() uses a separate timeout to receive the final two replies.
        deadline = self.deadline if closing_deadline is None else closing_deadline
        left = (deadline - datetime.now(UTC)).total_seconds()
        require(left > 0)
        self.channel.settimeout(min(645, left))
        limit = 65536 if "host_inputs" in self.offer else 4096
        if original_s1:
            limit = 2 * 1024**2 + 1
        wire = self.reader.readline(limit + 1)
        require(0 < len(wire) <= limit and wire.endswith(b"\n"))
        # A terminal can precede the first receipt if the host child failed.
        if not expect_terminal and not original_s1 and b'"RuntimeHostRelayTerminal"' in wire:
            end = json.loads(wire)
            if end.get("event") == "RuntimeHostRelayTerminal":
                self.verify_terminal(end)
                raise HostPreparationEnded(end)
        return wire

    def verify_terminal(self, end):
        require(set(end) == {"event", "attempt_id", "boot_id", "exit_code", "terminal_sha256"})
        require(
            end["event"] == "RuntimeHostRelayTerminal"
            and all(end[k] == self.plan[k] for k in ("attempt_id", "boot_id"))
        )
        require(type(end["exit_code"]) is int and 0 <= end["exit_code"] <= 125)
        require(
            type(end["terminal_sha256"]) is str
            and re.fullmatch(r"[a-f0-9]{64}", end["terminal_sha256"])
        )

    def read(self):
        self.current()
        if self.original is None:
            wire = self.line()
            preparation_receipt(self.plan, self.offer, wire)
            self.current()
            self.original = wire
        self.channel.sendall(b"read-preparation\n")
        require(self.line() == self.original)
        self.current()
        return json.loads(self.original)

    def retain_execution(self, template, executor):
        from scripts.runtime_reviewed_host_preparation import MAX_TEMPLATE_MESSAGE

        self.current()
        require(self.original is not None)
        expected = (
            canonical(
                dict(
                    event="ExecutionInputRetained",
                    preparation_sha256=digest(json.loads(self.original)),
                    template_sha256=digest(template),
                    executor=executor,
                )
            )
            + b"\n"
        )
        if self.bound_execution is None:
            payload = canonical(
                dict(
                    request_sha256=digest(self.offer["request"]),
                    template=template,
                    executor=executor,
                )
            )
            require(0 < len(payload) <= MAX_TEMPLATE_MESSAGE)
            self.channel.sendall(f"bind-template {len(payload)}\n".encode("ascii") + payload)
            require(self.line() == expected)
            self.bound_execution = expected
        require(self.bound_execution == expected)
        self.channel.sendall(b"read-template\n")
        require(self.line() == expected)
        self.current()
        return json.loads(expected)

    def read_owner_s1(self):
        self.current()
        require(self.bound_execution is not None)
        self.channel.sendall(b"read-s1\n")
        wire = self.line(original_s1=True)
        report = json.loads(wire)
        original = report["originals"]
        require(report["event"] == "NativeExecutionBootstrapRetained")
        require(original["controller_execution_input"] == json.loads(self.bound_execution))
        receipt = json.loads(self.original)
        require(all(original.get(k) == v for k, v in receipt["host_originals"].items()))
        require(original["bootstrap_journal"] == receipt["journal"])
        self.current()
        if self.s1_wire is None:
            self.s1_wire = wire
        require(wire == self.s1_wire)
        return wire

    def close(self):
        try:
            closing_deadline = datetime.now(UTC) + timedelta(seconds=8)
            self.channel.settimeout(8)
            self.channel.sendall(b"close\n")
            require(
                json.loads(self.line(closing_deadline=closing_deadline))
                == {"event": "ReviewedHostPreparationClosed", "attempt_id": self.plan["attempt_id"]}
            )
            end = json.loads(self.line(expect_terminal=True, closing_deadline=closing_deadline))
            self.verify_terminal(end)
            if end["exit_code"] != 0:
                raise HostPreparationEnded(end)
            return end
        finally:
            self.resources.close()


class OriginalHostRelayTransport:
    def __init__(self, plan, relay, check_current, directory):
        self.plan, self.relay = dict(plan), dict(relay)
        self.check_current = check_current
        self.policy = command(self.plan, self.relay)
        self.directory = create_directory(Path(directory))
        self.directory_pin = directory_pin(self.directory)
        self.attempted = False
        self.child = None

    def current(self):
        current_directory(self.directory, self.directory_pin)
        require(command(self.plan, self.relay) == self.policy)
        require(self.check_current() is True)
        require(command(self.plan, self.relay) == self.policy)

    def launch_once(self, _fresh_identity, expected, *, timeout=30):
        self.current()
        require(not self.attempted and self.child is None)
        require(all(expected[k] == self.plan[k] for k in ("boot_id", "attempt_id")))
        self.attempted = True
        attempt = UUID(self.plan["attempt_id"]).hex
        _write_new(
            self.directory / "launch-intent.json",
            canonical(
                {
                    "attempt_id": self.plan["attempt_id"],
                    "boot_id": self.plan["boot_id"],
                    "remote_session": self.plan["prefix"] + "/state/service-control-" + attempt,
                    "server_sha256": self.relay["server_sha256"],
                    "automatic_retry": False,
                    "credentials_recorded": False,
                }
            ),
            0o600,
        )
        journal = os.open(self.directory, os.O_DIRECTORY | os.O_RDONLY | os.O_NOFOLLOW)
        try:
            os.fsync(journal)
        finally:
            os.close(journal)
        path = self.directory / "relay.private.log"
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        try:
            self.child = subprocess.Popen(
                self.policy[0],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=fd,
                bufsize=0,
                env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"},
            )
        finally:
            os.close(fd)
        return OriginalInstallerStartup(
            self.child,
            None,  # The same host service can inspect kubelet while kubelet exec is unavailable.
            expected,
            timeout=timeout,
            credential_stage="/run/gp-original-ssh-stage-" + attempt,
            before_send=self.current,
        )
