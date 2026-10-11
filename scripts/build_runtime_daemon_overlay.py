"""Build a fail-closed supply overlay for the EXACT original containerd source.

Build artifact generation only. Never edits the module cache, running daemon,
node configuration, credential, original Go manifests or deployment. Plugin
initialization installs the fixed-root pinned transport; the original installer
must enroll members/listeners/receipts. No source authority is auto-discovered.
"""

import argparse
import hashlib
import json
import os
import stat
import subprocess
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.install_runtime_pilot_inputs import (  # noqa: E402
    FRONTEND_BINARY,
    FRONTEND_MODULES,
    WHOLE_PAIR_PROFILE,
    frontend_elf,
    source_payload,
    whole_frontend_inputs,
)

PIN = "487e2f78b4ae51b0163f35e48d006e7a889b4a6d3ea86e1bcf8530b5a25a3f35"
SHIM_MANAGER_PIN = "433afde961e2962a2d6591c732d9007db6f212596bd2bf87eca652898152496e"
RUNC_MANAGER_PIN = "1ab35edc7838f4eb4b7f1f5883fd59bb01ed84a88b05719f915812f185416b15"
PROFILE = "gpu-platform-original-daemon-supply-overlay/v3"
SANDBOX_PROFILE = "gpu-platform-original-daemon-supply-overlay/v4"
CREATOR_PROFILE = "gpu-platform-original-daemon-supply-overlay/v5"
SERVER_PIN = "04cd6d19ece0893c2ab43570df20e388895046d9b962bbe95441dce632a8acb2"
APPLICATION_PIN = "5b66a3281fbbf6d43891872146f4f7d9539d9576fd7f2c77777ec9a9370708ea"
SANDBOX_CONTROLLER_PIN = "3fb84d93c4f5b3e31e881157570575dc2815d7815691293b8cc3afb58c035017"
SANDBOX_RUN_PIN = "ba0d0a6a049b356bdded61d25be67f1e0ad605c0c7365b39ddf7d7a6205c8a87"
UPSTREAM_MOD_PIN = "1f56ddd86b30470cd8320732df855b074275b9668645a62de7723a69a9cf7931"
UPSTREAM_SUM_PIN = "4325a12a9bfacb855e8eefc95485cddba37dc75097c2254534d5b798b729b12c"


class OverlayError(ValueError):
    def __init__(self):
        super().__init__("RuntimeDaemonOverlayRejected")


def check(value):
    if not value:
        raise OverlayError()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def transform(raw):
    check(type(raw) is bytes and sha(raw) == PIN)
    source = raw.decode()

    def replace(old, new, count=1):
        nonlocal source
        check(source.count(old) == count)
        source = source.replace(old, new)

    replace(
        '"github.com/containerd/containerd/v2/core/runtime"',
        '"github.com/containerd/containerd/v2/core/runtime"\n\t"gpu-platform-runtime-native/daemonport"',
    )
    replace(
        "type TaskManager struct {",
        "type TaskManager struct {\n\toriginalSupply originalCreateSupply",
    )
    replace(
        """return &TaskManager{
				root:    root,
				state:   state,
				manager: shimManager,
				mounts:  mounts,
			}, nil""",
        """return installOriginalDaemonSource(&TaskManager{
				root:    root,
				state:   state,
				manager: shimManager,
				mounts:  mounts,
			})""",
    )
    replace(
        "(_ runtime.Task, retErr error) {\n\tbundle, err := NewBundle",
        """(result runtime.Task, retErr error) {
	original, err := m.beginOriginalCreate(ctx, taskID, opts.Runtime, opts.SandboxID)
	if err != nil {
		return nil, daemonport.Rejected
	}
	if original != nil {
		defer func() {
			if original.Finish(ctx, retErr) != nil {
				result, retErr = nil, daemonport.Rejected
			}
		}()
	}
	bundle, err := NewBundle""",
    )
    # Preserve original data/activation after dedicated-runtime uncertainty.
    # These are preparation retention rules, NOT physical return evidence.
    replace(
        "if retErr != nil {\n\t\t\tbundle.Delete()",
        "if retErr != nil && original == nil {\n\t\t\tbundle.Delete()",
    )
    replace(
        "if retErr != nil {\n\t\t\t\tdctx, cancel := timeout.WithContext",
        "if retErr != nil && original == nil {\n\t\t\t\tdctx, cancel := timeout.WithContext",
    )
    replace(
        "\n\tt, err := func() (runtime.Task, error) {",
        """
	// ORIGINAL finalized System mounts/options/stdio, after shim startup and
	// features, before Task.Create. No second mounter or incoming approval.
	if original != nil {
		if original.PrepareOriginal(ctx, bundle.Path, opts, shim) != nil {
			return nil, daemonport.Rejected
		}
	}

	t, err := func() (runtime.Task, error) {""",
    )
    replace(
        "if err == nil || !errdefs.IsNotImplemented(err) {",
        "if err == nil || !errdefs.IsNotImplemented(err) || original != nil {",
    )
    replace(
        "if err != nil {\n\t\t// NOTE: ctx contains required namespace information.",
        """if err != nil {
		if original != nil {
			// Retain original bundle/activation/shim and uncertain history.
			// The existing owner/current/journal handles authorized recovery.
			return nil, daemonport.Rejected
		}
		// NOTE: ctx contains required namespace information.""",
    )
    return source.encode()


