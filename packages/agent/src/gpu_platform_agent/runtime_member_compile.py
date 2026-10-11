"""Offline independent inputs -> existing member declaration, never a grant.

No discovery, current-member/received packet policy adoption, source/journal,
host startup, native effect or accountant. Existing admission rechecks remain.
"""

import argparse
import base64
import hashlib
import json
import os
from contextlib import ExitStack

from gpu_platform_evidence import canonical
from gpu_platform_evidence.node_observation import shape
from gpu_platform_evidence.runtime_cri_policy import create_policy, sandbox_policy

from gpu_platform_agent.runtime_application_namespaces import check_application_namespace_abi
from gpu_platform_agent.runtime_cri import CRINativeOptions
from gpu_platform_agent.runtime_cri_options import native_options
from gpu_platform_agent.runtime_daemon_process import runtime_handler_options
from gpu_platform_agent.runtime_gpu_host_execution import _bytes, check
from gpu_platform_agent.runtime_member_resolution import PROFILE, declaration


def compile_member(value, *, sandbox_config, create_config, runtime_config, prefix, handler):
    """Pure detached compile; fill only four explicitly empty policy slots.

    The operator supplies every selector/source/layout/caller/recipe/flag. No
    defaults, UID/group/deadline/CID/authority or inferred permissions are made.
    """
    raw = canonical(value)
    check(len(raw) <= 1048576)
    value = json.loads(raw)
    check(type(value) is dict and value.get("profile") == PROFILE)
    slots = (
        (value["sandbox"], "options_base64"),
        (value["gpu"], "options_base64"),
        (value["rpc"], "sandbox_opaque_base64"),
        (value["rpc"], "create_opaque_base64"),
    )
    check(all(type(section[key]) is str and section[key] == "" for section, key in slots))
    # Original installer handler/backend/options gate and existing CRI flags.
    # shim_root is ONLY routing; do not equate it with the native owner root.
    options = runtime_handler_options(runtime_config, prefix, handler)
    cri = CRINativeOptions.from_record(value["native"]["cri"])
    check(native_options(prefix + "/python/bin/gpu-platform-runtime-cri", cri) == options)
    wires = (options, options, sandbox_policy(sandbox_config), create_policy(create_config))
    check_application_namespace_abi(wires[2], wires[3])
    for (section, key), wire in zip(slots, wires, strict=True):
        section[key] = base64.b64encode(wire).decode()
    # Existing prelookup independent checks, both recipes, exact opaque/CDI,
    # source/layout/caller/native/driver/release and graph association shapes.
    return declaration(value)


def publish(template, output):
    """Original private FD custody and existing atomic export; never overwrite.

    This writes an unbound operator artifact only, not a journal or authority.
    Retain a published artifact if a later current/fsync check fails. Admission
    must independently check its current inputs; retry cannot adopt this file.
    """
    from gpu_platform_agent.node_journal import write_new
    from gpu_platform_agent.runtime_host_owned_command import _Custody
    from gpu_platform_agent.scoped_runc import DirectoryPin, opened, path_parts
    from gpu_platform_agent.strict_json import decode_json

    path_parts(output)
    parent, leaf = output.rsplit("/", 1)
    with ExitStack() as stack:
        custody = _Custody(stack)
        document = decode_json(
            custody.retain(template, 16 * 1048576), "independent member template"
        )
        shape(
            document, "execution sandbox_config create_config runtime_config_base64 prefix handler"
        )
        result = compile_member(
            document["execution"],
            sandbox_config=document["sandbox_config"],
            create_config=document["create_config"],
            runtime_config=_bytes(document["runtime_config_base64"], 1048576),
            prefix=document["prefix"],
            handler=document["handler"],
        )
        raw = canonical(result)
        fd = stack.enter_context(opened(parent, directory=True))
        info = os.fstat(fd)
        check(info.st_uid == os.getuid() and not info.st_mode & 0o077)
        pin = DirectoryPin.capture(parent)
        pin.matches(fd)

        def current():
            custody.current()
            pin.matches(fd)
            with opened(parent, directory=True) as fresh:
                pin.matches(fresh)

        current()
        # Existing write_new publishes by hard-link only after full file fsync.
        # Stable original parent FD prevents pathname replacement redirection.
        write_new("/proc/self/fd/" + str(fd) + "/" + leaf, raw)
        current()
        return dict(sha256=hashlib.sha256(raw).hexdigest(), bytes=len(raw), published=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--template", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args(argv)
    try:
        result = publish(args.template, args.output)
    except Exception:
        # Do not echo private declarations/config/env/paths or partial bytes.
        print(json.dumps(dict(error="RuntimeIndependentMemberCompilationFailed")))
        return 2
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
