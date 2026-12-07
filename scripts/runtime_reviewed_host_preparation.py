"""Credential-free first phase of a controller-authorized host session."""

import hashlib
import os
import platform
import re
import select
import time
from contextlib import ExitStack
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

from gpu_platform_agent import runtime_kubelet_route as route
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_agent.runtime_daemon_process import NATIVE_IMAGES, image_store_request
from gpu_platform_agent.runtime_gpu_host_bootstrap import PROFILE as BOOTSTRAP
from gpu_platform_agent.runtime_gpu_host_bootstrap import declaration
from gpu_platform_agent.runtime_gpu_host_plan import identity
from gpu_platform_agent.runtime_gpu_host_runtime import BOOTSTRAP_STARTUP_PROFILE, _startup_inputs
from gpu_platform_agent.runtime_kubelet_images import PreparedKubeletChild, image_inputs
from gpu_platform_agent.scoped_runc import DirectoryPin
from gpu_platform_agent.strict_json import decode_json
from gpu_platform_evidence import canonical, digest

REQUEST = "PrepareReviewedHostSession"
RESPONSE = "ReviewedHostHandlesRetained"
# The host installer currently supports the RKE2 primary CRI layout.
PRIMARY_ENDPOINT = "/run/k3s/containerd/containerd.sock"


def stage_check(value):
    if not value:
        raise ValueError("ReviewedHostPreparationRejected")


def preparation_packet(
    request,
    original,
    selection,
    *,
    images=None,
    journal_inputs=None,
    host_inputs=None,
    execution_input=None,
):
    stage_check(selection is not None and selection["path"] == PRIMARY_ENDPOINT)
    offer = dict(operation=REQUEST, request=request, kubelet=original, socket=selection)
    if images is not None:
        offer["images"] = image_inputs(images)
    if journal_inputs is not None:
        stage_check(images is not None)
        offer["journal_inputs"] = journal_inputs
    if host_inputs is not None:
        stage_check(journal_inputs is not None)
        offer["host_inputs"] = host_inputs
    if execution_input is not None:
        stage_check(host_inputs is not None)
        offer["execution_input"] = execution_input
    return canonical(offer) + b"\n"


def public_journal_inputs(value):
    parent = str(Path(value["prefix"]) / "state/journal/host")
    return {
        "target": value["target"],
        "expected_subject": value["expected_subject"],
        "manager": {
            "manager_sha256": value["files"]["manager"]["sha256"],
            "library": value["manager_library"],
            "library_sha256": value["manager_library_sha256"],
        },
        "link_pin": value["source_inputs"]["link_pin"],
        "parent_pin": value["source_inputs"]["layout"]["directory_pins"][parent],
        "image_store": value["image_store"],
        "connect_address": value["bootstrap_connect_address"],
    }


def journal_startup(host, request, inputs):
    stage_check(
        set(inputs)
        == {
            "target",
            "expected_subject",
            "manager",
            "link_pin",
            "parent_pin",
            "image_store",
            "connect_address",
        }
    )
    target = inputs["target"]
    stage_check(all(target[k] == request[k] for k in ("cluster_uid", "node_uid", "boot_id")))
    stage_check(target["trial_namespace_uid"] == request["namespace_uid"])
    prefix = Path(host["prefix"])
    # Only the installation and attempt choose filesystem locations on the host.
    raw = (prefix / "manifest.json").read_bytes()
    stage_check(hashlib.sha256(raw).hexdigest() == host["manifest_sha256"])
    manifest = decode_json(raw, "installed runtime manifest")["files"]
    store = image_store_request(inputs["image_store"])
    stage_check(store["helper_sha256"] == manifest["bin/containerd-shim-gpu-platform-v1"]["sha256"])
    daemon = dict(
        prefix=str(prefix),
        prefix_pin=asdict(DirectoryPin.capture(str(prefix))),
        binary=str(prefix / "bin/containerd"),
        binary_sha256=manifest["bin/containerd"]["sha256"],
        config=str(prefix / "runtime.toml"),
        config_sha256=manifest["runtime.toml"]["sha256"],
        timeout=10,
        execution_profile=NATIVE_IMAGES,
        image_store=store,
    )
    decl = declaration(
        dict(
            profile=BOOTSTRAP,
            target=target,
            expected_subject=inputs["expected_subject"],
            manager=inputs["manager"],
            daemon=daemon,
            link_pin=inputs["link_pin"],
        )
    )
    stage = Path(host["stage"])
    parent = prefix / "state/journal/host"
    startup, _ = _startup_inputs(
        dict(
            profile=BOOTSTRAP_STARTUP_PROFILE,
            journal=dict(
                directory=str(parent / host["attempt_id"]),
                attempt_id=host["attempt_id"],
                host_bootstrap=decl,
            ),
            manager=decl["manager"],
            daemon=decl["daemon"],
            link_pin=decl["link_pin"],
            bootstrap_credentials=dict(
                ca_file=str(stage / "bootstrap-ca.pem"),
                token_file=str(stage / "bootstrap.token"),
                connect_address=inputs["connect_address"],
            ),
            execution=None,
        )
    )
    return startup, DirectoryPin(**inputs["parent_pin"])


