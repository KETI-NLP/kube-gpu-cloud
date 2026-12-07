"""Current sealed original S1 + prospective own-context CUDA journal.

No retirement setter, old handle adoption, reboot/reset or accounting writes.
Only the delegated original release source may read current own-node inputs.
The signed journal is evidence for a later final consumer, not a return permit.
"""

import base64
import hashlib
import os
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

from gpu_platform_contracts.incident_custody import (
    HOST_ONLY_STATUS,
    INTERRUPTED_STATUS,
    STREAM_EXIT_STATUS,
)
from gpu_platform_contracts.incident_pre_native import LOSS_PROFILE as LOSS_PROBE_PROFILE
from gpu_platform_contracts.incident_pre_native import READ_PROFILE
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import incident_pre_native as contract
from gpu_platform_evidence import incident_pre_native_closure as closure
from gpu_platform_evidence.node_observation import public_key, require

from gpu_platform_agent import incident_maintenance as host
from gpu_platform_agent import incident_native_retirement as retirement
from gpu_platform_agent import incident_s1_write_fence as fence
from gpu_platform_agent.boundary_journal import SignedDispatchJournal
from gpu_platform_agent.incident_driver import DriverProbeRemote, device_access, read_key
from gpu_platform_agent.incident_reboot import persistent_store
from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
from gpu_platform_agent.runtime_gpu_driver import _library_sha256
from gpu_platform_agent.scoped_runc import DirectoryPin, file_identity, opened
from gpu_platform_agent.strict_json import decode_json


class PreNativeProbeRemote(DriverProbeRemote):
    path: str

    def __init__(self, transport, deployment_id):
        super().__init__(transport, deployment_id, source_read=True)
        self.path = self.path.replace("incident-driver-inputs", "incident-pre-native-inputs")
        self.pin = self.current_pin()

    def view(self):
        require(self.current_pin() == self.pin)
        value = self.transport.request(self.path)
        require(self.current_pin() == self.pin)
        require(
            type(value) is dict and value["profile"] == READ_PROFILE and len(value["inputs"]) == 1
        )
        contract.inputs(value["inputs"][0]["scope"])
        return value


def selected(view):
    require(view["profile"] == READ_PROFILE and len(view["inputs"]) == 1)
    base = view["inputs"][0]["scope"]
    contract.inputs(base)
    return base


def observe(journal, binding, ready):
    require(type(journal) is S1InstallJournal and journal.read_only)
    require(
        type(ready) is bytes
        and hashlib.sha256(ready).hexdigest() == binding["original"]["bootstrap_ready_sha256"]
    )
    original = decode_json(ready, "original bootstrap ready")
    require(
        original["event"] == "NativeExecutionBootstrapRetained"
        and original["no_runtime_attempt"] is True
    )
    kept = original["originals"]["bootstrap_journal"]
    require(kept["directory"] == str(journal.directory))
    require(
        kept["header_sha256"] == digest(journal.header) == binding["original"]["S1_header_sha256"]
    )
    require(kept["event_head"] == "0" * 64)
    require(
        original["originals"]["prepared_template_sha256"]
        == binding["original"]["prepared_template_sha256"]
    )
    require(
        digest(original["originals"]["prepared_template"])
        == binding["original"]["prepared_template_sha256"]
    )
    marker = retirement.status(journal)["marker"]
    with opened(str(journal.directory), directory=True) as parent:
        DirectoryPin(**kept["directory_pin"]).matches(parent)
        require(kept["directory_pin"] == marker["original_directory_pin"])
        receipt = fence._stored(parent, fence.RESULT)
        value = contract.witness(dict(marker=marker, receipt=receipt), binding)
        intent = fence._stored(parent, fence.INTENT)
        require(
            intent
            == {
                k: receipt[k]
                for k in (
                    "profile",
                    "marker_sha256",
                    "original_file",
                    "filesystem",
                    "previous_flags",
                    "desired_flags",
                )
            }
        )
        with opened(str(journal.directory / "s1-install.sqlite"), directory=False) as fd:
            with fence.read_lease(fd) as current:
                require(fence._file(fd, journal, marker) == receipt["original_file"])
                require(fence.flags(fd) == receipt["desired_flags"])
                require(fence._writer_denied(parent) == 1)
                current()
                state = journal.host_read()
                require(
                    retirement.state_matches(
                        state,
                        marker,
                        interrupted=binding["original"].get("terminal_status")
                        == INTERRUPTED_STATUS,
                    )
                )
                require(
                    retirement.status(journal)["marker"] == marker
                    and fence._stored(parent, fence.RESULT) == receipt
                )
                require(fence.flags(fd) == receipt["desired_flags"])
    return value


