"""Bounded live publisher of EXISTING signed outbox rows, not an observer/authority.

Use inside the approved relay namespace with a source-only API credential.
Never open a signing key, create an outbox, synthesize Gap, close an observer,
change a lease, or release any reservation/Credit/slot on publisher completion.
"""

import argparse
import json
import os
import stat
import sys
import time
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gpu_platform_agent.observation_archive import negotiate  # noqa: E402
from gpu_platform_agent.observation_outbox import (  # noqa: E402
    ObservationOutbox,
    read_private_token,
    read_registration,
)
from gpu_platform_agent.observation_remote import ObservationRemote  # noqa: E402
from gpu_platform_agent.strict_json import decode_retained_json  # noqa: E402
from gpu_platform_evidence import canonical, digest  # noqa: E402
from gpu_platform_evidence.node_observation import sha, uuid  # noqa: E402


def check(value):
    if not value:
        raise ValueError("LiveObservationPublisherRejected")


def pin(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid, info.st_nlink)


class LivePublisher:
    """Same existing directory/DB inode, immutable source; mutable tail is expected.

    One cycle reuses flush's lookup-before-POST, receipt/archive verification,
    immutable ACKs and quarantine. It never retries inside a failed cycle.
    The original caller may issue another cycle after a transport loss; the
    same durable rows then recover the committed receipt without reposting.
    Reopening after a process restart requires the existing same source/outbox,
    not PID discovery or adoption of a native original owner.
    """

    def __init__(self, directory, registered, remote):
        self.directory = Path(directory)
        check(self.directory.is_absolute() and ".." not in self.directory.parts)
        self.registered = json.loads(canonical(registered))
        self.source_pin = canonical(self.registered)
        self.remote = remote
        self.directory_fd = os.open(
            self.directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
        )
        self.box = None
        try:
            directory_info = os.fstat(self.directory_fd)
            check(directory_info.st_uid == os.geteuid() and directory_info.st_mode & 0o077 == 0)
            self.directory_pin = pin(directory_info)
            # Existence is mandatory BEFORE the potentially creating constructor.
            self.path = self.directory / "observation.sqlite"
            self.db_fd = os.open(
                "observation.sqlite",
                os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC,
                dir_fd=self.directory_fd,
            )
            info = os.fstat(self.db_fd)
            check(
                stat.S_ISREG(info.st_mode)
                and info.st_uid == os.geteuid()
                and info.st_nlink == 1
                and info.st_mode & 0o077 == 0
                and info.st_size > 0
            )
            self.db_pin = pin(info)
            self.current()
            self.box = ObservationOutbox(self.directory, self.registered, existing_only=True)
            self.current()
        except BaseException:
            self.close()
            raise

    def current(self):
        check(canonical(self.registered) == self.source_pin)
        check(pin(os.fstat(self.directory_fd)) == self.directory_pin)
        check(pin(os.lstat(self.directory)) == self.directory_pin)
        check(pin(os.fstat(self.db_fd)) == self.db_pin and pin(os.lstat(self.path)) == self.db_pin)

    def cycle(self):
        self.current()
        check(self.box is not None and self.box.private_key is None)
        assert self.box is not None
        check(canonical(self.box.registered) == self.source_pin)
        result = self.box.flush(self.remote, verify_archives=True)
        self.current()
        return dict(
            source_id=self.registered["registration"]["source_id"],
            epoch=self.registered["registration"]["epoch"],
            retained=result["retained"],
            acknowledged=result["acknowledged"],
            delivered=result["delivered"],
            source_private_key_read=False,
            observer_closed=False,
            allocation_or_fence_authority=False,
            accounting_or_credit_authority=False,
        )

    def close(self):
        if self.box is not None:
            self.box.close()
            self.box = None
        for name in ("db_fd", "directory_fd"):
            fd = getattr(self, name, None)
            if fd is not None:
                os.close(fd)
                setattr(self, name, None)

    def acknowledged_terminal(self):
        """The original observer's terminal batch, after every retained row has an ACK."""
        self.current()
        assert self.box is not None
        rows = self.box.c.execute(
            "SELECT raw FROM batches WHERE NOT EXISTS (SELECT 1 FROM quarantine) "
            "AND (SELECT count(DISTINCT session) FROM batches)=1 "
            "AND NOT EXISTS (SELECT 1 FROM batches b LEFT JOIN acks a "
            "ON a.session=b.session AND a.seq=b.seq WHERE a.seq IS NULL) "
            "ORDER BY seq DESC LIMIT 1"
        ).fetchone()
        if rows is None:
            return None
        last = decode_retained_json(rows[0])
        if last["kind"] == "Gap":
            return dict(session_id=last["session_id"], sequence=last["sequence"], head=digest(last))
        return None


