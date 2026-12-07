"""Read only the enrolled boot's exact NVIDIA kernel initialization banner."""

import ctypes as c
import json
import os
import re
from pathlib import Path


def initialized_at(directory, boot, banner):
    lib = c.CDLL("libsystemd.so.0")
    journal = c.c_void_p()

    def checked(rc):
        if rc < 0:
            raise OSError(-rc, "journal read failed")
        return rc

    checked(lib.sd_journal_open_directory(c.byref(journal), os.fsencode(directory), 0))
    try:
        fields = {
            "_BOOT_ID": boot.replace("-", ""),
            "_TRANSPORT": "kernel",
            "SYSLOG_FACILITY": "0",
            "MESSAGE": "NVRM: loading " + banner,
        }
        for name, value in fields.items():
            entry = (name + "=" + value).encode()
            checked(lib.sd_journal_add_match(journal, entry, c.c_size_t(len(entry))))
        checked(lib.sd_journal_seek_tail(journal))
        if checked(lib.sd_journal_previous(journal)) == 0:
            return None
        ptr, size = c.c_void_p(), c.c_size_t()
        checked(
            lib.sd_journal_get_data(
                journal, b"_SOURCE_MONOTONIC_TIMESTAMP", c.byref(ptr), c.byref(size)
            )
        )
        if size.value > 64:
            raise ValueError("Invalid kernel clock")
        raw = c.string_at(ptr, size.value)
        m = re.fullmatch(rb"_SOURCE_MONOTONIC_TIMESTAMP=([0-9]{1,19})", raw)
        if m is None:
            raise ValueError("Invalid kernel clock")
        return int(m[1])
    finally:
        lib.sd_journal_close(journal)


def inspect(boot):
    result = dict(status="unavailable", banner=None, source_us=None)
    try:
        if Path("/proc/sys/kernel/random/boot_id").read_text().strip() != boot:
            return result
        line = Path("/proc/driver/nvidia/version").read_text().splitlines()[0]
        prefix = "NVRM version: "
        if not line.startswith(prefix):
            return result
        banner = line[len(prefix) :]
        if not re.fullmatch(r"NVIDIA UNIX (?:Open )?Kernel Module[^\r\n]{1,240}", banner):
            return result
        if Path("/sys/module/nvidia/initstate").read_text().strip() != "live":
            return result
        # Open the specific machine directory. sd-journal does not recurse when
        # given a directory of journal files. Refuse ambiguity or redirection.
        dirs = [
            p
            for p in Path("/host-journal").iterdir()
            if re.fullmatch(r"[0-9a-f]{32}", p.name) and not p.is_symlink() and p.is_dir()
        ]
        if len(dirs) != 1 or not (dirs[0] / "system.journal").is_file():
            return result
        event = initialized_at(dirs[0], boot, banner)
        result.update(
            status="matched" if event is not None else "no_match", banner=banner, source_us=event
        )
    except (OSError, ValueError, IndexError, AttributeError):
        return result
    return result


if __name__ == "__main__":
    scope = json.loads(os.environ["SCOPE"])
    Path("/sample/module.json").write_text(json.dumps(inspect(scope["boot_id"])))
