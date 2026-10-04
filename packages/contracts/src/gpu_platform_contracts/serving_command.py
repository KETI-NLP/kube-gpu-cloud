"""Same literal LWS and OCI command. Watchdog is NOT an independent GPU fence."""

import hashlib
from importlib.resources import files

WATCHDOG_SHA256 = "b2287bdd117b7f9b470cef8bfdc413d620848c3aecf7fadb62d3c9b304ea2a19"


def watchdog_source():
    raw = files("gpu_platform_contracts").joinpath("serving_watchdog.py").read_bytes()
    if hashlib.sha256(raw).hexdigest() != WATCHDOG_SHA256:
        raise ValueError("RuntimeUserWatchdogRejected")
    return raw.decode("utf-8")


def user_argv(draft, rank):
    if type(rank) is not int or rank not in {0, 1}:
        raise ValueError("RuntimeUserProgramRejected")
    return list(
        draft.options.worker_argv
        if rank and draft.options.worker_argv is not None
        else draft.spec.argv
    )


def watchdog_argv(draft, binding, rank):
    return [
        "python3",
        "-u",
        "-c",
        watchdog_source(),
        str(binding.deadline.timestamp()),
        *user_argv(draft, rank),
    ]