def publish(
    directory,
    registered,
    remote,
    duration_seconds,
    *,
    clock=time.monotonic,
    wait=time.sleep,
    period=0.25,
    drain_terminal=False,
):
    """Bound publishing only. Duration expiration is NOT continuity/return proof."""
    check(type(duration_seconds) is int and 1 <= duration_seconds <= 600)
    check(type(period) in (int, float) and 0 < period <= 5)
    check(type(drain_terminal) is bool)
    deadline = clock() + duration_seconds + (20 if drain_terminal else 0)
    publisher = LivePublisher(directory, registered, remote)
    cycles, last, terminal = 0, None, None
    try:
        while clock() < deadline:
            last = publisher.cycle()
            cycles += 1
            if drain_terminal:
                terminal = publisher.acknowledged_terminal()
                if terminal is not None:
                    break
            remaining = deadline - clock()
            if remaining > 0:
                wait(min(period, remaining))
        if drain_terminal and terminal is None:
            raise ValueError("ObservationTerminalNotAcknowledged")
        return dict(
            contract="gpu-platform-live-observation-publisher/v1",
            registration_digest=digest(registered),
            cycles=cycles,
            last=last,
            publisher_window_ended=True,
            observer_closed=False,
            source_registration_or_socket_modified=False,
            GPU_return_or_settlement=False,
            **({"acknowledged_terminal": terminal} if drain_terminal else {}),
        )
    finally:
        publisher.close()


def inspect_prefix(directory, registered, remote, session, sequence, head_hash, *, published):
    """Existing signed prefix/current source GETs only; no flush/ACK/key writes.

    Initialized is a prerequisite to constructing a publisher, not published
    readiness. The caller supplies the ORIGINAL synchronized-ready receipt and
    separately rechecks that observer and actual group. Normal callback tails
    may advance; Gap/quarantine/revocation cannot be interpreted as continuity.
    """
    uuid(session)
    sha(head_hash)
    check(type(sequence) is int and 2 <= sequence <= 10000 and type(published) is bool)
    reader = LivePublisher(directory, registered, remote)
    try:
        if remote is not None:
            negotiate(remote)  # authenticated current source/epoch, not a new session
        check(not published or remote is not None)
        box = reader.box
        assert box is not None
        box.c.execute("BEGIN")
        try:
            box.validate()
            check(not box.status()["quarantined"])
            sessions = box.c.execute("SELECT DISTINCT session FROM batches").fetchall()
            check(sessions == [(session,)])
            rows = box.c.execute(
                "SELECT seq,raw FROM batches WHERE session=? ORDER BY seq", (session,)
            ).fetchall()
            raws = {seq: decode_retained_json(raw) for seq, raw in rows}
        finally:
            box.c.rollback()  # release SQLite snapshot BEFORE remote requests
        check(
            sequence in raws
            and raws[sequence]["kind"] == "Synchronize"
            and digest(raws[sequence]) == head_hash
        )
        initialized = raws[max(raws)]["kind"] != "Gap"
        if published:
            result = box.synchronized_prefix_current(remote, session, sequence, head_hash)
        else:
            result = dict(
                source_id=registered["registration"]["source_id"],
                epoch=registered["registration"]["epoch"],
                session_id=session,
                sequence=sequence,
                head_hash=head_hash,
                synchronized_prefix_current=False,
                uploaded=0,
                local_ACK_writes=0,
                accounting_eligible=False,
                execution_enabled=False,
            )
        if remote is not None:
            negotiate(remote)
        reader.current()
        box.validate()
        check(not box.status()["quarantined"])
        tail = box.c.execute(
            "SELECT raw FROM batches WHERE session=? ORDER BY seq DESC LIMIT 1", (session,)
        ).fetchone()
        check(tail is not None)
        initialized = initialized and decode_retained_json(tail[0])["kind"] != "Gap"
        result["initialized_prefix_current"] = bool(initialized)
        result["synchronized_prefix_current"] = (
            result["synchronized_prefix_current"] and initialized
        )
        result["source_private_key_read"] = False
        result["observer_closed"] = False
        check(box.c.total_changes == 0)
        return result
    finally:
        reader.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--registration", type=Path, required=True)
    parser.add_argument("--token-file", type=Path, required=True)
    parser.add_argument("--url", required=True)
    parser.add_argument("--ca-file", type=Path, required=True)
    parser.add_argument("--ca-sha256", required=True)
    parser.add_argument("--duration-seconds", type=int, default=120)
    parser.add_argument("--drain-terminal", action="store_true")
    args = parser.parse_args()
    registered = read_registration(args.registration)
    remote = ObservationRemote(
        args.url,
        read_private_token(args.token_file),
        ca_file=args.ca_file,
        ca_sha256=args.ca_sha256,
    )
    result = publish(
        args.directory,
        registered,
        remote,
        args.duration_seconds,
        drain_terminal=args.drain_terminal,
    )
    print(json.dumps(result))


if __name__ == "__main__":
    main()
