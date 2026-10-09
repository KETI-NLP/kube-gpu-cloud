# v0.488 — 동일 만료 scope의 공식 owner 회수·불변 이력 보존

기준 `ddd31b21b7dfc0aaff4e4b87d244322a5acb39d7`/schema062.
[상태](status.md)/[남은 티켓](../handoff/sol-development/04-remaining-work.md)/
[검증](../evidence/scope-expired-owner-recovery-v0488-2026-10-09.json).
기존 pilot을 보존하는 독립 설치457 기준이다. 제품 source/runtime 공급물은 v486/v487 그대로다.

## 실제 실패와 선택한 기존 경로

v487 실제 API/CLI에서 scope `64f17ede-d18e-42d5-9ec4-382f2f68e2fd`는 Unknown13/TTL 만료였다.
자동 scope-worker의 원래 TLS client는 cluster identity GET에서 403을 받았다.
이 제품 bundle은 scope-worker에 cluster-wide namespace/Queue/RBAC create 권한을 위임하지 않았다.
기존 공식 `run_release_pilot_scope_operator.py`의 exact owner prepare→execute→verify를 사용했다.
새 observer/provider/계정/회계·광범위 SA grant·owner kubeconfig의 Pod/Secret 복사는 하지 않았다.

이는 **owner-mediated 정상 회수**의 실제 수용이다. worker가 자동 provisioning/TTL 회수 권한을 획득했다고 주장하지 않는다.
복원한 새 worker Pod에서도 원래 native TLS cluster identity GET는 실제403이다. 설정/RBAC 변경0이다.
같은 지원 경로를 사용할 때 operator를 명시해야 하며 준비된 descriptor가 없는 private SQL/driver로 대신하지 않는다.

## 현재 권한·CAS·멱등·공식 회수

매 단계 현재 owner subject/cluster/namespace/node UID·boot/helper와 API Pod UID/image 및 제품 UID/spec를 확인했다.
기존 pilot8개 resource UID·전체 spec/Secret-data SHA를 시작/실행 중/복원 후 대조했다.
분리된 기존 `gp_serving_scope_worker` 역할·password·native TLS verify-full로 같은 새 설치 DB에 연결했다.
보존35DB에는 접촉하지 않았다. RO preflight SQL 외의 회계/상태 변경은 기존 공식 API/worker UoW뿐이다.
이전과 동일한 private loopback→API exec stdio→DB Service TLS passthrough를 사용했고 TLS 종료/SQL 재시도0이다.

같은 issuer key/kid/subject의 현재 fixture token으로 실제 설치 `gpuctl`/API를 호출했다.
일반 사용자 Delete는 Forbidden, 잘못된 revision은 RevisionMismatch로 거절됐다.
현재 관리자/revision13/active-group 검사 후 기존 scope의 Delete가 Deleting14로 접수됐다.
동일 key/revision/reason 재전송은 같은 응답으로 수용됐으며 command를 중복 생성하지 않았다.
새 scope/tenant/project 생성·TTL 연장·Unknown 예약/Credit/slot 해제·수동 SQL DML0이다.

원래 scope-worker **하나만** UID/resourceVersion/replicas CAS로 1→0 전환하고 소유 ReplicaSet Pod 부재를 확인했다.
다른 API/worker는 변경하지 않았다. 이 부재는 fence/물리 반환 증거가 아니다.
prepare는 현재 plan hash·clusterUID·subject와 DB snapshot을 고정했다.
command `a76d20a8-45bd-4bc8-8108-3a098e7cfc01`만 공식 worker로 실행했다.
**55 turn·GET87/DELETE22/POST0**이며 terminal Delete/Done/Absent, scope **revision58**이다.
이벤트의 모든 DeleteIssued는 preflight11개 object path의 원래 UID와 동일했다.
앞10개 객체는 각 DELETE1회, 비동기 namespace 회수는 동일 UID DELETE12회와 GET 조사였다.
실제 API asynchronous deletion과 TEST 즉시 삭제를 구분하며 POST 재실행/새 UID 인수는 없다.
기존 bounded loop 안에 완료했고 관측 timeout을 이유로 재시작하지 않았다.

verify의 plan/receipt digest chain을 수용했다.
descriptor SHA `457640183f91bcd981047272f7bfd13cb993b7c3eb5f532222fd7edbaa7faa26`,
receipt SHA `0368a0392e4daf61d4ebb04609b4cc206d709cda01ad0c7f8ac5d7a092855686`다.
설치 API/CLI는 동일 scope Absent58을 반환했다. exact GET-only owner proxy로 clusterUID와 object path11개 HTTP404를 독립 확인했다.
이는 Kubernetes 범위 객체 부재이며 GPU 반환/실행 fence/중앙 정산 권위가 아니다.

