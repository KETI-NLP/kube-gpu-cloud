"""Prospective pre-native S1 admission denial, never a termination/return proof.

The existing S1 BEGIN IMMEDIATE serializes this deny-only sidecar with the
FIRST host intent. No old raw byte, event, key or native handle is replaced.
Any marker (including partial/foreign bytes) denies new host admission. Only a
complete fsynced exact marker can be reported as retained denial metadata.
"""

import hashlib
import json
import os
import stat
from pathlib import Path
from uuid import UUID

from gpu_platform_contracts.incident_custody import (
    HOST_ONLY_STATUS,
    INTERRUPTED_STATUS,
    parse_custody,
)
from gpu_platform_contracts.serving_incidents import pending_authority
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import sha, shape, uuid

from gpu_platform_agent.authority_relay import AuthorityRemote
from gpu_platform_agent.scoped_runc import DirectoryPin, file_identity, opened, path_parts
from gpu_platform_agent.strict_json import decode_json

PROFILE = "incident-pre-native-admission-retirement/v1"
NAME = "incident-native-retirement.json"
MAX_BYTES = 16384


def state_matches(state, marker, *, interrupted=False):
    if state["event_head"] != marker["S1_head"]:
        return False
    operations = state["operations"]
    if interrupted and state["unknown_request_outcome"]:
        return (
            set(operations) == {"parent", "creator", "daemon"}
            and operations["parent"]["response"] is not None
            and operations["creator"]["response"] is not None
            and operations["daemon"]["response"] is None
        )
    if state["unknown_request_outcome"]:
        return False
    if marker["S1_head"] == "0" * 64:
        return operations == {}
    return (
        set(operations) == {"parent", "creator", "daemon", "node_parent_stop"}
        and operations["daemon"]["exit_code"] == 0
        and operations["node_parent_stop"]["response"]["result"] == "done"
    )


def marker_document(value):
    shape(
        value,
        "profile incident_id request_sha256 plan_sha256 custody_id custody_sha256 "
        "central_retirement_sha256 cluster_uid node_uid boot_id native_attempt_id S1_header_sha256 "
        "S1_head S1_metadata_sha256 S1_metadata_bytes bootstrap_ready_sha256 original_directory "
        "original_directory_pin new_host_intents_denied " + " ".join(pending_authority()),
    )
    check(value["profile"] == PROFILE and value["new_host_intents_denied"] is True)
    check(all(value[k] is False for k in pending_authority()))
    for key in (
        "incident_id",
        "custody_id",
        "cluster_uid",
        "node_uid",
        "boot_id",
        "native_attempt_id",
    ):
        uuid(value[key])
    for key in (
        "request_sha256",
        "plan_sha256",
        "custody_sha256",
        "central_retirement_sha256",
        "S1_header_sha256",
        "S1_head",
        "S1_metadata_sha256",
        "bootstrap_ready_sha256",
    ):
        sha(value[key])
    check(type(value["S1_metadata_bytes"]) is int and 0 < value["S1_metadata_bytes"] <= 1048576)
    path_parts(value["original_directory"])
    pin = value["original_directory_pin"]
    shape(pin, "device inode owner mode")
    check(all(type(n) is int and n >= 0 for n in pin.values()))
    check(pin["inode"] > 0 and pin["mode"] == 0o40700)
    return value


def check(value, code="IncidentNativeRetirementRejected"):
    if not value:
        raise ValueError(code)


def require_launch_allowed(directory):
    """Presence is a permanent DENIAL, not a valid-marker/authority assertion."""
    with opened(str(directory), directory=True) as parent:
        try:
            os.stat(NAME, dir_fd=parent, follow_symlinks=False)
        except FileNotFoundError:
            return
        raise ValueError("IncidentNativeAdmissionRetired")


