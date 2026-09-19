"""Offline workload commands: no credential reads, code execution, or remote calls."""

from pathlib import Path

import typer
from gpu_platform_client.workload_plans import (
    adapters,
    plan_workload,
    read_document,
    schema,
    validation_issues,
)
from gpu_platform_contracts.planning import DraftError
from pydantic import ValidationError


def register_workload_plans(workload, emit):
    @workload.command("schema")
    def workload_schema(policy: bool = False):
        """Print the user workload or offline policy JSON schema."""
        emit(schema(policy=policy))

    @workload.command("adapters")
    def workload_adapters():
        """List supported draft contracts and their execution availability."""
        emit(adapters())

    @workload.command("validate")
    def validate(spec: Path, policy: Path | None = None):
        """Validate a local draft; optionally compare an offline policy snapshot."""
        try:
            result = plan_workload(read_document(spec), read_document(policy) if policy else None)
        except DraftError as error:
            emit({"error": {"code": error.code, "fields": list(error.fields)}})
            raise typer.Exit(2) from None
        except ValidationError as error:
            # Pydantic input/locations can contain plaintext values or unknown secret keys.
            emit({"error": {"code": "InvalidWorkloadDocument", **validation_issues(error)}})
            raise typer.Exit(2) from None
        except (OSError, ValueError, RecursionError):
            emit({"error": {"code": "UnreadableOrInvalidJSON"}})
            raise typer.Exit(2) from None
        emit(result)
