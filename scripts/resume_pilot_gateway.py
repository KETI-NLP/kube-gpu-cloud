"""Resume the original completed CPU maintenance, never adopt old live actors.

Reuse the original CREATE/activation roots, current scope read, guarded CAS,
Installer and CPU/own-role DB census. No GPU/driver/host writes or accounting.
"""

from __future__ import annotations

import argparse
import base64
import copy
import hashlib
import json
import os
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

from gpu_platform_evidence import digest

from scripts import install_release_pilot_bundle as install
from scripts import pilot_gateway_maintenance as maintenance
from scripts import pilot_gateway_recovery as core
from scripts import pilot_maintenance_admission as admission
from scripts import prepare_pilot_gateway_recovery as preparation
from scripts import release_pilot_serving_gateway as gateway
from scripts import run_pilot_gateway_recovery as live
from scripts.exact_artifact_files import read_private
from scripts.probe_nri_s1_pilot_target import _private_regular, _target
from scripts.verify_nri_s1_node_import import _helper_evidence

CONTRACT = "gpu-platform-completed-gateway-maintenance-resume/v1"
_directory = core._directory


def check(value, code):
    if not value:
        raise ValueError("GatewayResume" + code)


def current_schema(plan):
    from gpu_platform.entrypoints.deployment_config import SCHEMA_VERSION

    check(
        plan.get("runtime_update", {}).get("schema_version") == SCHEMA_VERSION
        and type(plan["runtime_update"]["schema_version"]) is int,
        "CurrentSchemaRequired",
    )


def read(path):
    return install.unique_json(read_private(Path(path), maximum=core.MAX_PRIVATE))


def sha(path):
    return hashlib.sha256(read_private(Path(path), maximum=core.MAX_PRIVATE)).hexdigest()


def maintenance_files(directory, previous):
    """Pin the exact completed original pause, including uncertain-response intents."""
    value = read(directory / maintenance.PLAN)
    frame = read(previous / "activation.private.json")
    _, context, prior = live.load(previous)
    maintenance.validate(value, prior, frame)
    check(
        read(directory / "maintenance-complete.json")
        == dict(
            plan_sha256=value["plan_sha256"], physical_release_fence_or_accounting_authority=False
        ),
        "MaintenanceIncomplete",
    )
    check(
        all(
            core.cas_done(directory, value, s, contract=maintenance.CONTRACT)
            for s in maintenance.ORDER
        ),
        "MaintenanceIncomplete",
    )
    paths = [directory / maintenance.PLAN, directory / "maintenance-complete.json"]
    for step in maintenance.ORDER:
        paths += [directory / ("intent-" + step + ".json"), directory / ("done-" + step + ".json")]
    paths += [
        previous / live.CONTEXT,
        previous / "recovery-plan.json",
        previous / "activation.private.json",
        previous / "sealed.json",
    ]
    inherited = {}
    if value.get("closed_scope", False) and "resume_origin" in context:
        inherited = source_files(context, prior)[2]
        paths += [
            previous / "input-receipt.json",
            previous / "input-history/install-history.sqlite",
        ]
    files = {**inherited, **{str(p): sha(p) for p in paths}}
    check(all(sha(Path(p)) == h for p, h in files.items()), "MaintenanceChanged")
    return value, frame, files


def source_record(plan):
    keys = [k for k in ("maintenance_resume", "partial_resume") if k in plan]
    check(len(keys) == 1, "ResumeSourceRequired")
    return keys[0], plan[keys[0]]


def guard_origin(plan):
    """The original admission guard remains the root across partial generations."""
    while "partial_resume" in plan:
        plan = plan["partial_resume"]["predecessor"]
    record = plan["maintenance_resume"]["maintenance"]["origin"]
    return Path(record["guard_directory"]), record["guard_plan_sha256"]


def guard_was_removed(plan):
    """Only the exact completed closed-scope withdrawal changes guard mode."""
    while "partial_resume" in plan:
        plan = plan["partial_resume"]["predecessor"]
    return plan["maintenance_resume"]["maintenance"].get("closed_scope", False) is True


