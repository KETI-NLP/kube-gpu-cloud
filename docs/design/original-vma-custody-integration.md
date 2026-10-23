# 같은 native seal·Raw COMMIT에 연결한 VMA 관측

2026-10-23 KST · 기준 `74370f0` · v0.829 후속 · schema064. [검증](../evidence/original-vma-custody-integration-2026-10-23.json).

후속: [미부착 VMA verifier 실제 검증](unattached-vma-verifier-qualification.md)에서 새 여섯 프로그램의 실제 커널 수용과 빈 의존 map14개/소유 정리를 확인했다. 본 단계의 로컬408 결과를 소급 변경하지 않으며, 전체 원래 capture의 부착·실제 VMA 표본·원래 source/S1 수용은 여전히 별도다.

P1-O3/R2의 [초기 mmap·callback 세대](original-vma-callback-generations.md)를 기존 Root/native 수집·S1·사용자 뷰·중앙 원문 전송에 연결했다. **로컬 수집 포트/합성 커널·로컬 S1·TestClient 검증이며 실제 kernel verifier/attach·VMA 표본·TLS/mTLS/GPU·물리 반환/fence·같은 실제 LWS 비영 정산 수용은 아니다. 첫 배포판은 미완료다.** 제품 image build/import/rollout·실제 cluster 작업0이다.

## 명시적 새 프로파일, 옛 원문과 기본 경로 유지

새 profile `runtime-original-rm-vma-custody-1024/v1`, mode `rm-native-task-vma-custody-1024`를 기존 닫힌 history/actor 등록부에 추가했다. 기본 profile과 옛 profile의 frames/link 계약은 바꾸지 않는다. 같은 기존 S1 저널의 Begin→Ready→arm→Read/seal→Raw COMMIT→해석→End/Cleanup을 사용한다. 별도 source/저널/회계기나 API/SQL 테이블은 만들지 않는다.

[수집기](../../packages/agent/src/gpu_platform_agent/rm_vma_custody_capture.py)는 **정확한 기존 `_RootFreeCapture` 객체를 합성**하고 같은 native/file maps를 공유한다. 기존 Root/상위 수집기의 닫힌 class 계약을 임의 subclass 허용으로 완화하지 않았다. 공유 callback thread frame은 하나이며 open/close가 다른 frame을 가져가거나 중첩 반환을 훔치지 않는다. 원래 mmap/open/미결속 close의 분리·전체 stamp CAS·원래 행 보존은 그대로다.

새 map/attach 전에 기존 공개 ABI/BTF·compiled/loaded NVIDIA module pin 검사기를 호출한다. 각 trace는 원래 native/owner/CPU·실제 map ID/shape와 원래 공유 owner를 확인한다. 실패한 설치는 시도를 소비하고 등록한 소유 FD만 역순 정리한다. close 한 개가 실패해도 나머지 정리를 시도하며 성공으로 표시하거나 재설치하지 않는다.

이 코드가 실제 실행되면 기존 Root 수집에 **공개 VMA hook6개**, BPF map10개(공유 수집용7·trace 상태3), program/perf event/link 각각6개가 추가된다. callback frame/map은 source generation의 bounded64를 유지한다. CPU별 중복 callback을 만들지 않는 기존 global perf-link 방식을 재사용한다. private VMA/mm/file/NVFP/ops/private pointer는 private map에만 있다. 새 권한·DaemonSet·host mount·서비스 변경을 실행하지 않았으며 실제 실행 전 현재 환경/권한/boot/대상·이 추가 영향을 기존 승인 범위와 대조해야 한다. 직전14,599byte ABI 자기 메모리 승인/성공을 새6hook 설치 승인이나 실제 수집 증거로 확대하지 않는다.

전체35frame·351,632byte와54link는 기존 v3 원문/chunk 한도524,288byte 안에 들어간다. 표 위치는 다음과 같다(0부터 시작).

| Frame | 내용 | 크기 |
| --- | --- | --- |
| 0..30 | 같은 원래 Root/native/file 관측 | 기존347,408byte |
| 31 | mmap 앞뒤 counter | 64byte |
| 32 | mmap safe rows | 2,048byte |
| 33 | callback 앞뒤 counter | 64byte |
| 34 | callback safe rows | 2,048byte |

