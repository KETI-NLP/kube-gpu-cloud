"""Bounded non-streaming inference contract; engine admission is a separate responsibility."""

from datetime import datetime
from typing import Annotated, Literal, Protocol
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from gpu_platform.domain.models import Problem


class CompletionInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    prompt: str = Field(strict=True, min_length=1, max_length=16384)
    max_tokens: Annotated[int, Field(strict=True, ge=1, le=128)] = 8
    temperature: Annotated[float, Field(strict=True, ge=0, le=2, allow_inf_nan=False)] = 0.0
    stream: Literal[False] = False

    @field_validator("stream", mode="before")
    @classmethod
    def no_stream(cls, value):
        if value is not False:
            raise ValueError("only boolean false is supported")
        return value

    @field_validator("prompt")
    @classmethod
    def bounded_utf8(cls, value):
        if len(value.encode("utf-8")) > 16384:
            raise ValueError("prompt exceeds UTF-8 limit")
        return value


class CompletionOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(strict=True, min_length=1, max_length=65536)
    finish_reason: Literal["stop", "length"]
    prompt_tokens: Annotated[int, Field(strict=True, ge=1, le=32768)]
    completion_tokens: Annotated[int, Field(strict=True, ge=1, le=128)]


class CompletionBackend(Protocol):
    """Trusted composition port, not a user supplied endpoint or readiness assertion.

    witness must check accepted engine/model identity and the current complete UID graph.
    complete must send at most once, bound I/O, and never follow redirects or use user URLs.
    A witness is not allocation accounting or a physical-release proof.
    """

    def witness(self, group: dict) -> dict: ...

    def complete(self, group: dict, request_id: str, body: dict, deadline: datetime) -> dict: ...


class DisabledCompletionBackend:
    def witness(self, group):
        raise Problem("ServingInferenceUnavailable", 503, "실측 수용된 추론 backend가 없습니다.")

    def complete(self, group, request_id, body, deadline):
        raise Problem("ServingInferenceUnavailable", 503, "실측 수용된 추론 backend가 없습니다.")


def validate_witness(value, group, now):
    try:
        if set(value) != {"group_id", "lws_uid", "pod_uids", "model", "observed_at"}:
            raise ValueError("witness fields")
        if (
            value["group_id"] != str(group["id"])
            or value["lws_uid"] != str(group["lws_uid"])
            or value["model"] != "trial-model"
            or not isinstance(value["pod_uids"], list)
            or len(value["pod_uids"]) != 2
            or len(set(value["pod_uids"])) != 2
            or any(str(UUID(p)) != p for p in value["pod_uids"])
        ):
            raise ValueError("witness identity")
        observed = datetime.fromisoformat(value["observed_at"])
        if observed.tzinfo is None or not 0 <= (now - observed).total_seconds() <= 5:
            raise ValueError("witness freshness")
    except (KeyError, ValueError, TypeError, AttributeError):
        raise Problem(
            "ServingEngineUnverified", 503, "현재 두 rank의 엔진 검증이 필요합니다."
        ) from None
    return {**value, "pod_uids": sorted(value["pod_uids"])}


def completion_output(value, max_tokens):
    """Validate the fixed OpenAI-compatible engine response, retaining only bounded output."""
    try:
        if value["model"] != "trial-model" or len(value["choices"]) != 1:
            raise ValueError("model or choices")
        choice, usage = value["choices"][0], value["usage"]
        if type(choice["index"]) is not int or choice["index"] != 0:
            raise ValueError("choice index")
        output = CompletionOutput(
            text=choice["text"],
            finish_reason=choice["finish_reason"],
            prompt_tokens=usage["prompt_tokens"],
            completion_tokens=usage["completion_tokens"],
        )
        if (
            output.completion_tokens > max_tokens
            or type(usage["total_tokens"]) is not int
            or usage["total_tokens"] != output.prompt_tokens + output.completion_tokens
            or len(output.text.encode("utf-8")) > 65536
        ):
            raise ValueError("output bounds")
        return output.model_dump()
    except (KeyError, IndexError, TypeError, ValueError, AttributeError):
        raise Problem(
            "ServingCompletionInvalid", 502, "추론 응답 계약 검증에 실패했습니다."
        ) from None