def resume_scope(db, parent, prior, paused, origin, directory=None):
    """Read-only selection; an expired scope is never implicitly made Ready."""
    origin = copy.deepcopy(origin)
    if not paused.get("closed_scope", False):
        check(directory is None, "UnexpectedSuccessorDestinations")
        return live.destinations.current_scope(db, parent, prior["scope_handoff"]), origin
    check(directory is not None, "SuccessorDestinationsRequired")
    live.destinations.current_closed_scope(db, parent, prior["scope_handoff"])
    directory = _directory(Path(directory))
    value = read(directory / live.destinations.PLAN)
    check(live.destinations.validate(value) == parent, "SuccessorParentChanged")
    check(
        all(
            value[k] == origin[k]
            for k in (
                "bundle",
                "bundle_sha256",
                "history",
                "history_sha256",
                "target",
                "target_sha256",
            )
        )
        and value["handoff"].get("predecessor_handoff") == prior["scope_handoff"],
        "SuccessorOriginChanged",
    )
    proposal = live.destinations.current_scope(db, parent, value["handoff"])
    live.destinations.compatible(value["handoff"], proposal)
    origin["destinations_directory"] = str(directory)
    origin["destinations_history_sha256"] = sha(directory / "install-history.sqlite")
    return proposal, origin


def source_files(context, plan):
    kind, payload = source_record(plan)
    origin = context["resume_origin"]
    previous = _directory(Path(origin["gateway_directory"]))
    if kind == "maintenance_resume":
        value, frame, files = maintenance_files(
            _directory(Path(origin["maintenance_directory"])), previous
        )
        key = "maintenance"
    else:
        value, frame, files = partial_files(
            _directory(Path(origin["partial_retirement_directory"])), previous
        )
        key = "retirement"
    check(
        payload[key] == value and payload["activation"] == frame and origin["files"] == files,
        "ResumeSourceChanged",
    )
    return value, frame, files


def partial_files(directory, previous):
    """A stopped partial activation is not a seal; preserve every pending CREATE."""
    from scripts import retire_partial_gateway as retirement

    value = read(directory / retirement.PLAN)
    _, context, prior = live.load(previous)
    frame = read(previous / "activation.private.json")
    check(value["origin"]["directory"] == str(previous), "PartialOriginChanged")
    check(
        value
        == retirement.build(
            prior,
            frame,
            value["origin"],
            value["configurations"],
            value["CPU_target"],
            value["generation"],
        ),
        "PartialRetirementChanged",
    )
    check(not os.path.lexists(previous / "sealed.json"), "PartialBecameSealed")
    complete = read(directory / "partial-retirement-complete.json")
    check(
        set(complete)
        == {
            "plan_sha256",
            "CPU_and_own_role_DB",
            "old_intents_and_configurations_preserved",
            "physical_GPU_fence_or_accounting_authority",
        }
        and complete["plan_sha256"] == value["plan_sha256"]
        and complete["old_intents_and_configurations_preserved"] is True
        and complete["physical_GPU_fence_or_accounting_authority"] is False,
        "PartialRetirementIncomplete",
    )
    quiet = complete["CPU_and_own_role_DB"]
    cpu = quiet["CPU"]
    check(
        cpu["target"] == value["CPU_target"]
        and cpu["CRI_runtime_ready"] is True
        and len(cpu["complete_host_CPU_cgroup_censuses"]) == 2
        and all(
            type(r["scanned"]) is int and r["scanned"] > 0 and r["matching_CPU_processes"] == []
            for r in cpu["complete_host_CPU_cgroup_censuses"]
        )
        and cpu["physical_release_fence_or_accounting_authority"] is False
        and quiet["physical_release_fence_or_accounting_authority"] is False
        and len(quiet["DB"]) == 2
        and {r["role"] for r in quiet["DB"]} == {"gp_api", "gp_user_serving_worker"}
        and all(
            r["consumers"] == []
            and r["verify_full_read_only_own_role"] is True
            and r["physical_release_fence_or_accounting_authority"] is False
            and r["retired_addresses"] == value["CPU_target"]["retired_addresses"]
            for r in quiet["DB"]
        ),
        "PartialRetirementIncomplete",
    )
    check(
        all(
            core.cas_done(directory, value, s, contract=retirement.CONTRACT)
            for s in retirement.ORDER
        ),
        "PartialRetirementIncomplete",
    )
    inherited = source_files(context, prior)[2]
    check(
        all(p not in inherited or inherited[p] == h for p, h in value["origin"]["files"].items()),
        "PartialOriginChanged",
    )
    files = {**inherited, **value["origin"]["files"]}
    paths = [directory / retirement.PLAN, directory / "partial-retirement-complete.json"]
    for step in retirement.ORDER:
        paths += [directory / ("intent-" + step + ".json"), directory / ("done-" + step + ".json")]
    files.update({str(p): sha(p) for p in paths})
    check(all(sha(Path(p)) == h for p, h in files.items()), "PartialOriginChanged")
    return value, frame, files


