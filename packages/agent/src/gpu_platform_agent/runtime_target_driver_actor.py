"""One retained trace-FD thread; no authority/creator locks in its mailbox.

Only fixed kernel observations run here. The caller retains the ORIGINAL
creator/authority locks and checks current before/after each observation.
No callbacks, grants or journal writes enter this mailbox. Pin custody accepts
only the typed original-object port. Its per-I/O authorization rendezvous runs
on the waiting caller under the original locks, never in this FD thread. A dead actor
is never restarted; cleanup cannot fabricate a planned observation end.
"""

import os
import queue
import threading
from pathlib import Path
from typing import TYPE_CHECKING

from gpu_platform_agent.gsp_actor_port import FAILED, OPERATIONS, _ActorOrigin, _OriginPort
from gpu_platform_agent.rm_history_actor_port import HISTORY_OPERATIONS, _ActorHistory, _HistoryPort
from gpu_platform_agent.runtime_rm_cleanup_probe import _context, check
from gpu_platform_agent.runtime_rm_root_lifecycle_probe import _compiled_profile, _loaded_profile
from gpu_platform_agent.runtime_target_driver_trace import TargetTrace
from gpu_platform_agent.runtime_uvm_release_trace import TargetUVMReleaseTrace

if TYPE_CHECKING:
    from gpu_platform_agent.runtime_rm_imported_resource_graph import RMImportedResourceGraphTrace
    from gpu_platform_agent.runtime_rm_resource_graph import RMResourceGraphTrace, _Export
    from gpu_platform_agent.runtime_rm_retirement_trace import RMRetirementTrace

    _ActorTrace = (
        TargetTrace
        | TargetUVMReleaseTrace
        | RMRetirementTrace
        | RMResourceGraphTrace
        | RMImportedResourceGraphTrace
        | _Export
    )
    _GraphFactory = type[RMImportedResourceGraphTrace] | type[RMResourceGraphTrace]

RELEASE_PROFILE = "runtime-original-target-driver-lifecycle/v2"
GENERATION_PROFILE = "runtime-original-target-driver-lifecycle/v3"
RESOURCE_PROFILE = "runtime-original-target-driver-lifecycle/v4"
IMPORTED_PROFILE = "runtime-original-target-driver-lifecycle/v5"
EXPORTED_PROFILE = "runtime-original-target-driver-lifecycle/v6"


class _Port:
    def __init__(self, actor, index, baseline):
        self.actor, self.index, self.baseline_coverage = actor, index, baseline

    def state(self):
        return self.actor.call("state", self.index)

    def coverage(self):
        return self.actor.call("coverage", self.index)

    def close(self):
        self.actor.close_trace(self.index)


