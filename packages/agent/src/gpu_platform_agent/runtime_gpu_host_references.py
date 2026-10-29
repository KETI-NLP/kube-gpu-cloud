"""Complete pre-effect references in the EXISTING S1 installation history.

This inventory is custody, not permission or physical-return evidence. It never
discovers members, generates keys, adopts a creator, retries effects or accounts.
The signed bootstrap/key and native pins must still validate independently.
"""

import copy
import json
from contextlib import closing

from gpu_platform_evidence import digest
from gpu_platform_evidence.node_observation import sha, shape

from gpu_platform_agent.runtime_gpu_host_plan import check, validate
from gpu_platform_agent.scoped_runc import DirectoryPin, path_parts

PROFILE = "gpu-platform-original-gpu-host-references/v1"
KINDS = frozenset({"HostGPUReference", "HostGPUReferencesClosed"})


def reference(value, header):
    shape(value, "profile directory directory_pin bootstrap_sha256 binding public_key plan_sha256")
    check(value["profile"] == PROFILE)
    path_parts(value["directory"])
    pin = value["directory_pin"]
    shape(pin, "device inode owner mode")
    check(all(type(v) is int for v in pin.values()))
    check(pin["device"] >= 0 and pin["inode"] > 0 and pin["owner"] >= 0)
    check(pin["mode"] & 0o170000 == 0o040000 and not pin["mode"] & 0o077)
    DirectoryPin(**pin)
    for name in ("bootstrap_sha256", "public_key", "plan_sha256"):
        sha(value[name])
    from gpu_platform_evidence.runtime_dispatch import scope

    scope(value["binding"])
    check(all(value["binding"][k] == header[k] for k in ("cluster_uid", "node_uid", "boot_id")))
    return value


def event(value, host, header):
    shape(value, "phase plan reference inventory_sha256")
    validate(value["plan"], header)
    check(all(s["plan"] == value["plan"] for s in host.values()))
    check(host.get("daemon", {}).get("response") is not None)
    graph = host.get("gpu_references")
    if value["phase"] == "HostGPUReference":
        check("creator_stop" not in host and not host["daemon"]["stop_requested"])
        check(value["inventory_sha256"] is None)
        ref = reference(value["reference"], header)
        if graph is None:
            graph = host["gpu_references"] = dict(
                plan=value["plan"], response=dict(root=ref, members=[], closed=False)
            )
        inventory = graph["response"]
        check(not inventory["closed"] and len(inventory["members"]) < 10000)
        # A target or directory may never be rebound to another bootstrap/key.
        check(
            all(
                old["binding"]["target_sha256"] != ref["binding"]["target_sha256"]
                and old["directory"] != ref["directory"]
                and old["directory_pin"] != ref["directory_pin"]
                for old in inventory["members"]
            )
        )
        inventory["members"].append(ref)
    else:
        check(value["phase"] == "HostGPUReferencesClosed" and graph is not None)
        inventory = graph["response"]
        check(value["reference"] is None and not inventory["closed"])
        check(value["inventory_sha256"] == digest(inventory))
        inventory["closed"] = True


def capture(node, bootstrap_sha256):
    """Original caller-supplied receipt, never a recaptured filesystem hash."""
    from gpu_platform_evidence.node_observation import public_key

    from gpu_platform_agent.runtime_bootstrap import load, lock_bound
    from gpu_platform_agent.runtime_gpu_node import GPUNode
    from gpu_platform_agent.scoped_runc import opened, sealed_binary

    check(type(node) is GPUNode)
    h = node.handler
    with h.authority.lease(h.native.target, "state"):
        h._binding()
        j = h.authority.journal
        directory = str(j.directory)
        body, _, native, plan = load(directory, bootstrap_sha256)
        check(plan is not None and plan.gpu_managed)
        check(body["target"] == h.native.target.record())
        check(native.custody_sha256 == h.native.custody_sha256)
        check(body["plan_sha256"] == h.plan_sha256)
        check(body["public_key"] == public_key(j.key))
        # load reconstructs retained native pins, deliberately without native
        # IO (Owned recovery need not have a live original OCI bundle). Before
        # first host effects, however, the native root/binary must be original.
        with opened(native.root, directory=True) as fd:
            native.root_pin.matches(fd)
        with sealed_binary(native.binary, native.binary_sha256):
            pass
        with opened(directory, directory=True) as fd:
            DirectoryPin(**body["directory_pin"]).matches(fd)
            lock_bound(fd, j)
        h._binding()
        return dict(
            profile=PROFILE,
            directory=directory,
            directory_pin=copy.deepcopy(body["directory_pin"]),
            bootstrap_sha256=bootstrap_sha256,
            binding=copy.deepcopy(j.binding),
            public_key=body["public_key"],
            plan_sha256=body["plan_sha256"],
        )


