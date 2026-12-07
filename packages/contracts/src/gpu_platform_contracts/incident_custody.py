"""Bounded forensic references, NOT signed host evidence or release authority."""

from typing import Annotated, Literal
from uuid import UUID

from pydantic import Field, TypeAdapter, model_validator

from gpu_platform_contracts.workload_bindings import Digest, NodeBinding
from gpu_platform_contracts.workloads import Contract, absolute_path

PROFILE = "incident-pre-native-custody/v1"
EVENT = "LostEvidencePreNativeCustodyRetained"
LOST_PROFILE = "incident-original-terminal-loss-custody/v1"
LOST_EVENT = "LostEvidenceOriginalTerminalLossRetained"
EVENTS = (EVENT, LOST_EVENT)
HOST_ONLY_STATUS = "OriginalHostOnlySystemdExited"
STREAM_EXIT_STATUS = "OriginalInstallerStreamExited"
INTERRUPTED_STATUS = "OriginalInstallerInterrupted"


class OriginalTerminal(Contract):
    event: Literal["NativeExecutionCredentialsClosed"]
    original_FDs_closed: bool = Field(strict=True)
    original_namespace_restored: bool = Field(strict=True)
    bootstrap_journal_prepared: bool = Field(strict=True)
    no_runtime_attempt: bool = Field(strict=True)
    no_S1_or_GPU_effects: bool = Field(strict=True)
    normal_route_restoration_checked: bool = Field(strict=True)
    private_credentials_removed: bool = Field(strict=True)
    native_root_preserved: bool = Field(strict=True)
    authority: bool = Field(strict=True)

    @model_validator(mode="after")
    def pre_native(self):
        # Route activation can precede the first S1 runtime intent. A restored
        # route is admissible custody only: the fenced S1, empty runtime root
        # and current device still have to pass the independent probe.
        if (
            not all(
                getattr(self, k)
                for k in (
                    "original_FDs_closed",
                    "original_namespace_restored",
                    "bootstrap_journal_prepared",
                    "private_credentials_removed",
                    "native_root_preserved",
                )
            )
            or any(
                getattr(self, k)
                for k in (
                    "no_S1_or_GPU_effects",
                    "authority",
                )
            )
            or self.no_runtime_attempt == self.normal_route_restoration_checked
        ):
            raise ValueError("original pre-native terminal reference required, not authority")
        return self


class OriginalStoreReference(Contract):
    node: NodeBinding
    boot_id: UUID
    native_attempt_id: UUID
    bootstrap_ready_sha256: Digest
    prepared_template_sha256: Digest
    S1_metadata_sha256: Digest
    S1_metadata_bytes: int = Field(strict=True, gt=0, le=1048576)
    S1_header_sha256: Digest
    S1_head: Digest


class OriginalNodeCustody(OriginalStoreReference):
    terminal_artifact_sha256: Digest
    terminal_exit_code: int = Field(strict=True, ge=0, le=0)
    terminal: OriginalTerminal


class OriginalHolderReference(Contract):
    """Declared scope to verify later, never a current Pod/kernel end claim."""

    namespace: str = Field(
        strict=True, min_length=1, max_length=63, pattern=r"^[a-z0-9]([-a-z0-9]*[a-z0-9])?$"
    )
    namespace_uid: UUID
    pod_name: str = Field(
        strict=True, min_length=1, max_length=253, pattern=r"^[a-z0-9]([-a-z0-9.]*[a-z0-9])?$"
    )
    pod_uid: UUID
    container_id: str = Field(strict=True, pattern=r"^containerd://[a-f0-9]{64}$")
    cgroup: str = Field(strict=True, min_length=2, max_length=4096, pattern=r"^/")

    @model_validator(mode="after")
    def confined(self):
        absolute_path(self.cgroup)
        return self


class LostOriginalTerminal(OriginalStoreReference):
    terminal_status: Literal["OriginalTerminalLost"]
    transport_exit_code: int | None = Field(strict=True, ge=-255, le=255)
    original_holder: OriginalHolderReference


class OriginalImagePreparation(Contract):
    pid: int = Field(strict=True, gt=1, lt=2**31)
    start_ticks: int = Field(strict=True, gt=0)


