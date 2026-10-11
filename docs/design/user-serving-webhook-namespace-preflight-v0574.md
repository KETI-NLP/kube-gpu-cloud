# 사용자 LWS namespace 적용 범위 사전 검사 — v0.574

기준 `6b298af` / schema062. [직전 driver](runtime-first-kubelet-driver-v0573.md)와 설치 source570/payload706·제품 image523·source13/4를 재사용한다. [검증 기록](../evidence/user-serving-webhook-namespace-preflight-v0574-2026-10-12.json)은 로컬 합성 Kubernetes 시험과 실제 pilot을 구분한다. 첫 배포판/실제 GPU·반환·비영 정산은 미완료다.

## 실제 시도와 확인한 원인

같은 격리 pilot의 CPU Pod2에서 fresh original actor/cgroup view/PID1 manager/primary stream·peer pidfd/old kubelet pidfd/credential FD를 유지했다. 각 노드 native TLS SSR·SSAR22(허용8/거절14)·지정 GET5·current poll을 수행하고, 기존 checked writer에 전달할 private route plan과 template을 **예약 전에** 준비했다. 닫힌 과거 owner의 FD나 metadata를 채택하지 않았다. 이 시점의 원문·FD·template은 GPU allocation/fence 권위가 아니다.

기존 공식 API의 reserve→prepare와 원래 NetworkPolicy UID/RV/spec CAS는 실제 수행됐다. group `ecc85d96-1689-4caf-aff8-18f379067225`의 route 등록에서 ApiError가 발생하여 start는 호출하지 않았다. 최초 예외의 HTTP code/message는 보존하지 못했으므로 원래 응답 code가 기록됐다고 주장하지 않는다.

그 뒤 같은 installed catalog의 GET-only 진단은 `409 UserServingWebhookChanged`에서 거절됐다. 두 webhook의 원래 UID/hash는 모두 같았지만 `namespaceSelector`가 `gpu-platform.dev/serving-test=true`를 요구했고, 신규 제품 실행 namespace에는 그 표지가 없었다. 따라서 이 선택 범위 불일치는 직접 확인된 결함이며 노드 종료나 Kubernetes 권한 부족으로 해석하지 않는다. 과거 group의 compilation 시각을 사용한 진단은 시간 검사를 우회한 **의존 객체 진단만**이다. 현재 admission/재실행 권위가 아니다.

이미 승인된 같은 pilot 범위에서 실행 namespace `gpu-platform-p-e120bd32-d6554cc28358`의 원래 UID/현재 RV/전체 labels를 test하고 이 표지 **한 개만** CAS로 추가했다. 해당 namespace에서 기존 LWS mutation/validation이 적용되는 영향이다. 공용 webhook·RBAC·PSA restricted·quota/limit·host/GPU·제품 Secret/DB 설정은 변경하지 않았다. UID/hash가 같은 catalog의 GET-only 의존 검사24개가 통과했고 새 namespace 사전 검사도 실제 GET3으로 통과했다. 표지는 보존한다. 제품의 모든 namespace에 이 pilot 전용 표지를 하드코딩하거나 webhook의 `Fail`·selectors를 완화하지 않는다.

## 제품 구현과 경계

`scripts/admit_user_serving.py`는 Draft/current intent 확인 후 공식 등록 placement GET의 `active`를 검사한다. 첫 자동 admission에는 현재 DB에 등록된 placement가 필요하며 file-only catalog 승인으로 조용히 fallback하지 않는다. API의 legacy catalog 지원 자체는 바꾸지 않았다. 그 runtime의 **이미 알려진** namespace UID/Active와 두 독립 webhook UID/hash·namespaceSelector·CREATE rules를 reserve 전에 GET-only 검사한다. 미래 group/attempt/Pod UID·manifest·deadline·Pod label을 만들지 않는다.

objectSelector·실제 두 Pod 역할·compiled manifest 및 모든 current 의존 객체는 여전히 prepare 뒤 기존 서버가 검사한다. 사전 양성을 캐시/launch 허가로 사용하지 않고 경쟁·권한 철회 시 기존 중앙 guard가 거절한다. 중앙 current/CAS/멱등성/불변 이력/원자 usage·release/원장/Credit에는 변경이 없다.

실패 transcript는 기존 stage/자동 retry·release false를 보존한다. 실제 ApiError에는 정수 HTTP status와 제한된 **로컬 상수 목록**의 problem code만 기록한다. 원격 message·알 수 없는 code·token/exception 문자열은 저장/출력하지 않는다. 응답 유실은 기존 GET/history로 대조하고 새 key/output/group으로 자동 재전송하지 않는다.

## 중지와 정리 — 실제 GPU 반환이 아님

