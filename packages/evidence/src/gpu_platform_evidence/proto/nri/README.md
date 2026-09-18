# Pinned NRI / ttrpc schemas

- `api.proto`: unmodified containerd/nri **v0.11.0**.
- `request.proto`, `proto/status.proto`: unmodified containerd/ttrpc **v1.2.7**.
- Exact upstream URLs and SHA-256 hashes are in `sources.json`; Apache-2.0 `LICENSE` is retained.
- ttrpc's source `Status` has only code. Additional Go status message/details fields are discarded by the Python projection and are never logged. This is the upstream schema, not a rewritten Google RPC schema.
- `nri.pb` is generated using the existing locked grpcio-tools/protobuf toolchain. Run `python scripts/nri_proto.py --check` to verify hashes and byte-for-byte descriptor reproducibility.
- An isolated descriptor pool prevents collisions with PodResources or other libraries.
- `scripts/nri_oracle` uses upstream Go NRI/ttrpc to verify interoperability; Go is a development-only test dependency, not a Python product runtime dependency.
