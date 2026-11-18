# GPU runtime preflight

This chart tests the exact RuntimeClass handler and selected GPU nodes. It
checks each Node UID, architecture, Ready condition, schedulability, and
advertised NVIDIA GPU capacity. The test identity has named GET access.

Provide an OCI image by manifest digest that contains `/bin/sh` and `kubectl`
and runs as UID 10001. Set the selected node names, Kubernetes UIDs, and
architectures in a values file. Use the installation kubeconfig to create the
read-only RBAC objects and run the Helm test.

`python -m scripts.kubernetes_runtime_preflight_values` generates the file
from the cluster. Pass `--node` for each selected node when the installation
covers a subset of the supported NVIDIA nodes. The generator uses node-list
permission on the installation identity. The test itself uses named GETs.

```sh
python -m scripts.kubernetes_runtime_preflight_values \
  --kubeconfig "$INSTALL_KUBECONFIG" --image "$PREFLIGHT_IMAGE" \
  > runtime-preflight-values.yaml
helm upgrade --install gpu-runtime-check ./deploy/runtime-preflight \
  --namespace gpu-platform-system --kubeconfig "$INSTALL_KUBECONFIG" \
  -f runtime-preflight-values.yaml
helm test gpu-runtime-check --namespace gpu-platform-system \
  --kubeconfig "$INSTALL_KUBECONFIG" --logs
```

The output records Kubernetes admission prerequisites. Actual per-node CRI
handler availability, GPU execution, device return, and settlement are
separate runtime acceptance checks.