def transform_creator_server(raw):
    """Same original creator kernel object, before plugin initialization/RPCs.

    External GRPC and TTRPC ingress only. Original CRI in-memory services,
    native source/current/journal/Owned cleanup and central accounting remain.
    """
    check(type(raw) is bytes and sha(raw) == SERVER_PIN)
    source = raw.decode()

    def replace(old, new):
        nonlocal source
        check(source.count(old) == 1)
        source = source.replace(old, new)

    replace(
        '"google.golang.org/grpc"',
        '"google.golang.org/grpc"\n\t"gpu-platform-runtime-native/creatorport"',
    )
    replace(
        "func New(ctx context.Context, config *srvconfig.Config) (*Server, error) {",
        """func New(ctx context.Context, config *srvconfig.Config) (*Server, error) {
	// Closed private installation: no TCP/debug/metrics ingress or PID fallback.
	if config.GRPC.TCPAddress != "" || config.Debug.Address != "" || config.Metrics.Address != "" { return nil, creatorport.Rejected }
	originalCreator, err := creatorport.FromEnvironment()
	if err != nil { return nil, creatorport.Rejected }
	creatorInstalled := false
	defer func() { if !creatorInstalled { originalCreator.Close() } }()
""",
    )
    replace(
        "serverOpts := []grpc.ServerOption{",
        "serverOpts := []grpc.ServerOption{\n\t\tgrpc.Creds(originalCreator),",
    )
    replace(
        "grpc.ChainStreamInterceptor(", "grpc.ChainStreamInterceptor(\n\t\t\tcreatorport.Stream,"
    )
    replace("grpc.ChainUnaryInterceptor(", "grpc.ChainUnaryInterceptor(\n\t\t\tcreatorport.Unary,")
    replace(
        "grpcServer:              grpcServer,",
        "grpcServer:              grpcServer,\n\t\t\t\toriginalCreator:         originalCreator,",
    )
    replace("return s, nil", "creatorInstalled = true\n\treturn s, nil")
    replace(
        "type Server struct {", "type Server struct {\n\toriginalCreator *creatorport.Credentials"
    )
    for name in ("ServeGRPC", "ServeTTRPC"):
        marker = f"func (s *Server) {name}(l net.Listener) error {{"
        replace(
            marker,
            marker
            + "\n\tguarded, err := s.originalCreator.Listener(l)\n\tif err != nil { return creatorport.Rejected }\n\tl = guarded",
        )
    replace(
        "func (s *Server) Stop() {", "func (s *Server) Stop() {\n\tdefer s.originalCreator.Close()"
    )
    return source.encode()


