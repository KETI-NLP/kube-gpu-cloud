"""Trusted installer-authored residue, never a future RPC or native grant.

Only independent operator inputs belong here, not incoming requests/current
Pod snapshots adopted as policy. Existing opaque/program/current/native gates
still decide admission. No RPC, I/O, source/profile, journal or accounting.
"""

import base64
import ipaddress
import json
import re

from google.protobuf.descriptor import FieldDescriptor as FD
from google.protobuf.json_format import ParseDict

from gpu_platform_evidence import canonical
from gpu_platform_evidence.node_observation import require, shape
from gpu_platform_evidence.runtime_cri_wire import (
    MAX_WIRE,
    create_opaque_policy,
    message,
    sandbox_opaque_policy,
)


def _one(value, field, depth):
    if field.type == FD.TYPE_MESSAGE:
        _fields(value, field.message_type, depth + 1)
    elif field.type == FD.TYPE_BOOL:
        require(type(value) is bool)
    elif field.type in {FD.TYPE_STRING, FD.TYPE_BYTES}:
        require(type(value) is str)
        if field.type == FD.TYPE_BYTES:
            raw = base64.b64decode(value, validate=True)
            require(base64.b64encode(raw).decode() == value)
    elif field.type == FD.TYPE_ENUM:
        require(
            (type(value) is int and value in field.enum_type.values_by_number)
            or (type(value) is str and value in field.enum_type.values_by_name)
        )
    else:
        # Frozen CRI requests use integral quantities, not coercible JSON
        # booleans/floats/strings. Protobuf checks the original signed range.
        require(type(value) is int)


def _fields(value, descriptor, depth=0):
    require(type(value) is dict and depth <= 16)
    for name, item in value.items():
        require(type(name) is str and name in descriptor.fields_by_name)
        field = descriptor.fields_by_name[name]  # Snake-case only; no alias collision.
        if field.is_repeated:
            if field.type == FD.TYPE_MESSAGE and field.message_type.GetOptions().map_entry:
                require(type(item) is dict)
                require(field.message_type.fields_by_name["key"].type == FD.TYPE_STRING)
                for key, element in item.items():
                    require(type(key) is str)
                    _one(element, field.message_type.fields_by_name["value"], depth)
            else:
                require(type(item) is list)
                for element in item:
                    _one(element, field, depth)
        else:
            _one(item, field, depth)


def _encode(config, *, create):
    try:
        require(type(config) is dict and len(canonical(config)) <= MAX_WIRE * 4)
        # Reject forbidden keys even when empty/default; ParseDict must not
        # silently erase a full member/program declaration into a policy.
        forbidden = (
            {"metadata", "command", "args", "working_dir", "envs", "labels"}
            if create
            else {"metadata"}
        )
        require(not forbidden.intersection(config))
        if create:
            require(not {"image", "user_specified_image"}.intersection(config.get("image", {})))
            resources = config.get("linux", {}).get("resources", {})
            require(
                not {"cpu_period", "cpu_quota", "memory_limit_in_bytes"}.intersection(resources)
            )
        request = message("CreateContainerRequest" if create else "RunPodSandboxRequest")()
        _fields(config, request.config.DESCRIPTOR)
        ParseDict(config, request.config, ignore_unknown_fields=False)
        raw = request.SerializeToString(deterministic=True)
        policy = create_opaque_policy if create else sandbox_opaque_policy
        require(len(raw) <= MAX_WIRE)
        return policy(raw)
    except Exception:
        raise ValueError("RuntimeIndependentCRIPolicyRejected") from None


def sandbox_policy(config):
    """Independent PodSandboxConfig residue only, with no member/handler."""
    return _encode(config, create=False)


def create_policy(config):
    """Independent ContainerConfig residue only, with no CID/sandbox/program."""
    return _encode(config, create=True)


