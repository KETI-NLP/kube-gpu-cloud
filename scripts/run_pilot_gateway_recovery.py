"""First prepared gateway generation: original custody, live CPU/DB exit and CAS.

No GPU calls, credentials rotation or accounting. Current scopes, immutable
CREATE roots, exact declared consumer specs and permissions remain mandatory.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import psycopg  # noqa: E402
from gpu_platform_evidence import canonical, digest  # noqa: E402
from psycopg.conninfo import conninfo_to_dict, make_conninfo  # noqa: E402

from scripts import install_release_pilot_bundle as install  # noqa: E402
from scripts import pilot_gateway_cpu as cpu  # noqa: E402
from scripts import pilot_gateway_recovery as core  # noqa: E402
from scripts import pilot_gateway_scope_destinations as destinations  # noqa: E402
from scripts import pilot_gateway_scope_handoff as handoff  # noqa: E402
from scripts import prepare_pilot_gateway_recovery as preparation  # noqa: E402
from scripts import release_pilot_serving_gateway as gateway  # noqa: E402
from scripts import serving_catalog_scope_access as catalog  # noqa: E402
from scripts.exact_artifact_files import read_private  # noqa: E402
from scripts.probe_nri_s1_pilot_target import _private_regular, _target  # noqa: E402
from scripts.run_release_pilot_credential_operator import _directory  # noqa: E402
from scripts.verify_nri_s1_node_import import _access, _helper_evidence  # noqa: E402

CONTRACT = "gpu-platform-pilot-live-gateway-recovery/v1"
CONTEXT = "live.private.json"
CPU_SOURCE = Path(__file__).with_name("pilot_gateway_cpu.py")


def check(value, code):
    if not value:
        raise ValueError("LiveGatewayRecovery" + code)


def load(directory):
    directory = core._directory(Path(directory))
    value = install.unique_json(read_private(directory / CONTEXT, maximum=core.MAX_PRIVATE))
    check(
        value["contract"] == CONTRACT
        and value["sha256"] == digest({k: v for k, v in value.items() if k != "sha256"}),
        "ContextChanged",
    )
    plan = core.validate(
        preparation.private_json(directory / "recovery-plan.json", value["plan_file_sha256"])
    )
    check(plan["plan_sha256"] == value["plan_sha256"], "PlanChanged")
    return directory, value, plan


def cpu_template(spec):
    check(
        not any(spec.get(k) for k in ("hostPID", "hostNetwork", "hostIPC", "ephemeralContainers"))
        and not any("hostPath" in v for v in spec.get("volumes", []))
        and len(spec["containers"]) == 1
        and spec["containers"][0]["name"] == "product"
        and not spec.get("initContainers")
        and spec.get("automountServiceAccountToken") is False,
        "NotTrustedCPU",
    )
    c = spec["containers"][0]
    check(
        c["command"][:4] == ["/usr/local/bin/python", "-I", "-B", "/bootstrap/startup.py"]
        and len(c["command"]) == 5
        and c["command"][4] in core.ROLES,
        "NotTrustedCPU",
    )
    check(
        not c.get("securityContext", {}).get("privileged")
        and not c.get("securityContext", {}).get("capabilities", {}).get("add")
        and not any(
            "gpu" in k or "nvidia" in k
            for values in c.get("resources", {}).values()
            for k in values
        ),
        "NotTrustedCPU",
    )


def intent_matches(directory, plan, step, row):
    change = plan["changes"][step]
    path = directory / ("intent-" + step + ".json")
    if not path.exists():
        return False
    record = install.unique_json(read_private(path, maximum=core.MAX_PRIVATE))
    request = record.get("body", {})
    check(
        record
        == dict(
            contract=core.CONTRACT,
            operator_plan_sha256=plan["plan_sha256"],
            step=step,
            body=request,
        )
        and install.object_key(request) == change["key"]
        and request.get("spec") == change["desired"]
        and request["metadata"].get("uid") == change["uid"]
        and request["metadata"].get("resourceVersion")
        and request["metadata"].get("annotations", {}).get(core.MARKER) == plan["generation"],
        "IntentChanged",
    )
    check(
        all(core._done(directory, plan, s) for s in core.ORDER[: core.ORDER.index(step)]),
        "PriorCASIncomplete",
    )
    return core._is_desired(row, plan, change)


class Session:
    def __init__(self, args):
        from contextlib import ExitStack

        self.stack = ExitStack()
        self.peers = {}
        try:
            self.directory, self.value, self.plan = load(args.directory)
            self.output_current = self.stack.enter_context(core.journal_guard(self.directory))
            origin = self.value["origin"]
            parent = gateway.load_bundle(origin["bundle"], origin["bundle_sha256"])
            check(parent == self.plan["parent"], "ParentChanged")
            self.gh, self.gc = self.stack.enter_context(
                preparation.original_history(origin["history"], origin["history_sha256"])
            )
            self.ph, self.pc = self.stack.enter_context(
                preparation.original_history(
                    origin["product_history"], origin["product_history_sha256"]
                )
            )
            self.dh, self.dc = self.stack.enter_context(
                preparation.original_history(
                    origin["destinations_directory"], origin["destinations_history_sha256"]
                )
            )
            target = _target(origin["target"])
            check(
                digest(target) == origin["target_sha256"]
                and self.gh.header
                == dict(
                    contract=gateway.CONTRACT,
                    bundle_sha256=origin["bundle_sha256"],
                    target_sha256=origin["target_sha256"],
                    expected_subject=self.value["subject"],
                    namespace=parent["plan"]["namespace"],
                ),
                "HistoryChanged",
            )
            receipt, self.documents = install.load_retained_bundle(
                origin["product_bundle"], origin["product_bundle_sha256"]
            )
            check(
                self.ph.header["bundle_sha256"] == origin["product_bundle_sha256"]
                and self.ph.header["namespace"] == receipt["namespace"]
                and self.ph.header["target_sha256"] == origin["target_sha256"]
                and self.ph.header["expected_subject"] == self.value["subject"],
                "ProductHistoryChanged",
            )
            dp = install.unique_json(
                read_private(
                    Path(origin["destinations_directory"]) / destinations.PLAN,
                    maximum=core.MAX_PRIVATE,
                )
            )
            check(
                destinations.validate(dp) == parent
                and self.dh.header
                == dict(
                    contract=destinations.CONTRACT,
                    plan_sha256=dp["sha256"],
                    namespace=parent["plan"]["namespace"],
                ),
                "DestinationsChanged",
            )
            self.db = destinations.ReadOnlyDatabase(args.database_url_file, parent)
            self.stack.callback(self.db.close)
            self.fd = _private_regular(args.kubeconfig)
            self.stack.callback(os.close, self.fd)
            self.target = target
            p = self.plan["current_plan"]
            self.remote = gateway.Remote(
                self.fd,
                target,
                self.value["subject"],
                p["namespace"],
                self.preserved_namespaces(p),
                plan=p,
                allowed=[],
            )
            self.guard(self.plan)
        except BaseException:
            self.stack.close()
            raise

    def close(self):
        self.stack.close()

    def preserved_namespaces(self, plan):
        return {
            x["name"]: x["uid"] for x in (plan["product_namespace"], plan["execution_namespace"])
        }

    def historical_anchor(self, plan, key):
        return False

    def guard_scope_handoff(self, plan):
        current = destinations.current_scope(self.db, plan["parent"], plan["scope_handoff"])
        destinations.compatible(plan["scope_handoff"], current)

    def guard(self, plan):
        self.output_current()
        check(load(self.directory)[1] == self.value and plan == self.plan, "InputsChanged")
        check(
            hashlib.sha256(
                gateway._preparation_read(CPU_SOURCE, 1048576, private=False)[0]
            ).hexdigest()
            == self.value["CPU_source_sha256"],
            "CPUCodeChanged",
        )
        self.gc()
        self.pc()
        self.dc()
        self.remote.guard(self.gh.events)
        self.guard_scope_handoff(plan)
        peers = preparation.peer_objects(self.remote, plan["parent"], self.ph, self.documents)
        check(
            all(
                peers[k]
                == dict(
                    **plan["current_plan"]["peer_pods"][k],
                    address=plan["current_plan"][k]["address"],
                )
                for k in peers
            ),
            "PeerChanged",
        )
        desired = handoff.initial_objects(plan["parent"], plan["scope_handoff"])
        for obj in desired:
            key = install.object_key(obj)
            h = (
                self.dh
                if key[1] == plan["current_plan"]["execution_namespace"]["name"]
                else self.gh
            )
            pins = h.rows("Created", key)
            check(len(pins) == 1 and pins[0]["body_sha256"] == digest(obj), "OriginalCreateChanged")
            if self.historical_anchor(plan, key):
                continue
            row = self.remote.get(key)
            check(
                row
                and row["metadata"]["uid"] == pins[0]["uid"]
                and not row["metadata"].get("deletionTimestamp"),
                "AnchorChanged",
            )
            annotations = row["metadata"].get("annotations", {})
            check(
                annotations.get("gpu-platform.dev/fresh-install-session") == h.session
                and annotations.get("gpu-platform.dev/fresh-install-body") == digest(obj),
                "OriginalMetadataChanged",
            )
            changes = [s for s in core.ORDER if plan["changes"][s]["key"] == key]
            if changes:
                baseline = next(o for o in plan["originals"] if install.object_key(o) == key)
                check(
                    self.consumer_current(plan, key, row, baseline, changes),
                    "ConsumerCASLineageChanged",
                )
            else:
                check(install.accepted(row, obj), "AnchorBodyChanged")
        self.output_current()
        self.gc()
        self.pc()
        self.dc()

    def get(self, key):
        return self.remote.get(key)

    def consumer_current(self, plan, key, row, baseline, changes):
        return row.get("spec") == baseline["spec"] or any(
            intent_matches(self.directory, plan, s, row) for s in reversed(changes)
        )

    def _replace(self, request, dry_run):
        self.guard(self.plan)
        check(
            any(
                install.object_key(request) == c["key"] and request["spec"] == c["desired"]
                for c in self.plan["changes"].values()
            ),
            "ReplaceDenied",
        )
        _access(
            self.fd,
            self.target,
            __import__("subprocess").run,
            verb="update",
            resource=gateway.RESOURCES[request["kind"]],
            namespace=request["metadata"]["namespace"],
            expected_subject=self.value["subject"],
        )
        self.guard(self.plan)
        args = ["replace", "--validate=strict", "-o", "json", "-f", "-"]
        if dry_run:
            args.append("--dry-run=server")
        row = self.remote.call(args, canonical(request))
        check(
            row["metadata"]["uid"] == request["metadata"]["uid"] and row["spec"] == request["spec"],
            "ReplaceResponseChanged",
        )
        self.output_current()
        return row

    def dry_run(self, request):
        return self._replace(request, True)

    def replace(self, request):
        return self._replace(request, False)

    def require_quiescence(self, plan):
        return self.observe_quiescence(plan, self.value["CPU_target"])

    def observe_quiescence(self, plan, target):
        """Existing CPU/own-role DB census, never GPU or accounting authority."""
        cpu.validate(target)
        self.guard(plan)
        pods = self.remote.call(
            ["get", "pods", "-n", plan["current_plan"]["namespace"], "-o", "json"]
        )["items"]
        check(
            not any(p["metadata"]["uid"] in target["retired_uids"] for p in pods),
            "RetiredPodsRemain",
        )
        helper = self.remote.call(
            ["get", "pod", self.value["helper"]["name"], "-n", "gpu-operator", "-o", "json"]
        )
        check(
            _helper_evidence(
                helper,
                dict(node=plan["current_plan"]["node"]["name"]),
                allow_missing_type_meta=True,
            )
            == self.value["helper"]["evidence"]
            and helper["spec"].get("hostPID") is True,
            "HelperChanged",
        )
        source = CPU_SOURCE.read_text()
        payload = dict(code=source, target=target)
        bootstrap = 'import json,sys;v=json.load(sys.stdin);ns={"__name__":"public_CPU_census"};exec(compile(v["code"],"<public-CPU-census>","exec"),ns);print(json.dumps(ns["observe"](v["target"])),flush=True)'
        answer = self.remote.call(
            [
                "exec",
                "-i",
                "-n",
                "gpu-operator",
                helper["metadata"]["name"],
                "-c",
                "nvidia-container-toolkit-ctr",
                "--",
                "chroot",
                "/host",
                "/usr/bin/python3",
                "-I",
                "-B",
                "-c",
                bootstrap,
            ],
            canonical(payload),
        )
        check(
            answer["target"] == target
            and len(answer["complete_host_CPU_cgroup_censuses"]) == 2
            and all(
                r["scanned"] > 0 and r["matching_CPU_processes"] == []
                for r in answer["complete_host_CPU_cgroup_censuses"]
            )
            and answer["CRI_runtime_ready"] is True
            and answer["physical_release_fence_or_accounting_authority"] is False,
            "CPUConsumersRemain",
        )
        samples = []
        for role in core.ROLES:
            connection, values = self.database_peer(role)
            sample = cpu.peer_sample(
                connection,
                values["user"],
                values["host"],
                values["sslrootcert"],
                plan["parent"]["plan"]["database"]["ca_sha256"],
                target["retired_addresses"],
            )
            check(sample["consumers"] == [], "DatabaseConsumersRemain")
            samples.append(sample)
        self.guard(plan)
        self.quiet = dict(
            CPU=answer, DB=samples, physical_release_fence_or_accounting_authority=False
        )

    def database_peer(self, role):
        """Keep original own-role TLS streams alive; every census stays READ ONLY."""
        check(role in core.ROLES, "DatabaseRoleChanged")
        dsn = conninfo_to_dict(self.db.db.dsn)
        original = conninfo_to_dict(
            base64.b64decode(self.plan["parent"]["role_inputs"][role][role + ".dsn"]).decode()
        )
        values = dict(
            original,
            host=dsn["host"],
            hostaddr=dsn.get("hostaddr", dsn["host"]),
            port=dsn.get("port", "5432"),
            sslmode="verify-full",
            sslrootcert=dsn["sslrootcert"],
        )
        if role not in self.peers:
            self.peers[role] = self.stack.enter_context(
                psycopg.connect(make_conninfo(**values), autocommit=True, connect_timeout=3)
            )
        return self.peers[role], values


def prepare(args):
    directory = _directory(Path(args.directory))
    plan_raw = read_private(directory / "recovery-plan.json", maximum=core.MAX_PRIVATE)
    plan = core.validate(install.unique_json(plan_raw))
    check("scope_handoff" in plan, "CurrentSuccessorRequired")
    origin = {
        k: getattr(args, k)
        for k in (
            "bundle",
            "bundle_sha256",
            "history",
            "history_sha256",
            "product_bundle",
            "product_bundle_sha256",
            "product_history",
            "product_history_sha256",
            "target",
            "target_sha256",
            "destinations_directory",
            "destinations_history_sha256",
        )
    }
    check(
        gateway.load_bundle(origin["bundle"], origin["bundle_sha256"]) == plan["parent"],
        "ParentChanged",
    )
    fd = _private_regular(args.kubeconfig)
    try:
        p = plan["current_plan"]
        remote = gateway.Remote(
            fd,
            _target(origin["target"]),
            args.expected_subject,
            p["namespace"],
            {
                p["product_namespace"]["name"]: p["product_namespace"]["uid"],
                p["execution_namespace"]["name"]: p["execution_namespace"]["uid"],
            },
            plan=p,
            allowed=[],
        )
        remote.guard([])
        pods = remote.call(
            [
                "get",
                "pods",
                "-n",
                p["namespace"],
                "-l",
                gateway.CONTROL_LABEL + "=" + p["gateway_id"],
                "-o",
                "json",
            ]
        )["items"]
        check(
            {r["metadata"]["uid"] for r in pods} == set(plan["retired_uids"]), "RetiredSetChanged"
        )
        for obj in plan["originals"]:
            if obj["kind"] == "Deployment":
                cpu_template(obj["spec"]["template"]["spec"])
                role = (
                    "gateway-api"
                    if obj["metadata"]["name"] == "gpu-platform-api"
                    else "gateway-worker"
                )
                matching = [
                    pod
                    for pod in pods
                    if pod["metadata"]["labels"].get("app.kubernetes.io/component") == role
                ]
                check(len(matching) == 1, "RetiredSetChanged")
                pod = matching[0]
                cpu_template(pod["spec"])
                check(
                    preparation._contains_expected(pod["spec"], obj["spec"]["template"]["spec"])
                    and len(pod["status"].get("containerStatuses", [])) == 1
                    and pod["status"]["containerStatuses"][0]["imageID"] == p["image"]["config_id"],
                    "RetiredCPUImageChanged",
                )
                ref = preparation.controller_ref(pod, "ReplicaSet")
                rs = remote.call(
                    ["get", "replicaset", ref["name"], "-n", p["namespace"], "-o", "json"]
                )
                preparation.match_owner(pod, rs, "ReplicaSet")
                preparation.match_owner(rs, obj, "Deployment")
        helpers = remote.call(
            [
                "get",
                "pods",
                "-n",
                "gpu-operator",
                "-l",
                "app=nvidia-container-toolkit-daemonset",
                "-o",
                "json",
            ]
        )["items"]
        matching = [h for h in helpers if h["spec"].get("nodeName") == p["node"]["name"]]
        check(len(matching) == 1 and matching[0]["spec"].get("hostPID") is True, "HelperMissing")
        h = matching[0]
        value = dict(
            contract=CONTRACT,
            origin=origin,
            subject=args.expected_subject,
            plan_sha256=plan["plan_sha256"],
            plan_file_sha256=hashlib.sha256(plan_raw).hexdigest(),
            CPU_target=cpu.validate(
                dict(
                    namespace=p["namespace"],
                    node_uid=p["node"]["uid"],
                    boot_id=p["node"]["boot_id"],
                    retired_uids=plan["retired_uids"],
                    retired_addresses=sorted(r["status"]["podIP"] for r in pods),
                )
            ),
            helper=dict(
                name=h["metadata"]["name"],
                evidence=_helper_evidence(
                    h, dict(node=p["node"]["name"]), allow_missing_type_meta=True
                ),
            ),
            CPU_source_sha256=hashlib.sha256(
                gateway._preparation_read(CPU_SOURCE, 1048576, private=False)[0]
            ).hexdigest(),
        )
        value["sha256"] = digest(value)
        with core.journal_guard(directory), core._lock(directory):
            core.save_once(directory, CONTEXT, value)
        session = Session(args)
        try:
            session.guard(plan)
        finally:
            session.close()
        return dict(context_sha256=value["sha256"], resource_writes=0, CPU_or_DB_quiescence=False)
    finally:
        os.close(fd)


def execute(args):
    session = Session(args)
    try:
        result = core.cas_step(session, session.directory, session.plan, args.step)
        if hasattr(session, "quiet"):
            result["quiescence"] = session.quiet
        return result
    finally:
        session.close()


def current_catalog(session, args, value):
    """Reuse the stock current/UID checks without closing a shared TLS transport."""
    catalog.verify(args)
    receipt = catalog.route._read(Path(args.directory) / catalog.RECEIPT)
    api = catalog.api_for(args, value)  # Completed receipt: GET-only allowlist.
    session.stack.callback(api.close)

    def current():
        check(
            catalog.read_plan(Path(args.directory)) == value
            and not os.path.lexists(Path(args.directory) / catalog.REVOKED)
            and catalog.route._read(Path(args.directory) / catalog.RECEIPT) == receipt,
            "CatalogChanged",
        )
        catalog.verify(args)
        catalog.current(session.db, api, value)
        for desired, pin in zip(value["objects"], receipt["grants"], strict=True):
            status, row = api.request("GET", pin["path"])
            check(
                status == 200 and catalog.owned(row, desired, pin["uid"]) == pin["uid"],
                "CatalogGrantUIDChanged",
            )
        check(api.counts["POST"] == api.counts["DELETE"] == 0, "CatalogWriteDenied")

    current()
    return current


def seal(args, *, session_class=None, catalog_context=None):
    """Require completed CAS and current final-spec catalog before any new setting."""
    session = (session_class or Session)(args)
    try:
        session.stack.enter_context(core._lock(session.directory))
        directory, plan = session.directory, session.plan
        check(all(core._done(directory, plan, s) for s in core.ORDER), "CASIncomplete")
        value = catalog.read_plan(Path(args.catalog_directory))
        catalog_args = SimpleNamespace(
            directory=Path(args.catalog_directory),
            kubeconfig=Path(args.kubeconfig),
            database_url_file=Path(args.database_url_file),
        )
        if catalog_context is not None:
            value, catalog_current = catalog_context(session, catalog_args, value)
        check(
            value["core"]["scope_id"] == plan["scope_handoff"]["next_scope"]["scope_id"]
            and value["target"]["execution_namespace"]
            == plan["current_plan"]["execution_namespace"]["name"]
            and value["target"]["execution_namespace_uid"]
            == plan["current_plan"]["execution_namespace"]["uid"]
            and value["target"]["product_namespace"] == plan["current_plan"]["namespace"]
            and value["subject"] == session.value["subject"]
            and len(value["consumers"]) == 2,
            "CatalogChanged",
        )
        for pin, key in zip(value["consumers"], ("api", "worker"), strict=True):
            change = plan["changes"]["resume-" + key]
            check(
                pin["uid"] == change["uid"] and pin["spec_sha256"] == digest(change["desired"]),
                "CatalogConsumerLineageChanged",
            )
        if catalog_context is None:
            catalog_current = current_catalog(session, catalog_args, value)
        p = plan["current_plan"]
        selected = session.remote.call(
            [
                "get",
                "pods",
                "-n",
                p["namespace"],
                "-l",
                gateway.CONTROL_LABEL + "=" + p["gateway_id"],
                "-o",
                "json",
            ]
        )["items"]
        sets = session.remote.call(["get", "replicasets", "-n", p["namespace"], "-o", "json"])[
            "items"
        ]
        frame = core.fresh_activation(plan, selected, sets)
        core.save_once(directory, "activation.private.json", frame)
        history_dir = directory / "activation-history"
        if not history_dir.exists():
            history_dir.mkdir(mode=0o700)
        session.remote.allowed = {tuple(install.object_key(o)) for o in frame["documents"]}
        journal = install.Installer(
            history_dir,
            dict(
                contract=CONTRACT,
                plan_sha256=plan["plan_sha256"],
                activation_sha256=digest(frame),
                namespace=p["namespace"],
            ),
        )
        # Installer calls this guard before/after each effect; no saved receipt
        # substitutes for the exact current root, final consumer spec and Pods.
        original_guard = session.remote.guard

        def current(events):
            session.guard(plan)
            catalog_current()
            rows = session.remote.call(
                [
                    "get",
                    "pods",
                    "-n",
                    p["namespace"],
                    "-l",
                    gateway.CONTROL_LABEL + "=" + p["gateway_id"],
                    "-o",
                    "json",
                ]
            )["items"]
            replicas = session.remote.call(
                ["get", "replicasets", "-n", p["namespace"], "-o", "json"]
            )["items"]
            check(core.fresh_activation(plan, rows, replicas) == frame, "FreshPodChanged")
            original_guard(events)

        # Avoid recursive remote.guard -> Session.guard -> remote.guard.
        class ActivationRemote:
            guard = staticmethod(current)
            authorize = staticmethod(session.remote.authorize)
            get = staticmethod(session.remote.get)
            dry_run = staticmethod(session.remote.dry_run)
            create = staticmethod(session.remote.create)

        try:
            before = sum(e["type"] == "Created" for e in journal.events)
            rows = [journal.create(o, ActivationRemote()) for o in frame["documents"]]
            session.guard(plan)
            result = dict(
                plan_sha256=plan["plan_sha256"],
                activation_sha256=digest(frame),
                newly_created=sum(e["type"] == "Created" for e in journal.events) - before,
                resources=[dict(key=install.object_key(o), uid=o["metadata"]["uid"]) for o in rows],
                Pod_UIDs=frame["Pod_UIDs"],
                catalog_current=True,
                gateway_TLS_or_GPU_or_accounting_acceptance=False,
            )
            core.save_once(
                directory, "sealed.json", {k: v for k, v in result.items() if k != "newly_created"}
            )
            return result
        finally:
            journal.close()
    finally:
        session.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for action in ("prepare", "step", "seal"):
        p = commands.add_parser(action)
        for name in ("directory", "kubeconfig", "database-url-file"):
            p.add_argument("--" + name, required=True)
        if action == "prepare":
            for name in (
                "bundle",
                "bundle-sha256",
                "history",
                "history-sha256",
                "product-bundle",
                "product-bundle-sha256",
                "product-history",
                "product-history-sha256",
                "target",
                "target-sha256",
                "destinations-directory",
                "destinations-history-sha256",
                "expected-subject",
            ):
                p.add_argument("--" + name, required=True)
        elif action == "step":
            p.add_argument("--step", choices=core.ORDER, required=True)
        else:
            p.add_argument("--catalog-directory", required=True)
    args = parser.parse_args(argv)
    try:
        result = {"prepare": prepare, "step": execute, "seal": seal}[args.command](args)
        print(json.dumps(result, sort_keys=True), flush=True)
    except Exception as error:
        print(
            type(error).__name__
            + ": live gateway recovery failed; retain intent; no automatic resend",
            file=sys.stderr,
        )
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