class Session(live.Session):
    """The existing live adapter plus completed-maintenance/current-runtime roots."""

    def __init__(self, args):
        self.resume_ready = False
        super().__init__(args)
        try:
            self.resume_origin = self.value["resume_origin"]
            o = self.resume_origin
            self.old_maintenance, frame, files = source_files(self.value, self.plan)
            check(files == o["files"], "MaintenanceChanged")
            guard_dir, guard_sha256 = guard_origin(self.plan)
            self.ah, self.ac = self.stack.enter_context(
                preparation.original_history(guard_dir, o["guard_history_sha256"])
            )
            info = (guard_dir / "install.lock").lstat()
            self.ah.lock_identity = (info.st_dev, info.st_ino)
            self.guard_plan = admission.validate(
                read(guard_dir / admission.PLAN),
                guard_sha256,
            )
            self.admission = admission.Remote(args.kubeconfig, self.guard_plan)
            self.stack.callback(self.admission.close)
            self.resume_ready = True
            self.guard(self.plan)
        except BaseException:
            self.close()
            raise

    def guard(self, plan):
        super().guard(plan)
        if not self.resume_ready:
            return  # Constructor reads only; no mutation can use an incomplete session.
        o = self.resume_origin
        check(all(sha(Path(p)) == h for p, h in o["files"].items()), "MaintenanceChanged")
        self.ac()
        (admission.verify_removed if guard_was_removed(plan) else admission.verify)(
            self.ah, self.admission, self.guard_plan
        )
        self.ac()
        secret = self.remote.get(
            [
                "Secret",
                plan["parent"]["plan"]["product_namespace"]["name"],
                "gpu-platform-private-inputs",
            ]
        )
        check(
            secret
            and secret["metadata"]["uid"] == o["product_secret_uid"]
            and not secret["metadata"].get("deletionTimestamp")
            and hashlib.sha256(
                base64.b64decode(secret["data"]["release.json"], validate=True)
            ).hexdigest()
            == o["release_sha256"]
            and secret["data"]["release.json"] == plan["runtime_update"]["release_manifest"],
            "CurrentReleaseChanged",
        )
        check(
            {
                k: hashlib.sha256(base64.b64decode(v, validate=True)).hexdigest()
                for k, v in secret["data"].items()
            }
            == o["product_secret_hashes"],
            "CurrentCredentialsChanged",
        )
        current_runtime(self.remote, self.plan["current_plan"], o["product_api_uid"])
        for role in core.ROLES:
            live.cpu_template(
                plan["changes"]["resume-" + ("api" if role == "api" else "worker")]["desired"][
                    "template"
                ]["spec"]
            )
        self._inputs_current(required=False)
        current = plan
        while "maintenance_resume" in current or "partial_resume" in current:
            kind, record = source_record(current)
            if kind == "partial_resume":
                from scripts import retire_partial_gateway as retirement

                previous = record["predecessor"]
                root = Path(record["retirement"]["origin"]["directory"])
                check(
                    not os.path.lexists(root / "sealed.json")
                    and retirement.configuration_pins(
                        SimpleNamespace(plan=previous, remote=self.remote),
                        root,
                        record["activation"],
                    )
                    == record["retirement"]["configurations"],
                    "PartialConfigurationsChanged",
                )
            current = record["predecessor"]

    def _inputs_current(self, *, required):
        receipt_path = self.directory / "input-receipt.json"
        if not receipt_path.exists():
            check(not required, "InputsIncomplete")
            return
        receipt = read(receipt_path)
        check(receipt["plan_sha256"] == self.plan["plan_sha256"], "InputsChanged")
        directory = self.directory / "input-history"
        with preparation.original_history(directory, receipt["history_sha256"]) as (
            history,
            current,
        ):
            check(
                history.header
                == dict(
                    contract=CONTRACT,
                    plan_sha256=self.plan["plan_sha256"],
                    namespace=self.plan["current_plan"]["namespace"],
                ),
                "InputsChanged",
            )
            for obj in self.plan["input_objects"]:
                gateway.owned(history, self.remote, obj)
            current()

    def _replace(self, request, dry_run):
        self._inputs_current(required=True)
        if request.get("kind") == "Deployment" and request["spec"]["replicas"] == 1:
            # Historical schema066 plans remain readable and stoppable, not a
            # license to launch a current image with the old client contract.
            if "partial_resume" in self.plan or "schema_version" in self.plan.get(
                "runtime_update", {}
            ):
                current_schema(self.plan)
            current_image(self)
        return super()._replace(request, dry_run)


