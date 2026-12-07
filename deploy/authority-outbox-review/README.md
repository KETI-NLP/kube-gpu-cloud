# Attempt-scoped authority relay

The default inventory Job counts original records in an enrolled allocation or release outbox. To verify or deliver a session, stage the chart with its Python verification modules.

```sh
python scripts/package_authority_outbox_chart.py /tmp/authority-outbox-chart
helm install "$RELEASE" /tmp/authority-outbox-chart -n "$NAMESPACE" -f "$VALUES" --wait --wait-for-jobs
```

Use a fresh release name for each one-shot run. In addition to the inventory source pins, each entry in `sources` supplies `agentImage` pinned by digest, `rank`, `podUID`, `containerID` and `deviceUUID` from the approved workload. The image must provide Python 3.11+ and the cryptography package for its architecture.

* `relayMode: verify` checks the original signed session locally and reports the outcome in the container termination message.
* `relayMode: deliver` uses the same reader in an init container and passes the selected records to a relay in a memory-backed volume. The relay mounts the per-source Secret named by `credentialSecret` with keys `token` and `ca.crt`. Configure `centralNamespace` and the SHA-256 of the CA file in `caSHA`. The central API's existing ingress policy must admit this relay on TCP 8443.
* `AwaitingSignedSource` means the selected outbox contained zero matching originals. Use `CentralReceiptsVerified` only as evidence of intake. The settlement service evaluates its own usage and return requirements.

The one-shot relay checks one complete session of up to 64 records, including signatures, chain order and workload identity, before any submission. Retries look up the central receipts first. The enrolled host database is mounted read-only, and the delivery container has access only to the selected copy. The reader and relay persist no new ACK in the host outbox.
