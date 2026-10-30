# 실제 gateway 위치 승인과 격리 runtime 사전검사 연결

2026-10-30 · 기준 `b429db69fe33b89b9b79d4bd3e463d7d87c9562a` · v0.829 후속 / schema066 유지.
[검증](../evidence/operating-gateway-scoped-placement-2026-10-30.json) · [현재 상태](status.md) ·
[기존 gateway 설치](operating-pilot-gateway-install.md).

## 이번에 해결한 문제

기존 TLS Draft를 실제 전용 gateway의 v2 binding에 연결했다. 이어 양 노드의 설치물을 읽어
위치 승인의 `nvidia` handler와 실제 설치된 `gpu-platform-scoped` handler가 다르다는 것을 확인했다.
기존 collector는 항상 scoped handler만 검사했으므로 선택한 handler가 달라도 사전검사가 통과할 수 있었다.
이를 드라이버·host 설정·권한 전면 확대 문제가 아닌 **선택한 실행 경로의 정합성 결함**으로 보정했다.

새 handler alias나 RuntimeClass를 만들지 않았다. 원래 존재하는 격리 RuntimeClass와 기존 canonical RBAC 설치기를 사용하고,
같은 placement의 generation1→2를 기존 현재 권한/CAS/멱등 API로 기록했다. generation1과 옛 HTTP Draft/profile은 보존했다.
새 회계기·SQL migration·직접 SQL 수정·Unknown/Credit/호출 slot 해제는 없다.

| 연결 | 실제 현재 값 |
| --- | --- |
| 사용자 TLS Draft | `b82a1639-bccb-4102-9bce-333ed9d4e718`, revision1, 미예약 |
| 위치 승인 | `83d2085f-c479-40ee-8ce8-98271fdade66`, generation2, 예상 Reserved revision2 |
| gateway | `gpu-platform-serving-gateway-v0829`, 기존 API Pod UID `b0693972-9802-4b73-aa0f-5f8e97e2fee9` |
| RuntimeClass | `gpu-platform-scoped`, UID `9aba8580-3e6b-4b5c-aa3f-4c5c77996a4f`, handler `gpu-platform-scoped` |
| 실행영역 | 기존 Ready5 `888ee4ce-dc85-4d2f-b87e-89210b0b9a2b` / `gpu-platform-p-bcaf287b-888ee4cedc85` |
| 설치물 | 중앙 `41b8353f`, host `18c45577`, gateway `fa36542f` 유지·재설치/회전0 |

## collector 계약과 권위 경계

`scripts/probe_runtime_pre_reservation_inputs.py`의 기존 세 필드
`prefix`, `manifest_sha256`, `boot_id` 입력/출력은 그대로 유지한다.
새 명시 입력은 그 세 필드에 아래 두 필드를 **함께** 추가한다.

```json
{
  "profile": "gpu-platform-pre-reservation-runtime-class/v1",
  "runtime_class": {
    "contract": "user-serving-runtime-class-v1",
    "object": {"name": "gpu-platform-scoped", "uid": "현재 placement의 실제 UID"},
    "handler": "gpu-platform-scoped"
  }
}
```

위 예시 UID 문구는 실제 입력이 아니다. 호출자는 현재 placement와 실제 Kubernetes RuntimeClass의 UID/handler를 독립적으로 대조하고,
같은 binding 전체를 전달한다. collector는 기존 typed binding과 정확한 입력 모양을 검사·복사한 뒤,
기존 `runtime_handler_options`로 **그 handler의 원래 native backend/options**를 검사한다.
부분 입력·다른 profile·알 수 없는 필드·잘못된 UID/handler는 legacy fallback 없이 거절한다.
기존 legacy 입력은 원래 고정 scoped 검사를 유지한다.