def current_image(session):
    """Existing helper reads containerd ref/content, no import/run/host writes."""
    p = session.plan["current_plan"]
    code = """import hashlib,json,subprocess,sys
v=json.load(sys.stdin)
ctr=['/var/lib/rancher/rke2/bin/ctr','--address','/run/k3s/containerd/containerd.sock','--namespace','k8s.io']
def run(args):
 r=subprocess.run(ctr+args,capture_output=True,timeout=30)
 assert r.returncode==0
 return r.stdout
rows=[r.split() for r in run(['images','list']).decode().splitlines()[1:] if r.split() and r.split()[0]==v['reference']]
assert len(rows)==1
digest=rows[0][2]
def content(d):
 raw=run(['content','get',d]);assert 'sha256:'+hashlib.sha256(raw).hexdigest()==d
 return json.loads(raw)
doc=content(digest)
children=[doc] if 'config' in doc else [content(r['digest']) for r in doc['manifests']]
assert len([c for c in children if c.get('config',{}).get('digest')==v['config_id']])==1
print(json.dumps(dict(reference=v['reference'],config_id=v['config_id'],containerd_index_or_manifest_digest=digest,ref_and_content_current=True,host_writes=0,image_run_or_import=False)))
"""
    value = session.remote.call(
        [
            "exec",
            "-i",
            "-n",
            "gpu-operator",
            session.value["helper"]["name"],
            "-c",
            "nvidia-container-toolkit-ctr",
            "--",
            "chroot",
            "/host",
            "/usr/bin/python3",
            "-I",
            "-B",
            "-c",
            code,
        ],
        json.dumps(p["image"]).encode(),
    )
    check(
        value["ref_and_content_current"] and value["config_id"] == p["image"]["config_id"],
        "ImageChanged",
    )
    return value


def current_runtime(remote, plan, uid):
    """The requested release must be the current original central API image."""
    namespace = plan["product_namespace"]["name"]
    deployment = remote.get(["Deployment", namespace, "gpu-platform-api"])
    check(
        deployment
        and deployment["metadata"]["uid"] == uid
        and not deployment["metadata"].get("deletionTimestamp")
        and deployment["spec"]["replicas"] == 1,
        "CurrentAPIChanged",
    )
    containers = deployment["spec"]["template"]["spec"]["containers"]
    check(
        len([c for c in containers if c["name"] == "product"]) == 1
        and all(c["image"] == plan["image"]["reference"] for c in containers),
        "CurrentAPIImageChanged",
    )
    selector = ",".join(
        k + "=" + v for k, v in sorted(deployment["spec"]["selector"]["matchLabels"].items())
    )
    pods = remote.call(["get", "pods", "-n", namespace, "-l", selector, "-o", "json"])["items"]
    check(len(pods) == 1, "CurrentAPICoverageChanged")
    pod = pods[0]
    statuses = pod.get("status", {}).get("containerStatuses", [])
    check(
        pod["spec"].get("nodeName") == plan["node"]["name"]
        and not pod["metadata"].get("deletionTimestamp")
        and pod.get("status", {}).get("phase") == "Running"
        and {s["name"] for s in statuses} == {c["name"] for c in containers}
        and len(statuses) == len(containers)
        and all(s["ready"] and s["imageID"] == plan["image"]["config_id"] for s in statuses),
        "CurrentAPIImageChanged",
    )
    owner = preparation.controller_ref(pod, "ReplicaSet")
    replica = remote.call(["get", "replicaset", owner["name"], "-n", namespace, "-o", "json"])
    preparation.match_owner(pod, replica, "ReplicaSet")
    preparation.match_owner(replica, deployment, "Deployment")
    check(
        preparation._contains_expected(pod["spec"], deployment["spec"]["template"]["spec"]),
        "CurrentAPITemplateChanged",
    )
    return dict(deployment_uid=uid, pod_uid=pod["metadata"]["uid"], image_id=statuses[0]["imageID"])


