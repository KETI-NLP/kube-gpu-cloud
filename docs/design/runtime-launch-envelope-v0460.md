# v0.460 — FIRST custody 이전의 CNI launch envelope 검사

기준 `d7dd80117d24de502c9bfd13cdeb489bebc5f857`/schema062.
[검증](../evidence/runtime-launch-envelope-v0460-2026-10-08.json), [현재 상태](status.md),
[다음 티켓](../handoff/sol-development/04-remaining-work.md).
기존 pilot을 보존한 독립 신규 설치 수용 기준을 유지한다. 새 설치457의 실제 제품/노드는455이며 이번460 코드를 재배포하지 않았다.

## 원인과 구현

기존 rootful CNI daemon은 SYS_ADMIN/NET_ADMIN/NET_RAW와 bounding-set 축소용 SETPCAP을
invoking thread의 effective/permitted/bounding 세 집합에서 요구한다. 이 검사는 기존 original
process에서 수행됐지만 CLI의 writable S1/host 준비보다 늦었다. 예측 가능한 launch 조건 부족을
새 FIRST custody를 소비한 뒤 발견할 필요가 없다. 실제 클러스터 기동 실패를 재현했다는 주장은 아니다.

기존 daemon의 동일 predicate를 `validate_execution_envelope`로 추출했다.
닫힌 startup decoder를 통과한 writable `_configured`는 pin/Kubernetes/bootstrap/writable S1보다 먼저 검사한다.
metadata-only는 새 root/capability 조건 없이 통과한다. readonly inspect와 Owned cleanup에는 이 gate를 추가하지 않는다.
original process `_creator`는 같은 함수를 계속 호출한다. 초기 성공을 캐시하거나 기동 직전 권한 재검사를 제거하지 않는다.
필요 capability mask, child bootstrap, NNP/bounding/ambient 조건, native reader와 중앙 admission은 변경하지 않는다.

이 검사는 deny-only 기술 조건이다. 권한 승인·현재 사용자 admission·allocation/fence/deadline/physical·
실행 성공/Ready·정산·Credit 반환 증거를 만들지 않는다. 새로운 provider/observer/회계기/SQL/key/journal 없다.
이미 생성된 Unknown을 지우거나 바꾸지 않는다. preflight 이후 revoke나 native 불확실성은 기존 original 보존 규칙을 따른다.

## 실제 환경과 권한 차이

12:27:09 UTC readonly에서 원래 cluster/subject·두 node UID/boot/Ready/helper incarnation과
신규 제품namespace/scope/Queue/API UID·Ready를 확인했다. GET/self-review만이며 exec/DB 접속·resource/host/GPU 변경0이다.
이 현재성 조회는 API 사용자 인증/새 workload admission 또는 실제 native 수용이 아니다.

기존 승인된 hostPID/Unconfined/세 capability/RO root/RW exact platform-parent는 반복 승인받지 않는다.
추가 NET_ADMIN/NET_RAW는 그 승인에서 추정하지 않는다. 임시 Pod의 private network namespace만 사용하고
hostNetwork/RKE2 config/host network/기존 pilot·Unknown을 변경하지 않는 범위의 추가 질문을 보냈다.
이 기록 시 답변 미수신이며 추가 capability를 적용하지 않았다. SETPCAP은 기존 기본 capability를
bootstrap에서 bounding-set 축소에만 쓰고 실행 daemon에는 남기지 않는 기존 계약이다.
실제 적용 전 Pod network namespace·고정 egress·현재 대상/권한/UID/boot/원래 source·native artifacts를 대조해야 한다.

## 검증과 보존

신규30·관련6파일 최종 **278 수집/실행/통과**, fail/error/skip0·경고2·JUnit11.464초다.
각 필수 bit/세 capability 집합·non-root·잘못된 profile·초기 성공 뒤 revoke·v3/v4 실행 선언·
FIRST/retained S1 불변·32 concurrent deny·readonly Unknown·원래 ELF/process의 spawn 이전 재검사를 시험했다.
root/capability 양성은 TEST이며 real /tmp SQLite/S1와 로컬 ELF/pidfd 검증을 실제 CNI/GPU로 표시하지 않는다.
fresh PostgreSQL이 필요한 사례는 이번 묶음에 없으며 보존35DB 접촉0이다.

초기 제한 PID view의240 pass/2 fail/34 setup error와 mock 보정 뒤276 pass는 최종 수에 합산하지 않는다.
보호 검사 supplemental 파일명 오기 exit1도 실제 읽기 실패이며 보정 뒤104개 이전 private 참조를 검증했다.
전체483파일 **12,938 수집만**, 전체/installed 회귀 실행0이다. Ruff/format3·mypy2 통과다.
SQL/lock63·baseline SQL53·원본11·동결45·native62·역사 원문·직전102+supplemental2 참조를 보존했다.

## 다음 필수 개발·시험

새 scope의 실제 허용 이미지/argv·current policy/placement/route/group network와 원래 Pod/member 신원을 먼저 연결한다.
공식 signed FIRST/pre-CID creator·native pre-pin·v3와 독립 source4를 사용하며 이전 S1/source437을 adopt하지 않는다.
추가 network 범위가 승인되면 current/pinned artifact를 확인하고 private daemon/CNI의 실제 기동과 실패/재시작을 수용한다.
단독 CRI routing 응답을 kubelet/LWS 사용자 실행이나 GPU 성공으로 표시하지 않는다.
이어 actual root/member/GPU·원문/head-ACK/current·철회/부분·전체 반환·같은 LWS 비영 기존 중앙 정산/claim·멀티노드다.
같은 설치 P2 전체 여정→P3 backup/restore/RPO/RTO/운영/RC·최종 고정 전체 회귀가 남았다. 첫 배포판은 미완료이며 일정 확정 근거는 없다.
