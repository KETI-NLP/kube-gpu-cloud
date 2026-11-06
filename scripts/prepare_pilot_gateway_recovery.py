"""Read-only live recovery preparation; never pauses, replaces or creates resources.

The original gateway and product CREATE journals remain read-only. A plan is
not runtime/DB quiescence, scope admission, a TLS handshake or GPU authority.
"""

from __future__ import annotations

import argparse
import copy
import fcntl
import hashlib
import json
import os
import sqlite3
import stat
import sys
from contextlib import ExitStack, contextmanager
from pathlib import Path
from uuid import UUID

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gpu_platform_evidence import canonical, digest  # noqa: E402

from scripts import install_release_pilot_bundle as install  # noqa: E402
from scripts import pilot_gateway_recovery as recovery  # noqa: E402
from scripts import release_pilot_serving_gateway as gateway  # noqa: E402
from scripts.exact_artifact_files import read_private  # noqa: E402
from scripts.private_lifecycle_history import open_history  # noqa: E402
from scripts.probe_nri_s1_pilot_target import _private_regular, _target  # noqa: E402
from scripts.run_release_pilot_credential_operator import _directory, _lock  # noqa: E402
from scripts.verify_nri_s1_node_import import _contains_expected  # noqa: E402
from scripts.verify_pilot_database_restart import matches_template  # noqa: E402

CONTRACT = "gpu-platform-pilot-gateway-recovery-preparation/v1"


def check(condition, code):
    recovery.check(condition, code)


def private_json(path, expected):
    raw = read_private(path, maximum=recovery.MAX_PRIVATE)
    check(hashlib.sha256(raw).hexdigest() == expected, "InputChanged")
    return install.unique_json(raw)


class History:
    """Pinned original journal; no initialization, CREATE or event recording."""

    def __init__(self, directory, expected_sha256):
        self.directory = Path(directory)
        self.path = self.directory / "install-history.sqlite"
        self.expected_sha256 = expected_sha256
        self.stamp: tuple[int, ...] | None = None
        self.current()
        # Read the header only after the exact original bytes have been pinned.
        with sqlite3.connect(self.path.as_uri() + "?mode=ro", uri=True) as connection:
            headers = connection.execute("SELECT body FROM scope").fetchall()
        check(len(headers) == 1, "HistoryInvalid")
        self.header = install.unique_json(headers[0][0])
        connection = open_history(
            self.directory,
            self.path.name,
            self.header,
            read_only=True,
            prefix="GatewayRecovery",
            verify_schema=True,
        )
        try:
            self.events: list[dict] = []
            self.head = "0" * 64
            for seq, raw, previous, hashed in connection.execute(
                "SELECT seq,body,previous_hash,event_hash FROM events ORDER BY seq"
            ):
                event = install.unique_json(raw)
                check(
                    seq == len(self.events) + 1
                    and previous == self.head
                    and hashed == digest({"previous_hash": previous, "body": event})
                    and event.get("type")
                    in {
                        "Session",
                        "CreateIntent",
                        "Created",
                        "ReplaceIntent",
                        "PhaseComplete",
                        "JobTerminal",
                    },
                    "HistoryInvalid",
                )
                self.events.append(event)
                self.head = hashed
        finally:
            connection.close()
        check(
            bool(self.events)
            and self.events[0]["type"] == "Session"
            and sum(e["type"] == "Session" for e in self.events) == 1,
            "HistoryInvalid",
        )
        self.session = self.events[0]["id"]
        check(str(UUID(self.session)) == self.session, "HistoryInvalid")
        self.current()

    def current(self):
        raw = read_private(self.path, maximum=recovery.MAX_PRIVATE)
        info = self.path.lstat()
        stamp = (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)
        check(hashlib.sha256(raw).hexdigest() == self.expected_sha256, "HistoryChanged")
        if self.stamp is not None:
            check(self.stamp == stamp, "HistoryReplaced")
        self.stamp = stamp

    def rows(self, kind, key):
        rows = [e for e in self.events if e["type"] == kind and e.get("key") == key]
        check(len(rows) <= 1, "HistoryInvalid")
        return rows