start 의향/등록 route가 없던 group은 기존 worker가 `start_before`에서 **중앙 durable unissued 검사**를 수행하여 Stopped 처리했다. Ready Create1은 Cancelled/lease_epoch1이며 Issued/Done/Unknown0이다. API와 native DB TLS READ ONLY에서 배포 Stopped/revision4·group Stopped·예약2/hold2 Released·활성/Unknown0·allocation/release authority sessions/facts·usage/ledger0·route/start0을 확인했다. 이는 Unknown을 timeout으로 해제하거나 GPU가 물리 반환됐다는 증거가 아니다. 별도 owner stop 도구는 이미 Stopped인 현재 상태를 거절했고 실제 stop POST0이다.

두 원래 frame은 **host activation 시도 전** 정상 close/FD 종료/namespace 복원/격리 자격 leaf 정리를 확인했다. 독립 RO helper는 같은 old kubelet과 defaults/drop-in 부재·native-root 원래 pin/빈 상태를 확인했다. 이번 CPU Pod2·egress policy2와 미전송 group의 자체 정책1만 원래 UID/RV(정책 spec 포함)로 정리하고 원문/키/route plan·empty native-root·중앙 이력을 보존했다. foreground 삭제 직후 객체가 잠시 남은 경우 새 DELETE 없이 같은 UID의 삭제 상태를 조회했다. API404는 이 CPU/정책 정리 확인에만 사용하며 GPU/fence 권위로 쓰지 않는다.

이번 실제 checked activation/signal/whole/SELF/native GPU·LWS Create/Pod member·source CAS/새 키/회전0이다. 실제 native 준비와 예약/CAS까지 진행한 증분이지 실제 실행 수용 완료가 아니다.

## 시험과 다음 개발·시험

새 /tmp PostgreSQL에서 공식 등록 placement/API·CAS·응답 유실·재시작·namespace/rules/UID/hash 거절·사전 검사 뒤 선택 범위 경쟁·비밀 제외 진단을 시험한다. Kubernetes 양성 및 실제 Submitted/GPU 대신 사용하는 fixture는 합성이다. 관련/전체 수집과 실행 수는 연결된 검증 자료에 별도로 기록한다. 보존35DB는 접촉하지 않는다.

최종 관련12파일 **323 수집/실행/통과**(신규10·JUnit645.978초·동일 source/collection-JUnit exact·fail/error/skip0·경고2), 전체578파일 **16,597 수집만/전수 실행0**이다. 초기50의24통과/26실패(file-only fixture)·등록 fixture 보정50의24/26실패(잘못 참조한 `revoked_at`)·보정50의49/1 TEST 기대 오류(namespace 거절이 reserve 전으로 이동)·source drift 예비 관련323의322/1은 모두 보존하며 최종 합산0이다. 최종은 공식 `active` 계약/등록 fixture와 더 이른 거절 기대를 맞춘 동일 소스다. 새 /tmp PG는 모두 종료했고 직전42증거/private6833·원래 source1531 중 두 변경 외 불변·native70·SQL/lock63·원본11/frozen45·서명 이력과 installed570/payload706은 보존했다.

P1-O3: 같은 설치/source/current scope를 재사용하되 기존 Draft는 **Stopped4**이므로 재예약/metadata 채택하지 않는다. 기존 공식 API로 새 사용자 Draft와 그 배포의 현재 placement를 구성하고 새 사전 검사를 통과시킨다. fresh original FD/자격을 예약 전에 유지하고 기존 unstarted empty native-root는 독립 pin/빈 상태를 확인해야 한다. 폐쇄된574 actor/자격·native owner를 재채택하지 않는다. 새 실제 member bind→checked activation→독립 fresh kubelet pidfd→원래 whole manager를 30초 창 안에 연결한다. start 전에 실패해 `driver.fresh`가 없어도 **같은 원래 frame에서 실제 current handle을 직접 보유해** 기존 `driver.restore(current_handle)`를 호출할 수 있도록 trusted caller를 연결한다. 복구/normal Ready를 확인하기 전에 frame을 종료하거나 새 owner를 만들지 않는다.

실제 양 노드 GPU probe 이후 독립 allocation/fence/raw/headACK/재전송/current·적격 반환·기존 비영 정산과 실제 다중 노드 학습/추론을 수용한다. CUDA4byte probe는 학습/추론 완결이 아니다. 이어서 같은 설치의 P2 공식 사용자/복구와 P3 운영/RC/최종 전수를 수행한다. 이미 해결한 namespace 표지·완료 공급·metadata-only 준비를 새 티켓으로 반복하지 않고 같은 승인 범위를 재질의하지 않는다.
