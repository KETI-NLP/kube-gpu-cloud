"""Publish one immutable, credential-free controller configuration for a reviewed node pair."""

import argparse
import base64
import hashlib
import json
import subprocess
from datetime import UTC, datetime
from ipaddress import IPv4Address
from pathlib import Path
from uuid import UUID

from cryptography import x509
from gpu_platform_evidence import canonical

from scripts.exact_artifact_files import read_private
from scripts.runtime_s1_publication import check, read_request

PRIVATE = Path("/run/controller/private")


def observer_service_url(read):
    """Resolve the in-cluster API using the management account's named Service read."""
    svc = read("/api/v1/namespaces/default/services/kubernetes")
    meta = svc["metadata"]
    check(svc["kind"] == "Service" and meta["namespace"] == "default")
    check(meta["name"] == "kubernetes" and not meta.get("deletionTimestamp"))
    ports = [
        p["port"]
        for p in svc["spec"]["ports"]
        if p.get("name") == "https" and p.get("protocol", "TCP") == "TCP"
    ]
    check(len(ports) == 1 and type(ports[0]) is int and 0 < ports[0] <= 65535)
    address = IPv4Address(svc["spec"]["clusterIP"])
    return f"https://{address}:{ports[0]}"


def input_secret(directory, namespace, installer_review_uid=None):
    config_bytes = read_private(directory / "controller.json", maximum=1048576)
    config = json.loads(config_bytes)
    if installer_review_uid is not None:
        pin = str(UUID(installer_review_uid))
        check(pin == installer_review_uid)
        check(config["admission"].get("installer_review_uid", pin) == pin)
        config["admission"]["installer_review_uid"] = pin
        config_bytes = canonical(config)
    reference = config["declaration"]
    request = reference["request"]
    nodes = config["observer"]["nodes"]
    check(len(nodes) == 2 and nodes.keys() == config["host_relays"].keys())
    check(config["session_starter"] and config["node_identity_release"]["executor_review"])
    check(set(request["attempts"]) == set(reference["allocations"]) == set(request["nodes"]))
    check(
        set(config["credentials"])
        == {
            "owner_token_file",
            "operator_token_file",
            "observer_token_file",
            "bootstrap_ca_file",
            "native_ca_file",
        }
    )
    payload = {"controller.json": config_bytes}

    def include(path, filename):
        check(Path(path) == PRIVATE / filename and Path(filename).name == filename)
        raw = read_private(directory / filename, maximum=65536)
        payload[filename] = raw
        return raw

    verified = set()
    for name, row in nodes.items():
        target = json.loads(include(row["target_file"], name + ".target.json"))
        uid = target["node_uid"]
        check(
            uid not in verified
            and target["node"] == name
            and request["nodes"][uid] == target["boot_id"]
        )
        check(
            target["system_namespace"] == namespace
            and target["trial_namespace_uid"] == request["namespace_uid"]
        )
        check(target["cluster_uid"] == request["cluster_uid"])
        verified.add(uid)
        check(row["host_impact_file"] == str(PRIVATE / "host-inputs.json"))
    check(verified == request["nodes"].keys())
    for service in ("central", "gateway"):
        item = config[service]
        raw = include(item["ca_file"], service + "-ca.pem")
        check(hashlib.sha256(raw).hexdigest() == item["ca_sha256"])
    raw = include(config["credentials"]["native_ca_file"], "native-ca.pem")
    ca = hashlib.sha256(raw).hexdigest()
    check(config["credentials"]["bootstrap_ca_file"] == str(PRIVATE / "native-ca.pem"))
    check(all(row["api_ca_sha256"] == ca for row in nodes.values()))
    for name in ("central-ca.pem", "gateway-ca.pem", "native-ca.pem"):
        certs = x509.load_pem_x509_certificates(payload[name])
        check(certs and b"PRIVATE KEY" not in payload[name])
    data = {key: base64.b64encode(value).decode("ascii") for key, value in payload.items()}
    sha = hashlib.sha256(canonical(data)).hexdigest()
    name = "gp-runtime-input-" + sha[:32] + "." + sha[32:]
    return (
        config,
        dict(
            apiVersion="v1",
            kind="Secret",
            type="Opaque",
            immutable=True,
            metadata=dict(name=name, namespace=namespace),
            data=data,
        ),
        hashlib.sha256(config_bytes).hexdigest(),
    )


