"""Durable local install-root receipts; no service-manager or user-data mutation."""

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

from gpu_platform.entrypoints.deployment import (
    SERVICE_COMMANDS,
    _bundle_bytes,
    _safe_path,
    service_bundle_files,
    verify_service_bundle,
)
from gpu_platform.entrypoints.deployment_config import SCHEMA_VERSION

STORE_CONTRACT = "gpu-platform-install-root/v1"
EVENT_CONTRACT = "gpu-platform-install-event/v1"
EVENT_NAME = re.compile(r"([0-9]{20})-([0-9a-f]{64})\.json")
SHA256 = re.compile(r"[0-9a-f]{64}")
INSTALL_STAGING = re.compile(r"\.install-([0-9a-f]{64})")


def _json(raw):
    def unique(pairs):
        value = {}
        for key, item in pairs:
            if key in value:
                raise ValueError("duplicate install-root JSON key")
            value[key] = item
        return value

    try:
        return json.loads(raw, object_pairs_hook=unique)
    except (UnicodeDecodeError, json.JSONDecodeError, TypeError):
        raise ValueError("invalid install-root JSON") from None


def _private_directory(path):
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid() or info.st_mode & 0o077:
        raise ValueError("owner-private install-root directory required")


def _private_bytes(path, maximum=1024 * 1024):
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        raise ValueError("install-root file is unavailable") from None
    try:
        info = os.fstat(descriptor)
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid != os.geteuid()
            or info.st_mode & 0o077
            or info.st_nlink != 1
            or info.st_size > maximum
        ):
            raise ValueError("owner-private regular install-root file required")
        value = os.read(descriptor, maximum + 1)
        if len(value) > maximum:
            raise ValueError("install-root file is too large")
        return value
    finally:
        os.close(descriptor)


def _write_new(path, value):
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        with os.fdopen(descriptor, "wb", closefd=False) as stream:
            stream.write(value)
            stream.flush()
            os.fsync(stream.fileno())
    finally:
        os.close(descriptor)


def _sync(path):
    descriptor = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def _digest(value):
    return hashlib.sha256(_canonical(value)).hexdigest()


def _operation(value):
    if not isinstance(value, str) or str(UUID(value)) != value:
        raise ValueError("canonical deployment operation UUID required")
    return value


def _sha(value):
    if not isinstance(value, str) or SHA256.fullmatch(value) is None:
        raise ValueError("lowercase SHA-256 required")
    return value


def _bundle_document(directory, digest):
    verify_service_bundle(directory, digest)
    value = _json(_bundle_bytes(Path(directory) / "bundle.json"))
    if value.get("schema_version") != SCHEMA_VERSION or value.get("deployment_id") is None:
        raise ValueError("current-schema deployment bundle required")
    return value


def _marker(root):
    value = _json(_private_bytes(root / "store.json"))
    if (
        not isinstance(value, dict)
        or set(value) != {"contract", "deployment_id", "schema_version"}
        or value["contract"] != STORE_CONTRACT
        or value["schema_version"] != SCHEMA_VERSION
        or str(UUID(value["deployment_id"])) != value["deployment_id"]
    ):
        raise ValueError("invalid install-root marker")
    return value


def _root(root):
    root = _safe_path(root)
    _private_directory(root)
    names = {item.name for item in root.iterdir()}
    if names != {"store.json", "events", "releases"}:
        raise ValueError("exact install-root layout required")
    _private_directory(root / "events")
    _private_directory(root / "releases")
    return root, _marker(root)


@contextmanager
def _locked(root):
    root, marker = _root(root)
    descriptor = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX)
        yield root, marker
    finally:
        fcntl.flock(descriptor, fcntl.LOCK_UN)
        os.close(descriptor)


