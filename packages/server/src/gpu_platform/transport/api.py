import base64
import hashlib
import hmac
import json
import os
import re
import time
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from uuid import UUID, uuid4

import psycopg
from fastapi import FastAPI, Header, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from gpu_platform_contracts.incident_pre_native import MAX_REQUEST_BYTES
from psycopg_pool import PoolTimeout

from gpu_platform.application.api_keys import ScopedApiKeyStore, register_api_key_routes
from gpu_platform.application.artifact_registry import register_artifact_registry_routes
from gpu_platform.application.autonomous_reconciler import register_autonomous_reconciler_routes
from gpu_platform.application.autopilot import AutopilotController, register_autopilot_routes
from gpu_platform.application.billing_reports import register_billing_report_routes
from gpu_platform.application.blueprints import register_blueprint_routes
from gpu_platform.application.bottleneck_profiler import register_bottleneck_profiler_routes
from gpu_platform.application.calendar_reservations import register_calendar_reservation_routes
from gpu_platform.application.chaos_carbon import register_chaos_carbon_routes
from gpu_platform.application.chatops_federation import register_chatops_federation_routes
from gpu_platform.application.cluster_monitor import register_cluster_monitor_routes
from gpu_platform.application.cluster_optimizer import register_cluster_optimizer_routes
from gpu_platform.application.cluster_registry import register_cluster_registry_routes
from gpu_platform.application.cluster_sessions import validate_cluster_signers
from gpu_platform.application.compliance_netpol import register_compliance_netpol_routes
from gpu_platform.application.container_registries import register_container_registry_routes
from gpu_platform.application.credits import CreditService
from gpu_platform.application.distributed_and_storage_engine import (
    register_distributed_and_storage_routes,
)
from gpu_platform.application.dx_volumes_secrets import register_dx_volumes_secrets_routes
from gpu_platform.application.fair_share import register_fair_share_routes
from gpu_platform.application.finops_and_drift import register_finops_drift_routes
from gpu_platform.application.finops_slo import register_finops_slo_routes
from gpu_platform.application.fleet_broker import register_fleet_broker_routes
from gpu_platform.application.fleet_packing_and_convenience import (
    register_fleet_packing_and_convenience_routes,
)
from gpu_platform.application.freedom_and_apps import register_freedom_and_apps_routes
from gpu_platform.application.gateway_and_experiments import register_gateway_and_experiment_routes
from gpu_platform.application.gitops_operator import register_gitops_operator_routes
from gpu_platform.application.governance_and_capacity import register_governance_and_capacity_routes
from gpu_platform.application.gpu_health import register_gpu_health_routes
from gpu_platform.application.grants_and_admin_ops import register_grants_and_admin_ops_routes
from gpu_platform.application.guardrail_profiles import register_guardrail_profile_routes
from gpu_platform.application.iam_policy import register_iam_policy_routes
from gpu_platform.application.k8s_actuation import register_k8s_actuation_routes
from gpu_platform.application.llmops_flywheel import register_llmops_flywheel_routes
from gpu_platform.application.mcp_http import register_mcp_http_routes
from gpu_platform.application.mig_fractional import register_mig_routes
from gpu_platform.application.migration_and_evals import register_migration_and_eval_routes
from gpu_platform.application.multimodal_and_reconciler import (
    register_multimodal_and_reconciler_routes,
)
from gpu_platform.application.nextgen_workloads import register_nextgen_workload_routes
from gpu_platform.application.node_governance_and_logs import (
    register_node_governance_and_logs_routes,
)
from gpu_platform.application.ops_hub import register_ops_hub_routes
from gpu_platform.application.org_teams import register_org_team_routes
from gpu_platform.application.real_execution_engine import register_real_execution_engine_routes
from gpu_platform.application.scheduling_policy import register_scheduling_policy_routes
from gpu_platform.application.security_guardrails import register_security_guardrail_routes
from gpu_platform.application.self_service_and_docs import register_self_service_and_docs_routes
from gpu_platform.application.service import Service
from gpu_platform.application.serving_intelligence import register_serving_intelligence_routes
from gpu_platform.application.smart_gpu_allocator import register_smart_gpu_allocator_routes
from gpu_platform.application.state_store import PlatformStateStore, resolve_state_store
from gpu_platform.application.sweeps_elastic import register_sweep_elastic_routes
from gpu_platform.application.telemetry_anomaly import register_telemetry_anomaly_routes
from gpu_platform.application.telemetry_ops import register_telemetry_ops_routes
from gpu_platform.application.topology_cache import register_topology_cache_routes
from gpu_platform.application.training_algorithms import register_training_algorithm_routes
from gpu_platform.application.user_accounts import register_user_account_routes
from gpu_platform.application.user_activity_analytics import register_user_activity_analytics_routes
from gpu_platform.application.ux_and_developer_suite import register_ux_developer_suite_routes
from gpu_platform.application.workflows_dag import register_workflow_dag_routes
from gpu_platform.application.workspaces import WorkspaceManager, register_workspace_routes
from gpu_platform.application.workspaces_and_metrics import register_workspaces_and_metrics_routes
from gpu_platform.domain.models import Problem
from gpu_platform.domain.profiles import PROFILES
from gpu_platform.transport.access_credentials import register_access_credentials
from gpu_platform.transport.access_leases import register_access_leases
from gpu_platform.transport.administration import register_administration
from gpu_platform.transport.agents import register_agents
from gpu_platform.transport.audit_sink import register_audit_export_route
from gpu_platform.transport.authority_sources import register_authority_sources
from gpu_platform.transport.checkpoints import register_checkpoints
from gpu_platform.transport.cluster_access import register_cluster_access
from gpu_platform.transport.credits import register_credits
from gpu_platform.transport.dashboard import register_dashboard_route
from gpu_platform.transport.enforcement import PolicyEnforcementMiddleware
from gpu_platform.transport.execution_objects import register_execution_objects
from gpu_platform.transport.inventory import register_inventory
from gpu_platform.transport.investigations import register_investigations
from gpu_platform.transport.invocation_recovery import register_invocation_recovery
from gpu_platform.transport.kubernetes_reader import register_kubernetes_reader, status_response
from gpu_platform.transport.observability import (
    MetricsRegistry,
    ObservabilityMiddleware,
    default_rate_limiter,
    register_observability_routes,
)
from gpu_platform.transport.observation_archive import register_observation_archive
from gpu_platform.transport.observation_review import register_observation_review
from gpu_platform.transport.observations import register_observations
from gpu_platform.transport.openai_batches import register_openai_batch_canary_routes
from gpu_platform.transport.openai_gateway import (
    ScaleToZeroTracker,
    register_openai_gateway_routes,
)
from gpu_platform.transport.pod_logs import register_pod_logs
from gpu_platform.transport.private_headers import PrivateHeaders
from gpu_platform.transport.reader_providers import register_reader_providers
from gpu_platform.transport.recovery import register_recovery
from gpu_platform.transport.reports import register_reports
from gpu_platform.transport.request_credential import RequestCredential
from gpu_platform.transport.runtime_permissions import register_runtime_permissions
from gpu_platform.transport.schemas import (
    FAKE_POOL,
    FAKE_TEMPLATE,
    Accepted,
    Cancel,
    OperationView,
    QuotaUpdate,
    Submit,
    UsageView,
    WorkloadPage,
    WorkloadView,
)
from gpu_platform.transport.serving import register_serving_deployments, register_serving_plans
from gpu_platform.transport.serving_backends import register_serving_backends
from gpu_platform.transport.serving_invocations import register_serving_invocations
from gpu_platform.transport.serving_metering import register_serving_metering
from gpu_platform.transport.serving_observations import register_serving_observations
from gpu_platform.transport.snapshot_follow import register_snapshot_follow
from gpu_platform.transport.tracing import OtlpSpanExporter, TracingMiddleware, current_trace
from gpu_platform.transport.user_checkpoints import register_user_checkpoints
from gpu_platform.transport.user_workloads import register_user_workloads, validate_user_json

