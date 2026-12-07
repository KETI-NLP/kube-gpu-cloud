# GPU Platform runtime controller

Install the controller on a control node outside the two GPU nodes whose
kubelets an attempt can replace. This chart runs the original controller in
one non-root Job per attempt. It starts suspended. The Helm test imports the
controller, checks the installed serving source hash, and runs the bundled
Kubernetes client without credentials or a GPU.

Build with a reviewed Python 3.12 pilot dependency image and a Python 3.12
slim base with the same platform and Python ABI. Pass a build context
containing the repository's top-level `scripts/*.py`, the Python package
source trees merged under `python/`, and a verified `kubectl` binary.
Set `sourceSHA` to the SHA-256 of `scripts/runtime_first_serving.py`
from that exact context. Use an immutable registry reference or set
`imagePullPolicy=Never` for a locally imported, uniquely tagged image.

For a live attempt, provide an existing, durable evidence PVC in the release
namespace and a dedicated immutable Secret containing the reviewed one-attempt
inputs. The Secret's keys are filenames. Include `controller.json` and place
all the file paths it references under `/run/controller/private`, including
the management plan, its scoped kubeconfig at the prepared path, and the
pinned TLS inputs. Use the existing Helm relay profile. Set the management
plan's kubectl path to `/usr/local/bin/kubectl` and pin its binary hash.
Use HTTPS service names for the central API and gateway, with their existing
CA and host identity checks. Set `run.configSHA` to the exact SHA-256 of
`controller.json`. The Secret is projected once into memory as owner-private
regular files. Helm values carry the Secret name and configuration hash.

For managed NVIDIA admission, pass the output of
`issue_runtime_controller_access` as `--access-summary` and the registered
placement response as `--placement` to `prepare_runtime_controller_input`.
The installer checks the management account's patch access on each pinned
route policy before publishing the input or starting the controller.

Set `run.attempt`, `run.inputSecret`, `run.evidenceClaim` and
`run.suspended=false` after verifying the attempt's admission prerequisites.
Attach with `kubectl attach -i job/<name> -c controller` to run the existing
operator commands over the Kubernetes API. The `preflight` command checks
the registered placement against the central API. Both `start` and manual
`authenticate` run this check before connecting to a host relay. When the
API returns `ServingIncidentQuarantined`, the operator can inspect the
existing incident without opening a new host session. Keep the same Job for
the full attempt. A reused attempt directory on the PVC prevents a
replacement Pod from reopening the original session.

In Helm relay mode the executor's short-lived token is used to review its own
access. Each node preparation Job uses its local projected token. The
original-session issuer rejects a missing node bootstrap credential before
requesting an executor token. Configure `observer_token_file` for the
separate observer API client.

To include node-local boot and ServiceAccount identity reports in placement
preflight, install the runtime-node-identity chart for this placement and set
`node_identity_release` in controller.json to an object with the Helm
`release` name and its pinned `image`. The controller reads the completed Job
and Pod from the product namespace and accepts reports up to ten minutes old.
The two original S1 journals are checked separately before admission.

Use the same direct Kubernetes API origin and CA for node bootstrap and native
execution in relay mode. Before opening the relay, the controller checks the
executor's actual username, UID, and access with a short-lived token. The preflight reports `BootstrapIdentityConflict` for a relay that uses the executor as its node bootstrap identity. The diagnostic includes the namespace, the actual access decision, and the two required decisions. This check runs before either original session opens.


### Pre-reservation S1 receipts

Install the placement's runtime-node-identity release with `s1Reader` set to
the workload ServiceAccount name. The release creates one named ConfigMap in
the release namespace and grants the account read access to it. Pin that
ConfigMap's UID in the controller configuration as `s1_request_uid`. Once
both original sessions return a verified pre-reservation receipt, the
controller publishes their commitments and seals the ConfigMap before
admission. A pending request records no GPU use or charge.

Read the commitment independently with the placement response, an expected
node UID to boot ID JSON map, and a kubeconfig authorized to read the request.

```sh
python -m scripts.runtime_s1_publication --placement placement.json --boots boots.json \
  --namespace "$release_namespace" --request-uid "$request_uid" --kubeconfig "$kubeconfig"
```

