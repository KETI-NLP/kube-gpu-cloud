"""Loopback control-plane agent with simulated or explicit experimental CPU runtime."""

import argparse
import json
import sqlite3
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from gpu_platform_agent.journal import Journal, ProtocolError, digest, initialize
from gpu_platform_agent.kubernetes_http import KubernetesError


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class Transport:
    def __init__(self, url, agent_id, token, ca_file=None):
        parsed = urllib.parse.urlsplit(url)
        if (
            parsed.scheme not in {"http", "https"}
            or parsed.hostname not in {"127.0.0.1", "::1", "localhost"}
            or parsed.username
            or parsed.password
            or parsed.query
            or parsed.fragment
            or parsed.path not in {"", "/"}
        ):
            raise ProtocolError("local agent requires a loopback HTTP(S) origin")
        if (parsed.scheme == "https") != (ca_file is not None):
            raise ProtocolError("HTTPS requires an explicit CA file; HTTP must not use one")
        self.url = url.rstrip("/") + "/api/v1/agents/" + agent_id
        self.token = token
        handlers = [urllib.request.ProxyHandler({}), NoRedirect()]
        if ca_file is not None:
            handlers.append(
                urllib.request.HTTPSHandler(context=ssl.create_default_context(cafile=str(ca_file)))
            )
        self.http = urllib.request.build_opener(*handlers)

    def request(self, path, body=None):
        request = urllib.request.Request(
            self.url + path,
            data=json.dumps(body).encode() if body is not None else None,
            headers={"Authorization": "Bearer " + self.token, "Content-Type": "application/json"},
        )
        with self.http.open(request, timeout=5) as response:
            raw = response.read(4 * 1024 * 1024 + 1)
            if len(raw) > 4 * 1024 * 1024:
                raise ProtocolError("response too large")
            return json.loads(raw)


def cycle(journal, transport):
    def flush():
        for body in journal.pending():
            reply = transport.request("/observations", body)
            journal.acknowledge(reply["source_id"], reply["ack_seq"])

    # Retain all durable observations on a lost response; duplicates are legal.
    flush()
    reply = transport.request("/commands")
    journal.acknowledge(reply["source_id"], reply["ack_seq"])
    manager = getattr(journal, "inventory_control", None)
    managed = bool(manager and manager.enabled)
    if managed and manager is not None:
        manager.cycle_permit = False
        # Persist and execute Stop before any inventory/control request. New
        # creates remain blocked until the later refresh has a current permit.
        journal.apply_batch(reply["items"])
    # Inventory gates creation; validated Stop intents still need to be accepted
    # if the Kubernetes API is unavailable.
    try:
        journal.check_scope()
    except (ProtocolError, OSError, urllib.error.URLError, KubernetesError):
        pass  # check_scope durably closed the creation gate before remote I/O.
    control_ok = True
    if managed and manager is not None:
        try:
            manager.sync(transport)
        except (
            ProtocolError,
            OSError,
            urllib.error.URLError,
            KubernetesError,
            ValueError,
            KeyError,
        ):
            manager.cycle_permit = False
            control_ok = False
            journal._transaction(lambda: manager.put("error", "InventoryControlUnavailable"))
            # Scope control never prevents accepted Stop intents or refresh.
    if not managed:
        journal.apply_batch(reply["items"])
    journal.refresh(tolerate_errors=True)
    flush()
    return control_ok