def generate(
    upstream,
    output,
    go,
    *,
    project_root=None,
    sandbox_producer=False,
    creator_custody=False,
    gpu_producer=False,
):
    repo = Path(project_root) if project_root else Path(__file__).resolve().parents[1]
    upstream, output, go = Path(upstream), Path(output), Path(go)
    check(all(p.is_absolute() for p in (upstream, output, go)))
    check(type(sandbox_producer) is bool and type(creator_custody) is bool)
    check(not creator_custody or sandbox_producer)
    check(type(gpu_producer) is bool and (not gpu_producer or creator_custody))
    sandbox_files = {}
    if creator_custody:
        server = upstream / "cmd/containerd/server/server.go"
        sandbox_files["server.go"] = (server, transform_creator_server(server.read_bytes()))
        application = upstream / "internal/cri/server/container_create.go"
        application_helper = application.parent / "original_application_namespaces.go"
        check(not application_helper.exists() and not application_helper.is_symlink())
        sandbox_files.update(
            {
                "container_create.go": (
                    application,
                    transform_gpu_application(application.read_bytes())
                    if gpu_producer
                    else transform_application_namespaces(application.read_bytes()),
                ),
                "original_application_namespaces.go": (
                    application_helper,
                    (repo / "scripts/runtime-daemon/application_namespaces.go.tmpl").read_bytes(),
                ),
            }
        )
        if gpu_producer:
            for name, original, template_name in [
                (
                    "original_application_producer.go",
                    application.parent / "original_application_producer.go",
                    "application_producer.go.tmpl",
                ),
                (
                    "original_gpu_application.go",
                    repo / "packages/agent/native/ociproducer/original_gpu_application.go",
                    "gpu_application.go.tmpl",
                ),
            ]:
                check(not original.exists() and not original.is_symlink())
                sandbox_files[name] = (
                    original,
                    (repo / "scripts/runtime-daemon" / template_name).read_bytes(),
                )
    if sandbox_producer:
        controller = upstream / "internal/cri/server/podsandbox/sandbox_run.go"
        run = upstream / "internal/cri/server/sandbox_run.go"
        helper = repo / "scripts/runtime-daemon/sandbox_producer.go.tmpl"
        check(not (controller.parent / "sandbox_producer.go").exists())
        sandbox_files.update(
            {
                "sandbox_controller.go": (
                    controller,
                    transform_sandbox_controller(controller.read_bytes()),
                ),
                "sandbox_run.go": (run, transform_sandbox_run(run.read_bytes())),
                "sandbox_producer.go": (
                    controller.parent / "sandbox_producer.go",
                    helper.read_bytes(),
                ),
            }
        )  # ALL pinned inputs checked before any generation write.
    original = upstream / "core/runtime/v2/task_manager.go"
    check(upstream.name == "v2@v2.2.3")
    check(not (upstream / "core/runtime/v2/task_manager_supply.go").exists())
    body = transform(original.read_bytes())  # Pin checked BEFORE any output.
    shim_original = upstream / "core/runtime/v2/shim_manager.go"
    runc_original = upstream / "cmd/containerd-shim-runc-v2/manager/manager_linux.go"
    shim_body = transform_shim_manager(shim_original.read_bytes())
    runc_body = transform_runc_manager(runc_original.read_bytes())
    template = repo / "scripts/runtime-daemon/task_manager_supply.go.tmpl"
    bridge = template.read_bytes()
    # Separate pinned daemon build view, never the original native Go manifests.
    build_root = (
        repo / "packages/agent/native" / ("ociproducer" if sandbox_producer else "daemonport")
    )
    build_mod = (build_root / "build.mod").read_bytes()
    build_sum = (build_root / "build.sum").read_bytes()
    check(
        b"replace " not in build_mod and b"github.com/containerd/containerd/v2 v2.2.3" in build_mod
    )
    upstream_mod = upstream_sum = None
    if sandbox_producer:
        # The actual daemon imports the complete original CRI dependency graph,
        # not just the producer library. Derive a separate pinned build view;
        # never repair/tidy any original project or upstream manifest in place.
        upstream_mod = (upstream / "go.mod").read_bytes()
        upstream_sum = (upstream / "go.sum").read_bytes()
        check(sha(upstream_mod) == UPSTREAM_MOD_PIN and sha(upstream_sum) == UPSTREAM_SUM_PIN)
        check(upstream_mod.startswith(b"module github.com/containerd/containerd/v2\n"))
        build_mod = (
            upstream_mod.replace(
                b"module github.com/containerd/containerd/v2\n",
                b"module gpu-platform-runtime-native\n",
                1,
            )
            + b"\nrequire github.com/containerd/containerd/v2 v2.2.3\n"
        )
        build_sum = (
            b"\n".join(sorted(set(build_sum.splitlines() + upstream_sum.splitlines()))) + b"\n"
        )
    check(output.resolve() == output and not output.exists())
    output.mkdir(mode=0o700)
    check(stat.S_IMODE(output.stat().st_mode) == 0o700 and output.stat().st_uid == os.getuid())
    manager, supply = output / "task_manager.go", output / "task_manager_supply.go"
    shim_manager, runc_manager = output / "shim_manager.go", output / "runc_manager_linux.go"
    manager.write_bytes(body)
    supply.write_bytes(bridge)
    shim_manager.write_bytes(shim_body)
    runc_manager.write_bytes(runc_body)
    for name, (_, raw) in sandbox_files.items():
        (output / name).write_bytes(raw)
    subprocess.run(
        [
            str(go.parent / "gofmt"),
            "-w",
            str(manager),
            str(supply),
            str(shim_manager),
            str(runc_manager),
            *(str(output / name) for name in sandbox_files),
        ],
        check=True,
        capture_output=True,
    )
    replacement = {
        str(original): str(manager),
        str(upstream / "core/runtime/v2/task_manager_supply.go"): str(supply),
        str(shim_original): str(shim_manager),
        str(runc_original): str(runc_manager),
    }
    replacement.update(
        {str(original): str(output / name) for name, (original, _) in sandbox_files.items()}
    )
    (output / "overlay.json").write_text(json.dumps({"Replace": replacement}, indent=2) + "\n")
    (output / "build.mod").write_bytes(
        build_mod
        + ("\nreplace github.com/containerd/containerd/v2 => " + str(upstream) + "\n").encode()
    )
    (output / "build.sum").write_bytes(build_sum)
    manifest = {
        "profile": CREATOR_PROFILE
        if creator_custody
        else SANDBOX_PROFILE
        if sandbox_producer
        else PROFILE,
        "containerd": "v2.2.3",
        "original_task_manager_sha256": PIN,
        "original_shim_manager_sha256": SHIM_MANAGER_PIN,
        "original_runc_manager_sha256": RUNC_MANAGER_PIN,
        "transformed_shim_manager_sha256": sha(shim_manager.read_bytes()),
        "transformed_runc_manager_sha256": sha(runc_manager.read_bytes()),
        "transformed_task_manager_sha256": sha(manager.read_bytes()),
        "original_bridge_template_sha256": sha(bridge),
        "bridge_sha256": sha(supply.read_bytes()),
        "overlay_sha256": sha((output / "overlay.json").read_bytes()),
        "source_build_mod_sha256": sha(build_mod),
        "source_build_sum_sha256": sha(build_sum),
        "generated_build_mod_sha256": sha((output / "build.mod").read_bytes()),
        "generated_build_sum_sha256": sha((output / "build.sum").read_bytes()),
        "source_required_before_dedicated_runtime_Create": True,
        "plugin_initialization_installs_fixed_root_pinned_LocalSource": True,
        "source_root": "/var/lib/gpu-platform/runtime-custody/daemon-supply",
        "installer_enrolled_members_still_required": True,
        "paired_daemon_and_shim_must_use_same_overlay": True,
        "dedicated_GPU_app_does_not_reuse_sandbox_bootstrap_address": True,
        "dedicated_GPU_shim_groups_by_actual_CID_not_OCI_annotation": True,
        "sandbox_pause_not_approved_by_GPU_source": True,
        "original_store_role_selects_independent_CPU_sandbox_source": True,
        "CPU_sandbox_requires_explicit_installer_role_and_pinned_transport": True,
        "CPU_sandbox_provider_auto_installed": False,
        "begin_before_original_NewBundle": True,
        "publish_after_System_activation_shim_start_features_before_Task_Create": True,
        "dedicated_runtime_uncertainty_retains_original_bundle_mounts_shim": True,
        "dedicated_runtime_version_downgrade_retry": False,
        "other_runtimes_changed": False,
        "module_cache_running_daemon_node_or_credentials_modified": False,
        "source_is_allocation_fence_or_physical_release": False,
        "actual_installation_or_GPU_accepted": False,
    }
    if sandbox_producer:
        manifest.update(
            original_upstream_mod_sha256=sha(upstream_mod),
            original_upstream_sum_sha256=sha(upstream_sum),
            complete_pinned_original_CRI_dependency_view=True,
            original_sandbox_controller_sha256=SANDBOX_CONTROLLER_PIN,
            original_sandbox_run_sha256=SANDBOX_RUN_PIN,
            original_sandbox_producer_template_sha256=sha(sandbox_files["sandbox_producer.go"][1]),
            transformed_sandbox_controller_sha256=sha(
                (output / "sandbox_controller.go").read_bytes()
            ),
            transformed_sandbox_run_sha256=sha((output / "sandbox_run.go").read_bytes()),
            sandbox_producer_sha256=sha((output / "sandbox_producer.go").read_bytes()),
            explicit_original_CPU_pre_store_CRI_producer=True,
            member_reference_from_same_installed_record_not_user_annotation=True,
            original_image_program_and_CNI_match_before_snapshot_store=True,
            dedicated_failure_retains_original_outer_CNI_lease_name_metadata=True,
            actual_CRI_or_sole_creator_installation_accepted=False,
        )
    if creator_custody:
        manifest.update(
            original_server_sha256=SERVER_PIN,
            transformed_server_sha256=sha((output / "server.go").read_bytes()),
            original_application_sha256=APPLICATION_PIN,
            transformed_application_sha256=sha((output / "container_create.go").read_bytes()),
            application_namespaces_sha256=sha(
                (output / "original_application_namespaces.go").read_bytes()
            ),
            original_application_namespaces_template_sha256=sha(
                sandbox_files["original_application_namespaces.go"][1]
            ),
            creator_source_sha256=sha(
                (repo / "packages/agent/native/creatorport/custody_linux.go").read_bytes()
            ),
            inherited_original_creator_pidfd_required=True,
            same_UID_foreign_creator_denied=True,
            original_CRI_in_memory_services_unchanged=True,
            GRPC_and_TTRPC_unix_ingress_guarded=True,
            TCP_debug_metrics_ingress_disabled=True,
            creator_exit_is_physical_release_or_fence=False,
            new_journal_key_or_accountant=False,
        )
    if gpu_producer:
        manifest.update(
            application_producer_sha256=sha(
                (output / "original_application_producer.go").read_bytes()
            ),
            gpu_application_sha256=sha((output / "original_gpu_application.go").read_bytes()),
            original_application_producer_template_sha256=sha(
                sandbox_files["original_application_producer.go"][1]
            ),
            original_gpu_application_template_sha256=sha(
                sandbox_files["original_gpu_application.go"][1]
            ),
            original_GPU_pre_store_consumer=True,
        )
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest


