#!/bin/sh
set -eu

runtime_class=$1
handler=$2
shift 2
test "$#" -gt 0
test "$(($# % 3))" -eq 0

case "$runtime_class" in
    ''|-*|*[!a-z0-9.-]*) exit 2 ;;
esac

actual_handler=$(kubectl --request-timeout=10s get runtimeclass "$runtime_class" -o 'jsonpath={.handler}')
if [ "$actual_handler" != "$handler" ]; then
    printf 'RuntimeClass handler mismatch for %s\n' "$runtime_class" >&2
    exit 1
fi

while [ "$#" -gt 0 ]; do
    node=$1
    uid=$2
    architecture=$3
    shift 3

    case "$node" in
        ''|-*|*[!a-z0-9.-]*) exit 2 ;;
    esac
    case "$architecture" in
        amd64|arm64) ;;
        *) exit 2 ;;
    esac
    actual=$(kubectl --request-timeout=10s get node "$node" \
        -o 'jsonpath={.metadata.uid}{" "}{.status.nodeInfo.architecture}{" "}{.status.conditions[?(@.type=="Ready")].status}{" "}{.spec.unschedulable}{"|"}{.status.allocatable.nvidia\.com/gpu}')
    case "$actual" in
        "$uid $architecture True |"*|"$uid $architecture True false|"*) ;;
        *)
            printf 'Node identity or Ready check failed for %s\n' "$node" >&2
            exit 1
            ;;
    esac
    if [ "$handler" = nvidia ]; then
        handlers=$(kubectl --request-timeout=10s get node "$node" -o 'jsonpath={range .status.runtimeHandlers[*]}{.name}{" "}{end}')
        case " $handlers " in
            *" nvidia "*) ;;
            "  ") printf '%s does not publish runtime handler inventory\n' "$node" ;;
            *) printf 'NVIDIA runtime handler missing on %s\n' "$node" >&2; exit 1 ;;
        esac
    fi
    gpus=${actual##*|}
    case "$gpus" in
        ''|*[!0-9]*)
            printf 'NVIDIA GPU allocatable is missing for %s\n' "$node" >&2
            exit 1
            ;;
    esac
    if [ "$gpus" -le 0 ]; then
        printf 'NVIDIA GPU allocatable is zero for %s\n' "$node" >&2
        exit 1
    fi
    printf '%s Ready %s %s NVIDIA GPU allocatable\n' "$node" "$architecture" "$gpus"
done