class RetirementRemote:
    """Current operator GETs only; source/anonymous/cached views cannot publish."""

    def __init__(self, transport, deployment_id):
        check(type(transport) is AuthorityRemote and transport.kind == "release")
        self.transport = transport
        self.path = f"/api/v1/user-serving-deployments/{UUID(str(deployment_id))}/incident"
        self.pin = self._pin()

    def _pin(self):
        t = self.transport
        return os.getpid(), t, t.server, t.token, t.http, t.connect_address, self.path

    def view(self):
        check(self._pin() == self.pin)
        incident = self.transport.request(self.path)
        custody = self.transport.request(self.path + "/custody")
        check(self._pin() == self.pin)
        return dict(incident=incident, custody=custody)


def _body(header, view, original_ready):
    check(type(original_ready) is bytes and 0 < len(original_ready) <= 2 * 1024**2)
    check(len(canonical(view)) <= 256 * 1024)
    incident, custody_view = view["incident"], view["custody"]
    request, retirement = incident["incident"], incident["execution_retirement"]
    receipt = custody_view["custody"]
    check(request is not None and receipt is not None)
    check(incident["incident_current"] is True and custody_view["target_snapshot_current"] is True)
    check(retirement["retired"] is True and incident["launch_quarantine"]["blocked"] is True)
    check(request["state"] == "AwaitingFencing")
    check(retirement["incident_id"] == request["id"] == receipt["incident_id"])
    check(retirement["incident_request_sha256"] == receipt["request_sha256"] == digest(request))
    check(
        request["plan_sha256"]
        == incident["plan_sha256"]
        == receipt["plan_sha256"]
        == custody_view["plan_sha256"]
    )
    check(
        receipt["historical_reference_only"] is True and receipt["artifact_bytes_verified"] is False
    )
    check(all(receipt[k] is False for k in pending_authority()))
    custody = parse_custody(receipt["custody"]).model_dump(mode="json")
    check(receipt["custody_sha256"] == digest(custody))
    check(custody["group_id"] == retirement["group_id"] == request["target"]["group_id"])
    check(custody["attempt_id"] == retirement["attempt_id"] == request["target"]["attempt_id"])
    check(custody["cluster_uid"] == header["cluster_uid"] == request["target"]["cluster_uid"])
    check([n["node"] for n in custody["nodes"]] == request["target"]["nodes"])
    nodes = [n for n in custody["nodes"] if str(n["node"]["uid"]) == header["node_uid"]]
    check(len(nodes) == 1)
    node = nodes[0]
    check(
        node["boot_id"] == header["boot_id"] and node["native_attempt_id"] == header["attempt_id"]
    )
    check(node["S1_header_sha256"] == digest(header))
    check(hashlib.sha256(original_ready).hexdigest() == node["bootstrap_ready_sha256"])
    ready = decode_json(original_ready, "original bootstrap reference")
    originals = ready["originals"]
    kept = originals["bootstrap_journal"]
    check(
        ready["event"] == "NativeExecutionBootstrapRetained" and ready["no_runtime_attempt"] is True
    )
    final_head = node["S1_head"]
    host_only = node.get("terminal_status") == HOST_ONLY_STATUS
    check(kept["header_sha256"] == node["S1_header_sha256"] and kept["event_head"] == "0" * 64)
    if node.get("terminal_status") != INTERRUPTED_STATUS:
        check((final_head != "0" * 64) == host_only)
    check(originals["prepared_template_sha256"] == node["prepared_template_sha256"])
    check(digest(originals["prepared_template"]) == node["prepared_template_sha256"])
    body = dict(
        profile=PROFILE,
        incident_id=request["id"],
        request_sha256=digest(request),
        plan_sha256=receipt["plan_sha256"],
        custody_id=receipt["id"],
        custody_sha256=receipt["custody_sha256"],
        central_retirement_sha256=digest(retirement),
        cluster_uid=header["cluster_uid"],
        node_uid=header["node_uid"],
        boot_id=header["boot_id"],
        native_attempt_id=header["attempt_id"],
        S1_header_sha256=node["S1_header_sha256"],
        S1_head=node["S1_head"],
        S1_metadata_sha256=node["S1_metadata_sha256"],
        S1_metadata_bytes=node["S1_metadata_bytes"],
        bootstrap_ready_sha256=node["bootstrap_ready_sha256"],
        original_directory=kept["directory"],
        original_directory_pin=kept["directory_pin"],
        new_host_intents_denied=True,
        **pending_authority(),
    )
    return marker_document(body)


