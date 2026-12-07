import base64
import hashlib
import json
import stat
from argparse import Namespace
from pathlib import Path
from uuid import uuid4

import jwt
import pytest

from scripts.release_pilot_kubernetes_bundle import (
    ARCHIVE_MOUNT,
    ARCHIVE_PVC_NAME,
    ARCHIVE_ROOT,
    PROCESS_ROLES,
    _product_pod_spec,
    _signed_server_certificate,
    render,
)


def test_archive_phase_pins_dedicated_pvc_and_api_only_private_store(tmp_path, manifest):
    args = arguments(tmp_path, manifest)
    args.observation_archive_store_id = str(uuid4())
    result = render(args)
    root = tmp_path / "bundle"
    phases = list(result["phases"])
    assert phases.index("40-check.json") < phases.index("45-observation-archive.json")
    assert phases.index("45-observation-archive.json") < phases.index("50-runtime.json")
    pvc = load(root / "45-observation-archive.json")["items"][0]
    assert pvc["metadata"]["name"] == ARCHIVE_PVC_NAME
    assert pvc["metadata"]["namespace"] == args.namespace
    assert (
        pvc["metadata"]["annotations"]["gpu-platform.dev/archive-store-id"]
        == args.observation_archive_store_id
    )
    assert pvc["spec"] == {
        "accessModes": ["ReadWriteOnce"],
        "volumeMode": "Filesystem",
        "storageClassName": "longhorn",
        "resources": {"requests": {"storage": "1Gi"}},
    }
    secret = load(root / "20-migrate.json")["items"][0]
    config = json.loads(base64.b64decode(secret["data"]["config.json"]))
    assert config["observation_archive"] == {
        "root": ARCHIVE_ROOT,
        "store_id": args.observation_archive_store_id,
    }
    runtime = load(root / "50-runtime.json")["items"]
    for item in runtime:
        if item["kind"] != "Deployment":
            continue
        pod = item["spec"]["template"]["spec"]
        volumes = [v for v in pod["volumes"] if v["name"] == ARCHIVE_PVC_NAME]
        mounts = [
            (c["name"], m)
            for c in [*pod["initContainers"], *pod["containers"]]
            for m in c["volumeMounts"]
            if m["name"] == ARCHIVE_PVC_NAME
        ]
        if item["metadata"]["name"] == "gpu-platform-api":
            assert volumes == [
                {"name": ARCHIVE_PVC_NAME, "persistentVolumeClaim": {"claimName": ARCHIVE_PVC_NAME}}
            ]
            assert mounts == [
                (
                    "product",
                    {"name": ARCHIVE_PVC_NAME, "mountPath": ARCHIVE_MOUNT, "readOnly": False},
                )
            ]
            assert pod["securityContext"]["runAsUser"] == 10001
            assert pod["securityContext"]["fsGroup"] == 10001
            assert pod["containers"][0]["securityContext"]["readOnlyRootFilesystem"] is True
        else:
            assert not volumes and not mounts
    assert result["observation_archive"]["preserve_on_uninstall"] is True
    assert result["observation_archive"]["actual_ownership_verified"] is False
    assert result["observation_archive"]["restart_readback_accepted"] is False
    assert result["observation_archive"]["backup_custody_accepted"] is False
    database = load(root / "10-database.json")["items"]
    assert (
        next(x for x in database if x["kind"] == "PersistentVolumeClaim")["metadata"]["name"]
        == "postgres-data"
    )
    assert all("postgres-data" not in json.dumps(item) for item in runtime)