def run_child(fd, binding):
    # Recovery Jobs mount both parent and child software in the same read-only view.
    entry = ["-m", "gpu_platform_agent.incident_pre_native_cuda"]
    if Path(__file__).name == "gpu_platform_agent__incident_pre_native.py":
        entry = [
            "-c",
            "import runpy, sys; runpy.run_path(sys.argv.pop(1)); "
            "runpy.run_module('gpu_platform_agent.incident_pre_native_cuda', run_name='__main__')",
            str(Path(__file__).with_name("load_recovery.py")),
        ]
    child = subprocess.run(
        [sys.executable, "-I", "-B", *entry, str(fd)],
        input=canonical(dict(binding=binding, parent_pid=os.getpid())),
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        pass_fds=(fd,),
        close_fds=True,
        timeout=45,
        cwd="/",
        env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"},
    )
    require(child.returncode == 0 and 0 < len(child.stdout) <= contract.MAX_BYTES)
    return contract.driver.result(
        decode_json(child.stdout, "pre-native probe"), contract.driver_binding(binding)
    )


def qualify(original, binding, ready, terminal, witness):
    """Current original bytes only, no new root, process adoption or host setter."""
    lost = binding["profile"] == LOSS_PROBE_PROFILE
    require(terminal is None if lost else type(terminal) is bytes)
    root = decode_json(ready, "original bootstrap")["originals"]["native_root"]
    require(root["path"].startswith("/var/lib/gpu-platform/"))
    with opened(str(original.directory / "s1-install.sqlite"), directory=False) as fd:
        with fence.read_lease(fd) as current:
            require(
                fence._file(fd, original, witness["marker"]) == witness["receipt"]["original_file"]
            )
            raw = os.read(fd, 65537)
            with opened(root["path"], directory=True) as parent:
                pin = DirectoryPin(**root["pin"])
                pin.matches(parent)
                value = dict(
                    profile=closure.LOSS_PROFILE if lost else closure.PROFILE,
                    ready_base64=base64.b64encode(ready).decode(),
                    S1_base64=base64.b64encode(raw).decode(),
                    native_root=dict(**root, entries=os.listdir(parent)),
                )
                if lost:
                    from gpu_platform_agent import incident_systemd_session as systemd_session

                    reference = binding["original"]
                    value["original_terminal_status"] = reference["terminal_status"]
                    if reference["terminal_status"] == INTERRUPTED_STATUS:
                        from gpu_platform_agent.incident_interrupted_session import verify_reference

                        value["interrupted_exit"] = verify_reference(
                            original, ready, witness["marker"], reference
                        )
                    elif reference["terminal_status"] == STREAM_EXIT_STATUS:
                        original_ready = decode_json(ready, "original stream bootstrap")
                        systemd_session.route_inactive(original_ready, witness["marker"])
                        value["stream_exit"] = systemd_session.observe_stream(original, ready)
                    elif reference["terminal_status"] == systemd_session.STATUS:
                        original_ready = decode_json(ready, "original systemd bootstrap")
                        holder = closure.original_systemd_holder(reference, original_ready)
                        marker = witness["marker"]
                        systemd_session.route_inactive(original_ready, marker)
                        with opened(str(original.directory), directory=True) as route_parent:
                            value["systemd_exit"] = systemd_session.observe_exit(
                                route_parent, holder, marker
                            )
                    elif reference["terminal_status"] == HOST_ONLY_STATUS:
                        from gpu_platform_agent import incident_host_session_stop as host_session

                        original_ready = decode_json(ready, "original systemd bootstrap")
                        holder = closure.original_systemd_holder(reference, original_ready)
                        marker = witness["marker"]
                        systemd_session.route_inactive(original_ready, marker)
                        archive = host_session.verify_archived_exit(
                            ready,
                            binding["incident_id"],
                            reference["S1_head"],
                            reference["preserved_evidence_sha256"],
                        )
                        require(
                            archive["retirement_result_sha256"]
                            == reference["retirement_result_sha256"]
                        )
                        require(host_session.inactive_session(holder, marker, evidence_only=True))
                        require(
                            not systemd_session.original_alive(
                                holder.wrapper_pid, holder.wrapper_start_ticks
                            )
                        )
                        require(
                            not systemd_session.original_alive(
                                holder.worker_pid, holder.worker_start_ticks
                            )
                        )
                        value["systemd_exit"] = closure.systemd_exit_document(
                            holder, binding["boot_id"]
                        )
                        with opened(str(original.directory), directory=True) as parent_fd:
                            value["host_teardown"] = {
                                key: fence._stored(parent_fd, name)
                                for key, name in (
                                    ("stop_intent", host_session.INTENT),
                                    ("retire_intent", host_session.RETIRE_INTENT),
                                    ("retire_result", host_session.RETIRE_RESULT),
                                )
                            }
                else:
                    value["terminal_base64"] = base64.b64encode(terminal).decode()
                closure.qualification(value, binding, witness)
                pin.matches(parent)
                with opened(root["path"], directory=True) as fresh:
                    pin.matches(fresh)
                require(not os.listdir(parent))
            current()
            require(fence.flags(fd) == witness["receipt"]["desired_flags"])
    require(observe(original, binding, ready) == witness)
    return value


