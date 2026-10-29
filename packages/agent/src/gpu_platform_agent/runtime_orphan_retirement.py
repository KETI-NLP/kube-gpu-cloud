"""Unissued or already-settled ORIGINAL metadata disposal, never GPU authority.

The existing Root Owned caller supplies current whole-graph rights/locks/CAS.
The same-UID private keeper additionally replays its ORIGINAL public journal
and checks positive original kernel end. No key, native effect, FD export,
source, ledger or permission provider. Incomplete/uncertain GPU pairs stay held.
"""

import os
import select
import socket
from dataclasses import replace
from uuid import uuid4

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import sha, shape, uuid

from gpu_platform_agent.runtime_gpu_app_cleanup import prerequisite
from gpu_platform_agent.runtime_kernel_end import cgroup_end, pidfd_exit
from gpu_platform_agent.runtime_kubelet_route import read_at, save_at
from gpu_platform_agent.scoped_runc import DirectoryPin, opened
from gpu_platform_agent.strict_json import decode_json

PROFILE = "gpu-platform-unissued-orphan-metadata-retirement/v1"
SETTLED_PROFILE = "gpu-platform-settled-orphan-metadata-retirement/v1"
FALSE_FIELDS = (
    "execution_enabled physical_release_verified settlement_authorized "
    "allocation_authority_verified independent_deadline_verified accounting_eligible native_invoked"
).split()


def check(value):
    if not value:
        raise ValueError("RuntimeOrphanMetadataRetirementRejected")


def query_valid(value):
    from gpu_platform_agent.runtime_native_fd_keeper import PROFILE as KEEPER

    check(type(value) is dict)
    settled = value.get("operation") == "retire-settled-orphan"
    shape(
        value,
        "profile nonce operation record_sha256 native_head snapshot_sha256 cleanup_sha256"
        + (" claim_release_sha256" if settled else ""),
    )
    uuid(value["nonce"])
    check(
        value["profile"] == KEEPER
        and value["operation"] in {"retire-unissued-orphan", "retire-settled-orphan"}
    )
    for key in ("record_sha256", "native_head", "snapshot_sha256", "cleanup_sha256"):
        sha(value[key])
    if settled:
        sha(value["claim_release_sha256"])


def _keys(query):
    return ("record_sha256", "native_head", "snapshot_sha256", "cleanup_sha256") + (
        ("claim_release_sha256",) if "claim_release_sha256" in query else ()
    )


def _basis(query, state, record):
    if query["operation"] == "retire-settled-orphan":
        from gpu_platform_agent.runtime_settled_orphan import claim_digest

        check(claim_digest(state, record) == query["claim_release_sha256"])
        return "SettledOriginal"
    eligible(state, record)
    return "UnissuedOriginal"


def eligible(state, record):
    check(state.get("deadline_kernel") == record["kernel"])
    check(state.get("gpu_allocation_attempt") is state.get("gpu_allocation_open") is None)
    check("device-allow" not in state["operations"])
    check(prerequisite(state)["original_app_cleanup_recorded"] is True)


def result_valid(value, receipt, record):
    check(type(value) is dict)
    settled = value.get("profile") == SETTLED_PROFILE
    shape(
        value,
        "profile receipt_sha256 record record_sha256 native_head snapshot_sha256 cleanup_sha256 "
        "end metadata_only native_metadata_retired basis "
        + " ".join(FALSE_FIELDS)
        + (" claim_release_sha256" if settled else ""),
    )
    check(value["profile"] == (SETTLED_PROFILE if settled else PROFILE))
    check(value["basis"] == ("SettledOriginal" if settled else "UnissuedOriginal"))
    if settled:
        sha(value["claim_release_sha256"])
    check(value["receipt_sha256"] == digest(receipt))
    check(
        canonical(value["record"]) == canonical(record) and value["record_sha256"] == digest(record)
    )
    for key in ("native_head", "snapshot_sha256", "cleanup_sha256"):
        sha(value[key])
    check(value["metadata_only"] is value["native_metadata_retired"] is True)
    check(all(value[key] is False for key in FALSE_FIELDS))
    shape(value["end"], "anchor group")
    end = value["end"]
    shape(end["anchor"], "profile original_sha256 device inode mode exited")
    check(end["anchor"]["profile"] == "original-pidfd-exit/v1")
    check(end["anchor"]["exited"] is True)
    from gpu_platform_agent.runtime_gpu_host_plan import identity

    check(end["anchor"]["original_sha256"] == identity(record["kernel"]["anchor"]).sha256)
    check(
        all(
            type(end["anchor"][key]) is int and end["anchor"][key] > 0
            for key in ("device", "inode", "mode")
        )
    )
    shape(end["group"], "state identity")
    check(end["group"]["state"] in {"Empty", "Retired"})
    check(end["group"]["identity"] == record["kernel"]["cgroup"])


