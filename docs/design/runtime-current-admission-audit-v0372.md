# v0.372 — 실제 Credit 차단과 원래 복구 경로 대조

2026-10-06 KST, 기준 `dcde4b3`, DB schema062.
[검증](../evidence/runtime-current-admission-audit-v0372-2026-10-06.json).

## 이번 묶음의 범위

v371 기동기 다음에 실제 실행을 계속 시도하기 전에 현재 중앙과 원래 복구 자료를 대조했다.
hostPID/AppArmor Unconfined/명시 capability/RO host root/RW platform-parent의 기존 승인은
유효한 작업 범위로 유지한다. 같은 승인을 다시 요구하지 않는다. 그러나 이 승인은 중앙 Credit,
원래 사용자 권한·기한·same attempt 증거를 대신하지 않는다. 새 host 설치·source/key/journal/
positive provider/회계기나 제품 정책 완화는 추가하지 않았다.

이번 변경은 기존 계약의 회귀 보강과 실제 읽기 전용 진단이다. 이미 `d1b42b9`에서 구현한
`test_user_serving_unknown_admission.py`의 네 시험을 그대로 보존한다. 새 회귀는 별도 파일에
추가하며 이전의 CPU/GPU 초안·preflight·공개 reserve·두 초안 경쟁·초안 정리 검증을 삭제하지 않는다.
기존 완료 티켓을 새 구현으로 보고하거나 이번 검사를 실제 GPU 수용으로 올리지 않는다.

## 실제 설치된 중앙의 진단

09:30:15 UTC에 같은 cluster/subject·제품 namespace·두 node UID/boot/Ready·API Pod UID/image350·
exec 권한을 전후 재검사했다. API TLS live/ready200이며 namespace의 Running/Ready Pod는6이다.
이 숫자는 제품 서비스4개와 다른 범위다. `gp_api`의 password/TLS verify-full 연결 안에서
REPEATABLE READ/READ ONLY 거래만 사용했다. 인증 자격 출력·회전·DML·35DB 접촉은 없다.

최소 적격 LWS는0이다. 기존 Unknown user-LWS는 Cancel/gen2/Stopping/ReleaseUnknown/
ApiAbsent이며 시작·종료 기한은9월30일로 경과했다. 예약/Credit Released4/Unknown1씩·노출
tenant1·usage/ledger0이다. 같은 attempt의 allocation snapshot/release fact/observation link0,
중앙 독립 allocation/release source·registration·session·snapshot/fact·candidate provenance0,
일반 복구 issuer/challenge/evidence/decision0을 확인했다.

설치된 `CreditExecution.mode/uncertain`은 enabled/uncertain/credit_enforced 모두 true다.
이 조건을 확인한 뒤에만 READ ONLY 거래 안에서 기존 `prepare`의 **가격 pin/DML 전 거절**을
호출해 `CreditExposureUncertain(409)`을 확인했다. 여기서 만든 진단 Actor는 인증이 아니며
공개 reserve 요청·실제 새 예약·current user 권한 수용을 뜻하지 않는다. 불확실성이 없었다면
가격 pin을 실행할 수 있으므로 이 진단은 prepare를 호출하지 않는 분기를 유지한다.

이제 실행을 막는 원인을 노드 꺼짐이나 Kubernetes 권한 부족으로 설명할 수 없다. 더 높은
host 권한·새 기동기/pair 재설치만으로 tenant 노출 보호를 해결할 수도 없다. 기존 Credit 보호를
프로젝트 범위로 줄이거나 SQL/timeout/새 tenant로 우회하지 않는다.

## 복구 경로의 구분

`RecoveryService.mutate`의 일반 `/workloads/{id}/recovery`는 `require_batch`가 적용된다.
따라서 batch/Job/DDP 복구를 `serving-lws`의 독립 반환 증거로 사용하지 않는다. 사용자 LWS는
기존 serving usage/release candidate·challenge/attest/decide와 중앙 정산 경로를 사용한다.
이 경로에는 같은 원래 실행의 독립 allocation·fence/deadline/physical-release·현재 provenance가
필요하다. 새 source 등록으로 과거 원문 공백을 소급 증명할 수 없다.

