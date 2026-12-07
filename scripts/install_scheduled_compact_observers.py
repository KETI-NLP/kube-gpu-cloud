"""Consume the controller's sealed pair on the management volume and install its two observers.

Run on the installer side with the mounted evidence directory and its own kubeconfig.
The approval supplies the workspace, attempt, expiry, product destination and the two
nodes' reviewed renderer inputs. Only the generated source and ingestion credentials
come from the pair. Helm receives public Pod/NetworkPolicy specs and accepted stage UIDs.
"""

import argparse
import base64
import fcntl
import hashlib
import json
import os
import subprocess
import time
from contextlib import ExitStack
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import UUID

from gpu_platform_agent.nri_prospective_registration import current_scheduled_lws_snapshot
from gpu_platform_agent.nri_s1_pilot_transport import PilotKubernetesHTTPS, PilotTLSConfig
from gpu_platform_evidence import canonical, digest

from scripts import nri_s1_live_session_lifecycle as lifecycle
from scripts import render_nri_s1_live_session as renderer
from scripts.release_pilot_kubernetes_bundle import _write_new
from scripts.runtime_compact_observer import compact_plan, helm_session_values
from scripts.runtime_dra_selection import verify_ancestry
from scripts.runtime_evidence_directory import directory_pin
from scripts.runtime_scheduled_observer_factory import private_json


def require(value, reason):
    if not value:
        raise ValueError(reason)


def uuid(value):
    require(str(UUID(value)) == value, "InvalidInstallationUID")
    return value


def record(path, value):
    _write_new(path, canonical(value), 0o600)
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def verified_scope(get, binding, approval):
    ns = binding["namespace"]
    group = binding["group"]
    require(
        ns == approval["workspace"] and group["attempt_id"] == approval["attempt_id"],
        "InstallationScopeChanged",
    )
    namespace = get("/api/v1/namespaces/" + ns["name"])
    require(
        namespace["metadata"]["annotations"]["gpu-platform.dev/serving-scope"]
        == approval["scope_id"],
        "InstallationWorkspaceChanged",
    )
    lws = get(
        f"/apis/leaderworkerset.x-k8s.io/v1/namespaces/{ns['name']}/leaderworkersets/{group['lws_name']}"
    )
    pods = [get(f"/api/v1/namespaces/{ns['name']}/pods/{p['name']}") for p in binding["pods"]]
    for pod in pods:
        verify_ancestry(get, pod, ns["name"], lws)
    node = get("/api/v1/nodes/" + binding["node"]["name"])
    observed = current_scheduled_lws_snapshot(
        cluster_uid=approval["cluster_uid"],
        group_state="Submitted",
        expected_namespace=ns,
        expected_group=group,
        expected_pods=binding["pods"],
        expected_manifest_sha256=binding["manifest_sha256"],
        expected_node=binding["node"],
        namespace=namespace,
        lws=lws,
        pods=pods,
        node=node,
    )
    keys = (
        "cluster_uid",
        "namespace",
        "group",
        "pods",
        "manifest_sha256",
        "node",
        "observation_phase",
        "historical_coverage",
    )
    require(all(observed[key] == binding[key] for key in keys), "InstallationBindingChanged")


def ensure_created(directory, leaf, item, api, subject, current, create, *, delegated=False):
    """Claim the name once. A lost response can adopt only this intent's unique marker."""
    from uuid import uuid4

    path = directory / (leaf + "-intent.json")
    receipt = directory / (leaf + "-uid.json")
    obj = json.loads(canonical(item))
    meta = obj["metadata"]
    if not path.exists():
        current()
        require(lifecycle._get_optional(api, obj) is None, "InstallationNameOccupied")
        record(path, {"marker": str(uuid4())})
        fresh = True
    else:
        fresh = False
    marker = uuid(private_json(path)["marker"])
    meta.setdefault("labels", {})["gpu-platform.dev/install-intent"] = marker
    actual = lifecycle._get_optional(api, obj)
    if actual is None:
        require(fresh and not receipt.exists(), "InstallationCreateOutcomeUnknown")
        current()
        if not delegated:
            lifecycle._authority(api, subject, verb="create", item=obj)
        create(obj)
        actual = api.request("GET", lifecycle._path(obj))
    pin = lifecycle._safe_response(obj, actual)["uid"]
    if receipt.exists():
        require(private_json(receipt) == {"uid": pin, "marker": marker}, "InstallationUIDChanged")
    else:
        record(receipt, {"uid": pin, "marker": marker})
    return pin