표는 같은 native가 sealed이고 active callback0인 시점에 한 번만 읽는다. read 시도는 첫 IO 전에 소비한다. 같은 parent 원문과 두 표의 앞뒤 counter·native snapshot을 대조하며 변경은 stable=false로 보존한다. 부분 읽기/현재성 상실은 기존 ReadFailed/ScopeLost/Gap·소유 자원 정리 경로로 간다. 성공한 표를 다시 표집하거나 옛 Raw에0을 채워 새 profile로 바꾸지 않는다. 옛 Root는 그대로48link/31frame이며 새54link/35frame을 옛 mode로 수용하지 않는다.

## COMMIT 이후 동일 객체의 해석·사용자 뷰

[결합 판독기](../../packages/agent/src/gpu_platform_agent/rm_vma_custody_decode.py)는 기존 Root prefix를 한 번 해석하고 **그 객체의 PrivateFile tuple**을 mmap 판독기에 전달한다. callback 판독기에는 그 mmap Inventory 자체를 전달한다. 서로 같은 값인 두 번째 decode를 조립하거나 다른 file namespace를 붙이지 않는다. opaque private나 close 반환을 독립 allocation/backing·전체 FD/VMA·GSP end/fence로 바꾸지 않는다.

`OriginalRMHistoryCapture.retain`은 기존 Raw COMMIT 완료 뒤에만 새 판독기를 실행한다. 해석 실패는 이미 내구 저장한 Raw와 원래 Gap를 남긴다. Raw COMMIT 응답 유실은 같은 Raw를 재사용하고 설치/arm/seal/sample을 반복하지 않는다. stale CAS는 관측을 소비하지 않는다. 읽은 뒤 현재 권한을 잃으면 원문/ScopeLost/정리를 보존한다. 원래 actor·fork·lease 경로를 재사용하며 호출자 제공 코드/offset/대체 actor를 받지 않는다.

[사용자 연결](../../packages/agent/src/gpu_platform_agent/runtime_rm_user_vmas.py)은 별도 `VMAUserView`를 사용해 옛 `UserView`/`RootUserView` 형태를 유지한다. 같은 원래 Root/file/mmap/callback 객체만 포함하며 **전체 관측과 선택 Root 연관을 구별**한다. pre-cut/외부/미결속 VMA를 사용자 소유로 선별하지 않는다. Root의 NVFP file 연관은 mapping/backing 신원 증거가 아니다. NVFP ordinal과 DMA-BUF ordinal을 합치지 않고 기존 backing 의무를 퇴역시키지 않는다. clone 부모·외부 위임·전체 FD/VMA와 physical/accounting flags는 계속 false/미확인이다. 선별 직후 holder 상실 시 새 사용자 뷰는 게시하지 않고 이미 COMMIT한 Raw/Gap를 남긴다. 종료 뒤 알려진 원문/뷰의 재사용은 새 user scope 재구성이 아니다.

## 기존 API/archive/head/ACK와 Credit 보호

새 원문은 기존 canonical/signature·원문 보존·chunk/head/CAS·archive 검증·ACK·outbox 재전송 경로를 통과한다. 새 source나 다른 회계 경로를 만들지 않는다. 원문 조각의 ACK를 전체 Raw 완료로 해석하지 않으며 철회 뒤 다음 조각을 거절한다. 키 없는 outbox 재시작은 보존한 envelope/서명을 그대로 사용하고 새 서명·새 표집을 하지 않는다.

새 `/tmp` PostgreSQL의 실제 로컬 API/TestClient에서 ACK 응답 유실·archive 원문·키 없는 재전송과 partial prefix/철회를 검증했다. 후자에는 기존 Scheduler가 만든 **별도 합성 실행의 비영 Credit hold**를 추가하고 원장·hold·예약·quota 네 표가 전후 같은지 비교했다. 이는 해당 VMA 실행이나 실제 GPU 사용량의 비영 정산 시험이 아니다. 보존35DB·기존 DB·실제 Unknown은 시작/접속/변경하지 않았다.

## 실행 결과·실패·증거 수준

