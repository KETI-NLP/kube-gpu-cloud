"""Complete original bytes and durable writer exclusion for same-boot recovery.

The legacy paths require a zero-event original. The host-only reference admits
the closed bootstrap-and-teardown history and the original session exit.
Every path still requires the exact root inode and the current kernel witness.
"""

import base64
import hashlib
import json
import re
import sqlite3
from contextlib import closing

from gpu_platform_contracts.incident_custody import (
    HOST_ONLY_STATUS,
    INTERRUPTED_STATUS,
    STREAM_EXIT_STATUS,
    ClosedInstallerStream,
    HostOnlySystemdTerminal,
    InterruptedInstaller,
    LostOriginalTerminal,
    OriginalSystemdHolder,
    UnconfirmedSystemdTerminal,
)

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import incident_host_only_closure as host_only
from gpu_platform_evidence.node_observation import ZERO, require, sha, shape

PROFILE = "incident-pre-native-non-acquisition-input/v1"
LOSS_PROFILE = "incident-original-terminal-loss-non-acquisition-input/v1"
LOSS_KIND = "OriginalTerminalLossNonAcquisitionQualified"
SYSTEMD_EXIT_PROFILE = "incident-original-systemd-exit/v1"
INTERRUPTION_PROFILE = "incident-original-interrupted-installer-exit/v1"


def unconfirmed_original(value):
    if value.get("terminal_status") == INTERRUPTED_STATUS:
        return InterruptedInstaller.model_validate(value)
    if value.get("terminal_status") == STREAM_EXIT_STATUS:
        return ClosedInstallerStream.model_validate(value)
    if value.get("terminal_status") == HOST_ONLY_STATUS:
        return HostOnlySystemdTerminal.model_validate(value)
    if value.get("terminal_status") == "OriginalSystemdTerminalUnconfirmed":
        return UnconfirmedSystemdTerminal.model_validate(value)
    return LostOriginalTerminal.model_validate(value)


def original_systemd_holder(original, ready):
    holder = OriginalSystemdHolder.model_validate(original["original_holder"])
    actor = ready["originals"]["actor"]
    require(actor["boot_id"] == original["boot_id"] and actor["cgroup"] == holder.cgroup)
    require(
        (actor["pid"], actor["parent_pid"], actor["start_ticks"])
        == (holder.worker_pid, holder.wrapper_pid, holder.worker_start_ticks)
    )
    return holder


def systemd_exit_document(holder, boot_id):
    return dict(
        profile=SYSTEMD_EXIT_PROFILE,
        boot_id=boot_id,
        holder=holder.model_dump(mode="json"),
        original_processes_exited=True,
        original_unit_inactive=True,
        original_cgroup_empty=True,
    )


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


def read_store(raw, *, host_history=False):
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
            if host_history:
                events = []
                for seq, body, before, after in db.execute(
                    "SELECT seq,body,previous_hash,event_hash FROM events ORDER BY seq LIMIT 12"
                ):
                    event = document(body)
                    require(canonical(event).decode() == body)
                    events.append((seq, event, before, after))
            else:
                require(db.execute("SELECT seq FROM events LIMIT 1").fetchall() == [])
                events = []
            rows = db.execute("SELECT id,body FROM scope LIMIT 2").fetchall()
            require(len(rows) == 1 and rows[0][0] == 1)
            value = document(rows[0][1])
            require(canonical(value).decode() == rows[0][1])
            return value, events
    except sqlite3.Error:
        raise ValueError("IncidentOriginalS1Invalid") from None


def header(raw):
    return read_store(raw)[0]


def original_store(value, binding, fence):
    """Complete original S1, with a separate closed host-only teardown profile."""
    original = binding["original"]
    status = original.get("terminal_status")
    closed_host = status == HOST_ONLY_STATUS
    interrupted_host = status == INTERRUPTED_STATUS and original["S1_head"] != ZERO
    ready_raw = unpack(value["ready_base64"], 65536)
    raw = unpack(value["S1_base64"], 65536)
    require(hashlib.sha256(ready_raw).hexdigest() == original["bootstrap_ready_sha256"])
    require(hashlib.sha256(raw).hexdigest() == original["S1_metadata_sha256"])
    require(len(raw) == original["S1_metadata_bytes"])
    ready = document(ready_raw)
    scope, events = read_store(raw, host_history=closed_host or interrupted_host)
    shape(scope, "attempt_id manifest_digest cluster_uid node_uid boot_id host_bootstrap")
    require(digest(scope) == original["S1_header_sha256"])
    require(scope["attempt_id"] == original["native_attempt_id"])
    require(all(scope[k] == binding[k] for k in ("cluster_uid", "node_uid", "boot_id")))
    shape(scope["host_bootstrap"], "profile target expected_subject manager daemon link_pin")
    shape(scope["host_bootstrap"]["manager"], "manager_sha256 library library_sha256")
    require(digest(scope["host_bootstrap"]) == scope["manifest_digest"])
    require(original["S1_head"] == fence["marker"]["S1_head"])
    if closed_host:
        parent_job = host_only.replay(events, scope, original["S1_head"])
    elif interrupted_host:
        parent_job = host_only.unanswered_daemon(events, scope, original["S1_head"])
    else:
        require(original["S1_head"] == ZERO)
        parent_job = None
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
    return ready, target, root, parent_job


