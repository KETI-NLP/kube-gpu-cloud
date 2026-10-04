"""Fixed trial-only process watchdog. Does not claim GPU release or an independent fencing proof."""

import math
import os
import signal
import subprocess
import sys
import time


def run(deadline, command):
    deadline = float(deadline)
    if not math.isfinite(deadline) or deadline > time.time() + 900:
        raise ValueError("bounded absolute trial deadline required")
    if deadline <= time.time():
        return 124
    monotonic_end = time.monotonic() + min(900, deadline - time.time())
    process = None
    stopped = False

    def stop(signum, frame):
        nonlocal stopped
        stopped = True

    prior = {s: signal.signal(s, stop) for s in [signal.SIGTERM, signal.SIGINT]}
    try:
        process = subprocess.Popen(command, start_new_session=True)
        while (
            process.poll() is None
            and not stopped
            and time.time() < deadline
            and time.monotonic() < monotonic_end
        ):
            time.sleep(
                min(0.1, max(0, deadline - time.time()), max(0, monotonic_end - time.monotonic()))
            )
        if process.poll() is not None:
            return process.returncode
        return 143 if stopped else 124
    finally:
        if process is not None:
            try:
                os.killpg(process.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                pass
            # Include descendants even if their leader has already exited.
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait(timeout=3)
        for s, handler in prior.items():
            signal.signal(s, handler)


if __name__ == "__main__":
    sys.exit(run(sys.argv[1], sys.argv[2:]))
