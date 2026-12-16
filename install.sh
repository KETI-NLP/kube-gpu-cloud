#!/usr/bin/env bash
# Kube GPU Cloud v4.35.0 — 1-Minute Production Installer
# Usage:
#   ./install.sh                  # Docker Compose production stack (default)
#   ./install.sh --mode helm      # Helm install into active kubectl cluster
#   ./install.sh --port 8080      # Custom host port (Docker Compose mode)
set -euo pipefail

MODE="docker"
PORT="8000"
NAMESPACE="gpu-platform"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --mode)
      MODE="${2:-docker}"
      shift 2
      ;;
    --port)
      PORT="${2:-8000}"
      shift 2
      ;;
    --namespace)
      NAMESPACE="${2:-gpu-platform}"
      shift 2
      ;;
    -h|--help)
      echo "Kube GPU Cloud v4.35.0 Installer"
      echo "Usage: ./install.sh [--mode docker|helm] [--port 8000] [--namespace gpu-platform]"
      exit 0
      ;;
    *)
      echo "Unknown argument: $1" >&2
      exit 1
      ;;
  esac
done

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "================================================================"
echo "  Kube GPU Cloud v4.35.0 — Production Control Plane Installer"
echo "================================================================"

if [[ "$MODE" == "helm" ]]; then
  command -v helm >/dev/null 2>&1 || { echo "Error: helm is required for --mode helm" >&2; exit 1; }
  command -v kubectl >/dev/null 2>&1 || { echo "Error: kubectl is required for --mode helm" >&2; exit 1; }
  echo "[1/2] Installing Helm chart deploy/gpu-platform into namespace '${NAMESPACE}'..."
  helm upgrade --install kube-gpu-cloud ./deploy/gpu-platform \
    --namespace "$NAMESPACE" --create-namespace --wait --timeout 5m
  echo "[2/2] Deployment ready!"
  echo "  Inspect pods:  kubectl -n ${NAMESPACE} get pods"
  echo "  Port-forward:  kubectl -n ${NAMESPACE} port-forward svc/gpu-platform-api 8000:8000"
  exit 0
fi

# Docker Compose mode (default)
command -v docker >/dev/null 2>&1 || { echo "Error: docker is required (or use --mode helm)" >&2; exit 1; }

if [[ ! -f .env ]]; then
  echo "[1/3] Generating secure .env credentials (PostgreSQL + Vault master key)..."
  GEN_PW="$(python3 -c 'import secrets; print(secrets.token_urlsafe(18))' 2>/dev/null || openssl rand -hex 16)"
  GEN_KEY="$(python3 -c 'import secrets; print(secrets.token_hex(32))' 2>/dev/null || openssl rand -hex 32)"
  cat > .env <<EOF
POSTGRES_USER=gpu_platform
POSTGRES_PASSWORD=${GEN_PW}
POSTGRES_DB=gpu_platform
GPU_PLATFORM_PORT=${PORT}
GPU_PLATFORM_UI_ENABLED=true
GPU_PLATFORM_VAULT_MASTER_KEY=${GEN_KEY}
EOF
  chmod 600 .env
else
  echo "[1/3] Using existing .env configuration."
fi

echo "[2/3] Building & starting Kube GPU Cloud v4.35.0 (PostgreSQL 16 + Redis 7 + Control Plane)..."
docker compose up -d --build

echo "[3/3] Waiting for Control Plane readiness on http://127.0.0.1:${PORT}/livez ..."
READY=0
for _ in $(seq 1 45); do
  if curl -fsS "http://127.0.0.1:${PORT}/livez" >/dev/null 2>&1; then
    READY=1
    break
  fi
  sleep 2
done

if [[ "$READY" -eq 1 ]]; then
  echo ""
  echo "Kube GPU Cloud v4.35.0 is LIVE!"
  echo "  Web Console:      http://localhost:${PORT}/ui"
  echo "  Streamable MCP:   http://localhost:${PORT}/mcp"
  echo "  OpenAPI Docs:     http://localhost:${PORT}/api/v1/extensions/docs"
  echo "  Next step:        Open /ui -> Clusters -> Register your Kubernetes kubeconfig!"
else
  echo "Warning: service is still initializing. Check logs with: docker compose logs -f kube-gpu-cloud"
fi