def validate(value, binding, fence):
    shape(value, "profile ready_base64 terminal_base64 S1_base64 native_root")
    require(value["profile"] == PROFILE)
    original = binding["original"]
    terminal_raw = unpack(value["terminal_base64"], 16384)
    require(hashlib.sha256(terminal_raw).hexdigest() == original["terminal_artifact_sha256"])
    _, target, root, _ = original_store(value, binding, fence)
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


def stream_terminal(value, ready, ready_sha):
    """Bind the original stream files and PID1 exit to the bootstrap incarnation."""
    shape(value, "launch_base64 stream_base64 terminal_base64 reply_sha256 reply_sizes systemd")
    launch_raw, stream_raw, terminal_raw = (
        unpack(value[key], 4096) for key in ("launch_base64", "stream_base64", "terminal_base64")
    )
    launch, stream, terminal = (document(raw) for raw in (launch_raw, stream_raw, terminal_raw))
    for raw, body in ((launch_raw, launch), (stream_raw, stream), (terminal_raw, terminal)):
        require(raw == canonical(body) + b"\n")
    actor = ready["originals"]["actor"]
    boot = actor["boot_id"]
    wrapper = actor["parent_pid"]
    profile = "gpu-platform-retained-installer-stream/v1"
    require(type(wrapper) is int and wrapper > 1 and wrapper != actor["pid"])
    require(
        launch_raw
        == canonical(
            dict(
                boot_id=boot,
                wrapper_pid=wrapper,
                automatic_retry=False,
                credentials_recorded=False,
                physical_authority=False,
            )
        )
        + b"\n"
    )
    shape(
        stream,
        "profile original_wrapper_pid original_child_pid directory_pin automatic_retry physical_return_or_settlement_authority",
    )
    require(stream["profile"] == profile)
    require(
        stream["original_wrapper_pid"] == wrapper and stream["original_child_pid"] == actor["pid"]
    )
    require(stream["automatic_retry"] is stream["physical_return_or_settlement_authority"] is False)
    pin = stream["directory_pin"]
    require(type(pin) is list and len(pin) == 4 and all(type(n) is int and n >= 0 for n in pin))
    require(pin[1] > 0 and pin[2:] == [0, 0o40700])
    shape(
        terminal,
        "profile stream_intent_sha256 reply_inventory_sha256 original_child_exit_code replies response_bytes delivery_lost input_closed input_uncertain physical_return_or_settlement_authority",
    )
    require(
        terminal["profile"] == profile
        and terminal["stream_intent_sha256"] == hashlib.sha256(stream_raw).hexdigest()
    )
    require(
        type(terminal["original_child_exit_code"]) is int
        and terminal["original_child_exit_code"] == 1
    )
    require(terminal["input_closed"] is True)
    require(
        terminal["delivery_lost"]
        is terminal["input_uncertain"]
        is terminal["physical_return_or_settlement_authority"]
        is False
    )
    hashes, sizes = value["reply_sha256"], value["reply_sizes"]
    require(type(hashes) is type(sizes) is list and 0 < len(hashes) == len(sizes) <= 128)
    for item in hashes:
        sha(item)
    for size in sizes:
        require(type(size) is int and 0 < size <= 1048576)
    require(terminal["replies"] == len(hashes) and terminal["response_bytes"] == sum(sizes))
    require(
        terminal["reply_inventory_sha256"] == hashlib.sha256(canonical(hashes) + b"\n").hexdigest()
    )
    sha(ready_sha)
    require(hashes.count(ready_sha) == 1)
    unit = value["systemd"]
    shape(
        unit,
        "Id InvocationID ActiveState ControlGroup MainPID ExecMainPID ExecMainCode ExecMainStatus ExecMainStartTimestampMonotonic ExecMainExitTimestampMonotonic Result",
    )
    name = unit["Id"]
    require(re.fullmatch(r"gpu-platform-runtime@[0-9]+-[0-9]+-[0-9]+\.service", name) is not None)
    group = r"/system.slice/system-gpu\x2dplatform\x2druntime.slice/" + name
    require(actor["cgroup"] == group and unit["ControlGroup"] in {"", group})
    require(
        re.fullmatch(r"[0-9a-f]{32}", unit["InvocationID"]) is not None
        and unit["InvocationID"] != "0" * 32
    )
    require(
        unit["MainPID"] == "0" and unit["ActiveState"] == "failed" and unit["Result"] == "exit-code"
    )
    require(
        unit["ExecMainPID"] == str(wrapper)
        and unit["ExecMainCode"] == unit["ExecMainStatus"] == "1"
    )
    for key in ("ExecMainStartTimestampMonotonic", "ExecMainExitTimestampMonotonic"):
        require(re.fullmatch(r"[1-9][0-9]{0,19}", unit[key]) is not None)
    require(
        int(unit["ExecMainStartTimestampMonotonic"]) < int(unit["ExecMainExitTimestampMonotonic"])
    )
    return digest(value)


