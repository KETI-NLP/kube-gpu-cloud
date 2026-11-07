"""Explicit active gateway CPU retirement under an original admission guard.

Preserve the installation, configurations, DB, sources and Unknown. Reuse the
original CREATE/recovery/activation lineage, durable CAS and CPU/own-role DB
census. This is NOT GPU return, a hardware fence or settlement authority.
"""

import argparse
import copy
import hashlib
import sys
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID, uuid4

from gpu_platform_evidence import canonical, digest

from scripts import pilot_cpu_consumer as consumer
from scripts import pilot_gateway_recovery as core
from scripts import pilot_maintenance_admission as admission
from scripts import prepare_pilot_gateway_recovery as preparation
from scripts import run_pilot_gateway_recovery as live
from scripts import serving_catalog_scope_access as catalog
from scripts.exact_artifact_files import read_private
from scripts.install_release_pilot_bundle import Installer, accepted, object_key, unique_json
from scripts.verify_nri_s1_node_import import _access

CONTRACT = "gpu-platform-active-gateway-maintenance/v1"
MARKER = "gpu-platform.dev/gateway-maintenance"
PLAN = "maintenance.private.json"
ORDER = ("pause-api", "pause-worker")
_directory = core._directory


def check(value, code):
    if not value:
        raise ValueError("GatewayMaintenance" + code)


def read(path):
    return unique_json(read_private(path, maximum=core.MAX_PRIVATE))


def file_sha(path):
    return hashlib.sha256(read_private(path, maximum=core.MAX_PRIVATE)).hexdigest()


def build(previous, frame, target, origin, generation, *, closed_scope=False):
    core.validate(previous)
    live.cpu.validate(target)
    check(str(UUID(generation)) == generation, "GenerationInvalid")
    check(type(closed_scope) is bool, "ClosedScopeModeInvalid")
    p = previous["current_plan"]
    check(
        set(origin)
        == {
            "gateway_directory",
            "activation_sha256",
            "sealed_sha256",
            "activation_history_sha256",
            "guard_directory",
            "guard_plan_sha256",
        }
        and target["namespace"] == p["namespace"]
        and target["node_uid"] == p["node"]["uid"]
        and target["boot_id"] == p["node"]["boot_id"]
        and set(target["retired_uids"]) == set(frame["Pod_UIDs"].values())
        and len(frame["Pod_UIDs"]) == 2,
        "TargetChanged",
    )
    check(
        frame["plan_sha256"] == previous["plan_sha256"] and frame["contract"] == core.CONTRACT,
        "ActivationChanged",
    )
    changes = {}
    for key in ("api", "worker"):
        source = previous["changes"]["resume-" + key]
        live.cpu_template(source["desired"]["template"]["spec"])
        desired = copy.deepcopy(source["desired"])
        check(desired["replicas"] == 1, "OriginalReplicaChanged")
        desired["replicas"] = 0
        changes["pause-" + key] = dict(
            key=source["key"],
            uid=source["uid"],
            original=copy.deepcopy(source["desired"]),
            desired=desired,
        )
    value = dict(
        contract=CONTRACT,
        generation=generation,
        predecessor_plan_sha256=previous["plan_sha256"],
        origin=copy.deepcopy(origin),
        CPU_target=copy.deepcopy(target),
        changes=changes,
    )
    if closed_scope:
        value["closed_scope"] = True
    value["plan_sha256"] = digest(value)
    return value


def validate(value, previous, frame):
    check(
        value
        == build(
            previous,
            frame,
            value["CPU_target"],
            value["origin"],
            value["generation"],
            closed_scope=value.get("closed_scope", False),
        ),
        "PlanChanged",
    )
    return value


def intended(directory, value, step, row):
    path = directory / ("intent-" + step + ".json")
    if not path.exists():
        return False
    record = read(path)
    request = record.get("body", {})
    change = value["changes"][step]
    check(
        record
        == dict(
            contract=CONTRACT, operator_plan_sha256=value["plan_sha256"], step=step, body=request
        )
        and object_key(request) == change["key"]
        and request.get("spec") == change["desired"]
        and request["metadata"].get("uid") == change["uid"]
        and request["metadata"].get("resourceVersion")
        and request["metadata"].get("annotations", {}).get(MARKER) == value["generation"],
        "IntentChanged",
    )
    return core.cas_desired(row, value, change, marker=MARKER)


