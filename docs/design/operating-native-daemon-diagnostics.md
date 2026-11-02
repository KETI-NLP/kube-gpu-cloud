# 원래 creator별 daemon 진단 로그와 정상 다음 실행

2026-11-02 · 기반 `ef3f232c` · v0.829 후속 / schema066.
[검증](../evidence/operating-native-daemon-diagnostics-2026-11-02.json) ·
[직전 실제 두 노드 수용](operating-native-control-acceptance.md).

## 원인과 수정

직전 실제 W1/Spark의 daemon·CLI 정상 종료와 원래 parent 정리는 완료됐다. 그러나
`OriginalDaemonProcess.start()`는 설치 prefix 전체에 고정 `original-daemon.private.log`를
O_EXCL로 생성했다. 다음 명시적 CLI의 원래 creator가 달라도 이전 정상 실행의 로그와 충돌한다.
로그를 지우거나 새 설치로 이 증상을 숨기는 대신 이름의 소유 범위를 바로잡았다.

이름은 `original-daemon-<원래 creator 전체 신원의 canonical SHA256>.private.log`다.
기존 S1 creator 응답에 이미 기록되는 boot/PID/start ticks·부모/ELF·UID/GID·namespace/cgroup
전체를 사용한다. 숫자 PID·현재 PID 검색이나 사용자 제공 파일 경로를 사용하지 않는다.
원래 creator가 같은 다른 wrapper도 같은 이름과 충돌하므로 재실행 우회가 되지 않는다.
새 명시적 CLI의 새 원래 creator만 자기 다른 로그를 사용한다.

기존 prefix FD/pin·O_EXCL/NOFOLLOW/CLOEXEC·0600·이미지 저장소의 원래 flock/FD·현재
권한/원래 creator·기동 intent/Known·원래 pidfd 종료 계약은 그대로다. 로그 이름도 기존
local policy pin에 포함해 변경 시 current/기동을 거절한다. 입력/current 상실 후 원래 자기
child 정리는 새 로그 경로나 새 admission 성공을 요구하지 않는다.

과거 공용 로그와 다른 실행 로그는 삭제·덮어쓰기·채택하지 않는다. 로그·해시·새 파일명은
현재 owner·이전 정상 종료·GPU 반환/fence·정산 권위가 아니다. 활성/불확실 기존 실행에 대한
S1/원래 systemd/current/저장소 잠금과 중앙 예약 심사를 새 로그로 우회할 수 없다.
metadata worker 재시작은 원래 session을 유지하며 자동 daemon 재시작을 추가하지 않았다.
S1 header/request/event·API/CLI wire·DB schema/source/회계 형식과 기존 중앙 경로 변경0이다.

## 시험과 실제 증거의 구분

고정4766 source SHA·관련11전체파일 **669수집/669실행/669통과·신규16**이다.
실패/오류/skip/중복/잔여 임시PG0·경고2·별도 collect-only669/실행0·Ruff check/format6·
mypy1(import 추적 제외)을 수용했다. 현재 프로젝트 전체 수집/전수0이며 이전500을 합산하지 않는다.

신규16은 전체 신원 결속·미타입 입력5·공용 로그 보존·동일 로그 file/directory/symlink 충돌3·
정책 변경 후 거절/자기 종료·서로 다른32객체 경쟁·같은 설치의 **실제 새 로컬 caller 두 개**
순차 시작/종료·원래 caller가 살아 있을 때 새 caller 저장소 잠금 거절·종료한 같은 creator의
새 wrapper 재시도 거절·기존 S1 creator에서 로그명 유도/새 request 필드0을 검증한다.
로컬 ELF/exec/pidfd·격리 user/net namespace와 TEST systemd/cgroup 배치를 사용했다.
이것은 실제 클러스터의 새 소스 재기동·GPU 실행/반환 수용이 아니다.

실제 작업은 읽기 전용이었다. 기존 RO helper로 두 노드의 직전 원래 S1/로그·daemon/CLI 종료·
unit/cgroup 부재·Memory 자격0·기존 route/빈 native root가 동일함을 대조했다.
공식 GET4/4는 Unknown revision6/예약 활성·보류180/청구0·각 GPU예약2를 보존한다.
원래92파일·제품 API/scope-worker/DB/PVC·gateway0/가드2·원래 source/키/이력은 변경하지 않았다.
새 payload의 실제 node 설치·중앙 image·source CAS·GPU/BPF/NRI·업무DB 쓰기는0이다.

## 오프라인 공급과 다음

제품933파일 중 변경은 `gpu_platform_agent/runtime_daemon_process.py` 하나다.
새 payload는 `5dc8eb4f902a52090ca2eaead01fc6aa6a8b6878b8a02c1c781670997b871c97`이다.
고정161도구로 제품 wheel7+의존31과 새 격리 설치환경의 전체933bytes를 검증했다.
원래 공개 upstream1409파일 SHA 일치 사본에서 amd64/arm64 native3바이너리씩을 새 전체
Python payload에 결속해 빌드했다. native 소스 변경은 없다. 옛 binary manifest만 수정하지 않았다.
V6 capsule 두 개의 각45자료 SHA/모드·전체933파일을 독립 대조했고 공개9자료를
`.local/release-native-diagnostics-5dc8eb4f902a`에 보존했다. 자격·키·DB·관측 원문은 없다.

이는 로컬 공급 완료다. 실제 node 설치933/45e866c0와 중앙 image933/3ab는 그대로이며
그 이전 빌드의 공용 로그 충돌을 새 코드가 이미 해결했다고 보고하지 않는다.
정상 내용 주소 기반 업그레이드와 이번 결함을 새 prefix만으로 회피하는 것은 구분한다.
SQL001..066·uv.lock·원본11·동결45·보존35DB·`pilot_gateway_cpu.py` 보존이다.
비공개 audit77참조 SHA `a05a624fc90744a5ec1bb0bcb404de68298fa8298cdf7b5a359be67402006d13`와
직전108참조를 대조했다. 초기 Ruff import 정렬 진단은 보정했으며 최종 시험은 소스 안정 후 실행했다.

**다음 필수 P1-O3/R2:** 준비된 보정 설치물의 같은 두 노드 정식 설치/독립 readback과 원래
source ID의 사전 build CAS를 연결하고 실제 정상 다음 실행·native/인프라 prospective 인계·
실패/경쟁/재시작을 수용한다. 이후 같은 payload 중앙 image 일치·실제 activation/Go frontend/
GPU/LWS/NRI/raw/archive/headACK/current·유실/재전송·독립 allocation/반환 심사·기존 비영
원자 usage/release/원장/Credit/claim·다중노드→동일P2 공식 사용자 여정→P3 배포/복구/고정RC다.
옛 Unknown 임의 해제·새 DB/physical 별칭·새 회계·선택 기능 추가0·첫 배포판 미완료다.
