"""Prospective delivery policy in the EXISTING S1; never physical authority."""

from urllib.parse import urlsplit

from gpu_platform_evidence import digest
from gpu_platform_evidence import runtime_gsp_diagnostic as gsp
from gpu_platform_evidence.node_observation import require, sha, shape, uuid
from gpu_platform_evidence.observation import registration

PROFILE = "runtime-original-gsp-relay-binding/v1"
KIND = "GSPRelayBound"


def path(value):
    require(type(value) is str and 1 < len(value) <= 4096 and value.startswith("/"))
    require(all(p not in {"", ".", ".."} for p in value.split("/")[1:]))
    require("\0" not in value)


def destination(value):
    shape(value, "server ca_sha256")
    server = value["server"]
    require(type(server) is str and len(server) <= 2048)
    require(all(0x21 <= ord(ch) <= 0x7E for ch in server))
    parsed = urlsplit(server)
    require(
        parsed.scheme in {"http", "https"}
        and parsed.hostname
        and not parsed.username
        and not parsed.password
        and not parsed.query
        and not parsed.fragment
        and not parsed.path
        and parsed.port != 0
    )
    if parsed.scheme == "http":
        require(parsed.hostname in {"127.0.0.1", "::1", "localhost"} and value["ca_sha256"] is None)
    else:
        sha(value["ca_sha256"])


def outbox(value):
    shape(value, "directory directory_pin database_pin")
    path(value["directory"])
    for name, mode in (("directory_pin", 0o040000), ("database_pin", 0o100000)):
        pin = value[name]
        shape(pin, "device inode owner mode")
        require(all(type(v) is int and 0 <= v < 2**64 for v in pin.values()))
        require(pin["inode"] > 0 and pin["owner"] < 2**32)
        require(pin["mode"] & 0o170000 == mode and not pin["mode"] & 0o077)


def record_id(scope, value):
    return digest(dict(scope=scope, kind=KIND, payload=digest(value)))


def replay(value, scope, journal_key, opened, ready, operations, diagnostics):
    shape(
        value,
        "profile scope_sha256 open_sha256 ready_sha256 pod_uid registration outbox destination "
        + gsp.FALSE,
    )
    require(value["profile"] == PROFILE and all(value[k] is False for k in gsp.FALSE.split()))
    require(value["scope_sha256"] == digest(scope) and opened is not None and ready is not None)
    require(value["open_sha256"] == digest(opened) and value["ready_sha256"] == digest(ready))
    require(
        not operations.keys() & {"create", "start", "terminate", "kill", "delete", "device-deny"}
    )
    require(not any(k.startswith("deadline-stop-") for k in operations))
    require(
        all(not entry.keys() & {"read", "raw", "end", "cleanup"} for entry in diagnostics.values())
    )
    uuid(value["pod_uid"])
    require(value["pod_uid"] == opened["snapshot"]["allocation"]["pod_uid"])
    reg = value["registration"]
    registration(reg)
    require(reg["registration"]["public_key"] != journal_key)
    require(value["pod_uid"] in reg["pod_uids"])
    require(all(scope[k] == v for k, v in reg["registration"]["scope"].items()))
    outbox(value["outbox"])
    destination(value["destination"])