def verify_route_permissions(config, namespace, access, placement, run):
    """Check the installed management account before starting the one-shot controller."""
    request = config["declaration"]["request"]
    runtime = placement["runtime"]
    check(access["uid"] == config["access_secret_uid"])
    check(placement["deployment_id"] == request["deployment_id"])
    check(runtime["scope_id"] == request["scope_id"])
    check(runtime["namespace"]["uid"] == request["namespace_uid"])
    if runtime["runtime_class"]["handler"] != "nvidia":
        return
    # Read only the public identity receipt from the issued Secret.
    raw = run(
        [
            "get",
            "secret",
            access["name"],
            "-n",
            namespace,
            "-o",
            'go-template={{index .data "access.json"}}',
        ]
    )
    receipt = json.loads(base64.b64decode(raw, validate=True))
    check(receipt["secret_uid"] == access["uid"] and receipt["accounts"] == access["accounts"])
    check(receipt["namespace"] == namespace and receipt["request"] == request)
    check(receipt["request_uid"] == config["s1_request_uid"])
    check(datetime.now(UTC) < datetime.fromisoformat(receipt["expires_at"]))
    account = access["accounts"]["management"]
    live = json.loads(
        run(["get", "serviceaccount", account["name"], "-n", namespace, "-o", "json"])
    )
    check(
        live["metadata"]["uid"] == account["uid"] and not live["metadata"].get("deletionTimestamp")
    )
    actor = f"system:serviceaccount:{namespace}:{account['name']}"
    work = runtime["namespace"]["name"]
    gateway = placement["gateway"]["namespace"]["name"]
    if (runtime.get("scope_resource_budget") or {}).get("claim_template"):
        pin = config["admission"].get("installer_review_uid")
        if not pin:
            raise ValueError("MeterInstallerReviewUIDRequired")
        name = "gp-installer-review-" + config["s1_request_uid"]
        obj = json.loads(run(["get", "configmap", name, "-n", namespace, "-o", "json"]))
        meta = obj["metadata"]
        check(meta["uid"] == str(UUID(pin)) and meta["name"] == name)
        check(meta["namespace"] == namespace and not meta.get("deletionTimestamp"))
        request_pin = json.loads(obj["data"]["request.json"])
        check(request_pin["s1_uid"] == config["s1_request_uid"])
        check(request_pin["controller_uid"] == account["uid"])
    pins = config["admission"]["route_pins"]
    check("network_policy" in pins)
    check(("gateway_policy" in pins) == ("client_policy" in pins))
    for role, space in (
        ("network_policy", work),
        ("gateway_policy", work),
        ("client_policy", gateway),
    ):
        if role not in pins:
            continue
        pin = pins[role]
        policy = json.loads(run(["get", "networkpolicy", pin["name"], "-n", space, "-o", "json"]))
        check(
            policy["metadata"]["uid"] == pin["uid"]
            and not policy["metadata"].get("deletionTimestamp")
        )
        attributes = dict(
            group="networking.k8s.io",
            resource="networkpolicies",
            verb="patch",
            namespace=space,
            name=pin["name"],
        )
        review = dict(
            apiVersion="authorization.k8s.io/v1",
            kind="SubjectAccessReview",
            spec=dict(
                user=actor,
                uid=account["uid"],
                groups=[
                    "system:authenticated",
                    "system:serviceaccounts",
                    f"system:serviceaccounts:{namespace}",
                ],
                resourceAttributes=attributes,
            ),
        )
        result = json.loads(run(["create", "-f", "-", "-o", "json"], canonical(review)))
        check(result["spec"] == review["spec"])
        status = result["status"]
        if (
            status.get("allowed") is not True
            or status.get("denied")
            or status.get("evaluationError")
        ):
            raise ValueError(f"ControllerRoutePatchUnavailable {space}/{pin['name']}")


