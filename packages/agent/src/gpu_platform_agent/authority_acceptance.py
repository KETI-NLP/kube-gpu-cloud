"""Durable acceptance of the existing private authority relay path.

This runner verifies raw/head/ACK continuity and restart-safe replay for the
exact two-rank authority source set.  It does not project usage, authorize
settlement, or claim physical release.
"""

import argparse
import hashlib
import json
import os
import stat
import urllib.parse
from pathlib import Path
from uuid import UUID

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.allocation_authority import registration as allocation_registration
from gpu_platform_evidence.release_authority import registration as release_registration

from gpu_platform_agent.allocation_outbox import AllocationOutbox
from gpu_platform_agent.authority_relay import AuthorityRemote, _read, read_registration, read_token
from gpu_platform_agent.release_outbox import ReleaseOutbox

SPEC_CONTRACT = "gpu-platform-authority-relay-acceptance-spec/v1"
RECEIPT_CONTRACT = "gpu-platform-authority-relay-acceptance/v1"
RELEASE_CAPABILITIES = frozenset({"launch_fence", "independent_deadline", "physical_release"})
MAX_SPEC = 128 * 1024
MAX_RECEIPT = 512 * 1024


def _check(value, reason):
    if not value:
        raise ValueError(reason)


def _absolute(value, reason):
    _check(
        type(value) is str and Path(value).is_absolute() and ".." not in Path(value).parts, reason
    )
    return value


def _uuid(value, reason):
    try:
        _check(str(UUID(value)) == value, reason)
    except (ValueError, TypeError, AttributeError):
        raise ValueError(reason) from None
    return value


def _read_spec(path):
    raw = _read(path, MAX_SPEC, private=True)
    try:
        value = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ValueError("InvalidAuthorityAcceptanceSpec") from None
    _check(canonical(value) == raw, "CanonicalAuthorityAcceptanceSpecRequired")
    _check(
        type(value) is dict
        and set(value) == {"contract", "run_id", "server", "ca_file", "ca_sha256", "sources"}
        and value["contract"] == SPEC_CONTRACT,
        "InvalidAuthorityAcceptanceSpec",
    )
    _uuid(value["run_id"], "InvalidAuthorityAcceptanceRunID")
    parsed = urllib.parse.urlsplit(value["server"] if type(value["server"]) is str else "")
    loopback = parsed.hostname in {"127.0.0.1", "::1", "localhost"}
    _check(
        parsed.scheme in {"http", "https"}
        and (parsed.scheme == "https" or loopback)
        and parsed.hostname
        and not parsed.username
        and not parsed.password
        and not parsed.query
        and not parsed.fragment
        and parsed.path in {"", "/"},
        "FixedAuthorityOriginRequired",
    )
    if parsed.scheme == "https":
        _absolute(value["ca_file"], "PinnedAuthorityCARequired")
        _check(
            type(value["ca_sha256"]) is str
            and len(value["ca_sha256"]) == 64
            and all(character in "0123456789abcdef" for character in value["ca_sha256"]),
            "PinnedAuthorityCARequired",
        )
    else:
        _check(
            value["ca_file"] is None and value["ca_sha256"] is None,
            "UnexpectedAuthorityCA",
        )
    _check(
        type(value["sources"]) is list and len(value["sources"]) == 8,
        "ExactAuthoritySourceSetRequired",
    )
    for source in value["sources"]:
        _check(
            type(source) is dict
            and set(source) == {"kind", "directory", "registration_file", "token_file"}
            and source["kind"] in {"allocation", "release"},
            "InvalidAuthoritySourceEntry",
        )
        for field in ("directory", "registration_file", "token_file"):
            _absolute(source[field], "AbsoluteAuthoritySourcePathRequired")
    identities = [
        (source["kind"], source["directory"], source["registration_file"], source["token_file"])
        for source in value["sources"]
    ]
    _check(len(set(identities)) == len(identities), "DuplicateAuthoritySourceEntry")
    for field in ("directory", "registration_file", "token_file"):
        _check(
            len({source[field] for source in value["sources"]}) == len(value["sources"]),
            "AuthoritySourceCustodyMustBeDistinct",
        )
    return value, hashlib.sha256(raw).hexdigest()


