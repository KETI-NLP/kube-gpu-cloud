"""Publish one enrolled driver's signed, claim-specific proof through the Job status."""

import hashlib
import sys
from pathlib import Path


def main():
    inputs = Path("/input")
    archive = inputs / "source.zip"
    if hashlib.sha256(archive.read_bytes()).hexdigest() != (inputs / "archive.sha256").read_text():
        raise ValueError("DriverProofPackageChanged")
    sys.path.insert(0, str(archive))

    from gpu_platform_agent.node_journal import private_read
    from gpu_platform_agent.strict_json import decode_json
    from gpu_platform_evidence import canonical
    from gpu_platform_evidence.dra_claim import verified_proof

    identity = decode_json((inputs / "identity.json").read_bytes(), "claim identity")
    if Path("/proc/sys/kernel/random/boot_id").read_text().strip() != identity["bootID"]:
        raise ValueError("DriverBootChanged")
    proof = decode_json(private_read(Path("/original.json"), 32768), "signed driver original")
    phase = (inputs / "phase").read_text()
    if phase not in {"prepared", "unprepared"}:
        raise ValueError("UnknownDriverPhase")
    verified_proof(
        proof, identity, (inputs / "driver.key.pub").read_text(), closed=phase == "unprepared"
    )
    message = canonical(proof)
    if len(message) > 4096:
        raise ValueError("DriverProofTooLargeForTerminationMessage")
    Path("/dev/termination-log").write_bytes(message)


if __name__ == "__main__":
    main()