def activation_current(session, frame, sealed, history):
    check(
        history.header["activation_sha256"] == digest(frame)
        and sealed["activation_sha256"] == digest(frame)
        and len(sealed["resources"]) == len(frame["documents"]) == 2,
        "ActivationChanged",
    )
    for pin in sealed["resources"]:
        records = history.rows("Created", pin["key"])
        expected = next(o for o in frame["documents"] if object_key(o) == pin["key"])
        obj = session.remote.get(pin["key"])
        check(
            len(records) == 1
            and records[0]["uid"] == pin["uid"]
            and records[0]["body_sha256"] == digest(expected)
            and obj is not None
            and obj["metadata"]["uid"] == pin["uid"]
            and not obj["metadata"].get("deletionTimestamp"),
            "ActivationChanged",
        )
        annotated = copy.deepcopy(expected)
        annotated["metadata"].setdefault("annotations", {}).update(
            {
                "gpu-platform.dev/fresh-install-session": history.session,
                "gpu-platform.dev/fresh-install-body": digest(expected),
            }
        )
        check(accepted(obj, annotated), "ConfigurationChanged")


class ReadSession(live.Session):
    """Same owner/custody scope but no no-groups gate and no mutation methods."""

    def __init__(self, args):
        self.closed_scope = getattr(
            args, "closed_scope", getattr(self, "maintenance", {}).get("closed_scope", False)
        )
        check(type(self.closed_scope) is bool, "ClosedScopeModeInvalid")
        super().__init__(args)

    def guard(self, plan):
        super().guard(plan)
        if getattr(self, "closed_scope", False) and "resume_origin" in self.value:
            from scripts import resume_pilot_gateway as resume

            resume.source_files(self.value, self.plan)
            resume.Session._inputs_current(self, required=True)

    def preserved_namespaces(self, plan):
        if not getattr(self, "closed_scope", False):
            return super().preserved_namespaces(plan)
        pins = self.gh.rows("Created", ["Namespace", "", plan["namespace"]])
        check(len(pins) == 1, "OriginalNamespaceMissing")
        return {
            plan["product_namespace"]["name"]: plan["product_namespace"]["uid"],
            plan["namespace"]: pins[0]["uid"],
        }

    def historical_anchor(self, plan, key):
        return (
            getattr(self, "closed_scope", False)
            and key[1] == plan["current_plan"]["execution_namespace"]["name"]
            and key[0] in {"Secret", "Role", "RoleBinding"}
        )

    def guard_scope_handoff(self, plan):
        if getattr(self, "closed_scope", False):
            return live.destinations.current_closed_scope(
                self.db, plan["parent"], plan["scope_handoff"]
            )
        current = live.destinations.current_scope_for_maintenance(
            self.db, plan["parent"], plan["scope_handoff"]
        )
        live.destinations.compatible(plan["scope_handoff"], current)

    def _replace(self, request, dry_run):
        raise ValueError("GatewayMaintenanceReadOnlySession")

    def consumer_current(self, plan, key, row, baseline, changes):
        # Parent checks the original UID and CREATE markers. A post-launch
        # policy is not a grant: this adapter cannot edit it or resume a Pod.
        if key[0] == "NetworkPolicy":
            return True
        return super().consumer_current(plan, key, row, baseline, changes)