def _source_set(spec):
    sources = []
    for item in spec["sources"]:
        registered = read_registration(item["registration_file"])
        if item["kind"] == "allocation":
            allocation_registration(registered)
        else:
            release_registration(registered)
        token = read_token(item["token_file"])
        sources.append({**item, "registered": registered, "token": token})
    registrations = [item["registered"]["registration"] for item in sources]
    allocation = [row for row in registrations if row["capabilities"] == ["allocation_authority"]]
    release = [row for row in registrations if set(row["capabilities"]) <= RELEASE_CAPABILITIES]
    _check(len(allocation) == 2 and len(release) == 6, "ExactAuthoritySourceSetRequired")
    _check(
        all(
            item["kind"] == ("allocation" if row in allocation else "release")
            for item, row in zip(sources, registrations, strict=True)
        ),
        "AuthoritySourceKindMismatch",
    )
    _check(
        len({row["source_id"] for row in registrations}) == 8
        and len({row["epoch"] for row in registrations}) == 8
        and len({row["principal"] for row in registrations}) == 8,
        "IndependentAuthoritySourcesRequired",
    )
    _check(
        len({row["scope"]["cluster_uid"] for row in registrations}) == 1
        and len({row["authority_binding"] for row in registrations}) == 1,
        "AuthoritySourceScopeMismatch",
    )
    nodes = {row["scope"]["node_uid"] for row in allocation}
    _check(len(nodes) == 2, "TwoAuthorityNodesRequired")
    for node in nodes:
        node_rows = [row for row in registrations if row["scope"]["node_uid"] == node]
        allocated = [row for row in node_rows if row["capabilities"] == ["allocation_authority"]]
        released = {row["capabilities"][0]: row for row in node_rows if row in release}
        _check(
            len(allocated) == 1 and set(released) == RELEASE_CAPABILITIES and len(node_rows) == 4,
            "PerNodeAuthorityCapabilitiesRequired",
        )
        base = allocated[0]
        _check(
            all(
                row["scope"] == base["scope"] and row["devices"] == base["devices"]
                for row in node_rows
            ),
            "PerNodeAuthorityScopeMismatch",
        )
    return sources


def _private_receipt_target(path):
    path = Path(path)
    _check(path.is_absolute(), "AbsoluteAuthorityReceiptPathRequired")
    try:
        parent = os.open(
            path.parent,
            os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC,
        )
    except OSError:
        raise ValueError("PrivateAuthorityReceiptDirectoryRequired") from None
    try:
        info = os.fstat(parent)
        _check(
            stat.S_ISDIR(info.st_mode)
            and info.st_uid == os.geteuid()
            and info.st_mode & 0o077 == 0,
            "PrivateAuthorityReceiptDirectoryRequired",
        )
        try:
            os.stat(path.name, dir_fd=parent, follow_symlinks=False)
        except FileNotFoundError:
            return path, parent
        raise ValueError("AuthorityAcceptanceReceiptExists")
    except BaseException:
        os.close(parent)
        raise


def _remote(factory, source, spec):
    return factory(
        source["kind"],
        spec["server"],
        source["token"],
        ca_file=spec["ca_file"],
        ca_sha256=spec["ca_sha256"],
    )


def _box(source):
    kind = source["kind"]
    cls = AllocationOutbox if kind == "allocation" else ReleaseOutbox
    return cls(source["directory"], source["registered"])


def _verify_central(box, remote, registered):
    sessions = box.accepted_sessions()
    _check(
        sessions and all(row["fully_acknowledged"] for row in sessions), "AuthorityAckIncomplete"
    )
    for row in sessions:
        central = remote.get_session(row["session_id"])
        _check(
            type(central) is dict
            and central.get("source_id") == registered["source_id"]
            and central.get("epoch") == registered["epoch"]
            and central.get("current_registration") is True
            and central.get("state") != "Conflict"
            and central.get("head_sequence") == row["head_sequence"]
            and central.get("maximum_sequence") == row["head_sequence"]
            and central.get("head_hash") == row["head_hash"],
            "AuthorityCentralHeadChanged",
        )
    return sessions


