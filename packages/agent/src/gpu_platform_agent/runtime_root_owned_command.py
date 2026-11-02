"""Official post-parent root cleanup through the EXISTING original controller.

No reconstruction of missing ownership, new root, discovery, launch, accounting
or physical-return claim. Known replay is metadata with fresh central Owned
checks; Unknown never obtains a writer or another native attempt.
"""

import json
from contextlib import closing

from gpu_platform_evidence import canonical, digest

from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
from gpu_platform_agent.runtime_gpu_current import check
from gpu_platform_agent.runtime_gpu_host_references import verify_inventory
from gpu_platform_agent.runtime_gpu_root_detach import recorded_root_detach
from gpu_platform_agent.runtime_gpu_root_recovery import restore_root_detach


def prerequisites(snapshot):
    """Metadata gate BEFORE credentials/writable S1/BPF; no missing-path fallback."""
    parent = snapshot["operations"].get("parent_stop")
    check(parent is not None and parent["response"] is not None)
    check(parent["response"]["result"] == "done")
    old = snapshot["operations"].get("root_detach")
    check(old is None or old["response"] is not None)
    return old


def approval(journal, snapshot, expected_snapshot_sha256):
    """Approved snapshot or its EXACT completed root Intent/Result suffix only.

    Output loss after durable Result can replay the SAME input. This is not
    arbitrary ancestor adoption or refreshed CAS approval; Unknown still denies.
    """
    check(type(journal) is S1InstallJournal and journal.read_only)
    old = prerequisites(snapshot)
    if digest(snapshot) != expected_snapshot_sha256:
        check(old is not None)
        rows = journal.c.execute(
            "SELECT body,previous_hash,event_hash FROM events ORDER BY seq DESC LIMIT 2"
        ).fetchall()
        check(len(rows) == 2 and rows[0][2] == snapshot["event_head"])
        last, first = (json.loads(row[0]) for row in rows)
        check(first["phase"] == "HostRootDetachIntent" and last["phase"] == "HostRootDetachResult")
        check(rows[0][1] == rows[1][2])
        check(all(first[k] == last[k] == old[k] for k in ("plan", "operator", "prerequisites")))
        check(first["response"] is None and last["response"] == old["response"])
        before = json.loads(canonical(snapshot))
        before["operations"].pop("root_detach")
        before["event_head"] = rows[1][1]
        check(digest(before) == expected_snapshot_sha256)
    check(journal.host_read() == snapshot)
    return old


def execute(journal, plan, inventory, snapshot, *, actor, remote, custody, link_pin_port):
    """Original signed closed graph only; reuse its root detach Intent/Result.

    Public input selects neither a new pin path nor a recovery provider. The
    trusted caller derived both inventory and link port from original history.
    """
    from gpu_platform_agent.runtime_host_owned_command import _Custody
    from gpu_platform_agent.runtime_permission_reader import RuntimePermissionRemote

    check(type(custody) is _Custody and custody.actor == actor)
    check(type(remote) is RuntimePermissionRemote)
    check(type(journal) is S1InstallJournal and journal.read_only)
    old = prerequisites(snapshot)
    check(inventory is not None and inventory["closed"] and inventory["members"])

    def current():
        custody.current()
        check(journal.host_read() == snapshot)
        check(verify_inventory(journal, plan) == inventory)
        check(journal.host_read() == snapshot)
        custody.current()

    # Current ownership of ALL original members is required even for metadata
    # replay. It supplies NO native authority; the original factory repeats the
    # full locked actor/PID1/member/kernel checks before an unstarted effect.
    current()
    for ref in inventory["members"]:
        body = bootstrap.load(ref["directory"], ref["bootstrap_sha256"])[0]
        permission = body["gpu_permissions"]
        check(permission["origin"] == remote.transport.server)
        check(permission["transport_kind"] == remote.transport.kind)
        result = remote.inspect(permission["reference"], "state", "Owned")
        check(result["permission_current"] is True and result["ownership_current"] is True)
        current()
    if old is not None:
        result = recorded_root_detach(journal, plan)
        current()
        return result | {"historical_metadata_only": True, "snapshot_sha256": digest(snapshot)}

    check(link_pin_port is not None)
    # mode=rw/existing_only never creates, initializes or migrates a replacement
    # journal. Pin+snapshot checks catch the read-only -> writer open race.
    with closing(S1InstallJournal(**journal.read_view_args, existing_only=True)) as writer:
        check(writer.read_view_pin == journal.read_view_pin and writer.host_read() == snapshot)
        current()
        with restore_root_detach(
            writer,
            plan,
            actor=actor,
            permission_remotes={
                r["binding"]["target_sha256"]: remote for r in inventory["members"]
            },
            clock=custody.clock,
            link_pin_port=link_pin_port,
        ) as control:
            current()
            result = control.detach()
            custody.current()
            after = writer.host_read()
            check(journal.host_read() == after)
            check(
                {k: v for k, v in after["operations"].items() if k != "root_detach"}
                == snapshot["operations"]
            )
            check(after["operations"]["root_detach"]["response"] is not None)
            check(verify_inventory(writer, plan) == inventory)
            custody.current()
            return result | {"historical_metadata_only": False, "snapshot_sha256": digest(after)}
