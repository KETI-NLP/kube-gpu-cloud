"""Operator-only serving execution-scope plan and lifecycle endpoints."""

from uuid import UUID

from fastapi import Header, Query
from gpu_platform_contracts.serving_scopes import (
    ServingScopeAction,
    ServingScopeApprovalInput,
    ServingScopePlanInput,
)

from gpu_platform.application.serving_scopes import ServingScopeService
from gpu_platform.transport.user_workloads import revision_header


def register_serving_scopes(app, service, run, token, key):
    manager = ServingScopeService(service.uow)
    base = "/api/v1/projects/{project_id}/serving-scopes"
    path = base + "/{scope_id}"

    @app.get(base)
    def listing(
        project_id: UUID,
        after_id: UUID | None = None,
        limit: int = Query(default=50, ge=1, le=100),
        authorization: str | None = Header(default=None),
    ):
        return run(
            lambda: manager.listing(token(authorization), project_id, after=after_id, limit=limit)
        )

    @app.get(path)
    def get(project_id: UUID, scope_id: UUID, authorization: str | None = Header(default=None)):
        return run(lambda: manager.get(token(authorization), project_id, scope_id))

    @app.get(path + "/events")
    def events(
        project_id: UUID,
        scope_id: UUID,
        after_position: int = Query(default=0, ge=0),
        limit: int = Query(default=50, ge=1, le=100),
        authorization: str | None = Header(default=None),
    ):
        return run(
            lambda: manager.events(
                token(authorization),
                project_id,
                scope_id,
                after=after_position,
                limit=limit,
            )
        )

    @app.get(path + "/installation")
    def installation(
        project_id: UUID,
        scope_id: UUID,
        authorization: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        return run(
            lambda: manager.installation(
                token(authorization), project_id, scope_id, revision_header(if_match)
            )
        )

    @app.put(path + "/plan")
    def plan(
        project_id: UUID,
        scope_id: UUID,
        body: ServingScopePlanInput,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
    ):
        return run(
            lambda: manager.plan(
                token(authorization),
                project_id,
                scope_id,
                body.model_dump(mode="json"),
                key(idempotency_key),
            )
        )

    def change(action, project_id, scope_id, body, authorization, idempotency_key, if_match):
        return run(
            lambda: manager.action(
                token(authorization),
                project_id,
                scope_id,
                revision_header(if_match),
                key(idempotency_key),
                action,
                body.reason,
            )
        )

    @app.post(path + ":renew")
    def renew(
        project_id: UUID,
        scope_id: UUID,
        body: ServingScopeApprovalInput,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        return run(
            lambda: manager.renew(
                token(authorization),
                project_id,
                scope_id,
                body.model_dump(mode="json"),
                revision_header(if_match),
                key(idempotency_key),
            )
        )

    @app.post(path + ":apply")
    def apply(
        project_id: UUID,
        scope_id: UUID,
        body: ServingScopeAction,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        return change("Apply", project_id, scope_id, body, authorization, idempotency_key, if_match)

    @app.post(path + ":reconcile")
    def reconcile(
        project_id: UUID,
        scope_id: UUID,
        body: ServingScopeAction,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        return change(
            "Reconcile", project_id, scope_id, body, authorization, idempotency_key, if_match
        )

    @app.post(path + ":delete")
    def delete(
        project_id: UUID,
        scope_id: UUID,
        body: ServingScopeAction,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        return change(
            "Delete", project_id, scope_id, body, authorization, idempotency_key, if_match
        )
