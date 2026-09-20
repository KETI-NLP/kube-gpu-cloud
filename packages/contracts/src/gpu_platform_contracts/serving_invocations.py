"""Shared serving validation contracts, independent of server composition."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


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