def prepare(args):
    """Read-only preparation from a completed stop; never restore a fake live pair."""
    directory = _directory(Path(args.directory))
    check(not any(directory.iterdir()), "OutputNotEmpty")
    partial = getattr(args, "partial_retirement_directory", None) is not None
    if partial:
        from scripts import retire_partial_gateway as retirement

        old_dir = _directory(Path(args.partial_retirement_directory))
        paused = read(old_dir / retirement.PLAN)
        previous = _directory(Path(paused["origin"]["directory"]))
        paused, frame, files = partial_files(old_dir, previous)
        # This GET-only adapter also rechecks original guard, input/partial
        # configuration UIDs and every completed stop CAS under current authority.
        original = retirement.Session(
            SimpleNamespace(
                directory=old_dir,
                kubeconfig=args.kubeconfig,
                database_url_file=args.database_url_file,
            )
        )
        original.close()
    else:
        old_dir = _directory(Path(args.maintenance_directory))
        paused = read(old_dir / maintenance.PLAN)
        previous = _directory(Path(paused["origin"]["gateway_directory"]))
        paused, frame, files = maintenance_files(old_dir, previous)
    _, old_context, prior = live.load(previous)
    successor = getattr(args, "successor_destinations_directory", None)
    closed_scope = not partial and paused.get("closed_scope", False)
    check(closed_scope or successor is None, "UnexpectedSuccessorDestinations")
    if closed_scope:
        original = maintenance.Session(
            SimpleNamespace(
                directory=old_dir,
                kubeconfig=args.kubeconfig,
                database_url_file=args.database_url_file,
            )
        )
        try:
            original.verify()
        finally:
            original.close()
    runtime = read(args.runtime_update)
    from gpu_platform.entrypoints.deployment_config import SCHEMA_VERSION

    check(
        type(runtime.get("schema_version")) is int and runtime["schema_version"] == SCHEMA_VERSION,
        "CurrentSchemaRequired",
    )
    parent = prior["parent"]
    fd = _private_regular(args.kubeconfig)
    db = None
    try:
        p = copy.deepcopy(prior["current_plan"])
        remote = gateway.Remote(
            fd,
            _target(old_context["origin"]["target"]),
            old_context["subject"],
            p["namespace"],
            (
                {
                    p["product_namespace"]["name"]: p["product_namespace"]["uid"],
                    p["namespace"]: next(
                        o["metadata"]["uid"] for o in prior["originals"] if o["kind"] == "Namespace"
                    ),
                }
                if closed_scope
                else {
                    r["name"]: r["uid"] for r in (p["product_namespace"], p["execution_namespace"])
                }
            ),
            plan=p,
            allowed=[],
        )
        node = remote.get(["Node", "", p["node"]["name"]])
        check(
            node["metadata"]["uid"] == p["node"]["uid"]
            and any(
                c["type"] == "Ready" and c["status"] == "True" for c in node["status"]["conditions"]
            ),
            "NodeChanged",
        )
        p["node"]["boot_id"] = node["status"]["nodeInfo"]["bootID"]
        p["image"] = copy.deepcopy(runtime["image"])
        remote.plan = p
        # Establish subject/cluster/preserved namespaces first. Old peer Pod
        # identities are historical, not a gate for discovering their current
        # original-controller descendants. No effects occur in this read phase.
        install.Kubernetes.guard(remote, [])
        db = live.destinations.ReadOnlyDatabase(args.database_url_file, parent)
        proposal, origin = resume_scope(db, parent, prior, paused, old_context["origin"], successor)
        check(
            read(Path(origin["destinations_directory"]) / live.destinations.PLAN)["subject"]
            == old_context["subject"],
            "SuccessorSubjectChanged",
        )
        p["execution_namespace"] = copy.deepcopy(proposal["execution_namespace"])
        remote.preserved[p["execution_namespace"]["name"]] = p["execution_namespace"]["uid"]
        with (
            preparation.original_history(origin["history"], origin["history_sha256"]) as (gh, gc),
            preparation.original_history(
                origin["product_history"], origin["product_history_sha256"]
            ) as (ph, pc),
            preparation.original_history(
                origin["destinations_directory"], origin["destinations_history_sha256"]
            ) as (dh, dc),
        ):
            _, documents = install.load_retained_bundle(
                origin["product_bundle"], origin["product_bundle_sha256"]
            )
            product_api = ph.rows(
                "Created", ["Deployment", p["product_namespace"]["name"], "gpu-platform-api"]
            )
            check(len(product_api) == 1, "CurrentAPICustodyMissing")
            current_runtime(remote, p, product_api[0]["uid"])
            current_secret = remote.get(
                ["Secret", p["product_namespace"]["name"], "gpu-platform-private-inputs"]
            )
            check(
                current_secret
                and current_secret["metadata"]["uid"] == str(args.product_secret_uid),
                "CurrentSecretChanged",
            )
            for peer, row in preparation.peer_objects(remote, parent, ph, documents).items():
                p["peer_pods"][peer] = {k: row[k] for k in ("name", "uid")}
                p[peer]["address"] = row["address"]
            remote.guard([])
            originals = []
            expected = live.handoff.initial_objects(parent, proposal)
            for obj in expected:
                key = install.object_key(obj)
                journal = dh if key[1] == p["execution_namespace"]["name"] else gh
                if obj["kind"] != "Deployment" and key != prior["changes"]["policy"]["key"]:
                    originals.append(gateway.owned(journal, remote, obj))
                    continue
                rows = journal.rows("Created", key)
                check(
                    len(rows) == 1 and rows[0]["body_sha256"] == digest(obj),
                    "OriginalCreateChanged",
                )
                row = remote.get(key)
                check(
                    row
                    and row["metadata"]["uid"] == rows[0]["uid"]
                    and not row["metadata"].get("deletionTimestamp"),
                    "OriginalCreateChanged",
                )
                for k, v in {
                    "gpu-platform.dev/fresh-install-session": journal.session,
                    "gpu-platform.dev/fresh-install-body": digest(obj),
                }.items():
                    check(
                        row["metadata"].get("annotations", {}).get(k) == v, "OriginalCreateChanged"
                    )
                if obj["kind"] == "Deployment":
                    step = "pause-" + ("api" if key[2] == "gpu-platform-api" else "worker")
                    if partial:
                        check(
                            core.cas_done(old_dir, paused, step, contract=retirement.CONTRACT)
                            and core.cas_desired(
                                row, paused, paused["changes"][step], marker=retirement.MARKER
                            ),
                            "PartialStopStateChanged",
                        )
                    else:
                        check(
                            maintenance.intended(old_dir, paused, step, row),
                            "MaintenanceStateChanged",
                        )
                    live.cpu_template(row["spec"]["template"]["spec"])
                originals.append(row)
            policy = next(
                o for o in originals if install.object_key(o) == prior["changes"]["policy"]["key"]
            )
            value = core.build(
                parent,
                p,
                originals,
                paused["CPU_target"]["retired_uids"],
                str(uuid4()),
                scope_handoff=proposal,
                runtime_update=runtime,
                **(
                    {
                        "partial_resume": dict(
                            retirement=paused, predecessor=prior, activation=frame, policy=policy
                        )
                    }
                    if partial
                    else {
                        "maintenance_resume": dict(
                            maintenance=paused, predecessor=prior, activation=frame, policy=policy
                        )
                    }
                ),
            )
            gc()
            pc()
            dc()
        pods = remote.call(["get", "pods", "-n", p["namespace"], "-o", "json"])["items"]
        check(not pods, "GatewayNotQuiet")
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
        found = [h for h in helpers if h["spec"].get("nodeName") == p["node"]["name"]]
        check(len(found) == 1 and found[0]["spec"].get("hostPID") is True, "HelperMissing")
        helper = found[0]
        target = live.cpu.validate({**paused["CPU_target"], "boot_id": p["node"]["boot_id"]})
        guard_dir, _ = guard_origin(value)
        context = dict(
            contract=live.CONTRACT,
            origin=copy.deepcopy(origin),
            subject=old_context["subject"],
            plan_sha256=value["plan_sha256"],
            plan_file_sha256=digest(value),
            CPU_target=target,
            helper=dict(
                name=helper["metadata"]["name"],
                evidence=_helper_evidence(
                    helper, dict(node=p["node"]["name"]), allow_missing_type_meta=True
                ),
            ),
            CPU_source_sha256=hashlib.sha256(
                gateway._preparation_read(live.CPU_SOURCE, 1048576, private=False)[0]
            ).hexdigest(),
            resume_origin=dict(
                **(
                    {"partial_retirement_directory": str(old_dir)}
                    if partial
                    else {"maintenance_directory": str(old_dir)}
                ),
                gateway_directory=str(previous),
                files=files,
                guard_history_sha256=sha(guard_dir / "install-history.sqlite"),
                product_secret_uid=str(args.product_secret_uid),
                product_secret_hashes={
                    k: hashlib.sha256(base64.b64decode(v, validate=True)).hexdigest()
                    for k, v in current_secret["data"].items()
                },
                product_api_uid=product_api[0]["uid"],
                release_sha256=hashlib.sha256(
                    base64.b64decode(runtime["release_manifest"], validate=True)
                ).hexdigest(),
            ),
        )
        # save_once uses canonical JSON + newline; load pins the exact file bytes.
        core.save_once(directory, "recovery-plan.json", value)
        context["plan_file_sha256"] = sha(directory / "recovery-plan.json")
        context["sha256"] = digest(context)
        core.save_once(directory, live.CONTEXT, context)
    finally:
        if db is not None:
            db.close()
        os.close(fd)
    return verify(args)