def check_start(value, host, now):
    required = {"operation", "request", "kubelet", "socket"}
    stage_check(
        type(value) is dict
        and set(value)
        in (
            required,
            required | {"images"},
            required | {"images", "journal_inputs"},
            required | {"images", "journal_inputs", "host_inputs"},
            required | {"images", "journal_inputs", "host_inputs", "execution_input"},
        )
    )
    stage_check(value["operation"] == REQUEST)
    r = value["request"]
    ids = (
        "cluster_uid",
        "node_uid",
        "boot_id",
        "attempt_id",
        "deployment_id",
        "scope_id",
        "namespace_uid",
        "sender_pod_uid",
        "review_uid",
        "request_uid",
    )
    stage_check(set(r) == {*ids, "action", "valid_until", "prepared_images_sha256"})
    stage_check(r["action"] == "StartOriginalSession")
    stage_check(all(str(UUID(r[k])) == r[k] for k in ids))
    stage_check(all(r[k] == host[k] for k in ("cluster_uid", "node_uid", "boot_id", "attempt_id")))
    image = r["prepared_images_sha256"]
    stage_check(
        type(image) is str and len(image) == 64 and all(c in "0123456789abcdef" for c in image)
    )
    until = datetime.fromisoformat(r["valid_until"])
    remaining = (until - now).total_seconds()
    stage_check(remaining > 0)
    selection = value["socket"]
    stage_check(type(selection) is dict and set(selection) == {"path", "pin"})
    stage_check(selection["path"] == PRIMARY_ENDPOINT)
    original = identity(value["kubelet"])
    stage_check(type(original.pid) is int and original.pid > 1)
    stage_check(original.boot_id == host["boot_id"] and original.uid == original.gid == 0)
    if "host_inputs" in value:
        inputs = value["host_inputs"]
        stage_check(type(inputs) is dict and set(inputs) == {"init", "route_expected"})
        init = identity(inputs["init"])
        stage_check(init.pid == 1 and init.boot_id == host["boot_id"] and init.uid == init.gid == 0)
        route.identities(inputs["route_expected"])
    if "execution_input" in value:
        expected = value["execution_input"]
        stage_check(type(expected) is dict and set(expected) == {"executor", "template_sha256"})
        stage_check(re.fullmatch(r"[a-f0-9]{64}", expected["template_sha256"]))
        check_executor(expected["executor"], value)
    return original, until


def prepare_original_route(host, expected):
    # Neither the host directory nor the endpoint is selected by the request.
    attempt = UUID(host["attempt_id"])
    directory = route.HOST / (".gpu-platform-route-" + str(attempt))
    listener = Path(host["prefix"]) / "state" / ("k-" + attempt.hex[:16] + ".sock")
    endpoint = "unix://" + str(listener)
    scope = {k: host[k] for k in ("cluster_uid", "node_uid", "boot_id")}
    receipt = route.prepare(directory, route.HOST, expected, endpoint, **scope)

    def current():
        with route.operation(directory) as (own, target, plan):
            stage_check(plan["sha256"] == receipt["plan_sha256"])
            stage_check(plan["host"] == str(route.HOST) and plan["endpoint"] == endpoint)
            stage_check(all(plan[k] == v for k, v in scope.items()))
            stage_check(plan["expected"] == expected == route.snapshot(route.HOST))
            stage_check(set(os.listdir(own)) == {"plan.json", "body"})
            stage_check(not route.exists(target, route.LEAF))

    current()
    return dict(
        directory=str(directory),
        listener=str(listener),
        plan_sha256=receipt["plan_sha256"],
        baseline_sha256=digest(expected),
    ), current