def run_cycle(journal, transport):
    """One daemon iteration, including independent maintenance while disconnected."""
    try:
        return cycle(journal, transport) is not False
    except (urllib.error.URLError, TimeoutError, ConnectionError, KubernetesError):
        from gpu_platform_agent.cpu_journal import CpuJournal

        if isinstance(journal, CpuJournal):
            journal.inventory_control.cycle_permit = False
            if journal.inventory_control.enabled:
                journal._transaction(
                    lambda: journal.inventory_control.put("error", "AgentAPIUnavailable")
                )
            journal._save_scope({**journal.scope_status(), "scan_complete": False})
        journal.refresh(tolerate_errors=True)
        return False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "command",
        choices=[
            "init",
            "run",
            "cleanup",
            "inventory",
            "status",
            "clear-quarantine",
            "manage-inventory",
        ],
    )
    parser.add_argument("--volcano-checkpoint-profile", choices=["rank-pvc-report-v1"])
    parser.add_argument("--fault-probe-profile", choices=["gpu-ready-delay-v1"])
    parser.add_argument("--inventory-digest")
    parser.add_argument("--reason")
    parser.add_argument(
        "--backend",
        choices=[
            "local-simulated",
            "kubernetes-cpu-experimental",
            "kubernetes-user-cpu-experimental",
            "kubernetes-user-training-experimental",
            "kubernetes-gpu-experimental",
            "kubernetes-ddp-experimental",
            "kubernetes-ddp-volcano-experimental",
        ],
        default="local-simulated",
    )
    parser.add_argument("--kubernetes-config", type=Path)
    parser.add_argument("--attempt")
    parser.add_argument("--directory", type=Path, default=Path(".local/agent"))
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--ca-file", type=Path)
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    try:
        if args.command == "init":
            print(
                json.dumps(
                    initialize(
                        args.directory,
                        args.backend,
                        fault_probe_profile=args.fault_probe_profile,
                        volcano_checkpoint_profile=args.volcano_checkpoint_profile,
                    )
                )
            )
            return
        from gpu_platform_agent.cpu_jobs import CpuJobs
        from gpu_platform_agent.cpu_journal import CpuJournal
        from gpu_platform_agent.kubernetes_http import CpuConfig, KubernetesHTTPS

        if args.kubernetes_config:
            from gpu_platform_agent.ddp_jobs import DdpConfig, DdpJobs
            from gpu_platform_agent.gpu_jobs import GpuJobs

            identity = json.loads((args.directory / "identity.json").read_text())
            runtime = identity.get("runtime", "local-simulated")
            values = json.loads(args.kubernetes_config.read_text())
            backend: CpuJobs
            from gpu_platform_agent.user_cpu_jobs import UserCpuConfig, UserCpuJobs
            from gpu_platform_agent.user_training_config import UserTrainingConfig
            from gpu_platform_agent.user_training_jobs import UserTrainingJobs
            from gpu_platform_agent.volcano_jobs import VolcanoConfig, VolcanoJobs

            if runtime == UserTrainingJobs.runtime:
                training_config = UserTrainingConfig(values)
                backend = UserTrainingJobs(KubernetesHTTPS(training_config), training_config)
            elif runtime == UserCpuJobs.runtime:
                user_config = UserCpuConfig(values)
                backend = UserCpuJobs(KubernetesHTTPS(user_config), user_config)
            elif runtime == VolcanoJobs.runtime:
                volcano_config = VolcanoConfig(values)
                backend = VolcanoJobs(KubernetesHTTPS(volcano_config), volcano_config)
            elif runtime == DdpJobs.runtime:
                ddp_config = DdpConfig(values)
                backend = DdpJobs(KubernetesHTTPS(ddp_config), ddp_config)
            elif runtime in {GpuJobs.runtime, CpuJobs.runtime}:
                cfg = CpuConfig(values)
                backend = (GpuJobs if runtime == GpuJobs.runtime else CpuJobs)(
                    KubernetesHTTPS(cfg), cfg
                )
            else:
                raise ProtocolError(
                    "Kubernetes configuration requires an explicit Kubernetes runtime"
                )
            journal_context: Journal = CpuJournal(args.directory, backend, inventory=True)
        else:
            journal_context = Journal(args.directory)
        with journal_context as journal:
            if args.command in {"inventory", "status", "clear-quarantine", "manage-inventory"}:
                if not isinstance(journal, CpuJournal):
                    raise ProtocolError("inventory requires Kubernetes configuration")
                if args.command == "manage-inventory":
                    print(json.dumps(journal.inventory_control.enable()))
                    return
                if args.command == "inventory":
                    report = journal.inventory()
                elif args.command == "clear-quarantine":
                    report = journal.clear_quarantine(args.inventory_digest, args.reason or "")
                else:
                    report = journal.scope_status()
                print(
                    json.dumps(
                        {
                            "inventory": report,
                            "inventory_control": journal.inventory_control.status(),
                            "management": "central"
                            if journal.inventory_control.enabled
                            else "legacy-local",
                            "digest": digest(report),
                            "faults": dict(
                                journal.c.execute(
                                    "SELECT key,value FROM meta WHERE key LIKE 'fault:%'"
                                )
                            ),
                        }
                    )
                )
                return
            if args.command == "cleanup":
                if not isinstance(journal, CpuJournal) or not args.attempt:
                    raise ProtocolError("cleanup requires CPU config and attempt")
                journal.cleanup(args.attempt)
                return
            transport = Transport(
                args.url,
                journal.identity["agent_id"],
                (args.directory / "agent.token").read_text().strip(),
                ca_file=args.ca_file,
            )
            while True:
                if not run_cycle(journal, transport):
                    if args.once:
                        parser.exit(2, "Agent API unavailable; journal retained.\n")
                    print("Agent API unavailable; retained journal for retry.", flush=True)
                if args.once:
                    return
                time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    except (OSError, sqlite3.Error, ProtocolError, KubernetesError, ValueError, KeyError):
        parser.exit(2, "Agent failed; check local journal, registration and protocol.\n")


if __name__ == "__main__":
    main()
