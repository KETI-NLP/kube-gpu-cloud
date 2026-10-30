"""Operator-only policy read; phase is NOT a native permission bypass."""

from typing import Literal

from fastapi import Header

from gpu_platform.application.runtime_permissions import RuntimePermissionService
from gpu_platform.transport.schemas import Input


class RuntimePermissionInput(Input):
    profile: Literal[
        "gpu-platform-runtime-permission-check/v1",
        "gpu-platform-runtime-sandbox-permission-check/v1",
    ]
    nonce: str
    reference: dict
    operation: str
    phase: Literal["NewAdmission", "Owned"]


class RuntimeProgramPreparationInput(Input):
    profile: Literal["gpu-platform-runtime-program-preparation/v1"]
    nonce: str
    reference: dict
    operation: Literal["create"]
    phase: Literal["NewAdmission"]


class RuntimeMemberPreparationInput(Input):
    profile: Literal[
        "gpu-platform-runtime-member-preparation/v1",
        "gpu-platform-runtime-sandbox-preparation/v1",
        "gpu-platform-runtime-member-resolution/v1",
    ]
    nonce: str
    reference: dict
    operation: Literal["create"]
    phase: Literal["NewAdmission"]


class RuntimeSettlementReceiptInput(Input):
    profile: Literal[
        "gpu-platform-runtime-settlement-receipt/v1",
        "gpu-platform-runtime-settlement-receipt/operating-v1",
    ]
    nonce: str
    reference: dict
    settlement_id: str


class RuntimeOperatingReviewInput(Input):
    profile: Literal["gpu-platform-runtime-operating-review/v1"]
    nonce: str
    reference: dict
    mode: Literal["pin", "return"]
    phase: Literal["NewAdmission", "Owned"]
    journal: dict


def register_runtime_permissions(app, service, run, token):
    manager = RuntimePermissionService(service.uow)

    @app.post("/internal/v1/runtime-operating-review:retain")
    def retain_operating(
        body: RuntimeOperatingReviewInput, authorization: str | None = Header(default=None)
    ):
        return run(
            lambda: manager.retain_operating(token(authorization), body.model_dump(mode="json"))
        )

    @app.post("/internal/v1/runtime-settlement:read")
    def settlement_receipt(
        body: RuntimeSettlementReceiptInput, authorization: str | None = Header(default=None)
    ):
        return run(
            lambda: manager.settlement_receipt(token(authorization), body.model_dump(mode="json"))
        )

    @app.post("/internal/v1/runtime-member:read")
    def prepare_member(
        body: RuntimeMemberPreparationInput, authorization: str | None = Header(default=None)
    ):
        return run(
            lambda: manager.prepare_member(token(authorization), body.model_dump(mode="json"))
        )

    @app.post("/internal/v1/runtime-permissions:check")
    def inspect(body: RuntimePermissionInput, authorization: str | None = Header(default=None)):
        return run(lambda: manager.inspect(token(authorization), body.model_dump(mode="json")))

    @app.post("/internal/v1/runtime-program:read")
    def prepare_program(
        body: RuntimeProgramPreparationInput, authorization: str | None = Header(default=None)
    ):
        return run(
            lambda: manager.prepare_program(token(authorization), body.model_dump(mode="json"))
        )
