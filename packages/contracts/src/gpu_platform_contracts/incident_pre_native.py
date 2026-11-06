"""Prospective same-boot probe inputs; not a termination or disposition permit."""

from gpu_platform_contracts.serving_incidents import ServingIncidentDriverInput

PROFILE = "incident-pre-native-probe/v1"
READ_PROFILE = "incident-pre-native-source-read/v1"
READ_EVENT = "LostEvidencePreNativeReadDelegated"
RETAINED = "LostEvidencePreNativeProbeRetained"
REVIEWED = "LostEvidencePreNativeProbeReviewed"
EVENTS = (READ_EVENT, RETAINED, REVIEWED)


class PreNativeProbeInput(ServingIncidentDriverInput):
    """First-release probe supports the same bounded two-node driver cohort."""