09:33:07 UTC에는 정확한 기존 RO helper에서 두 노드의 지정
`/var/lib/gpu-platform/runtime-custody` 디렉터리 메타데이터만 재확인했다. workstation1은
parent만 존재하고 spark는 parent도 없었다. 내용/key/journal은 읽지 않았다. 다른 경로·다른
작업의 부재, 원래 실행의 물리 반환 또는 future launch fence를 이 결과로 증명하지 않는다.

private 재사용 harness 첫 시도는 옛 출력 경로를 남겨 O_EXCL로 거절됐다. 다음 시도는 parent
부재 처리를 누락해 spark stat에서 거절됐다. 원래 로그를 덮어쓰지 않았으며 두 실패를 보존하고
새 출력 이름에서 최종2노드 조회를 수행했다. node exec는 시도5회/최종 메타데이터 조회2회다.
setns/chroot/ptrace/native task/OS/GPU·host 쓰기/권한/mount 변경은0이다.

## 회귀와 보존

새 `test_user_serving_unknown_recovery_audit.py`는 synthetic LWS와 fresh `/tmp` PG만 쓴다.
같은/다른 멱등 키32예약 경쟁·서비스 재생성·READ ONLY prepare 거절·worker 재생성 후 Unknown
보존·batch 복구의 CoordinatorMismatch를 검증한다. 모든 중앙 table count뿐 아니라 전체
Credit hold/reservation/quota 값을 비교한다. 이 fixture의 source·API 부재는 실제 authority가 아니다.

최초 variant4/4·초기 관련8파일213/213을 보존한다. 기존 네 시험이 잠시 exploratory variant로
교체됐던 초기 배치를 최종으로 수용하지 않는다. 모든 original terminal 뒤 원형을 복원하고
신규4를 별도 파일로 옮긴 최종 집중2파일 **8 수집/8 실행/8 통과**다. 초기/최종 합산·최신 전체
관련217 통과 주장은 없다. 전체394파일 **9,743 수집만**·전체 RC0다. ruff/format1이며 제품
mypy 대상0다. 초기 F811 fixture 직접 import/대상 없는 mypy private 호출을 보존하고 최종
정적 검사는 별도 통과했다. 보호/문서/잔여 검사는 연결된 증거를 따른다.
제품 source/SQL/uv.lock/원본11/동결45/native62·manifests/원래 역사 원문은 유지한다.
새 wheel/pair·actual rollout·전체 RC는 이번에 실행하지 않았다. v371573/573/offline7/31/27/591은
이전 동일 제품 소스 증거이며 새 실행 수에 합산하지 않는다. 실제 image350/nodepayload9b8e9c8/
v365 pair·Unknown·보존35DB는 그대로다.

## 다음 필수 작업과 결정 경계

현재 false인 중앙 적격성을 그대로 둔 채 동일 admission/host 설치/helper를 반복하지 않는다.
P1-O3의 다음 actual 단계는 원래 실행의 적격 독립 원문과 signed Owned/권한을 확보해 기존
중앙 복구 경로로 심사하는 것이다. 현재 조회 범위에서는 그 경로의 충분한 증거가 없다.
모든 과거 Unknown 강제 해제를 배포 완료 조건으로 추가하지 않는다. 다만 그 위험을 공유하는
현재 tenant·physical pool의 새 실행은 차단을 유지한다.

다른 첫 설치로 검증 대상을 전환하는 것은 단순 새 namespace/DB/tenant 생성만으로 해결되지
않는다. 기존 미확정 실행과 물리 자원·상위 예산 위험이 겹치지 않는 격리 근거, 대상 신원과 변경
영향을 고정해야 한다. 기존 DB/원문/Unknown을 보존하고 그 대상에서 P1/P2/P3를 모두 같은 설치로
수용해야 한다. 이는 자동 우회나 승인된 host 조합의 반복 확인이 아니라 별도 대상 결정이다.

독립 가능한 로컬 준비/회귀는 계속할 수 있다. 실제 단계는 same 적격 LWS의 source/lease/caller/
CNI/native/OS/signed full CPU·실패/재시작/경쟁/부하 → 실제 GPU·비영 usage/release/원장/Credit/
멀티노드 → 동일 offline P2 공식 API/CLI/worker 여정 → 실제 P3 복구/RPO/RTO·고정 전체 RC다.
첫 팀 사용 배포판은 미완료다.
