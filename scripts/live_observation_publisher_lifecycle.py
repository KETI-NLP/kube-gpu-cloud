"""Live publisher objects using the original relay CAS/history/UID cleanup.

No new ownership or accounting authority. Legacy closed relay validation and
terminal reports stay unchanged. A Running Pod is NOT a published-prefix ACK.
The trusted caller verifies the original initialized outbox before creation.
"""

import base64
import copy
import re
from pathlib import Path
from uuid import UUID, uuid4

from gpu_platform_evidence import canonical, digest

from scripts import run_observation_node_relay as relay
from scripts.exact_artifact_files import read_private
from scripts.release_pilot_kubernetes_bundle import _write_new
from scripts.render_live_observation_publisher import render

CONTRACT = "gpu-platform-live-observation-publisher-lifecycle-plan/v1"
PLAN = "publisher.private.json"
KEYS = {
    "contract",
    "target",
    "renderer_target",
    "registered",
    "attempt_id",
    "image_ref",
    "image_id",
    "duration_seconds",
    "objects",
    "ownership_token",
    "plan_sha256",
}


def check(value):
    if not value:
        raise ValueError("LivePublisherLifecycleRejected")


def validate(value, expected_sha256):
    check(type(value) is dict and set(value) == KEYS and value["contract"] == CONTRACT)
    check(
        value["plan_sha256"]
        == expected_sha256
        == digest({k: v for k, v in value.items() if k != "plan_sha256"})
    )
    check(
        type(value["image_id"]) is str and re.fullmatch(r"sha256:[a-f0-9]{64}", value["image_id"])
    )
    check(type(value["objects"]) is list and len(value["objects"]) == 4)
    target = value["target"]
    raw = value["renderer_target"]
    check(type(target) is dict and type(raw) is dict)
    subject = target.get("expected_subject")
    check(
        type(subject) is str and 0 < len(subject) <= 256 and all(32 < ord(c) < 127 for c in subject)
    )
    check(
        target
        == {
            "cluster_uid": raw["cluster_uid"],
            "node_uid": raw["node_uid"],
            "boot_id": raw["boot_id"],
            "node": raw["node"],
            "namespace": raw["api_namespace"],
            "namespace_uid": raw["api_namespace_uid"],
            "relay_namespace": raw["relay_namespace"],
            "relay_namespace_uid": raw["relay_namespace_uid"],
            "api_selector": raw["api_selector"],
            "expected_subject": subject,
        }
    )
    data = value["objects"][0]["data"]
    check(set(data) == {"registration.json", "source.token", "api-ca.pem"})
    check(
        base64.b64decode(data["registration.json"], validate=True) == canonical(value["registered"])
    )
    ca = base64.b64decode(data["api-ca.pem"], validate=True)
    token = base64.b64decode(data["source.token"], validate=True).decode("ascii")
    import hashlib

    rendered = render(
        raw,
        value["registered"],
        token,
        ca,
        hashlib.sha256(ca).hexdigest(),
        value["attempt_id"],
        value["image_ref"],
        duration_seconds=value["duration_seconds"],
    )
    check(str(UUID(value["ownership_token"])) == value["ownership_token"])
    for item in rendered["objects"]:
        item["metadata"]["annotations"] = {
            "gpu-platform.dev/live-publisher-owner": value["ownership_token"]
        }
    check(rendered["objects"] == value["objects"])
    return value


def prepare(
    directory,
    target,
    registered,
    token,
    ca,
    ca_sha256,
    attempt_id,
    image_ref,
    image_id,
    expected_subject,
    *,
    duration_seconds=120,
):
    rendered = render(
        target,
        registered,
        token,
        ca,
        ca_sha256,
        attempt_id,
        image_ref,
        duration_seconds=duration_seconds,
    )
    raw = copy.deepcopy(target)
    owner = str(uuid4())
    for item in rendered["objects"]:
        item["metadata"]["annotations"] = {"gpu-platform.dev/live-publisher-owner": owner}
    value = dict(
        contract=CONTRACT,
        target={
            "cluster_uid": raw["cluster_uid"],
            "node_uid": raw["node_uid"],
            "boot_id": raw["boot_id"],
            "node": raw["node"],
            "namespace": raw["api_namespace"],
            "namespace_uid": raw["api_namespace_uid"],
            "relay_namespace": raw["relay_namespace"],
            "relay_namespace_uid": raw["relay_namespace_uid"],
            "api_selector": raw["api_selector"],
            "expected_subject": expected_subject,
        },
        renderer_target=raw,
        registered=copy.deepcopy(registered),
        attempt_id=attempt_id,
        image_ref=image_ref,
        image_id=image_id,
        duration_seconds=duration_seconds,
        objects=rendered["objects"],
        ownership_token=owner,
    )
    value["plan_sha256"] = digest(value)
    validate(value, value["plan_sha256"])
    root = Path(directory)
    from scripts.run_release_pilot_scope_operator import _new_directory

    root = _new_directory(root)
    _write_new(root / PLAN, canonical(value), 0o600)
    return value


class PublisherJournal(relay.RelayJournal):
    @staticmethod
    def read_plan(directory, expected_plan_sha256):
        value = relay._unique_json(
            read_private(Path(directory) / PLAN, maximum=1048576), "LivePublisherPlanInvalid"
        )
        return validate(value, expected_plan_sha256)

    def snapshot(self):
        value = super().snapshot()
        value.pop("relay_restart_accepted")
        states, _, _ = self.state()
        value["publisher_objects_current"] = all(
            s["current"] and not s["delete_intent"] for s in states
        )
        value["published_prefix_verified"] = False
        value["allocation_or_fence_authority"] = False
        return value