@pytest.mark.parametrize("phase", ["20-migrate.json", "40-check.json"])
def test_current_administrative_job_has_projected_identity_and_no_perpetual_sidecar(
    tmp_path, manifest, phase
):
    args = arguments(tmp_path, manifest)
    args.release_version = "v0.455"
    render(args)
    root = tmp_path / "bundle"
    migration = load(root / "20-migrate.json")["items"]
    assert migration[1]["kind"] == "ServiceAccount"
    assert migration[1]["metadata"]["name"] == "gpu-platform-route"
    job = next(item for item in load(root / phase)["items"] if item["kind"] == "Job")
    check = job["spec"]["template"]["spec"]
    assert check["serviceAccountName"] == "gpu-platform-route"
    assert check["automountServiceAccountToken"] is False
    assert [c["name"] for c in check["containers"]] == ["product"]
    assert check["initContainers"][-1]["name"] == "materialize-route-token"
    assert (
        check["volumes"][-1]["projected"]["sources"][0]["serviceAccountToken"]["expirationSeconds"]
        == 3600
    )
    assert all(
        item["metadata"]["name"] != "gpu-platform-route"
        for item in load(root / "50-runtime.json")["items"]
        if item["kind"] == "ServiceAccount"
    )


@pytest.mark.parametrize(
    "store_id", ["not-a-uuid", 123, "A" * 32, "00000000000000000000000000000001"]
)
def test_bad_archive_identity_rejected_before_private_output(tmp_path, manifest, store_id):
    args = arguments(tmp_path, manifest)
    args.observation_archive_store_id = store_id
    with pytest.raises(ValueError):
        render(args)
    assert not (tmp_path / "bundle").exists()


@pytest.mark.parametrize(
    "process", ["worker", "user-serving-worker", "serving-scope-worker", "check"]
)
def test_archive_mount_cannot_be_attached_to_non_api_process(process):
    with pytest.raises(ValueError, match="API-only"):
        _product_pod_spec(
            "pinned-image",
            "private-inputs",
            ["gpu-platform-server", process],
            observation_archive=True,
        )


def arguments(tmp_path, manifest):
    return Namespace(
        output_directory=str(tmp_path / "bundle"),
        release_manifest=str(manifest),
        kubernetes_ca_file=str(manifest.with_name("cluster-ca.pem")),
        namespace="gpu-platform-pilot-release-v0235",
        cluster_uid="6ed4093c-ef08-4bab-947c-d60283ac91d1",
        route_namespace="gpu-platform-pilot-trial-v0201",
        route_namespace_uid="486d981e-c04b-4fc2-b7f7-6dfc127aa2c0",
        kubernetes_service_uid="6ca9fa67-24d5-4e36-b470-fa3dccf935c5",
        kubernetes_service_ip="10.43.0.1",
        kubernetes_endpoint_slice_uid="fb6c9bbc-d265-4695-a0c2-4aa321a28b47",
        kubernetes_endpoint_ip="10.1.92.12",
        kubernetes_endpoint_port=6443,
        product_image="gpu-platform-pilot-runtime:local-v0235",
        postgres_image="postgres:16-alpine",
        kubernetes_version="v1.35.5+rke2r2",
        volcano_version="v1.15.2",
        lws_version="v0.10.0",
    )


def test_explicit_control_node_places_all_pilot_services_and_jobs(tmp_path, manifest):
    args = arguments(tmp_path, manifest)
    args.control_node = "control-2.example.test"
    receipt = render(args)
    assert receipt["node_name"] == args.control_node
    pod_owners = {
        item["metadata"]["name"]: item["spec"]["template"]["spec"]
        for filename in receipt["phases"]
        for item in load(tmp_path / "bundle" / filename)["items"]
        if item["kind"] in {"Deployment", "StatefulSet", "Job"}
    }
    assert {"gpu-platform-api", "pilot-oidc", "postgres"} <= set(pod_owners)
    assert {spec["nodeName"] for spec in pod_owners.values()} == {args.control_node}
    assert next(v for v in pod_owners["postgres"]["volumes"] if "persistentVolumeClaim" in v)[
        "persistentVolumeClaim"
    ] == {"claimName": "postgres-data"}


