"""Crash-recoverable host unit and credential materialization without service start."""

import fcntl
import hashlib
import json
import os
import re
import stat
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

from gpu_platform.entrypoints.deployment import SERVICE_COMMANDS, _bundle_bytes, _safe_path
from gpu_platform.entrypoints.deployment_accounts import (
    CREDENTIAL_SOURCES_CONTRACT,
    ISOLATED_BUNDLE_CONTRACT,
    RUNTIME_PROCESSES,
    SAFE_CREDENTIAL,
    verify_isolated_service_bundle,
)
from gpu_platform.entrypoints.deployment_config import SCHEMA_VERSION

ROOT_CONTRACT = "gpu-platform-host-install-root/v1"
EVENT_CONTRACT = "gpu-platform-host-install-event/v1"
INTENT_CONTRACT = "gpu-platform-host-install-intent/v2"
RECEIPT_CONTRACT = "gpu-platform-host-materialization-receipt/v2"
STATE_NAME = "gpu-platform/host-install"
SHA256 = re.compile(r"[0-9a-f]{64}")
EVENT_NAME = re.compile(r"([0-9]{20})-([0-9a-f]{64})\.json")
TRANSACTION_NAME = re.compile(r"apply-([0-9a-f]{32})")
PREPARATION_NAME = re.compile(r"\.prepare-([0-9a-f]{32})")
NOLOGIN = {"/usr/sbin/nologin", "/sbin/nologin", "/bin/false"}
MAX_FILE = 1024 * 1024
SAFE_ACCOUNT = re.compile(r"[a-z_][a-z0-9_-]{0,31}")


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode() + b"\n"


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _uuid(value, label):
    try:
        if str(UUID(value)) != value:
            raise ValueError
    except (TypeError, ValueError, AttributeError):
        raise ValueError(f"canonical {label} UUID required") from None
    return value


def _digest(value, label):
    if not isinstance(value, str) or SHA256.fullmatch(value) is None:
        raise ValueError(f"canonical {label} SHA-256 required")
    return value


def _directory(path: Path, label: str, *, private: bool):
    path = _safe_path(path)
    info = path.lstat()
    denied = 0o077 if private else 0o022
    if (
        not stat.S_ISDIR(info.st_mode)
        or info.st_uid not in {0, os.geteuid()}
        or info.st_mode & denied
    ):
        raise ValueError(f"safe {label} directory required")
    return path


def _read(path: Path, label: str, *, private: bool, maximum: int = MAX_FILE):
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        raise ValueError(f"{label} is unavailable") from None
    try:
        info = os.fstat(descriptor)
        denied = 0o077 if private else 0o022
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid not in {0, os.geteuid()}
            or info.st_mode & denied
            or info.st_nlink != 1
            or info.st_size > maximum
        ):
            raise ValueError(f"safe {label} file required")
        raw = os.read(descriptor, maximum + 1)
        if len(raw) > maximum:
            raise ValueError(f"bounded {label} file required")
        return raw
    finally:
        os.close(descriptor)


def _json(raw, label):
    def unique(pairs):
        value = {}
        for key, item in pairs:
            if key in value:
                raise ValueError(f"duplicate {label} JSON key")
            value[key] = item
        return value

    try:
        return json.loads(raw, object_pairs_hook=unique)
    except (UnicodeDecodeError, json.JSONDecodeError, TypeError):
        raise ValueError(f"invalid {label} JSON") from None


def _write_new(path: Path, raw: bytes, mode: int):
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, mode)
    try:
        os.fchmod(descriptor, mode)
        with os.fdopen(descriptor, "wb", closefd=False) as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
    finally:
        os.close(descriptor)


def _sync(path: Path):
    descriptor = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _replace(path: Path, raw: bytes, mode: int, operation_id: str):
    temporary = path.parent / f".{path.name}.{UUID(operation_id).hex}.tmp"
    try:
        _write_new(temporary, raw, mode)
        os.replace(temporary, path)
        _sync(path.parent)
    finally:
        temporary.unlink(missing_ok=True)