def interrupted_reference(view, marker):
    values = view["custody"]["custody"]["custody"]["nodes"]
    (node,) = (value for value in values if value["node"]["uid"] == marker["node_uid"])
    return node if node.get("terminal_status") == INTERRUPTED_STATUS else None


def _raw_s1(journal):
    with opened(str(journal.directory / "s1-install.sqlite"), directory=False) as fd:
        before = os.fstat(fd)
        check(
            stat.S_ISREG(before.st_mode) and before.st_uid == os.geteuid() and before.st_nlink == 1
        )
        check(not before.st_mode & 0o077 and 0 < before.st_size <= 1048576)
        raw = os.read(fd, 1048577)
        check(len(raw) == before.st_size and not os.read(fd, 1))
        check(file_identity(os.fstat(fd)) == file_identity(before))
        return len(raw), hashlib.sha256(raw).hexdigest()


def _local(journal):
    check(os.getpid() == journal.origin_pid)
    check(
        journal.read_view_pin
        == (digest(journal.read_view_args), digest(journal.header), journal._file_pin())
    )


def _marker(parent):
    fd = os.open(NAME, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC, dir_fd=parent)
    try:
        before = os.fstat(fd)
        check(
            stat.S_ISREG(before.st_mode) and before.st_uid == os.geteuid() and before.st_nlink == 1
        )
        check(not before.st_mode & 0o077 and 0 < before.st_size <= MAX_BYTES)
        raw = os.read(fd, MAX_BYTES + 1)
        check(len(raw) == before.st_size and not os.read(fd, 1))
        value = decode_json(raw, "native admission retirement")
        check(canonical(value) == raw)
        marker_document(value)
        check(file_identity(os.fstat(fd)) == file_identity(before))
        check(
            file_identity(os.stat(NAME, dir_fd=parent, follow_symlinks=False))
            == file_identity(before)
        )
        return value, raw
    finally:
        os.close(fd)


def retire(journal, remote, original_ready):
    """Append DENIAL only to the exact pre-native store, under its write lock.

    Failed publication/auth/readback is never undone. New metadata is not an
    original exit witness or a current cgroup/device/driver reacceptance proof.
    """
    from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal

    check(type(journal) is S1InstallJournal and journal.existing_only and not journal.read_only)
    check(type(remote) is RetirementRemote)
    _local(journal)
    view = remote.view()  # Current administrator auth, including replay.
    body = _body(journal.header, view, original_ready)
    interrupted = interrupted_reference(view, body)
    if interrupted is not None:
        from gpu_platform_agent.incident_interrupted_session import verify_reference

        verify_reference(journal, original_ready, body, interrupted)
    check(str(journal.directory) == body["original_directory"])
    check(Path("/proc/sys/kernel/random/boot_id").read_text().strip() == body["boot_id"])
    raw = canonical(body)
    check(len(raw) <= MAX_BYTES)
    journal.c.execute("BEGIN IMMEDIATE")
    try:
        _local(journal)
        check(journal.c.execute("PRAGMA journal_mode").fetchone()[0] == "delete")
        state = journal.host_status()
        check(state_matches(state, body, interrupted=interrupted is not None))
        check(_raw_s1(journal) == (body["S1_metadata_bytes"], body["S1_metadata_sha256"]))
        with opened(str(journal.directory), directory=True) as parent:
            pin = DirectoryPin(**body["original_directory_pin"])
            pin.matches(parent)
            check(remote.view() == view)
            try:
                fd = os.open(
                    NAME,
                    os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
                    0o600,
                    dir_fd=parent,
                )
            except FileExistsError:
                check(_marker(parent) == (body, raw), "IncidentNativeRetirementConflict")
                # A retry may only sync/read the same complete bytes, never repair
                # an empty/partial/foreign marker or create a replacement.
                fd = os.open(NAME, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=parent)
                created = False
            else:
                created = True
            try:
                if created:
                    offset = 0
                    while offset < len(raw):
                        size = os.write(fd, raw[offset:])
                        check(type(size) is int and size > 0)
                        offset += size
                marker_pin = file_identity(os.fstat(fd))
                os.fsync(fd)
                check(file_identity(os.fstat(fd)) == marker_pin)
                check(
                    file_identity(os.stat(NAME, dir_fd=parent, follow_symlinks=False)) == marker_pin
                )
            finally:
                os.close(fd)
            os.fsync(parent)
            check(file_identity(os.stat(NAME, dir_fd=parent, follow_symlinks=False)) == marker_pin)
            check(_marker(parent) == (body, raw))
            pin.matches(parent)
            check(remote.view() == view)  # Revocation leaves conservative denial.
            check(journal.host_status() == state)
            check(_raw_s1(journal) == (body["S1_metadata_bytes"], body["S1_metadata_sha256"]))
            _local(journal)
            check(Path("/proc/sys/kernel/random/boot_id").read_text().strip() == body["boot_id"])
        journal.c.commit()
        return dict(
            marker=body,
            marker_sha256=digest(body),
            created=created,
            original_S1_bytes_and_history_preserved=True,
            **pending_authority(),
        )
    except BaseException:
        journal.c.rollback()
        raise