When deploying on the cached controller image, package current controller
sources with `python -m scripts.package_runtime_controller_chart <output-directory>`
and supply that directory to Helm. The packaged chart mounts the reviewed
modules read-only. Its Helm test checks the source digests and imports the
controller on the configured control node.

### Verify node preparation

The runtime-node-identity chart accepts a `preparation` map with
`runtimeClass`, `runtimeClassUID`, `handler`, `issuedAt` and `expiresAt`
from the approved placement. Use the original timestamp strings. Its Jobs
run with a separate Pod-bound ServiceAccount per node. They read the selected
RuntimeClass, check its handler and UID, read the node's advertised GPU count
and verify their own system Pod creation permission is denied. Allocatable
is the node's advertised total and can include devices allocated to other Pods.

Set `node_identity_release.preparation` to `true` and configure
`s1_request_uid` to include these checks in the operator preflight. The
`prepare-nodes` action reads the two Jobs from the Kubernetes API, checks the
original request UID, and reviews the executor's access using its own short-lived
credential. The result is `NodePreparationVerified`. Native bootstrap still
requires the two original sessions and their S1 receipts before admission.

For preparations dispatched by the controller, set
`node_identity_release.start_delivery.dispatch_job` to the dispatch Job's
Kubernetes `name` and `uid`. The controller reads the completed Job and its
original Pod, checks the Job's inputs against the immutable review, and
compares both node requests with the running preparation Pods. A retry reads
the same Job. An existing configuration can still pin the two `service_pods`
directly. Supply one of these references for a node-owned start.

For a controller with preparation enabled, set `s1Attempts` on the node
identity release to the two node UIDs mapped to their `attempt_id` values
from the controller declaration. Both node Jobs report their assigned
attempt. The controller compares these IDs with the pending request and
with the original journal receipts before sealing the result. Pass the
same map as a JSON file with `--attempts` when reading this commitment.

For node-owned starts, the installation inputs for a live workspace can be
staged before a start request is reviewed. Set `run.scopeInputSHA` to the
SHA-256 of the exact `native-scope.json` bytes. Store that file as the sole
key of an immutable Secret named `gp-native-scope-<first32>.<last32>` in
the controller namespace. The file uses `gpu-platform-native-scope-input/v1`
and contains the two rows and node inputs without attempt or allocation IDs.
The private controller configuration references it with a declaration
containing `profile`, `sha256`, `request` and `allocations`. Keep the reviewed
request UID in `s1_request_uid`. Startup checks the file digest, both node
boots, the cluster and workspace UIDs and the native API trust before
compiling the templates. With a start review configured, the Helm test
compiles both mounted inputs without starting either node or reserving a GPU.

For a new two-node attempt, install the suspended start review and management
plan first. Before installing `startDispatch`, run the relay test and wait for
it to finish in the controller namespace.

```sh
helm test "$release" -n "$namespace" --filter "name=$release-replay-test" --timeout 2m
kubectl logs -n "$namespace" "job/$release-replay-test" -c read
```

Both relay entries should report `inactive` for a fresh attempt. Run the
post-publication replay check after both originals have been published.
Running the test while the dispatch Job is creating its two preparation Pods
consumes another Pod slot and CPU quota during admission.

When image preparation takes several minutes, install a separate release of
`deploy/runtime-node-identity` with the same approved delivery values,
`refreshIdentity=true` and `defaultRuntimeStart=false`. Do this once both
preparation receipts exist. The two report Jobs use the original node accounts.
Supply this release to `scripts.prepare_runtime_host_records` with
`--identity-refresh-release`. The immutable controller input pins both new Pod
and Job UIDs. The controller rechecks the ten-minute age of these reports, the
original approved request, dispatch receipts, live node identities and the
approval deadline. A refresh cannot extend that deadline or reopen a session.

