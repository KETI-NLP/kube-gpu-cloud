# v0.192 installed-release local user journey

2026-09-27 KST. [현재 상태](status.md),
[검증 기록](../evidence/release-installed-user-journey-v0192-2026-09-27.json),
[남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.

## 범위

v0.191은 lock에 묶인 dependency wheel 31개와 제품 wheel 7개를 빈 venv에 완전 offline 설치했지만,
설치한 제품이 실제 DB/API/worker/CLI 사용자 여정을 수행하는지는 확인하지 않았다. 이번 변경은 그 설치 verifier에
명시적인 `--run-user-journey` gate를 추가한다. 이 gate는 complete wheelhouse 입력에서만 열리고 같은 임시 venv의
console entry point만 실행한다. source-tree `PYTHONPATH`나 개발 dependency bridge는 사용하지 않는다.

검증기는 별도의 새 `/tmp` PostgreSQL을 Unix socket 전용으로 시작하고 설치된 `gpu-platform-server init`으로
schema061과 local identity를 만든다. 설치된 API를 실제 loopback HTTP process로 시작한 뒤 설치된 `gpuctl`로 다음을
수행한다.

1. 운영자 token으로 immutable image·CPU0 GPU 정책을 revision/CAS와 idempotency key로 게시한다.
2. 사용자 token으로 private argv가 있는 workload draft를 제출하고 일반 응답에서 argv가 redaction되는지 확인한다.
3. owner 전용 raw spec, read-only preflight와 `execution_enabled=false`/`Unpriced`를 확인한다.
4. 다른 프로젝트 사용자는 동일 ID를 404로만 보며, 설치된 worker의 bounded `--once`를 실행한다.
5. revision1 취소 뒤 다른 key의 stale revision1 취소가 실패하는지 확인한다.
6. API를 종료·재시작하고 현재 `Cancelled` 상태와 최초 제출 key의 historical idempotency response를 함께 확인한 뒤
   worker를 다시 시작한다.

성공 receipt는 설치 검증의 lock/requirements/dependency/product manifest와 사용자 여정 결과를 한 문서에 묶어
owner-private O_EXCL/fsync로 기록한다. credential, DSN, workload ID와 private argv는 receipt에 넣지 않는다.

## 경계

이 여정은 P2의 **동일 설치 로컬 기반**만 수용한다. local fixture bootstrap이며 DB-owner operating bootstrap,
OIDC/실제 IdP, pilot TLS listener, managed DB, systemd/service account, LWS/Volcano, GPU, 제한 kubeconfig, usage 정산,
backup/restore 수용이 아니다. 정책·workload·audit·idempotency control metadata는 새 fixture에 기록되지만 Credit hold,
원장, usage/release와 production accounting write는 없다. API 404나 취소를 물리 반환 또는 fence 증거로 사용하지 않는다.

기존 v0.189 제품 wheel은 이후 제품 package source가 바뀌지 않았으므로 그대로 사용했다. 이번 변경은 repository
verification script와 tests/docs뿐이며 `uv.lock`, SQL001..061과 7개 제품 package source를 변경하지 않는다.

## 시험

신규/확장 계약·통합 시험은 **29/29**, release install·사용자 workload·pilot TLS migration/bootstrap·Credit CLI를
묶은 관련 시험은 **107/107 통과**했다. 모든 DB 시험은 새 `/tmp` fixture다. 최신 전체 수집은 239파일·4,735건이며
4,735건 전체를 이번 단계에서 실행한 것은 아니다. 직전 전체 실행은 v0.189의 4,706/4,706이다.

완전 offline 실제 실행은 dependency31+제품7 설치, `pip check`, module7, CLI23에 이어 위 사용자 여정을 통과했다.
최초 sandbox 실행은 `/tmp` Unix socket 생성이 `EPERM`이라 통과로 세지 않았고, 승인된 동일 호스트 실행에서
재검증했다. 초안은 policy envelope와 direct-script import 경로를 잘못 조립해 실패했으며 공개 CLI 계약과 두 실행
형식을 맞춘 뒤 전체 관련 시험과 최종 artifact 실행을 다시 통과했다.

다음 독립 로컬 티켓은 같은 설치에서 Credit/rate와 bounded CPU 실행·진척/ETA·worker 재시작·최종 정산을 연결하는
P2 사용자 실행 여정이다. 실제 입력이 제공되면 우선순위는 여전히 P1-O3/P1-V1 real authority→동일 user LWS→기존
settlement, 이어 P1-V2 GPU다. 그 뒤 승인된 host/managed DB의 P2-D1과 P3 배포·복원 수용을 수행한다.
