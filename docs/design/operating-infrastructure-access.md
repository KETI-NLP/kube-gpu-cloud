# 예약 전 인프라 권한 검사와 실제 최소 GET 연결

2026-11-02 · 기반 `82349e8a` · v0.829 후속 / schema066.
[검증](../evidence/operating-infrastructure-access-2026-11-02.json).

개발 전용 같은 workstation1/Spark에서 이미 승인된 개발을 계속한다. 추가 GPU나
상위 kubeconfig를 요구하지 않으며, 과거 Unknown의 근거 부재를 개발 전체 중단으로
취급하지 않는다. 이번 묶음은 P1-O3/R2의 사전 권한 연결이며 물리 제어 인계 완료는 아니다.

## 원인과 구현

기존 native 사전 검사는 실행 namespace와 노드 등만 확인했다. 이후 중앙 예약을 거친
`OriginalGPUInfrastructure`는 gpu-operator namespace·지정 Pod·DaemonSet도 읽는다.
이 읽기 누락을 예약 뒤에야 발견할 수 있는 순서 결함이다. 실제 실행 계정의 자기 토큰
검사와 별도 명시 subject 검사 모두 필요한 GET7 거절을 확인했다. 운영자 kubeconfig의
권한 부족이나 GPU 기종 문제로 결론내린 것이 아니다.

`runtime_original_native_frame.infrastructure_native_access`가 기존 인프라 선언에서
정확한 namespace/Pod/DaemonSet 이름·UID를 유도한다. 같은 경로의 상충 UID는 거절하고,
기존 선언 검증을 private 파일 쓰기 전에 수행한다. 기존 예약 전 신원·SSAR·UID GET과
후속 current 검사에 합친다. persistenced는 기존 원래 PID1/unit 경로를 유지한다.

기존 RBAC renderer의 `--member-graph-only`에 다음 입력을 추가했다.

- `--infrastructure-namespace NAME=UID`
- 반복 `--infrastructure-pod NAMESPACE/NAME=UID`
- 반복 `--infrastructure-daemonset NAMESPACE/NAME=UID`

원래 `agent-execution` 계정·동일 실행 namespace만 허용한다. Pod1..32·DaemonSet1..16을
이름 지정 GET으로 제한하고 runtime/route/resource-budget/노드 등 다른 모드와 혼용을
거절한다. Role/Binding과 namespace GET 전용 ClusterRole/Binding, 총4개만 렌더한다.
기존 catalog scope owner·현재 DB 권한/대상 재검사·원래 UID·불변 intent/영수증·잠금·
유실 응답 대조·철회를 그대로 재사용한다. 새 회계기·GPU 권위·Unknown 해제 경로는 없다.
기존 v2/v3 입력은 보존하며 v4 영수증도 독립 재렌더로 원문 일치를 확인한다.

UID GET과 RBAC는 프로세스/FD 소유권 증명이 아니다. 실제 사용 시 기존
`OriginalGPUInfrastructure`의 원래 pidfd/cgroup·Pod/container/DaemonSet·boot·현재성
검사는 그대로 남는다. 타입 검사 보정도 원래 불확실 FD 보존 함수 호출을 변경하지 않는다.

## 시험과 실제 수용

최종 관련6전체파일 **147수집/147실행/147통과·신규29**다. 별도 collect-only147/실행0,
실패/오류/skip/중복/잔여 임시PG pid0·경고2·시험 전후 source10 SHA 일치다.
Ruff check/format6·mypy4 통과·현재 프로젝트 전체 수집/전수0이다.
누락/과잉 권한·UID 교체·상충 선언·모드 혼용·현재 권한 철회·응답 유실·원래 원장
재개·동시 설치·완료 객체 삭제 후 재생성 거절·철회 후 재실행을 새/tmp PG로 검증했다.
이 실패/경쟁/재시작은 로컬 시험이며 실제 클러스터 장애 주입은 아니다.

실제로 기존 owner와 scope-worker DB 역할/TLS를 사용해 GET 권한4개를 설치했다.
namespace1/Pod4/DaemonSet2의 원래 UID를 대조했고, replay POST0/DELETE0·별도 verify를
완료했다. 전후 명시 subject SAR14씩은 GET7 거절→허용, 위험 권한7 거절 유지다.
Secret·이름 없는 Pod GET/list/watch·exec·이름 없는 DaemonSet GET/list를 허용하지 않는다.
실행 계정 자기 토큰의 실제 전체 native 검사도 **각 노드 SSAR34/GET10·신원 전후**를
통과했다. 후속 호출 합계는 SSR4/SSAR82/GET20이며 SSAR82에는 별도 추가14가 포함된다.
현재 CA/서비스 UID/Endpoint·TLS 이름 검증을 유지하고 단기 토큰은 메모리에서만 사용했다.

초기 로컬 실행52통과와 타입 보정 전147통과는 최종에 더하지 않는다. sandbox의 PG 시작
오류67통과/80오류·최초 계획 준비의 TLS EOF도 보존했다. 후자는 효과 전 실패였고 원래
역할의 읽기 전용 연결 성공 후 같은 render/owner로 준비했다. 근본 원인을 확정하지 않았다.
자기 검사 래퍼의 AST 목록 선택 오류는 TokenRequest1 뒤 검사 호출 전 실패였다.
선택만 수정했고 권한을 재설치하지 않았다. 총 메모리 단기 토큰3·저장/출력0이다.

공식 GET4·원래 source4 현재revision3/옛401×4·원문92파일을 다시 확인했다.
Unknown6/예약 활성·Credit 보류180/청구0·각 quota GPU예약2, 제품 API/DB/PVC,
user-worker0/gateway0/가드2는 보존했다. 설치물933/5dc8·wheel·SQL001..066·uv.lock·
원본11/동결45·보존35DB는 변경하지 않았다. 이번 host 쓰기/GPU/BPF/NRI/정산0이다.
GET 권한4개는 원래 설치 영수증과 함께 보존하며 철회는 기존 원래 UID 조건 경로를 사용한다.

## 다음 필수 작업

P1-O3/R2의 같은 두 노드 원래 native/인프라 제어·FD의 prospective 인계와 실제
실패/경쟁/재시작을 연결한다. 이어 실제 사용자 LWS/GPU/NRI/raw/archive/headACK·
현재성/유실·재전송·재시작·독립 allocation/반환 심사와 기존 비영 usage/release·원장·
Credit 정산·다중노드→동일 설치 P2 API/CLI/worker 여정→P3 배포/복구/RC 전수다.
완료 설치/중앙 정렬/metadata 시험 반복·과거 FD 채택·Unknown 임의 해제·별칭 우회·
GPU reset/드라이버 변경·선택 기능 확대0·첫 배포판 미완료다.