class Session(ReadSession):
    def __init__(self, args):
        self.maintenance_directory = _directory(Path(args.directory))
        self.maintenance = read(self.maintenance_directory / PLAN)
        self.maintenance_ready = False
        origin = self.maintenance["origin"]
        directory = _directory(Path(origin["gateway_directory"]))
        frame = read(directory / "activation.private.json")
        validate(self.maintenance, live.load(directory)[2], frame)
        super().__init__(
            SimpleNamespace(
                directory=directory,
                kubeconfig=args.kubeconfig,
                database_url_file=args.database_url_file,
            )
        )
        try:
            self.maintenance_current = self.stack.enter_context(
                core.journal_guard(self.maintenance_directory)
            )
            self.activation, self.activation_current = self.stack.enter_context(
                preparation.original_history(
                    directory / "activation-history", origin["activation_history_sha256"]
                )
            )
            self.guard_plan = admission.validate(
                read(Path(origin["guard_directory"]) / admission.PLAN), origin["guard_plan_sha256"]
            )
            if getattr(self, "closed_scope", False):
                from scripts import resume_pilot_gateway as resume

                _, original_sha = resume.guard_origin(self.plan)
                check(original_sha == origin["guard_plan_sha256"], "GuardOriginChanged")
            check(
                self.guard_plan["cluster_uid"] == self.plan["current_plan"]["cluster_uid"]
                and self.guard_plan["expected_subject"] == self.value["subject"],
                "GuardTargetChanged",
            )
            self.admission = admission.Remote(args.kubeconfig, self.guard_plan)
            self.stack.callback(self.admission.close)
            self.admission_journal = Installer(
                Path(origin["guard_directory"]),
                dict(contract=admission.CONTRACT, plan_sha256=origin["guard_plan_sha256"]),
            )
            self.stack.callback(self.admission_journal.close)
            self.maintenance_ready = True
            self.guard(self.maintenance)
        except BaseException:
            self.close()
            raise

    def guard(self, value):
        check(value == self.plan or value == self.maintenance, "InputsChanged")
        super().guard(self.plan)
        if not self.maintenance_ready:
            return  # Parent initialization is read-only, never a mutation gate.
        self.maintenance_current()
        check(read(self.maintenance_directory / PLAN) == self.maintenance, "InputsChanged")
        o = self.maintenance["origin"]
        frame_path = self.directory / "activation.private.json"
        check(
            file_sha(frame_path) == o["activation_sha256"]
            and file_sha(self.directory / "sealed.json") == o["sealed_sha256"],
            "ActivationChanged",
        )
        frame = read(frame_path)
        validate(self.maintenance, self.plan, frame)
        check(
            all(
                core.cas_done(self.directory, self.plan, s, contract=core.CONTRACT)
                for s in core.ORDER
            ),
            "PredecessorIncomplete",
        )
        self.activation_current()
        activation_current(self, frame, read(self.directory / "sealed.json"), self.activation)
        (admission.verify_removed if getattr(self, "closed_scope", False) else admission.verify)(
            self.admission_journal, self.admission, self.guard_plan
        )
        pods = self.remote.call(
            ["get", "pods", "-n", self.plan["current_plan"]["namespace"], "-o", "json"]
        )["items"]
        check(
            all(
                p["metadata"]["uid"] in self.maintenance["CPU_target"]["retired_uids"] for p in pods
            ),
            "ReplacementPodChanged",
        )
        for step in ORDER:
            change = self.maintenance["changes"][step]
            row = self.get(change["key"])
            if core.cas_done(self.maintenance_directory, self.maintenance, step, contract=CONTRACT):
                check(
                    intended(self.maintenance_directory, self.maintenance, step, row),
                    "CompletedStateChanged",
                )
        self.maintenance_current()

    def active_commands(self):
        connection, values = self.database_peer("user-serving-worker")
        sample = consumer.serving_sample(
            connection,
            values["user"],
            values["host"],
            values["sslrootcert"],
            self.plan["parent"]["plan"]["database"]["ca_sha256"],
            self.maintenance["CPU_target"]["retired_addresses"][0],
        )
        check(sample["active_serving_commands"] == 0, "ActiveCommandsRemain")

    def _replace(self, request, dry_run):
        self.guard(self.maintenance)
        check(
            any(
                object_key(request) == c["key"]
                and request["metadata"]["uid"] == c["uid"]
                and request["spec"] == c["desired"]
                for c in self.maintenance["changes"].values()
            ),
            "ReplaceDenied",
        )
        _access(
            self.fd,
            self.target,
            __import__("subprocess").run,
            verb="update",
            resource="deployments",
            namespace=self.plan["current_plan"]["namespace"],
            expected_subject=self.value["subject"],
        )
        self.active_commands()
        self.guard(self.maintenance)
        row = self.remote.call(
            [
                "replace",
                "--validate=strict",
                "-o",
                "json",
                "-f",
                "-",
                *(["--dry-run=server"] if dry_run else []),
            ],
            canonical(request),
        )
        check(
            row["metadata"]["uid"] == request["metadata"]["uid"] and row["spec"] == request["spec"],
            "ReplaceResponseChanged",
        )
        return row

    def verify(self):
        self.guard(self.maintenance)
        check(
            all(
                core.cas_done(self.maintenance_directory, self.maintenance, s, contract=CONTRACT)
                for s in ORDER
            ),
            "PauseIncomplete",
        )
        self.active_commands()
        self.observe_quiescence(self.plan, self.maintenance["CPU_target"])
        result = dict(
            plan_sha256=self.maintenance["plan_sha256"],
            CPU_and_own_role_DB_quiescence=self.quiet,
            physical_release_fence_or_accounting_authority=False,
            Unknown_released=False,
        )
        core.save_once(
            self.maintenance_directory,
            "maintenance-complete.json",
            dict(
                plan_sha256=self.maintenance["plan_sha256"],
                physical_release_fence_or_accounting_authority=False,
            ),
        )
        return result