def test_independent_current_release_has_bound_labels_and_separate_private_identity(
    tmp_path, manifest
):
    old_args = arguments(tmp_path, manifest)
    old_args.output_directory = str(tmp_path / "old-bundle")
    old = render(old_args)
    args = arguments(tmp_path, manifest)
    args.namespace = "gpu-platform-pilot-release-v0457"
    args.route_namespace = "gpu-platform-pilot-trial-v0457"
    args.route_namespace_uid = str(uuid4())
    args.release_version = "v0.455"
    args.observation_archive_store_id = str(uuid4())
    result = render(args)
    assert old["release"] == "v0.244"
    assert result["release"] == "v0.455"
    assert result["oidc_signing_kid"] == "pilot-v0455-key-1"
    assert result["database_ca_sha256"] != old["database_ca_sha256"]
    assert result["operator_token_sha256"] != old["operator_token_sha256"]
    root = tmp_path / "bundle"
    for filename in result["phases"]:
        document = load(root / filename)
        for item in document["items"]:
            if item["kind"] != "Namespace":
                assert item["metadata"]["namespace"] == args.namespace
            assert item["metadata"]["labels"]["gpu-platform.example/release"] == "v0.455"
            assert item["metadata"]["labels"]["app.kubernetes.io/instance"] == "pilot-v0455"
            assert "gpu-platform-pilot-release-v0235" not in json.dumps(item)
    database = load(root / "10-database.json")["items"]
    postgres = next(x for x in database if x["kind"] == "StatefulSet")
    labels = postgres["spec"]["template"]["metadata"]["labels"]
    assert postgres["spec"]["selector"]["matchLabels"] == labels
    assert labels["app.kubernetes.io/instance"] == "pilot-v0455"
    service = next(x for x in database if x["kind"] == "Service")
    assert service["spec"]["selector"] == labels
    secret = load(root / "20-migrate.json")["items"][0]
    config = json.loads(base64.b64decode(secret["data"]["config.json"]))
    assert config["schema_version"] == 68
    assert config["release"]["manifest_sha256"] == old["release_manifest_sha256"]
    assert args.namespace in config["oidc"]["issuer"]
    assert config["observation_archive"]["store_id"] == args.observation_archive_store_id
    bootstrap = json.loads(base64.b64decode(secret["data"]["bootstrap.json"]))
    assert bootstrap["enable_credit"] is True
    assert bootstrap["agents"][0]["namespace"] == args.route_namespace
    assert bootstrap["agents"][0]["routing"]["namespace_uid"] == args.route_namespace_uid
    assert (
        config["deployment_id"]
        != json.loads(
            base64.b64decode(
                load(tmp_path / "old-bundle/20-migrate.json")["items"][0]["data"]["config.json"]
            )
        )["deployment_id"]
    )


@pytest.mark.parametrize(
    "version", [None, 455, "v0.0455", "v0.455\n", "v1.455", "v0.0", "v0.10000"]
)
def test_invalid_release_version_fails_before_private_bundle(tmp_path, manifest, version):
    args = arguments(tmp_path, manifest)
    args.release_version = version
    with pytest.raises(ValueError, match="release version"):
        render(args)
    assert not (tmp_path / "bundle").exists()


def test_release_label_binding_does_not_change_payload_or_future_legacy_render(tmp_path, manifest):
    from scripts.release_pilot_kubernetes_bundle import _bind_release_labels

    document = {
        "metadata": {
            "labels": {
                "app.kubernetes.io/instance": "pilot-v0244",
                "gpu-platform.example/release": "v0.244",
            }
        },
        "data": {"private-input": "pilot-v0244 v0.244"},
    }
    _bind_release_labels(document, "v0.455")
    assert document["data"] == {"private-input": "pilot-v0244 v0.244"}
    args = arguments(tmp_path, manifest)
    result = render(args)
    assert result["release"] == "v0.244"
    assert result["oidc_signing_kid"] == "pilot-v0244-key-1"
    labels = load(tmp_path / "bundle/00-namespace.json")["items"][0]["metadata"]["labels"]
    assert labels["gpu-platform.example/release"] == "v0.244"


