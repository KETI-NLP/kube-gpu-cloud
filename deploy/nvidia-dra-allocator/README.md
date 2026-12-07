# NVIDIA DRA claim lifecycle integration

This source overlay targets `kubernetes-sigs/dra-driver-nvidia-gpu` v0.5.1. Apply it in a clean copy of that release. From its root, with `overlay` set to this directory, run:

```sh
git apply --check "$overlay/driver-v0.5.1.patch" &&
git apply "$overlay/driver-v0.5.1.patch" &&
cp "$overlay"/claim_lifecycle*.go cmd/gpu-kubelet-plugin/ &&
go test -mod=vendor ./cmd/gpu-kubelet-plugin
```

Build the Linux driver from the patched tree with `bash "$overlay/build-plugin.sh" /path/to/gpu-kubelet-plugin`. For a cross build, set `GOARCH` and `CC` for the target. The script checks the resulting ELF because go-nvml loads driver symbols at runtime. Place the binary at `/usr/bin/gpu-kubelet-plugin` in the corresponding upstream architecture image.

To test hardware discovery before switching allocation, install the `discovery/` Helm chart with `node`, the patched `image` at its manifest digest, and the existing NVIDIA runtime class. The Job requests one GPU from the existing device plugin and runs the driver's NVML discovery routine. The Pod's termination message contains the discovered full GPU and UUID. Save the Job UID, Pod UID, image ID, exit code and message, then uninstall the test release. This tests device enumeration. A subsequent DRA claim must still exercise prepare and unprepare to verify allocation and return.

The driver records the two transitions inside the checkpoint mutations that commit completed device preparation and removal of a previously prepared claim. Successful CDI file removal is required for the second transition. Duplicate kubelet RPCs take the upstream idempotent path. The extension preserves the stock checkpoint checksums. A stock driver can read the file and drops extension fields on its next write, so export the originals before switching binaries.

The patched Helm chart accepts a `gpuPlatformLifecycleNodes` map. Each key is a hostname label value, and each entry specifies a distinct `signerSecret` and a `claimConfigMap`. It renders one GPU-only DaemonSet per hostname and mounts only that node's signer and selection in the GPU container. The controller selects the next claim by updating the ConfigMap's `claim-uid` value. Set the annotation `gpu-platform.io/claim-lifecycle: v1` on every platform ResourceClaim at creation. The driver rejects an initial metered grant until the selection and signing key are available. Completion commits the signed opening and the prepared device together. On a retry the driver checks the retained signature against the current request. A closed claim UID cannot be reused. For return, the driver uses the already recorded claim even after the selection changes.

The per-node Secret supplies a 32-byte hex Ed25519 seed under `seed.hex`. Pin its public key against the node and boot independently. The chart's image must contain the patched binary on each selected architecture. Use a single-Pod claim with one exclusive full GPU. Each signed event binds the claim and consuming Pod UIDs, boot ID, prepared GPU UUID, DRA pool and device name. The terminal event binds the first signature. Failed capture leaves a gap for reconciliation. The checkpoint retains up to 128 claim histories with no automatic eviction.

Run the platform verifier on the exported driver checkpoint with the independently pinned claim identity and source public key:

```sh
python -m gpu_platform_evidence.dra_claim checkpoint.json approved-identity.json "$public_key_hex"
```

Before GPU invocation, run the verifier with `--phase prepared` on the current checkpoint and retain its `preparedSignatureSHA`. Pass that value to the terminal verifier with `--prepared-signature-sha` to match the observed opening across the two snapshots.

The result measures the interval between the two driver checkpoint transitions. Scheduler reservation, outstanding GPU process handles and the independent platform release and accounting decisions have separate evidence requirements. The overlay needs a DRA-enabled GPU workload and a node where the DRA driver has exclusive ownership of allocation. Verify hardware support and arrange device-plugin migration before installing.

For a new two-rank serving scope, select `user-serving-scope-plan-dra-v1` with explicit Pod defaults and a budget of at least two full GPUs. The scope owner provisions `user-serving-full-gpu` and sets the Kubernetes DeviceClass quota. Set `scope_resource_budget.claim_template` in the approved placement to that template's name and observed UID. The compiler requests one exclusive GPU per engine Pod. Admission rereads the template, UID and quota. Kubernetes creates a separate annotated claim for each Pod.

Enroll the node's driver public key as `dra_public_key` alongside `registration` in its allocation-source registration. Use a distinct allocation-source signing key. At the opening, verify the live prepared checkpoint, retain its opening signature digest, and export the proof with `--phase prepared --export-proof`. At the return use `--phase interval --export-proof --prepared-signature-sha DIGEST`. Attach the exported object as `dra` in each allocation-authority snapshot delivered through the existing authenticated relay. Use the Kubernetes claim UID as the session ID, sequence 1 for the opening and 2 for the return. Keep the original allocator timestamps and resource identity. The central intake verifies both signatures and matches the return to its stored opening before advancing the head.

For a DRA workspace set `draSelection.attemptID` on the runtime-controller-access release to the approved workload binding's attempt ID. Configure each node's allocator with the corresponding `gp-dra-<attempt UUID>.<node UID>` ConfigMap in `gpu-operator`. During Submitted, before waiting for engine readiness, the runtime controller follows each rank's owner chain to the admitted LWS, reads the generated ResourceClaim named in Pod status, and checks sole Pod reservation, the pinned template and exclusive GPU allocation. It seals each initially empty slot with a UID- and version-conditional patch. A retry rereads the same sealed selection. The driver consumes the mounted claim UID on its next prepare attempt. Retain the projected slots for the lifetime of the attempt.

