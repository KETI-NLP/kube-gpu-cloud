"""Installed pilot bundle/install-root and direct runtime-process acceptance helpers."""

import hashlib
import json
import socket
import socketserver
import ssl
import subprocess
import threading
import time
from pathlib import Path
from uuid import uuid4

if __package__:
    from scripts.release_pilot_database_journey import PROCESS_ROLES, _json_command, _run, _write
else:
    from release_pilot_database_journey import PROCESS_ROLES, _json_command, _run, _write

CONTRACT = "gpu-platform-release-pilot-process-journey/v1"
RUNTIME_PROCESSES = PROCESS_ROLES[1:]
MAX_RESPONSE = 64 * 1024


class NoContactListener:
    """Loopback sentinel proving idle processes did not attempt external adapters."""

    def __init__(self):
        self.contacts = 0
        self.lock = threading.Lock()
        outer = self

        class Handler(socketserver.BaseRequestHandler):
            def handle(self):
                with outer.lock:
                    outer.contacts += 1

        class Server(socketserver.ThreadingTCPServer):
            daemon_threads = True
            allow_reuse_address = False

        self.server = Server(("127.0.0.1", 0), Handler)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    @property
    def origin(self):
        return f"https://127.0.0.1:{self.port}"

    def close(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(5)


def _response(host, port, ca, path):
    context = ssl.create_default_context(cafile=str(ca))
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    with socket.create_connection((host, port), timeout=2) as raw:
        with context.wrap_socket(raw, server_hostname="localhost") as stream:
            peer = stream.getpeercert(binary_form=True)
            certificate = Path(ca).read_text(encoding="ascii")
            expected_peer = hashlib.sha256(ssl.PEM_cert_to_DER_cert(certificate)).hexdigest()
            if not peer or hashlib.sha256(peer).hexdigest() != expected_peer:
                raise ValueError("pilot API peer certificate changed")
            request = (
                f"GET {path} HTTP/1.1\r\n"
                f"Host: {host}\r\n"
                "Accept: application/json\r\n"
                "Connection: close\r\n\r\n"
            ).encode()
            stream.sendall(request)
            response = bytearray()
            while True:
                chunk = stream.recv(8192)
                if not chunk:
                    break
                response.extend(chunk)
                if len(response) > MAX_RESPONSE:
                    raise ValueError("pilot API health response exceeded limit")
            tls_version = stream.version()
    head, separator, body = bytes(response).partition(b"\r\n\r\n")
    lines = head.split(b"\r\n")
    if not separator or not lines:
        raise ValueError("pilot API health response was invalid")
    try:
        status = int(lines[0].split(b" ", 2)[1])
        headers = {}
        for line in lines[1:]:
            name, colon, value = line.partition(b":")
            key = name.strip().lower()
            if not colon or not key or key in headers:
                raise ValueError("invalid headers")
            headers[key] = value.strip()
        if (
            int(headers[b"content-length"]) != len(body)
            or headers.get(b"content-type", b"").split(b";", 1)[0] != b"application/json"
        ):
            raise ValueError("invalid body metadata")
        value = json.loads(body)
    except (IndexError, KeyError, ValueError, UnicodeDecodeError, json.JSONDecodeError):
        raise ValueError("pilot API health response was invalid") from None
    if tls_version not in {"TLSv1.2", "TLSv1.3"} or not isinstance(value, dict):
        raise ValueError("pilot API health TLS or body changed")
    return status, value, tls_version


def _wait_health(host, port, ca, path, status, body):
    last = None
    for _ in range(80):
        try:
            current = _response(host, port, ca, path)
            if current[0] == status and current[1] == body:
                return current
            last = current[:2]
        except (OSError, ssl.SSLError, ValueError) as error:
            last = type(error).__name__
        time.sleep(0.1)
    raise ValueError("pilot API health state did not converge: " + str(last))


def _start(command, env):
    try:
        return subprocess.Popen(
            [str(item) for item in command],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env=env,
        )
    except OSError:
        raise ValueError("installed pilot process failed to start") from None


def _stop(process):
    if process.poll() is not None:
        return
    process.terminate()
    try:
        process.wait(timeout=10)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=5)


