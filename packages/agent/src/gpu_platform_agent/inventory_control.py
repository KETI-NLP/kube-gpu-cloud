"""Opt-in scope control. Fail closed for new creation, never obstruct Stop/refresh."""

import json

from gpu_platform_agent.journal import ProtocolError, canonical, digest


class InventoryControl:
    def __init__(self, journal):
        self.j = journal
        self.c = journal.c
        self.cycle_permit = False

    def read(self, key, default=None):
        row = self.c.execute(
            "SELECT value FROM meta WHERE key=?", ("inventory_control:" + key,)
        ).fetchone()
        return json.loads(row[0]) if row else default

    def put(self, key, value):
        self.c.execute(
            "INSERT INTO meta VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            ("inventory_control:" + key, canonical(value)),
        )

    @property
    def enabled(self):
        return self.read("managed", False)

    def enable(self):
        def commit():
            self.put("managed", True)
            self.put("seq", self.read("seq", 0))
            scope = {**self.j.scope_status(), "quarantined": True, "scan_complete": False}
            self.c.execute(
                "INSERT INTO meta VALUES ('scope_inventory',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (canonical(scope),),
            )

        if not self.enabled:
            self.j._transaction(commit)
        self.j.inventory_enabled = True
        self.cycle_permit = False
        return {
            "mode": "central",
            "agent_id": self.j.identity["agent_id"],
            "namespace_uid": self.j.jobs.config["namespace_uid"],
        }

    def evidence(self):
        scope = self.j.scope_status()
        issues = scope.get("issues", [])
        evidence = {
            "namespace_uid": self.j.jobs.config["namespace_uid"],
            "scan_complete": bool(scope.get("scan_complete") and len(issues) <= 200),
            "quarantined": bool(scope.get("quarantined", True)),
            "counts": scope.get("counts", {"jobs": 0, "pods": 0, "services": 0}),
            "issues": issues[:200],
            "objects_digest": scope.get("objects_digest", digest({})),
        }

        while len(canonical(evidence).encode()) > 60000 and evidence["issues"]:
            evidence["issues"].pop()
            evidence["scan_complete"] = False
        return evidence

    def status(self):
        return {
            "mode": "central" if self.enabled else "legacy-local",
            "scan_seq": self.read("seq", 0),
            "pending_scan": self.read("pending") is not None,
            "pending_decision": self.read("decision") is not None,
            "last_error": self.read("error"),
            "accepted_request": self.read("accepted"),
        }

    def flush(self, transport):
        body = self.read("pending")
        if body is None:
            return
        reply = transport.request("/inventory/scans", body)
        expected = digest({k: v for k, v in body.items() if k not in {"seq", "source_id"}})
        if reply.get("ack_seq") != body["seq"] or reply.get("scan_digest") != expected:
            raise ProtocolError("inventory ACK mismatch")

        def commit():
            self.put("seq", body["seq"])
            self.put("pending", None)

        self.j._transaction(commit)

    def publish(self, transport):
        self.flush(transport)
        body = {
            **self.evidence(),
            "source_id": self.j.identity["source_id"],
            "seq": self.read("seq", 0) + 1,
        }
        self.j._transaction(lambda: self.put("pending", body))
        self.flush(transport)

    def validate_control(self, result):
        scope = result["scope"]
        if (
            str(scope["agent_id"]) != self.j.identity["agent_id"]
            or scope["namespace_uid"] != self.j.jobs.config["namespace_uid"]
            or scope["cluster_uid"] != self.j.jobs.config["cluster_uid"]
            or scope["namespace"] != self.j.jobs.config["namespace"]
            or scope["source_id"] != self.j.identity["source_id"]
        ):
            raise ProtocolError("inventory control scope mismatch")
        return scope

    def finish(self, transport, intent):
        command = intent["command"]
        result = transport.request(
            "/inventory/clear-requests/" + command["request_id"] + ":ack", intent["decision"]
        )
        scope = self.validate_control(result)
        receipt = result["receipt"]
        if any(
            receipt.get(k) != command[k] for k in ("request_id", "agent_id", "namespace_uid")
        ) or receipt.get("outcome") not in {"Accepted", "Rejected"}:
            raise ProtocolError("inventory receipt mismatch")
        if receipt["outcome"] == "Accepted" and receipt["scan_digest"] != command["scan_digest"]:
            raise ProtocolError("inventory receipt digest mismatch")
        current = self.evidence()
        clear = (
            receipt["outcome"] == "Accepted"
            and result["permit"] is True
            and scope["state"] == "Clear"
            and str(scope["request_id"]) == command["request_id"]
            and digest(current) == command["scan_digest"]
            and current["scan_complete"]
            and not current["issues"]
        )

        def commit():
            self.put("receipt:" + command["request_id"], receipt)
            self.put("decision", None)
            if clear:
                self.put("accepted", command["request_id"])
                updated = {
                    **self.j.scope_status(),
                    "quarantined": False,
                    "review": {
                        "central_request_id": command["request_id"],
                        "scan_digest": command["scan_digest"],
                    },
                }
                self.c.execute(
                    "UPDATE meta SET value=? WHERE key='scope_inventory'", (canonical(updated),)
                )

        self.j._transaction(commit)
        return result

    def sync(self, transport):
        self.cycle_permit = False
        self.publish(transport)
        intent = self.read("decision")
        if intent is not None:
            result = self.finish(transport, intent)
        else:
            result = transport.request("/inventory/control")
            self.validate_control(result)
            command = result["command"]
            if command:
                if any(command.get(k) != result["scope"][k] for k in ("agent_id", "namespace_uid")):
                    raise ProtocolError("inventory command scope mismatch")
                # A new scan can invalidate the review. Publish it before any ACK.
                self.j.inventory()
                self.publish(transport)
                evidence = self.evidence()
                valid = (
                    digest(evidence) == command["scan_digest"]
                    and evidence["scan_complete"]
                    and not evidence["issues"]
                    and self.read("receipt:" + command["request_id"]) is None
                )
                intent = {
                    "command": command,
                    "decision": {
                        "decision": "Accept" if valid else "Reject",
                        "scan_seq": self.read("seq"),
                        "scan_digest": digest(evidence),
                    },
                }
                self.j._transaction(lambda: self.put("decision", intent))
                result = self.finish(transport, intent)
        scope = self.validate_control(result)
        local = self.evidence()
        self.cycle_permit = bool(
            result["permit"]
            and scope["state"] == "Clear"
            and str(scope["request_id"]) == self.read("accepted")
            and local["scan_complete"]
            and not local["issues"]
            and not local["quarantined"]
        )
        self.j._transaction(lambda: self.put("error", None))
        return result
