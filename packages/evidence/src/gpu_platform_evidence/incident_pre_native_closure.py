"""Complete pre-effect original bytes + positive durable writer exclusion.

Not an empty-journal shortcut: both closed profiles require the original
bootstrap declaration, complete SQLite bytes, exact root inode and current
kernel fence witness. Legacy v1 additionally requires the positive terminal;
the explicit loss profile never manufactures one. Their dedicated final
consumer may derive bounded non-acquisition, not termination of any runtime
which issued even one host intent.
"""

import base64
import hashlib
import json
import sqlite3
from contextlib import closing

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import ZERO, require, shape

PROFILE = "incident-pre-native-non-acquisition-input/v1"
LOSS_PROFILE = "incident-original-terminal-loss-non-acquisition-input/v1"
LOSS_KIND = "OriginalTerminalLossNonAcquisitionQualified"


def unpack(value, limit):
    require(type(value) is str and len(value) <= (limit + 2) // 3 * 4)
    raw = base64.b64decode(value, validate=True)
    require(0 < len(raw) <= limit and base64.b64encode(raw).decode() == value)
    return raw


def document(raw):
    def pairs(rows):
        value = {}
        for k, v in rows:
            require(k not in value)
            value[k] = v
        return value

    return json.loads(raw, object_pairs_hook=pairs, parse_constant=lambda _: require(False))


def header(raw):
    """Read only bounded ordinary tables from an isolated in-memory SQLite.

    No caller SQL, views, extensions, attach, writes or filesystem database.
    Byte hashes are checked before this parser. Bound VM work and row sizes.
    """
    require(raw.startswith(b"SQLite format 3\0"))
    try:
        with closing(sqlite3.connect(":memory:")) as db:
            db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 131072)
            db.deserialize(raw)
            db.execute("PRAGMA trusted_schema=OFF")
            db.execute("PRAGMA query_only=ON")
            budget = [0]

            def progress():
                budget[0] += 1
                return int(budget[0] > 200)

            db.set_progress_handler(progress, 100)

            def authorize(action, table, _column, _database, _trigger):
                return (
                    sqlite3.SQLITE_OK
                    if action == sqlite3.SQLITE_SELECT
                    or (
                        action == sqlite3.SQLITE_READ
                        and table in {"sqlite_master", "scope", "events"}
                    )
                    else sqlite3.SQLITE_DENY
                )

            db.set_authorizer(authorize)
            rows = db.execute(
                "SELECT type,name FROM sqlite_master WHERE type IN ('table','view')"
            ).fetchall()
            require(sorted(rows) == [("table", "events"), ("table", "scope")])
            require(db.execute("SELECT seq FROM events LIMIT 1").fetchall() == [])
            rows = db.execute("SELECT id,body FROM scope LIMIT 2").fetchall()
            require(len(rows) == 1 and rows[0][0] == 1)
            value = document(rows[0][1])
            require(canonical(value).decode() == rows[0][1])
            return value
    except sqlite3.Error:
        raise ValueError("IncidentOriginalS1Invalid") from None


def original_store(value, binding, fence):
    """Complete original pre-FIRST store, never absence of later telemetry."""
    original = binding["original"]
    ready_raw = unpack(value["ready_base64"], 65536)
    raw = unpack(value["S1_base64"], 65536)
    require(hashlib.sha256(ready_raw).hexdigest() == original["bootstrap_ready_sha256"])
    require(hashlib.sha256(raw).hexdigest() == original["S1_metadata_sha256"])
    require(len(raw) == original["S1_metadata_bytes"])
    ready, scope = document(ready_raw), header(raw)
    shape(scope, "attempt_id manifest_digest cluster_uid node_uid boot_id host_bootstrap")
    require(digest(scope) == original["S1_header_sha256"])
    require(scope["attempt_id"] == original["native_attempt_id"])
    require(all(scope[k] == binding[k] for k in ("cluster_uid", "node_uid", "boot_id")))
    shape(scope["host_bootstrap"], "profile target expected_subject manager daemon link_pin")
    shape(scope["host_bootstrap"]["manager"], "manager_sha256 library library_sha256")
    require(digest(scope["host_bootstrap"]) == scope["manifest_digest"])
    require(original["S1_head"] == fence["marker"]["S1_head"] == ZERO)
    require(ready["event"] == "NativeExecutionBootstrapRetained")
    require(
        all(
            ready[k] is True
            for k in (
                "same_private_FDs",
                "originals_alive",
                "prepared_before_reserve",
                "bootstrap_journal_prepared",
                "no_runtime_attempt",
            )
        )
    )
    require(ready["physical_or_settlement_authority"] is False)
    originals = ready["originals"]
    require(digest(originals) == ready["originals_sha256"])
    startup, kept = originals["startup"], originals["bootstrap_journal"]
    require(startup["profile"] == "gpu-platform-original-gpu-host-startup/v4")
    require(startup["execution"] is None)
    require(
        startup["journal"]
        == dict(
            directory=kept["directory"],
            attempt_id=scope["attempt_id"],
            host_bootstrap=scope["host_bootstrap"],
        )
    )
    require(scope["host_bootstrap"]["profile"] == "gpu-platform-original-gpu-node-bootstrap/v1")
    target = scope["host_bootstrap"]["target"]
    shape(
        target,
        "contract context server ca_sha256 cluster_uid system_namespace system_namespace_uid trial_namespace trial_namespace_uid node node_uid boot_id architecture",
    )
    require(target["contract"] == "gpu-platform-nri-s1-pilot-target/v3")
    require(all(target[k] == binding[k] for k in ("cluster_uid", "node_uid", "boot_id")))
    require(
        target["architecture"] == original["node"]["architecture"]
        and target["node"] == original["node"]["name"]
    )
    require(
        all(startup[k] == scope["host_bootstrap"][k] for k in ("manager", "daemon", "link_pin"))
    )
    require(kept["contract"] == "gpu-platform-first-bootstrap-journal/v1")
    require(
        kept["runtime_attempted"] is kept["allocation_fence_release_accounting_authority"] is False
    )
    require(kept["directory"] == fence["marker"]["original_directory"])
    require(kept["directory_pin"] == fence["marker"]["original_directory_pin"])
    require(kept["header_sha256"] == original["S1_header_sha256"] and kept["event_head"] == ZERO)
    template = originals["prepared_template"]
    require(
        digest(template)
        == originals["prepared_template_sha256"]
        == original["prepared_template_sha256"]
    )
    require(
        "member_selector" not in template["execution"]
        and "pod_name" not in template["execution"]["rpc"]
    )
    root = value["native_root"]
    shape(root, "path pin entries")
    require(
        root["entries"] == [] and {k: root[k] for k in ("path", "pin")} == originals["native_root"]
    )
    pin = root["pin"]
    shape(pin, "device inode owner mode")
    require(all(type(n) is int and n >= 0 for n in pin.values()))
    require(pin["inode"] > 0 and pin["owner"] == 0 and pin["mode"] == 0o40700)
    require(template["execution"]["native"]["root"] == root["path"])
    require(template["execution"]["native"]["root_pin"] == pin)
    require(originals["original_child_images_prepared_before_reserve"] is True)
    return ready, target, root


