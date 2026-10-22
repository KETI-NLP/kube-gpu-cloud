"""Owner-private filesystem archive; persistence and custody require separate acceptance."""

import hashlib
import os
import re
import stat
from pathlib import Path
from uuid import UUID, uuid4

MAX_OBJECT = 131072


class LocalObservationArchive:
    def __init__(self, root, store_id, *, read_only=False):
        if type(read_only) is not bool:
            raise ValueError("ArchiveReadOnlyFlagInvalid")
        self.read_only = read_only
        self.root = Path(root).absolute()
        self.store_id = str(UUID(store_id))
        if any(p.is_symlink() for p in (self.root, *self.root.parents)):
            raise ValueError("ArchiveSymlink")
        if read_only:
            # Verification must not create a missing root or repair its identity.
            self._directory()
            if self._read("store-id", 36) != self.store_id.encode():
                raise ValueError("ArchiveStoreIdentityMismatch")
            return
        self.root.mkdir(parents=True, mode=0o700, exist_ok=True)
        self._directory()
        marker = self.root / "store-id"
        if not marker.exists() and any(self.root.iterdir()):
            # A missing identity is not an empty new store. Do not relabel retained
            # objects or interrupted files, even when the requested UUID is known.
            raise ValueError("ArchiveStoreIdentityMissing")
        try:
            fd = os.open(marker, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        except FileExistsError:
            pass
        else:
            with os.fdopen(fd, "wb") as f:
                f.write(self.store_id.encode())
                f.flush()
                os.fsync(f.fileno())
            self._sync_directory()
        if self._read("store-id", 36) != self.store_id.encode():
            raise ValueError("ArchiveStoreIdentityMismatch")

    def _directory(self):
        if any(p.is_symlink() for p in (self.root, *self.root.parents)):
            raise ValueError("ArchiveSymlink")
        s = self.root.stat()
        if not stat.S_ISDIR(s.st_mode) or s.st_uid != os.geteuid() or s.st_mode & 0o077:
            raise ValueError("PrivateArchiveRequired")

    def _sync_directory(self):
        fd = os.open(self.root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)

    def _read(self, name, maximum):
        self._directory()
        fd = os.open(self.root / name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, "rb") as f:
            s = os.fstat(f.fileno())
            if (
                not stat.S_ISREG(s.st_mode)
                or s.st_uid != os.geteuid()
                or s.st_mode & 0o077
                or s.st_size > maximum
            ):
                raise ValueError("InvalidArchiveObject")
            data = f.read(maximum + 1)
            if len(data) > maximum:
                raise ValueError("ArchiveObjectTooLarge")
            return data

    def get(self, key: str) -> bytes:
        if not isinstance(key, str) or not re.fullmatch("[a-f0-9]{64}", key):
            raise ValueError("InvalidArchiveKey")
        if self._read("store-id", 36) != self.store_id.encode():
            raise ValueError("ArchiveStoreIdentityMismatch")
        data = self._read(key, MAX_OBJECT)
        if hashlib.sha256(data).hexdigest() != key:
            raise ValueError("ArchiveDigestMismatch")
        return data

    def put(self, content: bytes) -> str:
        if self.read_only:
            raise ValueError("ArchiveReadOnly")
        if not content or len(content) > MAX_OBJECT:
            raise ValueError("ArchiveObjectTooLarge")
        self._directory()
        key = hashlib.sha256(content).hexdigest()
        temporary = self.root / (".pending-" + uuid4().hex)
        fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(content)
                f.flush()
                os.fsync(f.fileno())
            try:
                os.link(temporary, self.root / key, follow_symlinks=False)
            except FileExistsError:
                pass
            temporary.unlink()
            self._sync_directory()
            if self.get(key) != content:
                raise ValueError("ArchiveObjectConflict")
            return key
        finally:
            temporary.unlink(missing_ok=True)
