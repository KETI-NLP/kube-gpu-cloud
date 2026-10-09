# v0.496 — 실제 이름 한정 scope worker 관측·원래 UID 정리 수용

기준 `6d0c232` / v0.495 / schema062다. 기존 pilot을 보존하는 독립 신규 설치 기준과 전체 P1/P2/P3 목표를 유지한다.
[v494 GET-only 신원](scope-worker-identity-pilot-v0494.md)은 이미 수용됐고 다시 설치하지 않았다.
이번에는 [v492 정책 발행](scope-worker-named-access-v0492.md)과
[v495 내구 설치·철회](scope-worker-reconcile-access-v0495.md)를 실제 image455 worker에 연결했다.
제품 코드/시험/SQL/uv.lock/native/중앙 usage·release·원장·Credit 경로는 변경하지 않았다.

## 범위와 권한

사용자의 격리 pilot 운영·필요 검증 수행 및 동일 범위 반복 승인 생략 요청을 기준으로 현재 대상·권한·영향을 대조했다.
GET-only 두 객체의 승인만으로 다른 권한을 추론한 것이 아니다. 같은 기존 project의 정상 API/owner 경로를 사용했다.
worker 관측·정리는 GPU/native launch와 독립적으로 시험할 수 있으므로 GPU0·20분 단기 scope를 하나만 구성했다.
이 TTL은 control-plane 검증용이며 GPU launch TTL을 미리 소모하거나 GPU 필수 목표를 축소하지 않는다.

현재 cluster/owner·node UID/boot/helper·제품 namespace/SA/Deployment UID/spec·API/DB Pod UID/Ready·기존 pilot8 full hash를 확인했다.
원래 scope는 Absent58이고 해당 project의 live scope와 Ready command는 0이었다.
원래 fixture issuer/key/subject의 짧은 토큰만 갱신했다. 실제 제공자 OIDC 수용으로 표시하지 않는다.
제품 Secret·DB 역할·API/다른 worker 설정·source·host·GPU는 변경하지 않았다.

영향은 다음에 한정했다.

- 원래 scope-worker Deployment 한 개의 replica를 UID/RV CAS로 1→0→1. 최초 구성 후 원래 spec/Ready1 복구.
- 기존 project에 GPU0 scope의 namespace·Volcano Queue·정책 등 제품 소유 객체11 최초 구성.
- 원래 worker SA에 정확 scope 이름/객체의 GET/DELETE만 주는 Role/Binding4 임시 설치·검증 후 철회.
- 원래 API exec를 통한 loopback TLS byte passthrough. 원래 제한 scope-worker DB 역할 사용·수동 SQL은 READ ONLY SELECT만.

worker CREATE/bind/escalate/Secret/node/Pod 권한·새 DB 역할·migrate·수동 SQL DML·추가 SETPCAP/NET·node-global·새 회계0이다.
일시정지로 worker Pod UID는 의도적으로 교체됐지만 원래 Deployment UID/spec/SA/image455는 유지했다.
기존 v494 GET-only ClusterRole/Binding2의 원래 UID/정책은 최종 보존했다.

## 실제 수용 순서

scope `8df9582b-c93d-40ba-9cf8-9471985e9f83`, 기존 project `e120bd32-e953-49e1-8c0c-732dcc337f89`다.
정상 pinned TLS API/CLI의 Planned1→Apply/Applying2와 공식 owner prepare/execute/verify로 Ready3를 구성했다.
owner 최초 구성은 POST11/DELETE0·Apply command Done12 turns다. owner 자격은 worker/Secret에 복사하지 않았다.

worker를 원본으로 복구한 뒤 공식 worker-access와 named prepare/execute/verify를 실행했다.
설치 POST4/DELETE0·완료 receipt 재개 POST0/DELETE0·현재 승인/TTL/11 UID/projection/worker 신원을 다시 검사했다.
실제 worker 내부 원래 SA/native TLS client로 kube-system GET200·11개 원래 UID GET200,
해당 이름 GET/DELETE SSAR22 허용과 다른 권한6 거절을 확인했다.
SSAR는 자기 권한 조회다. 금지 resource write를 실제 시도한 것이 아니다. probe의 DB/worker.once 호출은 0이다.