def interrupted_exit(proof, binding, ready, groups):
    """Link independently observed exit to the preserved request and S1 cut."""
    shape(proof, "profile dispatch systemd_exit")
    require(proof["profile"] == INTERRUPTION_PROFILE)
    dispatch = proof["dispatch"]
    shape(
        dispatch,
        "incident_id cluster_uid node_uid boot_id native_attempt_id S1_head "
        "S1_metadata_sha256 bootstrap_ready_sha256 holder host_cut handle_inventory_sha256",
    )
    original = binding["original"]
    for key in ("incident_id", "cluster_uid", "node_uid", "boot_id"):
        require(dispatch[key] == binding[key])
    for key in (
        "native_attempt_id",
        "S1_head",
        "S1_metadata_sha256",
        "bootstrap_ready_sha256",
        "original_holder",
    ):
        require(dispatch["holder" if key == "original_holder" else key] == original[key])
    sha(dispatch["handle_inventory_sha256"])
    holder = original_systemd_holder(original, ready)
    require(proof["systemd_exit"] == systemd_exit_document(holder, binding["boot_id"]))
    expected = (
        None
        if groups is None
        else dict(
            parent_sha256=digest(groups[0]),
            creator_sha256=digest(groups[1]),
            parent_empty=True,
            creator_absent=True,
            daemon_log_absent=True,
            daemon_socket_absent=True,
        )
    )
    require(canonical(dispatch["host_cut"]) == canonical(expected))
    return digest(proof)


def validate_loss(value, binding, fence):
    """Validate the exact loss reference and any separately proven host exit."""
    from gpu_platform_contracts.incident_pre_native import LOSS_PROFILE as PROBE_PROFILE

    reference = unconfirmed_original(binding["original"])
    closed_host = isinstance(reference, HostOnlySystemdTerminal)
    closed_stream = isinstance(reference, ClosedInstallerStream)
    interrupted = isinstance(reference, InterruptedInstaller)
    systemd = isinstance(reference, (UnconfirmedSystemdTerminal, HostOnlySystemdTerminal))
    shape(
        value,
        "profile ready_base64 S1_base64 native_root original_terminal_status"
        + (" systemd_exit" if systemd else "")
        + (" host_teardown" if closed_host else "")
        + (" stream_exit" if closed_stream else "")
        + (" interrupted_exit" if interrupted else ""),
    )
    require(value["profile"] == LOSS_PROFILE and binding["profile"] == PROBE_PROFILE)
    original = reference.model_dump(mode="json")
    require(original == binding["original"])
    require(value["original_terminal_status"] == original["terminal_status"])
    ready, target, root, parent_job = original_store(value, binding, fence)
    details = {}
    if interrupted:
        details["original_interrupted_exit_sha256"] = interrupted_exit(
            value["interrupted_exit"], binding, ready, parent_job
        )
        require(details["original_interrupted_exit_sha256"] == original["interruption_sha256"])
    elif systemd:
        holder = original_systemd_holder(original, ready)
        require(
            canonical(value["systemd_exit"])
            == canonical(systemd_exit_document(holder, binding["boot_id"]))
        )
        details["original_systemd_exit_sha256"] = digest(value["systemd_exit"])
        if closed_host:
            details["original_host_teardown_sha256"] = host_only.terminal(
                value["host_teardown"], binding, ready, parent_job
            )
    elif closed_stream:
        details["original_stream_exit_sha256"] = stream_terminal(
            value["stream_exit"], ready, original["bootstrap_ready_sha256"]
        )
        require(details["original_stream_exit_sha256"] == original["stream_exit_sha256"])
    else:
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
        original_terminal_status=original["terminal_status"],
        original_terminal_verified=False,
        current_fence_sha256=digest(fence),
        native_root_sha256=digest(root),
        **details,
    )


def qualification(value, binding, fence):
    from gpu_platform_contracts.incident_pre_native import LOSS_PROFILE as PROBE_PROFILE

    return (
        validate_loss(value, binding, fence)
        if binding["profile"] == PROBE_PROFILE
        else validate(value, binding, fence)
    )
