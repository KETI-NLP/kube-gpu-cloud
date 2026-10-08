# v0.452 최신 offline node 설치·현재 중앙 적격 확인

기준 `8790cd654c16a70b38842ff724a7fb3c612ba0a2`/제품 소스451/schema062.
[검증](../evidence/runtime-offline-node-current-v0452-2026-10-08.json)을 따른다.
이번 증분은 실제 배포/증거/문서이며 제품 코드·SQL·의존성을 변경하지 않았다.
첫 팀 배포판은 미완료다. node byte 설치를 GPU 실행·반환·정산이나 P2 전체 수용으로 표시하지 않는다.

## 현재 대상·승인 영향

기존 cluster/system namespace/workstation1 UID·boot·helper·Rancher 주체와 host parent/pin을 전후 재확인했다.
두 노드와 제품 namespace의 6개 Pod가 Ready이며 TLS live/ready는 200이다. H200 노드가 전제 조건이 아니다.
제품 API/worker는 기존435이며, 최신 node capsule만 별도 새 content prefix에 설치했다.
system namespace의 임시 Pod 하나에 기존 승인 hostPID/AppArmor Unconfined/SYS_CHROOT·SYS_PTRACE·SYS_ADMIN,
RO host root/RW exact `/var/lib/gpu-platform`을 사용했다. privileged/hostNetwork/SA token/GPU 요청/NET_ADMIN/NET_RAW는 없다.
RBAC·노드/서비스 설정·API/worker·Secret·NetworkPolicy·DB·기존 source/key·outbox·S1은 변경하지 않았다.

## 공식 offline 설치·실제 검증

직전 최종 source/새 prefix 시험에 고정한 1,361파일의 해시를 현재 소스와 대조했다.
검증한 7제품/31잠금 의존성 wheel·원래 native pair·pause image·공식 prepare/install 도구를 재사용했다.
capsule은 132,823,040 bytes/45 regular files(내부 manifest 자체 포함), 비밀/키0이다.
새 prefix는 `/var/lib/gpu-platform/runtime-pilot-ecb79f9b9cc6d42c63b9fa2dcf2ae146`이다.
내용 해시 고정/O_EXCL/no-follow/0600/fsync의 stdin 전송 후 install intent를 먼저 보존하고 단 한 번 설치했다.
설치 성공 receipt와 원래 실행 terminal을 확인했으며 **659 source payload/27 CLI**다.
새 isolated Python에서 manifest의 44파일 전부와 driver/admission/mappings 세 최신 모듈 해시,
host execution v3 profile 및 기존 material CLI help exit0을 확인했다. source·key·token·registration/outbox·daemon은 새로 만들지 않았다.
기존 세 source 배선이 패키지에 들어 있다는 사실은 실제 native root/member policy나 independent authority 수용이 아니다.

임시 Pod `14659f22-ca57-4aa8-93ee-a6e81f288baf`만 UID precondition으로 삭제했다.
독립 RO 조회로 system Pod 부재·stage 파일 소실·새 S1/custody 부재와 새 prefix 보존을 확인했다.
기존 네 S1/log/prefix, capsule433/436, source437 material/key/token/등록 파일/outbox SQLite 해시도 동일하다.
삭제 대상은 임시 Pod/emptyDir 복사본이며 재생성 가능하다. secure erasure를 주장하지 않고 원문/설치물은 보존한다.

## 현재 중앙 gate — 권한/노드 고장이 아닌 unresolved exposure

같은 gp_api/native password/TLS verify-full/READ ONLY transaction의 전후 집계가 동일하다.
2026-10-08 05:53:36 및 05:59:24 UTC: Unknown 예약1/hold1, exposed tenant1, 적격 시간/Run group0,
allocation source1/등록1/session0·release source/session0·usage/ledger0이다. DB 전체 행/transaction 동시 snapshot 불변을 주장하지 않는다.
기존 `CreditExecution.prepare()`는 uncertain tenant를 먼저 거절한다. 예산 증액이나 새 tenant/project로 이 gate를 우회하지 않는다.
과거 CPU Unknown의 missing native 증거를 Pod 부재/관측 누락/새 source FIRST로 NeverExecuted나 반환으로 바꾸지 않는다.
이번 진단 UUID 직렬화의 첫 TypeError/exit1도 보존했다. SELECT 결과 UUID만 text로 보정한 RO 재조회이며 제품 guard를 완화하지 않았다.

## 시험·보존·다음 티켓

신규 제품 구현/pytest 실행0이다. 고정 코드의 직전 source/새 prefix 각각 **1,064 수집/실행/통과**는 이전 회차 증거다.
전체478파일 **12,769 수집만/전체 실행0** 역시 이전 회차 증거이며 새 실행 수에 합산하지 않는다.
이번 실제 offline 설치·CLI·보존·중앙 전후 검증, 문서/링크/OpenAPI/hash/비밀 미노출 검증을 별도 기록한다.
SQL001..062/uv.lock·원본11·동결45/native62/history·직전 private166 보존, 보존35DB 접촉0이다.
기존 중앙 usage/release·원장·Credit/current 권한/CAS/멱등/불변 이력/원자 회계·감사를 유지한다.

1. **P1-O3 다음 실제 단계:** 원래 CPU Unknown의 custody/서명/native 이력과 기존 정상 복구 계약을 대조하고,
   같은 tenant의 중앙 적격을 확보할 수 있는 실제 증거 경로를 처리한다. SQL/timeout/신원 교체로 해제하지 않는다.
   새로 설치한 v3 bytes의 original pre-pin 배치/current source provenance·root/member 집행·NVML 철회/재시작/
   contextless VMM/queued DMA/부분/전체 반환을 실제 수용한다. 설치/FIRST/ACK로 gate를 대체하지 않는다.
2. **same 사용자 P1:** LWS 모든 allocation 반환·기존 비영 중앙 정산·수용 receipt/CAS 정상 claim lifecycle·멀티노드/진척/ETA/중지/drain.
3. **same P2→P3:** offline TLS/분리 DB/migrate→DB-owner bootstrap→check/실제 API·CLI·worker 사용자 여정,
   운영/장애/복구/RPO/RTO/RC·고정 RC 최종 전체 회귀다.

완료한 local observer/ALL capability/O1/O2·이번 byte 설치를 다시 구현하지 않는다. 동일 승인 재질문이나 선택 기능/권한 확대는 없다.
