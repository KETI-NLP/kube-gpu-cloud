# 같은 R2 gateway 실제 설치·TLS/인증·제한 접근 수용

2026-10-31 · 기준 `9f652e6b` / v0.829 후속 / schema066.
[검증](../evidence/operating-r2-gateway-acceptance-2026-10-31.json) ·
[원래 R2 scope/Draft](operating-r2-user-foundation.md).

## 실제 완료와 현재 경계

기존 R2 DB/분리 역할·정책2·TLS Draft63059bb3/revision1·scope c8829f0a/Ready15를 재사용했다.
새 DB/tenant/project/source나 GPU 예약을 만들지 않았다. 기존 중앙 API에 label만 붙이지 않고,
단일 container/무init/UID10001/RO root/capability ALL drop·GPU0인 전용 gateway를 실제 구성했다.

| 항목 | 실제 대상 |
| --- | --- |
| namespace | `gpu-platform-serving-gateway-v0829-r2` / UID `0a999940-1b9c-474c-9320-e09984a6a8dc` |
| gateway ID | `e22a4b01-9832-4978-8446-0767105a4b2f` |
| API Pod | `gpu-platform-api-74fc749f44-8xqzn` / UID `7efe7917-a9d6-41bf-8a19-880d6ac51835` |
| worker Pod | `gpu-platform-user-serving-worker-5cb57d8b5b-bfngp` / UID `a11db62e-1094-4dca-bff4-ab0d13bb0fb5` |
| image | 기존 `gpu-platform-pilot-runtime:local-v0829-operating-3ab4e1747590` / config `sha256:b5739da9e953f448d6f566aa1dab3b32b5c4fe2c8b4723148e2c55f2d92177a1` |
| 실제 외부 경로 | 개발 호스트 `10.1.92.1` → workstation1 `10.1.92.11:31444` / 고정 DNS·SNI·CA |
| API CA SHA | `20c15f42a64a5b3f9c5f18ecf8c80184eee055654149c53af48a9af585220bb7` |

현재 gateway22객체와 **기존 nvidia 조회용 canonical route10**, 총32객체의 원래 UID/body를 독립 GET 대조했다.
자동 생성된 Pod/ReplicaSet/default SA는32에 더하지 않는다. 두 원래 Pod Ready/restart0·일반 서버/worker child 각1이다.
이 결과는 CPU 제어 경로 수용이며 **native GPU 실행 준비 완료가 아니다**.
현재 native 경로에 필요한 `gpu-platform-scoped` 조회용 권한 교체는 아래 승인 경계에 남는다.

## 기존 공식 설치 경로와 분리 역할

현재 환경/권한·새 이름/NodePort 가용성·R2 scope/Draft/정책 TTL·quota/Credit0을 먼저 확인했다.
원래 node/helper/boot·R2 API/worker/DB UID를 재검사하고 native API `10.1.92.12:6443`의 CA/IP 이름 TLS를 **무자격** 검증했다.
이미 실행 중인 R2 API와 같은933/3ab image를 사용했다. image 빌드/반입·host933/FIRST/cache 설치를 반복하지 않았다.

공개 `release_pilot_serving_gateway.prepare_inputs/initial`로 소유자 전용 입력을 렌더하고,
같은 bundle SHA/target/subject/불변 journal의 공식 CLI **initial→bind→access→activate 4phase exit0**을 수행했다.
initial18 + 자기 namespace 이름 GET2 + 실제 Pod UID에 봉인한 immutable 설정 Secret2 =22객체다.
원래 Deployment→ReplicaSet→Pod·image/config ID를 확인했고 불확실한 CREATE 재발행이나 외래 객체 채택은 없었다.
원래 install-history의22개 intent/Created와 hash chain을 재검증했다.

기존 R2의 API·user-serving-worker DB 역할만 재사용했다. 각 Pod에는 자기 DSN만 있으며
worker에는 API 개인키/cursor가 없다. 원래 issuer/audience/client/subject와 분리 역할·기존 중앙 회계 경로를 유지한다.
새 API/engine TLS는 이 gateway와 같은 실행영역에 한정해 생성·봉인했다.
기존 R2 Secret의 비 release/config·manifest·DB Pod·PVC2·node/native/기존 pilot은 보존했다.
gateway에는 archive를 새로 mount하지 않았으며 원래 중앙 observation archive를 유지한다.

