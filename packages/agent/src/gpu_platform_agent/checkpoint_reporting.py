"""Template v4 composes frozen checkpoint v3 with checkpoint progress reporting."""

from importlib.resources import files

from gpu_platform_agent.checkpoint_training import command


def reporting_command(config):
    sdk = files("gpu_platform_sdk").joinpath("checkpoint_reporting.py").read_text()
    program = command(config)
    program = program.replace(
        'trace("state-ready")',
        'trace("state-ready")\nreporter = CheckpointReporter(cfg["attempt"], rank, cfg["mode"])\nreporter.report(start)',
    )
    program = program.replace(
        "    steps.append(",
        "    reporter.report(step + 1)\n    time.sleep(2)\n    steps.append(",
    )
    return sdk + "\n" + program