@contextmanager
def original_history(directory, sha256):
    """Refuse an active writer or a replaced directory/lock, without editing it."""
    directory = Path(directory)
    with recovery.journal_guard(directory) as directory_current:
        fd = os.open(directory / "install.lock", os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
        try:
            info = os.fstat(fd)
            check(
                stat.S_ISREG(info.st_mode)
                and info.st_uid == os.geteuid()
                and info.st_nlink == 1
                and stat.S_IMODE(info.st_mode) == 0o600,
                "HistoryLockInvalid",
            )
            fcntl.flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
            history = History(directory, sha256)

            def current():
                directory_current()
                live = (directory / "install.lock").lstat()
                check(
                    (live.st_dev, live.st_ino, live.st_mode, live.st_nlink)
                    == (info.st_dev, info.st_ino, info.st_mode, 1),
                    "HistoryLockChanged",
                )
                history.current()

            current()
            yield history, current
            current()
        finally:
            os.close(fd)


class ReadOnlyRemote(gateway.Remote):
    def call(self, args, body=None):
        check(
            body is None
            and (args[:1] == ["get"] or args == ["config", "view", "--raw", "-o", "json"]),
            "PreparationWriteDenied",
        )
        return super().call(args)


def controller_ref(obj, kind):
    refs = [r for r in obj["metadata"].get("ownerReferences", []) if r.get("controller") is True]
    check(len(refs) == 1 and refs[0].get("kind") == kind, "PeerOwnerChanged")
    return refs[0]


def match_owner(obj, owner, kind):
    ref = controller_ref(obj, kind)
    check(
        ref["name"] == owner["metadata"]["name"] and ref["uid"] == owner["metadata"]["uid"],
        "PeerOwnerChanged",
    )


def save_plan_file(fd, name, value):
    """Exclusive writes/replay reads anchored to the original private directory."""
    raw = canonical(value)
    check(len(raw) <= recovery.MAX_PRIVATE, "PreparationTooLarge")
    try:
        gateway._preparation_write(fd, name, raw)
    except FileExistsError:
        opened = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=fd)
        try:
            before = os.fstat(opened)
            check(
                stat.S_ISREG(before.st_mode)
                and before.st_uid == os.geteuid()
                and before.st_nlink == 1
                and stat.S_IMODE(before.st_mode) == 0o600
                and before.st_size == len(raw) <= recovery.MAX_PRIVATE,
                "PreparationOutputChanged",
            )
            chunks, total = [], 0
            while chunk := os.read(opened, min(65536, len(raw) + 1 - total)):
                chunks.append(chunk)
                total += len(chunk)
                check(total <= len(raw), "PreparationOutputChanged")
            after = os.fstat(opened)
            check(
                b"".join(chunks) == raw
                and gateway._preparation_stamp(before) == gateway._preparation_stamp(after)
                and gateway._preparation_stamp(os.stat(name, dir_fd=fd, follow_symlinks=False))
                == gateway._preparation_stamp(before),
                "PreparationOutputChanged",
            )
        finally:
            os.close(opened)