CAPABILITIES = {
    "user_serving_intents": "experimental-lws-draft-reservation-compiler-v1",
    "user_cpu_execution": "experimental-dedicated-agent-container-v1-max60s",
    "user_cpu_references": "operator-pinned-pvc-pv-immutable-secret-v1",
    "user_cpu_routing": "operator-scoped-immutable-route-v1",
    "user_workload_submissions": "experimental-durable-not-admitted-v1",
    "user_workload_reservations": "experimental-accounting-only-v1",
    "observation_archive": "experimental-local-archive-v1",
    "observation_review": "experimental-context-retention-v1",
    "observation_retention": "experimental-signed-projection-v1",
    "user_serving_observation_links": "experimental-runtime-observation-link-v1",
    "reader_provider_management": "experimental-verified-upstream-v1",
    "inventory_attempt_links": "experimental-operator-context-v1",
    "inventory_management": "experimental-reviewed-scope-v1",
    "execution_mode": "fake",
    "cpu_job_adapter": "experimental-cpu-smoke-tested",
    "fake_prepare_cancel": True,
    "kubernetes": False,
    "gpu_execution": False,
    "multi_node_training": False,
    "serving": False,
    "user_serving_dispatch": "experimental-registered-group-start-v1",
    "user_serving_prepare": "experimental-operator-placement-v1",
    "user_serving_placement_registry": "experimental-durable-approval-v1",
    "user_serving_scope_provisioning": "experimental-durable-plan-worker-v1",
    "user_serving_drain": "experimental-bounded-drain-v1",
    "user_serving_invocations": "experimental-registered-json-https-v1",
    "serving_invocations": "experimental-contract-backend-disabled-v1",
    "serving_plan_validation": "experimental-volcano-lws-v1",
    "serving_draft_management": "experimental-intent-preflight-v1",
    "cluster_access": False,
    "execution_object_evidence": "experimental-journal-uid-v1",
    "access_lease_management": "experimental-metadata-v1",
    "quota_admission": True,
    "allocation_accounting": True,
    "report_delivery": False,
    "report_relay": "experimental-local-spool",
    "pod_report_delivery": "experimental-ddp-template-v2-pod-log-tested",
    "checkpoint_restore": "experimental-ddp-template-v3-rank-pvc-tested",
    "checkpoint_reporting": "experimental-ddp-template-v5-clusterip-tested",
    "volcano_checkpoint_reporting": "experimental-template-v3-rank-pvc-tested",
    "lineage_query": True,
    "collector_retirement": "experimental-fixed-pod-v1",
    "progress_query": True,
    "phase_eta": True,
    "simulated_allocation": True,
    "time_limits": True,
    "offline_deadline": False,
    "period_budget": False,
    "credit_budget": False,
    "credit_management": True,
    "observation_investigations": True,
    "manual_accounting_adjustments": False,
    "identity_management": True,
    "audit_read": True,
    "workload_diagnostics": True,
    "agent_transport": True,
    "agent_runtime": "local-simulated",
    "oidc": False,
    "auth_mode": "local-development",
    "protocol": "1.0",
}