def _target(target_root: Path, *, mutate: bool):
    target_root = _safe_path(target_root)
    if ".." in target_root.parts or target_root != Path(os.path.normpath(target_root)):
        raise ValueError("canonical host target root required")
    if target_root == Path("/"):
        if mutate and os.geteuid() != 0:
            raise PermissionError("real host materialization requires root")
    else:
        _directory(target_root, "isolated host root", private=True)
    unit_directory = _directory(
        target_root / "etc/systemd/system", "systemd unit target", private=False
    )
    credential_directory = _directory(
        target_root / "etc/credstore", "credential target", private=True
    )
    state_parent = _directory(
        target_root / "var/lib/gpu-platform", "host install state parent", private=True
    )
    passwd = _read(target_root / "etc/passwd", "passwd", private=False)
    group = _read(target_root / "etc/group", "group", private=False)
    return {
        "root": target_root,
        "units": unit_directory,
        "credentials": credential_directory,
        "state_parent": state_parent,
        "state": state_parent / "host-install",
        "passwd": passwd,
        "group": group,
        "passwd_sha256": _sha(passwd),
        "group_sha256": _sha(group),
    }


def _accounts(account_names, passwd_raw, group_raw):
    passwd = {}
    for line in passwd_raw.decode().splitlines():
        fields = line.split(":")
        if len(fields) != 7 or fields[0] in passwd:
            raise ValueError("exact local passwd database required")
        try:
            uid, gid = int(fields[2]), int(fields[3])
        except ValueError:
            raise ValueError("numeric local service account required") from None
        passwd[fields[0]] = {
            "uid": uid,
            "gid": gid,
            "home": fields[5],
            "shell": fields[6],
        }
    groups = {}
    supplementary: dict[str, list[int]] = {}
    for line in group_raw.decode().splitlines():
        fields = line.split(":")
        if len(fields) != 4 or fields[0] in groups:
            raise ValueError("exact local group database required")
        try:
            gid = int(fields[2])
        except ValueError:
            raise ValueError("numeric local service group required") from None
        members = [member for member in fields[3].split(",") if member]
        groups[fields[0]] = gid
        for member in members:
            supplementary.setdefault(member, []).append(gid)
    result = {}
    for process in RUNTIME_PROCESSES:
        name = account_names[process]
        row = passwd.get(name)
        if (
            row is None
            or row["uid"] <= 0
            or row["gid"] <= 0
            or row["shell"] not in NOLOGIN
            or not (row["home"] == "/nonexistent" or row["home"].startswith("/var/empty/"))
            or supplementary.get(name)
            or row["gid"] not in set(groups.values())
        ):
            raise ValueError("locked local service account required")
        result[process] = {"name": name, **row}
    if len({row["uid"] for row in result.values()}) != len(result) or len(
        {row["gid"] for row in result.values()}
    ) != len(result):
        raise ValueError("distinct service account UID and GID required")
    return result


def _bundle(directory: Path, expected_sha256: str):
    verified = verify_isolated_service_bundle(directory, expected_sha256)
    directory = _safe_path(directory)
    manifest_raw = _bundle_bytes(directory / "bundle.json")
    manifest = _json(manifest_raw, "service bundle")
    sources = _json(_bundle_bytes(directory / "credential-sources.json"), "credential sources")
    if (
        verified["bundle_sha256"] != expected_sha256
        or manifest.get("contract") != ISOLATED_BUNDLE_CONTRACT
        or sources.get("contract") != CREDENTIAL_SOURCES_CONTRACT
    ):
        raise ValueError("invalid host materialization source bundle")
    units = {name: _bundle_bytes(directory / name) for name in SERVICE_COMMANDS}
    credentials = {}
    for source_id, source in sources["sources"].items():
        if SAFE_CREDENTIAL.fullmatch(source_id) is None:
            raise ValueError("invalid host credential source ID")
        if source["kind"] == "external-private-file":
            raw = _read(Path(source["path"]), "credential source", private=True)
        else:
            raw = _bundle_bytes(directory / source["bundle_file"])
        if _sha(raw) != source["sha256"]:
            raise ValueError("credential source changed during host materialization")
        credentials[source_id] = raw
    return manifest, units, credentials


def _plan(directory: Path, expected_sha256: str, target_root: Path, *, mutate: bool):
    manifest, units, credentials = _bundle(directory, expected_sha256)
    target = _target(target_root, mutate=mutate)
    accounts = _accounts(manifest["accounts"], target["passwd"], target["group"])
    return manifest, units, credentials, target, accounts