def transform_gpu_application(raw):
    """Exact original Create wire -> pinned producer -> NRI check -> snapshot/store.

    Ordinary runtimes and prior immutable v5 builds keep their old path. Failed
    dedicated attempts retain original names, IO, directories, stores and GC
    lease; no expiry, retry, default CDI generation or spec repair is added.
    """
    source = transform_application_namespaces(raw).decode()

    def replace(old, new):
        nonlocal source
        check(source.count(old) == 1)
        source = source.replace(old, new)

    replace('\tlog.G(ctx).Debugf("Container config %+v", config)\n', "")
    marker = "\t// Generate unique id and name for the container and reserve the name."
    replace(
        marker,
        """\toriginalRuntime, err := c.getPodSandboxRuntime(sandboxID)
\tif err != nil { return nil, err }
\toriginalGPUAttempt := originalRuntime.Type == "io.containerd.gpu-platform.v1"
\toriginalGPUWire, err := originalGPUCreateWire(originalGPUAttempt, r)
\tif err != nil { return nil, err }
\tif !originalGPUAttempt { log.G(ctx).Debugf("Container config %+v", config) }
"""
        + marker,
    )
    replace(
        "if checkpointImage {",
        "if checkpointImage && originalGPUAttempt { return nil, originalGPUApplicationRetained }\n\tif checkpointImage {",
    )
    replace(
        "\t\t\tcontainerID:           id,",
        "\t\t\toriginalGPUWire: originalGPUWire,\n\t\t\toriginalGPUImage: &image.ImageSpec,\n\t\t\tcontainerID:           id,",
    )
    replace(
        "type createContainerRequest struct {",
        "type createContainerRequest struct {\n\toriginalGPUWire []byte\n\toriginalGPUImage *imagespec.Image",
    )
    # Retain the same reserved name on dedicated uncertainty, including an
    # enrollment failure before the application callback has returned.
    replace(
        "// Release the name if the function returns with an error.\n\t\tif retErr != nil {",
        "// Release ordinary-runtime names only.\n\t\tif retErr != nil && !originalGPUAttempt {",
    )
    marker = "\t// Create container root directory."
    replace(
        marker,
        """\toriginalRuntimeName, originalRuntimeOptions, originalErr := c.runtimeInfo(r.ctx, r.sandboxID)
\tif originalErr != nil { return "", originalErr }
\toriginalGPUOCI, originalErr := c.originalGPUApplication(r.ctx, r, originalRuntimeName, originalRuntimeOptions)
\tif originalErr != nil { return "", originalErr }
\tif originalGPUOCI != nil {
\t\tdefer originalGPUOCI.Close() // Metadata FD only, never resources/return.
\t\tleaseCtx, releaseLease, err := originalGPUStoreLease(r.ctx, c.client, r.containerID)
\t\tif err != nil { return "", err }
\t\tr.ctx = leaseCtx
\t\tdefer func() {
\t\t\tif retErr == nil {
\t\t\t\tctx, cancel := util.DeferContext(); defer cancel()
\t\t\t\tif err := releaseLease(ctx); err != nil { retErr = errors.Join(originalGPUApplicationRetained, err) }
\t\t\t} else { retErr = errors.Join(originalGPUApplicationRetained, retErr) }
\t\t}()
\t}
"""
        + marker,
    )
    begin = source.index("func (c *criService) createContainer(")
    end = source.index("// volumeMounts sets up", begin)
    body = source[begin:end]
    check(body.count("if retErr != nil {") == 7)
    body = body.replace("if retErr != nil {", "if retErr != nil && originalGPUOCI == nil {")
    source = source[:begin] + body + source[end:]
    replace(
        "err = c.mutateMounts(r.ctx, r.containerConfig.GetMounts(), c.RuntimeSnapshotter(r.ctx, ociRuntime), r.sandboxID, platform)",
        "if originalGPUOCI == nil {\n\terr = c.mutateMounts(r.ctx, r.containerConfig.GetMounts(), c.RuntimeSnapshotter(r.ctx, ociRuntime), r.sandboxID, platform)\n\t}",
    )
    replace(
        "if !c.config.IgnoreImageDefinedVolumes {",
        "if originalGPUOCI == nil && !c.config.IgnoreImageDefinedVolumes {",
    )
    start = source.index("\tspec, err := c.buildContainerSpec(")
    end = source.index("\n\tr.meta.ProcessLabel", start)
    old = source[start:end]
    replace(
        old,
        "\tvar spec *runtimespec.Spec\n\tif originalGPUOCI != nil { spec, err = originalGPUOCI.Spec() } else {\n"
        + old.replace("spec, err :=", "spec, err =")
        + '\n\t}\n\tif err != nil { return "", err }\n',
    )
    replace(
        'if err := modifyProcessLabel(ociRuntime.Type, spec); err != nil {\n\t\treturn "", err\n\t}',
        'if originalGPUOCI == nil {\n\t\tif err := modifyProcessLabel(ociRuntime.Type, spec); err != nil { return "", err }\n\t}',
    )
    # Dedicated input is already independently authored; platform defaults/CDI
    # must not be applied to it, nor logged with resolved Secret values.
    replace(
        'log.G(r.ctx).Debugf("Container %q spec: %#+v", r.containerID, spew.NewFormatter(spec))',
        'if originalGPUOCI == nil { log.G(r.ctx).Debugf("Container %q spec: %#+v", r.containerID, spew.NewFormatter(spec)) }',
    )
    replace(
        "specOpts, err := c.platformSpecOpts(platform, r.containerConfig, r.imageConfig)",
        "var specOpts []oci.SpecOpts\n\tif originalGPUOCI == nil { specOpts, err = c.platformSpecOpts(platform, r.containerConfig, r.imageConfig) }",
    )
    replace("\t\tcontainerd.WithSpec(spec, specOpts...),\n", "")
    replace(
        "\topts = append(opts,\n\t\tcontainerd.WithRuntime(runtimeName, runtimeOption),",
        "\tif originalGPUOCI == nil { opts = append(opts, containerd.WithSpec(spec, specOpts...)) }\n\topts = append(opts,\n\t\tcontainerd.WithRuntime(runtimeName, runtimeOption),",
    )
    marker = "\topts = append(opts, c.nri.WithContainerAdjustment())"
    replace(
        marker,
        """\tif originalGPUOCI != nil {
\t\t// Move snapshot/volume effects AFTER the original spec and NRI/current
\t\t// checks, not merely before ContainerService.Create.
\t\tsnapshotOpts := append([]containerd.NewContainerOpts(nil), opts[:1]...)
\t\tsnapshotOpts = append(snapshotOpts, opts[1])
\t\topts = opts[2:]
\t\topts = append(opts, originalGPUOCI.Install(), c.nri.WithContainerAdjustment(), originalGPUOCI.Verify())
\t\topts = append(opts, snapshotOpts...)
\t}
\tif originalGPUOCI == nil { opts = append(opts, c.nri.WithContainerAdjustment()) } else { opts = append(opts, originalGPUOCI.Verify()) }""",
    )
    return source.encode()