주 회귀19대상(전체17파일·별도 기존 함수2/4case)은 **408수집/408실행/408통과**,1224phase·JUnit1123.698초·실패/오류/skip0·Starlette 경고2·원래 pytest/driver exit0다. source4079 전후 동일이다. 그 뒤 제품 코드 변경 없이 API TEST 한 파일의 비영 hold 비교만 보강하고 해당 파일 **2수집/2통과**,6phase·JUnit50.374초·원래 두 exit0로 재검증했다. 두 실행 사이 다른 파일 변경0·두 실행 각각 source 전후 동일·새 PG 정리/pidfile0이다.

최신 수용 집합은 **주 회귀의 변경 없는406case + 보강한 API2case = 고유408통과**(신규69/기존339)다. 원시 수집/실행/통과는410이며 DB 고유2/원시4call이다. 최신 API TEST를 보강 전 결과만으로 통과라고 표시하지 않는다. 전체 프로젝트 수집/실행0·직전921/후보 결과 합산0이다. 서로 다른 실행 시간을 단일 wall time으로 합치지 않는다.

신규69는 수집 포트26/결합 판독·사용자 객체18/서명 원문·한도7/S1 응답 유실·현재성·CAS·Gap12/두 설치 모드 사용자 holder·종료4/API·archive·Credit2다. 커널/BPF/GPU/OCI/holder 상태 어댑터는 TEST이며 실제 kernel verifier·pilot 또는 TLS/mTLS 전송 수용이 아니다. 기존 mmap/callback185·Root 수집6/판독18/전송3·Root 사용자 선별25·공용 원문20·actor14·ABI64와 기존 Root S1/사용자4case를 함께 회귀했다.

초기 수집은 dataclass 필드와 module 별칭 충돌로0수집/call0·수집 오류1/exit1이었다. 지연 annotation으로 수정했다. 다음45통과는 후보로만 보존했다. 기본 샌드박스 S1은16수집/call0/setup오류1, 진단1수집/call0/setup오류1이다. `/usr`의 namespace-mapped owner65534가 기존 `opened`의 엄격한 소유자 검사에서 거절됨을 예외 위치로 확인했다. 시스템 경로 소유권이나 제품 검사를 바꾸지 않고 정상 호스트 소유권을 보는 시험 환경에서 새 `/tmp` fixture만 사용했다. 해당 후보 S1/API18통과도 최종에 합산하지 않는다.

감사 `/tmp/gpvcf.wQvXtLlw/audit-result.json` SHA `c044a48955f3aabd2fd3f1398f2e7a8a955de12d11917838e5bd5218cc5e34a8`는 주 raw570·보강67·후보9/9/19/21/457·직전 감사/실제 ABI37/도구161을 대조한다. SQL001..064·uv.lock·원본11 hash/동결45·옛 signed Raw/Gap은 보존했다. 변경18코드/TEST의 lint/format·제품9모듈 type·요구/문서/원본 hash 검사 후 검토·커밋한다.

## 다음 필수 개발·시험

다음 P1-O3/R2는 이 명시 프로파일의 **실제 loader/map/verifier/여섯 hook과 최소 자기 VMA 표본 적격성**이다. 현재 환경·helper/host/boot·권한과 위 추가 영향을 기존 승인과 대조하고, source/module/ABI·원래 file 세대·arm/seal/read/소유 정리·원문 COMMIT를 실제 수준에서 확인한다. 제품 공급이 필요하면 기존 고정 산출물/설치·CAS 경로를 사용하며 현재 개발 코드의 통과를 옛 pilot image의 수용으로 바꾸지 않는다. 완료한 ABI 메모리 승인이나 로컬 COMMIT 연결을 다시 대기/반복 작업으로 만들지 않는다.

이어서 독립 allocation/backing·GSP completion/end/fence·승인된 물리/제어/예산 위험 분리→동일 실제 사용자 LWS/GPU 비영 중앙 정산·지원 다중노드/P2 같은 설치의 offline/TLS/분리 DB/API/CLI/worker 여정→P3 운영 공동 복구·동시/in-flight·최종 전수/runbook/RC다. callback/ACK/Pod 종료·누락·timeout·합성 fixture로 물리 반환을 추정하거나 SQL/새 tenant로 Unknown을 우회하지 않는다.