def peer_objects(remote, parent, product_history, documents):
    """Current Ready peers must descend from the same original product CREATE."""
    plan = parent["plan"]
    namespace = plan["product_namespace"]["name"]
    result = {}
    for peer, kind, phase in (
        ("database", "StatefulSet", "10-database"),
        ("identity", "Deployment", "15-identity"),
    ):
        candidates = [o for o in documents[phase] if o["kind"] == kind]
        check(len(candidates) == 1, "PeerCoverageInvalid")
        owner = gateway.owned(product_history, remote, candidates[0])
        check(not owner["metadata"].get("deletionTimestamp"), "PeerDeleting")
        selector = ",".join(k + "=" + v for k, v in sorted(plan[peer + "_selector"].items()))
        pods = remote.call(["get", "pods", "-n", namespace, "-l", selector, "-o", "json"])["items"]
        check(len(pods) == 1, "PeerCoverageChanged")
        pod = pods[0]
        check(
            pod["metadata"].get("namespace") == namespace
            and not pod["metadata"].get("deletionTimestamp")
            and pod["status"].get("phase") == "Running"
            and pod["status"].get("podIP")
            and any(
                c.get("type") == "Ready" and c.get("status") == "True"
                for c in pod["status"].get("conditions", [])
            )
            and (
                matches_template(pod["spec"], owner["spec"]["template"]["spec"])
                if kind == "StatefulSet"
                else _contains_expected(pod["spec"], owner["spec"]["template"]["spec"])
            )
            and all(
                pod["metadata"].get("labels", {}).get(k) == v
                for k, v in plan[peer + "_selector"].items()
            ),
            "PeerNotReady",
        )
        if kind == "Deployment":
            ref = controller_ref(pod, "ReplicaSet")
            replica = remote.call(["get", "replicaset", ref["name"], "-n", namespace, "-o", "json"])
            check(not replica["metadata"].get("deletionTimestamp"), "PeerDeleting")
            match_owner(pod, replica, "ReplicaSet")
            match_owner(replica, owner, "Deployment")
        else:
            match_owner(pod, owner, "StatefulSet")
            claims = {
                v["persistentVolumeClaim"]["claimName"]
                for v in owner["spec"]["template"]["spec"].get("volumes", [])
                if "persistentVolumeClaim" in v
            }
            check(bool(claims), "PeerStorageMissing")
            for claim in claims:
                found = [
                    o
                    for objects in documents.values()
                    for o in objects
                    if o["kind"] == "PersistentVolumeClaim" and o["metadata"]["name"] == claim
                ]
                check(len(found) == 1, "PeerStorageMissing")
                pvc = gateway.owned(product_history, remote, found[0])
                check(
                    not pvc["metadata"].get("deletionTimestamp")
                    and pvc.get("status", {}).get("phase") == "Bound"
                    and pvc.get("spec", {}).get("volumeName"),
                    "PeerStorageChanged",
                )
        result[peer] = dict(
            name=pod["metadata"]["name"], uid=pod["metadata"]["uid"], address=pod["status"]["podIP"]
        )
    return result


def snapshot(
    remote,
    parent,
    gateway_history,
    product_history,
    documents,
    *,
    scope_handoff=None,
    destination_history=None,
):
    plan = copy.deepcopy(parent["plan"])
    desired_initial = parent["initial"]
    if scope_handoff is not None:
        from scripts import pilot_gateway_scope_handoff as handoff

        check(destination_history is not None, "DestinationHistoryRequired")
        handoff.validate(parent, scope_handoff)
        plan["execution_namespace"] = scope_handoff["execution_namespace"]
        desired_initial = handoff.initial_objects(parent, scope_handoff)
    for pin in (plan["product_namespace"], plan["execution_namespace"]):
        row = remote.get(["Namespace", "", pin["name"]])
        check(
            row
            and row["metadata"].get("uid") == pin["uid"]
            and not row["metadata"].get("deletionTimestamp"),
            "PreservedNamespaceChanged",
        )
    install.Kubernetes.guard(remote, gateway_history.events)
    originals = [
        gateway.owned(
            destination_history
            if scope_handoff is not None
            and obj["metadata"].get("namespace") == plan["execution_namespace"]["name"]
            else gateway_history,
            remote,
            obj,
        )
        for obj in desired_initial
    ]
    check(all(not o["metadata"].get("deletionTimestamp") for o in originals), "AnchorDeleting")
    node = remote.get(["Node", "", plan["node"]["name"]])
    check(
        node["metadata"]["uid"] == plan["node"]["uid"]
        and not node["metadata"].get("deletionTimestamp")
        and any(
            c.get("type") == "Ready" and c.get("status") == "True"
            for c in node["status"].get("conditions", [])
        ),
        "NodeNotReady",
    )
    plan["node"]["boot_id"] = node["status"]["nodeInfo"]["bootID"]
    for peer, row in peer_objects(remote, parent, product_history, documents).items():
        plan["peer_pods"][peer] = {k: row[k] for k in ("name", "uid")}
        plan[peer]["address"] = row["address"]
    remote.plan = plan
    remote.guard(gateway_history.events)
    selected = remote.call(
        [
            "get",
            "pods",
            "-n",
            plan["namespace"],
            "-l",
            gateway.CONTROL_LABEL + "=" + plan["gateway_id"],
            "-o",
            "json",
        ]
    )["items"]
    check(len(selected) == 2, "RetiredCoverageChanged")
    retired = []
    for role in recovery.ROLES:
        component = "gateway-" + ("api" if role == "api" else "worker")
        rows = [
            p
            for p in selected
            if p["metadata"].get("labels", {}).get("app.kubernetes.io/component") == component
        ]
        check(len(rows) == 1, "RetiredCoverageChanged")
        pod = rows[0]
        desired = next(
            o
            for o in originals
            if install.object_key(o) == ["Deployment", plan["namespace"], "gpu-platform-" + role]
        )
        check(
            pod["metadata"].get("namespace") == plan["namespace"]
            and not pod["metadata"].get("deletionTimestamp")
            and _contains_expected(pod["spec"], desired["spec"]["template"]["spec"]),
            "RetiredTemplateChanged",
        )
        ref = controller_ref(pod, "ReplicaSet")
        replica = remote.call(
            ["get", "replicaset", ref["name"], "-n", plan["namespace"], "-o", "json"]
        )
        match_owner(pod, replica, "ReplicaSet")
        match_owner(replica, desired, "Deployment")
        check(not replica["metadata"].get("deletionTimestamp"), "RetiredOwnerDeleting")
        retired.append(pod["metadata"]["uid"])
    return plan, originals, retired