def user_kubelet_fields(facts):
    """Independent v1.35.5 inputs for the existing single engine compiler.

    No Pod/CRI discovery or permission. The operator supplies namespace,
    centrally approved UID/GID, effective DNS and original kubelet-root CPU
    observations. Original full-wire/current/central/native checks still apply.
    Only the compiler's existing fsGroup==GID, absent AppArmor declaration,
    RuntimeDefault seccomp, private namespaces and first scratch mount fit.
    DNS configurations requiring kubelet limit truncation fail, not broaden.
    """
    try:
        shape(
            facts,
            "version run_as_user run_as_group namespace thermal_throttle_cpus "
            "cluster_dns cluster_domain host_searches selinux_enabled",
        )
        require(facts["version"] == "v1.35.5+rke2r2")
        uid, gid = facts["run_as_user"], facts["run_as_group"]
        require(all(type(v) is int and 1 <= v < 2**32 - 1 for v in (uid, gid)))
        namespace, domain = facts["namespace"], facts["cluster_domain"]
        require(type(namespace) is str and len(namespace) <= 63)
        require(re.fullmatch(r"[a-z0-9](?:[-a-z0-9]*[a-z0-9])?", namespace) is not None)
        require(type(domain) is str and 1 <= len(domain) <= 253)

        def search_name(value):
            require(type(value) is str and 1 <= len(value) <= 253)
            if value == ".":
                return
            for label in (value[:-1] if value.endswith(".") else value).split("."):
                require(1 <= len(label) <= 63)
                require(re.fullmatch(r"[a-zA-Z0-9](?:[-a-zA-Z0-9]*[a-zA-Z0-9])?", label))

        search_name(domain)
        require(domain != "." and not domain.endswith("."))
        servers, host = facts["cluster_dns"], facts["host_searches"]
        require(type(servers) is list and 1 <= len(servers) <= 3)
        for server in servers:
            require(type(server) is str and "%" not in server)
            require(str(ipaddress.ip_address(server)) == server)
        require(type(host) is list and len(host) <= 32)
        searches = []
        for value in [namespace + ".svc." + domain, "svc." + domain, domain, *host]:
            search_name(value)
            if value not in searches:
                searches.append(value)
        require(len(searches) <= 32 and len(" ".join(searches)) <= 2048)
        cpus = facts["thermal_throttle_cpus"]
        require(type(cpus) is list and len(cpus) <= 4096)
        require(all(type(cpu) is int and 0 <= cpu < 4096 for cpu in cpus))
        require(cpus == sorted(set(cpus)))
        require(type(facts["selinux_enabled"]) is bool)
        common = dict(
            run_as_user=dict(value=uid),
            run_as_group=dict(value=gid),
            supplemental_groups=[gid],
            namespace_options=dict(pid=1),
            seccomp=dict(profile_type=0),
        )
        # Absence is not Unconfined: kubelet GetProfile(nil) emits no AppArmor
        # fields; the original managed OCI renderer retains its security gate.
        create = common | dict(
            capabilities=dict(drop_capabilities=["ALL"]),
            no_new_privs=True,
            readonly_rootfs=True,
            masked_paths=[
                "/proc/asound",
                "/proc/acpi",
                "/proc/interrupts",
                "/proc/kcore",
                "/proc/keys",
                "/proc/latency_stats",
                "/proc/timer_list",
                "/proc/timer_stats",
                "/proc/sched_debug",
                "/proc/scsi",
                "/sys/firmware",
                "/sys/devices/virtual/powercap",
            ]
            + [f"/sys/devices/system/cpu/cpu{cpu}/thermal_throttle" for cpu in cpus],
            readonly_paths=[
                "/proc/bus",
                "/proc/fs",
                "/proc/irq",
                "/proc/sys",
                "/proc/sysrq-trigger",
            ],
        )
        result = dict(
            sandbox_security=common,
            create_security=create,
            dns_config=dict(servers=list(servers), searches=searches, options=["ndots:5"]),
            mounts=[
                dict(container_path=p, selinux_relabel=facts["selinux_enabled"])
                for p in ["/tmp", "/etc/hosts", "/dev/termination-log"]
            ],
        )
        # Return independently detached policy dictionaries, never shared state.
        return json.loads(canonical(result))
    except Exception:
        raise ValueError("RuntimeIndependentUserKubeletFieldsRejected") from None