class OriginalSystemdHolder(Contract):
    unit: str = Field(
        strict=True, pattern=r"^gpu-platform-runtime@[0-9]+-[0-9]+-[0-9]+\.service$", max_length=96
    )
    invocation_id: str = Field(strict=True, pattern=r"^[a-f0-9]{32}$")
    wrapper_pid: int = Field(strict=True, gt=1, lt=2**31)
    wrapper_start_ticks: int = Field(strict=True, gt=0)
    worker_pid: int = Field(strict=True, gt=1, lt=2**31)
    worker_start_ticks: int = Field(strict=True, gt=0)
    prepared_image_child: OriginalImagePreparation | None = None

    @property
    def cgroup(self):
        return r"/system.slice/system-gpu\x2dplatform\x2druntime.slice/" + self.unit

    @model_validator(mode="after")
    def original_processes(self):
        pids = [self.wrapper_pid, self.worker_pid]
        if self.prepared_image_child is not None:
            pids.append(self.prepared_image_child.pid)
        if len(set(pids)) != len(pids) or self.invocation_id == "0" * 32:
            raise ValueError("original systemd invocation and distinct processes required")
        return self


class UnconfirmedSystemdTerminal(OriginalStoreReference):
    """A historical reference while the same host instance is being fenced."""

    terminal_status: Literal["OriginalSystemdTerminalUnconfirmed"]
    original_holder: OriginalSystemdHolder


class HostOnlySystemdTerminal(OriginalStoreReference):
    """A reference to retained original cleanup, subject to independent replay."""

    terminal_status: Literal["OriginalHostOnlySystemdExited"]
    original_holder: OriginalSystemdHolder
    preserved_evidence_sha256: Digest
    retirement_result_sha256: Digest


class ClosedInstallerStream(OriginalStoreReference):
    """An exact ended installer stream with no S1 host operation history."""

    terminal_status: Literal["OriginalInstallerStreamExited"]
    stream_exit_sha256: Digest


class InterruptedInstaller(OriginalStoreReference):
    terminal_status: Literal["OriginalInstallerInterrupted"]
    original_holder: OriginalSystemdHolder
    interruption_sha256: Digest


def unique_nodes(nodes):
    for values in (
        [n.node.uid for n in nodes],
        [n.node.rank for n in nodes],
        [n.native_attempt_id for n in nodes],
    ):
        if len(values) != len(set(values)):
            raise ValueError("unique original node/rank/native attempts required")
    if [n.node.rank for n in nodes] != sorted(n.node.rank for n in nodes):
        raise ValueError("original rank order required")


class PreNativeCustody(Contract):
    profile: Literal["incident-pre-native-custody/v1"]
    cluster_uid: UUID
    group_id: UUID
    attempt_id: UUID
    nodes: list[OriginalNodeCustody] = Field(min_length=1, max_length=16)

    @model_validator(mode="after")
    def identities(self):
        unique_nodes(self.nodes)
        return self


class TerminalLossCustody(Contract):
    profile: Literal["incident-original-terminal-loss-custody/v1"]
    cluster_uid: UUID
    group_id: UUID
    attempt_id: UUID
    nodes: list[
        OriginalNodeCustody
        | LostOriginalTerminal
        | UnconfirmedSystemdTerminal
        | HostOnlySystemdTerminal
        | ClosedInstallerStream
        | InterruptedInstaller
    ] = Field(min_length=1, max_length=16)

    @model_validator(mode="after")
    def identities(self):
        unique_nodes(self.nodes)
        if all(type(n) is OriginalNodeCustody for n in self.nodes):
            raise ValueError(
                "terminal-loss profile requires an actually missing terminal reference"
            )
        return self


Custody = Annotated[PreNativeCustody | TerminalLossCustody, Field(discriminator="profile")]


def parse_custody(value):
    return TypeAdapter(Custody).validate_python(value)


class IncidentCustodyInput(Contract):
    incident_id: UUID
    request_sha256: Digest
    plan_sha256: Digest
    custody: Custody
    reason: str = Field(strict=True, min_length=1, max_length=500, pattern=r"\S")