def _write_receipt(path, parent, receipt):
    raw = canonical(receipt)
    _check(len(raw) <= MAX_RECEIPT, "AuthorityAcceptanceReceiptTooLarge")
    descriptor = os.open(
        path.name,
        os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
        0o600,
        dir_fd=parent,
    )
    try:
        offset = 0
        while offset < len(raw):
            written = os.write(descriptor, raw[offset:])
            _check(written > 0, "AuthorityAcceptanceReceiptWriteFailed")
            offset += written
        os.fsync(descriptor)
        info = os.fstat(descriptor)
        _check(
            stat.S_ISREG(info.st_mode)
            and info.st_uid == os.geteuid()
            and info.st_nlink == 1
            and stat.S_IMODE(info.st_mode) == 0o600
            and info.st_size == len(raw),
            "PrivateAuthorityAcceptanceReceiptRequired",
        )
    finally:
        os.close(descriptor)
    os.fsync(parent)
    return hashlib.sha256(raw).hexdigest()


def read_authority_acceptance_receipt(path, expected_sha256):
    """Reopen and strictly verify a closed receipt after process restart."""
    raw = _read(path, MAX_RECEIPT, private=True)
    _check(
        type(expected_sha256) is str
        and len(expected_sha256) == 64
        and hashlib.sha256(raw).hexdigest() == expected_sha256,
        "AuthorityAcceptanceReceiptHashMismatch",
    )
    try:
        receipt = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ValueError("InvalidAuthorityAcceptanceReceipt") from None
    _check(canonical(receipt) == raw, "InvalidAuthorityAcceptanceReceipt")
    _check(
        type(receipt) is dict
        and set(receipt)
        == {
            "contract",
            "run_id",
            "spec_sha256",
            "cluster_uid",
            "authority_binding",
            "source_count",
            "first_pass_delivered",
            "restart_pass_delivered",
            "sources",
            "central_currentness_verified",
            "raw_head_ack_verified",
            "restart_lookup_before_retry_verified",
            "user_lws_execution_verified",
            "accounting_eligible",
            "release_verified",
            "settlement_authorized",
            "physical_gpu_release_claimed",
            "p1_o3_live_accepted",
        }
        and receipt["contract"] == RECEIPT_CONTRACT
        and receipt["source_count"] == 8
        and type(receipt["first_pass_delivered"]) is int
        and 0 <= receipt["first_pass_delivered"] <= 8
        and receipt["restart_pass_delivered"] == 0
        and receipt["central_currentness_verified"] is True
        and receipt["raw_head_ack_verified"] is True
        and receipt["restart_lookup_before_retry_verified"] is True
        and receipt["user_lws_execution_verified"] is False
        and receipt["accounting_eligible"] is False
        and receipt["release_verified"] is False
        and receipt["settlement_authorized"] is False
        and receipt["physical_gpu_release_claimed"] is False
        and receipt["p1_o3_live_accepted"] is False,
        "InvalidAuthorityAcceptanceReceipt",
    )
    _uuid(receipt["run_id"], "InvalidAuthorityAcceptanceReceipt")
    _uuid(receipt["cluster_uid"], "InvalidAuthorityAcceptanceReceipt")
    for field in ("spec_sha256", "authority_binding"):
        _check(
            type(receipt[field]) is str
            and len(receipt[field]) == 64
            and all(character in "0123456789abcdef" for character in receipt[field]),
            "InvalidAuthorityAcceptanceReceipt",
        )
    sources = receipt["sources"]
    _check(type(sources) is list and len(sources) == 8, "InvalidAuthorityAcceptanceReceipt")
    for source in sources:
        _check(
            type(source) is dict
            and set(source)
            == {
                "kind",
                "source_id",
                "epoch",
                "registration_revision",
                "registration_digest",
                "node_uid",
                "capabilities",
                "sessions",
            }
            and source["kind"] in {"allocation", "release"}
            and type(source["registration_revision"]) is int
            and source["registration_revision"] >= 1
            and type(source["registration_digest"]) is str
            and len(source["registration_digest"]) == 64
            and all(character in "0123456789abcdef" for character in source["registration_digest"])
            and type(source["sessions"]) is list
            and source["sessions"],
            "InvalidAuthorityAcceptanceReceipt",
        )
        for field in ("source_id", "epoch", "node_uid"):
            _uuid(source[field], "InvalidAuthorityAcceptanceReceipt")
        for session in source["sessions"]:
            _check(
                type(session) is dict
                and set(session)
                == {
                    "session_id",
                    "head_sequence",
                    "head_hash",
                    "retained",
                    "acknowledged",
                    "fully_acknowledged",
                }
                and type(session["head_sequence"]) is int
                and session["head_sequence"] >= 1
                and type(session["retained"]) is int
                and session["retained"] == session["head_sequence"]
                and session["acknowledged"] == session["retained"]
                and session["fully_acknowledged"] is True
                and type(session["head_hash"]) is str
                and len(session["head_hash"]) == 64
                and all(character in "0123456789abcdef" for character in session["head_hash"]),
                "InvalidAuthorityAcceptanceReceipt",
            )
            _uuid(session["session_id"], "InvalidAuthorityAcceptanceReceipt")
    _check(
        len({source["source_id"] for source in sources}) == 8
        and len({source["epoch"] for source in sources}) == 8
        and len({source["node_uid"] for source in sources}) == 2,
        "InvalidAuthorityAcceptanceReceipt",
    )
    for node in {source["node_uid"] for source in sources}:
        rows = [source for source in sources if source["node_uid"] == node]
        _check(
            len(rows) == 4
            and {(source["kind"], tuple(source["capabilities"])) for source in rows}
            == {
                ("allocation", ("allocation_authority",)),
                ("release", ("launch_fence",)),
                ("release", ("independent_deadline",)),
                ("release", ("physical_release",)),
            },
            "InvalidAuthorityAcceptanceReceipt",
        )
    return receipt


