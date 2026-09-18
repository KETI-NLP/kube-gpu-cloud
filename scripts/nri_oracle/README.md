# Development-only NRI fake runtime

This oracle uses the pinned upstream NRI v0.11.0 and ttrpc v1.2.7 APIs over a temporary Unix socket. It registers a Python observation plugin, invokes Configure, two Synchronize chunks, lifecycle callbacks and Shutdown, and checks that responses contain no adjustments, updates or evictions.

`go build -mod=readonly -o /tmp/gpu-platform-nri-oracle .`

From the repository root: `python scripts/nri_compatibility.py --oracle /tmp/gpu-platform-nri-oracle`.

The Python driver creates its own temporary socket. Neither tool connects to a cluster/runtime socket. This is wire compatibility, not live allocation authority, GPU release, runtime fault or latency acceptance.
