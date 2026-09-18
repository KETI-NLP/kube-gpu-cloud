"""Live dedicated upstream + disposable platform DB. No workloads or user kubeconfig."""

import argparse
import hashlib
import json
import secrets
import tempfile
from pathlib import Path
from uuid import UUID, uuid4

import psycopg
from gpu_platform.adapters.cluster_reader import read_cluster_snapshot
from gpu_platform.adapters.cluster_signer import AUDIENCE, LocalClusterSigner
from gpu_platform.adapters.postgres.bootstrap import PROJECT, seed
from gpu_platform.adapters.postgres.database import Database, migrate
from gpu_platform.application.access_credentials import AccessCredentialService
from gpu_platform.application.access_leases import AccessLeaseService
from gpu_platform.application.agents import AgentService
from gpu_platform.application.cluster_sessions import ClusterSessionService
from gpu_platform.application.inventory import InventoryService
from gpu_platform.application.reader_providers import ReaderProviderService
from gpu_platform.domain.models import Problem
from local_postgres import LocalPostgres
from validate_reader_provider_live import run


def integrate(provider, values):
    result = {
        "cpu_jobs": 0,
        "gpu_jobs": 0,
        "workloads": 0,
        "public_gateway_tested": False,
        "kubeconfig_tested": False,
        "actual_object_snapshot_tested": False,
    }
    with tempfile.TemporaryDirectory(prefix="gpu-cluster-session-") as directory:
        pg = LocalPostgres(Path(directory) / "postgres")
        dsn = pg.start()
        db = None
        try:
            migrate(dsn)
            tokens = {name: secrets.token_urlsafe(32) for name in ("alice", "bob", "operator")}
            seed(dsn, tokens, "local")
            db = Database(dsn)
            actor = tokens["operator"]
            agent_id = UUID(values["agent_id"])
            AgentService(db.uow).change(
                actor,
                {
                    "id": values["agent_id"],
                    "project_id": str(PROJECT),
                    "source_id": values["source_id"],
                    "cluster_uid": values["cluster_uid"],
                    "namespace": values["namespace"],
                    "token_digest": hashlib.sha256(secrets.token_bytes(32)).hexdigest(),
                    "reason": "reader-only integration; no execution process",
                    "runtime": "kubernetes-cpu-experimental",
                },
                "register",
            )
            InventoryService(db.uow).change(
                actor,
                agent_id,
                {"namespace_uid": values["namespace_uid"], "reason": "live pinned namespace"},
                "bind",
            )
            readers = ReaderProviderService(db.uow, provider)
            verified = readers.verify(actor, 0, "live dedicated identity", "verify")
            assert verified["state"] == "Verified"
            assert readers.change(
                actor, "Active", verified["revision"], "live activate", "activate"
            )["active"]
            signer = LocalClusterSigner(uuid4(), uuid4(), secrets.token_bytes(32))
            assert AccessCredentialService(db.uow, signer).activate(
                actor, 0, "cluster-only issuer", "issuer"
            )["active"]
            leases = AccessLeaseService(db.uow)
            lease = leases.request(
                tokens["alice"],
                {
                    "project_id": str(PROJECT),
                    "agent_id": values["agent_id"],
                    "source_id": values["source_id"],
                    "cluster_uid": values["cluster_uid"],
                    "namespace_uid": values["namespace_uid"],
                    "profile": "workload-observer",
                    "ttl_seconds": 300,
                    "reason": "reader integration",
                },
                "request",
            )
            lease_id = lease["id"]
            lease = leases.change(
                actor,
                lease_id,
                "approve",
                {"reason": "approve live pin"},
                lease["revision"],
                "approve",
            )
            sessions = ClusterSessionService(db.uow, signer, provider)

            def unchanged():
                with psycopg.connect(dsn) as conn:
                    return {
                        table: conn.execute(
                            "SELECT * FROM control." + table + " ORDER BY 1"
                        ).fetchall()
                        for table in (
                            "reservations",
                            "usage_intervals",
                            "ledger",
                            "credit_holds",
                            "investigations",
                        )
                    }

            before = unchanged()
            session = sessions.provision(
                tokens["alice"], lease_id, 0, lease["revision"], "live provision", "provision"
            )
            assert session["active"]
            credential = sessions.issue(tokens["alice"], lease_id, AUDIENCE)
            generation = sessions.authorize(credential["token"], lease_id)
            try:
                sessions.issue(tokens["bob"], lease_id, AUDIENCE)
            except Problem as error:
                result["other_user_issue_status"] = error.status
            else:
                raise AssertionError("other user issued credential")
            assert result["other_user_issue_status"] == 404
            try:
                read_cluster_snapshot(sessions, credential["token"], lease_id, uuid4(), "pods")
            except Problem as error:
                result["unregistered_attempt_status"] = error.status
            else:
                raise AssertionError("unregistered attempt accepted")
            assert result["unregistered_attempt_status"] == 404
            db.close()
            db = Database(dsn)
            sessions = ClusterSessionService(db.uow, signer, provider)
            assert sessions.authorize(credential["token"], lease_id) == generation
            AccessLeaseService(db.uow).change(
                tokens["alice"],
                lease_id,
                "revoke",
                {"reason": "live revoke"},
                lease["revision"],
                "revoke",
            )
            try:
                sessions.authorize(credential["token"], lease_id)
            except Problem as error:
                result["revoked_cluster_token_status"] = error.status
            else:
                raise AssertionError("revoked token accepted")
            assert result["revoked_cluster_token_status"] == 403
            assert unchanged() == before
            result.update(
                provider_verified=True,
                provider_active=True,
                session_active_before_revoke=True,
                database_reopen_token_gate=True,
                accounting_unchanged=True,
                credential_ttl_at_most_seconds=60,
                lease_id=str(lease_id),
            )
        finally:
            if db:
                db.close()
            pg.stop()
    result["temporary_database_removed"] = not Path(directory).exists()
    assert result["temporary_database_removed"]
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--kubeconfig", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    args = parser.parse_args()
    result = run(args.kubeconfig, args.directory.resolve(), integrate)
    print(
        json.dumps(
            {
                "namespace": result["namespace"],
                "platform_integration": result["platform_integration"],
                "remaining_objects": result["remaining_objects"],
                "revoked_sa_token_status": result["revoked_token_status"],
            }
        )
    )