def probe(directory, binding, key, remote, original, ready, *, create=False, terminal=None):
    contract.scope(binding)
    require(type(remote) is PreNativeProbeRemote and public_key(key) == binding["public_key"])
    base = {k: binding[k] for k in contract.BASE.split()}
    with SignedDispatchJournal(
        directory, binding, key, contract=contract, create=create
    ) as journal:
        state = journal.state()
        if state["sequence"] == 2:
            raise ValueError("PreNativeProbeOutcomeUnknown")
        persistent_store(journal)
        view = remote.view()
        require(selected(view) == base)
        witness = observe(original, binding, ready)
        qualification = (
            qualify(original, binding, ready, terminal, witness)
            if terminal is not None or binding["profile"] == LOSS_PROBE_PROFILE
            else None
        )
        require(host.snapshot_devices(binding["device_uuids"]) == binding["host"])
        if state["sequence"] >= 3:
            require(state["fence"] == witness)
            if state["sequence"] == 4:
                require(
                    qualification is not None
                    and closure.qualification(qualification, binding, witness)
                    == state["qualification"]
                )
            elif qualification is not None:
                require(remote.view() == view)
                journal.append(contract.qualification_kind(binding), payload=qualification)
            return journal.bundle()  # Current auth checked, no second GPU dispatch.
        require(state["sequence"] in {0, 1})
        if state["sequence"] == 0:
            journal.append("PreNativeFenceObserved", payload=witness)
        else:
            require(state["fence"] == witness)
        with opened(binding["library"], directory=False) as fd:
            identity = file_identity(os.fstat(fd))
            require(_library_sha256(fd) == binding["library_sha256"])
            require(remote.view() == view)
            require(observe(original, binding, ready) == witness)
            if qualification is not None:
                require(qualify(original, binding, ready, terminal, witness) == qualification)
            device_access(contract.driver_binding(binding))
            journal.append("PreNativeProbeDispatch", payload=dict(nonce=str(uuid4())))
            result = run_child(fd, binding)
            require(host.snapshot_devices(binding["device_uuids"]) == binding["host"])
            require(observe(original, binding, ready) == witness)
            os.lseek(fd, 0, os.SEEK_SET)
            require(
                _library_sha256(fd) == binding["library_sha256"]
                and file_identity(os.fstat(fd)) == identity
            )
            persistent_store(journal)
            require(remote.view() == view)
            journal.append("PreNativeProbeCompleted", payload=result)
            if qualification is not None:
                require(qualify(original, binding, ready, terminal, witness) == qualification)
                require(remote.view() == view)
                journal.append(contract.qualification_kind(binding), payload=qualification)
            return journal.bundle()


def main():
    import argparse

    from gpu_platform_agent.authority_relay import AuthorityRemote, _read, read_token
    from gpu_platform_agent.node_journal import write_new
    from gpu_platform_agent.runtime_gpu_host_runtime import _journal_inputs, _startup_inputs

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("plan", "run", "status"))
    for name in (
        "directory",
        "binding",
        "key-file",
        "output",
        "token-file",
        "ca-file",
        "startup-file",
        "original-ready",
        "original-terminal",
    ):
        parser.add_argument("--" + name, type=Path, required=name == "output")
    for name in (
        "server",
        "deployment-id",
        "library",
        "library-sha256",
        "ca-sha256",
        "connect-address",
    ):
        parser.add_argument("--" + name)
    parser.add_argument("--create", action="store_true")
    args = parser.parse_args()
    require(args.output.is_absolute() and (not args.create or args.stage == "run"))
    remote = None
    if args.stage != "status":
        require(os.geteuid() == 0 and args.server and args.token_file and args.deployment_id)
        remote = PreNativeProbeRemote(
            AuthorityRemote(
                "release",
                args.server,
                read_token(args.token_file),
                ca_file=args.ca_file,
                ca_sha256=args.ca_sha256,
                connect_address=args.connect_address,
            ),
            args.deployment_id,
        )
    if args.stage == "plan":
        assert remote is not None
        base = selected(remote.view())
        value = dict(
            **base,
            host=host.snapshot_devices(base["device_uuids"]),
            library=args.library,
            library_sha256=args.library_sha256,
        )
        contract.scope(value)
    else:
        require(args.binding and args.directory and args.key_file)
        binding = decode_json(_read(args.binding, contract.MAX_BYTES), "pre-native binding")
        key = read_key(args.key_file, persistent=args.stage == "run")
        if args.stage == "status":
            with SignedDispatchJournal(args.directory, binding, key, contract=contract) as journal:
                value = journal.bundle()
        else:
            require(args.startup_file and args.original_ready)
            startup, _ = _startup_inputs(
                decode_json(_read(args.startup_file, 2 * 1024**2), "original startup")
            )
            values = _journal_inputs(startup)
            require(Path(values["directory"]).is_relative_to("/var/lib/gpu-platform"))
            original = S1InstallJournal(**values, read_only=True)
            try:
                value = probe(
                    args.directory,
                    binding,
                    key,
                    remote,
                    original,
                    _read(args.original_ready, 2 * 1024**2),
                    create=args.create,
                    terminal=_read(args.original_terminal, 16384)
                    if args.original_terminal
                    else None,
                )
            finally:
                original.close()
    write_new(args.output, canonical(value))


if __name__ == "__main__":
    main()