def _events(root, marker):
    result = []
    previous = None
    for expected_sequence, path in enumerate(sorted((root / "events").iterdir()), 1):
        match = EVENT_NAME.fullmatch(path.name)
        if match is None or int(match.group(1)) != expected_sequence:
            raise ValueError("install event sequence is not contiguous")
        raw = _private_bytes(path)
        digest = hashlib.sha256(raw).hexdigest()
        if digest != match.group(2):
            raise ValueError("install event digest changed")
        value = _json(raw)
        if (
            not isinstance(value, dict)
            or set(value)
            != {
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
            or value["contract"] != EVENT_CONTRACT
            or value["sequence"] != expected_sequence
            or value["deployment_id"] != marker["deployment_id"]
            or value["previous_sha256"] != previous
            or not isinstance(value["kind"], str)
            or not isinstance(value["data"], dict)
        ):
            raise ValueError("invalid install event")
        if value["operation_id"] is not None:
            _operation(value["operation_id"])
            _sha(value["request_sha256"])
        elif value["request_sha256"] is not None:
            raise ValueError("install event operation binding mismatch")
        recorded_at = datetime.fromisoformat(value["recorded_at"])
        offset = recorded_at.utcoffset()
        if offset is None or offset.total_seconds() != 0:
            raise ValueError("install event timestamp must be UTC")
        result.append((value, digest))
        previous = digest
    if not result or result[0][0]["kind"] != "Initialized":
        raise ValueError("install-root initialization event required")
    return result


def _append(root, marker, events, kind, operation_id, request_sha256, data):
    sequence = len(events) + 1
    value = {
        "contract": EVENT_CONTRACT,
        "sequence": sequence,
        "deployment_id": marker["deployment_id"],
        "kind": kind,
        "operation_id": operation_id,
        "request_sha256": request_sha256,
        "previous_sha256": events[-1][1] if events else None,
        "recorded_at": datetime.now(UTC).isoformat(),
        "data": data,
    }
    raw = _canonical(value) + b"\n"
    digest = hashlib.sha256(raw).hexdigest()
    _write_new(root / "events" / f"{sequence:020d}-{digest}.json", raw)
    _sync(root / "events")
    events.append((value, digest))
    return value


def _state(root, marker, *, verify_releases=True):
    events = _events(root, marker)
    installed = set()
    active = None
    pending_installs = {}
    pending_removals = {}
    operations: dict[str, str] = {}
    for event, _ in events:
        operation_id = event["operation_id"]
        if operation_id is not None:
            previous = operations.setdefault(operation_id, event["request_sha256"])
            if previous != event["request_sha256"]:
                raise ValueError("operation request digest changed")
        kind, data = event["kind"], event["data"]
        bundle = data.get("bundle_sha256")
        if bundle is not None:
            _sha(bundle)
        if kind == "InstallRequested":
            pending_installs[bundle] = {
                **data,
                "_operation_id": operation_id,
                "_request_sha256": event["request_sha256"],
            }
        elif kind in {"Installed", "InstallObserved"}:
            installed.add(bundle)
            pending_installs.pop(bundle, None)
        elif kind in {"Activated", "ActivationObserved", "RolledBack"}:
            if bundle not in installed:
                raise ValueError("active release was not installed")
            active = bundle
        elif kind == "RemovalRequested":
            pending_removals[bundle] = {
                **data,
                "_operation_id": operation_id,
                "_request_sha256": event["request_sha256"],
            }
        elif kind in {"Removed", "RemovalObserved"}:
            if active == bundle:
                raise ValueError("active release cannot be removed")
            installed.discard(bundle)
            pending_removals.pop(bundle, None)
        elif kind != "Initialized":
            raise ValueError("unknown install event kind")
    if set(pending_installs) & set(pending_removals):
        raise ValueError("release has conflicting pending operations")
    names = {item.name for item in (root / "releases").iterdir()}
    disk = {name for name in names if SHA256.fullmatch(name) is not None}
    staging = {
        match.group(1) for name in names if (match := INSTALL_STAGING.fullmatch(name)) is not None
    }
    if len(disk) + len(staging) != len(names):
        raise ValueError("unexpected install release directory")
    if staging - set(pending_installs):
        raise ValueError("orphaned install staging directory")
    allowed = installed | set(pending_installs) | set(pending_removals)
    if disk - allowed or (installed - set(pending_removals)) - disk:
        raise ValueError("install release files differ from event history")
    if verify_releases:
        for digest in installed - set(pending_removals):
            document = _bundle_document(root / "releases" / digest, digest)
            if (
                document["deployment_id"] != marker["deployment_id"]
                or document["schema_version"] != marker["schema_version"]
            ):
                raise ValueError("installed release binding changed")
    return {
        "events": events,
        "installed": installed,
        "active": active,
        "pending_installs": pending_installs,
        "pending_removals": pending_removals,
        "operations": operations,
    }


def _status(marker, state, replay=False):
    return {
        "contract": STORE_CONTRACT,
        "deployment_id": marker["deployment_id"],
        "schema_version": marker["schema_version"],
        "active_bundle_sha256": state["active"],
        "installed_bundle_sha256": sorted(state["installed"]),
        "pending_install_bundle_sha256": sorted(state["pending_installs"]),
        "pending_removal_bundle_sha256": sorted(state["pending_removals"]),
        "event_count": len(state["events"]),
        "replay": replay,
        "service_manager_contacted": False,
        "data_removed": False,
    }


def initialize_install_root(root: Path, bundle_directory: Path, bundle_sha256: str):
    root = _safe_path(root)
    bundle_directory = _safe_path(bundle_directory)
    bundle_sha256 = _sha(bundle_sha256)
    document = _bundle_document(bundle_directory, bundle_sha256)
    created = []
    root_created = False
    try:
        root.mkdir(mode=0o700)
        root_created = True
        for name in ("events", "releases"):
            path = root / name
            path.mkdir(mode=0o700)
            created.append(path)
        marker = {
            "contract": STORE_CONTRACT,
            "deployment_id": document["deployment_id"],
            "schema_version": document["schema_version"],
        }
        _write_new(root / "store.json", _canonical(marker) + b"\n")
        created.append(root / "store.json")
        _append(root, marker, [], "Initialized", None, None, {})
        _sync(root)
        return _status(marker, _state(root, marker))
    except Exception:
        if root_created:
            events = root / "events"
            if events.is_dir():
                for path in events.iterdir():
                    path.unlink(missing_ok=True)
            for path in reversed(created):
                try:
                    path.unlink() if path.is_file() else path.rmdir()
                except OSError:
                    pass
            try:
                root.rmdir()
            except OSError:
                pass
        raise


def _request(operation_id, action, **data):
    operation_id = _operation(operation_id)
    request = {"action": action, **data}
    return operation_id, _digest(request), request


def _operation_events(state, operation_id, request_sha256):
    if operation_id not in state["operations"]:
        return []
    if state["operations"][operation_id] != request_sha256:
        raise ValueError("deployment operation replay conflict")
    return [event for event, _ in state["events"] if event["operation_id"] == operation_id]


def _clear_staging(temporary, files):
    _private_directory(temporary)
    names = {item.name for item in temporary.iterdir()}
    if names - files:
        raise ValueError("unexpected install staging file")
    for name in names:
        (temporary / name).unlink()
    temporary.rmdir()
    _sync(temporary.parent)


def _copy_release(source, target, bundle_sha256, *, fail_during_copy=False):
    files = service_bundle_files(source, bundle_sha256)
    temporary = target.parent / f".install-{target.name}"
    if temporary.exists():
        _clear_staging(temporary, files)
    temporary.mkdir(mode=0o700)
    try:
        for index, name in enumerate(sorted(files)):
            _write_new(temporary / name, _bundle_bytes(source / name))
            if fail_during_copy and index == 0:
                raise RuntimeError("injected failure during install copy")
        _sync(temporary)
        temporary.rename(target)
        _sync(target.parent)
    except Exception:
        if temporary.is_dir() and not fail_during_copy:
            _clear_staging(temporary, files)
        raise


def _complete_install(
    root,
    marker,
    state,
    bundle_sha256,
    source_directory,
    operation_id,
    request,
    *,
    fail_during_copy=False,
    fail_after_copy=False,
):
    target = root / "releases" / bundle_sha256
    if not target.exists():
        source = _safe_path(source_directory)
        document = _bundle_document(source, bundle_sha256)
        if (
            document["deployment_id"] != marker["deployment_id"]
            or document["schema_version"] != marker["schema_version"]
        ):
            raise ValueError("bundle does not belong to this install root")
        _copy_release(
            source,
            target,
            bundle_sha256,
            fail_during_copy=fail_during_copy,
        )
    _bundle_document(target, bundle_sha256)
    if fail_after_copy:
        raise RuntimeError("injected failure after install copy")
    _append(
        root,
        marker,
        state["events"],
        "Installed",
        operation_id,
        request,
        {"bundle_sha256": bundle_sha256},
    )


def install_release(
    root: Path,
    bundle_directory: Path,
    bundle_sha256: str,
    operation_id: str,
    *,
    fail_after=None,
):
    bundle_directory = _safe_path(bundle_directory)
    bundle_sha256 = _sha(bundle_sha256)
    document = _bundle_document(bundle_directory, bundle_sha256)
    operation_id, request_sha256, _ = _request(
        operation_id,
        "install",
        bundle_sha256=bundle_sha256,
        source_directory=str(bundle_directory),
    )
    with _locked(root) as (root, marker):
        if (
            document["deployment_id"] != marker["deployment_id"]
            or document["schema_version"] != marker["schema_version"]
        ):
            raise ValueError("bundle does not belong to this install root")
        state = _state(root, marker)
        replay = _operation_events(state, operation_id, request_sha256)
        if any(event["kind"] in {"Installed", "InstallObserved"} for event in replay):
            return _status(marker, state, replay=True)
        if bundle_sha256 in state["installed"]:
            _append(
                root,
                marker,
                state["events"],
                "InstallObserved",
                operation_id,
                request_sha256,
                {"bundle_sha256": bundle_sha256},
            )
            return _status(marker, _state(root, marker), replay=False)
        if bundle_sha256 in state["pending_installs"] and not replay:
            raise ValueError("release installation is already pending")
        if not replay:
            _append(
                root,
                marker,
                state["events"],
                "InstallRequested",
                operation_id,
                request_sha256,
                {
                    "bundle_sha256": bundle_sha256,
                    "source_directory": str(bundle_directory),
                },
            )
            if fail_after == "intent":
                raise RuntimeError("injected failure after install intent")
            state = _state(root, marker, verify_releases=False)
        _complete_install(
            root,
            marker,
            state,
            bundle_sha256,
            str(bundle_directory),
            operation_id,
            request_sha256,
            fail_during_copy=fail_after == "partial-copy",
            fail_after_copy=fail_after == "copy",
        )
        return _status(marker, _state(root, marker))


def activate_release(
    root: Path,
    bundle_sha256: str,
    expected_current: str | None,
    operation_id: str,
    *,
    rollback=False,
):
    bundle_sha256 = _sha(bundle_sha256)
    if expected_current is not None:
        expected_current = _sha(expected_current)
    action = "rollback" if rollback else "activate"
    operation_id, request_sha256, _ = _request(
        operation_id,
        action,
        bundle_sha256=bundle_sha256,
        expected_current=expected_current,
    )
    with _locked(root) as (root, marker):
        state = _state(root, marker)
        replay = _operation_events(state, operation_id, request_sha256)
        if replay:
            return _status(marker, state, replay=True)
        if state["active"] != expected_current:
            raise ValueError("active release compare-and-swap failed")
        if bundle_sha256 not in state["installed"]:
            raise ValueError("activation requires an installed release")
        if bundle_sha256 in state["pending_removals"]:
            raise ValueError("release removal is pending")
        if rollback and not any(
            event["kind"] in {"Activated", "ActivationObserved", "RolledBack"}
            and event["data"].get("bundle_sha256") == bundle_sha256
            for event, _ in state["events"]
        ):
            raise ValueError("rollback requires a previously active release")
        kind = "RolledBack" if rollback else "Activated"
        if bundle_sha256 == state["active"]:
            kind = "ActivationObserved"
        _append(
            root,
            marker,
            state["events"],
            kind,
            operation_id,
            request_sha256,
            {"bundle_sha256": bundle_sha256, "expected_current": expected_current},
        )
        return _status(marker, _state(root, marker))


def _delete_release(path, files):
    if path.is_dir():
        if {item.name for item in path.iterdir()} != set(files):
            raise ValueError("installed release file set changed")
        for name in sorted(files):
            (path / name).unlink()
        path.rmdir()
        _sync(path.parent)


def _removal_files(path, data):
    files = data.get("files")
    if files is not None:
        if (
            not isinstance(files, list)
            or not files
            or any(
                not isinstance(name, str) or Path(name).name != name or name in {".", ".."}
                for name in files
            )
            or len(files) != len(set(files))
        ):
            raise ValueError("invalid removal file set")
        return files
    if path.is_dir():
        return sorted(service_bundle_files(path, path.name))
    return sorted(set(SERVICE_COMMANDS) | {"bundle.json"})


def _complete_removal(
    root,
    marker,
    state,
    bundle_sha256,
    operation_id,
    request_sha256,
    files,
):
    _delete_release(root / "releases" / bundle_sha256, files)
    _append(
        root,
        marker,
        state["events"],
        "Removed",
        operation_id,
        request_sha256,
        {"bundle_sha256": bundle_sha256},
    )


def remove_release(
    root: Path,
    bundle_sha256: str,
    operation_id: str,
    *,
    fail_after=None,
):
    bundle_sha256 = _sha(bundle_sha256)
    operation_id, request_sha256, _ = _request(operation_id, "remove", bundle_sha256=bundle_sha256)
    with _locked(root) as (root, marker):
        state = _state(root, marker)
        replay = _operation_events(state, operation_id, request_sha256)
        if any(event["kind"] in {"Removed", "RemovalObserved"} for event in replay):
            return _status(marker, state, replay=True)
        if state["active"] == bundle_sha256:
            raise ValueError("active release cannot be removed")
        if bundle_sha256 not in state["installed"]:
            _append(
                root,
                marker,
                state["events"],
                "RemovalObserved",
                operation_id,
                request_sha256,
                {"bundle_sha256": bundle_sha256},
            )
            return _status(marker, _state(root, marker))
        if bundle_sha256 in state["pending_removals"] and not replay:
            raise ValueError("release removal is already pending")
        if not replay:
            files = sorted(service_bundle_files(root / "releases" / bundle_sha256, bundle_sha256))
            _append(
                root,
                marker,
                state["events"],
                "RemovalRequested",
                operation_id,
                request_sha256,
                {"bundle_sha256": bundle_sha256, "files": files},
            )
            if fail_after == "intent":
                raise RuntimeError("injected failure after removal intent")
            state = _state(root, marker)
        else:
            files = _removal_files(
                root / "releases" / bundle_sha256,
                state["pending_removals"][bundle_sha256],
            )
        _delete_release(root / "releases" / bundle_sha256, files)
        if fail_after == "delete":
            raise RuntimeError("injected failure after release deletion")
        _append(
            root,
            marker,
            state["events"],
            "Removed",
            operation_id,
            request_sha256,
            {"bundle_sha256": bundle_sha256},
        )
        return _status(marker, _state(root, marker))


def recover_install_root(root: Path):
    with _locked(root) as (root, marker):
        state = _state(root, marker, verify_releases=False)
        for bundle_sha256, data in list(state["pending_installs"].items()):
            _complete_install(
                root,
                marker,
                state,
                bundle_sha256,
                data["source_directory"],
                data["_operation_id"],
                data["_request_sha256"],
            )
            state = _state(root, marker, verify_releases=False)
        for bundle_sha256 in list(state["pending_removals"]):
            data = state["pending_removals"][bundle_sha256]
            files = _removal_files(root / "releases" / bundle_sha256, data)
            _complete_removal(
                root,
                marker,
                state,
                bundle_sha256,
                data["_operation_id"],
                data["_request_sha256"],
                files,
            )
            state = _state(root, marker, verify_releases=False)
        return _status(marker, _state(root, marker))


def install_status(root: Path):
    with _locked(root) as (root, marker):
        return _status(marker, _state(root, marker))