def transform_application_namespaces(raw):
    """Original producer opts, never incoming OCI rewrite or native approval.

    Only the dedicated original runtime uses private IPC/UTS and its original
    sandbox CNI path. Ordinary runtime options remain exactly upstream.
    """
    check(type(raw) is bytes and sha(raw) == APPLICATION_PIN)
    marker = "\treturn c.runtimeSpec(id, platform, ociRuntime.BaseRuntimeSpec, specOpts...)"
    source = raw.decode()
    check(source.count(marker) == 1)
    return source.replace(
        marker,
        """\toriginalNamespaces, err := originalApplicationNamespaces(ociRuntime.Type, platform.OS, netNSPath, config, sandboxConfig)
\tif err != nil { return nil, err }
\tspecOpts = append(specOpts, originalNamespaces...)
"""
        + marker,
    ).encode()


def transform_sandbox_controller(raw):
    check(type(raw) is bytes and sha(raw) == SANDBOX_CONTROLLER_PIN)
    source = raw.decode()
    marker = '\tlabels["oci_runtime_type"] = ociRuntime.Type\n'
    check(source.count(marker) == 1)
    source = source.replace(
        marker,
        marker
        + """
	// Independently installed original CPU policy, before directory/snapshot/store effects.
	originalSandboxOCI, err := originalSandboxSpec(ctx, ociRuntime.Type, id, config.GetMetadata().GetUid(), podSandbox.Runtime.Options, image.ImageSpec, metadata.NetNSPath, c.client.SandboxStore(), containerdImage.Target(), image.ID)
	if err != nil { return cin, err }
	defer func() {
		if retErr != nil && originalSandboxOCI != nil {
			retErr = errors.Join(retErr, CleanupErr{errors.New("RuntimeOriginalSandboxRetained")})
		}
	}()
""",
    )
    marker = "\t\tcontainerd.WithSpec(spec, specOpts...),\n"
    check(source.count(marker) == 1)
    source = source.replace(marker, "")
    marker = "\t\tcontainerd.WithContainerLabels(sandboxLabels),"
    check(source.count(marker) == 1)
    source = source.replace(
        marker,
        """	}
	if originalSandboxOCI == nil { opts = append(opts, containerd.WithSpec(spec, specOpts...)) }
	opts = append(opts,
"""
        + marker,
    )
    marker = "\t\tcontainerd.WithRuntime(ociRuntime.Type, podSandbox.Runtime.Options),\n\t}\n"
    check(source.count(marker) == 1)
    source = source.replace(
        marker,
        """		containerd.WithRuntime(ociRuntime.Type, podSandbox.Runtime.Options),
	)
	if originalSandboxOCI != nil { opts = append(opts, originalSandboxOCI) }
""",
    )
    marker = "if retErr != nil && cleanupErr == nil {"
    check(source.count(marker) == 5)
    source = source.replace(marker, marker[:-1] + "&& originalSandboxOCI == nil {")
    marker = '\tlog.G(ctx).WithField("podsandboxid", id).Debugf("sandbox container spec: %#+v", spew.NewFormatter(spec))'
    check(source.count(marker) == 1)
    return source.replace(marker, "\tif originalSandboxOCI == nil {\n" + marker + "\n\t}").encode()