class BodyLimit:
    _pre_native_path = re.compile(
        r"/api/v1/user-serving-deployments/"
        r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"
        r"/incident/pre-native-probe"
    )

    def __init__(self, app, limit=65536, *, incident_pre_native_limit=None):
        self.app, self.limit = app, limit
        self.incident_pre_native_limit = incident_pre_native_limit

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        limit = self.limit
        if (
            self.incident_pre_native_limit is not None
            and scope.get("method") == "POST"
            and self._pre_native_path.fullmatch(scope.get("path", ""))
        ):
            limit = self.incident_pre_native_limit
        messages = []
        total = 0
        while True:
            msg = await receive()
            if msg["type"] == "http.disconnect":
                return
            total += len(msg.get("body", b""))
            if total > limit:
                response = JSONResponse(
                    {"error": {"code": "PayloadTooLarge", "retryable": False}}, status_code=413
                )
                return await response(scope, receive, send)
            messages.append(msg)
            if not msg.get("more_body", False):
                break

        if total and scope.get("path", "").startswith(
            ("/api/v1/user-workload", "/api/v1/user-serving-deployments")
        ):
            try:
                validate_user_json(b"".join(m.get("body", b"") for m in messages))
            except (ValueError, RecursionError):
                response = JSONResponse(
                    {"error": {"code": "InvalidInput", "retryable": False}}, status_code=422
                )
                return await response(scope, receive, send)

        async def replay():
            if messages:
                return messages.pop(0)
            return await receive()

        return await self.app(scope, replay, send)