정책은 frontend10.1.92.1/32와 고정 DNS·DB·native Kubernetes·OIDC peer/port만 선언한다.
DB/OIDC는 원래 Pod UID/IP·CA·Service 이름/SNI를 고정하며 토큰을 JWKS 요청에 전달하지 않는다.
실제 worker→같은 살아 있는 API Pod:8443 연결은 timeout으로 차단됐고 외부 허용 frontend는 성공했다.
이 한 음성 시험을 모든 주소·모든 CNI 장애의 수용으로 확대하지 않는다.
GroupAttempt가 없으므로 아직 **bootstrap 정책**이며 실제 groupID의 완전 runtime 정책은 미수용이다.

## 실제 인증·제한 자격·현재성

- 새 gateway의 installed gpuctl10회: 정상 사용자/운영자/Draft/scope/quota/Credit/placement 목록7개 exit0,
  만료/audience 오류2개 `Unauthenticated`·사용자 운영자 목록1개 `Forbidden`, 각각 현재 CLI exit3이다.
- 개발 호스트의 실제 NodePort 경로에서 정상 사용자200·만료401·잘못된 audience401을 확인했다.
  자격 없는 readiness200, 잘못된 CA/이름 각각 TLS 실패·HTTP000도 확인했다. port-forward로 대체하지 않았다.
- 실제 API/worker의 자기 projected token으로 SSR2·SSAR12를 수행해 **4허용/8거절**을 확인했다.
  해당 실행영역 LWS create/지정 TLS Secret GET은 허용, R2 private Secret GET·DB Pod exec·node PATCH·ClusterRole CREATE는 거절됐다.
- 자기 role 파일0700/0600·자기 DSN만·worker API 개인키/cursor 부재와 일반 child 각1을 확인했다.
  원래 Pod 안의 route token 파일이 owner/mode를 유지하며 원자 교체된 것을2곳 확인했다.
  **파일 복사 갱신은 실제 JWT 만료/재발급 수용이 아니다.** token 내용은 반출하지 않았다.
- R2 중앙 원래 API의 GET5 전후 각1묶음으로 같은 scope Ready15/Draft1/정책2·6quota 예약0·자기 Credit hold0을 확인했다.
  기존 pilot GET5의 ExecutionUnknown6/ApiAbsent·예약 active/미반환 검증·Unknown180/정산0·6quota GPU2/2도 유지했다.

제품 시험 token은 원래 R2 issuer/key/kid로600초만 발급해 메모리→stdin→자기 API tmpfs에만 전달하고 제거했다.
Kubernetes 관리자 token을 다른 Pod로 전달하거나 새 host token 파일을 만들지 않았다.
catalog의 원래 gp_serving_scope_worker 역할·verify-full loopback 전달3개는 원래 handle로 terminal 확인,
자기 `/tmp` DSN/CA6개는 inode 확인 후 정리했다. 원래 bundle/키/원문/내구 이력은 보존한다.

## RuntimeClass 정합성: 제안만 완료·추가 보안 변경 미실행

처음 연결한 canonical route10은 기존 `nvidia` RuntimeClass **GET-only** 경로였다.
현재 native 실행의 설치 handler는 **gpu-platform-scoped / UID9aba8580-3e6b-4b5c-aa3f-4c5c77996a4f**이므로
이 권한을 그대로 실제 native 준비 완료라고 표시할 수 없다. 현재 placement/예약/실행은0이다.

현재 scoped 대상의 canonical10을 **읽기 전용 metadata 확인·로컬 렌더만** 했고,
기존10과의 정책 차이는 `runtimeclasses` GET의 이름 `nvidia`→`gpu-platform-scoped` 한 rule뿐임을 확인했다.
SA/실행영역/LWS 동사/나머지 명명 읽기 권한은 같다. 새 이름/roleRef는 canonical seed에 따라 달라진다.
새10 설치·검증 뒤 이번에 만든 미사용 기존10만 원래 UID 조건으로 철회하는 계획은
**자동 안전 검토가 추가 persistent RBAC 생성·철회 범위로 판정해 프로세스 생성 전에 차단**했다.
더 높은 kubeconfig가 필요한 것이 아니다. 현재 설치 권한은 preflight에서 확인했다.