class NodeInstall:
    def __init__(self, root, uid, approval, index, api_factory, state, subject):
        directory_pin(root)
        options = private_json(root / "compact-options.json")
        pins = approval["nodes"][uid]
        fixed = {
            "target_file",
            "host_impact_file",
            "image_id",
            "image_ref",
            "api_server",
            "api_ca_sha256",
        }
        if "host_inputs_sha" in pins:
            fixed.add("host_inputs_sha")
        require(set(pins) == fixed, "InstallerNodeInputsInvalid")
        # The independently supplied input files can be mounted at different paths.
        for key in fixed - {"target_file", "host_impact_file"}:
            require(options[key] == pins[key], "InstallerNodeInputsChanged")
        options = dict(
            **pins,
            source_directory=root / "source",
            attempt_id=uuid(options["attempt_id"]),
            capture_budget_seconds=options["capture_budget_seconds"],
            identity_profile=renderer.NODE_SCOPED_IDENTITY,
            stage_termination_receipt=True,
        )
        product = approval["product"]
        self.product_uid = uuid(product["namespace_uid"])
        destination = dict(**product, token_file=root / "source.token")
        self.items = compact_plan(options, destination)
        stored = private_json(root / "compact-stage.json")
        require(
            stored == dict(apiVersion="v1", kind="List", items=self.items[:-1]),
            "CompactStagePlanChanged",
        )
        self.binding = private_json(root / "source/binding.json")
        registered = private_json(root / "source/registration.json")
        reg = registered["registration"]
        require(
            reg["source_id"] == index["sources"][uid]
            and self.binding["node"]["uid"] == uid
            and self.binding["cluster_uid"] == approval["cluster_uid"]
            and all(
                self.binding["group"][k] == index[k] for k in ("attempt_id", "group_id", "lws_uid")
            )
            and private_json(root / "registration-response.json")
            == {
                "source_id": reg["source_id"],
                "epoch": reg["epoch"],
                "revision": 1,
                "registration_digest": digest(registered),
                "revoked": False,
            },
            "UnconfirmedInstallationSource",
        )
        self.directory = state / uid
        self.directory.mkdir(mode=0o700, exist_ok=True)
        directory_pin(self.directory)
        # This journal is owned by the installer; the controller's original is kept.
        plan = self.directory / "stage-plan"
        if not plan.exists():
            renderer.render_plan(plan, **options)
        self.journal = lifecycle.LiveSessionLifecycleJournal(self.directory, plan, options, subject)
        try:
            self.api = api_factory(self.journal.target)
            lifecycle.verify_transport_target(
                self.api, self.journal.target, self.journal.expected_runtime
            )
        except BaseException:
            self.journal.close()
            raise
        self.subject = subject
        self.name = "gp-observe-" + uuid(reg["source_id"]).replace("-", "")
        self.release_namespace = self.items[-1]["metadata"]["namespace"]
        self.external_session = approval.get("workload_only") is True
        self.release_values = {}
        if "binding_slot" in approval:
            workspace = approval["workspace"]
            observer_namespace = approval["binding_slot"]["namespace"]
            require(
                observer_namespace == self.release_namespace
                and workspace["name"] != observer_namespace,
                "InstallerClusterChanged",
            )
            self.release_namespace = workspace["name"]
            self.release_values["releaseWorkspace"] = {
                "uid": workspace["uid"],
                "scopeID": approval["scope_id"],
                "observerNamespace": observer_namespace,
            }

    def advance(self, current, install, release_status, approval_writer=None):
        j = self.journal
        s = j.snapshot()
        require(
            not s["unknown_delete_outcome"] and not s["unknown_create_outcome"],
            "OriginalStageOutcomeUncertain",
        )
        if s["unconfirmed_create_current"]:
            # Reconcile only an original recorded create response, with its Kubernetes UID.
            lifecycle.reconcile_create_response(
                self.api, j, expected_subject=self.subject, expected_event_head=s["event_head"]
            )
            return False
        if len(s["created"]) < 6:
            delegated = approval_writer is not None and len(s["created"]) == lifecycle.STAGE_INDEX
            lifecycle.create_next_object(
                self.api,
                j,
                expected_subject=self.subject,
                expected_event_head=s["event_head"],
                submit_stage=(lambda obj: approval_writer.publish(obj, None, current))
                if delegated
                else None,
            )
            return False
        if not s["stage_accepted"]:
            require(not s["stage_terminal"], "OriginalStageRejected")
            lifecycle.observe_stage(
                self.api, j, expected_subject=self.subject, expected_event_head=s["event_head"]
            )
            return False
        values = helm_session_values(j, self.items)
        secret, *policies = self.items[6:-1]
        require(
            secret["kind"] == "Secret"
            and secret["immutable"]
            and [p["kind"] for p in policies] == ["NetworkPolicy", "NetworkPolicy"],
            "CompactPublisherInputsChanged",
        )
        ensure_created(
            self.directory,
            "publisher-secret",
            secret,
            self.api,
            self.subject,
            current,
            lambda obj: self.api.request("POST", lifecycle._collection_path(obj), obj),
        )

        # Helm never receives the signing key or publisher token. The API validates the
        # stage Job, its child, the node boot and the observer account during rendering.
        def launch(pod):
            install(
                self.name,
                self.release_namespace,
                dict(
                    values,
                    session=pod,
                    policies=policies,
                    **({"externalSession": True} if approval_writer else {}),
                    productNamespaceUID=self.product_uid,
                    **self.release_values,
                ),
            )

            if approval_writer:
                approval_writer.publish(pod, values["stage"], current)

        ensure_created(
            self.directory,
            "observer",
            values["session"],
            self.api,
            self.subject,
            current,
            launch,
            delegated=approval_writer is not None,
        )
        self.verify_release(release_status)
        return True

    def verify_release(self, release_status):
        pod = self.items[-1]
        namespace = self.release_namespace
        require(release_status(self.name, namespace) == "deployed", "ObserverHelmReleaseIncomplete")
        pins = {}
        for obj in [pod, *self.items[7:-1]]:
            actual = self.api.request("GET", lifecycle._path(obj))
            pin = lifecycle._safe_response(obj, actual)
            annotations = actual["metadata"].get("annotations", {})
            if self.external_session and obj["kind"] == "Pod":
                review = self.api.request(
                    "GET",
                    f"/api/v1/namespaces/{obj['metadata']['namespace']}/podtemplates/gp-approved-{self.name.removeprefix('gp-observe-')}-session",
                )
                require(
                    annotations.get("gpu-platform.dev/meter-approval") == review["metadata"]["uid"],
                    "MeteringApprovalChanged",
                )
            else:
                require(
                    annotations.get("meta.helm.sh/release-name") == self.name
                    and annotations.get("meta.helm.sh/release-namespace") == namespace,
                    "ObserverHelmOwnerChanged",
                )
            if obj["kind"] == "Pod":
                receipt = private_json(self.directory / "observer-uid.json")
                require(
                    receipt["uid"] == pin["uid"]
                    and actual["metadata"]["labels"].get("gpu-platform.dev/install-intent")
                    == receipt["marker"],
                    "InstallationUIDChanged",
                )
            pins[lifecycle._path(obj)] = pin["uid"]
        secret = self.items[6]
        actual = self.api.request("GET", lifecycle._path(secret))
        receipt = private_json(self.directory / "publisher-secret-uid.json")
        require(
            lifecycle._safe_response(secret, actual)["uid"] == receipt["uid"]
            and actual["metadata"]["labels"].get("gpu-platform.dev/install-intent")
            == receipt["marker"],
            "InstallationUIDChanged",
        )
        return pins


