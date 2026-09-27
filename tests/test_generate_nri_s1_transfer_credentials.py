"""Ephemeral transfer credentials are private, bounded, and restart-verifiable."""

import json
import stat
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

import pytest

from scripts import generate_nri_s1_transfer_credentials as credentials
from scripts.render_nri_s1_secure_import import validate_certificate

NOW = datetime(2026, 9, 28, 1, 0, tzinfo=UTC)
ENDPOINT = "10.1.92.1"


def generated(tmp_path, **options):
    output = tmp_path / "transfer-credentials"
    summary = credentials.generate(output, ENDPOINT, now=NOW, **options)
    return output, summary


def test_generate_and_restart_verify_without_secret_summary(tmp_path):
    output, summary = generated(tmp_path)
    token = (output / "bearer").read_text()
    receipt = json.loads((output / "receipt.json").read_text())

    assert stat.S_IMODE(output.stat().st_mode) == 0o700
    assert all(stat.S_IMODE(row.stat().st_mode) == 0o600 for row in output.iterdir())
    assert len(token) == 65 and token.endswith("\n") and int(token, 16) >= 0
    assert token.strip() not in json.dumps(summary)
    assert receipt["files"][2]["sha256"] not in json.dumps(summary)
    assert summary["secret_values_exposed"] is False
    assert summary["cluster_mutation_performed"] is False
    assert credentials.verify_directory(output, ENDPOINT, now=NOW) == summary
    assert (
        validate_certificate((output / "server.crt").read_bytes(), ENDPOINT, now=NOW)
        == summary["certificate_sha256"]
    )


@pytest.mark.parametrize("seconds", [True, 0, 419, 479, 3541, 3600])
def test_invalid_validity_is_rejected_without_output(tmp_path, seconds):
    output = tmp_path / "transfer-credentials"
    with pytest.raises(ValueError, match="ValidityInvalid"):
        credentials.generate(output, ENDPOINT, valid_for_seconds=seconds, now=NOW)
    assert not output.exists()


@pytest.mark.parametrize("endpoint", ["127.0.0.1", "8.8.8.8", "0.0.0.0", "::1", "not-an-address"])
def test_non_private_or_invalid_endpoint_is_rejected(tmp_path, endpoint):
    with pytest.raises(ValueError, match="EndpointInvalid"):
        credentials.generate(tmp_path / "credential", endpoint, now=NOW)


@pytest.mark.parametrize("name", ["server.crt", "server.key", "bearer", "receipt.json"])
def test_tamper_is_rejected(tmp_path, name):
    output, _summary = generated(tmp_path)
    path = output / name
    path.write_bytes(path.read_bytes() + b"x")
    with pytest.raises(ValueError, match="TransferCredential"):
        credentials.verify_directory(output, ENDPOINT, now=NOW)


def test_noncanonical_receipt_and_missing_bearer_newline_are_rejected(tmp_path):
    output, _summary = generated(tmp_path)
    receipt = output / "receipt.json"
    receipt.write_text(json.dumps(json.loads(receipt.read_text()), indent=2))
    with pytest.raises(ValueError, match="ReceiptInvalid"):
        credentials.verify_directory(output, ENDPOINT, now=NOW)

    output = tmp_path / "second"
    credentials.generate(output, ENDPOINT, now=NOW)
    bearer = output / "bearer"
    bearer.write_bytes(bearer.read_bytes().rstrip(b"\n"))
    with pytest.raises(ValueError, match="ReceiptInvalid"):
        credentials.verify_directory(output, ENDPOINT, now=NOW)


def test_wrong_endpoint_expiry_extra_file_and_unprivate_mode_are_rejected(tmp_path):
    output, _summary = generated(tmp_path)
    with pytest.raises(ValueError, match="ReceiptInvalid"):
        credentials.verify_directory(output, "10.1.92.2", now=NOW)
    with pytest.raises(ValueError, match="ReceiptInvalid"):
        credentials.verify_directory(output, ENDPOINT, now=NOW + timedelta(minutes=9))
    extra = output / "extra"
    extra.write_bytes(b"x")
    extra.chmod(0o600)
    with pytest.raises(ValueError, match="DirectoryInvalid"):
        credentials.verify_directory(output, ENDPOINT, now=NOW)
    extra.unlink()
    output.chmod(0o750)
    with pytest.raises(ValueError, match="DirectoryInvalid"):
        credentials.verify_directory(output, ENDPOINT, now=NOW)


def test_existing_partial_or_symlink_output_is_never_reused(tmp_path):
    output = tmp_path / "credential"
    output.mkdir(mode=0o700)
    (output / "server.crt").write_bytes(b"partial")
    with pytest.raises(ValueError, match="OutputExists"):
        credentials.generate(output, ENDPOINT, now=NOW)
    link = tmp_path / "linked"
    link.symlink_to(output, target_is_directory=True)
    with pytest.raises(ValueError, match="OutputExists"):
        credentials.generate(link, ENDPOINT, now=NOW)


def test_competing_generators_have_one_winner_and_one_restart_verifiable_result(tmp_path):
    output = tmp_path / "credential"

    def attempt():
        try:
            return credentials.generate(output, ENDPOINT, now=NOW)
        except ValueError as error:
            return str(error)

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(lambda _value: attempt(), range(2)))
    assert sum(isinstance(row, dict) for row in results) == 1
    assert sum("OutputExists" in row for row in results if isinstance(row, str)) == 1
    assert credentials.verify_directory(output, ENDPOINT, now=NOW) == next(
        row for row in results if isinstance(row, dict)
    )


def test_cli_generate_verify_and_no_overwrite(tmp_path):
    output = tmp_path / "credential"
    command = [
        sys.executable,
        "scripts/generate_nri_s1_transfer_credentials.py",
        "generate",
        "--directory",
        str(output),
        "--endpoint-ip",
        ENDPOINT,
        "--valid-for-seconds",
        "900",
    ]
    generated_result = subprocess.run(command, capture_output=True, text=True, check=True)
    token = (output / "bearer").read_text().strip()
    assert token not in generated_result.stdout
    verified = subprocess.run(
        [
            sys.executable,
            "scripts/generate_nri_s1_transfer_credentials.py",
            "verify",
            "--directory",
            str(output),
            "--endpoint-ip",
            ENDPOINT,
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    assert json.loads(verified.stdout) == json.loads(generated_result.stdout)
    repeated = subprocess.run(command, capture_output=True, text=True, check=False)
    assert repeated.returncode != 0
    assert token not in repeated.stdout + repeated.stderr
