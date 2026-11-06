# 원래 S1 쓰기 차단의 실제 공급과 적용

2026-11-06 · 제품 `2cbf2907` / v0.829 후속 / DB schema068.
[현재 상태](status.md) · [파일 차단 계약](incident-original-S1-write-fence.md) ·
[검증](../evidence/incident-original-S1-installed-fence-2026-11-06.json).

검증한 파일 차단 모듈을 두 노드에 정식 offline 공급하고, 이번 사고의 원래 S1 inode 두 개에
공식 명령으로 실제 적용했다. 열린 writer를 제외하는 read lease와 내구 intent 뒤 immutable 설정,
정확한 `EPERM`, 별도 옛 코드의 쓰기 거절·새 프로세스 재생을 확인했다.
이는 원래 기록의 쓰기 차단이며 GPU 실행 종료·장치 권한 회수/재수용·최종 사고 결정은 아니다.

## 같은 제품 배포물과 설치본 시험

깨끗한 제품 커밋에서7wheel·977파일을 offline 빌드했다. payload SHA는
`fc67dbcb9469d78270b45743994f3531dd40027613ed1e2fec8888daa0048aa9`다.
의존31wheel·build tool161파일·upstream1,409파일을 보존했고 외부 다운로드는 없다.
동일 payload에 결속된 amd64/arm64 native3개씩·V6의45자료/아키텍처와 공개 배포물9개를 대조했다.

소스 package bridge 없는 wheel-only 설치본에서 관련9전체파일을
**304수집·304실행·304통과·신규0·실패/오류/skip/중복0·경고2**로 검증했다.
수집/JUnit 고유 ID·2,475 code SHA·977 설치 payload 불변과 새 `/tmp` PostgreSQL 종료를 확인했다.
앞선 소스304·TEST 파일 커널 검증2회는 이번304에 더하지 않는다. 이번 전체 수집/전수 실행은0이다.

새 비활성 prefix는 `/var/lib/gpu-platform/runtime-pilot-fc67dbcb9469d78270b45743994f3531`다.
기존 승인된 system namespace의 installer CPU Pod/NetworkPolicy를 사용했다. hostPID·AppArmor
Unconfined·SYS_CHROOT/SYS_PTRACE/SYS_ADMIN·RO host root/RW platform-parent 범위를 유지했다.
SA token·GPU 요청·새 RBAC·hostNetwork·daemon 실행은 없다. 양 노드 설치는 exit0이며
공식 entrypoint27개씩·원래 이미지·새 wheel-only 설치를 확인했다. 자기4객체는 UID/RV 조건으로 정리했고 quota0이다.

## 원래 파일에 대한 공식 최초 적용과 재생

사고 `0cd14f4c-a948-416f-8b8f-c7006296eaac`와 group
`cc0faedb-57e3-4c1d-a9ff-fde8e68c402c`만 처리했다. 기존 grant1/generation1·원래 retirement/custody와
중앙 quarantine을 대조했으며 NoGrantIssued로 바꾸거나 이전 종결 사고를 다시 열지 않았다.

설치된 `gpu_platform_agent.incident_s1_write_fence`를 기존 helper의 자기 프로세스에서 실행했다.
helper UID·node/boot·PID1 mount/PID namespace·prefix/manifest·977파일 SHA·원래 ready·S1 pin/raw/head와
표식을 먼저 대조했다. 기존 운영자 자격·startup/ready 입력은 자기 `/run` tmpfs0700/0600만 사용하고
종료 후 제거했다. source private key·Kubernetes token은 전달하지 않았다.

각 노드 최초1회와 별도 프로세스 재생1회, 총4개 공식 명령 모두 exit0이다.
최초2개만 `created=true`이며 재생2개는 `created=false`와 정확히 같은 영수증이다.

- workstation1 영수증 SHA: `3232bed329ef62c1784ea1ff42839f1ee70a1d3be434ae31327c280cb1471832`
- Spark 영수증 SHA: `1eb89bd217c5082049648b278a70bfb53f11668f2b6ece6a6919bf56b42cafb2`

원래 S1 옆에 exclusive0600 intent/result를 내구 보존했다. immutable은 해제하지 않았다.
각 명령 뒤 별도 옛967 Python 프로세스의 nonblocking write-open도 `EPERM`으로 거절됐다.
이 검사는 SQL·write·truncate를 하지 않는다. SQLite 원문 총24,576바이트·header/head·불변 이력·
기존 표식2개는 같다. 새 키/source/journal이나 과거 실행 이력을 만들지 않았다.
새 flag와 파일 차단 사실을 물리 반환·모든 커널 실행의 fence·장치 재수용·정산 권위로 승격하지 않는다.

## 독립 보존 대조와 현재 상태

적용/재생 뒤 새977/45자료씩과 기존976/45자료씩·967파일·기존 manifest·source119/키·
원래 S1 bytes/head/표식·현재 flag/영수증을 독립 대조했다. READ ONLY35테이블은 전후·각 명령 뒤 동일하다.
중앙 `a1a76d6a`의3 Ready/사용자 worker0·gateway `f6f4b9d8`의2개/binding·guard2를 유지했다.
사고는 AwaitingFencing이며 **GPU 예약량2/Credit780μC Unknown**과 quarantine을 유지한다.
GPU·BPF·서비스·driver·reset/reboot·migration·guard 삭제 재시도/우회는 없다.

첫 로컬 조립은 backup 상위 디렉터리 신원/권한 검사에서 목적지 생성 전에 거절됐다.
해당 목적지 부재를 확인하고 새 private `/tmp`에서 기존 검사 그대로 조립했다. 공개 staging
1,144,445,137바이트는 전부 SHA 대조 후 backup으로 옮겨 보존했으며 `/tmp` 원본만 정리했다.
호스트 읽기 검사 뒤 중복 로컬 checkpoint 저장 오류는 기존 결과와 현재 checkpoint를 대조해 기록만 보완했다.
실제 설치/CREATE를 불확실하게 재전송하지 않았으며 이 진단들을 시험 통과 수에 넣지 않는다.

## 다음 필수 작업

완료한 공급·표식·원래 파일 차단을 반복하지 않는다. 다음 P1-O3/R2는 현재 사고에 맞는 실행 종료/차단·
자원 회수/장치 재수용의 적격 생산자와 검증기를 기존 독립 중앙 결정에 연결하고,
권한 철회·오류 boot/장치·정상 정산 경쟁·단계별 실패/재시작을 수용하는 것이다.
과거 다른 사고의 kernel-transition/driver 영수증이나 이번 파일 영수증만으로 보류를 해제하지 않는다.
기존 CAS·멱등성·원자 회계/감사를 사용한다. 이후 정상 비영 GPU/다중노드 P1 → 같은 설치 P2 →
P3 복원·운영·고정RC/최종 전체 회귀가 남아 있으며 전체 목표를 줄이지 않는다.
