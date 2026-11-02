# 원래 인프라 핸들의 예약 전 준비와 현재성 검사

2026-11-02 · 기반 `a2b48790` · v0.829 후속 / schema066.
[검증](../evidence/operating-infrastructure-custody-2026-11-02.json) ·
[직전 실제 GET 권한 연결](operating-infrastructure-access.md).

## 구현과 경계

직전에는 예약 전 이름 지정 GET과 UID만 검사했다. 원래 프로세스·실행 파일·cgroup의
핸들은 후속 native owner가 생긴 뒤에야 열었다. 이 알려진 실패 지점을 앞당기기 위해
기존 `runtime_original_native_frame`에 `InfrastructureProcessPreparation`을 연결했다.

기존 선언과 후속 native의 같은64KiB 상한·NodeScope·원래 PID1/관리자·namespace를
검증한다. 기존 `InfrastructureKernelProcessHandle`과 `CgroupHandle`을 즉시 보유하고,
같은 관리자 stream의 persistenced InvocationID/PID/ControlGroup/상태를 대조한다.
같은 프레임의 `current`·예약 전 Ready·`poll`·member `bind` 전에 같은 핸들을 재검사한다.
PID·실행 파일·cgroup·stream·namespace 교체를 발견해도 다시 찾거나 핸들을 재구성하지 않는다.

부분 준비 실패와 정상 종료는 자기 읽기 전용 핸들만 닫는다. 하나의 close가 실패해도 나머지
모든 자기 핸들 정리를 한 번씩 시도한 뒤 오류를 전달한다. 관리자·서비스를 중지하지 않는다.
기존 close/원래 정리 분기에 새로운 생성 권한 검사를 붙이지 않았다. fork된 프로세스는
부모 준비 객체의 current/close를 사용할 수 없다.

이는 **사전 실패 방지용 읽기 전용 준비**다. native owner·GPU 장치 예외·BPF 경계·
물리 fence/반환·정산 권한을 제공하지 않는다. 기존 `OriginalGPUInfrastructure`는 이후 실제
owner에서 자기 원래 핸들, 전체 Pod/container/DaemonSet binding과 현재성을 독립 검증한다.
준비 객체를 그 owner로 채택하거나 과거 FD·Ready를 복원하지 않는다. 중앙 usage/release·
원장·Credit·CAS·멱등성·현재 권한·감사 경로와 제품 wheel/SQL은 변경하지 않았다.

## 검증 수준과 실제 결과

최종 관련6전체파일 **375수집/375실행/375통과·신규29**다. 별도 collect-only375/실행0,
실패/오류/skip/중복/잔여 임시PG0·경고2·source7 SHA 일치·Ruff check/format3·mypy1다.
원래 처리기/port/driver와 인프라 전체 파일을 포함한다. 같은 객체의32 동시 조회,
부분 process/cgroup/PID1 I/O 실패, unit/프로세스/cgroup/namespace 교체, 정리 중 오류,
실제 fork 거절, poll 실패 시 다른 I/O0과 bind 변경0을 검증했다. 기존 native/GPU 양성의
Kubernetes·PID1 응답은 TEST이며 실제 GPU 수용이 아니다. 로컬 실제 ELF/pidfd·fork도 포함한다.

실제 workstation1/Spark의 선언된 인프라3개씩을 원래 pidfd·실행 파일·cgroup 핸들로
대조했다. 최종 클래스 원문도 같은 두 RO helper의 메모리에서 실행해 원래 PID1 private
stream·같은 핸들의 연속 current와 유효하지만 다른 InvocationID의 거절을 확인했다.
자기 핸들 정리·unit 시작/중지 요청0·host 설정/GPU/BPF/DB/Unknown 변경0이다.
새 native owner나 member를 만들지 않았고 전체 native startup/Ready/close 재실행은0이다.
같은 시작 프레임에 준비 검사가 연결됐다는 부분은 코드/분기 시험이며 실제 전체 수명 수용은 아니다.

초기21/중간372·374 통과는 최종에 합산하지 않는다. 첫 관련369 실행의364통과/5실패는
실제 poll 분기 TEST 환경에 새 준비 객체가 없던 오류다. fixture와 순서 검증을 보정했다.
첫 실제 음성 검사2건은 all-zero InvocationID가 wire 형식에서 먼저 거절돼 전체 수용으로
삼지 않았다. 유효한 다른 값으로 고쳐 원래 unit 현재성 검사에서 거절되는 것을 확인했다.
중간 audit43을 최종으로 승격하지 않고 최종 고정 소스의 audit56을 사용한다.

공식 GET4·source4 현재revision3/옛401×4·원래92파일 해시를 다시 확인했다.
Unknown6/예약 활성·Credit 보류180/청구0·각 quota GPU2·제품/DB/PVC·중지 worker/
gateway0·가드2와 기존 GET 권한4개를 유지한다. SQL001..066·uv.lock·원본11/동결45·
기존933/5dc8 설치물·보존35DB 변경0·현재 프로젝트 전체 수집/전수0·첫 배포판 미완료다.

## 바로 다음 실제 구현·시험

기존 전체 bootstrap packet 두 개는 아직45e 설치를 가리키지만 실제 설치와 source 등록은
5dc8/revision3다. 이전 packet을 현재 입력으로 쓰지 않았다. 완료된 설치/FIRST/source CAS를
반복하지 않고, 현재 설치의 파일·layout/key/source3 입력을 기존 author/packet 검증 경로에
연결하는 것이 다음 작업이다. 이전 수명의 FD·Ready를 채택하거나 NodeScope를 별칭으로 바꾸지 않는다.

이어 새 준비 검사가 포함된 전체 native 준비/current/정상 close, 원래 native/인프라 제어
인계와 실제 실패/경쟁/재시작을 수용한다. 같은 개발 두 노드의 실제 LWS/GPU/NRI/raw/
archive/headACK·독립 allocation/반환 심사·기존 비영 정산·다중노드→동일P2 API/CLI/worker
여정→P3 배포/장애/복구/RC 전수가 남았다. Unknown 강제 해제·별칭 우회·GPU reset·
추가 GPU 필수 요구·반복 승인·선택 기능 확대 없이 전체 목표를 유지한다.