def successor_inputs(stack, args, parent):
    names = ("destinations_directory", "destinations_history_sha256", "database_url_file")
    values = [getattr(args, name, None) for name in names]
    if not any(values):
        return None, None, lambda: None
    check(all(values), "DestinationInputsIncomplete")
    from scripts import pilot_gateway_scope_destinations as destinations

    directory = Path(args.destinations_directory)
    descriptor = install.unique_json(
        read_private(directory / destinations.PLAN, maximum=recovery.MAX_PRIVATE)
    )
    check(destinations.validate(descriptor) == parent, "DestinationParentChanged")
    check(
        Path(descriptor["history"]) == Path(args.history).resolve()
        and descriptor["history_sha256"] == args.history_sha256
        and descriptor["target_sha256"] == args.target_sha256
        and descriptor["subject"] == args.expected_subject,
        "DestinationContextChanged",
    )
    history, history_current = stack.enter_context(
        original_history(directory, args.destinations_history_sha256)
    )
    check(
        history.header
        == dict(
            contract=destinations.CONTRACT,
            plan_sha256=descriptor["sha256"],
            namespace=parent["plan"]["namespace"],
        ),
        "DestinationHistoryChanged",
    )
    _, remote = stack.enter_context(
        destinations.live(descriptor, args.kubeconfig, args.database_url_file)
    )
    proposal = copy.deepcopy(remote.current_handoff)

    def current():
        history_current()
        remote.guard([])
        destinations.compatible(proposal, remote.current_handoff)
        history_current()

    current()
    return proposal, history, current


