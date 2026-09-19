"""Private fixed-origin completion transport. No endpoint discovery or engine acceptance is implied."""

import hashlib
import json
import time
from datetime import UTC, datetime
from uuid import UUID

from gpu_platform.adapters.lws_runtime import LwsHTTPS
from gpu_platform.adapters.object_provider import private_read
from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving_invocations import CompletionInput


class PinnedCompletionBackend:
    def __init__(
        self,
        server,
        ca_file,
        ca_sha256,
        token_file,
        group_id,
        lws_uid,
        witness,
        *,
        token_sha256=None,
        ca_pem=None,
    ):
        self.group_id, self.lws_uid = str(UUID(group_id)), str(UUID(lws_uid))
        self.token_sha256 = token_sha256
        # Reuse the reviewed fixed-origin TLS/CA configuration, never its Kubernetes paths.
        self.transport = LwsHTTPS(server, ca_file, ca_sha256, token_file, ca_pem=ca_pem)
        self.prove = witness

    def close(self):
        self.transport.close()

    def bound(self, group):
        if str(group["id"]) != self.group_id or str(group["lws_uid"]) != self.lws_uid:
            raise Problem("ServingEngineUnverified", 503, "고정 backend의 실행 그룹이 다릅니다.")

    def witness(self, group):
        self.bound(group)
        return self.prove(group)

    def complete(self, group, request_id, body, deadline):
        self.bound(group)
        request_id = str(UUID(request_id))
        body = CompletionInput.model_validate(body).model_dump()
        remaining = (deadline - datetime.now(UTC)).total_seconds()
        if not 0 < remaining <= 30 or deadline > group["deadline"]:
            raise Problem("ServingInvocationExpired", 409, "추론 요청 기한이 만료되었습니다.")
        end = time.monotonic() + remaining
        try:
            raw = private_read(self.transport.token_file, 16384)
        except (OSError, ValueError):
            raise ValueError("private invocation credential file required") from None
        if self.token_sha256 and hashlib.sha256(raw).hexdigest() != self.token_sha256:
            raise ValueError("invocation credential changed")
        credential = raw.decode("ascii").strip()
        if (
            not credential
            or len(credential) > 16384
            or any(not 33 <= ord(c) <= 126 for c in credential)
        ):
            raise ValueError("invalid invocation credential")
        remaining = min(end - time.monotonic(), (deadline - datetime.now(UTC)).total_seconds())
        if remaining <= 0:
            raise Problem("ServingInvocationExpired", 409, "추론 요청 기한이 만료되었습니다.")
        with self.transport.http.stream(
            "POST",
            "v1/completions",
            json={"model": "trial-model", **body},
            timeout=min(10, remaining),
            headers={
                "Authorization": "Bearer " + credential,
                "Accept": "application/json",
                "Accept-Encoding": "identity",
                "X-Request-Id": request_id,
            },
        ) as response:
            if (
                response.status_code != 200
                or response.headers.get("Content-Encoding", "identity") != "identity"
                or response.headers.get("Content-Type", "").split(";", 1)[0].strip()
                != "application/json"
            ):
                raise Problem(
                    "ServingCompletionUnavailable", 502, "유효한 추론 응답을 받지 못했습니다."
                )
            raw = bytearray()
            for chunk in response.iter_raw():
                if time.monotonic() >= end or len(raw) + len(chunk) > 2**20:
                    raise Problem(
                        "ServingCompletionLimit", 502, "추론 응답의 크기 또는 기한을 넘었습니다."
                    )
                raw.extend(chunk)
            if time.monotonic() >= end:
                raise Problem("ServingInvocationExpired", 504, "추론 응답 기한이 만료되었습니다.")
            result = json.loads(raw)
            if not isinstance(result, dict):
                raise ValueError("object completion required")
            return result