For separate controller management and observation credentials, install
`deploy/runtime-controller-access` in the controller namespace with the two
node names, workload and product namespaces, RuntimeClass and S1 request name.
Use `scripts.issue_runtime_controller_access` with the installation kubeconfig,
release, deployment, scope, request UID, workspace expiry and a generation UUID.
The two TokenRequests bind to the same immutable Secret. Reuse the generation
for retries within its lifetime. Use a new generation after expiry.
Set `run.accessSecret`, `run.accessUID` and `run.accessCASHA` on the controller.
Pin the same UID in the private controller configuration as `access_secret_uid`.
The Helm test authenticates each credential and reads the live request.

Generate the management identity plan with `scripts.prepare_runtime_management_plan`
using the compiled declaration, the public request and account metadata
(`request`, `accounts`, `namespace`), and the kubectl digest from the controller
image. Store `management-plan.json` in an immutable Secret named
`gp-management-plan-<first32>.<last32>` from its SHA-256, set
`run.managementPlanSHA` to that digest, and reference the file at
`/run/controller/private/management-plan.json` in the controller configuration.
The Helm test checks both node boots, addresses, cluster and workspace UIDs
through the management account. The access chart grants the reads used by
these tests. Admission and accounting use their own existing authority checks.
Set `executorAccount` on the access chart to grant management GET on the
workspace's named executor ServiceAccount and on the `default/kubernetes`
Service. Token issuance is a separate permission.

For an independently verified workload identity, set `executorCheck.generation`
to a fresh 32-character lowercase hex value. The executor Job uses a Pod-bound
token to review its own identity and permissions on the named S1 request. Its
termination message contains the decision and request digest. Pin the completed
Pod name and UID and the owning Job UID in `run.executorReview` and in the
private configuration's `node_identity_release.executor_review`. Configure
`executorReviewPod` on the access chart with the same Pod name. The management
account reads those two objects and rechecks the recorded subject in the system
namespace. A result is valid for ten minutes after successful Pod termination.

For the installed NVIDIA runtime, set `executorCheck.afterPreparation=true`
when starting a new request. Leave `executorCheck.preparedSHA` empty until
`prepare_runtime_host_records --nvidia-dispatch` has published the immutable
bundle for both nodes. Supply its digest as `executorCheck.preparedSHA` on
the next upgrade. Helm matches the bundle to the approved request before it
creates the executor Job. Pin that Job's completed Pod as described above.
Set `run.prepareS1=true` when activating the controller with the matching
`run.hostInputsSHA`. The controller starts preparation on its existing
control stream, checks the result against the Job's immutable template,
and leaves the session open for admission.

A separate immutable Secret carries the two host records, the original management
targets, the native targets, and the S1 request and UID in `host-inputs.json`.
Set `run.hostInputsSHA` to the canonical bundle digest. The controller projects
`gp-host-input-<first32>.<last32>` beside its private configuration. Configure
`hostEvidencePods` on the access chart with the two original toolkit Pod names.
The Helm test verifies the bundle against the native API, checks the helper UIDs
and image IDs, and authenticates the API using the pinned CA. The controller
repeats the checks at startup. Runtime activation still requires the complete
per-attempt `controller.json` and a valid start approval.

When the workload review Jobs have completed, a Helm upgrade with
`run.sealCompletedReviewEgress=true` withdraws the completed Jobs' API egress
policies from the workload namespace. Their Pods and results remain available
to the controller. A new Job gets its own policy until completion. This keeps
the workload namespace compatible with admission's exact network policy check.

### Per-LWS usage publication

The packaged chart accepts an optional `usagePublisher` with `deploymentID`, `groupID`, `lwsUID`, `sourceID`, `apiNamespace`, `caSHA256`, and `secretName`. Use the registered usage source and the UID of the created LWS. The publisher's Secret must be named `gp-usage-publisher-<groupID>` in the Helm release namespace. It contains the publisher's own product bearer token in `token`, its hex Ed25519 signing key in `key`, and the API trust bundle in `ca.pem`. Supply the Secret separately from Helm values. The central API must admit HTTPS from the publisher Pod.

The CronJob checks the official draft once per minute. It signs and posts a report when both rank journals support it. Repeated observations are idempotent. The controller and Helm test do not mount the publisher credential. Remove the publisher configuration and revoke its credential when publication for that group ends. The release publisher and settlement use their existing independent evidence paths.