MAX_TEMPLATE_MESSAGE = 16 * 1048576 + 4096


def check_executor(executor, offer):
    stage_check(
        type(executor) is dict
        and set(executor) == {"subject", "uid", "s1_name", "system_pod_create"}
    )
    namespace = offer["journal_inputs"]["target"]["trial_namespace"]
    subject = executor["subject"]
    stage_check(
        re.fullmatch(
            "system:serviceaccount:" + re.escape(namespace) + r":[a-z0-9][a-z0-9.-]*", subject
        )
    )
    stage_check(
        executor["system_pod_create"] is False and str(UUID(executor["uid"])) == executor["uid"]
    )
    base = "gp-s1-" + offer["request"]["deployment_id"]
    stage_check(executor["s1_name"] in (base, base + "." + offer["request"]["scope_id"]))


def bind_execution_input(value, offer, host):
    from gpu_platform_agent.runtime_member_compile import prepare_template

    stage_check(set(value) == {"request_sha256", "template", "executor"})
    stage_check(value["request_sha256"] == digest(offer["request"]))
    stage_check("execution_input" in offer)
    target = offer["journal_inputs"]["target"]
    executor = value["executor"]
    stage_check(value["executor"] == offer["execution_input"]["executor"])
    stage_check(digest(value["template"]) == offer["execution_input"]["template_sha256"])
    check_executor(executor, offer)
    namespace = target["trial_namespace"]
    template = prepare_template(value["template"])
    execution = template["execution"]
    scope = {k: host[k] for k in ("node_uid", "cluster_uid", "boot_id")}
    stage_check(
        template["prefix"] == host["prefix"] and execution["gpu"]["mapping"]["scope"] == scope
    )
    kube = execution["kubernetes"]
    stage_check(
        kube["namespace"] == namespace
        and kube["namespace_uid"] == offer["request"]["namespace_uid"]
        and kube["cluster_uid"] == scope["cluster_uid"]
    )
    for role, section in (("application", "gpu"), ("sandbox", "sandbox")):
        stage_check(execution[section]["archive"] == offer["images"][role]["archive"])
    stage_check(execution["sandbox"]["reference"] == offer["images"]["sandbox"]["reference"])
    return template


def read_template(incoming, command, deadline):
    size = command.removeprefix(b"bind-template ").removesuffix(b"\n")
    stage_check(re.fullmatch(rb"[1-9][0-9]{0,7}", size) and int(size) <= MAX_TEMPLATE_MESSAGE)
    raw = bytearray()
    while len(raw) < int(size):
        seconds = deadline - time.monotonic()
        stage_check(seconds > 0 and select.select([incoming], [], [], seconds)[0])
        chunk = os.read(incoming.fileno(), min(65536, int(size) - len(raw)))
        stage_check(chunk)
        raw.extend(chunk)
    value = decode_json(bytes(raw), "controller execution input")
    stage_check(canonical(value) == raw)
    return value


def read_command(incoming, maximum, deadline):
    raw = bytearray()
    while len(raw) < maximum:
        seconds = deadline - time.monotonic()
        if seconds <= 0 or not select.select([incoming], [], [], seconds)[0]:
            raise ValueError("ReviewedHostPreparationExpired")
        byte = os.read(incoming.fileno(), 1)
        stage_check(bool(byte))
        raw.extend(byte)
        if byte == b"\n":
            return bytes(raw)
    raise ValueError("ReviewedHostPreparationOversize")


