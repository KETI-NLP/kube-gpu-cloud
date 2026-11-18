"""Offline independent inputs -> existing member declaration, never a grant.

No discovery, current-member/received packet policy adoption, source/journal,
host startup, native effect or accountant. Existing admission rechecks remain.
"""

import argparse
import base64
import hashlib
import json
import os
import tomllib
from contextlib import ExitStack

from gpu_platform_evidence import canonical
from gpu_platform_evidence.node_observation import shape
from gpu_platform_evidence.runtime_cri_policy import (
    create_policy,
    guaranteed_resources,
    sandbox_policy,
    user_kubelet_fields,
)

from gpu_platform_agent.runtime_application_namespaces import check_application_namespace_abi
from gpu_platform_agent.runtime_cri import CRINativeOptions
from gpu_platform_agent.runtime_cri_options import native_options
from gpu_platform_agent.runtime_daemon_process import runtime_handler_options
from gpu_platform_agent.runtime_gpu_host_execution import _bytes, check
from gpu_platform_agent.runtime_member_resolution import (
    PROFILE,
    declaration,
    independent_declaration,
)


def compile_member(value, *, sandbox_config, create_config, runtime_config, prefix, handler):
    """Pure detached compile; fill only four explicitly empty policy slots.

    The operator supplies every selector/source/layout/caller/recipe/flag. No
    defaults, UID/group/deadline/CID/authority or inferred permissions are made.
    """
    return declaration(
        _compile_policies(
            value,
            sandbox_config=sandbox_config,
            create_config=create_config,
            runtime_config=runtime_config,
            prefix=prefix,
            handler=handler,
        )
    )


def _compile_policies(value, *, sandbox_config, create_config, runtime_config, prefix, handler):
    raw = canonical(value)
    check(len(raw) <= 1048576)
    value = json.loads(raw)
    check(type(value) is dict and value.get("profile") == PROFILE)
    if "native_pod_mounts" in value["rpc"]:
        from gpu_platform_agent.runtime_pod_mounts import declaration as pod_mounts

        policy = pod_mounts(value["rpc"]["native_pod_mounts"])
        check(tomllib.loads(runtime_config.decode())["root"] == policy["daemon_root"])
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
    return value


def _template(document):
    raw = canonical(document)
    check(len(raw) <= 16 * 1048576)
    document = json.loads(raw)
    shape(document, "execution sandbox_config create_config runtime_config_base64 prefix handler")
    args = {k: v for k, v in document.items() if k not in {"execution", "runtime_config_base64"}}
    args["runtime_config"] = _bytes(document["runtime_config_base64"], 1048576)
    return document, args


def prepare_template(document, *, remote_root=False):
    """Validate all independent inputs BEFORE reserve without invented identities.

    Publish the SAME detached operator template with its four explicit empty
    slots, no selector and no Pod name. It is NOT a runtime declaration: normal
    declaration/startup/Owned readers reject it. No cached validation or grant
    is trusted when an actual member is attached later.

    A remote_root preflight compares declared remote pins with UID 0. The
    remote process must still run its normal local-owner and custody checks.
    """
    document, args = _template(document)
    independent_declaration(
        _compile_policies(document["execution"], **args), remote_root=remote_root
    )
    return document


def prepare_resource_template(document, kubelet):
    """Explicitly fill empty resource dictionaries, then the original preflight.

    Original six-key template/empty slots remain. Never overwrite independent
    policy, adopt a member/CRI config, persist validation or relax any gate.
    """
    document, _ = _template(document)
    execution = document["execution"]
    check("member_selector" not in execution and "pod_name" not in execution["rpc"])
    for name in ("sandbox_config", "create_config"):
        resources = document[name]["linux"]["resources"]
        check(type(resources) is dict and resources == {})
    plan = execution["allocation_plan"]
    resources = guaranteed_resources(plan["cpu"], plan["memory"], kubelet)
    document["sandbox_config"]["linux"]["resources"] = resources["sandbox"]
    document["create_config"]["linux"]["resources"] = resources["create"]
    return prepare_template(document)