def test_parallel_independent_and_legacy_render_do_not_share_release_identity(tmp_path, manifest):
    from concurrent.futures import ThreadPoolExecutor

    def produce(version):
        args = arguments(tmp_path, manifest)
        args.output_directory = str(tmp_path / version)
        args.release_version = version
        receipt = render(args)
        labels = load(Path(args.output_directory) / "00-namespace.json")["items"][0]["metadata"][
            "labels"
        ]
        return receipt["release"], labels["gpu-platform.example/release"]

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert list(pool.map(produce, ["v0.244", "v0.455"])) == [
            ("v0.244", "v0.244"),
            ("v0.455", "v0.455"),
        ]


@pytest.fixture
def manifest(tmp_path):
    path = tmp_path / "release.json"
    path.write_text(
        json.dumps(
            {
                "contract": "gpu-platform-wheel-set/v1",
                "python_version": "3.12.14",
                "architecture": "x86_64",
                "packages": {
                    name: "a" * 64
                    for name in (
                        "gpu-platform-agent",
                        "gpu-platform-cli",
                        "gpu-platform-client",
                        "gpu-platform-contracts",
                        "gpu-platform-evidence",
                        "gpu-platform-server",
                        "gpu-platform-training-sdk",
                    )
                },
            }
        )
    )
    ca, _, _ = _signed_server_certificate("kubernetes.default.svc", ["kubernetes.default.svc"])
    path.with_name("cluster-ca.pem").write_bytes(ca)
    return path


def load(path: Path):
    return json.loads(path.read_text())


def test_renders_private_phased_bundle_without_host_or_gpu_authority(tmp_path, manifest):
    result = render(arguments(tmp_path, manifest))
    root = tmp_path / "bundle"
    assert stat.S_IMODE(root.stat().st_mode) == 0o700
    assert result["actual_apply_performed"] is False
    assert result["managed_database"] is False
    assert result["accounting_or_credit_authority"] is False
    assert set(path.name for path in root.iterdir()) == {
        "00-namespace.json",
        "10-database.json",
        "15-identity.json",
        "20-migrate.json",
        "30-bootstrap.json",
        "40-check.json",
        "50-runtime.json",
        "oidc-signing.key",
        "operator.token",
        "receipt.json",
        "user.token",
    }
    assert all(stat.S_IMODE(path.stat().st_mode) == 0o600 for path in root.iterdir())
    documents = [load(path) for path in root.glob("[0-9][0-9]-*.json")]
    raw = json.dumps(documents)
    assert "hostPath" not in raw
    assert "nvidia.com/gpu" not in raw
    assert 'imagePullPolicy": "Never' in raw
    assert "workstation1" in raw
    assert "PersistentVolumeClaim" in raw
    migrate = load(root / "20-migrate.json")["items"][1]["spec"]["template"]["spec"]
    assert migrate["initContainers"][0]["securityContext"]["runAsNonRoot"] is True
    assert migrate["containers"][0]["securityContext"]["runAsNonRoot"] is True
    assert migrate["securityContext"]["fsGroup"] == 10001