def transform_sandbox_run(raw):
    check(type(raw) is bytes and sha(raw) == SANDBOX_RUN_PIN)
    source = raw.decode()
    marker = "\tvar cleanupErr error\n"
    check(source.count(marker) == 1)
    source = source.replace(marker, marker + "\toriginalSandboxAttempt := false\n")
    marker = "\tsandboxInfo.Runtime.Name = ociRuntime.Type\n"
    check(source.count(marker) == 1)
    source = source.replace(
        marker,
        '\toriginalSandboxAttempt = ociRuntime.Type == "io.containerd.gpu-platform.v1"\n' + marker,
    )
    marker = "if retErr != nil && cleanupErr == nil {"
    check(source.count(marker) == 4)
    source = source.replace(marker, marker[:-1] + "&& !originalSandboxAttempt {")
    marker = "if retErr != nil {"
    check(source.count(marker) == 2)
    source = source.replace(marker, "if retErr != nil && !originalSandboxAttempt {")
    marker = "\t// XXX: What we really want here is to call controller.Platform()"
    check(source.count(marker) == 1)
    source = source.replace(
        marker,
        """	// Retain uncertainty in the ORIGINAL CRI store, not a second authority journal.
	// Installed current/journal recovery owns cleanup; no timeout/default replay.
	defer func() {
		if retErr != nil && originalSandboxAttempt && cleanupErr == nil {
			cleanupErr = errors.New("RuntimeOriginalSandboxRetained")
			_ = sandbox.Status.Update(func(status sandboxstore.Status) (sandboxstore.Status, error) {
				status.State = sandboxstore.StateUnknown
				return status, nil
			})
		}
	}()

"""
        + marker,
    )
    return source.encode()


def transform_shim_manager(raw):
    """Only the dedicated GPU runtime gets a CID-owned original shim.

    Preserve SandboxID in the original CreateOpts/store/OCI. Do not edit it to
    trick the manager; skip ONLY endpoint reuse for the dedicated runtime whose
    original TaskManager already requires its same current enrolled source.
    Ordinary runtimes' original sandbox bootstrap/Address path stays intact.
    """
    check(type(raw) is bytes and sha(raw) == SHIM_MANAGER_PIN)
    source = raw.decode()
    old = "shouldInvokeShimBinary := false"
    check(source.count(old) == 1)
    source = source.replace(
        old, 'shouldInvokeShimBinary := opts.Runtime == "io.containerd.gpu-platform.v1"'
    )
    old = 'if opts.SandboxID != "" {'
    check(source.count(old) == 1)
    return source.replace(
        old, 'if opts.SandboxID != "" && opts.Runtime != "io.containerd.gpu-platform.v1" {'
    ).encode()


