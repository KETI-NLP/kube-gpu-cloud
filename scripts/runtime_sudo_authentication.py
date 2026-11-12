"""One-shot sudo authentication on the SAME original SSH pipes.

Only an explicit operator-terminal reader may supply a password. No password
in argv/environment/journal, no policy changes, reconnect or child adoption.
Authentication is not native, allocation, end/fence or accounting authority.
"""

import getpass
import os
import re
import select
import subprocess
import threading
import time
import warnings

MAX_DIAGNOSTIC = 65536
CHECKPOINTS = frozenset(
    {
        "Created",
        "CurrentCheck",
        "CurrentChecked",
        "ReadingOperatorTerminal",
        "WritingPassword",
        "PasswordWritten",
        "WaitingForAuthentication",
        "ReadingAuthenticationStderr",
        "ReadingRootReady",
        "Authenticated",
    }
)
DIAGNOSTIC_TAGS = {
    "SSHAuthenticationDenied": (b"permission denied",),
    "SSHHostKeyRejected": (
        b"host key verification failed",
        b"remote host identification has changed",
    ),
    "SSHConnectionFailed": (b"no route to host", b"connection refused", b"connection timed out"),
    "SudoPasswordRequired": (b"a password is required", b"no password was provided"),
    "SudoPolicyDenied": (b"not in the sudoers", b"not allowed to execute"),
    "SudoTerminalRequired": (b"a terminal is required", b"must have a tty"),
}


class SudoAuthenticationPending(TimeoutError):
    """Only observation of this same authentication is pending."""


def require(value):
    if not value:
        raise ValueError("OriginalSudoAuthenticationRejected")


def markers(token):
    require(type(token) is str and re.fullmatch(r"[a-f0-9]{32}", token) is not None)
    return ("GP_SUDO_" + token + ":").encode(), ("GP_SUDO_READY_" + token + "\n").encode()


def terminal_password(prompt):
    """No getpass fallback to redirected stdin, which belongs to the protocol."""
    with open("/dev/tty", "w") as terminal:
        require(terminal.isatty())
        # getpass independently opens the same controlling terminal, disables
        # echo and restores it. Refuse a non-terminal before invoking it.
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            return getpass.getpass(prompt, stream=terminal)