def verify(args):
    """Recheck a saved preparation on its original directory; no request replay."""
    session = Session(args)
    try:
        value = session.plan
        directory = session.directory
        session.observe_quiescence(session.plan, session.value["CPU_target"])
        image = current_image(session)
        source = live.catalog.read_plan(Path(args.catalog_directory))
        view, current = catalog_context(
            session,
            SimpleNamespace(
                directory=Path(args.catalog_directory),
                kubeconfig=args.kubeconfig,
                database_url_file=args.database_url_file,
            ),
            source,
            current_consumers=True,
        )
        current()
        record = dict(
            plan_sha256=value["plan_sha256"],
            CPU_and_own_role_DB_quiet=session.quiet,
            current_cached_image=image,
            current_catalog_sha256=view["sha256"],
            resource_mutations=0,
            allocation_fence_or_settlement_authority=False,
        )
        core.save_once(directory, "verification-" + str(uuid4()) + ".json", record)
        if not (directory / "resume-prepared.json").exists():
            core.save_once(directory, "resume-prepared.json", record)
        else:
            check(
                read(directory / "resume-prepared.json")["plan_sha256"] == value["plan_sha256"],
                "PreparationChanged",
            )
    finally:
        session.close()
    result = dict(
        plan_sha256=value["plan_sha256"],
        resource_mutations=0,
        current_CPU_and_DB_quiet=True,
    )
    result[
        "original_partial_retirement_verified"
        if "partial_resume" in value
        else "original_maintenance_verified"
    ] = True
    return result


