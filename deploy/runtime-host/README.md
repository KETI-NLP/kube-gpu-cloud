# GPU Platform host runtime

The chart installs the host socket on an explicit set of enrolled GPU nodes.
It consumes their existing runtime prefix, boot identity, and manifest hash.
Render the per-node artifacts with `scripts.build_runtime_host_session` using
the release source. The installer adds three exact files and starts the socket.
The Job checks the root manifest and rejects conflicting files or unit drop-ins.
Reapplying an identical installation is idempotent.

For a worker-only upgrade, set each node's `previousWorkerSHA` to the SHA-256
of that node's installed worker before rendering the updated artifacts. The
installer verifies the existing units and active socket, then atomically
replaces the worker file. Existing sessions keep their running worker. New
sessions use the updated worker with its matching controller.

To select a newly installed runtime prefix, set `previousServiceSHA` to the
SHA-256 of the installed service template and provide the new prefix and its
manifest hash. The Job installs the new worker and atomically replaces the
template. A systemd reload makes subsequent connections use the new worker
while the socket stays active. Supply one upgrade pin per node.

The installation Job needs access to the host systemd units and runtime
installation. Install in the cluster's designated infrastructure namespace
with an administrator kubeconfig. The Job has no Kubernetes token.

Set `relays` to make the installed socket reachable from an authenticated
controller. Give each node its own certificate Secret with `tls.crt`,
`tls.key`, and `client-ca.crt`. Set the expected controller certificate
fingerprint on each relay. Both sides verify the peer certificates, and the
controller verifies the expected server leaf fingerprint. Each relay accepts
one session and binds its listener to the Kubernetes host IP.

The controller drives reservation and LWS operations through the Kubernetes
and platform APIs. The private mTLS leg carries the original node process's
binary stream independently of kubelet exec. Configure the controller with
`host_relays` and a `gpu-platform-original-host-relay-current/v1` management
plan. For an existing socket installation, install or upgrade the relay
release with `installEnabled=false`.

Keep the chart and certificate Secrets in an infrastructure namespace. The
controller's client key stays with the controller. Renew the relay
credentials before expiration and roll out a new node boot identity after a
host reboot. A relay rollout interrupts any session it carries.
