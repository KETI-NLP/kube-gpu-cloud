# 원래 S1 거절 도구의 노드 공급과 실제 검증

2026-11-06 · 기반 `3f761794` / v0.829 / schema068.
[현재 상태](status.md) · [로컬 계약](incident-native-retirement.md) ·
[검증](../evidence/incident-native-installed-denial-2026-11-06.json).

두 노드에 현재 제품을 비활성 설치하고, 설치된 공식 명령으로 이번 중단의 원래 S1에 거절 표식을
보존했다. 별도 프로세스에서 같은 표식을 재생하고 새 S1 gate의 거절을 확인했다.
이는 지원하는 새 S1 경로의 거절 수용이다. 옛 바이너리나 모든 커널 경로의 fence,
현재 실행 종료·장치 재수용·GPU 반환 또는 사고 정산 수용은 아니다.

## 오프라인 설치와 기존 자료 보존

깨끗한 현재 커밋에서 제품7wheel·전체976파일을 빌드했다. payload SHA는
`ad254a2327201a3350edbb3250ac901eb7f561452cc26199e7a6a2198ce858db`다.
기존 의존31wheel·build tool161파일·upstream1,409파일을 보존했고 외부 다운로드는 없다.
동일 payload에 결속된 amd64/arm64 native3개씩과 V6의45자료/아키텍처를 기존 공식 builder로 검증했다.
이전 설치를 덮어쓰지 않는 새 경로는
`/var/lib/gpu-platform/runtime-pilot-ad254a2327201a3350edbb3250ac901e`다.

기존 승인된 system namespace에서 원래 installer의 hostPID·AppArmor Unconfined·
SYS_CHROOT/SYS_PTRACE/SYS_ADMIN·read-only host root·RW platform-parent 조합을 그대로 사용했다.
SA token·GPU 요청·새 RBAC·hostNetwork·daemon 실행은 없다. 원래 UID/boot/helper와 신규 경로 부재·
공개 artifact SHA·호스트 Python·디스크를 먼저 대조했다. 중앙/guard/Secret 검사는 유지하고,
설치 중 quota는 실제 자기 Pod UID와 제한된 자원만 허용하도록 비공개 호출 어댑터를 맞췄다.
가짜 quota 응답이나 API snapshot을 사용하지 않았다.

양 설치는 exit0이며 각976파일·45자료·root0700 prefix·manifest pin·공식 모듈 도움말을 독립 대조했다.
자기 Pod/NetworkPolicy 총4객체는 UID/RV 조건으로 정리했고 quota0이다.
기존967파일 설치와 모든 기존 manifest·source119파일·키·원래 S1 두 원문 총24,576바이트/이력을 보존했다.
새 prefix에 source/키/과거 journal을 복사하거나 새 실행 권위를 만들지 않았다.

## 공식 최초 발행과 별도 프로세스 재생

대상은 사고 `0cd14f4c-a948-416f-8b8f-c7006296eaac`, group
`cc0faedb-57e3-4c1d-a9ff-fde8e68c402c`다. 원래 grant1건/generation1이 있는 사고이며 NoGrantIssued로 처리하지 않았다.
새 사고 접수나 이전 종결 사고 재개도 없다.

기존 helper에서 자기 프로세스만 PID1 mount/PID namespace로 진입해 새 설치의 공식 모듈을 실행했다.
기존 운영자 자격·startup·원래 ready 입력은 `/run` tmpfs의 자기0700 디렉터리/0600 파일만 사용했다.
실행 후 임시 디렉터리 제거를 확인했다. 서명 private key·Kubernetes token은 전달하지 않았다.

각 노드에서 `retire` 최초1회와 `status`1회, 별도 프로세스의 `retire` 재생1회와 `status`1회를 실행했다.
총8개 공식 명령 모두 exit0이며 표식은 최초2개만 생성됐다. 재생 결과는 `created=false`와 동일 SHA다.

- workstation1 표식 SHA: `5402d6e544fe4e28e8a49f6d6a4a4d8e54c560899e33f9a08fe35145cb9f10fd`
- Spark 표식 SHA: `f67d50e83bc3abc260b82f2e723713751dbb64f535e9dfb9f576c9e1c6ac7e4f`

새 S1 reader는 원래 디렉터리/pin과 원문/header/head를 유지하면서 `IncidentNativeAdmissionRetired`로
새 시작 검사를 거절했다. marker는 원래 S1 옆에0600으로 보존되며 기존 SQLite bytes·이력은 동일하다.
옛967 설치는 변경/재활성화하지 않았다. 옛 바이너리 자체가 새 표식을 검사한다고 주장하지 않는다.
공식 응답의 물리 반환·native fence·장치 재수용·정산 권위 필드는 여전히 false다.

## 중앙 상태와 시험

READ ONLY35테이블은 전후와 각 명시적 재생 뒤 동일하다. GPU 예약량2/Credit780μC Unknown·
원래 quarantine·이전 종결 사고·원장/Credit은 그대로다. 중앙 `a1a76d6a`의3 Ready/사용자 worker0·
4 Deployment/Secret UID·gateway `f6f4b9d8`의2개/binding·guard2를 보존했다.
GPU·BPF·서비스·driver·reset/reboot·schema migration·guard 철회 재시도/우회는 없다.
새 노드 설치와 중앙/gateway 전체의 동일 최종 cohort P2는 아직 수용하지 않았다.

소스 package bridge 없이 설치본 관련8전체파일 **263수집/실행/통과·신규0·실패/오류/skip/중복0·경고2**다.
새 `/tmp` PostgreSQL·실제 로컬 SQLite/파일·TEST host/kernel 시험이며, 수집/JUnit 고유 ID와
2,473 source SHA·976 설치 payload 불변·fixture DB 종료를 검증했다. 직전 소스263은 합산하지 않는다.
이번 전체 저장소 수집/전수 실행은0이다. 원래 SQL001..068/lock·원본11·동결45·내구92와 보존35DB 비기동을 확인했다.

최초 설치 어댑터의 positional 인자 오류는 첫 서버 dry-run 전에 종료됐다. 실제 객체 부재·빈 intent 디렉터리를
확인한 뒤 호출 형식을 보정했다. 이 진단은 제품 시험 통과로 세지 않으며 불확실한 설치/CREATE 재전송도 없다.
공개 빌드 staging 약1.1GB는 `/tmp`에서 backup 볼륨으로 옮겨 bytes를 보존했다. canonical 배포물9개도 backup에 있다.

## 다음 P1-O3/R2

현재 최종 사고 결정은 signed kernel-transition·장치 재수용 경로를 요구한다. 과거 다른 사고의 영수증을
이번 기동 전 중단에 대입하거나 표식만으로 이 조건을 생략하지 않는다.
다음은 원래 기동 전 종료와 현재 실행 종료/차단·자원 회수/장치 재수용의 적격 생산자/검증기를 연결하고,
권한 철회·오류 boot/장치·경쟁/실패·응답 유실·재시작을 검증하는 것이다.
기존 독립 중앙 결정·원자 회계/감사로 이 보류만 처리하기 전까지 Unknown을 유지한다.
완료한 설치·표식·접수/참조 공급·이전 사고·source 회전·driver/reset/reboot를 반복하지 않는다.

이후 같은 GPU의 정상 비영 정산과 지원 다중노드 P1→같은 설치 P2→P3 복원/운영·고정RC/최종 회귀로 마친다.
현재 상태와 티켓의 긴 이력은 별도 원문 파일로 이동했으며, 두 파일의 이전 bytes/hash와 전체 상세 계약을 보존했다.
