"""Official CLI commands: ``gpuctl cluster preflight`` and ``gpuctl cluster bootstrap``."""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Annotated, Any

import typer

from gpu_platform_cli.cluster_preflight import render_bootstrap_values, run_preflight
from gpu_platform_cli.cluster_secrets import ensure_day0_secrets


def _default_chart_path() -> Path:
    here = Path(__file__).resolve()
    for parent in here.parents:
        candidate = parent / "deploy/gpu-platform"
        if (candidate / "Chart.yaml").is_file():
            return candidate
    return Path("deploy/gpu-platform")


def _resolve_helm(explicit: str | None) -> str:
    if explicit:
        return explicit
    found = shutil.which("helm")
    if found:
        return found
    raise FileNotFoundError("helm binary not found on PATH; pass --helm /path/to/helm")


def run_bootstrap(
    *,
    kubeconfig: Path,
    context: str | None,
    namespace: str,
    release: str,
    chart: Path,
    helm_bin: str,
    image_repository: str,
    image_tag: str,
    image_digest: str,
    image_pull_policy: str,
    image_pull_secrets: list[str],
    storage_class: str | None,
    oidc_issuer_url: str,
    external_dsn_secret: str,
    apply: bool,
    allow_unready: bool,
    init_secrets: bool = False,
    release_manifest: Path | None = None,
) -> dict[str, Any]:
    """Run preflight, synthesize cluster values, and execute Helm dry-run or install."""
    preflight = run_preflight(kubeconfig, context=context)
    if not preflight["ready"] and not allow_unready:
        return {
            "contract": "gpu-platform-cluster-bootstrap/v1",
            "applied": False,
            "dry_run": not apply,
            "blocked_by_preflight": True,
            "preflight": preflight,
        }
    secret_summary: dict[str, Any] | None = None
    if init_secrets:
        if release_manifest is None:
            raise ValueError("--init-secrets requires --release-manifest /path/to/release.json")
        secret_summary = ensure_day0_secrets(
            kubeconfig=kubeconfig,
            context=context,
            namespace=namespace,
            release=release,
            preflight=preflight,
            release_manifest_raw=release_manifest.read_bytes(),
            oidc_issuer_url=oidc_issuer_url,
            apply=apply,
        )
    values = render_bootstrap_values(
        preflight,
        image_repository=image_repository,
        image_tag=image_tag,
        image_digest=image_digest,
        image_pull_policy=image_pull_policy,
        image_pull_secrets=image_pull_secrets,
        storage_class=storage_class,
        oidc_issuer_url=oidc_issuer_url,
        external_dsn_secret=external_dsn_secret,
    )
    with tempfile.TemporaryDirectory(prefix="gp-bootstrap-") as tmp:
        values_file = Path(tmp) / "values.json"
        values_file.write_text(json.dumps(values, indent=2) + "\n")
        cmd = [
            helm_bin,
            "upgrade",
            "--install",
            release,
            str(chart),
            "--namespace",
            namespace,
            "--create-namespace",
            "--kubeconfig",
            str(kubeconfig),
            "-f",
            str(values_file),
        ]
        if context:
            cmd.extend(["--kube-context", context])
        if not apply:
            cmd.append("--dry-run")
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            raise RuntimeError(f"helm failed (rc={proc.returncode}): {proc.stderr.strip()}")
    rendered_docs = [
        line.strip() for line in proc.stdout.splitlines() if line.startswith(("kind:", "  name:"))
    ]
    out = {
        "contract": "gpu-platform-cluster-bootstrap/v1",
        "applied": apply,
        "dry_run": not apply,
        "blocked_by_preflight": False,
        "release": release,
        "namespace": namespace,
        "chart": str(chart),
        "preflight": preflight,
        "values": values,
        "helm_summary_lines": rendered_docs[:40],
    }
    if secret_summary is not None:
        out["secrets"] = secret_summary
    return out


def _parse_fleet_target(spec: str) -> tuple[Path, str | None]:
    if "::" in spec:
        path_part, ctx_part = spec.split("::", 1)
        return Path(path_part), ctx_part.strip() or None
    return Path(spec), None


def aggregate_fleet(targets: list[tuple[Path, str | None]]) -> dict[str, Any]:
    """Run read-only preflight across multiple clusters and aggregate fleet GPU capacity."""
    clusters: list[dict[str, Any]] = []
    total_gpus = 0
    ready_gpus = 0
    ready_count = 0
    best: dict[str, Any] | None = None

    for kubeconfig, context in targets:
        label = f"{kubeconfig.name}:{context}" if context else str(kubeconfig)
        try:
            report = run_preflight(kubeconfig, context=context)
            detected = report.get("detected") or {}
            gpus = int(detected.get("total_gpus", report.get("total_gpus", 0)))
            is_ready = bool(report.get("ready"))
            entry: dict[str, Any] = {
                "cluster": label,
                "context": context or "default",
                "ready": is_ready,
                "kubernetes_version": report.get("kubernetes_version", ""),
                "total_gpus": gpus,
                "gpu_nodes": len(detected.get("gpu_nodes") or []),
                "cri_socket": detected.get("cri_socket", ""),
                "default_storage_class": detected.get("default_storage_class", ""),
                "missing_count": len(report.get("missing_prerequisites") or []),
            }
            total_gpus += gpus
            if is_ready:
                ready_count += 1
                ready_gpus += gpus
                if best is None or gpus > int(best["total_gpus"]):
                    best = entry
            clusters.append(entry)
        except Exception as exc:
            clusters.append(
                {
                    "cluster": label,
                    "context": context or "default",
                    "ready": False,
                    "kubernetes_version": "",
                    "total_gpus": 0,
                    "gpu_nodes": 0,
                    "cri_socket": "",
                    "default_storage_class": "",
                    "missing_count": -1,
                    "error": str(exc),
                }
            )

    return {
        "total_clusters": len(clusters),
        "ready_clusters": ready_count,
        "total_gpus": total_gpus,
        "ready_gpus": ready_gpus,
        "recommended_cluster": best["cluster"] if best is not None else None,
        "items": clusters,
    }


