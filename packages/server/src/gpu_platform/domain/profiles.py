"""Fixed experimental profiles shared by admission and public capability validation."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Profile:
    runtime: str
    template: str
    pool: str
    nodes: int
    gpu: int
    cpu: int
    memory: int
    error: str


PROFILES = {
    "cpu-smoke": Profile(
        "kubernetes-cpu-experimental",
        "22222222-2222-4222-8222-222222222224",
        "33333333-3333-4333-8333-333333333336",
        1,
        0,
        250,
        268435456,
        "UnsupportedCpuProfile",
    ),
    "gpu-smoke": Profile(
        "kubernetes-gpu-experimental",
        "22222222-2222-4222-8222-222222222225",
        "33333333-3333-4333-8333-333333333338",
        1,
        1,
        1000,
        2147483648,
        "UnsupportedGpuProfile",
    ),
    "ddp-smoke": Profile(
        "kubernetes-ddp-experimental",
        "22222222-2222-4222-8222-222222222226",
        "33333333-3333-4333-8333-333333333340",
        2,
        1,
        2000,
        4294967296,
        "UnsupportedDdpProfile",
    ),
    "ddp-volcano-smoke": Profile(
        "kubernetes-ddp-volcano-experimental",
        "22222222-2222-4222-8222-222222222227",
        "33333333-3333-4333-8333-333333333342",
        2,
        1,
        2000,
        4294967296,
        "UnsupportedVolcanoTrainingProfile",
    ),
}


def execution_mode(kind):
    return PROFILES[kind].runtime if kind in PROFILES else "fake"
