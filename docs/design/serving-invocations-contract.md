# v0.61 — 추론 호출 API·내구 요청·Python/CLI

후속 v0.65: [독립 종료·내구 fence 증거 복구](invocation-recovery-contract.md)를 추가했다. 원래 결과/같은 key의 재전송 금지는 유지하고, 독립 증거 수용 후 그 요청의 slot만 해제한다. 실제 관측/차단 provider 없이 기본 활성화하지 않는다. 아래는 당시 이력이다.

후속 v0.64: [수용 자료 검증·파일 catalog](serving-catalog-contract.md)를 추가하고 CA/credential을 검증한 바이트에 고정했다. 기한에 파일 읽기 시간을 포함하며 실제 GPU 수용·운영 witness는 별도 남는다. 아래는 버전별 이력이다.

후속 v0.63: [backend 등록/회수와 전용 호출 credential](serving-backends-contract.md)을 추가했다. 신뢰 catalog port·등록 세대와 invocation 결합을 구현했지만 실제 수용 검증 catalog adapter는 없고 기본 활성화는 차단한다. 아래는 버전별 이력이다.

후속 v0.62: [호출 철회·출력 삭제·복원 계약](serving-invocation-disposition-contract.md)이 이 문서의 결과 보존/삭제 미구현 부분을 갱신한다. [workstation1 재등록 인계](workstation1-rebuild-handoff.md)에 따라 실제 GPU 시험 gate는 공간뿐 아니라 디스크 I/O 건강 확인을 포함한다. 아래는 v0.61 구현 당시 기록이다.

2026-09-19, 기반 `5c56b9e`, R-04c3a. 현재 사용자 권한과 고정 실행 그룹에 연결된 비스트리밍 completion 경로를 구현했다. [GroupAttempt](serving-groups-contract.md)·기존 quota/Credit는 유지한다. **실제 GPU 엔진 수용과 운영 backend 등록은 아직 미완료이며 기본 backend는 비활성이다.** 새 API가 있다고 실제 추론 서비스가 공개된 것으로 표시하지 않는다.

## 이번 환경 조사

개발 호스트는 `san-Precision-5820-Tower`, 실행 대상은 첨부 kubeconfig의 `local` 테스트 클러스터다. 2026-09-19 01:48:22 UTC 읽기 점검에서 기존 cluster/node/controller UID·Ready·GPU 유휴 조건을 통과했다. 노드 filesystem과 image filesystem 중 작은 여유를 사용했다.

| 노드 | 관측 여유 bytes | 고정 시험 기준 bytes | 판정 |
|---|---:|---:|---|
| workstation1 | 38,367,338,496 | 42,324,851,836 | 기준보다 3,957,513,340 bytes(약 3.69GiB) 부족 |
| spark-6bd6 | 3,666,267,426,816 | 42,694,130,584 | 기준 충족 |

기준은 기존 고정 vLLM 이미지 압축 크기×3+10GiB다. 실제 압축 해제 크기를 측정한 값은 아니며 기준을 임의로 낮추지 않았다. `.local/inference-v061-network-preflight/{environment,preflight}.json`을 보존했다. 최초 sandbox 내 DNS 조회는 실패했고, 네트워크 권한을 가진 읽기 점검으로 위 결과를 얻었다. 클러스터 생성/설치·image pull·GPU 실행·캐시 삭제는 수행하지 않았다. 이 상태는 관측 시점 값이므로 실행 전에 다시 점검한다.

## API와 호출자 권한

| API | 동작 |
|---|---|
| `POST /api/v1/serving-deployments/{id}/completions` | `Idempotency-Key`와 제한 입력을 받아 최대 한 번 전송하고 요청 상태/결과 반환 |
| `GET /api/v1/serving-deployments/{id}/invocations/{request_id}` | 현재 권한을 가진 원래 호출자의 요청 상태/저장 결과 조회 |

입력은 `prompt`(UTF-8 1~16,384bytes), `max_tokens`(1~128, 기본8), `temperature`(0~2, 기본0), `stream=false`다. 사용자 지정 모델·URL·이미지·credential·추가 엔진 옵션은 받지 않는다. 고정 모델 alias는 `trial-model`이며 정해진 engine profile의 모델 파일 수용은 별도다. 서비스 전체 HTTP body 상한64KiB도 유지한다.

현재 local credential과 project membership의 submit 권한을 사용한다. 같은 프로젝트의 다른 사용자도 자신의 요청을 생성할 수 있지만 타인의 생성 결과는 조회할 수 없다. 관리자도 이 API에서 타인의 결과를 우회 조회하지 않는다. 전송 전에는 원래 deployment owner의 현재 submit 권한, workload 철회 이력, `Run`, deployment/group의 `Submitted`, 원래 실행 기한을 확인한다. 성공 결과를 저장·반환하기 직전에도 현재 권한/owner/group을 재검사한다. 철회와 응답 전송 사이의 무한소 경합까지 차단하는 네트워크 취소 보장은 아니다.