On the node, the allocation source can retain both verified exports in its persistent, owner-private directory. Supply the selected claim's independently pinned identity, the registered driver public key, and the current driver checkpoint. Run the first capture before invocation, and the second after unprepare.

```sh
python -m gpu_platform_agent.dra_checkpoint_capture prepared --checkpoint "$checkpoint" --directory "$spool" --identity "$identity" --public-key "$public_key"
python -m gpu_platform_agent.dra_checkpoint_capture unprepared --checkpoint "$checkpoint" --directory "$spool" --identity "$identity" --public-key "$public_key"
```

Each call emits the exact `dra` object for its corresponding allocation snapshot. After a restart, replace `--checkpoint "$checkpoint"` with `--replay` to export the saved original again. Terminal capture requires the opening already on disk. Keep this directory on persistent storage across Pod replacement.

With the callback exporter built into the driver, `Prepare` persists the source-compatible `<claim UID>.prepared.json` after the checkpoint commit and before acknowledging the device. `Unprepare` persists `<claim UID>.unprepared.json` after CDI cleanup and the signed return checkpoint commit. The files live in `gpu-platform-claim-originals/` under the driver’s persistent plugin directory. The node source can use the collector's `--replay` operation on a read-only mount of that directory with its independently approved identity and registered public key. Use the same owner UID as the driver. A repeated kubelet request can finish an interrupted file publication from the committed checkpoint. A missing opening after cleanup leaves a gap for incident review. The two callbacks track device preparation and teardown. The allocation source also needs the original grant and release times to produce a billable interval.

### Enroll a source for one serving scope

Install the `enrollment/` chart once per selected node in the platform system namespace. Supply the node's digest-pinned agent image, a StorageClass supporting ReadWriteOncePod, and a public `request` with `node`, `project_id`, `reason` and `registration`. The registration contains the allocation template without its public key, the separately verified `dra_public_key`, and `serving_scope` containing the deployment and scope IDs. Use a fresh source ID and epoch for each placement. The agent image must include the matching allocation material and evidence modules. A packaged chart may include a digest-verified `source.zip` with those modules by setting `archiveSHA256`.

The Job verifies the node name and boot ID, generates the source key and token inside its private volume, and writes the public registration request to its termination message. Check the Job and Pod UIDs, selected node, image, successful exit and PVC identity before submitting that request to the central allocation-authority API. Replay the same request with its original idempotency key. Keep the PVC while the source is needed. The signed allocation snapshots and driver transitions are collected separately during the workload.

For sources with authenticated Kubernetes API audit delivery, the checkpoint capture command also accepts `--allocator-audit-event`, `--previous-claim` and `--allocator-authority` together. Retain the exact ResourceClaim revision submitted for the update. Pin the namespace, claim name and the scheduler and release controller identities in the authority file as `namespace`, `claim_name`, `grant_actor` and `release_actor`. The output includes the successful API acknowledgement time and the hashes of the audit event and preceding claim. The source must authenticate the audit stream and correlate the claim and Pod with the approved allocation before signing. A deployment with no matching audit stream needs an original transition record from the allocator.

### Append verified transitions on the enrolled node

Set `request.prepare_outbox` to `true` to initialize the allocation outbox at
`/data/source/outbox-<epoch>` on the source PVC. On an existing enrollment,
set `request.expected_registration_digest` to the digest returned by the central
API. The Job checks the original key material and can reopen the outbox after a
Pod replacement.

For each phase, supply the allocation fields from the authenticated runtime
binding under `allocation` (rank, allocation_id, generation, group_id, attempt_id,
node_uid, boot_id, pod_uid, container_id, device_uuids, gpu, cpu and memory).
Include the enrolled `serving_scope` object alongside it. Deliver the matching
ResourceClaim preimage and authenticated API audit response to the source through
trusted mounts. Access to the driver originals directory must satisfy its owner
and mode checks.

```sh
python -m gpu_platform_agent.dra_allocation_capture "$phase" \
  --directory "$outbox" --driver-originals "$driver_originals" \
  --context "$binding" --identity "$claim_identity" \
  --registration "$material/registration.json" --key-file "$material/private.key" \
  --allocator-audit-event "$audit_record" --previous-claim "$claim_preimage" \
  --allocator-authority "$authority_pins"
```

Run `prepared` before GPU invocation and `unprepared` after device teardown and
allocator release. The source retains the allocator record before appending its
signed snapshot. Retrying the same transition preserves the first observation time
and the snapshot hash. Deliver the outbox using the existing authenticated
`gpu_platform_agent.authority_relay flush --kind allocation` command.

The `claim-writer/` chart previews an alternative for a cluster with no API audit
feed. Its default renders an unbound admission policy. It matches updates to the
two selected `gpu.nvidia.com` pools' `gpu-0` devices. A writer grant requires
the scoped service account, an approved claim UID, its owning Pod UID and the
selected pool. Other pools stay outside the match. An existing claim outside the
trial namespace can still be released. Enabling the binding affects new requests
for those GPUs cluster-wide. Before activation the allocator needs an exclusive
writer, a verified physical-return input, a durable response journal, and a tested
procedure for releasing its claims and withdrawing the binding.

For a retired allocation that never prepared a GPU, set the affected node’s
`gpuPlatformLifecycleNodes.<hostname>.cancelClaim` to the reviewed cancellation
request. Startup checks the original deleting ResourceClaim and driver state
under the preparation lock, then persists a node-signed cancellation. Collect
the receipt and withdraw the one-time Helm input. The driver checks the durable
claim UID marker on every future prepare, including after Pod replacement.
The central prospective review uses both nodes’ cancellations and the writer’s
acknowledged withdrawals. An actual-usage debit still requires usage evidence.
