"""Shared private SQLite intent history, not a resource or accounting authority."""

import os
import sqlite3
import stat
from pathlib import Path

from gpu_platform_evidence import canonical, digest

SCHEMA = """
                CREATE TABLE IF NOT EXISTS scope(id INTEGER PRIMARY KEY CHECK(id=1), body TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY, body TEXT NOT NULL,
                    previous_hash TEXT NOT NULL, event_hash TEXT NOT NULL);
                CREATE TRIGGER IF NOT EXISTS scope_update BEFORE UPDATE ON scope
                    BEGIN SELECT RAISE(ABORT,'immutable scope'); END;
                CREATE TRIGGER IF NOT EXISTS scope_delete BEFORE DELETE ON scope
                    BEGIN SELECT RAISE(ABORT,'retained scope'); END;
                CREATE TRIGGER IF NOT EXISTS event_update BEFORE UPDATE ON events
                    BEGIN SELECT RAISE(ABORT,'immutable event'); END;
                CREATE TRIGGER IF NOT EXISTS event_delete BEFORE DELETE ON events
                    BEGIN SELECT RAISE(ABORT,'retained event'); END;
            """


def require(condition, code):
    if not condition:
        raise ValueError(code)


def schema_rows(connection):
    return connection.execute(
        "SELECT type,name,tbl_name,sql FROM sqlite_schema ORDER BY name"
    ).fetchall()


def expected_schema():
    with sqlite3.connect(":memory:") as connection:
        connection.executescript(SCHEMA)
        return schema_rows(connection)


def open_history(directory, filename, header, *, read_only, prefix, verify_schema=False):
    """Preserve the existing secure-import file, schema and scope representation."""
    require(type(read_only) is bool and type(verify_schema) is bool, prefix + "ReadOnlyInvalid")
    directory = Path(directory)
    info = directory.lstat()
    require(
        directory.is_absolute()
        and ".." not in directory.parts
        and stat.S_ISDIR(info.st_mode)
        and info.st_uid == os.geteuid()
        and stat.S_IMODE(info.st_mode) == 0o700,
        prefix + "PrivateDirectoryRequired",
    )
    require(type(filename) is str and Path(filename).name == filename, prefix + "FilenameInvalid")
    path = directory / filename
    if not read_only:
        try:
            fd = os.open(
                path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600
            )
        except FileExistsError:
            pass
        else:
            os.close(fd)
            parent = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
            try:
                os.fsync(parent)
            finally:
                os.close(parent)
    info = path.lstat()
    require(
        stat.S_ISREG(info.st_mode)
        and info.st_uid == os.geteuid()
        and info.st_nlink == 1
        and stat.S_IMODE(info.st_mode) == 0o600,
        prefix + "PrivateJournalRequired",
    )
    connection = sqlite3.connect(
        path.as_uri() + "?mode=ro" if read_only else path,
        timeout=5,
        isolation_level=None,
        uri=read_only,
    )
    try:
        if read_only:
            connection.execute("PRAGMA query_only=ON")
        else:
            connection.execute("PRAGMA journal_mode=DELETE")
            connection.execute("PRAGMA synchronous=EXTRA")
            connection.execute("PRAGMA max_page_count=16384")
            if verify_schema:
                rows = schema_rows(connection)
                require(not rows or rows == expected_schema(), prefix + "JournalCorrupt")
            connection.executescript(SCHEMA)
            connection.execute("BEGIN IMMEDIATE")
            try:
                expected = canonical(header).decode()
                rows = connection.execute("SELECT body FROM scope").fetchall()
                require(not rows or rows == [(expected,)], prefix + "ScopeChanged")
                if not rows:
                    connection.execute("INSERT INTO scope VALUES(1,?)", (expected,))
                connection.commit()
            except BaseException:
                connection.rollback()
                raise
        if verify_schema:
            require(schema_rows(connection) == expected_schema(), prefix + "JournalCorrupt")
        require(
            connection.execute("SELECT body FROM scope").fetchall()
            == [(canonical(header).decode(),)],
            prefix + "ScopeChanged",
        )
        current = path.lstat()
        require(
            (current.st_dev, current.st_ino) == (info.st_dev, info.st_ino)
            and current.st_nlink == 1
            and stat.S_IMODE(current.st_mode) == 0o600,
            prefix + "PrivateJournalRequired",
        )
        return connection
    except BaseException:
        connection.close()
        raise


def append_event(connection, event, previous, *, prefix):
    raw = canonical(event).decode()
    require(len(raw) <= 16384, prefix + "EventTooLarge")
    head = digest({"previous_hash": previous, "body": event})
    count = connection.execute("SELECT count(*) FROM events").fetchone()[0]
    connection.execute(
        "INSERT INTO events(seq,body,previous_hash,event_hash) VALUES(?,?,?,?)",
        (count + 1, raw, previous, head),
    )
    return head