조회와 같은 key 재요청도 현재 신원·membership을 검사한다. 완료된 자신의 결과는 엔진 종료 이후에도 조회할 수 있다. API 오류를 포함한 serving 경로에 `Cache-Control: no-store`, `Pragma: no-cache`를 적용한다. 원래 caller별 key 공간을 분리하며 같은 key와 다른 입력은409다. HTTP200은 요청 기록 조회 성공을 뜻한다. 클라이언트는 `state=Succeeded`와 `response`를 확인해야 한다.

## 데이터와 중복 전송 방지

migration038은 `serving_invocations` 하나를 추가한다. 이전001~037을 수정하지 않는다. intent에는 tenant/project/deployment/group/caller, key, 정규화 입력 SHA256, 검증된 두 Pod 신원, deadline을 고정한다. 프롬프트 원문과 엔진 인증키·원격 오류 본문은 저장하지 않는다. **성공 출력은 조회/재전달을 위해 DB에 저장한다.** 저장 결과의 별도 암호화·삭제/보존기간 정책은 이번 범위 밖이다. audit에는 요청/그룹 식별자만 기록한다.

| 상태 | 의미 | 재요청·다음 호출 |
|---|---|---|
| Issued | DB에 전송 의도를 commit, 실제 엔진 효과는 아직 미확정 | 같은 key는 같은 기록 반환; 그룹의 다른 호출 차단 |
| Succeeded | 제한 응답·현재 권한·전후 엔진 신원 검증 후 결과 commit | 같은 key는 저장 결과 반환; 새 key 호출 허용 |
| Unknown | I/O·응답 검증 실패, 또는 Issued 상태로 응답 기한 경과 | 자동 재전송 없음; 그룹의 다른 호출도 차단 |
| Withheld | 응답 후 권한·그룹·Pod 신원·기한 검사 실패 | 출력 미저장, 자동 재전송 없음; 새 호출 차단 |

DB 제약은 caller별 key 유일성, tenant/project/group 관계, intent 불변성, 일회 상태 전이, terminal 결과 수정·삭제 금지를 강제한다. 그룹당 미확정 요청은 최대1개다. 원래 serving 잠금 순서(tenant Credit guard→deployment→group)를 사용하고 **외부 엔진 I/O 동안 DB transaction/잠금을 유지하지 않는다.** quota/Credit 테이블은 잠금 순서를 위한 조회 외에 변경하지 않는다.

전송 의도 저장에 실패하면 엔진을 부르지 않는다. 전송 이후 API 종료, 엔진 응답 유실, 결과 저장/audit 실패 시 남은 intent를 재전송하지 않는다. 성공 commit 뒤 HTTP 응답이 유실되면 같은 key로 저장 결과를 받는다. 프로세스 재시작은 안전하지만 DB의 과거 backup으로 rollback한 후 자동 전송 재개까지 보장하지 않는다. 그런 복구는 호출을 정지하고 독립 대조해야 한다. 기한 경과 Issued는 조회에서 Unknown으로 표시하며 원래 기록/미확정 slot을 유지한다.

Unknown/Withheld 해소를 위한 임의 reset API는 없다. 현재 제한 profile에서는 해당 그룹의 추가 호출을 멈추고 조사·종료한다. 이는 미확정 요청이 계속 엔진을 소비할 가능성을 보수적으로 다루는 정책이다. 단일 API가 아니라 공유 PostgreSQL의 잠금/unique index로 경합을 제어하지만 운영 처리량/HA 수용을 뜻하지 않는다.

## backend·엔진 신원·기한

`CompletionBackend`는 현재 검증된 두 rank의 witness와 단일 completion 전송을 담당한다. witness는 group/LWS UID, 서로 다른 Pod UID2개, 모델 alias, 최근5초 관측 시각을 포함한다. 호출 전후 UID 집합이 같아야 출력이 수용된다. backend 구현자는 실제 모델 파일·엔진·rank와 전체 owner UID graph를 검증해야 하며 단순 Pod Ready를 witness로 바꾸면 안 된다. **이번 시험의 witness는 명시적인 모의 구현이고 실제 등록 경로는 제공하지 않는다.**