def run_pair(
    pair,
    approval,
    state,
    api_factory,
    subject,
    install,
    release_status,
    *,
    clock=lambda: datetime.now(UTC),
    pause=time.sleep,
    approval_writer=None,
):
    require(
        (approval.get("workload_only") is True) == (approval_writer is not None),
        "InstallerModeChanged",
    )
    deadline = datetime.fromisoformat(approval["expires_at"])

    def in_window():
        require(clock() < deadline, "CompactInstallWindowExpired")

    # Serialize workers for this approval; separate state directories still cannot adopt
    # another worker's objects because the lifecycle rejects occupied names.
    state.mkdir(mode=0o700, parents=False, exist_ok=True)
    directory_pin(state)
    with ExitStack() as stack:
        lock = stack.enter_context((state / "install.lock").open("a"))
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        while not (pair / "compact-pair.json").exists():
            in_window()
            pause(1)
        directory_pin(pair)
        index = private_json(pair / "compact-pair.json")
        require(
            uuid(index["attempt_id"]) == approval["attempt_id"]
            and len(index["sources"]) == len(set(index["sources"].values())) == 2
            and index["sources"].keys() == approval["nodes"].keys(),
            "CompactPairChanged",
        )
        if "submitted_group" in approval:
            require(
                all(
                    index[k] == approval["submitted_group"][k]
                    for k in ("attempt_id", "group_id", "lws_uid")
                ),
                "SubmittedObserverGroupChanged",
            )
        nodes = []
        for uid in sorted(index["sources"]):
            node = NodeInstall(pair / uuid(uid), uid, approval, index, api_factory, state, subject)
            stack.callback(node.journal.close)
            nodes.append(node)
        first, second = (n.binding for n in nodes)
        require(
            all(first[k] == second[k] for k in ("group", "pods", "namespace", "manifest_sha256")),
            "CompactPairGraphChanged",
        )

        def current():
            in_window()
            require(private_json(pair / "compact-pair.json") == index, "CompactPairChanged")
            for n in nodes:
                verified_scope(
                    lambda path, api=n.api: api.request("GET", path), n.binding, approval
                )

        completion = state / "installed-pair.json"

        def receipt():
            return dict(
                index_digest=digest(index),
                approval_digest=digest(approval),
                objects={n.name: n.verify_release(release_status) for n in nodes},
            )

        result = dict(
            group_id=index["group_id"],
            lws_uid=index["lws_uid"],
            releases=sorted(n.name for n in nodes),
        )
        if completion.exists():
            require(private_json(completion) == receipt(), "InstalledPairChanged")
            return result
        done = set()
        while len(done) < len(nodes):
            for node in nodes:
                if node.name not in done:
                    current()
                    if node.advance(current, install, release_status, approval_writer):
                        done.add(node.name)
            if len(done) < len(nodes):
                pause(1)
        record(completion, receipt())
        return result