def verify_inventory(journal, plan):
    """Fixed retained list; missing/replaced raw data fails, no directory scan.

    Caller must obtain current Owned rights separately before ANY cleanup.
    Closure only fences this installation's admission, not GPU physical state.
    """
    from gpu_platform_agent.runtime_bootstrap import load
    from gpu_platform_agent.runtime_dispatch_journal import binding

    before = journal.host_read()
    graph = before["operations"].get("gpu_references")
    check(graph is not None and graph["plan"] == plan.record())
    inventory = graph["response"]
    for ref in inventory["members"]:
        reference(ref, journal.header)
        body, _, native, retained_plan = load(ref["directory"], ref["bootstrap_sha256"])
        check(body["directory_pin"] == ref["directory_pin"])
        check(body["public_key"] == ref["public_key"])
        check(binding(native.target, native.custody_sha256) == ref["binding"])
        check(retained_plan is not None and retained_plan.gpu_managed)
        check(retained_plan.sha256 == ref["plan_sha256"])
    check(journal.host_read() == before)  # No cached positive across slow IO.
    return copy.deepcopy(inventory)


def close_original_inventory(journal, plan, snapshot, expected_snapshot_sha256, *, current):
    """Existing S1 admission cutoff only; caller approves the current Root actor.

    No native effect/permission, source, owner, physical fence or accounting.
    A lost response accepts ONLY the exact last cutoff successor of the approved
    snapshot, never a refreshed hash or an arbitrary historical ancestor.
    current is a deny-only custody guard; its return value grants no authority.
    """
    from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal

    current()
    check(journal.host_read() == snapshot)
    inventory = verify_inventory(journal, plan)
    check(inventory["members"])
    opened_inventory = inventory | {"closed": False}
    body = dict(
        phase="HostGPUReferencesClosed",
        plan=plan.record(),
        reference=None,
        inventory_sha256=digest(opened_inventory),
    )
    previous = copy.deepcopy(snapshot)
    if inventory["closed"]:
        # _validate_full in host_read has already checked the entire immutable
        # history. Still bind this replay to its LAST exact body/hash and head.
        row = journal.c.execute(
            "SELECT body,previous_hash,event_hash FROM events ORDER BY seq DESC LIMIT 1"
        ).fetchone()
        check(row is not None and json.loads(row[0]) == body and row[2] == snapshot["event_head"])
        previous["operations"]["gpu_references"]["response"]["closed"] = False
        previous["event_head"] = row[1]
    check(digest(previous) == expected_snapshot_sha256)
    expected = copy.deepcopy(previous)
    expected["operations"]["gpu_references"]["response"]["closed"] = True
    expected["event_head"] = digest(dict(previous_hash=previous["event_head"], body=body))
    if inventory["closed"]:
        check(expected == snapshot and journal.host_read() == snapshot)
        current()
        return snapshot, "AlreadyRecorded"
    # Open only the SAME existing file. Never create/init a replacement S1.
    with closing(S1InstallJournal(**journal.read_view_args, existing_only=True)) as writer:
        check(writer.read_view_pin == journal.read_view_pin and writer.host_read() == snapshot)
        check(verify_inventory(writer, plan) == inventory)
        current()  # After slow signature/file IO, BEFORE the metadata CAS.
        result = writer.host_gpu_reference(
            plan.record(),
            expected_inventory_sha256=digest(inventory),
            expected_head=snapshot["event_head"],
        )
        check(result == "AdmissionClosed")
        check(writer.host_read() == expected and journal.host_read() == expected)
        current()
    return expected, result