def transform_runc_manager(raw):
    """Original shim startup uses the actual CID for dedicated GPU applications.

    A CRI sandbox-id or caller-selected runc group annotation must not undo the
    daemon's separate endpoint selection. Keep original grouping for all other
    runtimes. No source/member/positive authority/OCI rewrite is introduced.
    """
    check(type(raw) is bytes and sha(raw) == RUNC_MANAGER_PIN)
    source = raw.decode()
    old = "func (manager) Start(ctx context.Context, id string, opts shim.StartOpts)"
    check(source.count(old) == 1)
    source = source.replace(
        old, "func (m manager) Start(ctx context.Context, id string, opts shim.StartOpts)"
    )
    old = """	grouping := id
	spec, err := readSpec()
	if err != nil {
		return params, err
	}
	for _, group := range groupLabels {
		if groupID, ok := spec.Annotations[group]; ok {
			grouping = groupID
			break
		}
	}"""
    check(source.count(old) == 1)
    source = source.replace(
        old,
        """	spec, err := readSpec()
	if err != nil {
		return params, err
	}
	grouping := originalRuntimeGrouping(m.name, id, spec.Annotations)""",
    )
    return (
        source
        + """
// Original runtime grouping only, not member/allocation/fence permission.
func originalRuntimeGrouping(runtimeName, id string, annotations map[string]string) string {
	if runtimeName == "io.containerd.gpu-platform.v1" {
		return id
	}
	for _, group := range groupLabels {
		if groupID, ok := annotations[group]; ok {
			return groupID
		}
	}
	return id
}
"""
    ).encode()


def frontend_inventory(repo, *, whole=False):
    """Fixed current Python/Go inputs for the SAME release, not approval/grants."""
    repo = Path(repo)
    native_root = repo / "packages/agent/native"
    check(native_root.is_dir() and not native_root.is_symlink())
    native = {}
    for path in sorted(native_root.rglob("*")):
        if path.suffix != ".go" and path.name not in {"go.mod", "go.sum", "build.mod", "build.sum"}:
            continue
        if path.name.endswith("_test.go"):
            continue
        check(path.is_file() and not path.is_symlink() and path.resolve() == path)
        native[path.relative_to(repo).as_posix()] = sha(path.read_bytes())
    check("packages/agent/native/internal/kubeletbridge/main.go" in native)
    check(type(whole) is bool)
    if whole:
        try:
            inputs = {"native_sha256": native, "package_payload_sha256": source_payload(repo)}
            whole_frontend_inputs(inputs)
        except ValueError:
            raise OverlayError() from None
        return inputs
    agents = list((repo / "packages").glob("*/src/gpu_platform_agent"))
    check(len(agents) == 1 and not agents[0].is_symlink())
    python = {}
    for name in FRONTEND_MODULES:
        path = agents[0].parent / name
        check(path.is_file() and not path.is_symlink() and path.resolve() == path)
        python[name] = sha(path.read_bytes())
    return {"native_sha256": native, "python_sha256": python}


