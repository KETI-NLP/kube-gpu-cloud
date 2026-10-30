import argparse
import json
import time
from pathlib import Path

import uvicorn
from gpu_platform_evidence.release_authority import PROFILES as RELEASE_PROFILES

from gpu_platform.adapters.access_signer import LocalAccessSigner
from gpu_platform.adapters.agent_runtime import RoutedRuntime
from gpu_platform.adapters.cluster_reader import read_cluster_snapshot
from gpu_platform.adapters.cluster_signer import LocalClusterSigner
from gpu_platform.adapters.fake_runtime import DurableFakeRuntime
from gpu_platform.adapters.gateway_tls import GatewayTLS
from gpu_platform.adapters.native_watch import NativeWatch
from gpu_platform.adapters.object_provider import (
    KubernetesObjectProvider,
    ProviderConfig,
    load_reader_provider,
)
from gpu_platform.adapters.observation_archive_store import LocalObservationArchive
from gpu_platform.adapters.oidc import OidcConfig, OidcVerifier
from gpu_platform.adapters.pilot_serving_gateway import PilotServingGateway
from gpu_platform.adapters.pod_logs import PodLogs
from gpu_platform.adapters.postgres.allocation_authority import (
    PostgresAllocationSnapshotProvider,
)
from gpu_platform.adapters.postgres.bootstrap import create_tokens, seed
from gpu_platform.adapters.postgres.database import (
    Database,
    migrate,
    migrate_pilot,
    verify_pilot_role,
)
from gpu_platform.adapters.postgres.release_authority import PostgresReleaseFactProvider
from gpu_platform.adapters.serving_control_tls import ServingControlTLS
from gpu_platform.adapters.serving_scope_provisioner import KubernetesServingScopeProvisioner
from gpu_platform.adapters.user_serving_catalog import RegisteredUserLwsRuntime, UserServingCatalog
from gpu_platform.application.cluster_sessions import validate_cluster_signers
from gpu_platform.application.service import Service
from gpu_platform.application.serving_release_candidates import ServingReleaseCandidateAdapter
from gpu_platform.application.serving_scopes import ServingScopeWorker
from gpu_platform.application.serving_usage_candidates import ServingUsageCandidateAdapter
from gpu_platform.application.user_serving_routes import RegisteredUserServingWorker
from gpu_platform.application.worker import Worker
from gpu_platform.domain.models import Problem
from gpu_platform.entrypoints.deployment_config import (
    PROCESS_ROLES,
    load,
    serving_authority_contract,
)
from gpu_platform.transport.api import create_app


class RegisteredOnlyRuntime:
    def apply(self, delivery):
        raise Problem("RuntimeRouteMissing", 409, "현재 등록된 실행 agent route가 필요합니다.")

    def observe(self, attempt_id):
        raise Problem("RuntimeRouteMissing", 409, "현재 등록된 실행 agent route가 필요합니다.")


def serving_authority_adapters(uow, contract):
    if contract is None:
        return None, None
    if contract != "postgres-current-head-v1":
        raise ValueError("unsupported serving authority provider")
    usage = ServingUsageCandidateAdapter(
        PostgresAllocationSnapshotProvider(uow), frozenset({"allocation-authority-v1"})
    )
    release = ServingReleaseCandidateAdapter(
        usage,
        PostgresReleaseFactProvider(uow),
        {
            "launch_fence": frozenset({RELEASE_PROFILES["launch_fence"]}),
            "independent_deadline": frozenset({RELEASE_PROFILES["independent_deadline"]}),
            "physical_release": frozenset({RELEASE_PROFILES["physical_release"]}),
        },
    )
    return usage, release