def register_cluster_bootstrap_cli(cluster: typer.Typer, emit) -> None:
    @cluster.command("preflight")
    def preflight_cmd(
        kubeconfig: Annotated[Path, typer.Option(help="Path to target cluster kubeconfig.")],
        context: Annotated[str | None, typer.Option(help="Optional kubeconfig context.")] = None,
        write_values: Annotated[
            Path | None, typer.Option(help="Optional output path for generated Helm values file.")
        ] = None,
        image_repository: Annotated[
            str, typer.Option()
        ] = "ghcr.io/gpu-platform/gpu-platform-runtime",
        image_tag: Annotated[str, typer.Option()] = "v1.0.0-rc1",
        image_digest: Annotated[str, typer.Option()] = "",
        storage_class: Annotated[str | None, typer.Option()] = None,
    ) -> None:
        try:
            report = run_preflight(kubeconfig, context=context)
        except (OSError, RuntimeError, ValueError) as exc:
            typer.echo(json.dumps({"error": str(exc)}), err=True)
            raise typer.Exit(2) from None
        if write_values is not None:
            values = render_bootstrap_values(
                report,
                image_repository=image_repository,
                image_tag=image_tag,
                image_digest=image_digest,
                storage_class=storage_class,
            )
            write_values.write_text(json.dumps(values, indent=2) + "\n")
            report["values_written_to"] = str(write_values)
        emit(report)
        if not report["ready"]:
            raise typer.Exit(2)

    @cluster.command("bootstrap")
    def bootstrap_cmd(
        kubeconfig: Annotated[Path, typer.Option(help="Path to target cluster kubeconfig.")],
        context: Annotated[str | None, typer.Option(help="Optional kubeconfig context.")] = None,
        namespace: Annotated[str, typer.Option()] = "gpu-platform",
        release: Annotated[str, typer.Option()] = "gpu-platform",
        chart: Annotated[Path | None, typer.Option()] = None,
        helm: Annotated[str | None, typer.Option(help="Path to helm binary.")] = None,
        image_repository: Annotated[
            str, typer.Option()
        ] = "ghcr.io/gpu-platform/gpu-platform-runtime",
        image_tag: Annotated[str, typer.Option()] = "v1.0.0-rc1",
        image_digest: Annotated[str, typer.Option()] = "",
        image_pull_policy: Annotated[str, typer.Option()] = "IfNotPresent",
        image_pull_secret: Annotated[list[str] | None, typer.Option()] = None,
        storage_class: Annotated[str | None, typer.Option()] = None,
        oidc_issuer_url: Annotated[str, typer.Option()] = "",
        external_dsn_secret: Annotated[str, typer.Option()] = "",
        apply: Annotated[
            bool, typer.Option("--apply", help="Apply Helm install/upgrade (default is dry-run).")
        ] = False,
        init_secrets: Annotated[
            bool,
            typer.Option(
                "--init-secrets",
                help="Idempotently synthesize Day-0 TLS/DB/config Secrets if absent.",
            ),
        ] = False,
        release_manifest: Annotated[
            Path | None,
            typer.Option(help="Path to release.json (required with --init-secrets)."),
        ] = None,
        allow_unready: Annotated[
            bool,
            typer.Option(
                "--allow-unready", help="Allow dry-run rendering even if preflight checks fail."
            ),
        ] = False,
    ) -> None:
        try:
            helm_bin = _resolve_helm(helm)
            result = run_bootstrap(
                kubeconfig=kubeconfig,
                context=context,
                namespace=namespace,
                release=release,
                chart=chart or _default_chart_path(),
                helm_bin=helm_bin,
                image_repository=image_repository,
                image_tag=image_tag,
                image_digest=image_digest,
                image_pull_policy=image_pull_policy,
                image_pull_secrets=list(image_pull_secret or []),
                storage_class=storage_class,
                oidc_issuer_url=oidc_issuer_url,
                external_dsn_secret=external_dsn_secret,
                apply=apply,
                allow_unready=allow_unready,
                init_secrets=init_secrets,
                release_manifest=release_manifest,
            )
        except (FileNotFoundError, OSError, RuntimeError, ValueError) as exc:
            typer.echo(json.dumps({"error": str(exc)}), err=True)
            raise typer.Exit(2) from None
        emit(result)
        if result.get("blocked_by_preflight"):
            raise typer.Exit(2)

    @cluster.command("fleet")
    def fleet_cmd(
        target: Annotated[
            list[str],
            typer.Option(
                "--target",
                help="Repeatable cluster target as <kubeconfig> or <kubeconfig>::<context>.",
            ),
        ],
    ) -> None:
        """Aggregate multi-cluster GPU readiness and recommend a placement cluster."""
        parsed = [_parse_fleet_target(item) for item in target]
        summary = aggregate_fleet(parsed)
        emit(summary)
        if summary["ready_clusters"] == 0:
            raise typer.Exit(2)
