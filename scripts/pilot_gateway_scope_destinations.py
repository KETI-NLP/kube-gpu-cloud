"""Create only the three canonical engine destinations for a current successor.

Reuse the original gateway TLS bytes and Installer journal. Old namespace/API
absence is not physical release. No runtime/CAS/credential rotation/accounting.
Every CREATE and replay rechecks the live DB owner/approval and original custody.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import sys
from contextlib import ExitStack, contextmanager
from pathlib import Path
from uuid import UUID

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gpu_platform.application.serving_scopes import scope_view  # noqa: E402
from gpu_platform.domain.models import Problem  # noqa: E402
from gpu_platform_evidence import digest  # noqa: E402
from psycopg.conninfo import conninfo_to_dict  # noqa: E402

from scripts import install_release_pilot_bundle as install  # noqa: E402
from scripts import pilot_gateway_recovery as recovery  # noqa: E402
from scripts import pilot_gateway_scope_handoff as handoff  # noqa: E402
from scripts import prepare_pilot_gateway_recovery as preparation  # noqa: E402
from scripts import release_pilot_serving_gateway as gateway  # noqa: E402
from scripts import run_release_pilot_scope_operator as owner  # noqa: E402
from scripts.exact_artifact_files import read_private  # noqa: E402
from scripts.probe_nri_s1_pilot_target import _private_regular, _target  # noqa: E402

CONTRACT = "gpu-platform-pilot-gateway-scope-destinations/v1"
PLAN = "destinations.private.json"


def check(value, code):
    if not value:
        raise ValueError("GatewayScopeDestinations" + code)


def selected(parent, proposal):
    """Canonical renderer only: same Secret bytes and read-only Role/Binding."""
    moved = handoff.initial_objects(parent, proposal)
    result = [
        o
        for o in moved
        if o["metadata"].get("namespace") == proposal["execution_namespace"]["name"]
    ]
    check(
        len(result) == 3 and {o["kind"] for o in result} == {"Secret", "Role", "RoleBinding"},
        "CoverageInvalid",
    )
    return result


def compatible(recorded, current):
    """Compare immutable custody; live DB checks, not this comparison, prove renewal."""
    before, after = copy.deepcopy(recorded), copy.deepcopy(current)
    for item in (before, after):
        item.pop("sha256")
        item.pop("captured_at")
    old, new = before["next_owner"][0], after["next_owner"][0]
    approval = ("expires_at", "approved_by", "approver_revision")
    if any(old[k] != new[k] for k in approval):
        check(
            handoff.instant(new["expires_at"]) > handoff.instant(old["expires_at"])
            and new["prepared_revision"] > old["prepared_revision"]
            and new["prepared_event_head"] > old["prepared_event_head"],
            "ApprovalRegression",
        )
        for key in approval:
            check(after["next_scope"][key] == new[key], "ApprovalChanged")
            new[key] = old[key]
            after["next_scope"][key] = before["next_scope"][key]
    for key in ("prepared_revision", "prepared_event_head"):
        check(new[key] >= old[key], "OwnerRegression")
        new[key] = old[key]
    check(after["next_scope"]["revision"] >= before["next_scope"]["revision"], "OwnerRegression")
    after["next_scope"]["revision"] = before["next_scope"]["revision"]
    # Older public views predate this field. It is still the original plan's
    # timestamp, not a newly approved lease used to re-render old plan bytes.
    for item in (before, after):
        for name in ("closed_scope", "next_scope"):
            scope = item[name]
            scope.setdefault("plan_expires_at", scope["expires_at"])
    check(before == after, "CurrentScopeChanged")


def current_owner_snapshot(db, recorded):
    """Re-read explicit DB approval without adopting a saved or new execution owner.

    The normal strict owner path stays strict. Only a later explicit approval
    may refresh this GET/CPU gateway context; plan, original command, ownership
    token and object custody cannot change. Every subsequent effect rechecks
    the current approver, expiry and exact eleven UIDs through the same path.
    """
    try:
        return owner._worker_access_snapshot(db, recorded)
    except Problem as error:
        if error.code != "ServingScopeOperatorPlanChanged":
            raise
    operator = owner.ServingScopeOneShotOperator(db.uow, None)
    _, _, current = operator._snapshot(
        UUID(recorded["scope_id"]), UUID(recorded["command_id"]), for_completed_access=True
    )
    check(
        handoff.instant(current["expires_at"]) > handoff.instant(recorded["expires_at"])
        and current["prepared_revision"] > recorded["prepared_revision"]
        and current["prepared_event_head"] > recorded["prepared_event_head"],
        "ApprovalRegression",
    )
    expected = dict(recorded)
    for key in ("expires_at", "approved_by", "approver_revision"):
        expected[key] = current[key]
    operator._require_descriptor(current, expected)
    # A concurrent renewal/reconcile/revocation between these snapshots is
    # rejected here, not silently retried with a different approval or command.
    return owner._worker_access_snapshot(db, current)


def current_scope(db, parent, recorded):
    return _current_scope(db, parent, recorded, require_no_groups=True)


def current_scope_for_maintenance(db, parent, recorded):
    """Owner/current checks for CPU withdrawal only, never new destinations.

    Active/Unknown groups must remain intact; their existence does not authorize
    execution, refund or GPU release and must not prevent stopping a producer.
    """
    return _current_scope(db, parent, recorded, require_no_groups=False)


def current_closed_scope(db, parent, recorded):
    """Closed custody for CPU withdrawal only, never Ready/execution authority.

    The original Apply command, immutable plan, ownership and every observed
    object UID must survive closure. Expiry/404 alone cannot supply this read.
    """
    handoff.validate(parent, recorded)
    pending = [(recorded["next_owner"][0], recorded["next_scope"])]
    ancestor = recorded
    while ancestor is not None:
        pending.append((ancestor["original_core"], ancestor["closed_scope"]))
        ancestor = ancestor.get("predecessor_handoff")
    with db.uow() as unit:
        result = None
        for core, historical in pending:
            row = unit.serving_scopes.any(UUID(core["scope_id"]))
            check(row is not None, "ScopeMissing")
            check(str(row["ownership_token"]) == core["ownership_token"], "OriginalOwnerChanged")
            view = scope_view(unit, row)
            handoff.scope_integrity(view, core, "Absent")
            observed = copy.deepcopy(historical["objects"])
            for obj in observed:
                obj["state"] = "Absent"
            check(
                view["revision"] >= historical["revision"] and view["objects"] == observed,
                "ClosedScopeCustodyChanged",
            )
            command = unit.serving_scopes.command(row["id"], UUID(core["command_id"]))
            check(
                command and command["goal"] == "Apply" and command["state"] == "Done",
                "OriginalCommandChanged",
            )
            check(not unit.serving_scopes.active_commands(row["id"]), "ScopeCommandActive")
            check(not unit.serving_scopes.active_group(row), "ScopeGroupActive")
            if result is None:
                result = view
        return result


def _current_scope(db, parent, recorded, *, require_no_groups):
    handoff.validate(parent, recorded)
    original = recorded["original_core"]
    next_core = recorded["next_owner"][0]
    snapshot = current_owner_snapshot(db, next_core)
    with db.uow() as unit:
        ancestor = recorded.get("predecessor_handoff")
        while ancestor is not None:
            # A prior Ready snapshot is immutable custody, not current authority.
            # All its closed predecessors must still be closed in the live DB.
            ancestor_core = ancestor["original_core"]
            closed = unit.serving_scopes.any(UUID(ancestor_core["scope_id"]))
            check(closed is not None, "ScopeMissing")
            check(
                str(closed["ownership_token"]) == ancestor_core["ownership_token"],
                "OriginalOwnerChanged",
            )
            view = scope_view(unit, closed)
            handoff.scope_integrity(view, ancestor_core, "Absent")
            check(
                view["revision"] >= ancestor["closed_scope"]["revision"]
                and view["objects"] == ancestor["closed_scope"]["objects"],
                "ClosedScopeCustodyChanged",
            )
            completed = unit.serving_scopes.command(closed["id"], UUID(ancestor_core["command_id"]))
            check(
                completed and completed["goal"] == "Apply" and completed["state"] == "Done",
                "OriginalCommandChanged",
            )
            check(not unit.serving_scopes.active_commands(closed["id"]), "ScopeCommandActive")
            if require_no_groups:
                check(not unit.serving_scopes.active_group(closed), "ScopeGroupActive")
            ancestor = ancestor.get("predecessor_handoff")
        old = unit.serving_scopes.any(UUID(original["scope_id"]))
        new = unit.serving_scopes.any(UUID(next_core["scope_id"]))
        check(old is not None and new is not None, "ScopeMissing")
        check(str(old["ownership_token"]) == original["ownership_token"], "OriginalOwnerChanged")
        command = unit.serving_scopes.command(old["id"], UUID(original["command_id"]))
        check(
            command and command["goal"] == "Apply" and command["state"] == "Done",
            "OriginalCommandChanged",
        )
        check(
            not unit.serving_scopes.active_commands(old["id"])
            and not unit.serving_scopes.active_commands(new["id"]),
            "ScopeCommandActive",
        )
        if require_no_groups:
            check(
                not unit.serving_scopes.active_group(old)
                and not unit.serving_scopes.active_group(new),
                "ScopeGroupActive",
            )
        now = unit.credit_management.now()
        result = handoff.build(
            parent,
            original,
            scope_view(unit, old),
            scope_view(unit, new),
            snapshot,
            now.isoformat(),
            predecessor_handoff=recorded.get("predecessor_handoff"),
        )
    compatible(recorded, result)
    return result


class ReadOnlyDatabase:
    """Original separated role/CA/SNI; every borrowed UoW is read-only."""

    def __init__(self, path, parent):
        dsn = owner._database_url(path)
        values = conninfo_to_dict(dsn)
        check(
            values.get("user") == "gp_serving_scope_worker"
            and values.get("host") == parent["plan"]["database"]["server_name"]
            and values.get("sslmode") == "verify-full",
            "DatabaseIdentityInvalid",
        )
        ca = read_private(values["sslrootcert"], maximum=65536)
        check(
            hashlib.sha256(ca).hexdigest() == parent["plan"]["database"]["ca_sha256"],
            "DatabaseCAChanged",
        )
        self.expected = {k: values[k] for k in ("user", "host", "sslmode", "sslrootcert")}
        self.ca_sha256 = hashlib.sha256(ca).hexdigest()
        self.db = owner.Database(dsn, max_size=2)

    @contextmanager
    def uow(self):
        check(
            hashlib.sha256(read_private(self.expected["sslrootcert"], maximum=65536)).hexdigest()
            == self.ca_sha256,
            "DatabaseCAChanged",
        )
        with self.db.uow() as unit:
            connection = unit.serving_scopes.c
            parameters = connection.info.get_parameters()
            check(
                connection.pgconn.ssl_in_use
                and all(parameters[k] == v for k, v in self.expected.items()),
                "DatabaseTLSRequired",
            )
            connection.execute("SET TRANSACTION READ ONLY")
            check(
                connection.execute("SHOW transaction_read_only").fetchone()["transaction_read_only"]
                == "on",
                "DatabaseReadOnlyRequired",
            )
            check(
                connection.execute("SELECT current_user AS role").fetchone()["role"]
                == self.expected["user"],
                "DatabaseRoleChanged",
            )
            yield unit

    def close(self):
        self.db.close()


class Remote(gateway.Remote):
    """Existing create-only transport, with live scope/custody guard on every effect."""

    def __init__(
        self, *args, parent, proposal, history, history_current, inputs_current, db, **kwargs
    ):
        self.parent, self.proposal, self.history = parent, proposal, history
        self.history_current, self.db = history_current, db
        self.inputs_current = inputs_current
        self.output_current = lambda: None
        self.current_handoff = None
        super().__init__(*args, **kwargs)

    def guard(self, events):
        self.output_current()
        self.inputs_current()
        self.history_current()
        install.Kubernetes.guard(self, self.history.events)
        check(self.history.header["expected_subject"] == self.subject, "SubjectChanged")
        self.current_handoff = current_scope(self.db, self.parent, self.proposal)
        # Only retained original namespace/SA anchors; old engine namespace may
        # be logically closed. Its original CREATE records are still mandatory.
        for desired in self.parent["initial"]:
            if desired["kind"] in {"Namespace", "ServiceAccount"} and install.object_key(desired)[
                1
            ] in {"", self.namespace}:
                gateway.owned(self.history, self, desired)
            if (
                desired["metadata"].get("namespace")
                == self.parent["plan"]["execution_namespace"]["name"]
            ):
                rows = self.history.rows("Created", install.object_key(desired))
                check(
                    len(rows) == 1 and rows[0]["body_sha256"] == digest(desired),
                    "OriginalCreateMissing",
                )
        for pin in self.current_handoff["next_owner"][1]:
            row = self.call(["get", "--raw", pin["path"]])
            check(
                row
                and row["metadata"].get("uid") == pin["uid"]
                and not row["metadata"].get("deletionTimestamp"),
                "ScopeUIDChanged",
            )
            from gpu_platform.domain.serving_scopes import projected

            check(projected(pin["body"], row), "ScopeBodyChanged")
        compatible(self.current_handoff, current_scope(self.db, self.parent, self.current_handoff))
        self.history_current()
        self.output_current()

    def dry_run(self, desired):
        check(tuple(install.object_key(desired)) in self.allowed, "DestinationDenied")
        self.guard([])
        answer = super().dry_run(desired)
        self.output_current()
        return answer

    def create(self, desired):
        check(tuple(install.object_key(desired)) in self.allowed, "DestinationDenied")
        self.guard([])
        answer = super().create(desired)
        self.output_current()
        return answer


def validate(value):
    check(
        set(value)
        == {
            "contract",
            "bundle",
            "bundle_sha256",
            "history",
            "history_sha256",
            "target",
            "target_sha256",
            "subject",
            "handoff",
            "objects_sha256",
            "sha256",
        }
        and value["contract"] == CONTRACT,
        "PlanInvalid",
    )
    check(
        value["sha256"] == digest({k: v for k, v in value.items() if k != "sha256"}), "PlanChanged"
    )
    parent = gateway.load_bundle(value["bundle"], value["bundle_sha256"])
    check(digest(_target(value["target"])) == value["target_sha256"], "TargetChanged")
    handoff.validate(parent, value["handoff"])
    check(
        [digest(o) for o in selected(parent, value["handoff"])] == value["objects_sha256"],
        "ObjectsChanged",
    )
    return parent


@contextmanager
def live(
    value, kubeconfig, database_url_file, *, remote_class=Remote, database_class=ReadOnlyDatabase
):
    parent = validate(value)
    target = _target(value["target"])
    check(target["cluster_uid"] == parent["plan"]["cluster_uid"], "ClusterChanged")
    with ExitStack() as stack:
        history, hcurrent = stack.enter_context(
            preparation.original_history(value["history"], value["history_sha256"])
        )
        check(
            history.header
            == dict(
                contract=gateway.CONTRACT,
                bundle_sha256=value["bundle_sha256"],
                target_sha256=value["target_sha256"],
                expected_subject=value["subject"],
                namespace=parent["plan"]["namespace"],
            ),
            "HistoryScopeChanged",
        )
        fd = _private_regular(kubeconfig)
        stack.callback(os.close, fd)
        db = database_class(database_url_file, parent)
        stack.callback(db.close)
        remote = remote_class(
            fd,
            target,
            value["subject"],
            parent["plan"]["namespace"],
            {
                p["name"]: p["uid"]
                for p in (
                    parent["plan"]["product_namespace"],
                    value["handoff"]["execution_namespace"],
                )
            },
            plan=parent["plan"],
            allowed=[install.object_key(o) for o in selected(parent, value["handoff"])],
            parent=parent,
            proposal=value["handoff"],
            history=history,
            history_current=hcurrent,
            inputs_current=lambda: check(validate(value) == parent, "InputsChanged"),
            db=db,
        )
        remote.guard([])
        yield parent, remote
        hcurrent()


def prepare(args, **factories):
    recorded = preparation.private_json(args.handoff, args.handoff_sha256)
    parent = gateway.load_bundle(args.bundle, args.bundle_sha256)
    value = dict(
        contract=CONTRACT,
        bundle=str(Path(args.bundle).resolve()),
        bundle_sha256=args.bundle_sha256,
        history=str(Path(args.history).resolve()),
        history_sha256=args.history_sha256,
        target=str(Path(args.target).resolve()),
        target_sha256=args.target_sha256,
        subject=args.expected_subject,
        handoff=recorded,
        objects_sha256=[digest(o) for o in selected(parent, recorded)],
    )
    value["sha256"] = digest(value)
    with live(value, args.kubeconfig, args.database_url_file, **factories) as (_, remote):
        check(
            all(remote.get(install.object_key(o)) is None for o in selected(parent, recorded)),
            "DestinationExists",
        )
        directory = owner._new_directory(Path(args.directory))
        with recovery.journal_guard(directory) as directory_current:
            fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            try:
                preparation.save_plan_file(fd, PLAN, value)
                directory_current()
                remote.guard([])
            finally:
                os.close(fd)
    return dict(contract=CONTRACT, plan_sha256=value["sha256"], objects=3, resource_writes=0)


def execute(args, **factories):
    directory = owner._existing_directory(Path(args.directory))
    value = install.unique_json(read_private(directory / PLAN, maximum=recovery.MAX_PRIVATE))
    parent = validate(value)
    header = dict(
        contract=CONTRACT, plan_sha256=value["sha256"], namespace=parent["plan"]["namespace"]
    )
    with (
        recovery.journal_guard(directory) as directory_current,
        live(value, args.kubeconfig, args.database_url_file, **factories) as (_, remote),
    ):
        remote.output_current = directory_current
        journal = install.Installer(directory, header)
        try:
            before = sum(e["type"] == "Created" for e in journal.events)
            rows = []
            for desired in selected(parent, value["handoff"]):
                directory_current()
                rows.append(journal.create(desired, remote))
                directory_current()
            remote.guard(journal.events)
            return dict(
                contract=CONTRACT,
                plan_sha256=value["sha256"],
                newly_journaled=sum(e["type"] == "Created" for e in journal.events) - before,
                resources=[dict(key=install.object_key(r), uid=r["metadata"]["uid"]) for r in rows],
                event_head=journal.head,
                physical_release_fence_or_accounting_authority=False,
            )
        finally:
            journal.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for action in ("prepare", "execute"):
        p = commands.add_parser(action)
        for name in ("directory", "kubeconfig", "database-url-file"):
            p.add_argument("--" + name, required=True)
        if action == "prepare":
            for name in (
                "bundle",
                "bundle-sha256",
                "history",
                "history-sha256",
                "target",
                "target-sha256",
                "handoff",
                "handoff-sha256",
                "expected-subject",
            ):
                p.add_argument("--" + name, required=True)
    args = parser.parse_args(argv)
    try:
        result = prepare(args) if args.command == "prepare" else execute(args)
        print(json.dumps(result, sort_keys=True), flush=True)
    except Exception as error:
        print(
            type(error).__name__
            + ": scope destination operation failed; retain original private journal; no automatic resend",
            file=sys.stderr,
        )
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