def publish(directory, namespace, run, *, access=None, placement=None, installer_review_uid=None):
    config, secret, sha = input_secret(directory, namespace, installer_review_uid)
    check((access is None) == (placement is None))
    if access is not None:
        verify_route_permissions(config, namespace, access, placement, run)
    name = secret["metadata"]["name"]

    def get(path):
        return json.loads(run(["get", "--raw", path]))

    def current():
        request = config["declaration"]["request"]
        req = read_request(
            get,
            namespace,
            config["s1_request_uid"],
            request,
        )
        check(set(req["data"]) == {"request.json"} and not req.get("immutable"))
        identity = config.get("node_identity_release", {})
        if identity.get("start_accounts"):
            selector = "gpu-platform.dev%2Foriginal-start%3D" + request["deployment_id"]
            jobs = get(f"/apis/batch/v1/namespaces/{namespace}/jobs?labelSelector={selector}")
            nodes = []
            for job in jobs["items"]:
                meta = job["metadata"]
                owner = meta.get("annotations", {})
                if (
                    meta.get("deletionTimestamp")
                    or meta["namespace"] != namespace
                    or owner.get("meta.helm.sh/release-namespace") != namespace
                    or owner.get("meta.helm.sh/release-name") != identity["release"]
                ):
                    raise ValueError("OriginalStartReporterReleaseChanged")
                spec = job["spec"]["template"]["spec"]
                nodes.append(spec["nodeSelector"]["kubernetes.io/hostname"])
            check(sorted(nodes) == sorted(identity["start_accounts"]))

    current()
    read = ["-n", namespace, "get", "secret", name, "--ignore-not-found", "-o", "json"]
    raw = run(read)
    if not raw:
        try:
            run(["-n", namespace, "create", "-f", "-", "-o", "name"], canonical(secret))
        except subprocess.CalledProcessError:
            if not run(read):
                raise
        raw = run(read)
    obj = json.loads(raw)
    check(obj["immutable"] is True and obj["type"] == "Opaque" and obj["data"] == secret["data"])
    check(
        obj["metadata"]["name"] == name
        and obj["metadata"]["namespace"] == namespace
        and not obj["metadata"].get("deletionTimestamp")
    )
    current()
    return dict(inputSecret=name, configSHA=sha, uid=obj["metadata"]["uid"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--namespace", required=True)
    parser.add_argument("--kubeconfig", type=Path, required=True)
    parser.add_argument("--access-summary", type=Path, help="Issued controller access receipt")
    parser.add_argument("--placement", type=Path, help="Registered deployment placement")
    parser.add_argument(
        "--installer-review-uid", help="UID of the Helm-installed standby review for this S1"
    )
    args = parser.parse_args()

    def run(argv, data=None):
        return subprocess.check_output(
            ["kubectl", "--kubeconfig", str(args.kubeconfig), "--request-timeout=12s", *argv],
            input=data,
            timeout=18,
        )

    if bool(args.access_summary) != bool(args.placement):
        parser.error("--access-summary and --placement must be supplied together")
    access = json.loads(args.access_summary.read_bytes()) if args.access_summary else None
    placement = json.loads(args.placement.read_bytes())["profile"] if args.placement else None
    print(
        json.dumps(
            publish(
                args.directory.absolute(),
                args.namespace,
                run,
                access=access,
                placement=placement,
                installer_review_uid=args.installer_review_uid,
            )
        )
    )


if __name__ == "__main__":
    main()
