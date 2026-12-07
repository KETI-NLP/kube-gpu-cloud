import json
import math
import time

import httpx


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str):
        self.status, self.code, self.message = status, code, message
        super().__init__(f"{code}: {message}")


def _strict_response_json(response, limit):
    data = response.content
    if len(data) > limit:
        raise ValueError("SourceResponseLimit")

    def unique_pairs(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("SourceResponseDuplicateField")
            result[key] = value
        return result

    def nonfinite(_value):
        raise ValueError("SourceResponseNonFinite")

    def finite_float(value):
        number = float(value)
        if not math.isfinite(number):
            raise ValueError("SourceResponseNonFinite")
        return number

    try:
        return json.loads(
            data.decode("utf-8"),
            object_pairs_hook=unique_pairs,
            parse_constant=nonfinite,
            parse_float=finite_float,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError("SourceResponseInvalid") from error


class Client:
    def __init__(
        self,
        url: str,
        token: str,
        timeout: float = 10,
        transport=None,
        verify=True,
        strict_response_limit=None,
    ):
        self.strict_response_limit = strict_response_limit
        self.http = httpx.Client(
            base_url=url,
            headers={"Authorization": "Bearer " + token},
            timeout=timeout,
            transport=transport,
            follow_redirects=False,
            verify=verify,
            trust_env=False,
        )

    def close(self):
        self.http.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def request(self, method, path, **kwargs):
        response = self.http.request(method, path, **kwargs)
        # Redirects are not followed and their JSON bodies are not API success.
        # Callers must reconcile an uncertain mutation, not accept a 3xx reply.
        if not response.is_success:
            try:
                value = self._response_json(response)
                error = value.get("error", {}) if isinstance(value, dict) else {}
            except ValueError:
                error = {}
            raise ApiError(
                response.status_code,
                error.get("code", "HttpError"),
                error.get("message", "Request failed"),
            )
        return self._response_json(response)

    def _response_json(self, response):
        if self.strict_response_limit is not None:
            return _strict_response_json(response, self.strict_response_limit)
        return response.json()

    def link_inventory_attempt(self, agent_id, values, revision, key):
        return self.request(
            "POST",
            f"/api/v1/inventory-scopes/{agent_id}/attempt-links",
            json=values,
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def inventory_attempt_links(self, agent_id, after_position=0, limit=50):
        return self.request(
            "GET",
            f"/api/v1/inventory-scopes/{agent_id}/attempt-links",
            params={"after_position": after_position, "limit": limit},
        )

    def inventory_attempt_link(self, agent_id, link_id):
        return self.request("GET", f"/api/v1/inventory-scopes/{agent_id}/attempt-links/{link_id}")

    def workload_inventory_links(self, workload_id, after_position=0, limit=50):
        return self.request(
            "GET",
            f"/api/v1/workloads/{workload_id}/inventory-links",
            params={"after_position": after_position, "limit": limit},
        )

    def inventory_scopes(self, project_id, after_id=None, limit=50):
        params = {"project_id": project_id, "limit": limit}
        if after_id:
            params["after_id"] = after_id
        return self.request("GET", "/api/v1/inventory-scopes", params=params)

    def inventory_scope(self, agent_id):
        return self.request("GET", f"/api/v1/inventory-scopes/{agent_id}")

    def bind_inventory(self, agent_id, namespace_uid, reason, key):
        return self.request(
            "POST",
            f"/api/v1/inventory-scopes/{agent_id}",
            json={"namespace_uid": namespace_uid, "reason": reason},
            headers={"Idempotency-Key": key},
        )

    def review_inventory(self, agent_id, scan_digest, revision, reason, key):
        return self.request(
            "POST",
            f"/api/v1/inventory-scopes/{agent_id}/reviews",
            json={"scan_digest": scan_digest, "reason": reason},
            headers={"Idempotency-Key": key, "If-Match": f'"{revision}"'},
        )

    def inventory_events(self, agent_id, after_revision=0, limit=50):
        return self.request(
            "GET",
            f"/api/v1/inventory-scopes/{agent_id}/events",
            params={"after_revision": after_revision, "limit": limit},
        )

    def me(self):
        return self.request("GET", "/api/v1/me")

    def capabilities(self):
        return self.request("GET", "/api/v1/capabilities")

    def projects(self):
        return self.request("GET", "/api/v1/projects")

    def submit_user_workload(self, spec, key):
        return self.request(
            "POST", "/api/v1/user-workloads", json=spec, headers={"Idempotency-Key": key}
        )

    def user_workload(self, identity):
        return self.request("GET", f"/api/v1/user-workloads/{identity}")

    def user_workload_spec(self, identity):
        return self.request("GET", f"/api/v1/user-workloads/{identity}/spec")

    def user_workloads(self, project_id, after_position=0, limit=50):
        return self.request(
            "GET",
            "/api/v1/user-workloads",
            params={
                "project_id": str(project_id),
                "after_position": after_position,
                "limit": limit,
            },
        )

    def preflight_user_workload(self, identity):
        return self.request("POST", f"/api/v1/user-workloads/{identity}:preflight")

    def start_user_workload(self, identity, revision, key):
        return self.request(
            "POST",
            f"/api/v1/user-workloads/{identity}:start",
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def reserve_user_workload(self, identity, revision, key):
        """Prepare quota/Credit for 30 seconds; does not authorize or dispatch execution."""
        return self.request(
            "POST",
            f"/api/v1/user-workloads/{identity}:reserve",
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def cancel_user_workload(self, identity, revision, reason, key):
        return self.request(
            "POST",
            f"/api/v1/user-workloads/{identity}:cancel",
            json={"reason": reason},
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def user_workload_policy(self, project_id, pool_id):
        return self.request(
            "GET",
            "/api/v1/user-workload-policies",
            params={"project_id": str(project_id), "pool_id": str(pool_id)},
        )

    def publish_user_workload_policy(self, values, revision, key):
        return self.request(
            "PUT",
            "/api/v1/user-workload-policies",
            json=values,
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def submit(self, spec: dict, key: str):
        # Callers must persist a key across retries after an uncertain response.
        return self.request(
            "POST", "/api/v1/workloads", json=spec, headers={"Idempotency-Key": key}
        )

    def workload(self, workload_id):
        return self.request("GET", f"/api/v1/workloads/{workload_id}")

    def workloads(self, project_id, limit=50, cursor=None):
        params = {"project_id": str(project_id), "limit": limit}
        if cursor:
            params["cursor"] = cursor
        return self.request("GET", "/api/v1/workloads", params=params)

    def cancel(self, workload_id, revision, reason, key):
        return self.request(
            "POST",
            f"/api/v1/workloads/{workload_id}:cancel",
            json={"reason": reason},
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def operation(self, operation_id):
        return self.request("GET", f"/api/v1/operations/{operation_id}")

    def wait(self, operation_id, timeout=30, poll_interval=0.25):
        deadline = time.monotonic() + timeout
        while True:
            result = self.operation(operation_id)
            if result["state"] in {"Succeeded", "Failed", "Superseded"}:
                return result
            if time.monotonic() >= deadline:
                raise TimeoutError("Operation wait timed out; the operation was not cancelled")
            time.sleep(min(poll_interval, max(0, deadline - time.monotonic())))

    def usage(self, project_id):
        return self.request("GET", "/api/v1/usage", params={"project_id": str(project_id)})

    def quotas(self, project_id, pool_id=None):
        params = {"project_id": str(project_id)}
        if pool_id:
            params["pool_id"] = str(pool_id)
        return self.request("GET", "/api/v1/quotas", params=params)

    def update_quota(self, bucket_id, revision, values, key):
        return self.request(
            "PATCH",
            f"/api/v1/quota-buckets/{bucket_id}",
            json=values,
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def principals(self, limit=50, after_id=None):
        params: dict = {"limit": limit}
        if after_id:
            params["after_id"] = str(after_id)
        return self.request("GET", "/api/v1/principals", params=params)

    def principal(self, principal_id):
        return self.request("GET", f"/api/v1/principals/{principal_id}")

    def create_principal(self, values, key):
        from gpu_platform_contracts.principals import PrincipalCreate

        return self.request(
            "POST",
            "/api/v1/principals",
            json=PrincipalCreate.model_validate(values).model_dump(mode="json"),
            headers={"If-None-Match": "*", "Idempotency-Key": key},
        )

    def update_principal(self, principal_id, revision, values, key):
        return self.request(
            "PATCH",
            f"/api/v1/principals/{principal_id}",
            json=values,
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def memberships(self, project_id, limit=50, after_id=None):
        params: dict = {"limit": limit}
        if after_id:
            params["after_id"] = str(after_id)
        return self.request("GET", f"/api/v1/projects/{project_id}/memberships", params=params)

    def update_membership(self, project_id, principal_id, revision, values, key):
        return self.request(
            "PUT",
            f"/api/v1/projects/{project_id}/memberships/{principal_id}",
            json=values,
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def audit(self, project_id=None, target_id=None, limit=50, cursor=None):
        return self.request(
            "GET",
            "/api/v1/audit",
            params={
                k: v
                for k, v in {
                    "project_id": project_id,
                    "target_id": target_id,
                    "limit": limit,
                    "cursor": cursor,
                }.items()
                if v is not None
            },
        )

    def events(self, workload_id, limit=50, cursor=None):
        params = {"limit": limit}
        if cursor:
            params["cursor"] = cursor
        return self.request("GET", f"/api/v1/workloads/{workload_id}/events", params=params)

    def diagnostics(self, workload_id):
        return self.request("GET", f"/api/v1/workloads/{workload_id}/diagnostics")

    def register_agent(self, values, key):
        return self.request("POST", "/api/v1/agents", json=values, headers={"Idempotency-Key": key})

    def investigations(self, project_id, limit=50, after_id=None):
        params = {"project_id": str(project_id), "limit": limit}
        if after_id:
            params["after_id"] = str(after_id)
        return self.request("GET", "/api/v1/investigations", params=params)

    def investigation(self, workload_id):
        return self.request("GET", f"/api/v1/workloads/{workload_id}/investigation")

    def open_investigation(self, workload_id, reason, key):
        return self.request(
            "POST",
            f"/api/v1/workloads/{workload_id}/investigation",
            json={"reason": reason},
            headers={"Idempotency-Key": key},
        )

    def investigation_events(self, workload_id, limit=50, after_revision=0):
        return self.request(
            "GET",
            f"/api/v1/workloads/{workload_id}/investigation/events",
            params={"limit": limit, "after_revision": after_revision},
        )

    def review_investigation(self, workload_id, values, revision, key):
        return self.request(
            "POST",
            f"/api/v1/workloads/{workload_id}/investigation/reviews",
            json=values,
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def agent(self, agent_id):
        return self.request("GET", f"/api/v1/agents/{agent_id}")

    def update_agent(self, agent_id, disabled, revision, reason, key):
        return self.request(
            "PATCH",
            f"/api/v1/agents/{agent_id}",
            json={"disabled": disabled, "reason": reason},
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def publish_credit_rates(self, version_id, values, revision, key):
        return self.request(
            "POST",
            f"/api/v1/credit/rates/{version_id}:publish",
            json=values,
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def set_credit_binding(self, project_id, kind, values, revision, key):
        return self.request(
            "PUT",
            f"/api/v1/credit/rate-bindings/{project_id}/{kind}",
            json=values,
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def credit_rates(self, project_id, kind="training"):
        return self.request(
            "GET", "/api/v1/credit/rates", params={"project_id": str(project_id), "kind": kind}
        )

    def grant_credit(self, values, revision, key):
        return self.request(
            "POST",
            "/api/v1/credit/grants",
            json=values,
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def set_credit_budget(self, scope, target_id, values, revision, key):
        return self.request(
            "PUT",
            f"/api/v1/credit/budgets/{scope}/{target_id}",
            json=values,
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def credit_budget(self, scope, target_id):
        return self.request("GET", f"/api/v1/credit/budgets/{scope}/{target_id}")

    def credit_balance(self, project_id):
        return self.request(
            "GET", "/api/v1/credit/balances", params={"project_id": str(project_id)}
        )

    def credit_quote(self, spec):
        return self.request("POST", "/api/v1/credit/quotes", json=spec)

    def credit_entries(self, project_id, limit=50, cursor=None):
        params = {"project_id": str(project_id), "limit": limit}
        if cursor:
            params["cursor"] = cursor
        return self.request("GET", "/api/v1/credit/entries", params=params)

    def credit_enforcement(self):
        return self.request("GET", "/api/v1/credit/enforcement")

    def enable_credit_enforcement(self, reason, revision, key):
        return self.request(
            "POST",
            "/api/v1/credit/enforcement:enable",
            json={"reason": reason},
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def request_credit_correction(self, values, revision, key):
        return self.request(
            "POST",
            "/api/v1/credit/corrections",
            json=values,
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def decide_credit_correction(self, correction, values, revision, key):
        return self.request(
            "POST",
            f"/api/v1/credit/corrections/{correction}:decide",
            json=values,
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def credit_correction(self, correction):
        return self.request("GET", f"/api/v1/credit/corrections/{correction}")

    def credit_corrections(self, project, limit=50, cursor=None):
        params = {"project_id": project, "limit": limit}
        if cursor:
            params["cursor"] = cursor
        return self.request("GET", "/api/v1/credit/corrections", params=params)

    def credit_period(self, project, period_start):
        return self.request(
            "GET",
            "/api/v1/credit/periods",
            params={"project_id": project, "period_start": period_start},
        )

    def credit_allocations(self, project, period_start, limit=50, cursor=None):
        params = {"project_id": project, "period_start": period_start, "limit": limit}
        if cursor:
            params["cursor"] = cursor
        return self.request("GET", "/api/v1/credit/grant-allocations", params=params)

    def recovery_change(self, path, values, revision, key):
        return self.request(
            "POST",
            "/api/v1/" + path,
            json=values,
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def recovery_show(self, challenge):
        return self.request("GET", f"/api/v1/recovery/{challenge}")

    def recovery_list(self, path, params):
        return self.request(
            "GET", "/api/v1/" + path, params={k: v for k, v in params.items() if v is not None}
        )

    def accounting_reconciliation(self, project):
        return self.request(
            "GET", "/api/v1/accounting/reconciliation", params={"project_id": project}
        )

    def user_checkpoints(self, identity):
        return self.request("GET", f"/api/v1/user-workloads/{identity}/checkpoints")

    def restore_user_workload(self, identity, revision, reason, key):
        return self.request(
            "POST",
            f"/api/v1/user-workloads/{identity}:restore",
            json={"reason": reason},
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def user_workload_progress(self, identity):
        return self.request("GET", f"/api/v1/user-workloads/{identity}/progress")

    def progress(self, workload_id):
        return self.request("GET", f"/api/v1/workloads/{workload_id}/progress")

    def reports(self, workload_id, rank=0, after_seq=0, limit=50):
        return self.request(
            "GET",
            f"/api/v1/workloads/{workload_id}/reports",
            params={"rank": rank, "after_seq": after_seq, "limit": limit},
        )

    def register_report_producer(self, agent_id, values):
        return self.request("POST", f"/api/v1/agents/{agent_id}/report-producers", json=values)

    def report_producer(self, agent_id, producer_id):
        return self.request("GET", f"/api/v1/agents/{agent_id}/report-producers/{producer_id}")

    def retire_report_producer(self, agent_id, producer_id, values):
        return self.request(
            "POST", f"/api/v1/agents/{agent_id}/report-producers/{producer_id}:retire", json=values
        )

    def lineage(self, workload_id):
        return self.request("GET", f"/api/v1/workloads/{workload_id}/lineage")

    def checkpoints(self, workload_id):
        return self.request("GET", f"/api/v1/workloads/{workload_id}/checkpoints")

    def resume(self, workload_id, checkpoint_id, revision, key, reason):
        return self.request(
            "POST",
            f"/api/v1/workloads/{workload_id}:resume",
            json={"checkpoint_id": str(checkpoint_id), "reason": reason},
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def request_access_lease(self, values, key):
        return self.request(
            "POST", "/api/v1/cluster-access-leases", json=values, headers={"Idempotency-Key": key}
        )

    def access_lease(self, lease_id):
        return self.request("GET", f"/api/v1/cluster-access-leases/{lease_id}")

    def access_leases(self, project_id, after_position=0, limit=50):
        return self.request(
            "GET",
            "/api/v1/cluster-access-leases",
            params={"project_id": project_id, "after_position": after_position, "limit": limit},
        )

    def access_lease_events(self, lease_id, after_revision=0, limit=50):
        return self.request(
            "GET",
            f"/api/v1/cluster-access-leases/{lease_id}/events",
            params={"after_revision": after_revision, "limit": limit},
        )

    def change_access_lease(self, lease_id, action, values, revision, key):
        if action not in {"approve", "deny", "renew", "revoke"}:
            raise ValueError("Unsupported access lease action")
        return self.request(
            "POST",
            f"/api/v1/cluster-access-leases/{lease_id}:{action}",
            json=values,
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def access_issuer(self):
        return self.request("GET", "/api/v1/access-issuer")

    def activate_access_issuer(self, revision, reason, key):
        return self.request(
            "POST",
            "/api/v1/access-issuer:activate",
            json={"reason": reason},
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def issue_access_credential(self, lease_id, audience="gpu-platform:access-probe:v1"):
        return self.request(
            "POST",
            f"/api/v1/cluster-access-leases/{lease_id}:credential",
            json={"audience": audience},
        )

    def probe_access(self, credential):
        return self.request(
            "GET", "/api/v1/access-probe", headers={"Authorization": "Bearer " + credential}
        )

    def probe_access_lease(self, lease_id):
        # Never persist or print the issued bearer; only return the verified grant.
        issued = self.issue_access_credential(lease_id)
        return self.probe_access(issued["token"])

    def access_objects(self, lease_id, attempt_id):
        return self.request(
            "GET", f"/api/v1/cluster-access-leases/{lease_id}/attempts/{attempt_id}/objects"
        )

    def reader_provider(self):
        return self.request("GET", "/api/v1/reader-provider")

    def change_reader_provider(self, action, revision, reason, key):
        if action not in {"verify", "activate", "revoke"}:
            raise ValueError("Unsupported reader provider action")
        return self.request(
            "POST",
            "/api/v1/reader-provider:" + action,
            json={"reason": reason},
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
            **({"timeout": 60} if action == "verify" else {}),
        )

    def cluster_issuer(self):
        return self.request("GET", "/api/v1/cluster-issuer")

    def activate_cluster_issuer(self, revision, reason, key):
        return self.request(
            "POST",
            "/api/v1/cluster-issuer:activate",
            json={"reason": reason},
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def cluster_session(self, lease_id):
        return self.request("GET", f"/api/v1/cluster-access-leases/{lease_id}/session")

    def provision_cluster_session(self, lease_id, revision, lease_revision, reason, key):
        return self.request(
            "POST",
            f"/api/v1/cluster-access-leases/{lease_id}/session:provision",
            json={"lease_revision": lease_revision, "reason": reason},
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
            timeout=60,
        )

    def issue_cluster_credential(self, lease_id, audience="gpu-platform:cluster-reader:v1"):
        return self.request(
            "POST",
            f"/api/v1/cluster-access-leases/{lease_id}:cluster-credential",
            json={"audience": audience},
        )

    def cluster_snapshot(self, credential, lease_id, attempt_id, resource):
        if resource not in {"jobs", "pods", "leaderworkersets", "statefulsets"}:
            raise ValueError("Only restricted execution object snapshots are supported")
        return self.request(
            "GET",
            f"/api/v1/cluster-reader/{lease_id}/attempts/{attempt_id}/{resource}",
            headers={"Authorization": "Bearer " + credential},
            timeout=60,
        )

    def read_cluster_objects(self, lease_id, attempt_id, resource):
        issued = self.issue_cluster_credential(lease_id)
        return self.cluster_snapshot(issued["token"], lease_id, attempt_id, resource)

    def follow_cluster_objects(self, lease_id, attempt_id, resource, seconds=30):
        from gpu_platform_client.follow import decode

        if resource not in {"jobs", "pods"} or type(seconds) is not int or not 1 <= seconds <= 30:
            raise ValueError("follow requires jobs/pods and 1..30 seconds")
        if self.http.base_url.scheme != "https":
            raise ValueError("follow requires HTTPS")
        issued = self.issue_cluster_credential(lease_id)
        with self.http.stream(
            "GET",
            f"/api/v1/cluster-reader/{lease_id}/attempts/{attempt_id}/{resource}/follow",
            params={"seconds": seconds},
            headers={
                "Authorization": "Bearer " + issued["token"],
                "Accept": "application/x-ndjson",
                "Accept-Encoding": "identity",
            },
            timeout=5,
        ) as response:
            if response.status_code != 200:
                raise ApiError(
                    response.status_code, "StreamRequestRejected", "연속 조회가 거절됐습니다."
                )
            if (
                response.headers.get("content-type", "").split(";")[0] != "application/x-ndjson"
                or response.headers.get("content-encoding", "identity") != "identity"
            ):
                raise ApiError(502, "InvalidStream", "연속 조회 응답 형식이 다릅니다.")
            try:
                yield from decode(response.iter_raw(), resource)
            except (ValueError, UnicodeError, RecursionError, httpx.HTTPError):
                raise ApiError(
                    503,
                    "StreamInterrupted",
                    "연속 조회가 완료되지 않았습니다. 권한/상태를 다시 확인하세요.",
                ) from None

    def log_provider(self):
        return self.request("GET", "/api/v1/log-provider")

    def change_log_provider(self, action, revision, reason, key):
        if action not in {"verify", "activate", "revoke"}:
            raise ValueError("invalid log provider action")
        return self.request(
            "POST",
            "/api/v1/log-provider:" + action,
            json={"reason": reason},
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
            timeout=60,
        )

    def validate_serving_plan(self, spec):
        return self.request("POST", "/api/v1/serving-plans:validate", json=spec)

    def create_serving_draft(self, spec, key):
        return self.request(
            "POST", "/api/v1/serving-deployments", json=spec, headers={"Idempotency-Key": key}
        )

    def create_user_serving_draft(self, values, key):
        return self.request(
            "POST",
            "/api/v1/user-serving-deployments",
            json=values,
            headers={"Idempotency-Key": key},
        )

    def user_serving_spec(self, deployment_id):
        from uuid import UUID

        return self.request(
            "GET", f"/api/v1/serving-deployments/{UUID(str(deployment_id))}/user-spec"
        )

    def reserve_user_serving(self, deployment_id, revision, key):
        from uuid import UUID

        return self.request(
            "POST",
            f"/api/v1/user-serving-deployments/{UUID(str(deployment_id))}:reserve",
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def prepare_user_serving(self, deployment_id, profile_id, revision, key):
        from uuid import UUID

        from gpu_platform_contracts.serving_placements import ServingPrepareInput

        body = ServingPrepareInput(profile_id=profile_id).model_dump(mode="json")
        return self.request(
            "POST",
            f"/api/v1/user-serving-deployments/{UUID(str(deployment_id))}:prepare",
            json=body,
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def drain_user_serving(self, deployment_id, grace_seconds, reason, revision, key):
        from uuid import UUID

        from gpu_platform_contracts.serving_drain import ServingDrainInput

        body = ServingDrainInput(grace_seconds=grace_seconds, reason=reason)
        return self.request(
            "POST",
            f"/api/v1/user-serving-deployments/{UUID(str(deployment_id))}:drain",
            json=body.model_dump(),
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def user_serving_drain(self, deployment_id):
        from uuid import UUID

        return self.request(
            "GET", f"/api/v1/user-serving-deployments/{UUID(str(deployment_id))}/drain"
        )

    def user_serving_placements(self, deployment_id, *, after_id=None, limit=50):
        from uuid import UUID

        params: dict = {"limit": limit}
        if after_id is not None:
            params["after_id"] = str(UUID(str(after_id)))
        return self.request(
            "GET",
            f"/api/v1/user-serving-deployments/{UUID(str(deployment_id))}/placements",
            params=params,
        )

    def serving_engine_profiles(self, project_id, *, after_id=None, limit=50):
        from uuid import UUID

        params: dict = {"limit": limit}
        if after_id is not None:
            params["after_id"] = str(UUID(str(after_id)))
        return self.request(
            "GET",
            f"/api/v1/projects/{UUID(str(project_id))}/serving-engine-profiles",
            params=params,
        )

    def serving_scopes(self, project_id, *, after_id=None, limit=50):
        from uuid import UUID

        params: dict = {"limit": limit}
        if after_id is not None:
            params["after_id"] = str(UUID(str(after_id)))
        return self.request(
            "GET",
            f"/api/v1/projects/{UUID(str(project_id))}/serving-scopes",
            params=params,
        )

    def serving_scope(self, project_id, scope_id):
        from uuid import UUID

        return self.request(
            "GET",
            f"/api/v1/projects/{UUID(str(project_id))}/serving-scopes/{UUID(str(scope_id))}",
        )

    def serving_scope_installation(self, project_id, scope_id, revision):
        from uuid import UUID

        return self.request(
            "GET",
            f"/api/v1/projects/{UUID(str(project_id))}/serving-scopes/{UUID(str(scope_id))}/installation",
            headers={"If-Match": f'"{revision}"'},
        )

    def serving_scope_events(self, project_id, scope_id, *, after_position=0, limit=50):
        from uuid import UUID

        return self.request(
            "GET",
            f"/api/v1/projects/{UUID(str(project_id))}/serving-scopes/{UUID(str(scope_id))}/events",
            params={"after_position": after_position, "limit": limit},
        )

    def plan_serving_scope(self, project_id, scope_id, values, key):
        from uuid import UUID

        from gpu_platform_contracts.serving_scopes import ServingScopePlanInput

        body = ServingScopePlanInput.model_validate(values).model_dump(mode="json")
        return self.request(
            "PUT",
            f"/api/v1/projects/{UUID(str(project_id))}/serving-scopes/{UUID(str(scope_id))}/plan",
            json=body,
            headers={"Idempotency-Key": key},
        )

    def change_serving_scope(self, project_id, scope_id, action, revision, reason, key):
        from uuid import UUID

        from gpu_platform_contracts.serving_scopes import ServingScopeAction

        if action not in {"apply", "reconcile", "delete"}:
            raise ValueError("invalid serving scope action")
        return self.request(
            "POST",
            f"/api/v1/projects/{UUID(str(project_id))}/serving-scopes/{UUID(str(scope_id))}:{action}",
            json=ServingScopeAction(reason=reason).model_dump(mode="json"),
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def renew_serving_scope(self, project_id, scope_id, values, revision, key):
        from uuid import UUID

        from gpu_platform_contracts.serving_scopes import ServingScopeApprovalInput

        return self.request(
            "POST",
            f"/api/v1/projects/{UUID(str(project_id))}/serving-scopes/{UUID(str(scope_id))}:renew",
            json=ServingScopeApprovalInput.model_validate(values).model_dump(mode="json"),
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def serving_engine_profile(self, project_id, profile_id):
        from uuid import UUID

        return self.request(
            "GET",
            f"/api/v1/projects/{UUID(str(project_id))}/serving-engine-profiles/{UUID(str(profile_id))}",
        )

    def serving_engine_profile_history(
        self, project_id, profile_id, *, after_generation=0, limit=50
    ):
        from uuid import UUID

        return self.request(
            "GET",
            f"/api/v1/projects/{UUID(str(project_id))}/serving-engine-profiles/{UUID(str(profile_id))}/history",
            params={"after_generation": after_generation, "limit": limit},
        )

    def publish_serving_engine_profile(self, project_id, profile_id, values, revision, key):
        from uuid import UUID

        from gpu_platform_contracts.serving_engine_profiles import ServingEngineProfilePublication

        body = ServingEngineProfilePublication.model_validate(values).model_dump(mode="json")
        return self.request(
            "PUT",
            f"/api/v1/projects/{UUID(str(project_id))}/serving-engine-profiles/{UUID(str(profile_id))}",
            json=body,
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def revoke_serving_engine_profile(self, project_id, profile_id, revision, key, reason):
        from uuid import UUID

        from gpu_platform_contracts.serving_engine_profiles import ServingEngineProfileRevocation

        return self.request(
            "POST",
            f"/api/v1/projects/{UUID(str(project_id))}/serving-engine-profiles/{UUID(str(profile_id))}:revoke",
            json=ServingEngineProfileRevocation(reason=reason).model_dump(mode="json"),
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def user_serving_placement(self, deployment_id, profile_id):
        from uuid import UUID

        return self.request(
            "GET",
            f"/api/v1/user-serving-deployments/{UUID(str(deployment_id))}/placements/{UUID(str(profile_id))}",
        )

    def user_serving_placement_history(
        self, deployment_id, profile_id, *, after_generation=0, limit=50
    ):
        from uuid import UUID

        return self.request(
            "GET",
            f"/api/v1/user-serving-deployments/{UUID(str(deployment_id))}/placements/{UUID(str(profile_id))}/history",
            params={"after_generation": after_generation, "limit": limit},
        )

    def check_user_serving_placement(self, deployment_id, profile_id, revision, generation):
        from uuid import UUID

        return self.request(
            "GET",
            f"/api/v1/user-serving-deployments/{UUID(str(deployment_id))}/placements/{UUID(str(profile_id))}/check",
            params={"generation": generation},
            headers={"If-Match": f'"{revision}"'},
        )

    def publish_user_serving_placement(self, deployment_id, profile_id, values, revision, key):
        from uuid import UUID

        from gpu_platform_contracts.serving_placements import ServingPlacementPublication

        body = ServingPlacementPublication.model_validate(values).model_dump(mode="json")
        return self.request(
            "PUT",
            f"/api/v1/user-serving-deployments/{UUID(str(deployment_id))}/placements/{UUID(str(profile_id))}",
            json=body,
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def revoke_user_serving_placement(self, deployment_id, profile_id, revision, key, reason):
        from uuid import UUID

        from gpu_platform_contracts.serving_placements import ServingPlacementRevocation

        return self.request(
            "POST",
            f"/api/v1/user-serving-deployments/{UUID(str(deployment_id))}/placements/{UUID(str(profile_id))}:revoke",
            json=ServingPlacementRevocation(reason=reason).model_dump(mode="json"),
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def user_serving_route(self, deployment_id):
        from uuid import UUID

        return self.request(
            "GET", f"/api/v1/user-serving-deployments/{UUID(str(deployment_id))}/route"
        )

    def register_user_serving_route(self, deployment_id, values, revision, key):
        from uuid import UUID

        return self.request(
            "POST",
            f"/api/v1/user-serving-deployments/{UUID(str(deployment_id))}/route",
            json=values,
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def revoke_user_serving_route(self, deployment_id, revision, key):
        from uuid import UUID

        return self.request(
            "POST",
            f"/api/v1/user-serving-deployments/{UUID(str(deployment_id))}/route:revoke",
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def start_user_serving(self, deployment_id, revision, key):
        from uuid import UUID

        return self.request(
            "POST",
            f"/api/v1/user-serving-deployments/{UUID(str(deployment_id))}:start",
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def user_serving_incident(self, deployment_id):
        from uuid import UUID

        return self.request(
            "GET", f"/api/v1/user-serving-deployments/{UUID(str(deployment_id))}/incident"
        )

    def request_user_serving_incident(self, deployment_id, values, revision, key):
        from uuid import UUID

        from gpu_platform_contracts.serving_incidents import ServingIncidentInput

        return self.request(
            "POST",
            f"/api/v1/user-serving-deployments/{UUID(str(deployment_id))}/incident",
            json=ServingIncidentInput.model_validate(values).model_dump(mode="json"),
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def user_serving_incident_custody(self, deployment_id):
        from uuid import UUID

        return self.request(
            "GET", f"/api/v1/user-serving-deployments/{UUID(str(deployment_id))}/incident/custody"
        )

    def retain_user_serving_incident_custody(self, deployment_id, values, revision, key):
        from uuid import UUID

        from gpu_platform_contracts.incident_custody import IncidentCustodyInput

        return self.request(
            "POST",
            f"/api/v1/user-serving-deployments/{UUID(str(deployment_id))}/incident/custody",
            json=IncidentCustodyInput.model_validate(values).model_dump(mode="json"),
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def replan_user_serving_incident(self, deployment_id, values, revision, key):
        from uuid import UUID

        from gpu_platform_contracts.serving_incidents import ServingIncidentReplanInput

        return self.request(
            "POST",
            f"/api/v1/user-serving-deployments/{UUID(str(deployment_id))}/incident:replan",
            json=ServingIncidentReplanInput.model_validate(values).model_dump(mode="json"),
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def incident_device_epochs(self, deployment_id):
        from uuid import UUID

        return self.request(
            "GET",
            f"/api/v1/user-serving-deployments/{UUID(str(deployment_id))}/incident/device-epochs",
        )

    def retain_incident_device_epoch(self, deployment_id, signed_observation):
        from uuid import UUID

        return self.request(
            "POST",
            f"/api/v1/user-serving-deployments/{UUID(str(deployment_id))}/incident/device-epochs",
            json=signed_observation,
        )

    def user_serving_incident_readmission(self, deployment_id):
        from uuid import UUID

        return self.request(
            "GET",
            f"/api/v1/user-serving-deployments/{UUID(str(deployment_id))}/incident/readmission",
        )

    def readmit_user_serving_incident(self, deployment_id, values, revision, key):
        from uuid import UUID

        from gpu_platform_contracts.serving_incidents import ServingIncidentReadmitInput

        return self.request(
            "POST",
            f"/api/v1/user-serving-deployments/{UUID(str(deployment_id))}/incident:readmit",
            json=ServingIncidentReadmitInput.model_validate(values).model_dump(mode="json"),
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def release_incident_gpu_quota(self, deployment_id, values, revision, key):
        from uuid import UUID

        from gpu_platform_contracts.serving_incidents import ServingGpuQuotaReleaseInput

        return self.request(
            "POST",
            f"/api/v1/user-serving-deployments/{UUID(str(deployment_id))}/incident:release-gpu-quota",
            json=ServingGpuQuotaReleaseInput.model_validate(values).model_dump(mode="json"),
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def approve_incident_cpu_reuse(self, deployment_id, values, revision, key):
        from uuid import UUID

        from gpu_platform_contracts.serving_incidents import ServingCpuReuseInput

        return self.request(
            "POST",
            f"/api/v1/user-serving-deployments/{UUID(str(deployment_id))}/incident:approve-cpu-reuse",
            json=ServingCpuReuseInput.model_validate(values).model_dump(mode="json"),
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def user_serving_incident_resolution(self, deployment_id):
        from uuid import UUID

        return self.request(
            "GET",
            f"/api/v1/user-serving-deployments/{UUID(str(deployment_id))}/incident/resolution",
        )

    def resolve_user_serving_incident(self, deployment_id, values, revision, key):
        from uuid import UUID

        from gpu_platform_contracts.serving_incidents import ServingIncidentResolveInput

        return self.request(
            "POST",
            f"/api/v1/user-serving-deployments/{UUID(str(deployment_id))}/incident:resolve",
            json=ServingIncidentResolveInput.model_validate(values).model_dump(mode="json"),
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def user_serving_incident_maintenance(self, deployment_id):
        from uuid import UUID

        return self.request(
            "GET",
            f"/api/v1/user-serving-deployments/{UUID(str(deployment_id))}/incident/maintenance",
        )

    def user_serving_incident_driver(self, deployment_id):
        from uuid import UUID

        return self.request(
            "GET",
            f"/api/v1/user-serving-deployments/{UUID(str(deployment_id))}/incident/driver-probe",
        )

    def user_serving_incident_pre_native(self, deployment_id):
        from uuid import UUID

        return self.request(
            "GET",
            f"/api/v1/user-serving-deployments/{UUID(str(deployment_id))}/incident/pre-native-probe",
        )

    def retain_user_serving_incident_pre_native(self, deployment_id, values, revision, key):
        from gpu_platform_contracts.incident_pre_native import PreNativeProbeInput

        return self._incident_pre_native(
            deployment_id, values, revision, key, "", PreNativeProbeInput
        )

    def delegate_user_serving_incident_pre_native_source(
        self, deployment_id, values, revision, key
    ):
        from gpu_platform_contracts.serving_incidents import ServingIncidentDriverDelegateInput

        return self._incident_pre_native(
            deployment_id,
            values,
            revision,
            key,
            ":delegate-source-read",
            ServingIncidentDriverDelegateInput,
        )

    def review_user_serving_incident_pre_native(self, deployment_id, values, revision, key):
        from gpu_platform_contracts.serving_incidents import ServingIncidentDriverReviewInput

        return self._incident_pre_native(
            deployment_id, values, revision, key, ":review", ServingIncidentDriverReviewInput
        )

    def _incident_pre_native(self, deployment_id, values, revision, key, suffix, contract):
        from uuid import UUID

        return self.request(
            "POST",
            f"/api/v1/user-serving-deployments/{UUID(str(deployment_id))}/incident/pre-native-probe{suffix}",
            json=contract.model_validate(values).model_dump(mode="json"),
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def retain_user_serving_incident_driver(self, deployment_id, values, revision, key):
        from uuid import UUID

        from gpu_platform_contracts.serving_incidents import ServingIncidentDriverInput

        return self.request(
            "POST",
            f"/api/v1/user-serving-deployments/{UUID(str(deployment_id))}/incident/driver-probe",
            json=ServingIncidentDriverInput.model_validate(values).model_dump(mode="json"),
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def delegate_user_serving_incident_driver_source(self, deployment_id, values, revision, key):
        from uuid import UUID

        from gpu_platform_contracts.serving_incidents import ServingIncidentDriverDelegateInput

        return self.request(
            "POST",
            f"/api/v1/user-serving-deployments/{UUID(str(deployment_id))}/incident/driver-probe:delegate-source-read",
            json=ServingIncidentDriverDelegateInput.model_validate(values).model_dump(mode="json"),
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def review_user_serving_incident_driver(self, deployment_id, values, revision, key):
        from uuid import UUID

        from gpu_platform_contracts.serving_incidents import ServingIncidentDriverReviewInput

        return self.request(
            "POST",
            f"/api/v1/user-serving-deployments/{UUID(str(deployment_id))}/incident/driver-probe:review",
            json=ServingIncidentDriverReviewInput.model_validate(values).model_dump(mode="json"),
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def user_serving_incident_reboot(self, deployment_id, node_uid):
        from uuid import UUID

        return self.request(
            "GET",
            f"/api/v1/user-serving-deployments/{UUID(str(deployment_id))}/incident/maintenance/reboot/{UUID(str(node_uid))}",
        )

    def revoke_user_serving_incident_reboot(self, deployment_id, values, revision, key):
        from uuid import UUID

        from gpu_platform_contracts.serving_incidents import ServingIncidentRebootRevokeInput

        return self.request(
            "POST",
            f"/api/v1/user-serving-deployments/{UUID(str(deployment_id))}/incident/maintenance/reboot:revoke",
            json=ServingIncidentRebootRevokeInput.model_validate(values).model_dump(mode="json"),
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def prepare_user_serving_incident_maintenance(self, deployment_id, values, revision, key):
        from gpu_platform_contracts.serving_incidents import ServingIncidentMaintenanceInput

        return self._incident_maintenance(
            deployment_id, values, revision, key, "", ServingIncidentMaintenanceInput
        )

    def observe_user_serving_incident_maintenance(self, deployment_id, values, revision, key):
        from gpu_platform_contracts.serving_incidents import ServingIncidentMaintenanceObserveInput

        return self._incident_maintenance(
            deployment_id, values, revision, key, ":observe", ServingIncidentMaintenanceObserveInput
        )

    def review_user_serving_incident_maintenance(self, deployment_id, values, revision, key):
        from gpu_platform_contracts.serving_incidents import ServingIncidentMaintenanceReviewInput

        return self._incident_maintenance(
            deployment_id, values, revision, key, ":review", ServingIncidentMaintenanceReviewInput
        )

    def _incident_maintenance(self, deployment_id, values, revision, key, suffix, contract):
        from uuid import UUID

        return self.request(
            "POST",
            f"/api/v1/user-serving-deployments/{UUID(str(deployment_id))}/incident/maintenance{suffix}",
            json=contract.model_validate(values).model_dump(mode="json"),
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def recover_user_serving_object(self, deployment_id, values, revision, key):
        from uuid import UUID

        from gpu_platform_contracts.serving_recovery import ServingObjectRecoveryInput

        body = ServingObjectRecoveryInput.model_validate(values).model_dump(mode="json")
        return self.request(
            "POST",
            f"/api/v1/user-serving-deployments/{UUID(str(deployment_id))}:recover-object",
            json=body,
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def user_serving_backend(self, deployment_id):
        from uuid import UUID

        return self.request(
            "GET", f"/api/v1/user-serving-deployments/{UUID(str(deployment_id))}/backend"
        )

    def register_user_serving_backend(self, deployment_id, profile_id, revision, key):
        from uuid import UUID

        return self.request(
            "POST",
            f"/api/v1/user-serving-deployments/{UUID(str(deployment_id))}/backend",
            json={
                "profile_id": str(UUID(str(profile_id))),
                "revision": revision,
                "reason": "operator user engine registration",
            },
            headers={"Idempotency-Key": key},
        )

    def revoke_user_serving_backend(self, deployment_id, revision, key):
        from uuid import UUID

        return self.request(
            "POST",
            f"/api/v1/user-serving-deployments/{UUID(str(deployment_id))}/backend:revoke",
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def invoke_user_serving(self, deployment_id, payload, key):
        from uuid import UUID

        return self.request(
            "POST",
            f"/api/v1/user-serving-deployments/{UUID(str(deployment_id))}/invoke",
            json={"payload": payload},
            headers={"Idempotency-Key": key},
            timeout=40,
        )

    def user_serving_invocation(self, deployment_id, invocation_id):
        from uuid import UUID

        return self.request(
            "GET",
            f"/api/v1/user-serving-deployments/{UUID(str(deployment_id))}/invocations/{UUID(str(invocation_id))}",
        )

    def serving_deployment(self, deployment_id):
        from uuid import UUID

        return self.request("GET", f"/api/v1/serving-deployments/{UUID(str(deployment_id))}")

    def serving_deployments(self, project_id, limit=50, after_position=0):
        return self.request(
            "GET",
            "/api/v1/serving-deployments",
            params={"project_id": project_id, "limit": limit, "after_position": after_position},
        )

    def complete_serving(self, deployment_id, values, key):
        return self.request(
            "POST",
            f"/api/v1/serving-deployments/{deployment_id}/completions",
            json=values,
            headers={"Idempotency-Key": key},
            timeout=40,
        )

    def serving_invocation(self, deployment_id, invocation_id):
        return self.request(
            "GET", f"/api/v1/serving-deployments/{deployment_id}/invocations/{invocation_id}"
        )

    def serving_backend(self, deployment_id):
        from uuid import UUID

        return self.request(
            "GET", f"/api/v1/serving-deployments/{UUID(str(deployment_id))}/backend"
        )

    def register_serving_backend(self, deployment_id, profile_id, revision, reason, key):
        from uuid import UUID

        return self.request(
            "POST",
            f"/api/v1/serving-deployments/{UUID(str(deployment_id))}/backend",
            json={"profile_id": str(UUID(str(profile_id))), "revision": revision, "reason": reason},
            headers={"Idempotency-Key": key},
        )

    def revoke_serving_backend(self, deployment_id, revision, reason, key):
        from uuid import UUID

        return self.request(
            "POST",
            f"/api/v1/serving-deployments/{UUID(str(deployment_id))}/backend/revoke",
            json={"revision": revision, "reason": reason},
            headers={"Idempotency-Key": key},
        )

    def issue_invocation_credential(self, deployment_id):
        from uuid import UUID

        return self.request(
            "POST", f"/api/v1/serving-deployments/{UUID(str(deployment_id))}/invocation-credentials"
        )

    def revoke_invocation_credential(self, deployment_id, credential_id):
        from uuid import UUID

        return self.request(
            "DELETE",
            f"/api/v1/serving-deployments/{UUID(str(deployment_id))}/invocation-credentials/{UUID(str(credential_id))}",
        )

    def serving_invocation_disposition(self, deployment_id, invocation_id):
        from uuid import UUID

        return self.request(
            "GET",
            f"/api/v1/serving-deployments/{UUID(str(deployment_id))}"
            f"/invocations/{UUID(str(invocation_id))}/disposition",
        )

    def serving_invocation_recovery(self, deployment_id, invocation_id):
        from uuid import UUID

        return self.request(
            "GET",
            f"/api/v1/serving-deployments/{UUID(str(deployment_id))}"
            f"/invocations/{UUID(str(invocation_id))}/recovery",
        )

    def recover_serving_invocation(self, deployment_id, invocation_id, evidence, key):
        from uuid import UUID

        return self.request(
            "POST",
            f"/api/v1/serving-deployments/{UUID(str(deployment_id))}"
            f"/invocations/{UUID(str(invocation_id))}/recovery",
            json=evidence,
            headers={"Idempotency-Key": key},
        )

    def withdraw_serving_invocation(self, deployment_id, invocation_id):
        from uuid import UUID

        return self.request(
            "POST",
            f"/api/v1/serving-deployments/{UUID(str(deployment_id))}"
            f"/invocations/{UUID(str(invocation_id))}/withdraw",
        )

    def erase_serving_invocation_output(self, deployment_id, invocation_id):
        from uuid import UUID

        return self.request(
            "DELETE",
            f"/api/v1/serving-deployments/{UUID(str(deployment_id))}"
            f"/invocations/{UUID(str(invocation_id))}/output",
        )

    def serving_group(self, deployment_id):
        from uuid import UUID

        return self.request("GET", f"/api/v1/serving-deployments/{UUID(str(deployment_id))}/group")

    def serving_group_events(self, deployment_id, limit=50, after_position=0):
        from uuid import UUID

        return self.request(
            "GET",
            f"/api/v1/serving-deployments/{UUID(str(deployment_id))}/group/events",
            params={"limit": limit, "after_position": after_position},
        )

    def serving_metering(self, deployment_id):
        from uuid import UUID

        return self.request(
            "GET", f"/api/v1/serving-deployments/{UUID(str(deployment_id))}/metering"
        )

    def create_serving_observation_link(self, deployment_id, values, revision, key):
        from uuid import UUID

        return self.request(
            "POST",
            f"/api/v1/serving-deployments/{UUID(str(deployment_id))}/observation-links",
            json=values,
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def serving_observation_links(self, deployment_id, *, after=None, limit=50):
        from uuid import UUID

        return self.request(
            "GET",
            f"/api/v1/serving-deployments/{UUID(str(deployment_id))}/observation-links",
            params={"limit": limit, **({"after": str(UUID(str(after)))} if after else {})},
        )

    def serving_observation_evidence(self, deployment_id, link_id):
        from uuid import UUID

        return self.request(
            "GET",
            f"/api/v1/serving-deployments/{UUID(str(deployment_id))}"
            f"/observation-links/{UUID(str(link_id))}",
        )

    def serving_observation_assessment(self, deployment_id):
        from uuid import UUID

        return self.request(
            "GET",
            f"/api/v1/serving-deployments/{UUID(str(deployment_id))}/observation-assessment",
        )

    def revoke_serving_observation_link(self, deployment_id, link_id, revision, reason, key):
        from uuid import UUID

        return self.request(
            "POST",
            f"/api/v1/serving-deployments/{UUID(str(deployment_id))}"
            f"/observation-links/{UUID(str(link_id))}:revoke",
            json={"reason": reason},
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def serving_meter_source(self, deployment_id, values, key):
        return self._serving_meter_write(deployment_id, "meter-sources", values, 0, key)

    def revoke_serving_meter_source(self, deployment_id, source_id, revision, reason, key):
        from uuid import UUID

        return self._serving_meter_write(
            deployment_id,
            f"meter-sources/{UUID(str(source_id))}:revoke",
            {"reason": reason},
            revision,
            key,
        )

    def serving_usage_draft(self, deployment_id, group_id, lws_uid, *, publisher_id=None):
        from uuid import UUID

        return self.request(
            "GET",
            f"/api/v1/serving-deployments/{UUID(str(deployment_id))}/usage-reports:draft",
            params={
                "group_id": str(group_id),
                "lws_uid": str(lws_uid),
                **(
                    {"publisher_id": str(UUID(str(publisher_id)))}
                    if publisher_id is not None
                    else {}
                ),
            },
        )

    def upload_serving_usage(self, deployment_id, values, revision, key):
        return self._serving_meter_write(deployment_id, "usage-reports", values, revision, key)

    def request_serving_settlement(self, deployment_id, revision, reason, key):
        return self._serving_meter_write(
            deployment_id, "settlements", {"reason": reason}, revision, key
        )

    def serving_settlement(self, deployment_id, request_id):
        from uuid import UUID

        return self.request(
            "GET",
            f"/api/v1/serving-deployments/{UUID(str(deployment_id))}/settlements/{UUID(str(request_id))}",
        )

    def serving_settlements(self, deployment_id, limit=50, after_id=None):
        from uuid import UUID

        return self.request(
            "GET",
            f"/api/v1/serving-deployments/{UUID(str(deployment_id))}/settlements",
            params={"limit": limit, **({"after_id": str(UUID(str(after_id)))} if after_id else {})},
        )

    def attest_serving_settlement(self, deployment_id, request_id, values, revision, key):
        from uuid import UUID

        return self._serving_meter_write(
            deployment_id, f"settlements/{UUID(str(request_id))}/evidence", values, revision, key
        )

    def decide_serving_settlement(self, deployment_id, request_id, decision, revision, reason, key):
        from uuid import UUID

        return self._serving_meter_write(
            deployment_id,
            f"settlements/{UUID(str(request_id))}:decide",
            {"decision": decision, "reason": reason},
            revision,
            key,
        )

    def _serving_meter_write(self, deployment_id, path, values, revision, key):
        from uuid import UUID

        return self.request(
            "POST",
            f"/api/v1/serving-deployments/{UUID(str(deployment_id))}/{path}",
            json=values,
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def preflight_serving(self, deployment_id):
        from uuid import UUID

        return self.request(
            "POST", f"/api/v1/serving-deployments/{UUID(str(deployment_id))}:preflight"
        )

    def stop_serving(self, deployment_id, revision, reason, key):
        from uuid import UUID

        return self.request(
            "POST",
            f"/api/v1/serving-deployments/{UUID(str(deployment_id))}:stop",
            json={"reason": reason},
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def pod_logs(self, lease_id, attempt_id, pod_uid, follow=False, tail=100, seconds=30):
        from uuid import UUID

        from gpu_platform_client.logs import decode

        lease_id, attempt_id, pod_uid = (str(UUID(str(v))) for v in (lease_id, attempt_id, pod_uid))
        if (
            type(follow) is not bool
            or type(tail) is not int
            or not 1 <= tail <= 1000
            or type(seconds) is not int
            or not 1 <= seconds <= 30
        ):
            raise ValueError("invalid bounded log options")
        if self.http.base_url.scheme != "https":
            raise ValueError("logs require HTTPS")
        issued = self.issue_cluster_credential(lease_id)
        try:
            with self.http.stream(
                "GET",
                f"/api/v1/cluster-reader/{lease_id}/attempts/{attempt_id}/pods/{pod_uid}/logs",
                params={"follow": str(follow).lower(), "tail": tail, "seconds": seconds},
                headers={
                    "Authorization": "Bearer " + issued["token"],
                    "Accept": "application/x-ndjson",
                    "Accept-Encoding": "identity",
                },
                timeout=seconds + 5,
            ) as response:
                if response.status_code != 200:
                    raise ApiError(
                        response.status_code, "LogRequestRejected", "로그 조회가 거절됐습니다."
                    )
                if (
                    response.headers.get("content-type", "").split(";")[0] != "application/x-ndjson"
                    or response.headers.get("content-encoding", "identity") != "identity"
                ):
                    raise ValueError("invalid log response")
                yield from decode(response.iter_raw(), pod_uid)
        except (ValueError, UnicodeError, RecursionError, httpx.HTTPError):
            raise ApiError(503, "LogInterrupted", "로그 조회가 완료되지 않았습니다.") from None

    def cluster_gateway(self, lease_id, attempt_id):
        return self.request(
            "GET", f"/api/v1/cluster-access-leases/{lease_id}/attempts/{attempt_id}/gateway"
        )

    def gateway_credential(self, lease_id, attempt_id, binding):
        return self.request(
            "POST",
            f"/api/v1/cluster-access-leases/{lease_id}/attempts/{attempt_id}/gateway:credential",
            json=binding,
        )
