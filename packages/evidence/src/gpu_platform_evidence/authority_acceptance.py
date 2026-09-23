"""Strict shared contract for a closed authority-relay acceptance receipt."""

import re
from uuid import UUID

RECEIPT_CONTRACT = "gpu-platform-authority-relay-acceptance/v1"
RELEASE_CAPABILITIES = frozenset({"launch_fence", "independent_deadline", "physical_release"})
SHA256 = re.compile(r"[0-9a-f]{64}")


def _check(value, reason="InvalidAuthorityAcceptanceReceipt"):
    if not value:
        raise ValueError(reason)


def _uuid(value):
    try:
        _check(type(value) is str and str(UUID(value)) == value)
    except (ValueError, TypeError, AttributeError):
        raise ValueError("InvalidAuthorityAcceptanceReceipt") from None


def _sha(value):
    return type(value) is str and SHA256.fullmatch(value) is not None


def validate_authority_acceptance_receipt(receipt):
    """Validate values independently of filesystem custody and byte pinning."""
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
        and receipt["p1_o3_live_accepted"] is False
    )
    _uuid(receipt["run_id"])
    _uuid(receipt["cluster_uid"])
    _check(_sha(receipt["spec_sha256"]) and _sha(receipt["authority_binding"]))
    sources = receipt["sources"]
    _check(type(sources) is list and len(sources) == 8)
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
            and _sha(source["registration_digest"])
            and type(source["sessions"]) is list
            and source["sessions"]
        )
        for field in ("source_id", "epoch", "node_uid"):
            _uuid(source[field])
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
                and _sha(session["head_hash"])
            )
            _uuid(session["session_id"])
    _check(
        len({source["source_id"] for source in sources}) == 8
        and len({source["epoch"] for source in sources}) == 8
        and len({source["node_uid"] for source in sources}) == 2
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
            }
        )
    return receipt
