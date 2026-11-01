"""One managed CPU user-worker handoff; no GPU, key rotation or accounting.

Original CREATE + normal rollout custody, current gateway/scope/catalog and
kernel/CRI/own-role DB evidence. Uses the existing durable CAS journal core.
"""

from __future__ import annotations

import argparse
import base64
import copy
import hashlib
import ipaddress
import json
import select
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID, uuid4

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import psycopg  # noqa: E402
from gpu_platform_evidence import canonical, digest  # noqa: E402
from psycopg.conninfo import conninfo_to_dict, make_conninfo  # noqa: E402

from scripts import install_release_pilot_bundle as install  # noqa: E402
from scripts import pilot_cpu_consumer as cpu  # noqa: E402
from scripts import pilot_gateway_cpu as census  # noqa: E402
from scripts import pilot_gateway_recovery as core  # noqa: E402
from scripts import prepare_pilot_gateway_recovery as preparation  # noqa: E402
from scripts import run_pilot_gateway_recovery as live  # noqa: E402
from scripts import serving_catalog_scope_access as catalog  # noqa: E402
from scripts import update_release_pilot_runtime as runtime  # noqa: E402
from scripts.exact_artifact_files import read_private  # noqa: E402
from scripts.run_release_pilot_credential_operator import _directory  # noqa: E402
from scripts.verify_nri_s1_node_import import _access, _helper_evidence  # noqa: E402

CONTRACT = "gpu-platform-pilot-user-worker-handoff/v1"
MARKER = "gpu-platform.dev/user-worker-handoff"
PLAN = "handoff.private.json"
NAME = "gpu-platform-user-serving-worker"
SOURCES = {"consumer": Path(cpu.__file__), "census": Path(census.__file__)}


def check(value, code):
    if not value:
        raise ValueError("UserWorkerHandoff" + code)


def pin(path):
    path = Path(path)
    raw = read_private(path, maximum=core.MAX_PRIVATE)
    return dict(path=str(path), sha256=hashlib.sha256(raw).hexdigest())


def pinned(value):
    return preparation.private_json(value["path"], value["sha256"])


def build(original, target, address, helper, origin, generation):
    cpu.validate(target)
    check(str(UUID(generation)) == generation, "GenerationInvalid")
    key = install.object_key(original)
    check(
        key == ["Deployment", target["namespace"], NAME]
        and target["pod_name"].startswith(NAME + "-")
        and original["spec"]["replicas"] == 1
        and not original["metadata"].get("deletionTimestamp")
        and str(UUID(original["metadata"]["uid"])) == original["metadata"]["uid"]
        and str(ipaddress.IPv4Address(address)) == address,
        "CentralIdentityInvalid",
    )
    desired = copy.deepcopy(original["spec"])
    desired["replicas"] = 0
    value = dict(
        contract=CONTRACT,
        generation=generation,
        original=copy.deepcopy(original),
        target=copy.deepcopy(target),
        retired_address=address,
        helper=copy.deepcopy(helper),
        origin=copy.deepcopy(origin),
        code_sha256={k: hashlib.sha256(p.read_bytes()).hexdigest() for k, p in SOURCES.items()},
        changes=dict(
            pause=dict(
                key=key,
                uid=original["metadata"]["uid"],
                original=copy.deepcopy(original["spec"]),
                desired=desired,
            )
        ),
    )
    value["plan_sha256"] = digest(value)
    return value


def validate(value):
    expected = build(
        value["original"],
        value["target"],
        value["retired_address"],
        value["helper"],
        value["origin"],
        value["generation"],
    )
    check(value == expected, "PlanChanged")
    return value


