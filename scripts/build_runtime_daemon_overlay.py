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
from pathlib import Path

PIN = "487e2f78b4ae51b0163f35e48d006e7a889b4a6d3ea86e1bcf8530b5a25a3f35"
SHIM_MANAGER_PIN = "433afde961e2962a2d6591c732d9007db6f212596bd2bf87eca652898152496e"
RUNC_MANAGER_PIN = "1ab35edc7838f4eb4b7f1f5883fd59bb01ed84a88b05719f915812f185416b15"
PROFILE = "gpu-platform-original-daemon-supply-overlay/v3"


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


def generate(upstream, output, go, *, project_root=None):
    repo = Path(project_root) if project_root else Path(__file__).resolve().parents[1]
    upstream, output, go = Path(upstream), Path(output), Path(go)
    check(all(p.is_absolute() for p in (upstream, output, go)))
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
    build_root = repo / "packages/agent/native/daemonport"
    build_mod = (build_root / "build.mod").read_bytes()
    build_sum = (build_root / "build.sum").read_bytes()
    check(
        b"replace " not in build_mod and b"github.com/containerd/containerd/v2 v2.2.3" in build_mod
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
    subprocess.run(
        [
            str(go.parent / "gofmt"),
            "-w",
            str(manager),
            str(supply),
            str(shim_manager),
            str(runc_manager),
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
    (output / "overlay.json").write_text(json.dumps({"Replace": replacement}, indent=2) + "\n")
    (output / "build.mod").write_bytes(
        build_mod
        + ("\nreplace github.com/containerd/containerd/v2 => " + str(upstream) + "\n").encode()
    )
    (output / "build.sum").write_bytes(build_sum)
    manifest = {
        "profile": PROFILE,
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
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest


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


def build_pair(root, go, architecture):
    """Build an immutable offline daemon/shim PAIR from the same generated view.

    Compilation artifact metadata, NOT node install, serve, runtime permission,
    signed bootstrap, allocation/fence or GPU acceptance. Failed/partial files
    are retained; a retry uses a NEW generated output, never overwrites them.
    """
    root, go = Path(root), Path(go)
    check(root.is_absolute() and root.resolve() == root and go.is_absolute())
    check(architecture in {"amd64", "arm64"})
    check(root.stat().st_uid == os.getuid() and stat.S_IMODE(root.stat().st_mode) == 0o700)
    manifest = json.loads((root / "manifest.json").read_bytes())
    check(
        manifest["profile"] == PROFILE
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
    inputs = {name: sha((root / name).read_bytes()) for name in fields}
    check(all(inputs[name] == manifest[key] for name, key in fields.items()))
    manifest_raw = (root / "manifest.json").read_bytes()
    outputs = {
        "containerd": "github.com/containerd/containerd/v2/cmd/containerd",
        "containerd-shim-gpu-platform-v1": "./cmd/containerd-shim-gpu-platform-v1",
    }
    report = root / ("pair-linux-" + architecture + ".json")
    artifacts = {name: root / (name + "-linux-" + architecture) for name in outputs}
    check(
        not report.exists()
        and all(not p.exists() and not p.is_symlink() for p in artifacts.values())
    )
    repo = Path(__file__).resolve().parents[1]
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
        "profile": "gpu-platform-original-runtime-build-pair/v1",
        "os": "linux",
        "architecture": architecture,
        "overlay_manifest_sha256": sha(manifest_raw),
        "input_files_sha256": inputs,
        "artifacts": result,
        "offline_same_overlay_build": True,
        "actual_installation_or_GPU_accepted": False,
    }
    with report.open("x") as file:
        file.write(json.dumps(value, indent=2) + "\n")
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--go", type=Path, required=True)
    parser.add_argument("--build-architecture", choices=["amd64", "arm64"], nargs="+")
    args = parser.parse_args()
    try:
        if args.build_architecture:
            check(len(set(args.build_architecture)) == len(args.build_architecture))
        manifest = generate(args.upstream, args.output, args.go)
        if args.build_architecture:
            for architecture in args.build_architecture:
                build_pair(args.output, args.go, architecture)
    except Exception:
        raise SystemExit("RuntimeDaemonOverlayRejected") from None
    print(json.dumps(manifest))


if __name__ == "__main__":
    main()
