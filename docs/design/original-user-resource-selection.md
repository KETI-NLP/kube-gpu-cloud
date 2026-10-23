# 원래 page/import/SGT/DMA callback과 사용자 backing 의무 연결

2026-10-23 KST · 기준 `c13f588` · v0.829 후속 · 소스 schema064. [검증](../evidence/original-user-resource-selection-2026-10-23.json).

P1-O3/R2-A의 원래 callback graph 연결을 구현했다. 기존 typed graph·정밀 reference replay·BackingObligation·사용자 cut/S1·중앙 관측/원장 경로를 재사용한다. 새 hook·source·wire·권한·API·SQL·회계기·물리 gate0이다. **실제 GPU 독립 allocation/fence·비영 사용량 정산·첫 배포판 수용은 미완료**다.

## 연결 계약과 남겨야 하는 미확인 상태

[기존 backing 파생기](../../packages/agent/src/gpu_platform_agent/runtime_rm_user_backings.py)는 같은 원래 task/file lineage **내부**의 RoutedInventory를 사용한다. graph와 정밀 allocation replay의 native batch 내용이 같아야 하며, 부모 stamp·kind/epoch/generation·invocation/task 결속·반환 flag를 확인한다. 기존 decoder가 독립적으로 해석한 두 native batch를 객체 identity로 오판하지 않되, 외부 graph를 받거나 이전 capture/checkpoint·PID·주소·시간으로 빈 edge를 채우지 않는다.

원래 native invocation→정밀 reference origin→기존 BackingObligation으로 system-pages/contiguous-pages/import/SGT/DMA 관측을 연결한다. SGT/DMA는 원래 typed parent의 invocation/task를 그대로 유지해야 한다. 같은 숫자 generation이라도 kind가 다르면 다른 resource다. 여러 resource가 한 reference origin에 연결될 수 있으며, 이것이 외부 물리 backing의 동일성/완전성 증명은 아니다.

[RootUserView](../../packages/agent/src/gpu_platform_agent/runtime_rm_user_tasks.py)의 `resource_observations`는 **전체 원래 관측 객체**를 보존한다. `Backing.resources`도 원래 객체를 참조하며, 그 origin의 외부/전이 alias에 연결된 callback을 사용자 호출 선별 때문에 버리지 않는다. 원래 의무/alias interval·미확인 이유·native unresolved·descriptor/시도는 변경하지 않는다. 다른 mode의 정확한 기존 UserView 타입/필드는 그대로다.

- 원래 native invocation이 없으면 `native_invocation_selected=None`이다. task-only의 관측 task가 사용자 task와 같아도 native edge/소유권을 만들지 않는다.
- native 호출이 있으나 사용자 선별 밖이면 `False`다. 외부 alias의 callback이 사용자에게 연결된 backing 의무에 포함될 수 있지만, 그 호출을 사용자 자신의 호출/import로 바꾸지 않는다.
- 실패·reference 미성립·분류된 backing 의무 부재·preexisting/미결속 resource는 전체 뷰와 미확인 이유에 남긴다. 사용자 backing이 비어도 이 관측을 지우지 않는다.
- 부모의 반환과 살아 있는 DMA 자식, 모든 관측 callback의 반환, native Free, 전체 FD/VMA·firmware 완료·물리 반환은 서로 다르다. callback 누락/빈 목록도 의무 해소가 아니다.

원래 callback 반환 flag와 각 clock domain을 그대로 보존한다. 새 ResourceLink의 complete FD-VMA/backing identity/physical/accounting 및 기존 backing 권위는 생성 인수로 올릴 수 없는 false다. 전체 driver/GPU inventory나 외부 FD 위임의 완전성을 선언하지 않는다.

## S1·중앙 전송·회계 경계

연결은 기존 Raw COMMIT 뒤 사용자 선별 안에서 수행되며 원래 pidfd/holder/cut의 전후 재검사를 재사용한다. 선별 후 holder 상실을 TEST 어댑터로 재현하면 새 사용자 뷰 없이 COMMIT Raw·Gap·정리를 보존한다. 이미 확정한 원문/뷰의 종료 상태 재전송은 새 현재성·재실행 권위가 아니다. 원래 Raw·서명·timestamp·전송 bytes·archive/head/ACK·현재 권한/CAS·멱등성과 기존 Credit/usage/release/원장은 변경하지 않는다.