명시 입력의 추가 출력 `runtime_handler_preflight`는 선택 binding·읽은 config SHA·호환 여부와
`allocation_fence_release_accounting_authority=False`를 담는다. collector 자체는 Kubernetes 자격/승인 권한을 얻지 않는다.
선택 RuntimeClass의 실제 UID 확인은 호출자의 독립 읽기이며 config 호환성은 node-side 읽기다.
둘 다 원래 live FD custody·할당·fence·GPU 반환·정산 근거가 아니다.
원래 `original_native_lifetime_FDs_obtained=False`, `native_authority=False`, `host_writes=0`을 유지한다.

이 변경은 공개 읽기 전용 collector 전달물이다. 제품 wheel/host native ELF/config를 바꾸지 않으므로
이미 완료한 host/중앙/gateway 재설치나 source epoch 회전을 반복하지 않는다.

## 실제 pilot 검증

같은 프로젝트/정책2/Ready5 scope에서 공식 installed CLI 총44회를 실행했다.
42회 exit0, 일반 사용자의 운영자 전용 placement-check 두 번은 예상한 Forbidden/exit3다.
최초 generation1과 수정 generation2 각각의 정확한 재전송 결과가 원래 결과와 같다.
운영자 placement-check는 실제 의존성을 관측했으나 admission/reservation/execution은 모두 False다.
최종 읽기에서 같은 Draft·scope·정책·quota·Credit·옛 HTTP Draft/profile이 유지됨을 확인했다.

기존 scope owner/현재 소비자 UID를 대조하는 `serving_catalog_scope_access.py`의 prepare→execute를 재사용했다.
gateway의 scoped RuntimeClass용 canonical route10(suffix `01dc87d1b792`)과 원래 agent-execution의
member graph GET 전용4(suffix `b6306dc4d923`)를 생성했다. 두 journal의 정확 replay는 POST0/DELETE0다.
기존 nvidia용 중앙 route10·gateway route10의 UID/rules20은 독립 재조회로 보존을 확인했다.
원래 nvidia RuntimeClass·role/binding을 덮어쓰거나 wildcard/host 권한을 추가하지 않았다.

실제 gateway API/worker 각자의 projected 신원으로 SSR2, scoped RuntimeClass 실제 GET/UID/handler를 확인했다.
SSAR2허용/6거절은 지정 이름 GET 허용·다른 이름 GET/전체 list/지정 이름 patch 거절이다.
원래 nvidia 이름 GET 권한을 보존했으므로 이를 거절됐다고 보고하지 않는다.
member GET4는 원래 owner/journal과 독립 UID/rules 검사이며 아직 실행 Pod의 자기 자격 여정 수용은 아니다.
Kubernetes token을 밖으로 반출하지 않았고 own 임시 제품 token2·scope 역할 DSN/forward를 정리했다.

workstation1과 Spark에서 원래 helper/UID/boot·18c prefix/manifest를 고정한 공개 collector를 메모리로 전달했다.
두 노드 각각 잘못된 실제 `nvidia` binding은 exit1/`PreReservationInputsRejected`,
현재 `gpu-platform-scoped` binding은 exit0/정확 config SHA/host_writes0으로 확인했다.
별도의 legacy 읽기도 각각 exit0이었다. 실행·source 키·native bootstrap·BPF/NRI·GPU 호출/계산·서비스 변경은 없다.
이때 native root는 양쪽 모두 없었고 원래 native lifetime FD를 취득하지 않았다.

같은 DB를 읽는 새 installed worker 역할에서 active group 후보0을 읽었다. claim/reconcile/dispatch는 호출하지 않았다.
기존 중앙 user-serving-worker와 새 gateway worker는 둘 다 실행 중이다. 후보0은 미래 경쟁이 없다는 보장이 아니다.
기존 worker의 후보 선택은 catalog별 소유권 분할이 아니며 잘못된 catalog의 health reconciliation이 실행을 방해할 수 있다.
따라서 **첫 실제 GroupAttempt 전** 원래 idle user-serving-worker 하나만 현재 UID/RV/replica CAS로 전환하여
적합한 worker 한 개만 소비하게 해야 한다. 이번에는 replica·worker spec·중앙 API/archive/DB/PVC를 바꾸지 않았다.
새 다중 gateway/HA 기능이나 별도 명령 원장을 추가해 이 인계를 대신하지 않는다.