def create_app(
    service: Service,
    run,
    cursor_secret: str,
    profile: str = "local",
    access_signer=None,
    reader_provider=None,
    cluster_signer=None,
    cluster_reader=None,
    gateway_tls=None,
    watch_factory=None,
    log_provider=None,
    log_factory=None,
    completion_backend=None,
    completion_catalog=None,
    termination_verifier=None,
    user_serving_catalog=None,
    readiness=None,
    serving_usage_candidates=None,
    serving_release_candidates=None,
    rate_limiter=None,
    metrics_token: str | None = None,
    metrics_cache_ttl_s: float | None = None,
    span_exporter: OtlpSpanExporter | None = None,
    openai_tracker: ScaleToZeroTracker | None = None,
    workspace_manager: WorkspaceManager | None = None,
    autopilot_controller: AutopilotController | None = None,
    api_key_store: ScopedApiKeyStore | None = None,
    pii_guardrail_mode: str | None = None,
    ui_enabled: bool | None = None,
    state_store: PlatformStateStore | None = None,
    enforce_image_policy: bool | None = None,
    operator_allowed_cidrs: str | None = None,
) -> FastAPI:
    if profile not in {"local", "pilot"} or len(cursor_secret) < 32:
        raise RuntimeError("Explicit supported profile and cursor key >=32 required")

    @asynccontextmanager
    async def lifespan(app):
        auto_enabled = os.environ.get("GPU_PLATFORM_AUTOPILOT_ENABLED", "false").lower() == "true"
        if auto_enabled and hasattr(app.state, "autopilot"):
            app.state.autopilot.start()
        if hasattr(app.state, "autonomous_reconciler"):
            app.state.autonomous_reconciler.start()
        try:
            yield
        finally:
            if hasattr(app.state, "autonomous_reconciler"):
                await app.state.autonomous_reconciler.stop()
            if hasattr(app.state, "autopilot"):
                app.state.autopilot.stop()
            app.state.follow_calls.close()

    app = FastAPI(title="GPU Platform local development API", version="0.1.0", lifespan=lifespan)
    metrics_registry = MetricsRegistry()
    active_limiter = default_rate_limiter() if rate_limiter is None else rate_limiter
    active_exporter = OtlpSpanExporter() if span_exporter is None else span_exporter
    active_state_store = (
        state_store if state_store is not None else resolve_state_store(service.uow)
    )
    app.state.metrics_registry = metrics_registry
    app.state.span_exporter = active_exporter
    app.state.state_store = active_state_store
    app.add_middleware(BodyLimit, incident_pre_native_limit=MAX_REQUEST_BYTES)
    app.add_middleware(PrivateHeaders)
    app.add_middleware(RequestCredential)
    app.add_middleware(
        PolicyEnforcementMiddleware,
        operator_cidrs=operator_allowed_cidrs,
        enforce_image_policy=enforce_image_policy,
    )
    app.add_middleware(ObservabilityMiddleware, registry=metrics_registry, limiter=active_limiter)
    app.add_middleware(TracingMiddleware, exporter=active_exporter)
    register_dashboard_route(app, enabled=ui_enabled)

    @app.exception_handler(Problem)
    async def problem_handler(request, error):
        headers = {"Retry-After": "1"} if error.retryable else {}
        if error.status == 401:
            headers["WWW-Authenticate"] = "Bearer"
        trace = current_trace()
        return JSONResponse(
            {
                "error": {
                    "code": error.code,
                    "message": error.message,
                    "retryable": error.retryable,
                    "correlation_id": (
                        str(UUID(hex=trace.trace_id)) if trace is not None else str(uuid4())
                    ),
                }
            },
            status_code=error.status,
            headers=headers,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_handler(request, error):
        if request.url.path.startswith(
            ("/api/v1/user-workload", "/api/v1/user-serving-deployments")
        ):
            return JSONResponse(
                {"error": {"code": "InvalidInput", "retryable": False}}, status_code=422
            )
        if request.url.path.startswith("/kubernetes/"):
            return status_response(400, "BadRequest", "잘못된 Kubernetes 요청입니다.")
        return JSONResponse(
            {
                "error": {
                    "code": "InvalidInput",
                    "retryable": False,
                    "field_errors": [
                        {"path": list(e["loc"]), "code": e["type"]} for e in error.errors()
                    ],
                }
            },
            status_code=422,
        )

    @app.exception_handler(psycopg.Error)
    @app.exception_handler(PoolTimeout)
    async def database_error(request, error):
        if request.url.path.startswith("/kubernetes/"):
            return status_response(503, "ServiceUnavailable", "현재 권한을 확인할 수 없습니다.")
        return JSONResponse(
            {"error": {"code": "DatabaseUnavailable", "retryable": True}},
            status_code=503,
            headers={"Retry-After": "1"},
        )

    def token(value):
        if not value or not value.startswith("Bearer ") or len(value) > 4096:
            raise Problem("Unauthenticated", 401, "Bearer credential이 필요합니다.")
        return value[7:]

    def key(value):
        if not value or len(value) > 128 or not value.isascii() or not value.isprintable():
            raise Problem("IdempotencyKeyRequired", 400, "1~128자 Idempotency-Key가 필요합니다.")
        return value

    def validate_spec(body):
        if body.template.id != (
            UUID(PROFILES[body.kind].template) if body.kind in PROFILES else FAKE_TEMPLATE
        ) or body.template.version not in (
            {1, 2, 3, 4, 5}
            if body.kind == "ddp-smoke"
            else {1, 2, 3}
            if body.kind == "ddp-volcano-smoke"
            else {1}
        ):
            raise Problem("UnsupportedTemplate", 422, "등록된 고정 template/pool만 지원합니다.")
        if body.kind in {"ddp-smoke", "ddp-volcano-smoke"} and body.parameters.epochs != 1:
            raise Problem(
                "UnsupportedDdpProfile", 422, "DDP smoke는 고정 검증 데이터와 step 수만 지원합니다."
            )
        if (body.checkpoint is not None) != (
            (body.kind == "ddp-smoke" and body.template.version in {3, 4, 5})
            or (body.kind == "ddp-volcano-smoke" and body.template.version == 3)
        ):
            raise Problem(
                "UnsupportedCheckpoint",
                422,
                "checkpoint 선택은 DDP v3/v4/v5 또는 Volcano v3에 필요합니다.",
            )
        if body.reporting.required or body.preemption.checkpoint_required:
            raise Problem(
                "UnsupportedCapability",
                422,
                "필수 보고와 선점용 checkpoint는 아직 지원하지 않습니다.",
            )

    def encode_cursor(actor, project, row):
        payload = json.dumps(
            {
                "actor": actor["id"],
                "tenant": actor["tenant_id"],
                "project": str(project),
                "created_at": row["created_at"].isoformat(),
                "id": str(row["id"]),
                "expires": int(time.time()) + 900,
            },
            sort_keys=True,
        ).encode()
        sig = hmac.new(cursor_secret.encode(), payload, hashlib.sha256).digest()
        return base64.urlsafe_b64encode(payload + sig).decode()

    def decode_cursor(value, actor, project):
        try:
            raw = base64.b64decode(value, altchars=b"-_", validate=True)
            payload, sig = raw[:-32], raw[-32:]
            if not hmac.compare_digest(
                sig, hmac.new(cursor_secret.encode(), payload, hashlib.sha256).digest()
            ):
                raise ValueError()
            item = json.loads(payload)
            if (item["actor"], item["tenant"], item["project"]) != (
                actor["id"],
                actor["tenant_id"],
                str(project),
            ) or item["expires"] < time.time():
                raise ValueError()
            return datetime.fromisoformat(item["created_at"]), UUID(item["id"])
        except (ValueError, KeyError, TypeError):
            raise Problem("InvalidCursor", 400, "cursor가 만료되거나 범위가 다릅니다.") from None

    @app.get("/health/live")
    def health():
        return {"status": "alive", "profile": profile}

    @app.get(
        "/health/ready",
        responses={503: {"description": "Database or exact schema is not ready"}},
    )
    def ready():
        try:
            if readiness is not None:
                readiness()
            return {"status": "ready", "profile": profile}
        except Exception:
            return JSONResponse({"status": "not-ready", "profile": profile}, status_code=503)

    @app.get("/api/v1/me")
    def me(authorization: str | None = Header(default=None)):
        return run(lambda: service.me(token(authorization)))

    @app.get("/api/v1/capabilities")
    def capabilities(authorization: str | None = Header(default=None)):
        actor = run(lambda: service.me(token(authorization)))
        enabled = run(lambda: CreditService(service.uow).mode(token(authorization)))["enabled"]
        return {
            **CAPABILITIES,
            "oidc": actor["auth_mode"] == "oidc-access-token",
            "auth_mode": actor["auth_mode"],
            "cluster_snapshot_follow": "experimental-sampled-ndjson-v1"
            if gateway_tls and cluster_signer and reader_provider and cluster_reader
            else False,
            "kubernetes_watch": "experimental-scoped-native-v2" if watch_factory else False,
            "pod_logs": "experimental-explicit-uid-json-v1"
            if log_factory and log_provider and gateway_tls
            else False,
            "kubernetes_reader": "experimental-loopback-tls-exec-v1"
            if gateway_tls and cluster_signer and reader_provider and cluster_reader
            else False,
            "cluster_reader": "experimental-session-snapshot-v1"
            if cluster_signer and reader_provider and cluster_reader
            else False,
            "access_credential_issuer": "experimental-local-probe-v1" if access_signer else False,
            "credit_budget": enabled,
            "period_budget": enabled,
            "credit_admission_supported": True,
            "physical_spending_ceiling": False,
            "credit_corrections": True,
            "signed_release_recovery": True,
            "ddp_release_recovery": "experimental-retained-two-rank-evidence",
            "accounting_reconciliation": True,
            "gpu_job_adapter": "experimental-single-gpu-smoke-tested",
            "ddp_job_adapter": "experimental-two-node-ddp-tested",
        }

    @app.get("/api/v1/projects")
    def projects(authorization: str | None = Header(default=None)):
        return run(lambda: service.projects(token(authorization)))

    @app.post("/api/v1/workloads:validate")
    def validate(body: Submit, authorization: str | None = Header(default=None)):
        credential = token(authorization)
        validate_spec(body)
        return run(
            lambda: service.validate(credential, body.model_dump(mode="json", exclude_none=True))
        )

    @app.post("/api/v1/workloads", status_code=202, response_model=Accepted)
    def submit(
        body: Submit,
        request: Request,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
    ):
        credential = token(authorization)
        validate_spec(body)
        result = run(
            lambda: service.submit(
                credential, body.model_dump(mode="json", exclude_none=True), key(idempotency_key)
            )
        )
        return JSONResponse(
            result,
            status_code=202,
            headers={"Location": result["links"]["operation"], "ETag": f'"{result["revision"]}"'},
        )

    @app.get("/api/v1/workloads/{workload_id}", response_model=WorkloadView)
    def workload(workload_id: UUID, authorization: str | None = Header(default=None)):
        result = run(lambda: service.workload(token(authorization), workload_id))
        return JSONResponse(
            WorkloadView.model_validate(result).model_dump(mode="json"),
            headers={"ETag": f'"{result["revision"]}"'},
        )

    @app.get("/api/v1/workloads", response_model=WorkloadPage)
    def workloads(
        project_id: UUID,
        limit: int = Query(default=50, ge=1, le=200),
        cursor: str | None = Query(default=None, max_length=2048),
        authorization: str | None = Header(default=None),
    ):
        credential = token(authorization)
        actor = run(lambda: service.me(credential))
        after = decode_cursor(cursor, actor, project_id) if cursor else None
        rows = run(lambda: service.workloads(credential, project_id, limit + 1, after))
        next_cursor = (
            encode_cursor(actor, project_id, rows[limit - 1]) if len(rows) > limit else None
        )
        return {"items": rows[:limit], "next_cursor": next_cursor, "observed_at": datetime.now(UTC)}

    @app.post("/api/v1/workloads/{workload_id}:cancel", status_code=202, response_model=Accepted)
    def cancel(
        workload_id: UUID,
        body: Cancel,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        credential = token(authorization)
        request_key = key(idempotency_key)
        if if_match is None:
            raise Problem("PreconditionRequired", 428, "If-Match가 필요합니다.")
        import re

        if not re.fullmatch(r'"[1-9][0-9]*"', if_match):
            raise Problem("InvalidRevision", 400, "If-Match는 따옴표로 감싼 양의 정수입니다.")
        result = run(
            lambda: service.cancel(
                credential, workload_id, body.reason, int(if_match[1:-1]), request_key
            )
        )
        return JSONResponse(
            result,
            status_code=202,
            headers={"Location": result["links"]["operation"], "ETag": f'"{result["revision"]}"'},
        )

    @app.get("/api/v1/operations/{operation_id}", response_model=OperationView)
    def operation(operation_id: UUID, authorization: str | None = Header(default=None)):
        return run(lambda: service.operation(token(authorization), operation_id))

    @app.get("/api/v1/usage", response_model=UsageView)
    def usage(project_id: UUID, authorization: str | None = Header(default=None)):
        return run(lambda: service.usage(token(authorization), project_id))

    @app.get("/api/v1/quotas")
    def quotas(
        project_id: UUID,
        pool_id: UUID = FAKE_POOL,
        authorization: str | None = Header(default=None),
    ):
        return run(lambda: service.quotas(token(authorization), project_id, pool_id))

    @app.patch("/api/v1/quota-buckets/{bucket_id}")
    def update_quota(
        bucket_id: UUID,
        body: QuotaUpdate,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        import re

        credential = token(authorization)
        request_key = key(idempotency_key)
        if if_match is None:
            raise Problem("PreconditionRequired", 428, "If-Match가 필요합니다.")
        if not re.fullmatch(r'"[1-9][0-9]*"', if_match):
            raise Problem("InvalidRevision", 400, "If-Match 형식이 잘못되었습니다.")
        values = body.model_dump(mode="json", exclude={"project_id"})
        result = run(
            lambda: service.update_quota(
                credential, bucket_id, body.project_id, int(if_match[1:-1]), values, request_key
            )
        )
        return JSONResponse(result, headers={"ETag": f'"{result["revision"]}"'})

    register_observation_archive(app, service, run, token, key)
    register_observations(app, service, run, token, key)
    register_authority_sources(app, service, run, token, key)
    register_observation_review(app, service, run, token, key)
    register_reports(app, service, run, token)
    register_checkpoints(app, service, run, token, key)
    register_user_checkpoints(app, service, run, token, key)
    register_recovery(app, service, run, token, key)
    register_administration(app, service, run, token, key, encode_cursor, decode_cursor)
    register_investigations(app, service, run, token, key)
    register_inventory(app, service, run, token, key)
    validate_cluster_signers(access_signer, cluster_signer)
    sessions = register_cluster_access(
        app, service, run, token, key, cluster_signer, reader_provider, cluster_reader
    )
    register_kubernetes_reader(
        app, sessions, run, token, gateway_tls, cluster_reader, watch_factory
    )
    register_snapshot_follow(app, sessions, run, token, gateway_tls, cluster_reader)
    register_user_workloads(app, service, run, token, key)
    register_serving_plans(app, service, run, token)
    register_serving_deployments(app, service, run, token, key)
    register_serving_invocations(
        app, service, run, token, key, completion_backend, completion_catalog
    )
    register_serving_backends(app, service, run, token, key, completion_catalog)
    from gpu_platform.transport.serving_engine_profiles import register_serving_engine_profiles
    from gpu_platform.transport.serving_placements import register_serving_placements
    from gpu_platform.transport.serving_scopes import register_serving_scopes
    from gpu_platform.transport.user_serving import register_user_invocations, register_user_serving

    register_serving_placements(app, service, run, token, key, user_serving_catalog)
    register_serving_engine_profiles(app, service, run, token, key, user_serving_catalog)
    register_serving_scopes(app, service, run, token, key)
    register_user_serving(app, service, run, token, key, user_serving_catalog)
    register_runtime_permissions(app, service, run, token)
    register_user_invocations(app, service, run, token, key, user_serving_catalog)
    register_invocation_recovery(app, service, run, token, key, termination_verifier)
    register_serving_metering(
        app,
        service,
        run,
        token,
        key,
        serving_usage_candidates,
        serving_release_candidates,
    )
    register_serving_observations(app, service, run, token, key)
    register_reader_providers(app, service, run, token, key, log_provider, name="log")
    register_pod_logs(app, sessions, log_provider, gateway_tls, log_factory, run, token)
    register_access_leases(
        app, service, run, token, key, sessions if cluster_signer and reader_provider else None
    )
    register_access_credentials(app, service, run, token, key, access_signer)
    register_execution_objects(app, service, run, token)
    register_reader_providers(app, service, run, token, key, reader_provider)
    register_agents(app, service, run, token, key)
    register_credits(app, service, run, token, key, encode_cursor, decode_cursor, validate_spec)
    register_observability_routes(
        app,
        metrics_registry,
        service.uow,
        run,
        service=service,
        token_parser=token,
        metrics_token=metrics_token,
        metrics_cache_ttl_s=metrics_cache_ttl_s,
    )
    register_audit_export_route(app, service, service.uow, run, token)
    register_fair_share_routes(app, service.uow, run, token)
    register_gpu_health_routes(app, service.uow, run, token)
    key_store = register_api_key_routes(
        app, service.uow, run, token, store=api_key_store, state_store=active_state_store
    )
    gw = register_openai_gateway_routes(
        app,
        service,
        run,
        token,
        tracker=openai_tracker,
        metrics_registry=metrics_registry,
        api_key_store=key_store,
        guardrail_mode=pii_guardrail_mode,
        state_store=active_state_store,
    )
    ws_mgr = register_workspace_routes(
        app, service.uow, run, token, manager=workspace_manager, state_store=active_state_store
    )
    register_billing_report_routes(app, service.uow, run, token)
    ap = (
        autopilot_controller
        if autopilot_controller is not None
        else AutopilotController(
            service.uow,
            openai_tracker=gw,
            workspace_manager=ws_mgr,
            metrics_registry=metrics_registry,
        )
    )
    register_autopilot_routes(app, service.uow, run, token, controller=ap)
    register_mig_routes(app, service.uow, run, token, metrics_registry=metrics_registry)
    _mm, wh_hub = register_ops_hub_routes(
        app,
        service.uow,
        run,
        token,
        state_store=active_state_store,
        metrics_registry=metrics_registry,
    )
    model_cache_mgr = register_topology_cache_routes(
        app,
        service.uow,
        run,
        token,
        state_store=active_state_store,
        metrics_registry=metrics_registry,
    )
    register_fleet_broker_routes(app, service.uow, run, token, metrics_registry=metrics_registry)
    register_security_guardrail_routes(app, service.uow, run, token)
    register_finops_slo_routes(app, service.uow, run, token, metrics_registry=metrics_registry)
    register_blueprint_routes(app, service.uow, run, token)
    register_org_team_routes(app, service.uow, run, token, state_store=active_state_store)
    register_calendar_reservation_routes(
        app,
        service.uow,
        run,
        token,
        state_store=active_state_store,
        metrics_registry=metrics_registry,
    )
    register_artifact_registry_routes(
        app,
        service.uow,
        run,
        token,
        state_store=active_state_store,
        model_cache=model_cache_mgr,
        metrics_registry=metrics_registry,
    )
    register_telemetry_anomaly_routes(
        app,
        service.uow,
        run,
        token,
        state_store=active_state_store,
        webhook_hub=wh_hub,
        metrics_registry=metrics_registry,
    )
    register_sweep_elastic_routes(app, service.uow, run, token, state_store=active_state_store)
    register_compliance_netpol_routes(app, service.uow, run, token)
    register_chaos_carbon_routes(app, service.uow, run, token)
    register_gitops_operator_routes(app, service.uow, run, token)
    register_bottleneck_profiler_routes(app, service.uow, run, token)
    register_openai_batch_canary_routes(
        app, service.uow, run, token, state_store=active_state_store
    )
    register_scheduling_policy_routes(
        app,
        service.uow,
        run,
        token,
        state_store=active_state_store,
        metrics_registry=metrics_registry,
    )
    register_workflow_dag_routes(
        app,
        service.uow,
        run,
        token,
        state_store=active_state_store,
        metrics_registry=metrics_registry,
    )
    register_cluster_optimizer_routes(app, service.uow, run, token, state_store=active_state_store)
    register_iam_policy_routes(
        app,
        service.uow,
        run,
        token,
        state_store=active_state_store,
        metrics_registry=metrics_registry,
    )
    register_serving_intelligence_routes(
        app,
        service.uow,
        run,
        token,
        state_store=active_state_store,
        metrics_registry=metrics_registry,
    )
    register_training_algorithm_routes(app, service.uow, run, token)
    register_finops_drift_routes(app, service.uow, run, token, metrics_registry=metrics_registry)
    register_k8s_actuation_routes(app, service.uow, run, token, state_store=active_state_store)
    register_nextgen_workload_routes(
        app,
        service.uow,
        run,
        token,
        state_store=active_state_store,
        metrics_registry=metrics_registry,
    )
    register_chatops_federation_routes(
        app,
        service.uow,
        run,
        token,
        state_store=active_state_store,
        metrics_registry=metrics_registry,
    )
    register_dx_volumes_secrets_routes(
        app,
        service.uow,
        run,
        token,
        state_store=active_state_store,
        master_secret=cursor_secret,
        metrics_registry=metrics_registry,
    )
    register_gateway_and_experiment_routes(
        app,
        service.uow,
        run,
        token,
        state_store=active_state_store,
        metrics_registry=metrics_registry,
    )
    register_llmops_flywheel_routes(
        app,
        service.uow,
        run,
        token,
        state_store=active_state_store,
        metrics_registry=metrics_registry,
    )
    register_governance_and_capacity_routes(
        app,
        service.uow,
        run,
        token,
        state_store=active_state_store,
        signing_secret=cursor_secret,
        metrics_registry=metrics_registry,
        platform_version="4.36.0",
    )
    register_multimodal_and_reconciler_routes(
        app,
        service.uow,
        run,
        token,
        metrics_registry=metrics_registry,
    )
    register_cluster_monitor_routes(
        app,
        service.uow,
        run,
        token,
        state_store=active_state_store,
        metrics_registry=metrics_registry,
    )
    register_telemetry_ops_routes(
        app,
        service.uow,
        run,
        token,
        state_store=active_state_store,
        metrics_registry=metrics_registry,
    )
    register_migration_and_eval_routes(
        app,
        service.uow,
        run,
        token,
        state_store=active_state_store,
        metrics_registry=metrics_registry,
    )
    register_ux_developer_suite_routes(
        app,
        service.uow,
        run,
        token,
        state_store=active_state_store,
        metrics_registry=metrics_registry,
    )
    register_freedom_and_apps_routes(
        app,
        service.uow,
        run,
        token,
        state_store=active_state_store,
        metrics_registry=metrics_registry,
    )
    register_fleet_packing_and_convenience_routes(
        app,
        service.uow,
        run,
        token,
        state_store=active_state_store,
        metrics_registry=metrics_registry,
    )
    register_smart_gpu_allocator_routes(
        app,
        service.uow,
        run,
        token,
        state_store=active_state_store,
        metrics_registry=metrics_registry,
    )
    register_real_execution_engine_routes(
        app,
        service.uow,
        run,
        token,
        state_store=active_state_store,
        metrics_registry=metrics_registry,
    )
    register_user_account_routes(
        app,
        service.uow,
        run,
        token,
        state_store=active_state_store,
        metrics_registry=metrics_registry,
    )
    register_guardrail_profile_routes(
        app,
        service.uow,
        run,
        token,
        state_store=active_state_store,
    )
    register_cluster_registry_routes(
        app,
        service.uow,
        run,
        token,
        state_store=active_state_store,
        master_secret=cursor_secret,
    )
    register_container_registry_routes(
        app,
        service.uow,
        run,
        token,
        state_store=active_state_store,
        master_secret=cursor_secret,
    )
    register_mcp_http_routes(
        app,
        service.uow,
        run,
        token,
    )
    register_user_activity_analytics_routes(
        app,
        service.uow,
        run,
        token,
    )
    register_workspaces_and_metrics_routes(
        app,
        service.uow,
        run,
        token,
        state_store=active_state_store,
    )
    register_node_governance_and_logs_routes(
        app,
        service.uow,
        run,
        token,
        state_store=active_state_store,
    )
    register_grants_and_admin_ops_routes(
        app,
        service.uow,
        run,
        token,
        state_store=active_state_store,
    )
    register_autonomous_reconciler_routes(
        app,
        service.uow,
        run,
        token,
        state_store=active_state_store,
    )
    register_distributed_and_storage_routes(
        app,
        service.uow,
        run,
        token,
        state_store=active_state_store,
    )
    register_self_service_and_docs_routes(
        app,
        service.uow,
        run,
        token,
        state_store=active_state_store,
        platform_version="4.36.0",
    )
    return app
