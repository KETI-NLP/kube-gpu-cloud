#!/usr/bin/env bash
set -euo pipefail

if [[ $# != 1 || ! -f cmd/gpu-kubelet-plugin/claim_lifecycle_discovery.go ]]; then
    echo "Run from the patched v0.5.1 source directory with an output binary path." >&2
    exit 2
fi
export GOOS=linux CGO_ENABLED=1
export CGO_LDFLAGS_ALLOW='-Wl,--unresolved-symbols=ignore-in-object-files'
# go-nvml loads the node's driver with dlopen during initialization. Match
# the upstream executable layout even when the cross compiler defaults to PIE.
go build -mod=vendor -ldflags '-s -w -linkmode external -extldflags "-no-pie -Wl,-z,lazy"' \
    -o "$1" ./cmd/gpu-kubelet-plugin
dynamic=$(LC_ALL=C readelf -d "$1")
if [[ $dynamic == *BIND_NOW* || $dynamic =~ FLAGS_1.*Flags:\ NOW ]]; then
    echo "The dynamic linker would resolve NVML symbols before the driver loads." >&2
    exit 1
fi