def host_install_plan(directory: Path, expected_sha256: str, target_root: Path):
    manifest, units, credentials, target, accounts = _plan(
        directory, expected_sha256, target_root, mutate=False
    )
    return {
        "contract": RECEIPT_CONTRACT,
        "deployment_id": manifest["deployment_id"],
        "schema_version": manifest["schema_version"],
        "bundle_sha256": expected_sha256,
        "accounts": accounts,
        "accounts_resolved": True,
        "passwd_sha256": target["passwd_sha256"],
        "group_sha256": target["group_sha256"],
        "unit_count": len(units),
        "credential_count": len(credentials),
        "materialization_ready": True,
        "host_changed": False,
        "service_manager_contacted": False,
        "services_started": False,
        "health_validated": False,
    }


def _marker(state: Path):
    value = _json(_read(state / "state.json", "host install marker", private=True), "marker")
    if (
        not isinstance(value, dict)
        or set(value) != {"contract", "deployment_id", "schema_version"}
        or value.get("contract") != ROOT_CONTRACT
        or value.get("schema_version") != SCHEMA_VERSION
    ):
        raise ValueError("invalid host install marker")
    _uuid(value["deployment_id"], "deployment")
    return value


def _events(state: Path, marker):
    result = []
    previous = None
    operations = set()
    for sequence, path in enumerate(sorted((state / "events").iterdir()), 1):
        match = EVENT_NAME.fullmatch(path.name)
        raw = _read(path, "host install event", private=True)
        if match is None or int(match.group(1)) != sequence or _sha(raw) != match.group(2):
            raise ValueError("host install event chain changed")
        value = _json(raw, "host install event")
        fields = {
            "contract",
            "sequence",
            "deployment_id",
            "kind",
            "operation_id",
            "request_sha256",
            "previous_sha256",
            "recorded_at",
            "data",
        }
        if (
            not isinstance(value, dict)
            or set(value) != fields
            or value.get("contract") != EVENT_CONTRACT
            or value.get("sequence") != sequence
            or value.get("deployment_id") != marker["deployment_id"]
            or value.get("previous_sha256") != previous
            or not isinstance(value.get("kind"), str)
            or not isinstance(value.get("data"), dict)
        ):
            raise ValueError("invalid host install event")
        if value.get("kind") == "Initialized":
            if (
                sequence != 1
                or value.get("operation_id") is not None
                or value.get("request_sha256") is not None
                or value.get("data") != {}
            ):
                raise ValueError("invalid host install initialization event")
        elif value.get("kind") == "Applied":
            _uuid(value["operation_id"], "host install operation")
            _digest(value.get("request_sha256"), "host install request")
            if value["operation_id"] in operations:
                raise ValueError("duplicate host install operation event")
            operations.add(value["operation_id"])
            if set(value["data"]) != {"bundle_sha256"}:
                raise ValueError("invalid host install applied event")
            _digest(value["data"]["bundle_sha256"], "host install event bundle")
        else:
            raise ValueError("invalid host install event kind")
        observed = datetime.fromisoformat(value["recorded_at"])
        if observed.utcoffset() is None:
            raise ValueError("aware host install event timestamp required")
        result.append((value, match.group(2)))
        previous = match.group(2)
    if not result or result[0][0].get("kind") != "Initialized":
        raise ValueError("host install initialization event required")
    return result


def _append(state: Path, marker, events, kind, operation_id, request_sha256, data):
    value = {
        "contract": EVENT_CONTRACT,
        "sequence": len(events) + 1,
        "deployment_id": marker["deployment_id"],
        "kind": kind,
        "operation_id": operation_id,
        "request_sha256": request_sha256,
        "previous_sha256": events[-1][1] if events else None,
        "recorded_at": datetime.now(UTC).isoformat(),
        "data": data,
    }
    raw = _canonical(value)
    digest = _sha(raw)
    _write_new(state / "events" / f"{len(events) + 1:020d}-{digest}.json", raw, 0o600)
    _sync(state / "events")
    events.append((value, digest))
    return value