def test_private_test_issuer_exposes_only_public_jwks_and_pinned_ca(tmp_path, manifest):
    result = render(arguments(tmp_path, manifest))
    root = tmp_path / "bundle"
    identity = load(root / "15-identity.json")["items"]
    material = next(item for item in identity if item["kind"] == "Secret")
    secret_values = {key: base64.b64decode(value) for key, value in material["data"].items()}
    assert set(secret_values) == {"jwks.json", "tls.crt", "tls.key"}
    jwk = json.loads(secret_values["jwks.json"])["keys"][0]
    assert jwk["kid"] == result["oidc_signing_kid"]
    assert jwk["key_ops"] == ["verify"]
    assert not ({"d", "p", "q", "dp", "dq", "qi", "oth"} & set(jwk))

    migration_secret = load(root / "20-migrate.json")["items"][0]
    inputs = {key: base64.b64decode(value) for key, value in migration_secret["data"].items()}
    config = json.loads(inputs["config.json"])
    assert config["oidc"] == {
        "issuer": result["oidc_issuer"],
        "audience": "gpu-platform-api",
        "jwks_url": result["oidc_jwks_url"],
        "ca_file": "/runtime/oidc-ca.pem",
        "ca_sha256": result["oidc_ca_sha256"],
    }
    assert hashlib.sha256(inputs["oidc-ca.pem"]).hexdigest() == result["oidc_ca_sha256"]
    assert "oidc-signing.key" not in inputs
    assert "operator.token" not in inputs and "user.token" not in inputs

    for filename, subject, digest_key in (
        ("operator.token", "pilot-operator-subject", "operator_token_sha256"),
        ("user.token", "pilot-user-subject", "user_token_sha256"),
    ):
        raw = (root / filename).read_text()
        claims = jwt.decode(raw, options={"verify_signature": False})
        assert claims["iss"] == result["oidc_issuer"]
        assert claims["sub"] == subject
        assert hashlib.sha256(raw.encode()).hexdigest() == result[digest_key]

    rendered = "".join(path.read_text() for path in root.glob("*.json"))
    assert (root / "oidc-signing.key").read_text() not in rendered
    assert (root / "operator.token").read_text() not in rendered
    assert (root / "user.token").read_text() not in rendered
    assert result["release"] == "v0.244"
    assert result["oidc_signing_kid"] == "pilot-v0244-key-1"


def test_secret_has_distinct_scram_roles_and_no_plaintext_in_receipt(tmp_path, manifest):
    result = render(arguments(tmp_path, manifest))
    phase = load(tmp_path / "bundle" / "20-migrate.json")
    secret = phase["items"][0]
    values = {key: base64.b64decode(value).decode() for key, value in secret["data"].items()}
    dsns = [values[f"{role}.dsn"] for role in PROCESS_ROLES]
    assert len(set(dsns)) == len(PROCESS_ROLES)
    assert all("sslmode=verify-full" in value for value in dsns)
    catalog = json.loads(values["serving-catalog.json"])
    assert catalog["clusters"][0]["ca_file"] == "/runtime/cluster-ca.pem"
    assert "route.token" not in values
    receipt = (tmp_path / "bundle" / "receipt.json").read_text()
    assert all(value.split("password=", 1)[1].split()[0] not in receipt for value in dsns)
    assert result["database_ca_sha256"] in receipt


def test_route_identity_uses_rotating_projected_token_without_static_secret(tmp_path, manifest):
    result = render(arguments(tmp_path, manifest))
    runtime = load(tmp_path / "bundle" / "50-runtime.json")["items"]
    accounts = {item["metadata"]["name"] for item in runtime if item["kind"] == "ServiceAccount"}
    assert accounts == {
        "gpu-platform-route",
        "gpu-platform-runtime",
        "gpu-platform-scope-provisioner",
    }
    deployments = {
        item["metadata"]["name"]: item for item in runtime if item["kind"] == "Deployment"
    }
    for process in ("api", "user-serving-worker", "serving-scope-worker"):
        pod = deployments["gpu-platform-" + process]["spec"]["template"]["spec"]
        assert pod["serviceAccountName"] == (
            "gpu-platform-scope-provisioner"
            if process == "serving-scope-worker"
            else "gpu-platform-route"
        )
        projection = next(
            volume["projected"]
            for volume in pod["volumes"]
            if volume["name"] == "projected-route-token"
        )
        assert projection == {
            "defaultMode": 0o440,
            "sources": [
                {"serviceAccountToken": {"path": "token", "expirationSeconds": 3600}},
                {
                    "configMap": {
                        "name": "kube-root-ca.crt",
                        "items": [{"key": "ca.crt", "path": "ca.crt"}],
                    }
                },
            ],
        }
        assert pod["initContainers"][-1]["name"] == "materialize-route-token"
        assert pod["containers"][-1]["name"] == "refresh-route-token"
        assert (
            "mv /runtime/.route.token.next /runtime/route.token"
            in pod["containers"][-1]["command"][-1]
        )
        assert (
            "mv /runtime/.cluster-ca.pem.next /runtime/cluster-ca.pem"
            in pod["containers"][-1]["command"][-1]
        )
    worker = deployments["gpu-platform-worker"]["spec"]["template"]["spec"]
    assert worker["serviceAccountName"] == "gpu-platform-runtime"
    assert not any(volume["name"] == "projected-route-token" for volume in worker["volumes"])
    assert result["route_rbac_installed"] is False
    assert result["scope_provisioner_rbac_installed"] is False
    assert result["route_ca_source"] == ("projected-kube-root-ca-with-hash-pin-and-atomic-refresh")