def inputs(args):
    session = Session(args)
    try:
        check(
            read(session.directory / "resume-prepared.json")["plan_sha256"]
            == session.plan["plan_sha256"],
            "PreparationIncomplete",
        )
        if (session.directory / "input-receipt.json").exists():
            session._inputs_current(required=True)
            return dict(
                objects=len(session.plan["input_objects"]),
                CREATE=0,
                completed_replay=True,
                credentials_rotated=False,
            )
        session.observe_quiescence(session.plan, session.value["CPU_target"])
        directory = session.directory / "input-history"
        directory.mkdir(mode=0o700, exist_ok=True)
        journal = install.Installer(
            directory,
            dict(
                contract=CONTRACT,
                plan_sha256=session.plan["plan_sha256"],
                namespace=session.plan["current_plan"]["namespace"],
            ),
        )
        session.remote.allowed = {
            tuple(install.object_key(o)) for o in session.plan["input_objects"]
        }

        class Remote:
            guard = staticmethod(lambda events: session.guard(session.plan))
            authorize = staticmethod(session.remote.authorize)
            get = staticmethod(session.remote.get)
            dry_run = staticmethod(session.remote.dry_run)
            create = staticmethod(session.remote.create)

        try:
            rows = [journal.create(o, Remote()) for o in session.plan["input_objects"]]
        finally:
            journal.close()
        core.save_once(
            session.directory,
            "input-receipt.json",
            dict(
                plan_sha256=session.plan["plan_sha256"],
                history_sha256=sha(directory / "install-history.sqlite"),
                objects=[dict(key=install.object_key(o), uid=o["metadata"]["uid"]) for o in rows],
            ),
        )
        session._inputs_current(required=True)
        return dict(
            objects=len(session.plan["input_objects"]),
            credentials_rotated=False,
            original_Secrets_unchanged=True,
        )
    finally:
        session.close()


def step(args):
    session = Session(args)
    try:
        return core.cas_step(session, session.directory, session.plan, args.step)
    finally:
        session.close()


def seal(args):
    # Reuse the existing final consumer-spec catalog/Pod binding/Installer path.
    return live.seal(args, session_class=Session, catalog_context=catalog_context)


def activate(args):
    """Reuse one current session for final two CAS and the unchanged stock seal.

    Every guarded effect still rechecks live roots. Reopening this command only
    replays confirmed done steps; an uncertain intent is never resent.
    """
    session = Session(args)
    try:
        current_schema(session.plan)
        check(
            all(core._done(session.directory, session.plan, step) for step in core.ORDER[:3]),
            "PreparationCASIncomplete",
        )
        steps = [
            core.cas_step(session, session.directory, session.plan, step) for step in core.ORDER[3:]
        ]
        result = live.seal(args, session_class=lambda _: session, catalog_context=catalog_context)
        return dict(steps=steps, seal=result, GPU_or_accounting_acceptance=False)
    finally:
        session.close()


