# P1-O3/R2-A — FD/VMA 검사 전후 원래 task 구성 재검사

2026-10-22 / 기준 `4339e33` / 개발 v0.829 후속 / schema062.
[현재 상태](status.md) · [검증](../evidence/host-census-membership-2026-10-22.json) · [남은 작업](../handoff/sol-development/04-remaining-work.md).

## 제품 경로의 실제 공백

기존 장치 허용 전 `_foreign_fds`와 종료 `census`는 처음 `/proc`에 있던 PID/TID만 검사했다.
개별 task의 birth/cgroup·FD/VMA를 두 번 읽어도, 이미 검사한 process에 나중에 생긴 thread나
처음 PID 목록 뒤 생긴 프로세스는 읽지 못했다. 기존 종료 시험도 fork/exit 뒤 late child를
검사하지 못하는 결과를 명시했다. 이것이 곧 물리 반환 발행이라는 주장은 아니지만,
필수 host FD/VMA 관측의 불완전한 구성을 성공으로 반환하면 안 된다.

수정 전 새 시험4개에서 late process/thread를 두 제품 경로가 모두 거절하지 못함을 재현했다.
이 실패는 수정 후 통과 수에 더하지 않는다. 새 진단 profile이나 회계기 대신 제품 경로를 보정한다.

## 최소 변경과 비용

기존 mappings 모듈에 고정 `/proc`의 `host_task_inventory`를 추가했다.
caller 지정 PID/경로·발견한 task의 실행권한 채택·장치 접근·신호·자동 재시도는 없다.
원래 PID/TID별 start ticks와 cgroup을 보유하고, task 목록 및 전체 PID 목록을 다시 대조한다.
두 제품 경로는 검사 전 cut과 각 FD/VMA 읽기의 identity, infrastructure 현재성 검사 뒤의
새 cut이 같은지 비교한다. 뒤늦은 PID/TID·이미 검사한 task의 birth/cgroup 변경·소멸·읽기 실패는
불완전 census로 거절한다. FileNotFound를 task 종료 사실로 바꾸어 건너뛰지 않는다.

기존 process/task65536·FD/VMA 각1048576 상한과 bounded metadata 읽기, 원래 장치 정책·
anchor/deny/current/인프라 신원·두 번의 FD/VMA 읽기는 그대로다. 추가 비용은 task당
메타데이터 읽기와 두 cut 및 목록 대조이며, 장치 ioctl이나 GPU 작업은 추가하지 않는다.
호스트 churn 중에는 거절될 수 있다. 이것을 영구 장애나 allocation 종료로 해석하지 않고,
기존 caller가 별개의 새 읽기 전용 관측을 수행할 수 있다. 내부 자동 재시도로 양성을 고르지 않는다.

종료 결과의 기존 `census_sha256/tasks_examined/fds_examined` 형식과 journal/중앙 회계는 바뀌지 않는다.
오류 메시지는 기존 `RuntimeGPUDeviceMappingsRejected`로 제한한다. 기존 시험의 가짜 `/proc`는
같은 원래 metadata 포트를 명시적으로 공유하도록 보정했으며, sandbox PID 가시성 문제를
제품 identity 검사 완화로 고치지 않는다.

## 여전히 입증하지 않은 범위

두 일치하는 cut은 원자적인 전역 snapshot이나 FD 수명 이력이 아니다. 양쪽 cut 사이에 생겼다가
사라진 task, birth ticks 해상도 아래의 ABA, queued SCM/외부 위임·driver 내부 자원·지연 작업 전체를
이 검사만으로 닫을 수 없다. 검사 뒤에도 상태는 변할 수 있다. 원래 admission/커널 gate·
pidfd/cgroup/현재 권한과 적격 독립 driver/end/fence 증거가 별도로 필요하다.

따라서 이번 성공은 full GPU inventory·물리 반환·재실행 차단·제품 source-S1·LWS 정산이 아니다.
이전 Free/RX·SDK cleanup·exit86·private ACK 자료의 권위와 unresolved를 바꾸지 않는다.
보존DB35·Unknown/Credit/slot·SQL001..062·uv.lock·원본11·동결45·역사적 서명을 변경하지 않는다.
이번 소스를 설치 image829의 수용 결과로 표시하지 않는다.

## 최종 시험과 보존

고정 source2099에서 **관련6파일341개 수집·실행·통과(신규32),1023 phase·실패/오류/skip0·
원래 pytest/driver exit0·경고2·정적4/exit0**다. 목록 변동·읽기 중 소멸·이미 검사한 task의
birth/cgroup 변경·범위 초과·잘못된 ID·오류 비공개·새 관측·기존 복구/권한 상실을 검사했다.
신규32에는 실제 로컬 자식의 stat/cgroup·pidfd 양성 종료1개가 포함된다. 이 시험의 `/proc`
열거는 해당 자식으로 제한한 fixture이며 실제 full-host/GPU/pilot 수용으로 표시하지 않는다.
결과 형식과 원자 중앙 경로는 유지된다. 전체 프로젝트 수집·실행은 이번에0이다.

수정 전4실패와 첫 후보313수집/251통과/5실패/57setup오류·두 번째338통과는 별도 이력이다.
첫 후보의3실패는 비공개 오류 타입 기대값 변경, 나머지2실패와57오류는 sandbox의 원래 PID
신원 가시성 제한이었다. 원래 process 신원을 검사할 수 있는 로컬 환경에서 최종 고정 소스로
다시 수행했으며 제품 검사를 완화하지 않았다. 초기 mypy annotation 오류도 보정했다.
첫 감사의 baseline TEST 복사 시점 단언1실패는 보존하고, fixture import 표기 한 줄만 되돌린
bytes가 원래 기록 SHA와 같음을 확인했다. 원래 실패 시험을 다시 실행하거나 녹색으로 덮지 않았다.

생산3/기존TEST2/신규TEST1 외 기존2093 source·SQL62/uv.lock/원본11/동결45와 이전 실제211/
실패201 leaf hash가 동일하다. 최종 감사57자료 SHA는
`5af3303347d948ecbd1a64fe46f08e8a9c787fcfff4958c0e5c34441c6a424e2`다.
이번 cluster/GPU/새 hook·권한·host 설정·제품 rollout·DB35/Unknown/Credit/slot 변경0이다.

## 다음 필수 개발·시험

이 수정은 full FD/VMA 의무의 구체적 race 하나를 닫은 것이며 적격 driver backend의 대체물이 아니다.
원래 Root/descriptor·위임/지연 수명과 독립 end/fence를 결속하고, 적격한 원래 실행의 공식
Begin/Ready/Create cut/Start current/retain/relay→실제 source 신원/S1/내구 Raw/archive/headACK·
유실/재전송/재시작→같은 사용자 GPU/LWS 비영 중앙 정산·지원 실제 다중노드/진척·ETA/중지/drain→
동일 설치P2 사용자/복구→고정P3/RC·RPO/RTO·최종 안정 source 전수 순서다.
완료 kernel/capture·ALL 거절·OS/DB 공급을 반복하거나 Unknown을 새 source/project/tenant로 우회하지 않는다.
첫 배포판은 미완료다.