def _validate_process(
    account_plan,
    bundle,
    verified,
    initialized,
    installed,
    install_replay,
    activated,
    activation_replay,
    stable_store,
    preflights,
    once_runs,
    live,
    ready,
    unavailable,
    recovered,
    process_cycles,
    external_contacts,
):
    digest = bundle.get("bundle_sha256")
    if (
        account_plan.get("units") != 4
        or account_plan.get("accounts_resolved") is not False
        or account_plan.get("service_manager_contacted") is not False
        or bundle.get("contract") != "gpu-platform-systemd-bundle/v2"
        or bundle.get("units") != 4
        or len(set(bundle.get("accounts", {}).values())) != 4
        or not isinstance(digest, str)
        or len(digest) != 64
        or verified.get("bundle_sha256") != digest
        or verified.get("units_verified") != 4
        or initialized.get("event_count") != 1
        or installed.get("installed_bundle_sha256") != [digest]
        or install_replay.get("replay") is not True
        or activated.get("active_bundle_sha256") != digest
        or activation_replay.get("replay") is not True
        or stable_store.get("active_bundle_sha256") != digest
        or stable_store.get("installed_bundle_sha256") != [digest]
        or stable_store.get("pending_install_bundle_sha256") != []
        or stable_store.get("service_manager_contacted") is not False
        or set(preflights) != set(RUNTIME_PROCESSES)
        or any(item.get("database_credentials_read") != 1 for item in preflights.values())
        or any(item.get("database_contacted") is not False for item in preflights.values())
        or once_runs != list(RUNTIME_PROCESSES)
        or live[:2] != (200, {"status": "alive", "profile": "pilot"})
        or ready[:2] != (200, {"status": "ready", "profile": "pilot"})
        or unavailable[:2] != (503, {"status": "not-ready", "profile": "pilot"})
        or recovered[:2] != ready[:2]
        or process_cycles != 2
        or external_contacts != 0
    ):
        raise ValueError("installed pilot process journey contract changed")