def catalog_view(session, original, snapshot, specs):
    """Derived GET-only context: immutable grants, same UIDs, declared CAS specs."""
    p = session.plan["current_plan"]
    check(
        original["subject"] == session.value["subject"]
        and original["core"]["scope_id"] == session.plan["scope_handoff"]["next_scope"]["scope_id"]
        and original["target"]["cluster_uid"] == p["cluster_uid"]
        and original["target"]["product_namespace"] == p["namespace"]
        and original["target"]["execution_namespace"] == p["execution_namespace"]["name"]
        and original["target"]["execution_namespace_uid"] == p["execution_namespace"]["uid"],
        "CatalogBoundaryChanged",
    )
    check(len(original["consumers"]) == len(specs) == 2, "CatalogCoverageChanged")
    view = copy.deepcopy(original)
    view["core"], view["scope_snapshot"] = copy.deepcopy(snapshot[0]), copy.deepcopy(list(snapshot))
    for pin, key, spec in zip(view["consumers"], ("api", "worker"), specs, strict=True):
        change = session.plan["changes"]["resume-" + key]
        check(
            pin["uid"] == change["uid"]
            and pin["path"]
            == f"/apis/apps/v1/namespaces/{p['namespace']}/deployments/{change['key'][2]}",
            "CatalogConsumerChanged",
        )
        pin["spec_sha256"] = digest(spec)
    view["sha256"] = digest({k: v for k, v in view.items() if k != "sha256"})
    return view


def catalog_context(session, args, original, *, current_consumers=False):
    """Rebind existing installed grants without CREATE/DELETE or history edits."""
    catalog = live.catalog
    catalog.verify(args)
    receipt = catalog.route._read(Path(args.directory) / catalog.RECEIPT)
    session.guard(session.plan)
    specs = []
    for key in ("api", "worker"):
        change = session.plan["changes"]["resume-" + key]
        if current_consumers:
            row = session.get(change["key"])
            check(row and row["metadata"]["uid"] == change["uid"], "CatalogConsumerChanged")
            specs.append(row["spec"])
        else:
            specs.append(change["desired"])
    snapshot = live.destinations.current_owner_snapshot(session.db, original["core"])
    view = catalog_view(session, original, snapshot, specs)
    api = catalog.api_for(args, view)
    session.stack.callback(api.close)

    def current():
        session.guard(session.plan)
        check(
            catalog.read_plan(Path(args.directory)) == original
            and not os.path.lexists(Path(args.directory) / catalog.REVOKED)
            and catalog.route._read(Path(args.directory) / catalog.RECEIPT) == receipt,
            "CatalogChanged",
        )
        catalog.verify(args)
        latest = live.destinations.current_owner_snapshot(session.db, original["core"])
        check(catalog_view(session, original, latest, specs) == view, "CatalogApprovalChanged")
        catalog.current(session.db, api, view)
        for body, pin in zip(original["objects"], receipt["grants"], strict=True):
            status, row = api.request("GET", pin["path"])
            check(
                status == 200 and catalog.owned(row, body, pin["uid"]) == pin["uid"],
                "CatalogGrantUIDChanged",
            )
        check(api.counts["POST"] == api.counts["DELETE"] == 0, "CatalogWriteDenied")
        session.guard(session.plan)

    current()
    return view, current


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="action", required=True)
    for name in ("prepare", "verify", "inputs", "step", "seal", "activate"):
        p = sub.add_parser(name)
        p.add_argument("--directory", type=Path, required=True)
        p.add_argument("--kubeconfig", type=Path, required=True)
        p.add_argument("--database-url-file", type=Path, required=True)
        if name == "prepare":
            source = p.add_mutually_exclusive_group(required=True)
            source.add_argument("--maintenance-directory", type=Path)
            source.add_argument("--partial-retirement-directory", type=Path)
            p.add_argument("--runtime-update", type=Path, required=True)
            p.add_argument("--successor-destinations-directory", type=Path)
            p.add_argument("--product-secret-uid", required=True)
        if name == "step":
            p.add_argument("--step", choices=core.ORDER, required=True)
        if name in {"prepare", "verify", "seal", "activate"}:
            p.add_argument("--catalog-directory", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = {
            "prepare": prepare,
            "verify": verify,
            "inputs": inputs,
            "step": step,
            "seal": seal,
            "activate": activate,
        }[args.action](args)
    except Exception as error:
        parser.error(type(error).__name__ + ": preserve original intent; no automatic resend")
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
