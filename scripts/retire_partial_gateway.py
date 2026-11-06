"""Stop an unsealed CPU gateway without inventing a completed activation.

Keep every original intent/configuration, stop only the two declared original
Deployments, then reuse the complete CPU/own-role DB census. No GPU authority.
"""

from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID, uuid4

from gpu_platform_evidence import digest

from scripts import install_release_pilot_bundle as install
from scripts import pilot_gateway_recovery as core
from scripts import resume_pilot_gateway as resume
from scripts import run_pilot_gateway_recovery as live
from scripts.run_release_pilot_scope_operator import _new_directory

CONTRACT = "gpu-platform-unsealed-gateway-retirement/v1"
MARKER = "gpu-platform.dev/unsealed-gateway-retirement"
PLAN = "partial-retirement.json"
ORDER = ("pause-api", "pause-worker")


def check(value, code):
    if not value:
        raise ValueError("PartialGatewayRetirement" + code)


def configuration_targets(previous, frame):
    """A partial frame cannot turn the stop-only reader into another Secret target."""
    check(
        frame.get("contract") == core.CONTRACT
        and frame.get("plan_sha256") == previous["plan_sha256"]
        and len(frame.get("documents", [])) == 2,
        "ActivationChanged",
    )
    expected = [
        ["Secret", previous["current_plan"]["namespace"], previous["config_names"][role]]
        for role in ("api", "worker")
    ]
    check(
        [install.object_key(o) for o in frame["documents"]] == expected,
        "ConfigurationTargetsChanged",
    )


def build(previous, frame, origin, configurations, target, generation):
    core.validate(previous)
    configuration_targets(previous, frame)
    live.cpu.validate(target)
    check(str(UUID(generation)) == generation, "GenerationInvalid")
    p = previous["current_plan"]
    check(
        frame["plan_sha256"] == previous["plan_sha256"]
        and frame["contract"] == core.CONTRACT
        and len(frame["Pod_UIDs"]) == 2
        and set(target["retired_uids"]) == set(frame["Pod_UIDs"].values())
        and target["namespace"] == p["namespace"]
        and target["node_uid"] == p["node"]["uid"]
        and target["boot_id"] == p["node"]["boot_id"]
        and set(origin) == {"directory", "files"}
        and set(origin["files"])
        == {
            str(Path(origin["directory"]) / name)
            for name in (
                live.CONTEXT,
                "recovery-plan.json",
                "activation.private.json",
                "activation-history/install-history.sqlite",
            )
        }
        and len(configurations) == 2,
        "TargetChanged",
    )
    check(
        [pin["key"] for pin in configurations]
        == [install.object_key(o) for o in frame["documents"]],
        "ConfigurationCoverageChanged",
    )
    changes = {}
    for role in ("api", "worker"):
        source = previous["changes"]["resume-" + role]
        live.cpu_template(source["desired"]["template"]["spec"])
        desired = copy.deepcopy(source["desired"])
        check(desired["replicas"] == 1, "ReplicaChanged")
        desired["replicas"] = 0
        changes["pause-" + role] = dict(
            key=source["key"], uid=source["uid"], original=source["desired"], desired=desired
        )
    value = dict(
        contract=CONTRACT,
        generation=generation,
        predecessor_plan_sha256=previous["plan_sha256"],
        origin=copy.deepcopy(origin),
        configurations=copy.deepcopy(configurations),
        CPU_target=copy.deepcopy(target),
        changes=changes,
    )
    value["plan_sha256"] = digest(value)
    return value


