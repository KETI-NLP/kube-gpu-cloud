"""Server entrypoint wrapper for the zero-dependency JSON-RPC 2.0 MCP server."""

from __future__ import annotations

from gpu_platform_client.mcp_server import (
    MCP_PROTOCOL_VERSION,
    MCP_TOOLS,
    GpuCloudMcpServer,
    main,
)

__all__ = [
    "GPU_CLOUD_MCP_EXPORTS",
    "GpuCloudMcpServer",
    "MCP_PROTOCOL_VERSION",
    "MCP_TOOLS",
    "main",
]
GPU_CLOUD_MCP_EXPORTS = True

if __name__ == "__main__":
    main()