## 로컬·설치 시험과 보존

같은4,575 source SHA의 관련8전체파일 **194수집/194실행/194통과(신규11)**,
실패/오류/skip0·경고2·pytest/runner exit0·새 `/tmp` PG pidfile0이다.
명시/legacy 모양·깊은 복사·carrier·다른 handler/잘못된 선언의 사전 거절과 기존 handler/운영 member 경로,
위치 승인 현재 권한/CAS/불변 이력·정확 replay·경쟁·registry 재시작·기존 owner/회계 snapshot 보존을 포함한다.
설치7wheel/31의존성·gateway와 같은928/fa36542f 환경에서 신규11개를 별도 재검증했다.
제품 source bridge0이며 공개 collector와 TEST 의존성만 개발 경로를 사용했다. 이 재검증 수는194에 가산하지 않는다.
전체 **32,711은 이전32,700 ID 유지+신규11의 수집만**이며 전수 실행/통과0이다.

예비 신규 시험은 TEST capsule의 구형 prefix 때문에9통과/2실패였다. TEST 선택 prefix만 현재 설치 계약에 맞췄다.
첫 관련 실행188통과/Go setup6오류는 삭제된 옛 `/tmp` 모듈 경로 참조였고,
다음126통과/setup68오류는 sandbox의 자기 process/Unix socket 제한이었다.
현재 환경 복구 문서의 backup Go cache·offline 환경과 새TMP PG/자기 process가 허용된 실행으로
**같은 제품·시험 코드를 바꾸지 않고** 최종194개 전체를 다시 실행했다. 예비 결과는 최종 수에 합치지 않는다.
보존35DB를 시작하거나 migrate하지 않았고 실제 cluster/GPU를 로컬 fixture에 연결하지 않았다.

Ruff/format2·mypy1·diff, SQL001..066/uv.lock·원본11/동결45 hash를 확인했다.
직전 gateway audit397참조도 모두 원래 SHA를 유지한다. 이번 비공개 감사는247참조,
SHA `eeb646fdabd1c36db6610ac50e198878666e7423a003bbb8e7a25b5f987d01b2`다.
원문은 `.local/regression-evidence/operating-gateway-placement-20261030/`에 보존하고 비밀/자격은 출력·커밋하지 않는다.

## 다음 필수 개발·시험

1. 같은 generation2/TLS Draft와 source4 revision2를 재사용한다. 실행 직전 현재 권한/TTL/UID를 재검사하고,
   위 단일 소비자 인계와 원래 중앙 runtime-member/운영 심사 경로의 v2 호환성을 확인한다.
   필요한 원래 UID/CAS 변경만 적용하며 완료한 설치·초안·placement·회전을 반복하지 않는다.
2. 원래 bootstrap/live FD custody와 pre-grant operating policy/pin/NRI를 연결한다.
   이번 읽기 pin을 실제 열린 lifetime FD로 간주하거나 삭제된 `/tmp` 자료를 복원한 것으로 간주하지 않는다.
3. 같은 실제 두 노드 GPU/LWS·실제 groupID의 완전 runtime 네트워크 정책·사용자 TLS 호출을 실행한다.
   같은 source/raw/archive/head/ACK/current·유실/재전송/재시작과 독립 심사→기존 원자 usage/release/원장/Credit 정산→정산 후 claim을 검증한다.
4. 지원 다중노드 수용과 동일 설치 P2 사용자/제한 자격/중지·복구→P3 배포/장애·백업 복원/RPO-RTO/RC·최종 고정 전수를 완료한다.

이번 실행영역 Pod0/LWS0·예약/GPU/정산/claim0이다. 읽기 성공·Ready·API404·Pod 종료·관측 누락을 물리 반환/fence로 해석하지 않는다.
운영 반환은 원래 device ownership 계약이며 보편적인 driver backing 증명으로 확장하지 않는다. 첫 배포판은 미완료다.