정상 API에서 일반 사용자 삭제 Forbidden·잘못된 revision999 RevisionMismatch를 확인했다.
현재 operator/revision3 삭제는 Deleting4로 접수됐다. 이후 owner execute나 수동 worker.once를 호출하지 않았다.
원래 자동 worker가 기존 current 권한·CAS/lease·제품 소유권·원래 UID DeleteOptions 경로로 Absent148까지 진행했다.
실제 native TLS READ ONLY DB 검증에서 Apply/Delete command2 Done·객체11 Absent/create_attempts1/원래 UID를 확인했다.

삭제 이벤트는 **고유 원래 UID/path11, DeleteIssued72건**이다. namespace 비동기 삭제 대기 중 반복이 포함된다.
ObjectUnknown143건도 DeleteAwaitingRead/DeletePending 등 대기 이력으로 보존했다. 이를 숨기거나 임의 SQL로 제거하지 않았다.
정상 API의 정확 delete replay는 기존 계약에 따라 현재 Absent148 view를 반환한다. 원래 Deleting4 응답 bytes를 반환하는 계약이 아니다.
추가 command는 없었다. 전체 불변 새 이력253건을 공식 API3페이지로 읽어 DB 원문과 정확 대조했다.
과거 scope Absent58/원문114건도 이전 API 원문 전체와 정확 일치했다.

namespace 제거 후 공식 named revoke는 DB 없이 원래 UID에 한정해 남은 cluster 권한을 철회했다.
namespaced2는 namespace와 함께 사라졌다. 최종 GET-only 확인은 scope11/임시 권한4의 정확 path404·기존 identity2 UID/policy200이다.
이 부재는 scope control-plane 정리 증거일 뿐 GPU 물리 반환/fence/Unknown 예약·Credit·slot 해제 권위가 아니다.

최종 제품4 원래 UID/spec/Ready1·node/boot/helper·기존 pilot8 hash를 확인했다.
원래 private relay는 cmdline/UID를 확인한 pidfd로 종료·원래 exec handle terminal0·loopback port closed다.
원문·plan/pin/receipt/revoked·자격 파일은 private0700/600으로 보존했고 비밀을 공개/커밋하지 않았다.

## 실제 시험 및 진단 기록

관련7파일 **149 수집/실행/통과**·신규0·282.79초·fail/error/skip0·경고2다.
전체523파일 **14,259 수집만/전수 실행0**이다. 새 `/tmp` PostgreSQL만 사용했고 종료 후 fixture parent empty다.
유실/경쟁/재시작/UID 교체/철회 회귀는 TEST 수준이며 실제 장애 주입이나 실제 GPU 수용으로 표시하지 않는다.

제한 sandbox의 첫 owner-verify 조회 ValueError, 임시 probe의 cluster path 파싱 ValueError,
옛 Unknown13을 이벤트 수로 오해한 READ ONLY 검토 기대값 오류,
GET proof 드라이버의 미지원 context manager TypeError를 각각 기록했다.
원문을 보존하고 읽기 전용 검증만 교정했다. 공식 제품 guard 완화·완료 mutation 재실행0이다.
최종 GET proof는 공식 explicit close/finally를 사용했고 남은 kubectl process0을 확인했다.

source1437/native70·SQL/lock63·원본11/frozen45/history·v495 private21 SHA가 보존됐다.
private `/tmp/gp496.GCoP8Ins`와 [검증](../evidence/scope-worker-lifetime-pilot-v0496-2026-10-09.json)을 참조한다.

## 다음 필수 티켓

P1-O3 중 **control-plane named worker 관측/정리 수용만 완료**다. GPU 실행·비영 정산·첫 배포판은 미완료다.
완료된 identity/정책 CLI/이번 lifetime 시험/공급·설치/source CAS/옛 scope 회수를 반복하지 않는다.
다음은 현재 설치/source binding의 fresh held original FD·공식 native startup/whole route/RuntimeClass,
양 arch CNI/NetworkPolicy와 정확 host 영향·backup/rollback·추가 SETPCAP/NET 범위를 대조하는 실제 launch 준비다.
GPU launch scope는 준비 완료 직전에 정상 같은 project 경로로 구성한다.
지원 GPU/독립 원문/archive/head-ACK/재전송/current/철회·물리 반환→같은 사용자 LWS의 비영 기존 정산/Credit/claim·멀티노드,
같은 설치 P2 사용자/권한/복구 여정→P3 runbook/upgrade/backup/restore/RPO/RTO/RC·최종 전체 회귀가 남았다.
선택 기능·목표 축소·근거 없는 완료율/완성 날짜는 추가하지 않는다.