def verify_closure(value, observation, sample):
    check(
        observation["contract"] == cpu.CONTRACT
        and observation["target"] == value["target"]
        and observation["physical_release_or_fence_authority"] is False
        and len(observation["complete_censuses"]) == 2
        and all(
            r["scanned"] > 0 and r["matching_CPU_processes"] == []
            for r in observation["complete_censuses"]
        ),
        "CPUConsumersRemain",
    )
    check(
        sample["verify_full_TLS"] is True
        and sample["read_only_transaction"] is True
        and sample["retired_address"] == value["retired_address"]
        and sample["other_sessions"] == []
        and sample["active_serving_commands"] == 0
        and sample["physical_release_or_fence_authority"] is False,
        "DatabaseConsumersRemain",
    )


def original_worker(g, origin):
    """Normal image-only rollout reconstructed from its original CREATE root."""
    before, receipt = pinned(origin["rollout_before"]), pinned(origin["rollout_receipt"])
    p = g.plan["current_plan"]
    ns = p["product_namespace"]["name"]
    check(
        receipt["contract"] == runtime.RECEIPT_CONTRACT
        and receipt["receipt_sha256"]
        == digest({k: v for k, v in receipt.items() if k != "receipt_sha256"})
        and receipt["cluster_uid"] == p["cluster_uid"]
        and receipt["namespace_uid"] == p["product_namespace"]["uid"]
        and receipt["node_uid"] == p["node"]["uid"]
        and receipt["image"] == p["image"]["reference"]
        and receipt["image_id"] == p["image"]["config_id"]
        and receipt["secret_non_release_values_preserved"] is True,
        "RolloutChanged",
    )
    rows = [
        o
        for objects in g.documents.values()
        for o in objects
        if install.object_key(o) == ["Deployment", ns, NAME]
    ]
    old = [o for o in before["deployments"] if install.object_key(o) == ["Deployment", ns, NAME]]
    proofs = [r for r in receipt["deployments"] if r["name"] == NAME]
    check(len(rows) == len(old) == len(proofs) == 1, "OriginalCoverageChanged")
    obj, original, proof = rows[0], old[0], proofs[0]
    entries = g.ph.rows("Created", install.object_key(obj))
    check(
        len(entries) == 1
        and entries[0]["body_sha256"] == digest(obj)
        and entries[0]["uid"] == original["metadata"]["uid"] == proof["deployment_uid"]
        and install.accepted(original, obj)
        and original["metadata"]["annotations"].get("gpu-platform.dev/fresh-install-session")
        == g.ph.session
        and original["metadata"]["annotations"].get("gpu-platform.dev/fresh-install-body")
        == digest(obj)
        and len(original["spec"]["template"]["spec"]["initContainers"])
        == len(obj["spec"]["template"]["spec"]["initContainers"]),
        "OriginalCreateChanged",
    )
    desired, _ = runtime.prepare_deployment(
        original,
        namespace=ns,
        name=NAME,
        deployment_uid=entries[0]["uid"],
        expected_current_image=before["expected_current_image"],
        desired_image=receipt["image"],
        desired_image_id=receipt["image_id"],
        release=receipt["release"],
        manifest_sha256=receipt["release_manifest_sha256"],
    )
    return desired