차단을 우회하거나 다른 도구로 같은 변경을 수행하지 않았다.
새 scoped10은 최종 GET에서도 모두 부재·scoped catalog prepare/execute/철회0이며 기존 generic10은 보존했다.
같은 R2 대상·정책 차이1개·기존10 UID 철회·노드/handler/기존 pilot/DB/GPU 불변의 **명시적 범위 확인을 요청했다**.
응답 없이 승인됐다고 간주하지 않는다. 승인 전 native placement/예약/새 source/실행으로 건너뛰지 않는다.

## 실패 구분·회귀·증거 보존

첫 route 렌더는 보호 backup 경로를 직접 출력 대상으로 사용해 기존 `/tmp` 전용 조건에서 쓰기 전에 거절됐다.
공식 `/tmp` 렌더→소유자 전용 backup 후 사용으로 보정했다. 또 첫 실제 CLI 검증 래퍼는 옛 거절 exit1을 기대했다.
원래10개 응답은 정상7/예상 거절3이었으며 현재 typed exit3/오류 code로 재검증했다.
**CLI10을 반복하지 않고** 미실행 외부 TLS 단계만 별도로 이어갔다. scoped 렌더 래퍼의 실행 전 치환 단언도 보존했다.
이 로컬 준비/단언 실패와 안전 검토 차단을 실제 API 실패나 회귀 통과 수로 합산하지 않는다.

동일4,680 source SHA의 gateway/network/catalog/route 생성·정리 **5전체파일 125수집/125실행/125통과**다.
실패/오류/skip/잔여 TMP PG0·신규TEST0·제품/운영 도구/TEST/SQL 변경0이다.
새 `/tmp` PostgreSQL·TEST Kubernetes의 CAS/멱등성·응답 유실·재시작·권한/UID 변경·정리 조건을 검증했다.
실제 GPU나 allocation/fence 권위로 해석하지 않는다. 실제 CLI/SSR/SSAR는 pytest 수와 별도다.
최신 전체 **33,759는 직전 수집 이력**이며 이번 전체 수집/전수 실행·통과0이다. 동일 non-doc source/관련125 ID 대조를 수행했다.

SQL001..066·uv.lock·원본11/동결45·보존35DB를 유지했다.
비공개 `.local/regression-evidence/operating-r2-gateway-20261031/` audit186참조 SHA는
`6e383ee91668e27833c045628ac7ce2dd688d34aebd805aeb2eddc991e3cb51b`이며 직전255참조 SHA도 확인했다.

## 다음 필수 P1-O3/R2

요청한 범위 확인 후 **이미 렌더한** scoped canonical10의 prepare→execute→현재 권한/UID 검증·정확 replay를 수행하고,
이번에 만든 미사용 generic10만 기존 공식 revoke의 UID/RV 전제로 철회한다. 이미 완료한 gateway22 설치·인증·image/host 공급은 반복하지 않는다.
그 다음 같은 Draft1/Ready15 scope/정책2와 실제 gateway로 native용 실행자 metadata 읽기·placement/catalog을 연결하고,
예약 전에 같은 R2 유휴 중앙 user worker의 원래 UID/spec을 보존한 소비자 handoff와 실제 Pod/DB 소비 연결 종료를 확인한다.
현재 중앙 user worker는 replica1·gateway worker도 유휴이며 active group0이다. 단일 소비자 handoff 완료로 표시하지 않는다.

이후 같은 실제 양 노드의 source/pin/NRI/raw/archive/headACK/current/유실·재전송·재시작/GPU/LWS/TLS·운영 종료/독립 심사·
기존 비영 원자 정산/지원 다중노드 → 동일P2 사용자/제한 자격/중지·복구 → P3 배포/장애/복구/RC·최종 고정 전수다.
첫 배포판은 미완료이며 기존 Unknown·옛 S1/닫힌 FD를 소급 채택하거나 SQL/timeout으로 해제하지 않는다.