def test_runtime_network_policy_keeps_existing_database_identity_selector(tmp_path, manifest):
    render(arguments(tmp_path, manifest))
    root = tmp_path / "bundle"
    database = load(root / "10-database.json")["items"]
    stateful = next(item for item in database if item["kind"] == "StatefulSet")
    labels = stateful["spec"]["template"]["metadata"]["labels"]
    runtime = load(root / "50-runtime.json")["items"]
    allow = next(
        item
        for item in runtime
        if item["kind"] == "NetworkPolicy" and item["metadata"]["name"] == "allow-postgres"
    )
    egress = next(
        item
        for item in runtime
        if item["kind"] == "NetworkPolicy" and item["metadata"]["name"] == "allow-runtime-egress"
    )
    assert allow["spec"]["podSelector"]["matchLabels"] == labels
    assert egress["spec"]["egress"][0]["to"][0]["podSelector"]["matchLabels"] == labels


def test_route_api_egress_is_pinned_to_service_and_current_endpoint(tmp_path, manifest):
    result = render(arguments(tmp_path, manifest))
    runtime = load(tmp_path / "bundle" / "50-runtime.json")["items"]
    policy = next(
        item
        for item in runtime
        if item["kind"] == "NetworkPolicy"
        and item["metadata"]["name"] == "allow-route-kubernetes-api"
    )
    assert policy["spec"]["podSelector"] == {
        "matchExpressions": [
            {
                "key": "app.kubernetes.io/component",
                "operator": "In",
                "values": ["api", "serving-scope-worker", "user-serving-worker"],
            }
        ]
    }
    assert policy["spec"]["egress"] == [
        {
            "to": [{"ipBlock": {"cidr": "10.43.0.1/32"}}],
            "ports": [{"protocol": "TCP", "port": 443}],
        },
        {
            "to": [{"ipBlock": {"cidr": "10.1.92.12/32"}}],
            "ports": [{"protocol": "TCP", "port": 6443}],
        },
    ]
    assert result["kubernetes_api_network_pin"] == {
        "service_uid": "6ca9fa67-24d5-4e36-b470-fa3dccf935c5",
        "service_ip": "10.43.0.1",
        "service_port": 443,
        "endpoint_slice_uid": "fb6c9bbc-d265-4695-a0c2-4aa321a28b47",
        "endpoint_ip": "10.1.92.12",
        "endpoint_port": 6443,
    }


def test_rejects_reuse_and_bad_route_identity(tmp_path, manifest):
    args = arguments(tmp_path, manifest)
    render(args)
    with pytest.raises(FileExistsError):
        render(args)
    bad = arguments(tmp_path, manifest)
    bad.output_directory = str(tmp_path / "other")
    bad.route_namespace_uid = "not-a-uuid"
    with pytest.raises(ValueError):
        render(bad)