def gateway_ready(g, frame):
    p = g.plan["current_plan"]
    pods = g.remote.call(
        [
            "get",
            "pods",
            "-n",
            p["namespace"],
            "-l",
            live.gateway.CONTROL_LABEL + "=" + p["gateway_id"],
            "-o",
            "json",
        ]
    )["items"]
    sets = g.remote.call(["get", "replicasets", "-n", p["namespace"], "-o", "json"])["items"]
    check(core.fresh_activation(g.plan, pods, sets) == frame, "GatewayIncarnationChanged")
    check(
        all(
            all(s["ready"] and s["restartCount"] == 0 for s in pod["status"]["containerStatuses"])
            for pod in pods
        ),
        "GatewayNotReady",
    )
    worker = next(
        pod for pod in pods if pod["metadata"]["uid"] == frame["Pod_UIDs"]["user-serving-worker"]
    )
    # Ready alone is not worker startup evidence. No token/config content leaves it.
    source = """import json,os
from pathlib import Path
from gpu_platform.entrypoints.deployment_config import load
assert os.getuid()==10001
config=load(Path('/runtime/private/config.json'),'user-serving-worker')
assert config['serving_control_gateway']['binding']['gateway_id']==payload['gateway_id']
assert os.environ['POD_UID']==payload['pod_uid']
children=[]
for p in Path('/proc').iterdir():
 if not p.name.isdigit():continue
 try:args=(p/'cmdline').read_bytes().split(b'\\0')
 except (FileNotFoundError,PermissionError):continue
 if b'/usr/local/bin/gpu-platform-server' in args and b'user-serving-worker' in args:children.append(int(p.name))
assert len(children)==1
print(json.dumps(dict(pod_uid=payload['pod_uid'],server_children=1,own_role_only=config['database_role']=='user-serving-worker',credential_exported=False)))
"""
    answer = g.remote.call(
        [
            "exec",
            "-i",
            "-n",
            p["namespace"],
            worker["metadata"]["name"],
            "-c",
            "product",
            "--",
            "/usr/local/bin/python",
            "-I",
            "-B",
            "-c",
            'import json,sys;payload=json.load(sys.stdin);exec(compile(payload["code"],"<own-worker-readiness>","exec"))',
        ],
        canonical(dict(code=source, gateway_id=p["gateway_id"], pod_uid=worker["metadata"]["uid"])),
    )
    check(
        answer
        == dict(
            pod_uid=worker["metadata"]["uid"],
            server_children=1,
            own_role_only=True,
            credential_exported=False,
        ),
        "GatewayChildMissing",
    )
    return answer