def check_kubelet_incarnation(previous, current):
    stage_check(current.pid > 1 and current.uid == current.gid == 0)
    stage_check(
        all(
            getattr(previous, k) == getattr(current, k)
            for k in ("boot_id", "uid", "gid", "executable_sha256", "cgroup", "namespaces")
        )
    )


def current_kubelet(path, previous):
    stage_check(
        isinstance(path, str)
        and re.fullmatch(r"/var/lib/rancher/rke2/data/[a-zA-Z0-9.+_-]+/bin/kubelet", path)
        and Path(path).resolve(strict=True) == Path(path)
    )
    matches = []
    for entry in Path("/proc").iterdir():
        if entry.name.isdecimal():
            try:
                executable = os.readlink(entry / "exe")
            except (FileNotFoundError, ProcessLookupError, PermissionError):
                continue
            if executable == path:
                matches.append(int(entry.name))
    stage_check(len(matches) == 1)
    current = ShimIdentity.inspect_kernel(matches[0])
    check_kubelet_incarnation(previous, current)
    stage_check(os.readlink(f"/proc/{current.pid}/exe") == path)
    return current


def serve_stream(host, acquire, incoming, outgoing, *, journal_type=None):
    value = decode_json(read_command(incoming, 16384, time.monotonic() + 10), "host preparation")
    if value.get("operation") == "InspectReviewedKubelet":
        stage_check(set(value) == {"operation", "offer", "path"})
        offer = value["offer"]
        previous, until = check_start(offer, host, datetime.now(UTC))
        stage_check("execution_input" in offer)
        current = current_kubelet(value["path"], previous)
        with KernelProcessHandle(current) as held:
            stage_check(held.inspect() == current)
            offer = {**offer, "kubelet": asdict(current)}
            outgoing.write(
                canonical(
                    dict(
                        event="ReviewedCurrentKubelet",
                        kubelet=asdict(current),
                        offer_sha256=digest(offer),
                    )
                )
                + b"\n"
            )
            outgoing.flush()
            deadline = time.monotonic() + min(30, (until - datetime.now(UTC)).total_seconds())
            stage_check(
                read_command(incoming, 80, deadline) == b"confirm " + digest(offer).encode() + b"\n"
            )
            stage_check(held.inspect() == current)
            return serve_preparation(
                offer, host, acquire, incoming, outgoing, journal_type=journal_type
            )
    return serve_preparation(value, host, acquire, incoming, outgoing, journal_type=journal_type)