def read_result(fd, leaf, receipt):
    raw, pin = read_at(fd, leaf + ".retired.json")
    value = decode_json(raw, "orphan metadata retirement")
    check(raw == canonical(value))
    result_valid(value, receipt, value["record"])
    return value, raw, pin


def _sync_result(directory_fd, leaf, receipt, expected):
    """Explicit metadata retry proves durability, not just a visible filename."""
    from gpu_platform_agent.scoped_runc import file_identity

    before = read_result(directory_fd, leaf, receipt)
    check(before[0] == expected)
    fd = os.open(
        leaf + ".retired.json",
        os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC,
        dir_fd=directory_fd,
    )
    try:
        info = os.fstat(fd)
        check(
            dict(device=info.st_dev, inode=info.st_ino, owner=info.st_uid, mode=info.st_mode)
            == before[2]
        )
        os.fsync(fd)
        check(file_identity(os.fstat(fd)) == file_identity(info))
        os.fsync(directory_fd)
        check(read_result(directory_fd, leaf, receipt) == before)
    finally:
        os.close(fd)


def request_retirement(
    receipt,
    record,
    *,
    native_head,
    snapshot_sha256,
    cleanup_sha256,
    completed=None,
    claim_release_sha256=None,
):
    """One explicit RPC. Unknown send/ACK is NOT automatically resent."""
    from gpu_platform_agent.runtime_cri_peer import (
        KernelProcessHandle,
        ShimIdentity,
        socket_peer_handle,
    )
    from gpu_platform_agent.runtime_cri_transport import peer, receive, send
    from gpu_platform_agent.runtime_gpu_host_plan import identity
    from gpu_platform_agent.runtime_native_fd_keeper import (
        LIMIT,
        _answer,
        _response_valid,
        _socket_pin,
        receipt_valid,
    )
    from gpu_platform_agent.runtime_native_fd_keeper import (
        PROFILE as KEEPER,
    )

    receipt_valid(receipt)
    query = dict(
        profile=KEEPER,
        nonce=str(uuid4()),
        operation="retire-unissued-orphan"
        if claim_release_sha256 is None
        else "retire-settled-orphan",
        record_sha256=digest(record),
        native_head=native_head,
        snapshot_sha256=snapshot_sha256,
        cleanup_sha256=cleanup_sha256,
    )
    if claim_release_sha256 is not None:
        query["claim_release_sha256"] = claim_release_sha256
    query_valid(query)
    directory, leaf = receipt["path"].rsplit("/", 1)
    parent = DirectoryPin(**receipt["parent"])
    with opened(directory, directory=True) as directory_fd:
        parent.matches(directory_fd)
        check(
            _socket_pin(os.stat(leaf, dir_fd=directory_fd, follow_symlinks=False))
            == receipt["socket"]
        )
        if completed is not None:
            result_valid(completed, receipt, record)
            check(all(completed[key] == query[key] for key in _keys(query)))
            check(
                completed["basis"]
                == ("UnissuedOriginal" if claim_release_sha256 is None else "SettledOriginal")
            )
            _sync_result(directory_fd, leaf, receipt, completed)
        with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as channel:
            channel.settimeout(5)
            try:
                channel.connect(receipt["path"])
            except ConnectionRefusedError:
                # Already-known durable metadata only, NOT proof the helper
                # exited and never a negative observation -> physical fact.
                check(completed is not None)
                parent.matches(directory_fd)
                check(read_result(directory_fd, leaf, receipt)[0] == completed)
                return completed, False
            expected = identity(receipt["server"])
            check(peer(channel) == (expected.pid, expected.uid, expected.gid))
            actual = ShimIdentity.inspect_kernel(expected.pid)
            check(actual == replace(expected, parent_pid=actual.parent_pid))
            with socket_peer_handle(channel) as raw:
                with KernelProcessHandle(actual, kernel_fd=raw) as held:
                    send(channel, query, LIMIT)
                    with receive(channel, LIMIT) as (answer, fds):
                        check(not fds)
                        value = answer.get("retirement")
                        result_valid(value, receipt, record)
                        check(
                            value["basis"]
                            == (
                                "UnissuedOriginal"
                                if claim_release_sha256 is None
                                else "SettledOriginal"
                            )
                        )
                        _response_valid(answer, _answer(query, accepted=True, retirement=value))
                        check(all(value[key] == query[key] for key in _keys(query)))
                    poll = select.poll()
                    poll.register(held.fd, select.POLLIN)
                    exited = bool(poll.poll(5000))
                    if exited:
                        pidfd_exit(held)  # Same peer pidfd, not a reused PID lookup.
                    parent.matches(directory_fd)
                    check(read_result(directory_fd, leaf, receipt)[0] == value)
                    return value, exited


