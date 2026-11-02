"""Exact completed control suffixes, not arbitrary approval refresh/adoption."""

import json

from gpu_platform_evidence import canonical, digest

from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
from gpu_platform_agent.runtime_gpu_current import check

PHASES = {
    "parent_stop": ("HostParentStopIntent", "HostParentStopJob", "HostParentStopResult"),
    "root_detach": ("HostRootDetachIntent", "HostRootDetachResult"),
}


def approved(journal, snapshot, expected, *, operation):
    """Same declaration can stop parent, detach root, and replay lost output.

    ONLY these exact terminal suffixes may follow its approved snapshot. Full
    S1 replay has already checked the chain; compare every event/state again.
    No creator/inventory/member changes, Unknown or arbitrary older ancestor.
    """
    check(type(journal) is S1InstallJournal and journal.read_only)
    check(operation in PHASES)
    ops = snapshot["operations"]
    creator = ops.get("creator_stop", {}).get("response")
    check(creator is not None and creator["result"] == "done")
    old = ops.get(operation)
    check(old is None or old["response"] is not None)
    if operation == "root_detach":
        parent = ops.get("parent_stop", {}).get("response")
        check(parent is not None and parent["result"] == "done")
    else:
        check("root_detach" not in ops)
    if digest(snapshot) != expected:
        paths: list[tuple[str, ...]] = [(operation,)] if old is not None else []
        if operation == "root_detach":
            paths.append(("parent_stop",) + (("root_detach",) if old is not None else ()))
        matched = False
        for path in paths:
            count = sum(len(PHASES[name]) for name in path)
            rows = journal.c.execute(
                "SELECT body,previous_hash,event_hash FROM events ORDER BY seq DESC LIMIT ?",
                (count,),
            ).fetchall()[::-1]
            if len(rows) != count or rows[-1][2] != snapshot["event_head"]:
                continue
            before = json.loads(canonical(snapshot))
            before["event_head"] = rows[0][1]
            index = 0
            for name in path:
                state = ops[name]
                for phase in PHASES[name]:
                    row = rows[index]
                    body = json.loads(row[0])
                    check(body["phase"] == phase)
                    check(all(body[k] == state[k] for k in ("plan", "operator", "prerequisites")))
                    response = (
                        None
                        if phase.endswith("Intent")
                        else {"job": state["job"]}
                        if phase.endswith("Job")
                        else state["response"]
                    )
                    check(body["response"] == response)
                    check(index == 0 or row[1] == rows[index - 1][2])
                    index += 1
                before["operations"].pop(name)
            if digest(before) == expected:
                matched = True
                break
        check(matched)
    check(journal.host_read() == snapshot)
    return old