def serve_preparation(value, host, acquire, incoming, outgoing, *, journal_type=None):
    original, until = check_start(value, host, datetime.now(UTC))
    deadline = time.monotonic() + (until - datetime.now(UTC)).total_seconds()

    def time_left():
        return min(deadline - time.monotonic(), (until - datetime.now(UTC)).total_seconds())

    stage_check(Path(os.readlink(f"/proc/{original.pid}/exe")).name == "kubelet")
    with ExitStack() as stack:
        handles = stack.enter_context(
            acquire(original, PRIMARY_ENDPOINT, host["boot_id"], value["socket"])
        )
        originals = handles.identities()
        record = {
            "event": RESPONSE,
            "request_sha256": digest(value["request"]),
            "attempt_id": host["attempt_id"],
            "boot_id": host["boot_id"],
            "kubelet_sha256": digest(originals["kubelet"]),
            "cri_peer_sha256": digest(originals["primary"]),
            "socket": value["socket"],
        }
        if "execution_input" in value:
            record["execution_input_sha256"] = digest(value["execution_input"])
        child = None
        processes = {}
        check_route = None
        if "images" in value:
            images = image_inputs(value["images"])
            architecture = {"aarch64": "arm64", "x86_64": "amd64"}[platform.machine()]
            stage_check(images == host.get("reviewed_images"))
            stage_check(all(row["architecture"] == architecture for row in images.values()))
            child = PreparedKubeletChild(images)
            stack.callback(child.close)
            child.prepare(report_images=True)
            measured = decode_json(child.original_measurements(), "host image measurements")
            stage_check(digest(measured) == value["request"]["prepared_images_sha256"])
            record["prepared_images_sha256"] = digest(measured)

        host_inputs = value.get("host_inputs")
        if host_inputs is not None:
            init = identity(host_inputs["init"])
            actor = ShimIdentity.inspect_kernel(os.getpid())
            stage_check(actor.boot_id == init.boot_id and actor.uid == actor.gid == 0)
            stage_check(len({init.pid, actor.pid, original.pid, originals["primary"]["pid"]}) == 4)
            for name, process in (("init", init), ("actor", actor)):
                processes[name] = stack.enter_context(KernelProcessHandle(process))

        def current():
            for held in processes.values():
                stage_check(held.inspect() == held.original)
            if check_route is not None:
                check_route()
            if child is not None:
                child.check_images()
            stage_check(handles.identities() == originals and time_left() > 0)

        journal = None
        if "journal_inputs" in value:
            stage_check(journal_type is not None and child is not None)
            current()
            startup, pin = journal_startup(host, value["request"], value["journal_inputs"])
            journal = journal_type.for_preparation(
                startup["journal"],
                digest(startup),
                pin,
                current,
                node_preparation={
                    "request_sha256": record["request_sha256"],
                    "images_sha256": record["prepared_images_sha256"],
                },
                current_runtime=handles.identities,
            )
            stack.callback(journal.close)
            record["journal"] = journal.receipt()
            if host_inputs is not None:
                current()
                prepared_route, check_route = prepare_original_route(
                    host, host_inputs["route_expected"]
                )
                record["host_originals"] = {
                    **originals,
                    **{name: asdict(held.original) for name, held in processes.items()},
                    "startup": startup,
                    "prepared_route": prepared_route,
                    "prepared_images": measured,
                }
        receipt = canonical(record) + b"\n"
        command = b"read-preparation\n"
        retained_template = None
        binding = None
        s1_wire = None
        while command != b"close\n":
            current()
            if journal is not None:
                stage_check(journal.receipt() == record["journal"])
            if command == b"read-preparation\n":
                reply = receipt
            elif command.startswith(b"bind-template "):
                stage_check(
                    check_route is not None and binding is None and "execution_input" in value
                )
                supplied = read_template(incoming, command, time.monotonic() + min(time_left(), 30))
                retained_template = bind_execution_input(supplied, value, host)
                binding = dict(
                    event="ExecutionInputRetained",
                    preparation_sha256=digest(record),
                    template_sha256=digest(retained_template),
                    executor=supplied["executor"],
                )
                current()
                reply = canonical(binding) + b"\n"
            elif command == b"read-s1\n":
                stage_check(journal is not None and check_route is not None and binding is not None)
                stage_check(digest(retained_template) == binding["template_sha256"])
                if s1_wire is None:
                    source = record["host_originals"]
                    prepared = source["prepared_route"]
                    originals_s1 = {
                        **source,
                        "bootstrap_journal": journal.receipt(),
                        "primary_socket": value["socket"],
                        "node_preparation": {
                            "request_sha256": record["request_sha256"],
                            "images_sha256": record["prepared_images_sha256"],
                        },
                        "route_directory": prepared["directory"],
                        "listener_path": prepared["listener"],
                        "original_route_prepared_before_reserve": True,
                        "original_child_images_prepared_before_reserve": True,
                        "prepared_template": retained_template,
                        "prepared_template_sha256": binding["template_sha256"],
                        "native_kubernetes": retained_template["execution"]["kubernetes"],
                        "executor_subject": binding["executor"]["subject"],
                        "controller_execution_input": binding,
                    }
                    s1_wire = journal.first_ready(originals_s1)
                reply = journal.read_first_ready()
                stage_check(reply == s1_wire)
            else:
                stage_check(command == b"read-template\n" and binding is not None)
                stage_check(digest(retained_template) == binding["template_sha256"])
                reply = canonical(binding) + b"\n"
            outgoing.write(reply)
            outgoing.flush()
            command = read_command(
                incoming, 24, time.monotonic() + min(645 if child is not None else 30, time_left())
            )
        stage_check(command == b"close\n")
    outgoing.write(
        canonical({"event": "ReviewedHostPreparationClosed", "attempt_id": host["attempt_id"]})
        + b"\n"
    )
    outgoing.flush()
