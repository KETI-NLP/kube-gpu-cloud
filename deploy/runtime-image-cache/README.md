# Runtime image cache

Install this chart in the same infrastructure namespace as the installed host
runtime. Supply a fresh `attemptID`, the digest-pinned bootstrap image, and
the exact node name, boot ID, installed prefix, manifest digest, helper digest,
and two approved OCI archives for each GPU node.

Each Job seeds a new cache under that node's installed runtime `tmp` directory.
Its completed Job log contains `image_store` for the corresponding node's
`template_inputs`. Use the receipt only after Kubernetes reports that the Job
succeeded and its attempt ID, node, and boot ID match the planned run. The native
frame validates that cache again before reporting S1.

Give a later run a fresh attempt ID. Keep the previous attempt's cache and
Job receipt while its execution or recovery evidence is needed.

For a node with limited space in its runtime prefix, set `storage.class` and
`storage.size` on the node. The chart uses a retained PVC and keeps it attached
with a Pod after initialization. The init container reports a path relative
to the volume and the pinned cache inode. Use the current Pod and PV identities
to resolve the host's CSI mount, then verify the inode and offline inventory
through that host path before adding it to `template_inputs`.