새 callback 원문도 설치 fixture 두 모드에서 publisher→로컬 API(TestClient)→새 /tmp PostgreSQL→archive verify/export→ACK를 통과했다. 복원한 원문이 원래 signed chunk bytes와 같고 비영 Credit hold·원장/예약/quota가 전후 같음을 대조했다. 해당 hold는 별도 합성 실행의 보호 회귀이며 **실제 GPU 비영 사용량 정산 수용이 아니다.** 실제 TLS/mTLS 네트워크 전송은 이번에 실행하지 않았다.

## 실행한 시험·실패 보존

고정 스냅샷4049파일의 관련 **292수집/292실행/292통과**(신규34/기존258)·876phase·JUnit1209.501초·실패/오류/skip0·기존 Starlette 경고2·원래 pytest/driver exit0이다. 소스 전후 동일·새 /tmp PostgreSQL fixture teardown 성공/pidfile0·전체 프로젝트 수집/실행0이다. 정확한 범위는10개 전체 TEST 파일과 별도1파일의 parametrized 함수1개/4case, 총11파일이다.

신규28은 다섯 callback kind·다중 resource·외부/전이 alias·각 cut·모두 반환/부모만 반환/누락·실패 allocation·task-only/미결속·정밀 policy 경로·잘못된 원문 parent/ordinal/phase/return/getter·변조 typed graph·4독자·새 process 재해석이다. 신규4는 S1 양성/알려진 원문 재사용과 선별 직후 holder 상실의 Raw/Gap 보존/새 뷰 없음이며, 신규2는 새 원문의 로컬 API/archive/ACK와 비영 hold 보존이다. 기존 native graph/parent CAS·task page·buffer/file/import 수명·Root/derived cut·응답/ACK 유실/중복/철회/keyless restart도 회귀했다.

kernel/GPU/OCI/source·counter boundary·privileged-current/holder 상태 어댑터는 TEST 합성이다. 실제 로컬 구현/파일·SQLite outbox·DB/API TestClient/archive·4독자 thread/새 decoder process 실행과 구분한다. 실제 cluster/GPU/host/RBAC·제품/DB/Unknown 변경·민감 원문 반출0, wheel/image/설치/rollout0이다. 이전 DB149/Unknown180을 이번에 재조회한 것으로 표시하지 않는다.

초기 후보55수집/2통과/1실패/52미실행은 외부 import를 사용자 import 목록에도 요구한 잘못된 기대값이었다. 원래 관측/import와 backing 연결은 남기면서 호출의 사용자 선별은 유지하도록 TEST만 고쳤다. 중간55통과 및 별도6개 원문 거절 probe는 최종292에 합산하지 않는다. 감사 `/tmp/gp-user-resources-final.SptpDWtU/audit-result.json` SHA `9e49884404142fe4e7d0d29ee1aaef6edaf698e3c7b679ec9a225fa85c2de409`·raw729/초기11/중간116 참조·직전647/도구161 보존을 확인했다. SQL001..064·uv.lock·원본11 hash/동결 자료·옛 signed Raw/Gap·보존35DB 변경/접촉0이다. Ruff/format5파일·mypy2모듈·요구268행/원본11hash/문서 링크 검사를 함께 수행한다.

## 다음 필수 개발·시험

**다음 P1-O3/R2:** 원래 DMA-BUF getter/birth/file/exporter 수명과 이 callback/backing 경로의 연결, 외부 FD/VMA·위임·지연 완료의 미완료 조건을 보완한다. 알려진 birth/미관측 birth·서로 다른 file/exporter 반환·외부 alias/FD 전달·재사용·누락/실패·현재성/holder 상실·재시작을 검증한다. 실제 FD/VMA 수집 지점이 필요하면 현재 환경/공개 ABI/관측 가능성과 추가 hook/host 영향을 기존 승인 범위와 대조한 뒤 진행한다. 완료한 Root/reference/backing/callback 선별을 다시 다음 작업으로 반복하지 않는다.

독립 backing identity/전체 FD-VMA·GSP completion/end/fence·승인된 대상의 물리/제어/예산 분리는 남는다. 이후 전향적 원래 source/S1/current·내구 Raw/archive/headACK→동일 실제 사용자 GPU/LWS 비영 중앙 정산·지원 다중노드/P2 live→P3 운영 공동 복구/동시·in-flight·최종 전체 회귀/runbook/RC 순서를 유지한다. 부분 RM-only 승격·과거 Gap 소급 증명·새 tenant/SQL Unknown 우회·미지원 hook/ALL/완료 서비스 중지·방향 재승인 반복은 하지 않는다.