def dry_run(api, journal, expected_head):
    return relay.dry_run(api, journal, expected_head)


def create_next(api, journal, expected_head, *, initialized_outbox_current):
    relay.current_plan(journal)
    _, _, head = journal.state()
    check(head == expected_head and callable(initialized_outbox_current))
    check(initialized_outbox_current(copy.deepcopy(journal.plan["registered"])) is True)
    return relay.create_next(api, journal, expected_head)


def recover_creation(api, journal, expected_head):
    """Observe SAME issued object after response loss; never repeat POST."""
    relay.current_plan(journal)
    states, _, head = journal.state()
    check(head == expected_head and not any(s["delete_intent"] for s in states))
    index = next((i for i, s in enumerate(states) if s["intent"] and not s["current"]), None)
    check(index is not None)
    item, state = journal.items[index], states[index]
    api.current(journal.plan["target"], item, "get", creation=True)
    row = api.optional(item)
    check(row is not None and not row["metadata"].get("deletionTimestamp"))
    safe = relay.safe_object(item, row)
    if state["response"] is None:
        head = journal.record(journal.event("CreateResponse", index, response=safe), head)
    else:
        check(safe["uid"] == state["response"]["uid"])
    api.current(journal.plan["target"], item, "get", creation=True)
    after = api.optional(item)
    check(
        after is not None
        and relay.safe_object(item, after)["uid"] == safe["uid"]
        and not after["metadata"].get("deletionTimestamp")
    )
    journal.record(journal.event("CreateCurrent", index, uid=safe["uid"]), head)
    return journal.snapshot()


def running(api, journal, expected_head):
    """Read-only transport liveness, NOT ACK/current source or GPU authority."""
    relay.current_plan(journal)
    states, _, head = journal.state()
    check(head == expected_head and all(s["current"] and not s["delete_intent"] for s in states))
    if isinstance(api, relay.RelayKubernetes):
        with api.metadata_reads(journal.plan["target"], journal.items):
            return _running_current(api, journal, head, states)
    return _running_current(api, journal, head, states)


def _running_current(api, journal, head, states):
    """Same fresh authority/object/status checks; only transport may differ."""
    for item, state in zip(journal.items, states, strict=True):
        api.current(journal.plan["target"], item, "get", creation=True)
        row = api.optional(item)
        check(
            row is not None
            and relay.safe_object(item, row)["uid"] == state["response"]["uid"]
            and not row["metadata"].get("deletionTimestamp")
        )
    status = row.get("status", {})
    containers = status.get("containerStatuses", [])
    init = status.get("initContainerStatuses", [])
    image = journal.plan["image_id"]
    live = (
        status.get("phase") == "Running"
        and len(containers) == len(init) == 1
        and all(
            c.get("imageID") == image
            and type(c.get("restartCount")) is int
            and c["restartCount"] == 0
            for c in containers + init
        )
    )
    live = (
        live
        and containers[0].get("name") == "publisher"
        and containers[0].get("ready") is True
        and bool(containers[0].get("state", {}).get("running"))
        and init[0].get("name") == "private-input"
        and type(init[0].get("state", {}).get("terminated", {}).get("exitCode")) is int
        and init[0]["state"]["terminated"]["exitCode"] == 0
    )
    api.current(journal.plan["target"], journal.items[-1], "get", creation=True)
    after = api.optional(journal.items[-1])
    check(
        after is not None
        and relay.safe_object(journal.items[-1], after)["uid"] == states[-1]["response"]["uid"]
        and not after["metadata"].get("deletionTimestamp")
        and after.get("status", {}) == status
    )
    check(journal.state()[2] == head)
    return live


class PublisherAbsentBeforeDelete(ValueError):
    """Original object vanished at the transport's pre-effect read; no DELETE sent."""

    def __init__(self, item, object_uid):
        super().__init__("LivePublisherAbsentBeforeDelete")
        self.path, self.uid = relay.path(item), object_uid


def delete_next(api, journal, expected_head):
    try:
        return relay.delete_next(api, journal, expected_head)
    except PublisherAbsentBeforeDelete as vanished:
        # A second fresh read may race controller deletion after DeleteIntent.
        # Record observed absence only, never invent a DELETE reply or retry it.
        relay.current_plan(journal)
        states, _, head = journal.state()
        matches = [
            i
            for i, s in enumerate(states)
            if s["response"] is not None
            and not s["absent"]
            and relay.path(journal.items[i]) == vanished.path
            and s["response"]["uid"] == vanished.uid
        ]
        check(len(matches) == 1)
        index = matches[0]
        check(states[index]["delete_intent"])
        item = journal.items[index]
        api.current(journal.plan["target"], item, "get")
        check(api.optional(item) is None)
        journal.record(journal.event("Absent", index, uid=vanished.uid), head)
        return journal.snapshot()


class PublisherKubernetes(relay.RelayKubernetes):
    def delete(self, item, object_uid):
        row = self.optional(item)
        if row is None:
            raise PublisherAbsentBeforeDelete(item, object_uid)
        pin = relay.safe_object(item, row)
        check(pin["uid"] == object_uid)
        options = {
            "apiVersion": "v1",
            "kind": "DeleteOptions",
            "preconditions": {"uid": object_uid, "resourceVersion": pin["resource_version"]},
        }
        return relay._unique_json(
            self._run(
                ["delete", "--raw", relay.path(item), "-f", "-", "--wait=false"],
                body=canonical(options),
            ),
            "LivePublisherDeleteInvalid",
        )