def _state(target, *, lock: bool):
    state = _directory(target["state"], "host install state", private=True)
    names = {path.name for path in state.iterdir()}
    optional = {
        "applied.json",
        "service-events",
        "service-intent.json",
        "service-receipt.json",
        "service-failure.json",
        "health-events",
        "health-intent.json",
        "health-receipt.json",
        "health-failure.json",
    }
    if (
        not names <= {"state.json", "events", "transactions"} | optional
        or not {
            "state.json",
            "events",
            "transactions",
        }
        <= names
    ):
        raise ValueError("exact host install state layout required")
    _directory(state / "events", "host install events", private=True)
    _directory(state / "transactions", "host install transactions", private=True)
    marker = _marker(state)
    descriptor = None
    if lock:
        descriptor = os.open(state, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        fcntl.flock(descriptor, fcntl.LOCK_EX)
    return state, marker, descriptor


@contextmanager
def _locked(target):
    state, marker, descriptor = _state(target, lock=True)
    try:
        yield state, marker
    finally:
        assert descriptor is not None
        fcntl.flock(descriptor, fcntl.LOCK_UN)
        os.close(descriptor)


def initialize_host_install_root(target_root: Path, deployment_id: str, *, execute: bool):
    if execute is not True:
        raise ValueError("explicit host install execution required")
    deployment_id = _uuid(deployment_id, "deployment")
    target = _target(target_root, mutate=True)
    state = target["state"]
    made = []
    try:
        state.mkdir(mode=0o700)
        made.append(state)
        for name in ("events", "transactions"):
            path = state / name
            path.mkdir(mode=0o700)
            made.append(path)
        marker = {
            "contract": ROOT_CONTRACT,
            "deployment_id": deployment_id,
            "schema_version": SCHEMA_VERSION,
        }
        _write_new(state / "state.json", _canonical(marker), 0o600)
        events: list[tuple[dict, str]] = []
        _append(state, marker, events, "Initialized", None, None, {})
        _sync(state)
    except Exception:
        (state / "state.json").unlink(missing_ok=True)
        events_directory = state / "events"
        if events_directory.is_dir():
            for path in events_directory.iterdir():
                path.unlink(missing_ok=True)
        for path in reversed(made):
            try:
                path.rmdir()
            except OSError:
                pass
        raise
    return {
        "contract": ROOT_CONTRACT,
        "deployment_id": deployment_id,
        "schema_version": SCHEMA_VERSION,
        "event_count": 1,
        "current_bundle_sha256": None,
        "host_changed": True,
        "service_manager_contacted": False,
        "services_started": False,
    }


def _applied(state: Path, marker):
    path = state / "applied.json"
    if not path.exists():
        return None
    value = _json(_read(path, "host materialization receipt", private=True), "receipt")
    fields = {
        "contract",
        "deployment_id",
        "schema_version",
        "bundle_sha256",
        "source_config_sha256",
        "operation_id",
        "request_sha256",
        "accounts",
        "passwd_sha256",
        "group_sha256",
        "units",
        "credentials",
        "accounts_resolved",
        "credentials_materialized",
        "units_materialized",
        "service_manager_contacted",
        "services_started",
        "health_validated",
    }
    if (
        not isinstance(value, dict)
        or set(value) != fields
        or value.get("contract") != RECEIPT_CONTRACT
        or value.get("schema_version") != SCHEMA_VERSION
        or not isinstance(value.get("accounts"), dict)
        or value.get("accounts_resolved") is not True
        or value.get("credentials_materialized") is not True
        or value.get("units_materialized") is not True
        or any(
            value.get(name) is not False
            for name in ("service_manager_contacted", "services_started", "health_validated")
        )
        or not isinstance(value.get("units"), dict)
        or set(value["units"]) != set(SERVICE_COMMANDS)
        or not isinstance(value.get("credentials"), dict)
        or not value["credentials"]
    ):
        raise ValueError("invalid host materialization receipt")
    _uuid(value["deployment_id"], "deployment")
    if value["deployment_id"] != marker["deployment_id"]:
        raise ValueError("host materialization deployment changed")
    _uuid(value["operation_id"], "host install operation")
    _account_receipt(value["accounts"])
    for name in (
        "bundle_sha256",
        "source_config_sha256",
        "request_sha256",
        "passwd_sha256",
        "group_sha256",
    ):
        _digest(value[name], name)
    for kind in ("units", "credentials"):
        _file_receipts(value[kind], kind)
    return value


def _account_receipt(value):
    if not isinstance(value, dict) or set(value) != set(RUNTIME_PROCESSES):
        raise ValueError("invalid host service account receipt")
    for row in value.values():
        if (
            not isinstance(row, dict)
            or set(row) != {"name", "uid", "gid", "home", "shell"}
            or not isinstance(row["name"], str)
            or SAFE_ACCOUNT.fullmatch(row["name"]) is None
            or type(row["uid"]) is not int
            or type(row["gid"]) is not int
            or row["uid"] <= 0
            or row["gid"] <= 0
            or not isinstance(row["home"], str)
            or not isinstance(row["shell"], str)
            or row["shell"] not in NOLOGIN
            or not (row["home"] == "/nonexistent" or row["home"].startswith("/var/empty/"))
        ):
            raise ValueError("invalid host service account receipt")
    if (
        len({row["name"] for row in value.values()}) != len(value)
        or len({row["uid"] for row in value.values()}) != len(value)
        or len({row["gid"] for row in value.values()}) != len(value)
    ):
        raise ValueError("invalid distinct host service account receipt")


def _file_receipts(value, kind):
    expected_mode = "0644" if kind == "units" else "0600"
    if not isinstance(value, dict) or (kind == "units" and set(value) != set(SERVICE_COMMANDS)):
        raise ValueError(f"invalid host materialization {kind}")
    if kind == "credentials" and not value:
        raise ValueError("invalid host materialization credentials")
    for name, item in value.items():
        if (
            not isinstance(name, str)
            or (kind == "credentials" and SAFE_CREDENTIAL.fullmatch(name) is None)
            or not isinstance(item, dict)
            or set(item) != {"sha256", "mode"}
            or item["mode"] != expected_mode
        ):
            raise ValueError("invalid host materialization file receipt")
        _digest(item["sha256"], f"{kind} file")


def _actual_matches(target, applied):
    if applied is None:
        return
    if (
        applied["passwd_sha256"] != target["passwd_sha256"]
        or applied["group_sha256"] != target["group_sha256"]
    ):
        raise ValueError("host service account database changed")
    names = {process: row["name"] for process, row in applied["accounts"].items()}
    if _accounts(names, target["passwd"], target["group"]) != applied["accounts"]:
        raise ValueError("host service account identity changed")
    for kind, directory in (("units", target["units"]), ("credentials", target["credentials"])):
        for name, item in applied[kind].items():
            path = directory / name
            raw = _read(path, f"applied {kind}", private=kind == "credentials")
            if _sha(raw) != item["sha256"] or stat.S_IMODE(
                path.stat(follow_symlinks=False).st_mode
            ) != int(item["mode"], 8):
                raise ValueError("applied host materialization changed")


def _operation(events, operation_id, request_sha256):
    matches = [value for value, _ in events if value.get("operation_id") == operation_id]
    if not matches:
        return None
    if any(value.get("request_sha256") != request_sha256 for value in matches):
        raise ValueError("host install operation replay conflict")
    return matches[-1]


def _intent(transaction: Path):
    _directory(transaction, "host install transaction", private=True)
    match = TRANSACTION_NAME.fullmatch(transaction.name)
    if match is None:
        raise ValueError("invalid host install transaction name")
    names = {path.name for path in transaction.iterdir()}
    if names != {"intent.json", "units", "credentials"}:
        raise ValueError("exact host install transaction layout required")
    for kind in ("units", "credentials"):
        _directory(transaction / kind, f"staged host {kind}", private=True)
    value = _json(_read(transaction / "intent.json", "host install intent", private=True), "intent")
    fields = {
        "contract",
        "deployment_id",
        "operation_id",
        "request_sha256",
        "bundle_sha256",
        "source_config_sha256",
        "expected_current",
        "accounts",
        "passwd_sha256",
        "group_sha256",
        "units",
        "credentials",
        "remove",
    }
    if (
        not isinstance(value, dict)
        or set(value) != fields
        or value.get("contract") != INTENT_CONTRACT
        or not isinstance(value.get("remove"), dict)
        or set(value["remove"]) != {"units", "credentials"}
    ):
        raise ValueError("invalid host install intent")
    _uuid(value["deployment_id"], "deployment")
    operation_id = _uuid(value["operation_id"], "host install operation")
    if UUID(operation_id).hex != match.group(1):
        raise ValueError("host install transaction operation changed")
    for name in (
        "request_sha256",
        "bundle_sha256",
        "source_config_sha256",
        "passwd_sha256",
        "group_sha256",
    ):
        _digest(value[name], f"host install intent {name}")
    if value["expected_current"] is not None:
        _digest(value["expected_current"], "host install expected current bundle")
    request = {
        "bundle_sha256": value["bundle_sha256"],
        "source_config_sha256": value["source_config_sha256"],
        "expected_current": value["expected_current"],
        "passwd_sha256": value["passwd_sha256"],
        "group_sha256": value["group_sha256"],
    }
    if _sha(_canonical(request)) != value["request_sha256"]:
        raise ValueError("host install intent request binding changed")
    _account_receipt(value["accounts"])
    for kind in ("units", "credentials"):
        _file_receipts(value[kind], kind)
        remove = value["remove"][kind]
        if not isinstance(remove, dict) or set(remove) & set(value[kind]):
            raise ValueError("invalid host install removal intent")
        for name, item in remove.items():
            if (
                not isinstance(name, str)
                or (kind == "units" and name not in SERVICE_COMMANDS)
                or (kind == "credentials" and SAFE_CREDENTIAL.fullmatch(name) is None)
                or not isinstance(item, dict)
                or set(item) != {"sha256", "mode"}
                or item["mode"] != ("0644" if kind == "units" else "0600")
            ):
                raise ValueError("invalid host install removal intent")
            _digest(item["sha256"], f"removed host {kind} file")
        staged = {path.name for path in (transaction / kind).iterdir()}
        if staged != set(value[kind]):
            raise ValueError("exact staged host materialization required")
    return value


def _discard_preparation(preparation: Path):
    _directory(preparation, "host install preparation", private=True)
    if PREPARATION_NAME.fullmatch(preparation.name) is None:
        raise ValueError("invalid host install preparation name")
    names = {path.name for path in preparation.iterdir()}
    if not names <= {"intent.json", "units", "credentials"}:
        raise ValueError("invalid host install preparation layout")
    for kind in ("units", "credentials"):
        directory = preparation / kind
        if not directory.exists():
            continue
        _directory(directory, f"host install preparation {kind}", private=True)
        for path in directory.iterdir():
            if (kind == "units" and path.name not in SERVICE_COMMANDS) or (
                kind == "credentials" and SAFE_CREDENTIAL.fullmatch(path.name) is None
            ):
                raise ValueError("invalid host install preparation file")
            _read(path, f"host install preparation {kind}", private=True)
            path.unlink()
        directory.rmdir()
    intent = preparation / "intent.json"
    if intent.exists():
        _read(intent, "host install preparation intent", private=True)
        intent.unlink()
    preparation.rmdir()


def _finish(state, marker, events, target, transaction, *, fail_after=None):
    intent = _intent(transaction)
    units = intent["units"]
    credentials = intent["credentials"]
    copied = 0
    for kind, values, destination, mode in (
        ("units", units, target["units"], 0o644),
        ("credentials", credentials, target["credentials"], 0o600),
    ):
        stage = transaction / kind
        for name, item in sorted(values.items()):
            raw = _read(stage / name, f"staged {kind}", private=True)
            if _sha(raw) != item["sha256"]:
                raise ValueError("staged host materialization changed")
            _replace(destination / name, raw, mode, intent["operation_id"])
            copied += 1
            if fail_after == "partial-copy" and copied == 1:
                raise RuntimeError("injected failure during host materialization copy")
    for kind, destination in (("units", target["units"]), ("credentials", target["credentials"])):
        for name, item in intent["remove"][kind].items():
            path = destination / name
            if path.exists():
                raw = _read(path, f"removed host {kind}", private=kind == "credentials")
                if _sha(raw) != item["sha256"] or stat.S_IMODE(
                    path.stat(follow_symlinks=False).st_mode
                ) != int(item["mode"], 8):
                    raise ValueError("removed host materialization changed")
            path.unlink(missing_ok=True)
        _sync(destination)
    if fail_after == "files":
        raise RuntimeError("injected failure after host materialization files")
    receipt = {
        "contract": RECEIPT_CONTRACT,
        "deployment_id": marker["deployment_id"],
        "schema_version": SCHEMA_VERSION,
        "bundle_sha256": intent["bundle_sha256"],
        "source_config_sha256": intent["source_config_sha256"],
        "operation_id": intent["operation_id"],
        "request_sha256": intent["request_sha256"],
        "accounts": intent["accounts"],
        "passwd_sha256": intent["passwd_sha256"],
        "group_sha256": intent["group_sha256"],
        "units": units,
        "credentials": credentials,
        "accounts_resolved": True,
        "credentials_materialized": True,
        "units_materialized": True,
        "service_manager_contacted": False,
        "services_started": False,
        "health_validated": False,
    }
    _replace(state / "applied.json", _canonical(receipt), 0o600, intent["operation_id"])
    if fail_after == "receipt":
        raise RuntimeError("injected failure after host materialization receipt")
    if _operation(events, intent["operation_id"], intent["request_sha256"]) is None:
        _append(
            state,
            marker,
            events,
            "Applied",
            intent["operation_id"],
            intent["request_sha256"],
            {"bundle_sha256": intent["bundle_sha256"]},
        )
    for directory in (transaction / "units", transaction / "credentials"):
        for path in directory.iterdir():
            path.unlink()
        directory.rmdir()
    (transaction / "intent.json").unlink()
    transaction.rmdir()
    _sync(state / "transactions")
    return receipt


def apply_host_release(
    target_root: Path,
    directory: Path,
    expected_sha256: str,
    expected_current: str | None,
    operation_id: str,
    *,
    execute: bool,
    fail_after: str | None = None,
):
    if execute is not True:
        raise ValueError("explicit host install execution required")
    operation_id = _uuid(operation_id, "host install operation")
    if expected_current is not None:
        _digest(expected_current, "expected current bundle")
    manifest, units_raw, credentials_raw, target, accounts = _plan(
        directory, expected_sha256, target_root, mutate=True
    )
    with _locked(target) as (state, marker):
        if manifest["deployment_id"] != marker["deployment_id"]:
            raise ValueError("host install deployment changed")
        events = _events(state, marker)
        applied = _applied(state, marker)
        _actual_matches(target, applied)
        current = None if applied is None else applied["bundle_sha256"]
        request = {
            "bundle_sha256": expected_sha256,
            "source_config_sha256": manifest["source_config_sha256"],
            "expected_current": expected_current,
            "passwd_sha256": target["passwd_sha256"],
            "group_sha256": target["group_sha256"],
        }
        request_sha256 = _sha(_canonical(request))
        replay = _operation(events, operation_id, request_sha256)
        if replay is not None:
            current_receipt = _applied(state, marker)
            if (
                current_receipt is None
                or current_receipt["operation_id"] != operation_id
                or current_receipt["request_sha256"] != request_sha256
                or replay["data"]["bundle_sha256"] != current_receipt["bundle_sha256"]
            ):
                raise ValueError("host install operation result is no longer current")
            result = dict(current_receipt)
            result["replay"] = True
            return result
        pending = list((state / "transactions").iterdir())
        if pending:
            raise ValueError("host install recovery required")
        if current != expected_current:
            raise ValueError("host install current compare-and-swap failed")
        new_units = {name: {"sha256": _sha(raw), "mode": "0644"} for name, raw in units_raw.items()}
        new_credentials = {
            name: {"sha256": _sha(raw), "mode": "0600"} for name, raw in credentials_raw.items()
        }
        old_units = set() if applied is None else set(applied["units"])
        old_credentials = set() if applied is None else set(applied["credentials"])
        for kind, destination, new, old in (
            ("unit", target["units"], new_units, old_units),
            ("credential", target["credentials"], new_credentials, old_credentials),
        ):
            for name in set(new) - old:
                if (destination / name).exists():
                    raise ValueError(f"unmanaged host {kind} collision")
        transaction_root = state / "transactions"
        preparation = transaction_root / f".prepare-{UUID(operation_id).hex}"
        preparation.mkdir(mode=0o700)
        for name in ("units", "credentials"):
            (preparation / name).mkdir(mode=0o700)
        if fail_after == "preparation":
            raise RuntimeError("injected failure during host install preparation")
        for name, raw in units_raw.items():
            _write_new(preparation / "units" / name, raw, 0o600)
        for name, raw in credentials_raw.items():
            _write_new(preparation / "credentials" / name, raw, 0o600)
        intent = {
            "contract": INTENT_CONTRACT,
            "deployment_id": marker["deployment_id"],
            "operation_id": operation_id,
            "request_sha256": request_sha256,
            "bundle_sha256": expected_sha256,
            "source_config_sha256": manifest["source_config_sha256"],
            "expected_current": expected_current,
            "accounts": accounts,
            "passwd_sha256": target["passwd_sha256"],
            "group_sha256": target["group_sha256"],
            "units": new_units,
            "credentials": new_credentials,
            "remove": {
                "units": {
                    name: applied["units"][name] for name in sorted(old_units - set(new_units))
                },
                "credentials": {
                    name: applied["credentials"][name]
                    for name in sorted(old_credentials - set(new_credentials))
                },
            },
        }
        _write_new(preparation / "intent.json", _canonical(intent), 0o600)
        _sync(preparation / "units")
        _sync(preparation / "credentials")
        _sync(preparation)
        transaction = transaction_root / f"apply-{UUID(operation_id).hex}"
        os.replace(preparation, transaction)
        _sync(transaction_root)
        if fail_after == "intent":
            raise RuntimeError("injected failure after host install intent")
        receipt = _finish(state, marker, events, target, transaction, fail_after=fail_after)
        return {**receipt, "replay": False}


def recover_host_install(target_root: Path, *, execute: bool):
    if execute is not True:
        raise ValueError("explicit host install execution required")
    target = _target(target_root, mutate=True)
    with _locked(target) as (state, marker):
        events = _events(state, marker)
        pending = list((state / "transactions").iterdir())
        transactions = [path for path in pending if TRANSACTION_NAME.fullmatch(path.name)]
        preparations = [path for path in pending if PREPARATION_NAME.fullmatch(path.name)]
        if (
            len(transactions) > 1
            or len(preparations) > 1
            or len(transactions) + len(preparations) != len(pending)
            or (transactions and preparations)
        ):
            raise ValueError("invalid host install transaction set")
        if preparations:
            _discard_preparation(preparations[0])
            _sync(state / "transactions")
            receipt = _applied(state, marker)
        elif transactions:
            intent = _intent(transactions[0])
            if intent["deployment_id"] != marker["deployment_id"]:
                raise ValueError("host install transaction deployment changed")
            if (
                intent["passwd_sha256"] != target["passwd_sha256"]
                or intent["group_sha256"] != target["group_sha256"]
            ):
                raise ValueError("host service account database changed during recovery")
            receipt = _finish(state, marker, events, target, transactions[0])
        else:
            receipt = _applied(state, marker)
        return {
            "contract": ROOT_CONTRACT,
            "deployment_id": marker["deployment_id"],
            "current_bundle_sha256": None if receipt is None else receipt["bundle_sha256"],
            "pending_transaction": False,
            "event_count": len(_events(state, marker)),
            "host_changed": bool(pending),
            "service_manager_contacted": False,
            "services_started": False,
            "health_validated": False,
        }


def host_install_status(target_root: Path):
    target = _target(target_root, mutate=False)
    state, marker, descriptor = _state(target, lock=False)
    assert descriptor is None
    events = _events(state, marker)
    applied = _applied(state, marker)
    _actual_matches(target, applied)
    pending = list((state / "transactions").iterdir())
    return {
        "contract": ROOT_CONTRACT,
        "deployment_id": marker["deployment_id"],
        "schema_version": SCHEMA_VERSION,
        "current_bundle_sha256": None if applied is None else applied["bundle_sha256"],
        "accounts_resolved": applied is not None,
        "credentials_materialized": applied is not None,
        "units_materialized": applied is not None,
        "pending_transaction": bool(pending),
        "event_count": len(events),
        "service_manager_contacted": False,
        "services_started": False,
        "health_validated": False,
    }
