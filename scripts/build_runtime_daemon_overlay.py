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
PROFILE = "gpu-platform-original-daemon-supply-overlay/v1"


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
    manager.write_bytes(body)
    supply.write_bytes(bridge)
    subprocess.run(
        [str(go.parent / "gofmt"), "-w", str(manager), str(supply)], check=True, capture_output=True
    )
    replacement = {
        str(original): str(manager),
        str(upstream / "core/runtime/v2/task_manager_supply.go"): str(supply),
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--go", type=Path, required=True)
    args = parser.parse_args()
    try:
        manifest = generate(args.upstream, args.output, args.go)
    except Exception:
        raise SystemExit("RuntimeDaemonOverlayRejected") from None
    print(json.dumps(manifest))


if __name__ == "__main__":
    main()