def configuration_pins(session, directory, frame):
    configuration_targets(session.plan, frame)
    history_dir = directory / "activation-history"
    with resume.preparation.original_history(
        history_dir, resume.sha(history_dir / "install-history.sqlite")
    ) as (history, current):
        check(
            history.header
            == dict(
                contract=live.CONTRACT,
                plan_sha256=session.plan["plan_sha256"],
                activation_sha256=digest(frame),
                namespace=session.plan["current_plan"]["namespace"],
            ),
            "ActivationHistoryChanged",
        )
        pins = []
        for document in frame["documents"]:
            key = install.object_key(document)
            intents, created = history.rows("CreateIntent", key), history.rows("Created", key)
            check(
                len(intents) <= 1
                and len(created) <= 1
                and all(e["body_sha256"] == digest(document) for e in intents + created),
                "ConfigurationHistoryChanged",
            )
            row = session.remote.get(key)
            if row is not None:
                expected = copy.deepcopy(document)
                expected["metadata"].setdefault("annotations", {}).update(
                    {
                        "gpu-platform.dev/fresh-install-session": history.session,
                        "gpu-platform.dev/fresh-install-body": digest(document),
                    }
                )
                check(
                    bool(intents)
                    and install.accepted(row, expected)
                    and not row["metadata"].get("deletionTimestamp"),
                    "ConfigurationChanged",
                )
                check(
                    not created or created[0]["uid"] == row["metadata"]["uid"],
                    "ConfigurationUIDChanged",
                )
            else:
                check(not created, "ConfigurationDisappeared")
            pins.append(
                dict(
                    key=key,
                    uid=row["metadata"]["uid"] if row else None,
                    intent_count=len(intents),
                    completed_CREATE_count=len(created),
                    absent_is_not_physical_or_execution_evidence=True,
                )
            )
        current()
        return pins


def prepare(args):
    directory = core._directory(Path(args.gateway_directory))
    check(not (directory / "sealed.json").exists(), "AlreadySealed")
    s = resume.Session(
        SimpleNamespace(
            directory=directory,
            kubeconfig=args.kubeconfig,
            database_url_file=args.database_url_file,
        )
    )
    try:
        check(
            all(core._done(directory, s.plan, step) for step in core.ORDER),
            "ActivationCASIncomplete",
        )
        frame = resume.read(directory / "activation.private.json")
        pins = configuration_pins(s, directory, frame)
        pods = s.remote.call(
            ["get", "pods", "-n", s.plan["current_plan"]["namespace"], "-o", "json"]
        )["items"]
        check(
            {p["metadata"]["uid"] for p in pods} == set(frame["Pod_UIDs"].values()),
            "PodCoverageChanged",
        )
        check(
            all(
                p["status"].get("podIP")
                and p["spec"].get("nodeName") == s.plan["current_plan"]["node"]["name"]
                for p in pods
            ),
            "PodTargetChanged",
        )
        for pod in pods:
            live.cpu_template(pod["spec"])
            statuses = pod.get("status", {}).get("containerStatuses", [])
            check(
                len(statuses) == 1
                and statuses[0].get("imageID") == s.plan["current_plan"]["image"]["config_id"],
                "PodImageChanged",
            )
            role = "api" if pod["metadata"]["uid"] == frame["Pod_UIDs"]["api"] else "worker"
            change = s.plan["changes"]["resume-" + role]
            deployment = s.get(change["key"])
            replica = resume.preparation.controller_ref(pod, "ReplicaSet")
            row = s.remote.call(
                ["get", "replicaset", replica["name"], "-n", target_ns(s), "-o", "json"]
            )
            resume.preparation.match_owner(pod, row, "ReplicaSet")
            resume.preparation.match_owner(row, deployment, "Deployment")
            check(
                install._contains_expected(pod["spec"], change["desired"]["template"]["spec"]),
                "PodTemplateChanged",
            )
        files = [
            directory / live.CONTEXT,
            directory / "recovery-plan.json",
            directory / "activation.private.json",
            directory / "activation-history/install-history.sqlite",
        ]
        target = dict(
            s.value["CPU_target"],
            retired_uids=sorted(frame["Pod_UIDs"].values()),
            retired_addresses=sorted(p["status"]["podIP"] for p in pods),
        )
        value = build(
            s.plan,
            frame,
            dict(directory=str(directory), files={str(p): resume.sha(p) for p in files}),
            pins,
            target,
            str(uuid4()),
        )
        s.guard(s.plan)
        for c in value["changes"].values():
            row = s.get(c["key"])
            check(
                row and row["metadata"]["uid"] == c["uid"] and row["spec"] == c["original"],
                "DeploymentChanged",
            )
        root = _new_directory(args.directory)
        core.save_once(root, PLAN, value)
        return dict(
            prepared=True,
            Deployment_targets=2,
            resource_mutations=0,
            sealed_activation_claimed=False,
        )
    finally:
        s.close()


def target_ns(session):
    return session.plan["current_plan"]["namespace"]