def wait_for_approved_group(
    approval, api_factory, *, clock=lambda: datetime.now(UTC), pause=time.sleep, standby_only=False
):
    from scripts.runtime_observer_group_binding import read_slot

    slot = approval["binding_slot"]
    require(
        "attempt_id" not in approval and len(approval["nodes"]) == 2, "InvalidPendingInstallation"
    )
    for node, inputs in approval["nodes"].items():
        target = renderer.load_target(inputs["target_file"])
        require(
            target["node_uid"] == node
            and target["cluster_uid"] == approval["cluster_uid"]
            and target["system_namespace"] == slot["namespace"]
            and target["trial_namespace_uid"] == approval["workspace"]["uid"],
            "InstallerClusterChanged",
        )
        api = api_factory(target)
        lifecycle.verify_transport_target(api, target, slot["expected_runtime"])
    subject = approval["installer_subject"]
    # The installer may read the decision, but only the operator can seal it.
    name = "gp-observer-bind-" + uuid(slot["s1_uid"])
    review = "gp-installer-review-" + slot["s1_uid"]
    for verb, target_name in (
        ("create", None),
        ("deletecollection", None),
        *((verb, entry) for entry in (name, review) for verb in ("patch", "update", "delete")),
    ):
        attrs = {
            "group": "",
            "namespace": slot["namespace"],
            "verb": verb,
            "resource": "configmaps",
        }
        if target_name is not None:
            attrs["name"] = target_name
        reply = api.request(
            "POST",
            lifecycle.SELF_SUBJECT_ACCESS_REVIEW,
            {
                "apiVersion": "authorization.k8s.io/v1",
                "kind": "SelfSubjectAccessReview",
                "spec": {"resourceAttributes": attrs},
            },
        )
        status = reply["status"]
        require(
            status["allowed"] is False and not status.get("evaluationError"),
            "InstallerCanChangeDecision",
        )
    support_resources = (
        ("", "secrets", slot["namespace"]),
        ("", "serviceaccounts", slot["namespace"]),
        ("rbac.authorization.k8s.io", "clusterroles", None),
        ("rbac.authorization.k8s.io", "clusterrolebindings", None),
        ("networking.k8s.io", "networkpolicies", slot["namespace"]),
        ("networking.k8s.io", "networkpolicies", approval["product"]["namespace"]),
    )
    workload_resources = (("", "pods", slot["namespace"]), ("batch", "jobs", slot["namespace"]))
    if approval.get("workload_only") is True:
        for group, resource, namespace in (
            *support_resources,
            ("", "podtemplates", slot["namespace"]),
        ):
            attrs = dict(group=group, resource=resource, verb="create")
            if namespace:
                attrs["namespace"] = namespace
            reply = api.request(
                "POST",
                lifecycle.SELF_SUBJECT_ACCESS_REVIEW,
                {
                    "apiVersion": "authorization.k8s.io/v1",
                    "kind": "SelfSubjectAccessReview",
                    "spec": {"resourceAttributes": attrs},
                },
            )
            require(
                reply["status"]["allowed"] is False and not reply["status"].get("evaluationError"),
                "InstallerCanApproveWorkloads",
            )
        required_resources = workload_resources
    else:
        required_resources = (*workload_resources, *support_resources)
    for group, resource, namespace in required_resources:
        lifecycle._authority(
            api, subject, verb="create", resource=(group, resource), namespace=namespace
        )

    def get(path):
        return api.request("GET", path)

    first = True
    while clock() < datetime.fromisoformat(approval["expires_at"]):
        obj, group = read_slot(get, approval)
        if group is not None:
            require(not standby_only, "ObserverGroupAlreadySubmitted")
            return dict(approval, attempt_id=group["attempt_id"], submitted_group=group)
        if first:
            print(
                json.dumps(
                    {
                        "state": "AwaitingSubmittedGroup",
                        "slot_uid": obj["metadata"]["uid"],
                        "s1_uid": slot["s1_uid"],
                        "s1_digest": slot["result_sha256"],
                    }
                ),
                flush=True,
            )
            first = False
        if standby_only:
            return None
        pause(1)
    raise ValueError("CompactInstallWindowExpired")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for opt in ("pair-directory", "approval", "state-directory"):
        parser.add_argument("--" + opt, required=True, type=Path)
    access = parser.add_mutually_exclusive_group(required=True)
    access.add_argument("--kubeconfig", type=Path)
    access.add_argument(
        "--projected-identity", type=Path, help="private installer service account projection"
    )
    parser.add_argument("--helm", default="helm")
    parser.add_argument("--pre-reservation-check", action="store_true")
    parser.add_argument(
        "--manage-workloads",
        metavar="SUBJECT",
        help="management identity for publishing reviewed specs and installing supporting objects",
    )
    parser.add_argument(
        "--installer-pod", help="name of the previously verified standby installer Pod"
    )
    parser.add_argument("--installer-pod-uid", help="UID of that standby installer Pod")
    args = parser.parse_args(argv)
    if any((args.manage_workloads, args.installer_pod, args.installer_pod_uid)):
        if (
            not all((args.manage_workloads, args.installer_pod, args.installer_pod_uid))
            or args.pre_reservation_check
        ):
            parser.error(
                "workload management requires the management subject and both installer Pod pins"
            )
    os.umask(0o077)
    approval = private_json(args.approval)
    chart = Path(__file__).resolve().parents[1] / "deploy/runtime-compact-observer"
    with TemporaryDirectory() as directory:
        if args.projected_identity:
            server = "https://kubernetes.default.svc:443"
            ca = (args.projected_identity / "ca.crt").read_bytes()
            credential = (args.projected_identity / "token").read_bytes().strip()
            require(0 < len(credential) <= 16384 and len(ca) <= 65536, "InvalidInstallerProjection")
            cluster = {
                "server": server,
                "certificate-authority-data": base64.b64encode(ca).decode(),
            }
            config = Path(directory) / "kubeconfig"
            _write_new(
                config,
                canonical(
                    dict(
                        apiVersion="v1",
                        kind="Config",
                        clusters=[dict(name="local", cluster=cluster)],
                        users=[
                            dict(
                                name="installer",
                                user=dict(tokenFile=str(args.projected_identity / "token")),
                            )
                        ],
                        contexts=[
                            dict(name="installer", context=dict(cluster="local", user="installer"))
                        ],
                        **{"current-context": "installer"},
                    )
                ),
                0o600,
            )
        else:
            config = args.kubeconfig.resolve(strict=True)
            cfg = json.loads(
                subprocess.check_output(
                    [
                        "kubectl",
                        "--kubeconfig",
                        str(config),
                        "config",
                        "view",
                        "--minify",
                        "--flatten",
                        "--raw",
                        "-o",
                        "json",
                    ]
                )
            )
            (cluster_entry,) = cfg["clusters"]
            (user,) = cfg["users"]
            auth, cluster = user["user"], cluster_entry["cluster"]
            require(
                set(auth) == {"token"}
                and not cluster.get("insecure-skip-tls-verify")
                and not cluster.get("proxy-url"),
                "VerifiedTokenKubeconfigRequired",
            )
            ca = base64.b64decode(cluster["certificate-authority-data"], validate=True)
            credential = auth["token"].encode()
        cert, token = Path(directory) / "ca", Path(directory) / "token"
        _write_new(cert, ca, 0o600)
        _write_new(token, credential, 0o600)

        def api(target):
            if args.manage_workloads and args.kubeconfig:
                from scripts.runtime_meter_approval import ReviewedManagementAPI

                return ReviewedManagementAPI(
                    dict(
                        server=cluster["server"],
                        ca_sha256=hashlib.sha256(ca).hexdigest(),
                        ca_file=str(cert),
                        token_file=str(token),
                    ),
                    cfg["current-context"],
                    target,
                )
            require(
                target["server"] == cluster["server"]
                and target["ca_sha256"] == hashlib.sha256(ca).hexdigest(),
                "InstallerClusterChanged",
            )
            return PilotKubernetesHTTPS(
                PilotTLSConfig(target, ca_file=str(cert), token_file=str(token))
            )

        helm_env = os.environ.copy()
        if "binding_slot" in approval:
            # Release manifests contain public workload specifications. Store Helm
            # history in the trial workspace, away from the system decision records.
            helm_env["HELM_DRIVER"] = "configmap"

        def install(name, namespace, values):
            command = [
                args.helm,
                "--kubeconfig",
                str(config),
                "-n",
                namespace,
                "install",
                name,
                str(chart),
                "-f",
                "-",
            ]
            subprocess.run(
                command,
                input=canonical(values),
                check=True,
                stdout=subprocess.DEVNULL,
                timeout=90,
                env=helm_env,
            )

        def release_status(name, namespace):
            value = json.loads(
                subprocess.check_output(
                    [
                        args.helm,
                        "--kubeconfig",
                        str(config),
                        "-n",
                        namespace,
                        "status",
                        name,
                        "-o",
                        "json",
                    ],
                    timeout=20,
                    env=helm_env,
                )
            )
            require(
                value["name"] == name and value["namespace"] == namespace,
                "ObserverHelmOwnerChanged",
            )
            return value["info"]["status"]

        writer = None
        subject = approval["installer_subject"]
        if args.manage_workloads:
            from scripts.runtime_meter_approval import MeterApproval
            from scripts.runtime_observer_group_binding import read_slot

            subject = args.manage_workloads
            require(
                approval.get("workload_only") is True and subject != approval["installer_subject"],
                "InstallerModeChanged",
            )
            target = renderer.load_target(next(iter(approval["nodes"].values()))["target_file"])
            manager = api(target)
            slot = approval["binding_slot"]
            lifecycle.verify_transport_target(manager, target, slot["expected_runtime"])
            lifecycle._authority(
                manager,
                subject,
                verb="create",
                resource=("", "podtemplates"),
                namespace=slot["namespace"],
            )
            while datetime.now(UTC) < datetime.fromisoformat(approval["expires_at"]):
                _, group = read_slot(lambda path: manager.request("GET", path), approval)
                if group is not None:
                    break
                time.sleep(1)
            else:
                raise ValueError("CompactInstallWindowExpired")
            approval = dict(approval, attempt_id=group["attempt_id"], submitted_group=group)
            writer = MeterApproval(
                config,
                args.helm,
                approval,
                dict(name=args.installer_pod, uid=uuid(args.installer_pod_uid)),
            )
        if args.pre_reservation_check:
            wait_for_approved_group(approval, api, standby_only=True)
            return
        if "binding_slot" in approval and writer is None:
            approval = wait_for_approved_group(approval, api)
        if approval.get("workload_only") is True and writer is None:
            from scripts.runtime_meter_workloads import submit_reviewed

            target = renderer.load_target(next(iter(approval["nodes"].values()))["target_file"])
            workload_api = api(target)
            lifecycle.verify_transport_target(
                workload_api, target, approval["binding_slot"]["expected_runtime"]
            )
            print(json.dumps({"workloads": submit_reviewed(approval, workload_api)}), flush=True)
            return
        print(
            json.dumps(
                run_pair(
                    args.pair_directory,
                    approval,
                    args.state_directory,
                    api,
                    subject,
                    install,
                    release_status,
                    approval_writer=writer,
                )
            )
        )


if __name__ == "__main__":
    main()