class Session:
    def __init__(self, args):
        self.directory = _directory(Path(args.directory))
        self.value = validate(
            install.unique_json(read_private(self.directory / PLAN, maximum=core.MAX_PRIVATE))
        )
        o = self.value["origin"]
        self.g = live.Session(
            SimpleNamespace(
                directory=o["gateway_directory"],
                kubeconfig=args.kubeconfig,
                database_url_file=args.database_url_file,
            )
        )
        try:
            p = self.g.plan["current_plan"]
            check(
                all(
                    self.value["target"][k] == p["node"][field]
                    for k, field in (("node", "name"), ("node_uid", "uid"), ("boot_id", "boot_id"))
                )
                and self.value["target"]["namespace"] == p["product_namespace"]["name"]
                and self.value["target"]["runtime_image_id"] == p["image"]["config_id"],
                "GatewayCentralIdentityMismatch",
            )
            self.output_current = self.g.stack.enter_context(core.journal_guard(self.directory))
            self.cat = live.current_catalog(
                self.g,
                SimpleNamespace(
                    directory=Path(o["catalog_directory"]), kubeconfig=Path(args.kubeconfig)
                ),
                catalog.read_plan(Path(o["catalog_directory"])),
            )
            self.frame = pinned(o["activation_frame"])
            self.ah, self.ac = self.g.stack.enter_context(
                preparation.original_history(
                    Path(o["gateway_directory"]) / "activation-history",
                    o["activation_history_sha256"],
                )
            )
            check(
                self.ah.header["activation_sha256"] == digest(self.frame)
                and len([e for e in self.ah.events if e["type"] == "Created"]) == 2,
                "ActivationHistoryChanged",
            )
            self.watcher = None
            self.connection = None
            self.guard(self.value)
        except BaseException:
            self.g.close()
            raise

    def close(self):
        if self.watcher is not None:
            if self.watcher.poll() is None:
                self.watcher.terminate()
                try:
                    self.watcher.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    self.watcher.kill()
                    self.watcher.wait(timeout=5)
            self.watcher.stdout.close()
        self.g.close()

    def guard(self, value):
        self.output_current()
        check(
            install.unique_json(read_private(self.directory / PLAN, maximum=core.MAX_PRIVATE))
            == self.value
            == value,
            "InputsChanged",
        )
        validate(value)
        o = value["origin"]
        for name in (
            "gateway_plan",
            "gateway_context",
            "gateway_sealed",
            "catalog_plan",
            "catalog_receipt",
        ):
            pinned(o[name])
        self.g.guard(self.g.plan)
        self.cat()
        self.ac()
        check(pinned(o["activation_frame"]) == self.frame, "ActivationChanged")
        for pin_row in pinned(o["gateway_sealed"])["resources"]:
            records = self.ah.rows("Created", pin_row["key"])
            obj = self.g.remote.get(pin_row["key"])
            expected = next(
                row for row in self.frame["documents"] if install.object_key(row) == pin_row["key"]
            )
            check(
                len(records) == 1
                and records[0]["uid"] == pin_row["uid"] == obj["metadata"]["uid"]
                and records[0]["body_sha256"] == digest(expected),
                "ConfigurationCreateChanged",
            )
            annotated = copy.deepcopy(expected)
            annotated["metadata"].setdefault("annotations", {}).update(
                {
                    "gpu-platform.dev/fresh-install-session": self.ah.session,
                    "gpu-platform.dev/fresh-install-body": digest(expected),
                }
            )
            check(install.accepted(obj, annotated), "ConfigurationChanged")
        self.ready = gateway_ready(self.g, self.frame)
        desired = original_worker(self.g, o)
        check(
            desired["spec"] == value["original"]["spec"]
            and desired["metadata"]["uid"] == value["original"]["metadata"]["uid"],
            "OriginalRolloutChanged",
        )
        row = self.get(value["changes"]["pause"]["key"])
        check(
            row
            and row["metadata"]["uid"] == desired["metadata"]["uid"]
            and not row["metadata"].get("deletionTimestamp"),
            "CentralChanged",
        )
        expected_markers = desired["metadata"]["annotations"]
        check(
            all(
                row["metadata"].get("annotations", {}).get(k) == expected_markers[k]
                for k in (
                    "gpu-platform.dev/fresh-install-session",
                    "gpu-platform.dev/fresh-install-body",
                )
            ),
            "CentralCreateMarkerChanged",
        )
        check(
            row["spec"] == desired["spec"]
            or core.cas_desired(row, value, value["changes"]["pause"], marker=MARKER),
            "CentralSpecChanged",
        )
        self.helper = self.g.remote.call(
            ["get", "pod", value["helper"]["name"], "-n", "gpu-operator", "-o", "json"]
        )
        check(
            self.helper["spec"].get("hostPID") is True
            and _helper_evidence(
                self.helper, dict(node=value["target"]["node"]), allow_missing_type_meta=True
            )
            == value["helper"]["evidence"],
            "HelperChanged",
        )
        self.output_current()

    def get(self, key):
        return self.g.remote.get(key)

    def _replace(self, request, dry):
        self.guard(self.value)
        change = self.value["changes"]["pause"]
        check(
            install.object_key(request) == change["key"]
            and request["metadata"]["uid"] == change["uid"]
            and request["spec"] == change["desired"],
            "ReplaceDenied",
        )
        _access(
            self.g.fd,
            self.g.target,
            subprocess.run,
            verb="update",
            resource="deployments",
            namespace=change["key"][1],
            expected_subject=self.g.value["subject"],
        )
        if not dry:
            check(self.watcher is not None and self.watcher.poll() is None, "WatcherNotLive")
            self.current_target()
            check(self.sample()["active_serving_commands"] == 0, "ActiveCommandsRemain")
        self.guard(self.value)
        row = self.g.remote.call(
            [
                "replace",
                "--validate=strict",
                "-o",
                "json",
                "-f",
                "-",
                *(["--dry-run=server"] if dry else []),
            ],
            canonical(request),
        )
        check(
            row["metadata"]["uid"] == change["uid"] and row["spec"] == change["desired"],
            "ReplaceResponseChanged",
        )
        return row

    def dry_run(self, request):
        return self._replace(request, True)

    def replace(self, request):
        return self._replace(request, False)

    def current_target(self):
        target = self.value["target"]
        pods = self.g.remote.call(
            [
                "get",
                "pods",
                "-n",
                target["namespace"],
                "-l",
                "app.kubernetes.io/component=user-serving-worker",
                "-o",
                "json",
            ]
        )["items"]
        check(len(pods) == 1, "CentralPodSetChanged")
        node = self.g.remote.get(["Node", "", target["node"]])
        check(cpu.capture(pods[0], node, target["runtime_image_id"]) == target, "CentralPodChanged")
        ref = preparation.controller_ref(pods[0], "ReplicaSet")
        rs = self.g.remote.call(
            ["get", "replicaset", ref["name"], "-n", target["namespace"], "-o", "json"]
        )
        preparation.match_owner(pods[0], rs, "ReplicaSet")
        preparation.match_owner(rs, self.get(self.value["changes"]["pause"]["key"]), "Deployment")
        return pods[0]

    def helper_args(self):
        return [
            *live.gateway.install._base(self.g.fd, self.g.target),
            "exec",
            "-i",
            "-n",
            "gpu-operator",
            self.value["helper"]["name"],
            "-c",
            "nvidia-container-toolkit-ctr",
            "--",
            "chroot",
            "/host",
            "/usr/bin/python3",
            "-I",
            "-B",
            "-c",
        ]

    def arm(self):
        self.guard(self.value)
        self.current_target()
        before = self.sample()
        check(before["active_serving_commands"] == 0, "ActiveCommandsRemain")
        core.save_once(self.directory, "prepause-DB-" + uuid4().hex + ".json", before)
        code = SOURCES["consumer"].read_text()
        bootstrap = 'import json,sys;v=json.load(sys.stdin);s={"__name__":"public_CPU_watch"};exec(compile(v["code"],"<public-CPU-watch>","exec"),s);s["native_watch"](v["target"],host_root="/")'
        error = self.g.stack.enter_context(
            (self.directory / ("watch-" + uuid4().hex + ".stderr")).open("xb")
        )
        self.watcher = subprocess.Popen(
            self.helper_args() + [bootstrap],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=error,
            pass_fds=(self.g.fd,),
        )
        assert self.watcher.stdin is not None and self.watcher.stdout is not None
        self.watcher.stdin.write(canonical(dict(code=code, target=self.value["target"])))
        self.watcher.stdin.close()
        ready, _, _ = select.select([self.watcher.stdout], [], [], 25)
        check(ready and self.watcher.poll() is None, "WatcherArmUnavailable")
        armed = install.unique_json(self.watcher.stdout.readline())
        check(
            armed["phase"] == "armed" and armed["target"] == self.value["target"],
            "WatcherTargetChanged",
        )
        core.save_once(self.directory, "CPU-armed.json", armed)

    def sample(self):
        values = conninfo_to_dict(self.g.db.db.dsn)
        original = conninfo_to_dict(
            base64.b64decode(
                self.g.plan["parent"]["role_inputs"]["user-serving-worker"][
                    "user-serving-worker.dsn"
                ]
            ).decode()
        )
        check(original["user"] == "gp_user_serving_worker", "DatabaseRoleChanged")
        if self.connection is None:
            original.update(
                {k: values[k] for k in ("host", "hostaddr", "port", "sslmode", "sslrootcert")}
            )
            self.connection = self.g.stack.enter_context(
                psycopg.connect(make_conninfo(**original), autocommit=True, connect_timeout=3)
            )
        return cpu.serving_sample(
            self.connection,
            original["user"],
            values["host"],
            values["sslrootcert"],
            self.g.plan["parent"]["plan"]["database"]["ca_sha256"],
            self.value["retired_address"],
        )

    def finish_watch(self):
        if self.watcher is None:
            return
        ready, _, _ = select.select([self.watcher.stdout], [], [], 110)
        check(ready, "WatcherExitUnavailable")
        exited = install.unique_json(self.watcher.stdout.readline())
        cpu.verify_exit(
            self.value["target"],
            install.unique_json(
                read_private(self.directory / "CPU-armed.json", maximum=core.MAX_PRIVATE)
            ),
            exited,
        )
        check(self.watcher.wait(timeout=10) == 0, "WatcherFailed")
        core.save_once(self.directory, "CPU-exited.json", exited)

    def verify(self):
        self.guard(self.value)
        row = self.get(self.value["changes"]["pause"]["key"])
        check(
            core.cas_done(self.directory, self.value, "pause", contract=CONTRACT)
            and core.cas_desired(row, self.value, self.value["changes"]["pause"], marker=MARKER),
            "PauseIncomplete",
        )
        target = self.value["target"]
        deadline = time.monotonic() + 40
        while True:
            pods = self.g.remote.call(
                [
                    "get",
                    "pods",
                    "-n",
                    target["namespace"],
                    "-l",
                    "app.kubernetes.io/component=user-serving-worker",
                    "-o",
                    "json",
                ]
            )["items"]
            if not pods and row["status"].get("replicas", 0) == 0:
                break
            check(time.monotonic() < deadline, "CentralPodsRemain")
            time.sleep(1)
            row = self.get(self.value["changes"]["pause"]["key"])
        bootstrap = 'import json,sys;from pathlib import Path;v=json.load(sys.stdin);a={"__name__":"CPU_consumer"};b={"__name__":"CPU_census"};exec(compile(v["consumer"],"<public-CPU-consumer>","exec"),a);exec(compile(v["census"],"<public-CPU-census>","exec"),b);print(json.dumps(a["retired_census"](v["target"],visibility=b["visibility"],ready=b["runtime_ready"],census=b["census"],boot=lambda:Path("/proc/sys/kernel/random/boot_id").read_text().strip())),flush=True)'
        observation = self.g.remote.call(
            self.helper_args()[len(live.gateway.install._base(self.g.fd, self.g.target)) :]
            + [bootstrap],
            canonical(
                dict(
                    consumer=SOURCES["consumer"].read_text(),
                    census=SOURCES["census"].read_text(),
                    target=target,
                )
            ),
        )
        sample = self.sample()
        verify_closure(self.value, observation, sample)
        self.guard(self.value)
        proof = dict(
            CPU=observation,
            DB=sample,
            gateway=self.ready,
            physical_release_or_fence_authority=False,
        )
        core.save_once(self.directory, "verification-" + uuid4().hex + ".json", proof)
        result = dict(
            contract=CONTRACT,
            plan_sha256=self.value["plan_sha256"],
            central_deployment_UID=row["metadata"]["uid"],
            central_replicas=0,
            managed_gateway_user_consumers=1,
            original_Pod_CPU_and_DB_exit_verified=True,
            physical_GPU_release_fence_or_accounting_authority=False,
        )
        core.save_once(self.directory, "handoff-complete.json", result)
        return result