이력은 API 두 페이지(100+14)를 모두 읽었다. **114 이벤트 중 과거36개가 byte-equivalent JSON 값으로 그대로 보존**됐다.
이전 ExpiredCleanupRequested/ObjectUnknown/ReconcileExhausted 이력을 수정하거나 소급 증명하지 않았다.
최종 event는 Absent다. 새로운 API command와 정상 worker 결과만 추가됐다.
worker를 현재 CAS로 원래 spec/replicas1에 복원·제품4 Ready1·기존 pilot8개 hash를 다시 확인했다.
이번 relay는 실제 live pidfd로 정확한 command를 확인한 뒤 종료·원래 session terminal0·PID 부재/loopback 포트 닫힘을 확인했다.
민감 private 입력/원문과 역사 capsule/source를 보존하고 비밀을 출력/커밋하지 않았다.

## 로컬 회귀와 진단 구분

관련4파일 **67 수집/실행/통과**·신규2·130.17초(pytest)/130.057초(JUnit)·fail/error/skip0·기존 경고2다.
scope_operator/provisioning/release_pilot_scope_operator/resource_contract를 함께 시험했다.
신규2개는 TEST cluster identity 거절→bounded TTL cleanup exhaustion→현재 권한/CAS Delete→같은 descriptor 재시작,
TEST pre-existing UID의 GET-before-DELETE·응답 유실 유무·멱등·과거 이벤트/실패 budget 유지·회계 변경0을 검증한다.
새 `/tmp` PostgreSQL만 사용·종료 후 fixture parent empty다. Fake Kubernetes/source 권위는 실제 GPU 증거가 아니다.
전체519파일 **14,121 수집만/전수 실행0**·actual GPU/whole route/nonzero settlement/이번 Go race0이다.

실제 이력 로컬 review의 초기 '각 path DELETE2회' 가정은 틀렸다. 첫 script/오류를 보존했다.
namespace 비동기 회수12회·다른10개 각1회로 원문을 다시 대조했다. 외부 실행 반복/제품 guard 완화0이다.
이는 pytest/제품/실제 회수 실패가 아닌 완료 원문의 별도 분석 가정 오류다.

제품/scripts 불변·시험1파일 확장·native70/SQL001..062/uv.lock63/원본11/frozen45/history/직전 private156 SHA 보존이다.
현재 권한/CAS/멱등/불변 이력/원자 회계·감사와 기존 중앙 usage/release/원장/Credit은 변경하지 않았다.
Ruff/format·설계/OpenAPI/descriptor/diff를 검증하고 커밋 후 clean tree를 확인한다.

## 운영 절차와 다음 필수 작업

권한 없는 worker에 재시도를 반복하거나 Unknown을 새 scope로 우회하지 않는다.
현재 API/CLI에서 관리자 권한과 revision으로 `scope-delete`를 접수한다. active group이 있으면 정상 거절을 유지한다.
공식 operator에 private DB URL file·owner kubeconfig·scope ID·expected clusterUID/plan SHA/subject를 전달해 prepare한다.
execute는 준비한 단일 command만, verify는 원문 digest만 확인한다. 실패 시 동일 descriptor의 정상 재시작/현재 command 심사를 따른다.
이력이 terminal/Absent로 수용된 뒤에만 다음 승인 범위를 같은 기존 project에서 공식 API로 계획한다.
옛 scope ID의 불변 계획을 바꾸거나 과거 GPU Unknown을 해제하지 않는다.

**다음 P1-O3:** 이미 회수한 scope 정리를 반복하지 않는다.
동일 project에서 현재 지원 실행 범위를 공식 API/owner 경로로 준비하고, 현재 v487 manifest에 같은 source의 공식 CAS 새 epoch/material binding을 연결한다.
old455/source458 자동 인수0·과거 Gap/이력 유지다.
추가 SETPCAP/NET_ADMIN/NET_RAW 질문은 미답변/적용0·기존 SYS/mount 재질문0이며 node-global 권한으로 확대하지 않는다.
fresh held original FD/공식 actual startup/full packet·whole route/RuntimeClass handler·양 arch CNI/NP·필요한 현재 host 영향/backup/rollback/authority 대조가 남았다.
same-install 실제 GPU/독립 source raw/archive/head-ACK/current/철회·물리 반환→같은 사용자 LWS 비영 기존 중앙 정산/Credit/claim·지원 멀티노드→P2/P3/RC·최종 전체 회귀 순서다.
선택 기능/목표 축소/근거 없는 날짜·완료율 없음·첫 배포판 미완료다.
