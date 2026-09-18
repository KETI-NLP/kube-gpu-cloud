"""Inference plan validation, with no deployment or quota reservation side effects."""

import json
from pathlib import Path

import typer


def register_serving_cli(app, connection, emit):
    serving = typer.Typer(no_args_is_help=True)
    app.add_typer(serving, name="serving")

    @serving.command("validate")
    def validate(ctx: typer.Context, spec: Path):
        with connection(ctx) as client:
            emit(client.validate_serving_plan(json.loads(spec.read_text())))