def prepare(args):
    directory = _directory(Path(args.directory))
    g = live.Session(
        SimpleNamespace(
            directory=args.gateway_directory,
            kubeconfig=args.kubeconfig,
            database_url_file=args.database_url_file,
        )
    )
    try:
        origin = dict(
            gateway_directory=str(_directory(Path(args.gateway_directory))),
            catalog_directory=str(Path(args.catalog_directory)),
            rollout_before=dict(path=args.rollout_before, sha256=args.rollout_before_sha256),
            rollout_receipt=dict(path=args.rollout_receipt, sha256=args.rollout_receipt_sha256),
        )
        for name, relative in (
            ("gateway_plan", "recovery-plan.json"),
            ("gateway_context", live.CONTEXT),
            ("gateway_sealed", "sealed.json"),
            ("activation_frame", "activation.private.json"),
        ):
            origin[name] = pin(Path(args.gateway_directory) / relative)
        origin["activation_history_sha256"] = hashlib.sha256(
            read_private(
                Path(args.gateway_directory) / "activation-history/install-history.sqlite",
                maximum=core.MAX_PRIVATE,
            )
        ).hexdigest()
        origin["catalog_plan"] = pin(Path(args.catalog_directory) / catalog.PLAN)
        origin["catalog_receipt"] = pin(Path(args.catalog_directory) / catalog.RECEIPT)
        current = live.current_catalog(
            g,
            SimpleNamespace(
                directory=Path(args.catalog_directory), kubeconfig=Path(args.kubeconfig)
            ),
            catalog.read_plan(Path(args.catalog_directory)),
        )
        gateway_ready(g, pinned(origin["activation_frame"]))
        expected = original_worker(g, origin)
        row = g.remote.get(install.object_key(expected))
        check(
            row["metadata"]["uid"] == expected["metadata"]["uid"]
            and row["spec"] == expected["spec"],
            "CentralChanged",
        )
        ns = g.plan["current_plan"]["product_namespace"]["name"]
        pods = g.remote.call(
            [
                "get",
                "pods",
                "-n",
                ns,
                "-l",
                "app.kubernetes.io/component=user-serving-worker",
                "-o",
                "json",
            ]
        )["items"]
        check(len(pods) == 1, "CentralPodSetChanged")
        pod = pods[0]
        ref = preparation.controller_ref(pod, "ReplicaSet")
        rs = g.remote.call(["get", "replicaset", ref["name"], "-n", ns, "-o", "json"])
        preparation.match_owner(pod, rs, "ReplicaSet")
        preparation.match_owner(rs, row, "Deployment")
        check(
            preparation._contains_expected(pod["spec"], row["spec"]["template"]["spec"]),
            "CentralTemplateChanged",
        )
        node = g.remote.get(["Node", "", g.plan["current_plan"]["node"]["name"]])
        target = cpu.capture(pod, node, g.plan["current_plan"]["image"]["config_id"])
        helpers = g.remote.call(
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
        helpers = [h for h in helpers if h["spec"].get("nodeName") == target["node"]]
        check(len(helpers) == 1 and helpers[0]["spec"].get("hostPID") is True, "HelperMissing")
        helper = dict(
            name=helpers[0]["metadata"]["name"],
            evidence=_helper_evidence(
                helpers[0], dict(node=target["node"]), allow_missing_type_meta=True
            ),
        )
        value = build(row, target, pod["status"]["podIP"], helper, origin, str(uuid4()))
        g.guard(g.plan)
        current()
        check(g.remote.get(install.object_key(row)) == row, "CentralReadChanged")
        with core.journal_guard(directory), core._lock(directory):
            core.save_once(directory, PLAN, value)
        return dict(
            contract=CONTRACT,
            plan_sha256=value["plan_sha256"],
            resource_writes=0,
            physical_GPU_release_fence_or_accounting_authority=False,
        )
    finally:
        g.close()


def run(args):
    session = Session(args)
    try:
        if args.command == "pause":
            result = core.guarded_cas_step(
                session,
                session.directory,
                session.value,
                "pause",
                order=("pause",),
                contract=CONTRACT,
                marker=MARKER,
                before_intent=session.arm,
            )
            session.finish_watch()
            return dict(**result, **session.verify())
        with core._lock(session.directory):
            return session.verify()
    finally:
        session.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for action in ("prepare", "pause", "verify"):
        command = sub.add_parser(action)
        for name in ("directory", "kubeconfig", "database-url-file"):
            command.add_argument("--" + name, required=True)
        if action == "prepare":
            for name in (
                "gateway-directory",
                "catalog-directory",
                "rollout-before",
                "rollout-before-sha256",
                "rollout-receipt",
                "rollout-receipt-sha256",
            ):
                command.add_argument("--" + name, required=True)
    args = parser.parse_args(argv)
    try:
        print(
            json.dumps(prepare(args) if args.command == "prepare" else run(args), sort_keys=True),
            flush=True,
        )
    except Exception as error:
        print(
            type(error).__name__
            + ": user-worker handoff failed; retain intent; no automatic resend",
            file=sys.stderr,
        )
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
