"""Authorized, side-effect-free inference planning API."""

from typing import Annotated, Literal
from uuid import UUID

from fastapi import Header
from pydantic import BaseModel, ConfigDict, Field

from gpu_platform.application.serving import ServingPlans


class ServingPlanRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    project_id: UUID
    profile: Literal["qwen25-05b-lws-v1"] = "qwen25-05b-lws-v1"
    max_allocated_seconds: Annotated[int, Field(strict=True, ge=60, le=1800)] = 300


def register_serving_plans(app, service, run, token):
    manager = ServingPlans(service.uow)

    @app.post("/api/v1/serving-plans:validate")
    def validate(body: ServingPlanRequest, authorization: str | None = Header(default=None)):
        return run(
            lambda: manager.validate(
                token(authorization), body.project_id, body.max_allocated_seconds
            )
        )