def build(config, enable_access_issuer=True):
    if config.get("profile") not in {"local", "pilot"}:
        raise RuntimeError("Unknown deployment profile")
    authority = serving_authority_contract(
        config.get("serving_authority"), profile=config["profile"]
    )
    auth_mode = config.get("auth_mode", "local-development")
    if auth_mode not in {"local-development", "oidc-access-token"}:
        raise ValueError("Unknown authentication mode")
    if (auth_mode == "oidc-access-token") != bool(config.get("oidc")):
        raise ValueError("OIDC settings and explicit auth_mode must agree")
    if config["profile"] == "pilot" and (
        auth_mode != "oidc-access-token"
        or config.get("runtime_mode") != "registered-agents-only"
        or not config.get("api_tls")
    ):
        raise ValueError("Pilot requires OIDC, API TLS and registered-agent-only runtime")
    gateway = (
        GatewayTLS.load(
            config["gateway_tls"],
            pilot_api_tls=config["api_tls"] if config["profile"] == "pilot" else None,
        )
        if enable_access_issuer and config.get("gateway_tls")
        else None
    )
    verifier = OidcVerifier(OidcConfig(**config["oidc"])) if config.get("oidc") else None
    signer = (
        LocalAccessSigner.load(config["access_issuer"])
        if enable_access_issuer and config.get("access_issuer")
        else None
    )
    provider = (
        load_reader_provider(config["reader_provider"])
        if enable_access_issuer and config.get("reader_provider")
        else None
    )
    log_provider = (
        KubernetesObjectProvider(ProviderConfig.load(config["log_provider"]))
        if enable_access_issuer and config.get("log_provider")
        else None
    )
    if provider and provider.config.contract == "restricted-log-v1":
        raise ValueError("log identity cannot replace the summary reader")
    if log_provider and (
        log_provider.config.contract != "restricted-log-v1"
        or not provider
        or any(
            log_provider.descriptor()[k] == provider.descriptor()[k]
            for k in ("id", "service_account_uid", "token_sha256")
        )
    ):
        raise ValueError("independent dedicated log provider required")
    cluster_signer = (
        LocalClusterSigner.load(config["cluster_issuer"])
        if enable_access_issuer and config.get("cluster_issuer")
        else None
    )
    validate_cluster_signers(signer, cluster_signer)
    archive = (
        LocalObservationArchive(**config["observation_archive"])
        if config.get("observation_archive")
        else None
    )
    user_catalog = (
        UserServingCatalog.load(config["user_serving_catalog"])
        if config.get("user_serving_catalog")
        else None
    )
    control = None
    pilot_control = None
    try:
        if "serving_control_gateway" in config:
            if config["profile"] != "pilot" or any(
                k in config for k in ("serving_control_tls", "gateway_tls")
            ):
                raise ValueError("pilot control gateway requires its existing pilot listener/DB")
            pilot_control = PilotServingGateway.load(
                config["serving_control_gateway"],
                user_catalog,
                database_url=config["database_url"],
                database_ca_file=config["database_ca_file"],
                oidc=config["oidc"],
                api_tls=config["api_tls"],
            )
        if config.get("serving_control_tls"):
            if config.get("gateway_tls") or config.get("database_url"):
                raise ValueError("control TLS derives its own database URL and API listener")
            control = ServingControlTLS.load(config["serving_control_tls"], user_catalog)
        db = Database(
            control.database_url
            if control
            else pilot_control.database_url
            if pilot_control
            else config["database_url"],
            archive_store=archive,
            identity_verifier=verifier,
        )
    except Exception:
        if user_catalog:
            user_catalog.close()
        raise
    if user_catalog:
        user_catalog.uow = db.uow
        selected_control = control or pilot_control
        user_catalog.control_binding = (
            selected_control.binding.model_dump(mode="json") if selected_control else None
        )
    usage_candidates, release_candidates = serving_authority_adapters(db.uow, authority)
    app = create_app(
        Service(db.uow),
        db.run,
        config["cursor_secret"],
        config["profile"],
        readiness=db.ready,
        user_serving_catalog=user_catalog,
        serving_usage_candidates=usage_candidates,
        serving_release_candidates=release_candidates,
        access_signer=signer,
        cluster_signer=cluster_signer,
        cluster_reader=read_cluster_snapshot if cluster_signer and provider else None,
        reader_provider=provider,
        gateway_tls=gateway,
        log_provider=log_provider,
        log_factory=PodLogs if gateway and cluster_signer and provider and log_provider else None,
        watch_factory=NativeWatch
        if gateway
        and cluster_signer
        and provider
        and provider.config.contract == "restricted-watch-v2"
        else None,
    )
    app.state.user_serving_catalog = user_catalog
    app.state.serving_control_tls = control
    return db, app