class Session(resume.Session):
    def __init__(self, args):
        self.stop_directory = core._directory(Path(args.directory))
        self.retirement = resume.read(self.stop_directory / PLAN)
        v = self.retirement
        original = core._directory(Path(v["origin"]["directory"]))
        frame = resume.read(original / "activation.private.json")
        previous = live.load(original)[2]
        check(
            v
            == build(
                previous, frame, v["origin"], v["configurations"], v["CPU_target"], v["generation"]
            ),
            "PlanChanged",
        )
        super().__init__(
            SimpleNamespace(
                directory=original,
                kubeconfig=args.kubeconfig,
                database_url_file=args.database_url_file,
            )
        )
        try:
            self.stop_current = self.stack.enter_context(core.journal_guard(self.stop_directory))
            self.guard_retirement()
        except BaseException:
            self.close()
            raise

    def consumer_current(self, plan, key, row, baseline, changes):
        selected = [step for step in ORDER if self.retirement["changes"][step]["key"] == key]
        if selected and row.get("spec", {}).get("replicas") == 0:
            step = selected[0]
            v = self.retirement
            c = v["changes"][step]
            path = self.stop_directory / ("intent-" + step + ".json")
            check(path.exists(), "UnexplainedStop")
            intent = resume.read(path)
            body = intent.get("body", {})
            check(
                intent
                == dict(
                    contract=CONTRACT, operator_plan_sha256=v["plan_sha256"], step=step, body=body
                )
                and install.object_key(body) == c["key"]
                and body.get("spec") == c["desired"]
                and body["metadata"].get("uid") == c["uid"]
                and body["metadata"].get("resourceVersion")
                and body["metadata"].get("annotations", {}).get(MARKER) == v["generation"],
                "StopIntentChanged",
            )
            check(
                all(
                    core.cas_done(self.stop_directory, v, prior, contract=CONTRACT)
                    for prior in ORDER[: ORDER.index(step)]
                ),
                "PriorStopIncomplete",
            )
            return core.cas_desired(row, v, c, marker=MARKER)
        return super().consumer_current(plan, key, row, baseline, changes)

    def guard_retirement(self):
        self.stop_current()
        check(
            resume.read(self.stop_directory / PLAN) == self.retirement
            and not (self.directory / "sealed.json").exists(),
            "InputsChanged",
        )
        check(
            all(resume.sha(Path(p)) == h for p, h in self.retirement["origin"]["files"].items()),
            "OriginChanged",
        )
        check(
            configuration_pins(
                self, self.directory, resume.read(self.directory / "activation.private.json")
            )
            == self.retirement["configurations"],
            "ConfigurationsChanged",
        )
        self.guard(self.plan)


def execute(args):
    s = Session(args)
    try:

        class Remote:
            guard = staticmethod(lambda _: s.guard_retirement())
            get = staticmethod(s.get)
            dry_run = staticmethod(s.dry_run)
            replace = staticmethod(s.replace)

        return core.guarded_cas_step(
            Remote(),
            s.stop_directory,
            s.retirement,
            args.step,
            contract=CONTRACT,
            marker=MARKER,
            order=ORDER,
        )
    finally:
        s.close()


def verify(args):
    s = Session(args)
    try:
        check(
            all(
                core.cas_done(s.stop_directory, s.retirement, step, contract=CONTRACT)
                for step in ORDER
            ),
            "StopIncomplete",
        )
        s.observe_quiescence(s.plan, s.retirement["CPU_target"])
        s.guard_retirement()
        core.save_once(
            s.stop_directory,
            "partial-retirement-complete.json",
            dict(
                plan_sha256=s.retirement["plan_sha256"],
                CPU_and_own_role_DB=s.quiet,
                old_intents_and_configurations_preserved=True,
                physical_GPU_fence_or_accounting_authority=False,
            ),
        )
        return dict(
            CPU_consumers_retired=2,
            original_partial_activation_preserved=True,
            GPU_or_accounting_authority=False,
        )
    finally:
        s.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for name in ("prepare", "step", "verify"):
        p = sub.add_parser(name)
        for flag in ("directory", "kubeconfig", "database-url-file"):
            p.add_argument("--" + flag, type=Path, required=True)
        if name == "prepare":
            p.add_argument("--gateway-directory", type=Path, required=True)
        if name == "step":
            p.add_argument("--step", choices=ORDER, required=True)
    args = parser.parse_args()
    try:
        result = {"prepare": prepare, "step": execute, "verify": verify}[args.action](args)
    except Exception as error:
        parser.error(type(error).__name__ + ": preserve original intent; no automatic resend")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
