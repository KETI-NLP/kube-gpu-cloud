"""Explicit v2 wrapper; the original DDP command remains unchanged."""

from importlib.resources import files

from gpu_platform_agent.ddp_training import command


def reporting_command(attempt, rank, rendezvous, hold):
    sdk = files("gpu_platform_sdk").joinpath("wire.py").read_text()
    program = command(rank, rendezvous, hold)
    program = program.replace(
        "steps = []",
        f"reporter = WireReporter({attempt!r}, {rank})\nreporter.report(0, 3)\nsteps = []",
    )
    program = program.replace(
        "    steps.append(",
        "    torch.cuda.synchronize()\n    reporter.report(step + 1, 3)\n    time.sleep(2)\n    steps.append(",
    )
    return sdk + "\n" + program