def _user_serving_worker_context(config):
    if not config.get("user_serving_catalog"):
        raise ValueError("user_serving_catalog configuration required")
    if "serving_control_gateway" in config:
        if config.get("profile") != "pilot" or any(
            k in config for k in ("serving_control_tls", "gateway_tls")
        ):
            raise ValueError("pilot control gateway requires the selected pilot worker role")
        catalog = UserServingCatalog.load(config["user_serving_catalog"])
        try:
            gateway = PilotServingGateway.load(
                config["serving_control_gateway"],
                catalog,
                database_url=config["database_url"],
                database_ca_file=config["database_ca_file"],
                oidc=config["oidc"],
            )
            db = Database(gateway.database_url, max_size=4)
        except Exception:
            catalog.close()
            raise
        catalog.uow = db.uow
        catalog.control_binding = gateway.binding.model_dump(mode="json")
        return db, catalog
    if "serving_control_tls" in config:
        if config.get("gateway_tls") or config.get("database_url"):
            raise ValueError("control TLS derives its own database URL")
        catalog = UserServingCatalog.load(config["user_serving_catalog"])
        try:
            control = ServingControlTLS.load(config["serving_control_tls"], catalog)
            db = Database(control.database_url, max_size=4)
        except Exception:
            catalog.close()
            raise
        catalog.uow = db.uow
        catalog.control_binding = control.binding.model_dump(mode="json")
        return db, catalog
    db = Database(config["database_url"], max_size=4)
    try:
        catalog = UserServingCatalog.load(config["user_serving_catalog"], uow=db.uow)
    except Exception:
        db.close()
        raise
    return db, catalog


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "command",
        choices=[
            "init",
            "api",
            "worker",
            "user-serving-worker",
            "serving-scope-worker",
            "openapi",
            "migrate",
            "check",
        ],
    )
    parser.add_argument("--config", type=Path, default=Path(".local/config.json"))
    parser.add_argument("--port", type=int)
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    try:
        config = load(args.config, args.command)
    except Exception as error:
        parser.error(type(error).__name__ + ": deployment configuration failed")
    if args.command == "init":
        if config.get("profile") != "local":
            parser.error("Pilot initialization requires explicit migrate and bootstrap commands")
        if config.get("auth_mode", "local-development") != "local-development" or config.get(
            "oidc"
        ):
            parser.error("OIDC mode cannot create local fixture identities; provision explicitly")
        migrate(config["database_url"])
        seed(config["database_url"], create_tokens(args.config.parent), config["profile"])
        print(
            "Local schema and identities ready. Credential files are in " + str(args.config.parent)
        )
        return
    if args.command == "migrate":
        if config.get("profile") != "pilot":
            parser.error("The migration command requires the explicit pilot profile")
        try:
            migrate_pilot(config["database_url"], config["database_principals"])
            for role in PROCESS_ROLES[1:]:
                role_config = load(args.config, role)
                verify_pilot_role(role_config["database_url"], config["database_principals"], role)
        except Exception as error:
            parser.error(type(error).__name__ + ": pilot migration failed")
        print(
            json.dumps(
                {
                    "deployment_id": config["deployment_id"],
                    "schema_version": config["schema_version"],
                    "runtime_roles_verified": len(PROCESS_ROLES) - 1,
                },
                sort_keys=True,
            )
        )
        return
    if args.command == "check":
        if config.get("profile") != "pilot":
            parser.error("The deployment check requires the explicit pilot profile")
        try:
            checked = {
                role: verify_pilot_role(
                    load(args.config, role)["database_url"], config["database_principals"], role
                )
                for role in PROCESS_ROLES
            }
        except Exception as error:
            parser.error(type(error).__name__ + ": pilot deployment check failed")
        print(
            json.dumps(
                {
                    "deployment_id": config["deployment_id"],
                    "profile": "pilot",
                    "schema_version": config["schema_version"],
                    "database_roles_ready": len(checked),
                    "release_manifest_sha256": config["release"]["manifest_sha256"],
                },
                sort_keys=True,
            )
        )
        return
    if args.command in {"api", "openapi"}:
        db, app = build(config, enable_access_issuer=args.command == "api")
        try:
            if args.command == "openapi":
                print(json.dumps(app.openapi(), indent=2, sort_keys=True))
                return
            tls = {}
            host, port = "127.0.0.1", args.port or 8000
            if config["profile"] == "pilot":
                if args.port is not None:
                    raise ValueError("Pilot API listener is pinned by configuration")
                host, port = config["api_tls"]["listen_host"], config["api_tls"]["listen_port"]
                tls = {
                    "ssl_certfile": config["api_tls"]["cert_file"],
                    "ssl_keyfile": config["api_tls"]["key_file"],
                }
            control = app.state.serving_control_tls
            if control:
                host, port = "0.0.0.0", control.binding.control_plane.listen_port
                tls = {"ssl_certfile": control.cert_file, "ssl_keyfile": control.key_file}
            if config.get("gateway_tls") and config["profile"] != "pilot":
                gateway = GatewayTLS.load(config["gateway_tls"])
                if gateway.origin != f"https://127.0.0.1:{port}":
                    raise ValueError("Gateway origin must match the API listener port")
                tls = {"ssl_certfile": gateway.cert_file, "ssl_keyfile": gateway.key_file}
            uvicorn.run(
                app,
                host=host,
                port=port,
                access_log=False,
                proxy_headers=False,
                timeout_graceful_shutdown=5,
                **tls,
            )
        except KeyboardInterrupt:
            pass
        finally:
            if app.state.user_serving_catalog is not None:
                app.state.user_serving_catalog.close()
            db.close()
        return

    if args.command == "user-serving-worker":
        db, catalog = _user_serving_worker_context(config)
    else:
        db = Database(config["database_url"], max_size=4)
        catalog = None
    scope_runtime = None
    try:
        if args.command == "user-serving-worker":
            assert catalog is not None
            runtime = RegisteredUserLwsRuntime(db.uow, catalog)
            serving_worker = RegisteredUserServingWorker(db.uow, runtime, authority=runtime)
            while True:
                serving_worker.reconcile()
                worked = serving_worker.once()
                if args.once:
                    break
                if not worked:
                    time.sleep(0.25)
        elif args.command == "serving-scope-worker":
            if not config.get("serving_scope_provisioner"):
                raise ValueError("serving_scope_provisioner configuration required")
            scope_runtime = KubernetesServingScopeProvisioner.load(
                config["serving_scope_provisioner"]
            )
            scope_worker = ServingScopeWorker(db.uow, scope_runtime)
            while True:
                worked = scope_worker.once()
                if args.once:
                    break
                if not worked:
                    time.sleep(0.25)
        else:
            fallback = (
                DurableFakeRuntime(config["database_url"])
                if config["profile"] == "local"
                else RegisteredOnlyRuntime()
            )
            worker = Worker(
                db.uow,
                RoutedRuntime(db.uow, fallback),
            )
            if args.once:
                worker.cycle()
            else:
                next_reconcile = 0.0
                while True:
                    if time.monotonic() >= next_reconcile:
                        worker.reconcile()
                        next_reconcile = time.monotonic() + 30
                    if not worker.cycle():
                        time.sleep(0.25)
    except KeyboardInterrupt:
        pass
    finally:
        if scope_runtime is not None:
            scope_runtime.close()
        if catalog is not None:
            catalog.close()
        db.close()


if __name__ == "__main__":
    main()