def prepare_kubelet_template(document, facts):
    """Fill explicitly empty security/DNS/mount slots, not existing policy.

    Only independently authored inputs enter the original compiler. Namespace
    must match the operator's original execution declaration; actual central
    UID/GID/template/graph and full CRI gates remain subsequent admission.
    """
    document, _ = _template(document)
    execution = document["execution"]
    check("member_selector" not in execution and "pod_name" not in execution["rpc"])
    fields = user_kubelet_fields(facts)
    check(facts["namespace"] == execution["kubernetes"]["namespace"])
    for name in ("sandbox_config", "create_config"):
        check(document[name]["linux"]["security_context"] == {})
    check(document["sandbox_config"]["dns_config"] == {})
    check(document["create_config"]["mounts"] == [])
    document["sandbox_config"]["linux"]["security_context"] = fields["sandbox_security"]
    document["create_config"]["linux"]["security_context"] = fields["create_security"]
    document["sandbox_config"]["dns_config"] = fields["dns_config"]
    document["create_config"]["mounts"] = fields["mounts"]
    return prepare_template(document)


def complete_template(document, member):
    """Attach only the actual selector/name, then recompile/recheck everything.

    This local export is still not current admission. Existing resolution and
    graph/permission/native checks authenticate the actual member at startup.
    """
    document = prepare_template(document)
    member = json.loads(canonical(member))
    shape(member, "member_selector pod_name")
    document["execution"]["member_selector"] = member["member_selector"]
    document["execution"]["rpc"]["pod_name"] = member["pod_name"]
    document, args = _template(document)
    return compile_member(document["execution"], **args)


def publish(
    template, output, *, prepare=False, member=None, kubelet_resources=None, kubelet_inputs=None
):
    """Original private FD custody and existing atomic export; never overwrite.

    This writes an unbound operator artifact only, not a journal or authority.
    Retain a published artifact if a later current/fsync check fails. Admission
    must independently check its current inputs; retry cannot adopt this file.
    """
    from gpu_platform_agent.node_journal import write_new
    from gpu_platform_agent.runtime_host_owned_command import _Custody
    from gpu_platform_agent.scoped_runc import DirectoryPin, opened, path_parts
    from gpu_platform_agent.strict_json import decode_json

    check(type(prepare) is bool and not (prepare and member is not None))
    check(kubelet_resources is None or prepare)
    check(kubelet_inputs is None or (prepare and kubelet_resources is None))
    path_parts(output)
    parent, leaf = output.rsplit("/", 1)
    with ExitStack() as stack:
        custody = _Custody(stack)
        document = decode_json(
            custody.retain(template, 16 * 1048576), "independent member template"
        )
        if prepare:
            if kubelet_inputs is not None:
                facts = decode_json(
                    custody.retain(kubelet_inputs, 65536), "independent kubelet fields"
                )
                result = prepare_kubelet_template(document, facts)
            elif kubelet_resources is None:
                result = prepare_template(document)
            else:
                facts = decode_json(
                    custody.retain(kubelet_resources, 32768), "independent kubelet resources"
                )
                result = prepare_resource_template(document, facts)
        elif member is not None:
            selected = decode_json(custody.retain(member, 32768), "actual member selector")
            result = complete_template(document, selected)
        else:
            document, args = _template(document)
            result = compile_member(document["execution"], **args)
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
        result = dict(sha256=hashlib.sha256(raw).hexdigest(), bytes=len(raw), published=True)
        if prepare:
            result["member_identity_pending"] = True
        return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--template", required=True)
    parser.add_argument("--output", required=True)
    stage = parser.add_mutually_exclusive_group()
    stage.add_argument("--prepare", action="store_true")
    stage.add_argument("--member", help="Private actual member_selector/pod_name file")
    inputs = parser.add_mutually_exclusive_group()
    inputs.add_argument("--kubelet-resources", help="Private independent facts; --prepare only")
    inputs.add_argument("--kubelet-inputs", help="Private security/DNS/mount facts; --prepare only")
    args = parser.parse_args(argv)
    try:
        result = publish(
            args.template,
            args.output,
            prepare=args.prepare,
            member=args.member,
            kubelet_resources=args.kubelet_resources,
            kubelet_inputs=args.kubelet_inputs,
        )
    except Exception:
        # Do not echo private declarations/config/env/paths or partial bytes.
        print(json.dumps(dict(error="RuntimeIndependentMemberCompilationFailed")))
        return 2
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
