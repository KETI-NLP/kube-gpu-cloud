# v0.431 canonical module entry와 실제 metadata bootstrap 수용

기준 `784a87ea45c7afce712476d20b30cd892b727fb3`/schema062.
[검증](../evidence/runtime-canonical-bootstrap-v0431-2026-10-08.json)을 따른다.

## 실제 원인과 수정

서로 다른 새 original attempt3·S13을 사용했다. 기존 Known/Unknown owner를 재기동하거나 채택하지 않았다.
v430 설치본의 새 시도는 parent/creator/daemon Known 이후 admission에서 거절됐다.
중간 진단 설치본의 또 다른 새 시도는 `OriginalGPUHostAdmission.__init__` line12의 exact class 검사를 특정했다.
`python -m gpu_platform_agent.runtime_gpu_host_runtime`은 runtime을 `__main__`에서 정의하지만 admission은
정식 패키지 클래스를 가져온다. 동일 소스여도 클래스 객체가 달라 거절됐다.
module entry를 canonical main으로 위임했다. 모든 원래 runtime 객체가 정식 module에서 생성된다.
exact type/current·권한/CAS/멱등성/불변 이력·기존 중앙 usage/release/원장/Credit 검사를 완화하지 않았다.
v429 원래 opaque 거절의 위치는 소급 확정하지 않는다. 이번 새 실패·검사 위치·수정 후 성공이 직접 증거다.

## 닫힌 검사 위치 진단

기존 stage에 고정 제품 함수의 component/line만 선택적으로 추가한다. error context16·traceback32·최대8행이다.
순환 context는 종료하고 exception text/args/locals/파일명/caller frame은 출력하지 않는다.
제품 code object는 값 동등성이 아닌 객체 identity로 대조한다. 이름이 같거나 복제한 동등 code도 제외한다.
진단은 authority false이며 소유권/현재성/복구/반환 권위가 아니다. 진단 IO·introspection 실패도 Owned abort를 막지 않는다.
새 provider/journal/source/key/회계기나 migration은 없다.

## 최종 로컬 검증

고정1,312·관련9파일 source/새 offline7제품31의존성 prefix 각각 **306 수집/실행/통과**·신규15 양쪽 통과다.
원래4 Popen씩 terminal·raw ID 동일·실패/오류/skip0·52.007/53.020초다.
633payload/module373·별도 -I import·Ruff/format1,148/mypy557·보호63/11/45/native62/history·v430 private134 통과다.
TEST dependency/peer bridge는 남고 all-child wheel-only 공식 여정은 아니다.
전체455파일 **11,565는 수집만**·전체 실행/통과0·공식 여정 재실행0·DB 접촉0이다.
수정 전303씩과 예비52/12/14·타입5 지적은 별도 보존한다. 최종 통과 수에 합산하지 않는다.
CLI stdin patch 실패2는 효과 전 종료, resolver symlink readback은 성공한 원래 bind를 RO 대조해 교정했다.
postcleanup driver 인자/파일표44와 capsule regular45 계산 지적·증거 draft 전 대조 중단도 별도 기록했다.

## 실제 pilot 결과와 영향

효과 전후 동일 cluster/두 node UID·boot/Ready/helper·namespace·주체·API350를 대조했다.
임시 Pod 하나만 승인 hostPID/Unconfined/SYS_CHROOT·SYS_PTRACE·SYS_ADMIN/RO host/exact parent RW로 사용했다.
privileged/hostNetwork/SA token/GPU request·RBAC/source/key/API/worker/DB rollout은 없다.
그 UID만 기존 Rancher TLS 목적지 TCP443으로 허용했다. resolver/hosts는 Pod namespace RO view·host 파일은 불변이다.
actor의 cgroup view만 원래 PID1 view에 진입했다. host/PID1 namespace 설정은 바꾸지 않았다.
자격은 같은 격리 system namespace의 임시 private emptyDir만 사용하고 host token 파일은 만들지 않았다.

서로 다른 세 attempt/S1을 보존했다. 실패2는 원래 daemon Owned Exited0·Unknown false다.
새 hash leaf2개를 한 번씩 설치했고 v430 설치 leaf·실패 log/owner·부분 이력은 덮어쓰지 않았다.
최종 canonical 설치본은 metadata 준비 응답1·CLI exit0을 기록했다.
같은 원래 supervisor Popen의 held pidfd로 TERM1을 전달했고 제품의 원래 Owned 경로가 daemon Exited0을 기록했다.
각 원래 exact empty parent에서 StopUnit1·동일 PID1 JobRemoved done을 기록했다. 세 S1 모두 Unknown false다.
기존 parent/creator/daemon 이력은 불변이다. GPU/독립 fence/전체 반환/사용자 LWS/비영 중앙 정산 수용은 아니다.

영속 resource 쓰기: Pod create1/label CAS1/policy create1/known UID delete2, 별도 server dryrun2다.
host exec 전체 수는 추정하지 않는다. Pod/정책만 UID 조건으로 정리했고 private emptyDir 자격도 제거됐다.
독립 기존 helper가 세 prefix file표44·원래 S1/log hash를 RO 대조했다. 원래 mount4635/pin/부분 이력은 보존됐다.
API350·node/helper·system Pod/product LWS sample0은 환경 기록이지 fence/물리 반환 증거가 아니다.
보존35DB/managed DB 접촉0·기존 Unknown/Credit/slot/source 변경0이다.

## 다음 필수 개발·시험

P1-O3: 개인 임시 driver 없이 정식 host cgroup/TLS entrypoint 설치 환경을 수용하고,
적격 original source/session·signed first/restore custody·사용자 LWS를 현재 권한과 중앙 경로로 연결한다.
이어 실제 GPU/whole-owner/독립 fence/전체 반환/기존 중앙 적격 비영 정산·지원 멀티노드를 검증한다.
same P2 공식 offline 분리 DB/API/CLI/worker 여정 → P3 배포·장애·복구/RC·최종 전체 회귀로 종료한다.
첫 배포판 미완료·같은 승인 재질문 없음·세 capability를 CNI 두 net capability로 확대 해석하지 않는다.