def _accept_authority_relay(spec_file, receipt_path, receipt_parent, remote_factory):
    spec, spec_sha256 = _read_spec(spec_file)
    sources = _source_set(spec)
    remotes = [_remote(remote_factory, source, spec) for source in sources]
    first, second, summaries = [], [], []
    for source, remote in zip(sources, remotes, strict=True):
        box = _box(source)
        try:
            status = box.status()
            _check(status["retained"] > 0 and not status["quarantined"], "AuthorityRawMissing")
            first.append(box.flush(remote))
        finally:
            box.close()
    for source, remote in zip(sources, remotes, strict=True):
        box = _box(source)
        try:
            replay = box.flush(remote)
            _check(replay["delivered"] == 0, "AuthorityRestartRedelivered")
            second.append(replay)
            registration = source["registered"]["registration"]
            rows = _verify_central(box, remote, registration)
            summaries.append(
                {
                    "kind": source["kind"],
                    "source_id": registration["source_id"],
                    "epoch": registration["epoch"],
                    "registration_revision": registration["revision"],
                    "registration_digest": digest(source["registered"]),
                    "node_uid": registration["scope"]["node_uid"],
                    "capabilities": registration["capabilities"],
                    "sessions": rows,
                }
            )
        finally:
            box.close()
    receipt = {
        "contract": RECEIPT_CONTRACT,
        "run_id": spec["run_id"],
        "spec_sha256": spec_sha256,
        "cluster_uid": sources[0]["registered"]["registration"]["scope"]["cluster_uid"],
        "authority_binding": sources[0]["registered"]["registration"]["authority_binding"],
        "source_count": len(sources),
        "first_pass_delivered": sum(row["delivered"] for row in first),
        "restart_pass_delivered": sum(row["delivered"] for row in second),
        "sources": sorted(
            summaries, key=lambda row: (row["node_uid"], row["kind"], row["source_id"])
        ),
        "central_currentness_verified": True,
        "raw_head_ack_verified": True,
        "restart_lookup_before_retry_verified": True,
        "user_lws_execution_verified": False,
        "accounting_eligible": False,
        "release_verified": False,
        "settlement_authorized": False,
        "physical_gpu_release_claimed": False,
        "p1_o3_live_accepted": False,
    }
    receipt_sha256 = _write_receipt(receipt_path, receipt_parent, receipt)
    return {**receipt, "receipt_sha256": receipt_sha256}


def accept_authority_relay(spec_file, receipt_file, *, remote_factory=AuthorityRemote):
    """Flush, restart, recheck current heads, and create a non-authoritative receipt."""
    receipt_path, receipt_parent = _private_receipt_target(receipt_file)
    try:
        return _accept_authority_relay(
            spec_file,
            receipt_path,
            receipt_parent,
            remote_factory,
        )
    finally:
        os.close(receipt_parent)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec-file", required=True)
    parser.add_argument("--receipt-file", required=True)
    args = parser.parse_args(argv)
    result = accept_authority_relay(args.spec_file, args.receipt_file)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