def prepare(args, *, remote_class=ReadOnlyRemote):
    parent = gateway.load_bundle(args.bundle, args.bundle_sha256)
    target = _target(args.target)
    check(
        digest(target) == args.target_sha256
        and target["cluster_uid"] == parent["plan"]["cluster_uid"],
        "TargetChanged",
    )
    receipt, documents = install.load_retained_bundle(
        args.product_bundle, args.product_bundle_sha256
    )
    check(
        receipt["namespace"] == parent["plan"]["product_namespace"]["name"]
        and receipt["cluster_uid"] == target["cluster_uid"],
        "ProductChanged",
    )
    directory = _directory(args.directory)
    with ExitStack() as stack:
        gh, gcurrent = stack.enter_context(original_history(args.history, args.history_sha256))
        ph, pcurrent = stack.enter_context(
            original_history(args.product_history, args.product_history_sha256)
        )
        check(
            gh.header
            == dict(
                contract=gateway.CONTRACT,
                bundle_sha256=args.bundle_sha256,
                target_sha256=args.target_sha256,
                expected_subject=args.expected_subject,
                namespace=parent["plan"]["namespace"],
            )
            and ph.header.get("bundle_sha256") == args.product_bundle_sha256
            and ph.header.get("contract") == "gpu-platform-create-only-pilot-install/v1"
            and ph.header.get("target_sha256") == args.target_sha256
            and ph.header.get("namespace") == receipt["namespace"]
            and ph.header.get("expected_subject") == args.expected_subject,
            "HistoryScopeChanged",
        )
        stack.enter_context(_lock(directory))
        directory_current = stack.enter_context(recovery.journal_guard(directory))
        output_fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
        stack.callback(os.close, output_fd)

        def output_current():
            directory_current()
            opened, path = os.fstat(output_fd), directory.lstat()
            check(
                (opened.st_dev, opened.st_ino, opened.st_uid, opened.st_mode)
                == (path.st_dev, path.st_ino, path.st_uid, path.st_mode),
                "PreparationOutputDirectoryChanged",
            )

        output_current()
        proposal, destination_history, destination_current = successor_inputs(stack, args, parent)
        execution = (
            proposal["execution_namespace"]
            if proposal is not None
            else parent["plan"]["execution_namespace"]
        )
        remote_plan = copy.deepcopy(parent["plan"])
        remote_plan["execution_namespace"] = execution
        fd = _private_regular(args.kubeconfig)
        stack.callback(os.close, fd)
        remote = remote_class(
            fd,
            target,
            args.expected_subject,
            parent["plan"]["namespace"],
            {
                p["name"]: p["uid"]
                for p in (
                    parent["plan"]["product_namespace"],
                    execution,
                )
            },
            plan=remote_plan,
            allowed=[],
        )
        first = snapshot(
            remote,
            parent,
            gh,
            ph,
            documents,
            scope_handoff=proposal,
            destination_history=destination_history,
        )
        destination_current()
        gcurrent()
        pcurrent()
        second = snapshot(
            remote,
            parent,
            gh,
            ph,
            documents,
            scope_handoff=proposal,
            destination_history=destination_history,
        )
        destination_current()
        check(first == second, "PreparationRace")
        current_plan, originals, retired_uids = first
        value = recovery.build(
            parent, current_plan, originals, retired_uids, args.generation, scope_handoff=proposal
        )
        proof = dict(
            contract=CONTRACT,
            plan_sha256=value["plan_sha256"],
            gateway_history_sha256=args.history_sha256,
            product_history_sha256=args.product_history_sha256,
            gateway_history_head=gh.head,
            product_history_head=ph.head,
            resource_writes=0,
            runtime_or_DB_quiescence=False,
            TLS_handshake=False,
            admission_or_GPU_or_accounting_authority=False,
        )
        if proposal is not None:
            proof.update(
                scope_handoff_sha256=proposal["sha256"],
                destination_history_sha256=args.destinations_history_sha256,
                destination_history_head=destination_history.head,
                current_scope_owner_and_approval_verified=True,
                DB_verify_full_scope_reads=True,
                gateway_TLS_handshake=False,
            )
        output_current()
        gcurrent()
        pcurrent()
        destination_current()
        save_plan_file(output_fd, "recovery-plan.json", value)
        output_current()
        save_plan_file(output_fd, "preparation.json", proof)
        output_current()
        return proof


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("prepare")
    for name in (
        "bundle",
        "bundle-sha256",
        "history",
        "history-sha256",
        "target",
        "target-sha256",
        "product-bundle",
        "product-bundle-sha256",
        "product-history",
        "product-history-sha256",
        "kubeconfig",
        "expected-subject",
        "directory",
        "generation",
    ):
        command.add_argument("--" + name, required=True)
    for name in ("destinations-directory", "destinations-history-sha256", "database-url-file"):
        command.add_argument("--" + name)
    verify = commands.add_parser("verify-plan")
    verify.add_argument("--plan", required=True)
    verify.add_argument("--plan-file-sha256", required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "prepare":
            result = prepare(args)
        else:
            value = recovery.validate(private_json(args.plan, args.plan_file_sha256))
            result = dict(
                plan_sha256=value["plan_sha256"], offline_only=True, current_authority=False
            )
        print(json.dumps(result, sort_keys=True), flush=True)
    except Exception as error:
        print(
            type(error).__name__
            + ": gateway recovery preparation failed; preserve original inputs",
            file=sys.stderr,
        )
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