def status(journal):
    """Historical marker metadata only; no auth, effects, repair or cached permit."""
    _local(journal)
    with opened(str(journal.directory), directory=True) as parent:
        value, _ = _marker(parent)
        DirectoryPin(**value["original_directory_pin"]).matches(parent)
    check(value["original_directory"] == str(journal.directory))
    check(value["S1_header_sha256"] == digest(journal.header))
    _local(journal)
    return dict(
        marker=value, marker_sha256=digest(value), historical_receipt=True, **pending_authority()
    )


def main():
    import argparse

    from gpu_platform_agent.authority_relay import _read, read_token
    from gpu_platform_agent.node_journal import write_new
    from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
    from gpu_platform_agent.runtime_gpu_host_runtime import _journal_inputs, _startup_inputs

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("retire", "status", "systemd-retire", "systemd-status"))
    for name in ("startup-file", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--original-ready", type=Path)
    for name in (
        "server",
        "deployment-id",
        "token-file",
        "ca-file",
        "ca-sha256",
        "connect-address",
    ):
        parser.add_argument("--" + name)
    args = parser.parse_args()
    check(os.geteuid() == 0 and args.output.is_absolute())
    startup, _ = _startup_inputs(
        decode_json(_read(args.startup_file, 2 * 1024**2), "original startup")
    )
    values = _journal_inputs(startup)
    check(Path(values["directory"]).is_relative_to("/var/lib/gpu-platform"))
    journal = S1InstallJournal(
        **values, **({"existing_only": True} if args.stage == "retire" else {"read_only": True})
    )
    try:
        if args.stage != "status":
            check(
                args.server is not None
                and args.token_file is not None
                and args.deployment_id is not None
                and args.original_ready is not None
            )
            original = _read(args.original_ready, 2 * 1024**2)
            remote = RetirementRemote(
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
            if args.stage == "retire":
                value = retire(journal, remote, original)
            else:
                from gpu_platform_agent.incident_systemd_session import retire as retire_systemd

                value = retire_systemd(
                    journal, remote, original, status_only=args.stage == "systemd-status"
                )
                write_new(args.output, canonical(value))
                print(json.dumps(dict(profile=value["profile"], **pending_authority())))
                return
        else:
            value = status(journal)
        write_new(args.output, canonical(value))
        print(
            json.dumps(
                dict(
                    profile=PROFILE,
                    marker_sha256=value["marker_sha256"],
                    historical_receipt=True,
                    **pending_authority(),
                )
            )
        )
    finally:
        journal.close()


if __name__ == "__main__":
    # The systemd subcommands use an exact RetirementRemote type guard.
    # Use the installed module's identity when Python is invoked with -m.
    from gpu_platform_agent.incident_native_retirement import main as installed_main

    installed_main()