class OriginalTargetTraceActor:
    def __init__(
        self, boot_id, group_id, level, *, profile="runtime-original-target-driver-lifecycle/v1"
    ):
        check(
            type(profile) is str
            and profile
            in {
                "runtime-original-target-driver-lifecycle/v1",
                RELEASE_PROFILE,
                GENERATION_PROFILE,
                RESOURCE_PROFILE,
                IMPORTED_PROFILE,
                EXPORTED_PROFILE,
            }
        )
        self.profile = profile
        self.pid, self.boot_id, self.group_id, self.level = os.getpid(), boot_id, group_id, level
        self.pin = self.pid, boot_id, group_id, level, profile
        # Closed operation-dependent tuples, validated by the dispatcher below.
        self.mailbox: queue.Queue[tuple]
        self.lock, self.mailbox = threading.Lock(), queue.Queue(maxsize=1)
        self.transport_pin = self.lock, self.mailbox
        self.ready, self.finished = threading.Event(), threading.Event()
        self.thread = threading.Thread(target=self._run, name="original-target-trace", daemon=True)
        self.thread_pin = self.thread
        self.attempted = self.failed = self.cleanup_failed = False
        self.traces, self.ports, self.closed = [], [], set()
        self.origin = self.origin_pin = _ActorOrigin(self)
        self.history = self.history_pin = _ActorHistory(self)

    def indices(self):
        if self.profile == EXPORTED_PROFILE:
            return (0, 1, 2, 3, 4)
        if self.profile in {RESOURCE_PROFILE, IMPORTED_PROFILE}:
            return (0, 1, 2, 3)
        return (0, 1, 2) if self.profile == GENERATION_PROFILE else (0, 1)

    def _local(self):
        check(
            os.getpid() == self.pid
            and self.pin == (self.pid, self.boot_id, self.group_id, self.level, self.profile)
        )
        check(self.thread is self.thread_pin)
        check(self.transport_pin[0] is self.lock and self.transport_pin[1] is self.mailbox)
        check(self.origin is self.origin_pin)
        check(self.history is self.history_pin)

    def start(self):
        self._local()
        with self.lock:
            check(not self.attempted)
            self.attempted = True  # Before thread creation; never reset after failure/loss.
            self.thread.start()
            self.ready.wait()  # Readiness only. No timeout -> fake death or replacement.
            check(
                not self.failed
                and self.thread.is_alive()
                and len(self.ports) == len(self.indices())
            )
            return tuple(self.ports)

    def _run(self):
        request = None
        try:
            original, _, tid = _context(self.boot_id, lambda: None, driver=True, thread_bound=True)
            self.tid = tid

            def current():
                self._local()
                original()  # Exact original PID/TID, root, host namespace, boot, driver.
                _loaded_profile(original)
                check(Path("/sys/module/nvidia_uvm/version").read_text().strip() == "580.178.04")

            self.compiled = _compiled_profile(current)
            trace: _ActorTrace
            for index, rm in enumerate((True, False)):
                trace = (
                    TargetUVMReleaseTrace(current, self.group_id, self.level, thread_bound=True)
                    if not rm
                    and self.profile
                    in {
                        RELEASE_PROFILE,
                        GENERATION_PROFILE,
                        RESOURCE_PROFILE,
                        IMPORTED_PROFILE,
                        EXPORTED_PROFILE,
                    }
                    else TargetTrace(current, self.group_id, self.level, rm=rm, thread_bound=True)
                )
                self.traces.append(trace)  # Retain before partial map/hook setup.
                trace.__enter__()
                self.ports.append(_Port(self, index, trace.baseline_coverage))
            if self.profile in {
                GENERATION_PROFILE,
                RESOURCE_PROFILE,
                IMPORTED_PROFILE,
                EXPORTED_PROFILE,
            }:
                from gpu_platform_agent.runtime_rm_retirement_trace import RMRetirementTrace

                trace = RMRetirementTrace(current, self.group_id, self.level, thread_bound=True)
                self.traces.append(trace)
                trace.__enter__()
                trace.baseline_coverage = trace.coverage()
                self.ports.append(_Port(self, 2, trace.baseline_coverage))
            if self.profile in {RESOURCE_PROFILE, IMPORTED_PROFILE, EXPORTED_PROFILE}:
                graph_factory: _GraphFactory
                if self.profile in {IMPORTED_PROFILE, EXPORTED_PROFILE}:
                    from gpu_platform_agent.runtime_rm_imported_resource_graph import (
                        RMImportedResourceGraphTrace,
                    )

                    graph_factory = RMImportedResourceGraphTrace
                else:
                    from gpu_platform_agent.runtime_rm_resource_graph import RMResourceGraphTrace

                    graph_factory = RMResourceGraphTrace
                trace = graph_factory(current, self.group_id, self.level, thread_bound=True)
                self.traces.append(trace)
                trace.__enter__()
                trace.baseline_coverage = trace.coverage()
                self.ports.append(_Port(self, 3, trace.baseline_coverage))
            if self.profile == EXPORTED_PROFILE:
                from gpu_platform_agent.runtime_rm_export_private import trace as exported

                trace = exported(current, self.group_id, self.level, thread_bound=True)
                self.traces.append(trace)  # Own it before any partial attachment.
                trace.__enter__()
                trace.baseline_coverage = trace.coverage()
                self.ports.append(_Port(self, 4, trace.baseline_coverage))
            self.ready.set()
            while len(self.closed) < len(self.indices()):
                request = self.mailbox.get()
                operation, index, done, response, gates, cancelled = request
                self._local()
                if operation in {"gsp-origin", "rm-history"}:
                    selected, payload = index

                    def authorize_origin(gates=gates, cancelled=cancelled):
                        check(not cancelled.is_set())
                        current()
                        answer: list[bool]
                        event, answer = threading.Event(), []
                        gates.put((event, answer))
                        while not event.wait(0.01):
                            check(not cancelled.is_set())
                        check(not cancelled.is_set() and answer == [True])
                        current()

                    collector = self.origin if operation == "gsp-origin" else self.history
                    response.append(collector.dispatch(selected, payload, authorize_origin))
                    done.set()
                    request = None
                    continue
                if operation in {"describe-pins", "pin-objects"}:
                    from gpu_platform_agent.runtime_target_trace_pins import OriginalTargetTracePins

                    port, declaration = index
                    check(type(port) is OriginalTargetTracePins and not self.closed)

                    def authorize(gates=gates, cancelled=cancelled):
                        check(not cancelled.is_set())
                        current()
                        answer: list[bool]
                        event, answer = threading.Event(), []
                        gates.put((event, answer))
                        while not event.wait(0.01):
                            # An explicit caller-finally signal, NEVER a timeout
                            # interpreted as permission loss or worker death.
                            check(not cancelled.is_set())
                        check(not cancelled.is_set() and len(answer) == 1 and answer[0] is True)
                        current()

                    authorize()
                    result = (
                        port.describe(tuple(self.traces))
                        if operation == "describe-pins"
                        else port.pin_objects(
                            tuple(self.traces), declaration, before_effect=authorize
                        )
                    )
                    authorize()
                    response.append(result)
                    done.set()
                    request = None
                    continue
                check(index in self.indices() and type(index) is int)
                if operation == "close":
                    self.traces[index].close()  # Never requires new permission/current.
                    self.closed.add(index)
                    response.append(None)
                else:
                    check(operation in {"state", "coverage"} and index not in self.closed)
                    # _Export.state remains the native raw startup counters.
                    # Only this explicit owned port returns its validated report.
                    method = (
                        "sample"
                        if operation == "state" and self.profile == EXPORTED_PROFILE and index == 4
                        else operation
                    )
                    response.append(getattr(self.traces[index], method)())
                done.set()
                request = None
        except BaseException:
            self.failed = True  # Never retain private exception/traceback or retry effects.
            if request is not None and request[0] == "close":
                self.cleanup_failed = True  # An idempotent second close cannot erase uncertainty.
        finally:
            if self.origin_pin.attempted and self.origin_pin.close() is not True:
                self.cleanup_failed = True
            if self.history_pin.attempted and self.history_pin.close() is not True:
                self.cleanup_failed = True
            for index, trace in reversed(list(enumerate(self.traces))):
                try:
                    trace.close()
                    self.closed.add(index)
                except BaseException:
                    self.cleanup_failed = True
            self.finished.set()
            self.ready.set()
            if request is not None:
                request[2].set()

    def call(self, operation, index):
        self._local()
        check(type(operation) is str and operation in {"state", "coverage", "close"})
        check(type(index) is int and index in self.indices())
        return self._exchange(operation, index)

    def pins(self, port, declaration=None, *, before_io):
        """Fixed kernel work only; permission callback stays on ORIGINAL caller."""
        from gpu_platform_agent.runtime_target_trace_pins import OriginalTargetTracePins

        check(type(port) is OriginalTargetTracePins and callable(before_io))
        check(declaration is None or type(declaration) is dict)
        return self._exchange(
            "describe-pins" if declaration is None else "pin-objects",
            (port, declaration),
            before_io,
        )

    def origin_call(self, port, operation, payload=None, *, before_io=None):
        self._local()
        check(type(port) is _OriginPort and port is self.origin.port)
        check(type(operation) is str and operation in OPERATIONS)
        check(operation in {"links", "close"} or callable(before_io))
        check(operation not in {"links", "close"} or payload is None)
        result = self._exchange("gsp-origin", (operation, (port, payload)), before_io)
        check(result is not FAILED)
        return result

    def history_call(self, port, operation, payload=None, *, before_io=None):
        self._local()
        check(type(port) is _HistoryPort and port is self.history.port)
        check(type(operation) is str and operation in HISTORY_OPERATIONS)
        check(operation in {"links", "close"} or callable(before_io))
        check(operation not in {"links", "close"} or payload is None)
        result = self._exchange("rm-history", (operation, (port, payload)), before_io)
        check(result is not FAILED)
        return result

    def _exchange(self, operation, index, before_io=None):
        self._local()
        with self.lock:
            self._local()
            # The SAME actor can finish while this caller waits for the lock.
            # Only its terminal cleanup/links may be replayed: never restart,
            # submit another mailbox request, sample or invent a successful FD close.
            if self.finished.is_set() or self.closed == set(self.indices()):
                self.thread.join()
                self._local()
                check(self.finished.is_set())
                if operation in {"gsp-origin", "rm-history"}:
                    selected, (port, payload) = index
                    collector = self.origin if operation == "gsp-origin" else self.history
                    check(
                        port is collector.port
                        and selected in {"links", "close"}
                        and payload is None
                        and collector.close_result is not None
                    )
                    result = collector.close_result if selected == "close" else collector.final
                    check(result is not None)
                    return result
                check(operation == "close" and not self.cleanup_failed)
                return None
            check(self.attempted and not self.failed and not self.finished.is_set())
            check(self.thread.is_alive())
            response: list[object]
            gates: queue.Queue[tuple[threading.Event, list[bool]]]
            done, response = threading.Event(), []
            gates, failure, cancelled = queue.Queue(maxsize=1), None, threading.Event()
            submitted = False
            try:
                self.mailbox.put((operation, index, done, response, gates, cancelled))
                submitted = True
                # Poll the SAME original thread; never resend or replace on delay.
                while not done.is_set():
                    try:
                        event, answer = gates.get(timeout=0.01)
                    except queue.Empty:
                        event = None
                    except BaseException as exc:
                        failure = exc
                        continue
                    if event is not None:
                        try:
                            check(before_io is not None and failure is None)
                            before_io()  # Never calls actor.call while its mutex is held.
                            answer.append(True)
                        except BaseException as exc:
                            failure = exc
                            answer.append(False)
                        finally:
                            event.set()
                    check(self.thread.is_alive() or done.is_set())
                if failure is not None:
                    raise failure
                check(not self.failed and len(response) == 1)
                return response[0]
            finally:
                cancelled.set()  # Also covers interruption OUTSIDE permission/wait callbacks.
                if submitted:
                    while not done.wait(0.01):
                        check(self.thread.is_alive() or done.is_set())

    def close_trace(self, index):
        self._local()
        if self.finished.is_set():
            self.thread.join()
            check(not self.cleanup_failed)
            return
        if index not in self.closed:
            self.call("close", index)
        if self.closed == set(self.indices()):
            self.thread.join()
            check(self.finished.is_set() and not self.cleanup_failed)

    def close(self):
        self._local()
        if not self.attempted:
            return
        failed = False
        for index in reversed(self.indices()):
            try:
                self.close_trace(index)
            except Exception:
                failed = True
        check(not failed)
