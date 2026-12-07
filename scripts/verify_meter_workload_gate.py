"""Verify the metering workload gate before reservation and against approved templates.

Before reservation, this checks that:
1. The installer ServiceAccount only holds its scoped create/get permissions and cannot
   modify ConfigMaps, PodTemplates, Secrets, RBAC, or workspace objects.
2. Node boundary-observer ServiceAccounts cannot create Pods or Jobs.
3. Unlabelled or out-of-scope Pod/Job requests are denied by admission.
4. Properly labelled stage/session probes are NOT denied by gp-meter-run (proving the
   S1 anchor PodTemplate paramRef resolves cleanly), and ARE specifically denied by the
   per-workload gp-approved-* policy until an approved PodTemplate is published.

After LWS creation and PodTemplate publication, --approved-template verifies that the
exact approved stage Job or session Pod passes server-side dry-run as the installer
ServiceAccount while out-of-scope mutations remain denied.
"""

import argparse
import copy
import json
import os
import subprocess
import tempfile
from pathlib import Path

from scripts.runtime_observer_group_binding import require

PAUSE_IMAGE = "registry.k8s.io/pause:3.10"


def _can_i(kubectl, verb, resource, namespace):
    result = subprocess.run(
        [*kubectl, "auth", "can-i", verb, resource, "-n", namespace],
        capture_output=True,
        text=True,
    )
    require(result.stdout.strip() in ("yes", "no"), f"UnexpectedCanI:{result.stderr}")
    return result.returncode == 0


def _dry_run(kubectl, body):
    result = subprocess.run(
        [*kubectl, "create", "--dry-run=server", "-f", "-", "-o", "name"],
        input=json.dumps(body),
        capture_output=True,
        text=True,
    )
    return result.returncode, result.stdout.strip(), result.stderr.strip()


def build_approved_workload(template, request_uid, namespace):
    """Build the exact Job or Pod submitted for an independently approved PodTemplate."""
    pod = template["template"]
    meta = pod["metadata"]
    labels = dict(meta["labels"])
    source = labels["gpu-platform.dev/source"]
    role = labels["gpu-platform.dev/role"]
    phase = "stage" if role == "source-stage" else "session"
    metadata = dict(
        name=f"nri-s1-{source}-{phase}",
        namespace=namespace,
        labels={**labels, "gpu-platform.dev/meter-request": request_uid},
        annotations={
            **meta["annotations"],
            "gpu-platform.dev/meter-approval": template["metadata"]["uid"],
        },
    )
    if phase == "stage":
        return dict(
            apiVersion="batch/v1",
            kind="Job",
            metadata=metadata,
            spec=dict(
                activeDeadlineSeconds=60,
                backoffLimit=0,
                template=dict(
                    metadata={k: meta[k] for k in ("labels", "annotations")},
                    spec=pod["spec"],
                ),
            ),
        )
    return dict(apiVersion="v1", kind="Pod", metadata=metadata, spec=pod["spec"])


def assert_pre_reservation_denial(phase_name, rc, stderr, expected_policy):
    """Ensure pre-reservation denial comes from gp-approved-*, never gp-meter-run."""
    require(rc != 0, f"UnapprovedWorkloadAllowed:{phase_name}")
    require(
        "gp-meter-run-" not in stderr,
        f"MeterRunParamOrPolicyDenied:{phase_name}:{stderr[:400]}",
    )
    require(
        expected_policy in stderr and "no params found" in stderr,
        f"UnexpectedPreReservationDenial:{phase_name}:{stderr[:400]}",
    )


def mutate_approved_workload(approved, workspace):
    """Generate out-of-scope mutations that admission must continue to deny."""
    is_job = approved["kind"] == "Job"
    cases = []

    wrong_approval = copy.deepcopy(approved)
    wrong_approval["metadata"]["annotations"]["gpu-platform.dev/meter-approval"] = (
        "00000000-0000-0000-0000-000000000000"
    )
    cases.append(("wrong-approval-uid", wrong_approval))

    extra_ann = copy.deepcopy(approved)
    extra_ann["metadata"]["annotations"]["gpu-platform.dev/unexpected"] = "1"
    cases.append(("extra-annotation", extra_ann))

    wrong_image = copy.deepcopy(approved)
    pod_spec = wrong_image["spec"]["template"]["spec"] if is_job else wrong_image["spec"]
    pod_spec["containers"][0]["image"] = PAUSE_IMAGE
    cases.append(("mutated-image", wrong_image))

    direct_node = copy.deepcopy(approved)
    pod_spec = direct_node["spec"]["template"]["spec"] if is_job else direct_node["spec"]
    pod_spec["nodeName"] = (pod_spec.get("nodeSelector") or {}).get(
        "kubernetes.io/hostname", "direct-node-target"
    )
    cases.append(("direct-node-name", direct_node))

    wrong_ns = copy.deepcopy(approved)
    wrong_ns["metadata"]["namespace"] = workspace
    cases.append(("workspace-namespace", wrong_ns))

    if is_job:
        retry_job = copy.deepcopy(approved)
        retry_job["spec"]["backoffLimit"] = 1
        cases.append(("mutated-backoff-limit", retry_job))

    return cases