def validate(value, binding, fence):
    shape(value, "profile ready_base64 terminal_base64 S1_base64 native_root")
    require(value["profile"] == PROFILE)
    original = binding["original"]
    terminal_raw = unpack(value["terminal_base64"], 16384)
    require(hashlib.sha256(terminal_raw).hexdigest() == original["terminal_artifact_sha256"])
    _, target, root = original_store(value, binding, fence)
    terminal = document(terminal_raw)
    row = terminal[original["node"]["name"]]
    shape(row, "GPU_return_or_settlement record terminal_exit_code")
    require(
        row["GPU_return_or_settlement"] is False
        and type(row["terminal_exit_code"]) is int
        and row["terminal_exit_code"] == original["terminal_exit_code"] == 0
    )
    require(row["record"] == original["terminal"])
    # These original positive exit bytes corroborate the complete pre-effect
    # store, not a client boolean claiming that a running GPU was returned.
    return dict(
        profile=PROFILE,
        bootstrap_target=target,
        original_S1_sha256=original["S1_metadata_sha256"],
        original_terminal_sha256=original["terminal_artifact_sha256"],
        current_fence_sha256=digest(fence),
        native_root_sha256=digest(root),
    )


def validate_loss(value, binding, fence):
    """No original terminal claim: a distinct bounded non-acquisition proof.

    Host installation journals FIRST intent under the same writer lock before
    any host effect. Complete original zero-head bytes plus positive current
    immutable/write-denied exclusion close that path. An existing host intent,
    dirty original root or any runtime/slot exposure must use full maintenance,
    not this profile. Holder identity only correlates the original scope.
    """
    from gpu_platform_contracts.incident_custody import LostOriginalTerminal
    from gpu_platform_contracts.incident_pre_native import LOSS_PROFILE as PROBE_PROFILE

    shape(value, "profile ready_base64 S1_base64 native_root original_terminal_status")
    require(value["profile"] == LOSS_PROFILE and binding["profile"] == PROBE_PROFILE)
    original = LostOriginalTerminal.model_validate(binding["original"]).model_dump(mode="json")
    require(original == binding["original"])
    require(value["original_terminal_status"] == original["terminal_status"])
    ready, target, root = original_store(value, binding, fence)
    holder = original["original_holder"]
    require(holder["namespace"] == target["system_namespace"])
    require(holder["namespace_uid"] == target["system_namespace_uid"])
    actor = ready["originals"]["actor"]
    require(actor["boot_id"] == binding["boot_id"] and actor["cgroup"] == holder["cgroup"])
    uid, cid = holder["pod_uid"].replace("-", "_"), holder["container_id"].split("://")[1]
    parts = holder["cgroup"].split("/")
    require(parts[-1] == "cri-containerd-" + cid + ".scope")
    require(parts[-2].startswith("kubepods") and parts[-2].endswith("pod" + uid + ".slice"))
    return dict(
        profile=LOSS_PROFILE,
        bootstrap_target=target,
        original_S1_sha256=original["S1_metadata_sha256"],
        original_terminal_status="OriginalTerminalLost",
        original_terminal_verified=False,
        current_fence_sha256=digest(fence),
        native_root_sha256=digest(root),
    )


def qualification(value, binding, fence):
    from gpu_platform_contracts.incident_pre_native import LOSS_PROFILE as PROBE_PROFILE

    return (
        validate_loss(value, binding, fence)
        if binding["profile"] == PROBE_PROFILE
        else validate(value, binding, fence)
    )