def verify_release_pilot_process_journey(
    *,
    environment,
    root,
    env,
    config,
    ca,
    postgres,
    private_values,
    sentinel,
    include_host=False,
    include_recovery=False,
):
    environment = Path(environment)
    root = Path(root)
    deploy = environment / "bin/gpu-platform-deploy"
    server = environment / "bin/gpu-platform-server"
    accounts = _write(
        root / "service-accounts.json",
        json.dumps(
            {
                "contract": "gpu-platform-service-accounts/v1",
                "accounts": {
                    "api": "gpu-platform-api",
                    "worker": "gpu-platform-worker",
                    "user-serving-worker": "gpu-platform-serving",
                    "serving-scope-worker": "gpu-platform-scope",
                },
            },
            sort_keys=True,
        ),
    )
    account_plan = _json_command(
        [
            deploy,
            "service-account-plan",
            "--config",
            config,
            "--bin-dir",
            environment / "bin",
            "--accounts",
            accounts,
        ],
        env=env,
        private=private_values,
    )
    bundle_directory = root / "isolated-service-bundle"
    bundle = _json_command(
        [
            deploy,
            "isolated-service-bundle",
            "--config",
            config,
            "--bin-dir",
            environment / "bin",
            "--output",
            bundle_directory,
            "--accounts",
            accounts,
        ],
        env=env,
        private=private_values,
    )
    digest = bundle.get("bundle_sha256", "")
    verified = _json_command(
        [
            deploy,
            "verify-service-bundle",
            "--directory",
            bundle_directory,
            "--bundle-sha256",
            digest,
        ],
        env=env,
        private=private_values,
    )
    install_root = root / "install-root"
    initialized = _json_command(
        [
            deploy,
            "init-install-root",
            "--root",
            install_root,
            "--directory",
            bundle_directory,
            "--bundle-sha256",
            digest,
        ],
        env=env,
        private=private_values,
    )
    install_operation = str(uuid4())
    install_command = [
        deploy,
        "install-release",
        "--root",
        install_root,
        "--directory",
        bundle_directory,
        "--bundle-sha256",
        digest,
        "--operation-id",
        install_operation,
    ]
    installed = _json_command(install_command, env=env, private=private_values)
    install_replay = _json_command(install_command, env=env, private=private_values)
    activate_operation = str(uuid4())
    activate_command = [
        deploy,
        "activate-release",
        "--root",
        install_root,
        "--bundle-sha256",
        digest,
        "--expected-current",
        "none",
        "--operation-id",
        activate_operation,
    ]
    activated = _json_command(activate_command, env=env, private=private_values)
    activation_replay = _json_command(activate_command, env=env, private=private_values)
    preflights = {
        process: _json_command(
            [deploy, "preflight", "--config", config, "--process", process],
            env=env,
            private=private_values,
        )
        for process in RUNTIME_PROCESSES
    }
    once_runs = []
    for process in RUNTIME_PROCESSES[1:]:
        _run(
            [server, process, "--config", config, "--once"],
            env=env,
            private=private_values,
        )
        once_runs.append(process)
    once_runs.insert(0, "api")
    config_value = json.loads(Path(config).read_text())
    host = config_value["api_tls"]["listen_host"]
    port = config_value["api_tls"]["listen_port"]
    live_body = {"status": "alive", "profile": "pilot"}
    ready_body = {"status": "ready", "profile": "pilot"}
    unavailable_body = {"status": "not-ready", "profile": "pilot"}
    processes = []
    live = ready = unavailable = recovered = None
    process_cycles = 0
    try:
        for cycle in range(2):
            processes = [_start([server, "api", "--config", config], env)]
            live = _wait_health(host, port, ca, "/health/live", 200, live_body)
            ready = _wait_health(host, port, ca, "/health/ready", 200, ready_body)
            if cycle == 0:
                postgres.stop()
                try:
                    _wait_health(host, port, ca, "/health/live", 200, live_body)
                    unavailable = _wait_health(
                        host, port, ca, "/health/ready", 503, unavailable_body
                    )
                finally:
                    postgres.start()
                recovered = _wait_health(host, port, ca, "/health/ready", 200, ready_body)
            processes.extend(
                _start([server, process, "--config", config], env)
                for process in RUNTIME_PROCESSES[1:]
            )
            time.sleep(0.4)
            if any(process.poll() is not None for process in processes):
                raise ValueError("installed pilot runtime process exited unexpectedly")
            process_cycles += 1
            for process in reversed(processes):
                _stop(process)
            processes = []
        stable_store = _json_command(
            [deploy, "recover-install-root", "--root", install_root],
            env=env,
            private=private_values,
        )
        status = _json_command(
            [deploy, "install-status", "--root", install_root],
            env=env,
            private=private_values,
        )
        if stable_store != status:
            raise ValueError("installed pilot install-root recovery changed state")
        assert live is not None and ready is not None
        assert unavailable is not None and recovered is not None
        _validate_process(
            account_plan,
            bundle,
            verified,
            initialized,
            installed,
            install_replay,
            activated,
            activation_replay,
            stable_store,
            preflights,
            once_runs,
            live,
            ready,
            unavailable,
            recovered,
            process_cycles,
            sentinel.contacts,
        )
        result = {
            "contract": CONTRACT,
            "isolated_service_bundle_verified": True,
            "distinct_service_accounts_declared": 4,
            "service_accounts_created": False,
            "install_root_initialized": True,
            "bundle_installed_and_activated": True,
            "install_and_activation_replay_stable": True,
            "install_root_recovery_stable": True,
            "service_manager_contacted": False,
            "direct_installed_processes_started": 4,
            "direct_process_start_restart_cycles": process_cycles,
            "process_preflights": len(preflights),
            "worker_once_runs": len(RUNTIME_PROCESSES) - 1,
            "api_tls_versions": sorted({live[2], ready[2], recovered[2]}),
            "api_liveness_during_database_outage": True,
            "api_readiness_failed_during_database_outage": True,
            "api_readiness_recovered": True,
            "automatic_migration_on_restart": False,
            "external_adapter_contacts": sentinel.contacts,
            "cluster_contacted": False,
            "gpu_execution_attempted": False,
            "host_materialized": False,
            "systemd_reconciled": False,
            "pilot_host_accepted": False,
        }
        if include_host or include_recovery:
            if __package__:
                from scripts.release_pilot_host_journey import (
                    verify_release_pilot_host_journey,
                )
            else:
                from release_pilot_host_journey import verify_release_pilot_host_journey

            host_result = verify_release_pilot_host_journey(
                environment=environment,
                root=root,
                env=env,
                config=config,
                bundle_directory=bundle_directory,
                bundle_sha256=digest,
                private_values=private_values,
                sentinel=sentinel,
            )
            result = {
                **result,
                "host_materialized": True,
                "service_manager_contacted": True,
                "host_journey": host_result,
            }
        if include_recovery:
            if __package__:
                from scripts.release_pilot_recovery_journey import (
                    verify_release_pilot_recovery_journey,
                )
            else:
                from release_pilot_recovery_journey import (
                    verify_release_pilot_recovery_journey,
                )

            recovery_result = verify_release_pilot_recovery_journey(
                environment=environment,
                root=root,
                env=env,
                config=config,
                bundle_directory=bundle_directory,
                bundle_sha256=digest,
                postgres_bin=postgres.bin,
                source_socket=postgres.socket,
                private_values=private_values,
                sentinel=sentinel,
            )
            result = {**result, "recovery_journey": recovery_result}
        return result
    finally:
        for process in reversed(processes):
            _stop(process)