class Retirement:
    """Same helper's one disposal; failed ACK/store never repeats close()."""

    def __init__(self):
        self.pid, self.attempted, self.result = os.getpid(), False, None

    def retire(self, query, *, receipt, record, held, owner_handle, current, directory_fd, leaf):
        from gpu_platform_agent.runtime_native_fd_custody import read_retirement_prefix

        check(self.pid == os.getpid())
        query_valid(query)
        check(query["record_sha256"] == digest(record))
        current()
        pidfd_exit(owner_handle)  # Positive ORIGINAL owner death, not EOF/absence.
        state = read_retirement_prefix(record["reference"])
        basis = _basis(query, state, record)
        check(state["head"] == query["native_head"])
        if self.attempted:
            check(self.result is not None)  # Partial/unknown close is not retryable.
            assert self.result is not None
            value = decode_json(self.result, "cached orphan metadata retirement")
            check(all(value[key] == query[key] for key in _keys(query)))
        else:
            held.pins()
            end = dict(anchor=pidfd_exit(held.anchor), group=cgroup_end(held.group))
            current()
            check(read_retirement_prefix(record["reference"]) == state)
            value = dict(
                profile=PROFILE if basis == "UnissuedOriginal" else SETTLED_PROFILE,
                receipt_sha256=digest(receipt),
                record=record,
                record_sha256=digest(record),
                native_head=state["head"],
                snapshot_sha256=query["snapshot_sha256"],
                cleanup_sha256=query["cleanup_sha256"],
                end=end,
                metadata_only=True,
                native_metadata_retired=True,
                basis=basis,
                **dict.fromkeys(FALSE_FIELDS, False),
            )
            if basis == "SettledOriginal":
                value["claim_release_sha256"] = query["claim_release_sha256"]
            value = decode_json(canonical(value), "orphan metadata retirement")
            result_valid(value, receipt, record)
            self.attempted = True  # Before close; never repeat an uncertain disposal.
            held.close()
            self.result = canonical(value)
        current()
        check(read_retirement_prefix(record["reference"]) == state)
        try:
            save_at(directory_fd, leaf + ".retired.json", canonical(value))
        except FileExistsError:
            _sync_result(directory_fd, leaf, receipt, value)
        current()
        check(read_result(directory_fd, leaf, receipt)[0] == value)
        return value