def build_pair(root, go, architecture, *, kubelet_frontend=False, whole_frontend=False):
    """Build an immutable offline daemon/shim PAIR from the same generated view.

    Compilation artifact metadata, NOT node install, serve, runtime permission,
    signed bootstrap, allocation/fence or GPU acceptance. Failed/partial files
    are retained; a retry uses a NEW generated output, never overwrites them.
    """
    root, go = Path(root), Path(go)
    check(root.is_absolute() and root.resolve() == root and go.is_absolute())
    check(architecture in {"amd64", "arm64"})
    check(type(kubelet_frontend) is bool)
    check(type(whole_frontend) is bool and (not whole_frontend or kubelet_frontend))
    check(root.stat().st_uid == os.getuid() and stat.S_IMODE(root.stat().st_mode) == 0o700)
    manifest = json.loads((root / "manifest.json").read_bytes())
    check(
        manifest["profile"] in {PROFILE, SANDBOX_PROFILE, CREATOR_PROFILE}
        and manifest["paired_daemon_and_shim_must_use_same_overlay"] is True
    )
    fields = {
        "overlay.json": "overlay_sha256",
        "build.mod": "generated_build_mod_sha256",
        "build.sum": "generated_build_sum_sha256",
        "task_manager.go": "transformed_task_manager_sha256",
        "task_manager_supply.go": "bridge_sha256",
        "shim_manager.go": "transformed_shim_manager_sha256",
        "runc_manager_linux.go": "transformed_runc_manager_sha256",
    }
    if manifest["profile"] in {SANDBOX_PROFILE, CREATOR_PROFILE}:
        fields.update(
            {
                "sandbox_controller.go": "transformed_sandbox_controller_sha256",
                "sandbox_run.go": "transformed_sandbox_run_sha256",
                "sandbox_producer.go": "sandbox_producer_sha256",
            }
        )
    if manifest["profile"] == CREATOR_PROFILE:
        fields["server.go"] = "transformed_server_sha256"
        # Prior immutable overlays stay readable. A new paired extension must
        # be complete and checked BEFORE any compilation; no mixed generation.
        application_fields = {
            "container_create.go": "transformed_application_sha256",
            "original_application_namespaces.go": "application_namespaces_sha256",
        }
        extension = {
            *application_fields.values(),
            "original_application_sha256",
            "original_application_namespaces_template_sha256",
        }
        present = [key in manifest for key in extension]
        check(all(present) or not any(present))
        if all(present):
            check(manifest.get("original_application_sha256") == APPLICATION_PIN)
            fields.update(application_fields)
        else:
            check(not any((root / name).exists() for name in application_fields))
        gpu_fields = {
            "original_application_producer.go": "application_producer_sha256",
            "original_gpu_application.go": "gpu_application_sha256",
        }
        gpu_extension = {
            *gpu_fields.values(),
            "original_application_producer_template_sha256",
            "original_gpu_application_template_sha256",
            "original_GPU_pre_store_consumer",
        }
        gpu_present = [key in manifest for key in gpu_extension]
        check(all(gpu_present) or not any(gpu_present))
        if all(gpu_present):
            check(all(present) and manifest["original_GPU_pre_store_consumer"] is True)
            fields.update(gpu_fields)
        else:
            check(not any((root / name).exists() for name in gpu_fields))
            if (root / "container_create.go").exists():
                check(b"originalGPUApplication(" not in (root / "container_create.go").read_bytes())
    inputs = {name: sha((root / name).read_bytes()) for name in fields}
    check(all(inputs[name] == manifest[key] for name, key in fields.items()))
    manifest_raw = (root / "manifest.json").read_bytes()
    outputs = {
        "containerd": "github.com/containerd/containerd/v2/cmd/containerd",
        "containerd-shim-gpu-platform-v1": "./cmd/containerd-shim-gpu-platform-v1",
    }
    repo = Path(__file__).resolve().parents[1]
    frontend_inputs = None
    if kubelet_frontend:
        check(manifest["profile"] == CREATOR_PROFILE)
        frontend_inputs = (
            frontend_inventory(repo, whole=True) if whole_frontend else frontend_inventory(repo)
        )
        outputs[FRONTEND_BINARY] = "./internal/kubeletbridge"
    report = root / ("pair-linux-" + architecture + ".json")
    artifacts = {name: root / (name + "-linux-" + architecture) for name in outputs}
    check(
        not report.exists()
        and all(not p.exists() and not p.is_symlink() for p in artifacts.values())
    )
    if kubelet_frontend:
        # One original attempt per architecture; preserve a failed/partial
        # capsule rather than allow another compiler to overwrite its ELF.
        try:
            fd = os.open(
                root / ("kubelet-build-" + architecture + ".lock"),
                os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
                0o600,
            )
        except OSError:
            raise OverlayError() from None
        os.close(fd)
    env = dict(
        os.environ,
        GOPROXY="off",
        GOSUMDB="off",
        GOTOOLCHAIN="local",
        CGO_ENABLED="0",
        GOOS="linux",
        GOARCH=architecture,
    )

    def fixed():
        check((root / "manifest.json").read_bytes() == manifest_raw)
        check(all(sha((root / n).read_bytes()) == h for n, h in inputs.items()))
        if frontend_inputs is not None:
            current = (
                frontend_inventory(repo, whole=True) if whole_frontend else frontend_inventory(repo)
            )
            check(current == frontend_inputs)
        if manifest["profile"] == CREATOR_PROFILE:
            check(
                sha((repo / "packages/agent/native/creatorport/custody_linux.go").read_bytes())
                == manifest["creator_source_sha256"]
            )

    result = []
    for name, target in outputs.items():
        fixed()
        path = artifacts[name]
        subprocess.run(
            [
                str(go),
                "build",
                "-p=4",
                "-mod=readonly",
                "-modfile=" + str(root / "build.mod"),
                "-overlay=" + str(root / "overlay.json"),
                "-buildvcs=false",
                "-trimpath",
                "-ldflags=-s -w",
                "-o",
                str(path),
                target,
            ],
            cwd=repo / "packages/agent/native",
            env=env,
            check=True,
            capture_output=True,
        )
        fixed()
        check(path.is_file() and not path.is_symlink() and path.stat().st_size > 0)
        if kubelet_frontend:
            frontend_elf(path.read_bytes(), architecture)
        path.chmod(0o755)
        result.append(
            {
                "name": name,
                "architecture": architecture,
                "bytes": path.stat().st_size,
                "sha256": sha(path.read_bytes()),
            }
        )
    fixed()
    value = {
        "profile": WHOLE_PAIR_PROFILE
        if whole_frontend
        else "gpu-platform-original-runtime-build-pair/v2"
        if kubelet_frontend
        else "gpu-platform-original-runtime-build-pair/v1",
        "os": "linux",
        "architecture": architecture,
        "overlay_manifest_sha256": sha(manifest_raw),
        "input_files_sha256": inputs,
        "artifacts": result,
        "offline_same_overlay_build": True,
        "actual_installation_or_GPU_accepted": False,
    }
    if frontend_inputs is not None:
        value["kubelet_frontend_inputs_sha256"] = frontend_inputs
    with report.open("x") as file:
        file.write(json.dumps(value, indent=2) + "\n")
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--go", type=Path, required=True)
    parser.add_argument("--build-architecture", choices=["amd64", "arm64"], nargs="+")
    parser.add_argument("--original-sandbox-producer", action="store_true")
    parser.add_argument("--original-creator-custody", action="store_true")
    parser.add_argument("--original-gpu-producer", action="store_true")
    parser.add_argument("--kubelet-frontend", action="store_true")
    parser.add_argument("--whole-frontend", action="store_true")
    args = parser.parse_args()
    try:
        check(not args.whole_frontend or args.kubelet_frontend)
        check(
            not args.kubelet_frontend or (args.build_architecture and args.original_creator_custody)
        )
        if args.build_architecture:
            check(len(set(args.build_architecture)) == len(args.build_architecture))
        manifest = generate(
            args.upstream,
            args.output,
            args.go,
            sandbox_producer=args.original_sandbox_producer,
            creator_custody=args.original_creator_custody,
            gpu_producer=args.original_gpu_producer,
        )
        if args.build_architecture:
            for architecture in args.build_architecture:
                build_pair(
                    args.output,
                    args.go,
                    architecture,
                    kubelet_frontend=args.kubelet_frontend,
                    whole_frontend=args.whole_frontend,
                )
    except Exception:
        raise SystemExit("RuntimeDaemonOverlayRejected") from None
    print(json.dumps(manifest))


if __name__ == "__main__":
    main()
