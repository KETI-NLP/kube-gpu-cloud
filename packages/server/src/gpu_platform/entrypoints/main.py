import argparse
import json
import time
from pathlib import Path

import uvicorn

from gpu_platform.adapters.access_signer import LocalAccessSigner
from gpu_platform.adapters.agent_runtime import RoutedRuntime
from gpu_platform.adapters.cluster_reader import read_cluster_snapshot
from gpu_platform.adapters.cluster_signer import LocalClusterSigner
from gpu_platform.adapters.fake_runtime import DurableFakeRuntime
from gpu_platform.adapters.gateway_tls import GatewayTLS
from gpu_platform.adapters.native_watch import NativeWatch
from gpu_platform.adapters.object_provider import KubernetesObjectProvider, ProviderConfig
from gpu_platform.adapters.observation_archive_store import LocalObservationArchive
from gpu_platform.adapters.oidc import OidcConfig, OidcVerifier
from gpu_platform.adapters.pod_logs import PodLogs
from gpu_platform.adapters.postgres.bootstrap import create_tokens, seed
from gpu_platform.adapters.postgres.database import Database, migrate
from gpu_platform.adapters.serving_control_tls import ServingControlTLS
from gpu_platform.adapters.serving_scope_provisioner import KubernetesServingScopeProvisioner
from gpu_platform.adapters.user_serving_catalog import RegisteredUserLwsRuntime, UserServingCatalog
from gpu_platform.application.cluster_sessions import validate_cluster_signers
from gpu_platform.application.service import Service
from gpu_platform.application.serving_scopes import ServingScopeWorker
from gpu_platform.application.user_serving_routes import RegisteredUserServingWorker
from gpu_platform.application.worker import Worker
from gpu_platform.transport.api import create_app


def build(config, enable_access_issuer=True):
    if config.get("profile") != "local":
        raise RuntimeError("Production authentication and runtime are not implemented")
    auth_mode = config.get("auth_mode", "local-development")
    if auth_mode not in {"local-development", "oidc-access-token"}:
        raise ValueError("Unknown authentication mode")
    if (auth_mode == "oidc-access-token") != bool(config.get("oidc")):
        raise ValueError("OIDC settings and explicit auth_mode must agree")
    verifier = OidcVerifier(OidcConfig(**config["oidc"])) if config.get("oidc") else None
    signer = (
        LocalAccessSigner.load(config["access_issuer"])
        if enable_access_issuer and config.get("access_issuer")
        else None
    )
    provider = (
        KubernetesObjectProvider(ProviderConfig.load(config["reader_provider"]))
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
    gateway = (
        GatewayTLS.load(config["gateway_tls"])
        if enable_access_issuer and config.get("gateway_tls")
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
    try:
        if config.get("serving_control_tls"):
            if config.get("gateway_tls") or config.get("database_url"):
                raise ValueError("control TLS derives its own database URL and API listener")
            control = ServingControlTLS.load(config["serving_control_tls"], user_catalog)
        db = Database(
            control.database_url if control else config["database_url"],
            archive_store=archive,
            identity_verifier=verifier,
        )
    except Exception:
        if user_catalog:
            user_catalog.close()
        raise
    if user_catalog:
        user_catalog.uow = db.uow
        user_catalog.control_binding = control.binding.model_dump(mode="json") if control else None
    app = create_app(
        Service(db.uow),
        db.run,
        config["cursor_secret"],
        config["profile"],
        user_serving_catalog=user_catalog,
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
        ],
    )
    parser.add_argument("--config", type=Path, default=Path(".local/config.json"))
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    if config.get("profile") != "local":
        parser.error("Only local-development profile is implemented")
    if args.command == "init":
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
    db, app = build(config, enable_access_issuer=args.command == "api")
    scope_runtime = None
    try:
        if args.command == "api":
            tls = {}
            host, port = "127.0.0.1", args.port
            control = app.state.serving_control_tls
            if control:
                host, port = "0.0.0.0", control.binding.control_plane.listen_port
                tls = {"ssl_certfile": control.cert_file, "ssl_keyfile": control.key_file}
            if config.get("gateway_tls"):
                gateway = GatewayTLS.load(config["gateway_tls"])
                if gateway.origin != f"https://127.0.0.1:{args.port}":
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
        elif args.command == "user-serving-worker":
            catalog = app.state.user_serving_catalog
            if catalog is None:
                raise ValueError("user_serving_catalog configuration required")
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
        elif args.command == "openapi":
            print(json.dumps(app.openapi(), indent=2, sort_keys=True))
        else:
            db.close()
            db = Database(config["database_url"], max_size=4)
            worker = Worker(
                db.uow, RoutedRuntime(db.uow, DurableFakeRuntime(config["database_url"]))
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
        if app.state.user_serving_catalog is not None:
            app.state.user_serving_catalog.close()
        db.close()


if __name__ == "__main__":
    main()