def prepare(args):
    directory = _directory(Path(args.directory))
    session = ReadSession(
        SimpleNamespace(
            directory=args.gateway_directory,
            kubeconfig=args.kubeconfig,
            database_url_file=args.database_url_file,
            closed_scope=getattr(args, "closed_scope", False),
        )
    )
    try:
        check(
            all(
                core.cas_done(session.directory, session.plan, s, contract=core.CONTRACT)
                for s in core.ORDER
            ),
            "PredecessorIncomplete",
        )
        frame = read(session.directory / "activation.private.json")
        pods = session.remote.call(
            ["get", "pods", "-n", session.plan["current_plan"]["namespace"], "-o", "json"]
        )["items"]
        sets = session.remote.call(
            ["get", "replicasets", "-n", session.plan["current_plan"]["namespace"], "-o", "json"]
        )["items"]
        check(core.fresh_activation(session.plan, pods, sets) == frame, "ActivePodChanged")
        for pod in pods:
            live.cpu_template(pod["spec"])

        def current():
            session.guard_scope_handoff(session.plan)

        if not session.closed_scope:
            current = live.current_catalog(
                session,
                SimpleNamespace(
                    directory=Path(args.catalog_directory), kubeconfig=Path(args.kubeconfig)
                ),
                catalog.read_plan(Path(args.catalog_directory)),
            )
        p = session.plan["current_plan"]
        target = live.cpu.validate(
            dict(
                namespace=p["namespace"],
                node_uid=p["node"]["uid"],
                boot_id=p["node"]["boot_id"],
                retired_uids=[pod["metadata"]["uid"] for pod in pods],
                retired_addresses=sorted(pod["status"]["podIP"] for pod in pods),
            )
        )
        origin = dict(
            gateway_directory=str(session.directory),
            activation_sha256=file_sha(session.directory / "activation.private.json"),
            sealed_sha256=file_sha(session.directory / "sealed.json"),
            activation_history_sha256=file_sha(
                session.directory / "activation-history/install-history.sqlite"
            ),
            guard_directory=str(_directory(Path(args.guard_directory))),
            guard_plan_sha256=args.guard_plan_sha256,
        )
        value = build(
            session.plan,
            frame,
            target,
            origin,
            str(uuid4()),
            closed_scope=session.closed_scope,
        )
        session.guard(session.plan)
        current()
        with core.journal_guard(directory), core._lock(directory):
            core.save_once(directory, PLAN, value)
        candidate = Session(
            SimpleNamespace(
                directory=str(directory),
                kubeconfig=args.kubeconfig,
                database_url_file=args.database_url_file,
            )
        )
        try:
            candidate.guard(value)
            candidate.active_commands()
        finally:
            candidate.close()
        return dict(
            plan_sha256=value["plan_sha256"],
            resource_writes=0,
            physical_release_fence_or_accounting_authority=False,
        )
    finally:
        session.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for action in ("prepare", "step", "verify"):
        p = commands.add_parser(action)
        for name in ("directory", "kubeconfig", "database-url-file"):
            p.add_argument("--" + name, required=True)
        if action == "prepare":
            p.add_argument("--closed-scope", action="store_true")
            for name in (
                "gateway-directory",
                "catalog-directory",
                "guard-directory",
                "guard-plan-sha256",
            ):
                p.add_argument("--" + name, required=True)
        if action == "step":
            p.add_argument("--step", choices=ORDER, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "prepare":
            result = prepare(args)
        else:
            session = Session(args)
            try:
                result = (
                    session.verify()
                    if args.command == "verify"
                    else core.guarded_cas_step(
                        session,
                        session.maintenance_directory,
                        session.maintenance,
                        args.step,
                        order=ORDER,
                        contract=CONTRACT,
                        marker=MARKER,
                    )
                )
            finally:
                session.close()
        print(canonical(result).decode(), flush=True)
        return 0
    except Exception as error:
        print(
            type(error).__name__
            + ": gateway maintenance stopped; preserve original intent; no resend",
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