def guaranteed_resources(cpu_milli, memory_bytes, kubelet):
    """Pure v1.35.5 Guaranteed/single-container resource authoring, not admission.

    The operator independently supplies effective kubelet/host inputs. Never
    obtain these from a received CRI config or current Pod. Only the existing
    100ms quota, CPU-manager-none, cgroup-v2 contract is supported. No overhead,
    sidecars, pod-level resources or hugepage requests belong to this contract.
    Preserve independently supplied hugepage order (protobuf repeated field).
    Missing facts are errors, not discovered/defaulted permissions.
    """
    try:
        shape(
            kubelet,
            "version cgroup_version cpu_manager_policy cpu_cfs_quota "
            "cpu_period_us memory_qos single_process_oom_kill "
            "swap_controller_available hugepage_sizes",
        )
        require(kubelet["version"] == "v1.35.5+rke2r2")
        require(type(kubelet["cgroup_version"]) is int and kubelet["cgroup_version"] == 2)
        require(kubelet["cpu_manager_policy"] == "none")
        require(kubelet["cpu_cfs_quota"] is True)
        require(type(kubelet["cpu_period_us"]) is int and kubelet["cpu_period_us"] == 100000)
        require(kubelet["memory_qos"] is False)
        single = kubelet["single_process_oom_kill"]
        require(single is None or type(single) is bool)
        require(type(kubelet["swap_controller_available"]) is bool)
        # Below 10m kubelet clamps quota to 1ms, unlike the existing member
        # contract's exact cpu_milli*100; fail before reserve, do not weaken it.
        # Bound both Go int64 intermediate products (shares and quota).
        require(type(cpu_milli) is int and 10 <= cpu_milli <= (2**63 - 1) // 1024)
        require(type(memory_bytes) is int and 1 <= memory_bytes < 2**63)
        pages = kubelet["hugepage_sizes"]
        require(type(pages) is list and len(pages) <= 32)
        seen = set()
        limits = []
        for size in pages:
            require(type(size) is str)
            match = re.fullmatch(r"([1-9][0-9]{0,9})(KB|MB|GB)", size)
            if match is None:
                raise ValueError("invalid hugepage size")
            count, unit = match.groups()
            require(unit == "GB" or int(count) < 1024)
            number = int(count) * 1024 ** (1 + ["KB", "MB", "GB"].index(unit))
            require(65536 <= number <= 1024**4 and number & (number - 1) == 0)
            require(number not in seen)
            seen.add(number)
            limits.append(dict(page_size=size, limit=0))
        shares = max(2, min(262144, cpu_milli * 1024 // 1000))
        sandbox = dict(
            cpu_period=100000,
            cpu_quota=cpu_milli * 100,
            cpu_shares=shares,
            memory_limit_in_bytes=memory_bytes,
        )
        create = dict(cpu_shares=shares, oom_score_adj=-997, hugepage_limits=limits)
        # Kubelet calculateLinuxResources dereferences nil to true. Do not
        # confuse omitted configz singleProcessOOMKill with false/group kill.
        if single is False:
            sandbox["unified"] = {"memory.oom.group": "1"}
            create["unified"] = {"memory.oom.group": "1"}
        # Guaranteed memory request==limit always selects NoSwap; the gate
        # cannot enable LimitedSwap for this contract. Controller availability
        # is still an independently required actual host fact.
        if kubelet["swap_controller_available"]:
            create.setdefault("unified", {})["memory.swap.max"] = "0"
        return dict(sandbox=sandbox, create=create)
    except Exception:
        raise ValueError("RuntimeIndependentGuaranteedResourcesRejected") from None