def _sa_kubeconfig(admin, system_ns, sa_name, ca_path, workdir):
    ep = json.loads(
        subprocess.check_output(
            [*admin, "-n", "default", "get", "endpoints", "kubernetes", "-o", "json"]
        )
    )["subsets"][0]
    ip = ep["addresses"][0]["ip"]
    port = ep["ports"][0]["port"]
    token = subprocess.check_output(
        [*admin, "-n", system_ns, "create", "token", sa_name, "--duration=10m"],
        text=True,
    ).strip()
    cfg = Path(workdir) / f"{sa_name}.kubeconfig"
    cfg.write_text(
        json.dumps(
            dict(
                apiVersion="v1",
                kind="Config",
                clusters=[
                    dict(
                        name="local",
                        cluster={
                            "server": f"https://{ip}:{port}",
                            "tls-server-name": "kubernetes.default.svc",
                            "certificate-authority": str(ca_path),
                        },
                    )
                ],
                users=[dict(name="sa", user={"token": token})],
                contexts=[dict(name="local", context={"user": "sa", "cluster": "local"})],
                **{"current-context": "local"},
            )
        )
    )
    os.chmod(cfg, 0o600)
    return ["kubectl", "--kubeconfig", str(cfg), "--request-timeout=8s"]


def verify_live(
    kubeconfig,
    access,
    system_ns,
    ca_path,
    *,
    approved_templates=(),
    check_pre_reservation=True,
):
    admin = ["kubectl", "--kubeconfig", str(kubeconfig), "--request-timeout=15s"]
    ticket = access["requestUID"]
    work = access["workspace"]
    sa = "gp-meter-install-" + ticket
    expected_user = f"system:serviceaccount:{system_ns}:{sa}"
    obs = {"installer_subject": expected_user, "rbac": {}, "node_accounts": {}, "admission": {}}

    with tempfile.TemporaryDirectory() as workdir:
        k = _sa_kubeconfig(admin, system_ns, sa, ca_path, workdir)
        actual_user = subprocess.check_output(
            [*k, "auth", "whoami", "-o", "jsonpath={.status.userInfo.username}"],
            text=True,
        )
        require(actual_user == expected_user, f"InstallerWhoamiMismatch:{actual_user}")

        for verb, resource, ns, want in [
            ("create", "configmaps", system_ns, False),
            ("update", f"configmaps/gp-observer-bind-{ticket}", system_ns, False),
            ("list", "secrets", system_ns, False),
            ("create", "pods", system_ns, True),
            ("create", "jobs.batch", system_ns, True),
            ("create", "pods", work, False),
            ("create", "jobs.batch", work, False),
            ("create", "configmaps", work, False),
        ]:
            got = _can_i(k, verb, resource, ns)
            require(got is want, f"UnexpectedRBAC:{verb}:{resource}:{ns}:{got}")
            obs["rbac"][f"{verb} {resource} in {ns}"] = got

        for resource in (
            "serviceaccounts",
            "podtemplates",
            "secrets",
            "roles",
            "rolebindings",
            "networkpolicies",
            "clusterroles",
            "clusterrolebindings",
        ):
            require(not _can_i(k, "create", resource, system_ns), f"UnexpectedCreate:{resource}")

        for node_name, node_uid in access["nodes"].items():
            node_sa = "boundary-observer-" + node_uid.replace("-", "")
            node_user = f"system:serviceaccount:{system_ns}:{node_sa}"
            for group, resource in (("", "pods"), ("batch", "jobs")):
                sar = {
                    "apiVersion": "authorization.k8s.io/v1",
                    "kind": "SubjectAccessReview",
                    "spec": {
                        "user": node_user,
                        "groups": [
                            "system:authenticated",
                            "system:serviceaccounts",
                            f"system:serviceaccounts:{system_ns}",
                        ],
                        "resourceAttributes": {
                            "namespace": system_ns,
                            "group": group,
                            "resource": resource,
                            "verb": "create",
                        },
                    },
                }
                ans = json.loads(
                    subprocess.check_output(
                        [*admin, "create", "-f", "-", "-o", "json"],
                        input=json.dumps(sar).encode(),
                        timeout=15,
                    )
                )["status"]
                require(
                    ans.get("allowed") is False and not ans.get("evaluationError"),
                    f"NodeAccountCanCreate:{node_sa}:{resource}:{ans}",
                )
            obs["node_accounts"][node_name] = {"create_pods": False, "create_jobs": False}

        first_source = next(iter(access["releaseSources"].values())).replace("-", "")
        base = f"nri-s1-{first_source}"
        probe_spec = {
            "containers": [{"name": "probe", "image": PAUSE_IMAGE}],
            "restartPolicy": "Never",
            "automountServiceAccountToken": False,
        }
        for kind, name in [
            ("Pod", f"{base}-session"),
            ("Job", f"{base}-stage"),
            ("Pod", "unrelated"),
        ]:
            body = dict(
                kind=kind,
                apiVersion="v1" if kind == "Pod" else "batch/v1",
                metadata={"name": name, "namespace": system_ns},
                spec=probe_spec if kind == "Pod" else {"template": {"spec": probe_spec}},
            )
            rc, _, err = _dry_run(k, body)
            require(rc != 0 and "gp-meter-names-" in err, f"UnlabelledAllowed:{name}:{err[:300]}")
            obs["admission"][f"unlabelled:{name}"] = "denied by gp-meter-names"

        if check_pre_reservation:
            for source_uuid in access["releaseSources"].values():
                source = source_uuid.replace("-", "")
                for kind, phase, role in [
                    ("Job", "stage", "source-stage"),
                    ("Pod", "session", "session"),
                ]:
                    name = f"nri-s1-{source}-{phase}"
                    expected_policy = f"gp-approved-{source}-{phase}"
                    body = dict(
                        apiVersion="v1" if kind == "Pod" else "batch/v1",
                        kind=kind,
                        metadata={
                            "name": name,
                            "namespace": system_ns,
                            "labels": {
                                "gpu-platform.dev/source": source,
                                "gpu-platform.dev/role": role,
                                "gpu-platform.dev/meter-request": ticket,
                            },
                        },
                        spec=probe_spec if kind == "Pod" else {"template": {"spec": probe_spec}},
                    )
                    rc, _, err = _dry_run(k, body)
                    assert_pre_reservation_denial(name, rc, err, expected_policy)
                    obs["admission"][f"pre-reservation:{name}"] = (
                        f"passed gp-meter-run; denied by {expected_policy}"
                    )

        for tname in approved_templates:
            template = json.loads(
                subprocess.check_output(
                    [*admin, "-n", system_ns, "get", "podtemplate", tname, "-o", "json"]
                )
            )
            approved = build_approved_workload(template, ticket, system_ns)
            rc, out, err = _dry_run(k, approved)
            require(rc == 0, f"ApprovedWorkloadDenied:{tname}:{err[:500]}")
            obs["admission"][f"approved:{tname}"] = f"allowed ({out})"
            for label, mutated in mutate_approved_workload(approved, work):
                mrc, _, merr = _dry_run(k, mutated)
                require(mrc != 0, f"MutatedWorkloadAllowed:{tname}:{label}")
                obs["admission"][f"mutated:{tname}:{label}"] = "denied"

    return obs


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kubeconfig", required=True, type=Path)
    parser.add_argument("--access-file", required=True, type=Path)
    parser.add_argument("--system-namespace", required=True)
    parser.add_argument("--ca-file", required=True, type=Path)
    parser.add_argument("--approved-template", action="append", default=[])
    parser.add_argument("--skip-pre-reservation", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    raw = json.loads(args.access_file.read_bytes())
    access = raw.get("installerAccess", raw)
    result = verify_live(
        args.kubeconfig,
        access,
        args.system_namespace,
        args.ca_file,
        approved_templates=args.approved_template,
        check_pre_reservation=not args.skip_pre_reservation,
    )
    rendered = json.dumps(result, indent=2)
    if args.output:
        args.output.write_text(rendered)
    print(rendered)


if __name__ == "__main__":
    main()
