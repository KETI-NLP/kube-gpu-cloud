"""Verify an already supplied LWS reader using its own fixed-TLS credential.

No token issuance or grant/workload/DB mutation. The original installer lock and
complete CREATE history guard both sides of bounded native SSR/SSAR/list probes.
This is not central provider activation, a user journey, or LWS/GPU authority.
"""

import argparse
import copy
import json
import os
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gpu_platform.adapters.serving_access_provider import (  # noqa: E402
    ServingBinding,
    ServingObjectProvider,
)
from gpu_platform_evidence import digest  # noqa: E402

from scripts.exact_artifact_files import private_fd, read_private  # noqa: E402
from scripts.install_release_pilot_bundle import (  # noqa: E402
    Installer,
    accepted,
    object_key,
    unique_json,
)
from scripts.probe_nri_s1_pilot_target import _private_regular, _target  # noqa: E402
from scripts.supply_release_pilot_serving_reader import (  # noqa: E402
    CONTRACT,
    LIMIT,
    ReaderKubernetes,
    load,
    require,
    strict_object,
)


def supplied(installer, receipt, bodies, remote):
    """Never create/adopt/repair; absent or incomplete retained history is rejected."""
    require(len(installer.events) == 11, "IncompleteHistory")
    keys = [object_key(body) for body in bodies]
    require(
        len(bodies) == 5
        and {tuple(e["key"]) for e in installer.events if e["type"] == "Created"}
        == {tuple(key) for key in keys},
        "IncompleteHistory",
    )
    remote.guard(installer.events)
    rows = []
    for body, key in zip(bodies, keys, strict=True):
        done = installer.rows("Created", key)
        intent = installer.rows("CreateIntent", key)
        require(
            done and intent and done[0]["body_sha256"] == intent[0]["body_sha256"] == digest(body),
            "IncompleteHistory",
        )
        desired = copy.deepcopy(body)
        desired["metadata"].setdefault("annotations", {}).update(
            {
                "gpu-platform.dev/fresh-install-session": installer.session,
                "gpu-platform.dev/fresh-install-body": digest(body),
            }
        )
        current = strict_object(remote.get(key), body)
        require(
            current["metadata"]["uid"] == done[0]["uid"] and accepted(current, desired),
            "SuppliedObjectChanged",
        )
        rows.append({"key": key, "uid": done[0]["uid"]})
    remote.guard(installer.events)
    return rows


def probe(receipt, bodies, remote, history, target, subject, values, provider_sha256):
    # Require an existing journal AND lock before opening Installer; a probe cannot
    # manufacture an installation session, recover missing grants, or bypass a lock.
    history = Path(history)
    read_private(history / "install-history.sqlite", maximum=16 * LIMIT)
    fd, _ = private_fd(history / "install.lock", maximum=0, nonempty=False)
    os.close(fd)
    require(digest(values) == provider_sha256, "ProviderChanged")
    binding = ServingBinding.load(receipt["binding"])
    require(
        {k: values.get(k) for k in binding.__dataclass_fields__} == receipt["binding"],
        "ProviderBindingChanged",
    )
    installer = Installer(
        history,
        dict(
            contract=CONTRACT,
            receipt_sha256=digest(receipt),
            target_sha256=digest(target),
            expected_subject=subject,
        ),
    )
    try:
        rows = supplied(installer, receipt, bodies, remote)
        require(values.get("service_account_uid") == rows[0]["uid"], "AccountChanged")
        provider = ServingObjectProvider.load(values)
        before = provider.verify()
        ns = binding.namespace
        lists = []
        for path, kind in (
            (f"/apis/apps/v1/namespaces/{ns}/statefulsets?limit=128", "StatefulSet"),
            (f"/api/v1/namespaces/{ns}/pods?limit=128", "Pod"),
        ):
            value = provider.get(path)
            require(
                value.get("kind") == kind + "List"
                and isinstance(value.get("metadata"), dict)
                and not value["metadata"].get("continue")
                and isinstance(value.get("items"), list)
                and len(value["items"]) <= 128
                and all(
                    isinstance(item, dict)
                    and item.get("kind", kind) == kind
                    and item.get("metadata", {}).get("namespace") == ns
                    for item in value["items"]
                ),
                "ListNotAccepted",
            )
            lists.append(dict(kind=kind, count=len(value["items"])))
        after = provider.verify()
        require(before == after, "VerificationChanged")
        require(rows == supplied(installer, receipt, bodies, remote), "SuppliedObjectChanged")
        return dict(
            contract="gpu-platform-serving-reader-probe/v1",
            supply_event_head=installer.head,
            objects=rows,
            verification=after,
            verification_rounds=2,
            bounded_lists=lists,
            native_credential_authenticated=True,
            credential_issuance=False,
            actual_negative_requests=False,
            all_effective_permissions_proven=False,
            LWS_UID_chain_or_user_journey_accepted=False,
            central_provider_activated=False,
            GPU_or_accounting_authority=False,
        )
    finally:
        installer.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("directory", "history", "kubeconfig", "target", "provider-config"):
        parser.add_argument("--" + name, type=Path, required=True)
    for name in ("receipt-sha256", "provider-sha256", "expected-subject"):
        parser.add_argument("--" + name, required=True)
    args = parser.parse_args()
    fd = None
    try:
        receipt, bodies = load(args.directory, args.receipt_sha256)
        values = unique_json(read_private(args.provider_config, maximum=LIMIT))
        target = _target(args.target)
        fd = _private_regular(args.kubeconfig)
        remote = ReaderKubernetes(fd, target, args.expected_subject, receipt, args.kubeconfig)
        result = probe(
            receipt,
            bodies,
            remote,
            args.history,
            target,
            args.expected_subject,
            values,
            args.provider_sha256,
        )
        require(
            unique_json(read_private(args.provider_config, maximum=LIMIT)) == values,
            "ProviderChanged",
        )
        print(json.dumps(result, sort_keys=True))
    except Exception:
        # Upstream bodies, operator stderr, config paths and bearer material are private.
        print(json.dumps({"error": "ServingReaderProbeRejected", "automatic_retry": False}))
        raise SystemExit(1) from None
    finally:
        if fd is not None:
            os.close(fd)


if __name__ == "__main__":
    main()
