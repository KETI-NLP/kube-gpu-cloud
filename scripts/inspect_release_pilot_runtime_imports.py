"""Bounded explicit-directory import inventory; no remote access or native merge."""

import argparse
import hashlib
import json
import os
import stat
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.inspect_release_pilot_runtime import MAX_BYTES, project_import  # noqa: E402

MAX_FILES = 32
MAX_TOTAL_BYTES = 4 * MAX_BYTES
MAX_ENTRIES = 256
DIRECTORY_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
FILE_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC


def _require(value, code="RuntimeImportInputInvalid"):
    if not value:
        raise ValueError(code)


def _identity(value, *, directory=False):
    fields: tuple[str, ...] = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid")
    if not directory:
        fields += ("st_size", "st_nlink", "st_mtime_ns", "st_ctime_ns")
    return tuple(getattr(value, name) for name in fields)


def _names(descriptor):
    names: list[str] = []
    with os.scandir(descriptor) as entries:
        for entry in entries:
            _require(len(names) < MAX_ENTRIES, "RuntimeImportCapacity")
            _require(len(entry.name.encode("utf-8")) <= 512)
            names.append(entry.name)
    names.sort()
    selected = [name for name in names if name.endswith(".toml")]
    _require(len(selected) <= MAX_FILES, "RuntimeImportCapacity")
    return names, selected


def capture(directory):
    """Return bytes in memory only; caller must authorize any actual host read.

    Every path component is opened without following symlinks. Ancestor identity
    is rechecked without making unrelated ancestor directory writes a failure.
    The selected directory/list and all selected file identities are checked
    again after the last read. Names never leave this function.
    """
    text = os.fspath(directory)
    path = Path(text)
    _require(path.is_absolute() and str(path) == text and ".." not in path.parts)
    _require(1 < len(path.parts) <= 64 and len(text) <= 4096)
    descriptors, guards, names_before, file_guards, raw_files = [], [], None, [], []
    state, total = "Present", 0
    try:
        descriptors.append(os.open("/", DIRECTORY_FLAGS))
        for index, part in enumerate(path.parts[1:]):
            parent = descriptors[-1]
            try:
                descriptor = os.open(part, DIRECTORY_FLAGS, dir_fd=parent)
            except FileNotFoundError:
                _require(index == len(path.parts) - 2, "RuntimeImportDirectoryUnavailable")
                guards.append((parent, part, None))
                state = "Absent"
                break
            descriptors.append(descriptor)
            guards.append((parent, part, _identity(os.fstat(descriptor), directory=True)))
        if state == "Present":
            descriptor = descriptors[-1]
            directory_before = _identity(os.fstat(descriptor))
            names_before, selected = _names(descriptor)
            for name in selected:
                before_path = _identity(os.stat(name, dir_fd=descriptor, follow_symlinks=False))
                file = os.open(name, FILE_FLAGS, dir_fd=descriptor)
                try:
                    before = os.fstat(file)
                    _require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1)
                    _require(0 <= before.st_size <= MAX_BYTES, "RuntimeImportCapacity")
                    _require(total + before.st_size <= MAX_TOTAL_BYTES, "RuntimeImportCapacity")
                    _require(before_path == _identity(before), "RuntimeImportInputChanged")
                    raw = b""
                    while chunk := os.read(file, min(4096, MAX_BYTES + 1 - len(raw))):
                        raw += chunk
                        _require(len(raw) <= MAX_BYTES, "RuntimeImportCapacity")
                    _require(
                        len(raw) == before.st_size and _identity(os.fstat(file)) == before_path,
                        "RuntimeImportInputChanged",
                    )
                finally:
                    os.close(file)
                total += len(raw)
                file_guards.append((name, before_path))
                raw_files.append(raw)
            _require(_names(descriptor)[0] == names_before, "RuntimeImportInputChanged")
            _require(
                _identity(os.fstat(descriptor)) == directory_before, "RuntimeImportInputChanged"
            )
            for name, identity in file_guards:
                _require(
                    _identity(os.stat(name, dir_fd=descriptor, follow_symlinks=False)) == identity,
                    "RuntimeImportInputChanged",
                )
        for parent, part, identity in guards:
            try:
                value = os.stat(part, dir_fd=parent, follow_symlinks=False)
            except FileNotFoundError:
                _require(identity is None, "RuntimeImportInputChanged")
            else:
                _require(
                    identity is not None and _identity(value, directory=True) == identity,
                    "RuntimeImportInputChanged",
                )
        return {"directory_state": state, "total_bytes": total, "raw_files": raw_files}
    except (OSError, UnicodeError):
        # Do not expose file names, paths or credential-bearing native errors.
        raise ValueError("RuntimeImportDirectoryUnavailable") from None
    finally:
        for descriptor in reversed(descriptors):
            os.close(descriptor)


def inspect(directory):
    captured = capture(directory)
    fragments = [
        {"index": index, "projection": project_import(raw, hashlib.sha256(raw).hexdigest())}
        for index, raw in enumerate(captured["raw_files"])
    ]
    return {
        "contract": "gpu-platform-containerd-import-directory-inspection/v1",
        "directory_state": captured["directory_state"],
        "matching_file_count": len(fragments),
        "total_bytes": captured["total_bytes"],
        "fragments": fragments,
        "selected_directory_list_file_path_identity_rechecked": True,
        "file_names_paths_and_raw_exported": False,
        "nested_imports_followed": False,
        "effective_config_merge_verified": False,
        "runtime_binary_or_active_config_verified": False,
        "host_or_node_identity_verified": False,
        "allocation_authority_verified": False,
        "launch_fence_verified": False,
        "independent_deadline_verified": False,
        "physical_release_verified": False,
        "accounting_eligible": False,
        "settlement_authorized": False,
        "execution_enabled": False,
        "additional_host_read_authorized": False,
        "network_requests": 0,
        "file_writes": 0,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        result = inspect(args.directory)
    except (ValueError, RecursionError) as error:
        allowed = {
            "RuntimeImportInputInvalid",
            "RuntimeImportCapacity",
            "RuntimeImportInputChanged",
            "RuntimeImportDirectoryUnavailable",
            "RuntimeProfileInputInvalid",
            "RuntimeProfileTomlInvalid",
        }
        code = (
            str(error)
            if type(error) is ValueError and str(error) in allowed
            else "RuntimeImportInspectionFailed"
        )
        print(json.dumps({"error": code}), file=sys.stderr)
        return 1
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