class SudoAuthentication:
    def __init__(self, child, token, password_reader, check_current):
        require(type(child) is subprocess.Popen and child.poll() is None)
        require(not child.text_mode and callable(password_reader) and callable(check_current))
        require(child.stdin is not None and child.stdout is not None and child.stderr is not None)
        self.child = child
        self.prompt, self.ready_line = markers(token)
        self.password_reader, self.check_current = password_reader, check_current
        self.pid, self.tid = os.getpid(), threading.get_native_id()
        self.stdin, self.stdout, self.stderr = child.stdin, child.stdout, child.stderr
        self.policy = self._policy()
        self.diagnostic = bytearray()
        self.output = bytearray()
        self.prompt_seen = self.ready = self.rejected = False
        self.stderr_eof = False
        self.stderr_bytes = 0
        self.drainer = None
        self.checkpoint = "Created"
        self.diagnostic_tags = set()

    def failure_snapshot(self):
        """Closed metadata only, readable even after rejection; no authority."""
        return dict(
            checkpoint=self.checkpoint if self.checkpoint in CHECKPOINTS else "Unknown",
            prompt_seen=self.prompt_seen is True,
            root_ready_seen=self.ready is True,
            rejected=self.rejected is True,
            stderr_bytes=self.stderr_bytes if type(self.stderr_bytes) is int else None,
            ready_bytes=len(self.output),
            diagnostic_tags=sorted(self.diagnostic_tags & DIAGNOSTIC_TAGS.keys()),
        )

    def _policy(self):
        require(
            self.child.stdin is self.stdin
            and self.child.stdout is self.stdout
            and self.child.stderr is self.stderr
        )
        return (
            id(self.child),
            self.child.pid,
            tuple(self.child.args),
            id(self.password_reader),
            id(self.check_current),
            self.prompt,
            self.ready_line,
            *[
                (id(stream), *self._fd_pin(stream))
                for stream in (self.stdin, self.stdout, self.stderr)
            ],
        )

    @staticmethod
    def _fd_pin(stream):
        info = os.fstat(stream.fileno())
        return info.st_dev, info.st_ino, info.st_mode

    def current(self):
        self.checkpoint = "CurrentCheck"
        require(os.getpid() == self.pid and threading.get_native_id() == self.tid)
        require(not self.rejected and self.policy == self._policy())
        require(self.check_current() is True)
        require(self.policy == self._policy())
        self.checkpoint = "CurrentChecked"

    def _password(self):
        require(not self.prompt_seen and not self.output)
        self.prompt_seen = True  # Even cancellation/revocation consumes this prompt.
        self.current()
        secret = None
        raw = None
        try:
            self.checkpoint = "ReadingOperatorTerminal"
            secret = self.password_reader("기존 관리 계정의 sudo 비밀번호 (저장하지 않음): ")
            require(type(secret) is str and 0 < len(secret) <= 1024)
            require(not any(c in secret for c in ("\r", "\n", "\x00")))
            raw = bytearray(secret.encode("utf-8") + b"\n")
            require(len(raw) <= 4096)
            self.current()  # Recheck AFTER the operator entered the password.
            self.checkpoint = "WritingPassword"
            require(os.write(self.stdin.fileno(), raw) == len(raw))
            self.checkpoint = "PasswordWritten"
        finally:
            if raw is not None:
                raw[:] = b"\x00" * len(raw)
            # Python strings cannot be reliably zeroized; do not retain them.
            secret = raw = None

    def _diagnostics(self, raw):
        self.stderr_bytes += len(raw)
        require(self.stderr_bytes <= MAX_DIAGNOSTIC)
        self.diagnostic.extend(raw)
        lowered = self.diagnostic.lower()
        for tag, needles in DIAGNOSTIC_TAGS.items():
            if any(needle in lowered for needle in needles):
                self.diagnostic_tags.add(tag)
        while self.prompt in self.diagnostic:
            index = self.diagnostic.index(self.prompt)
            del self.diagnostic[: index + len(self.prompt)]
            self._password()
        # Keep only a split-marker suffix. Never persist diagnostics or a
        # password, including text from failed remote authentication.
        if len(self.diagnostic) >= len(self.prompt):
            del self.diagnostic[: -(len(self.prompt) - 1)]

    def poll(self, *, timeout=30):
        """Timeout retains this gate and the original child; never resend."""
        self.current()
        require(type(timeout) in (int, float) and 0 < timeout <= 60)
        if self.ready:
            return True
        deadline = time.monotonic() + timeout
        try:
            while True:
                self.checkpoint = "WaitingForAuthentication"
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise SudoAuthenticationPending("OriginalSudoAuthenticationPending")
                streams = [self.stdout] + ([] if self.stderr_eof else [self.stderr])
                readable, _, _ = select.select(streams, [], [], remaining)
                if not readable:
                    raise SudoAuthenticationPending("OriginalSudoAuthenticationPending")
                self.current()
                # A second challenge or an unexpected stdout byte fails
                # before any private bootstrap can be passed to the child.
                if self.stderr in readable:
                    self.checkpoint = "ReadingAuthenticationStderr"
                    raw = os.read(self.stderr.fileno(), 4096)
                    if raw:
                        self._diagnostics(raw)
                    else:
                        self.stderr_eof = True
                if self.stdout in readable:
                    self.checkpoint = "ReadingRootReady"
                    # Never read beyond READY, but consume a complete available
                    # frame together: current checks may involve live API GETs.
                    raw = os.read(self.stdout.fileno(), len(self.ready_line) - len(self.output))
                    require(bool(raw))
                    self.output.extend(raw)
                    require(self.ready_line.startswith(self.output))
                    if self.output == self.ready_line:
                        self.current()
                        self.ready = True
                        self.checkpoint = "Authenticated"
                        self.diagnostic.clear()
                        # No buffered reader or extra stdout read: the next
                        # byte belongs to the original installer, not us.
                        self.drainer = threading.Thread(target=self._drain, daemon=True)
                        self.drainer.start()
                        return True
        except SudoAuthenticationPending:
            raise
        except BaseException:
            self.rejected = True
            self.diagnostic.clear()
            raise ValueError("OriginalSudoAuthenticationRejected") from None

    def _drain(self):
        # Pure FD reads avoid interpreter buffered-reader shutdown deadlocks.
        # Contents are discarded, not journaled. Remote original child stderr
        # still belongs to the existing retained stream's private custody.
        try:
            while os.read(self.stderr.fileno(), 4096):
                pass
        except (OSError, ValueError):
            pass