`PinnedCompletionBackend`는 고정 group/LWS UID·HTTPS origin·CA SHA256·별도 private invocation token 파일을 사용한다. API 사용자 token을 엔진으로 전달하지 않는다. 환경 proxy·redirect·HTTP 재시도를 사용하지 않고 `/v1/completions` 한 경로에만 전송한다. JSON/identity 인코딩·1MiB 응답 크기, 단일 choice·모델·종료 사유·출력64KiB·token 수/합계를 검증한다. TLS 자체가 엔진 수용이나 rank 증거를 대신하지 않는다.

요청 deadline은 `min(원래 그룹 deadline, 현재 시각+30초)`이며 호출로 그룹 시간을 연장하지 않는다. HTTP 각 I/O 대기는 최대10초 또는 잔여 시간, 스트림은 monotonic 기한을 대조한다. 이미 시작된 blocking read가 남은 기한을 초과할 수 있어 최종 시각도 재검사하고 늦은 출력을 전달하지 않는다. 이 로컬 timeout은 서버 측 생성 취소·GPU 반환·독립 fencing을 보장하지 않는다. token usage는 응답 진단 필드이며 내부 Credit에 별도 차감하지 않는다. 기존 GPU 할당 시간 회계가 계속 적용된다.

기본 `DisabledCompletionBackend`는 신규 요청의 durable issuance 이전503을 반환한다. 공개 활성화 설정·backend 등록·endpoint 발견은 없다. 테스트에서만 `create_app(..., completion_backend=...)`로 명시 주입한다. `serving=false`, deployment의 `execution_enabled=false`, `endpoint=null`은 유지한다. capability `serving_invocations=experimental-contract-backend-disabled-v1`은 계약 구현을 표시한다.

## Python·CLI

```python
result = client.complete_serving(deployment_id, {"prompt": "The capital of France is"}, "request-001")
receipt = client.serving_invocation(deployment_id, result["id"])
```

```bash
gpuctl serving complete DEPLOYMENT_ID completion.json --key request-001
gpuctl serving invocation DEPLOYMENT_ID REQUEST_ID
```

CLI는 프롬프트를 명령행 인자가 아닌 JSON 파일에서 읽는다. 파일 예시는 [completion.json](../../examples/completion.json)이다. 성공 출력은 CLI stdout으로 나오므로 사용자 셸의 리다이렉션/보존은 별도 관리한다. Python client의 이 호출만40초 HTTP timeout을 사용하며 자동 재시도하지 않는다.

## 검증과 요구 추적

실제 임시 PostgreSQL, API TestClient, loopback TLS 모의 엔진, 실제 HTTP/Python client/별도 CLI로 검사한다. 시험 수와 최종 결과는 [검증 JSON](../evidence/serving-invocations-2026-09-19.json)을 따른다. [호출 시험](../../tests/test_serving_invocations.py), [TLS 시험](../../tests/test_completion_backend.py), [CLI 시험](../../tests/test_serving_invocations_cli.py), [populated037 업그레이드](../../tests/test_serving_invocations_upgrade.py).

| 요구/티켓 | 구현·검증 범위 | 남은 수용 |
|---|---|---|
| FR-02/03/05/26·UR-02 / R-04c3a | API/Python/CLI, 현재 ACL, caller별 결과, audit·no-store | 운영 invocation audience/OIDC·전용 역할 |
| FR-49/50/87 / R-04c3a | 그룹 결합·고정 엔진 transport·전후 두 Pod 대조·요청/결과 계약 | 실제 GPU 모델 수용·신뢰 backend 등록·운영 endpoint |
| FR-07/14/15/16 | 그룹 시간 연장0·Credit/예약/원장 불변·Unknown 보존 | 독립 생성 취소/물리 반환/할당 회계 |
| FR-75 부분 / NFR-01/03 | 그룹당 미확정1개, 입력/출력/token 한도, 동시 중복/재시작·DB 장애 | caller별 속도/일별 token 정책, 운영 부하/HA |

## 다음 구현·수용 순서

1. **R-04b-GPU**: workstation1 여유 확보 뒤 기존 [실제 시험 실행기](inference-trial-contract.md)로 새로운 preflight→두 노드 모델 파일/rank→인증 실패·정상 생성→worker 재생성→UID 정리·GPU 유휴 재관측. 기존 실행 기록을 덮어쓰지 않는다. 혼합 TITAN RTX/GB10 엔진 호환은 미확인이다.
2. **R-04c3b**: 실제 수용된 profile을 backend 등록/회수·전용 invocation audience에 결합하고, 그룹 withdrawal·호출 중 취소·Unknown 조사/복구를 연결한다. 현재 모의 witness를 실제 authority로 주입하지 않는다.
3. **R-04c2b2 후속**: 실제 allocation authority·독립 deadline/fencing·반환 증거와 원장 연결 후 공개 실행 gate를 검토한다. 기존 C-OBS-03c는 후속 운영 보완으로 유지한다.
