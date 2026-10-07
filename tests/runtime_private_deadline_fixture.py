"""Explicit TEST PID1 effect/signal ports, never product current/authority."""

from gpu_platform_agent import systemd_deadline_private as writer
from gpu_platform_agent import systemd_host_jobs as jobs
from gpu_platform_agent import systemd_private_manager as manager_mod
from gpu_platform_evidence import canonical
from test_workload_compiler import NOW


class TestDeadlineBus:
    __test__ = False

    def __init__(self, s):
        self.s, self.job_watch, self.calls, self.watches = s, None, [], []
        self.hook, self.result, self.loss = lambda *_: None, "done", False

    def call(self, path, interface, method, arguments, signature, *, variant):
        assert path == writer.BASE and interface == writer.IFACE + "Manager" and not variant
        self.calls.append((method, arguments))
        self.hook(method)
        s, plan = self.s, self.s["plan"]
        if method == "Subscribe":
            return canonical(dict(type="", data=[]))
        name = arguments[0]
        if method == "StartTransientUnit":
            assert name in {plan.service, plan.timer}
            role = name == plan.timer
            if role:
                assert all(
                    prop
                    in {
                        "AccuracyUSec",
                        "RandomizedDelayUSec",
                        "Persistent",
                        "RemainAfterElapse",
                        "WakeSystem",
                        "TimersCalendar",
                    }
                    for prop, _, _ in arguments[1]
                )
            command = plan.commands(NOW)[role]
        else:
            role = {plan.service: "anchor", plan.timer: "timer", plan.stop_service: "helper"}[name]
            command = writer.stop_command(plan, role, reset=method == "ResetFailedUnit")
        s["run"](command)  # TEST OS effect only; preserves existing fixture hooks.
        if self.loss:
            raise OSError("TEST accepted effect reply loss")
        if method == "ResetFailedUnit":
            return canonical(dict(type="", data=[]))
        assert signature == "o"
        return canonical(dict(type="o", data=["/org/freedesktop/systemd1/job/123"]))


class TestJobWatch:
    __test__ = False

    def __init__(self, bus, unit):
        self.bus, self.unit, self.closed = bus, unit, False
        bus.watches.append(self)
        bus.call(writer.BASE, writer.IFACE + "Manager", "Subscribe", [], "", variant=False)

    def result(self, job, *, timeout, current):
        assert timeout == 5 and not self.closed
        self.bus.hook("JobRemoved")
        current()
        if self.bus.result == "missing":
            raise TimeoutError("TEST JobRemoved not received")
        return dict(id=123, job=job, unit=self.unit, result=self.bus.result)

    def close(self):
        self.closed = True


def configure(s, manager, monkeypatch):
    monkeypatch.setattr(manager_mod, "_Bus", TestDeadlineBus)
    monkeypatch.setattr(writer, "_Bus", TestDeadlineBus)
    monkeypatch.setattr(jobs, "HostJobWatch", TestJobWatch)
    manager.bus = manager.original_bus = TestDeadlineBus(s)
