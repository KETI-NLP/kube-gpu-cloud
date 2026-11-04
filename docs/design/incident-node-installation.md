# 사고 복구 도구의 두 노드 비활성 설치

2026-11-04 · 기반 `1c43af92` · v0.829 후속 / schema067 유지.
[중앙 공급과 사고 접수](incident-recovery-deployment.md) ·
[이번 검증](../evidence/incident-node-installation-2026-11-04.json).

workstation1과 Spark에 중앙966과 같은 제품 bytes를 새 비활성 경로로 설치했다.
설치본에서 실제 사고의 장치·호스트 신원 읽기와 유지보수 도구의 공식 도움말을 확인했다.
이제 기존 helper 메모리에 새 제품 모듈을 주입하지 않고 설치된 복구 도구를 사용할 수 있다.
daemon·hook·GPU 동작이나 정상 재부팅은 아직 실행하지 않았다.

## 설치물과 승인 범위

직전 설치 회귀347을 통과한 동일 wheel7을 재사용했다. 새 wheel 빌드나 중앙 image/배포,
완료한 회귀 재실행은 없다. 기존 offline builder로 amd64/arm64의 native3개씩을 생성하고
source/overlay·제품 payload 결속을 대조했다. cache 원본1,409파일과 build tool161파일을 보존했다.
V6 각45자료·의존31wheel·원래 pause image·uv·파일 mode를 검사하고 공개 설치물9개를
backup 볼륨에 보관했다. 자격·source key·DB 자료는 capsule에 포함하지 않는다.

새 prefix는 `/var/lib/gpu-platform/runtime-pilot-f3aa51acd72179caa1b4c68a42b3f10f`다.
제품966 SHA는 `f3aa51acd72179caa1b4c68a42b3f10f37790c75445f4504e701023b9a031a51`이며
중앙에 이미 설치된 제품과 같다. source9의 등록/키와 기존946 prefix를 새 것으로 대체하지 않았다.

기존 승인된 system namespace와 두 노드에 순차 설치했다. 원래 API·node/boot/helper UID,
새 경로 부재·기존946 bytes·자기 quota를 먼저 확인했다. installer는 기존 hostPID,
AppArmor Unconfined, SYS_CHROOT/SYS_PTRACE/SYS_ADMIN, read-only host root와 RW platform
parent mount 조합을 그대로 사용했다. 새 RBAC·hostNetwork·hostIPC·privileged·토큰 mount는 없다.
임시 emptyDir만 staging으로 사용하고 기존 host `/tmp`를 변경하지 않았다.

원래 installer의 AST는 공개 임시 이름과 expected payload933→966 외에 동일함을 대조했다.
불확실한 생성/설치/삭제는 자동 재전송하지 않고 원래 intent·부분 prefix를 보존하는 경계를 유지했다.
이번 두 설치는 모두 exit0, root0700 prefix, wheel-only 검사·entrypoint27개와 payload966을 확인했다.
자기 Pod/NetworkPolicy는 각각 UID·resourceVersion 조건으로 철회했다. 총4 UID의 부재와
system namespace 자기 quota 사용0을 확인했다. 새 prefix는 후속 복구를 위해 보존한다.

## 독립 조회와 실제 도구 실행

기존 두 helper에서 새 prefix의 manifest·45자료·966 bytes·root 소유·mode·inode를 별도로
읽어 installer 결과와 대조했다. 기존946 전체와 설치 전 manifest43/58개, source parent11개씩의
과거 원문451/452파일을 보존했다. 합903파일은 source 세대 전환이나 새 증거가 아니다.

새 설치본의 `incident_maintenance`, `incident_reboot`, `incident_driver` 3모듈을 실제 import하고
각 모듈 파일 SHA를 manifest와 대조했다. 자기 프로세스만 기존 승인된 PID1 mount/PID
namespace로 진입해 원래 사고 `a7b0ebf7-b070-4b62-af7a-c896c45b1495`의 실제 node/device/boot와
machine-id SHA·PID1·NVIDIA proc/char device 신원을 읽었다. 두 노드 filesystem type은
0xEF53이며 보유 FD로 고정 systemctl ELF를 읽었다. systemctl은 실행하지 않았다.
각 모듈의 공식 `--help` 3개씩, 총6개가 exit0이었다. source 모듈 주입·키/journal 접근·
Dispatch·CUDA library 호출·GPU reset·서비스 변경·reboot는 없다.

사후 원래 API에서 gp_api READ ONLY/verify-full TLS로 DB를 대조했다. 원래 source9 등록4행과
사고/예약/hold/usage/ledger/slot 노출은 동일하다. GPU예약2·Credit 보류180·청구0·active command0,
guard·gateway 중지·기존 route RBAC 철회를 유지했다. API와 worker를 다시 배포하지 않았다.

## 검증 기록과 다음 작업

이번 신규 pytest 수집/실행/통과는0이다. 제품/script/TEST bytes가 직전 검증과 같음을 대조해
기존 설치347·도구368의 provenance만 재사용했고 새 통과로 합산하지 않았다.
직전 전체35,407 수집은 이력이며 이번 전수 수집/실행은0이다. 실제 node 설치·도구 실행 결과와
로컬 합성/회귀 결과를 구분한다. SQL001..067/lock·원본11/동결45·원래92 SHA 쌍·보존35DB 비기동을 확인했다.
감사 초기에 Spark의 이전 manifest 수까지43으로 가정한 검증기를 노드별 사전 inventory 대조로
보정했다. 실제 manifest/설치 동작을 변경하거나 Spark 자료를 줄이지 않았다.

다음은 내구 source key·보존 DB/원문 백업과 복구 순서를 준비해 원래 사고의 실제 유지보수
Before/Dispatch/After와 source 전환·driver 장치 재수용을 연결하는 것이다. 동시에 빠진 독립
최종 심사와 기존 중앙 운영 부담·hold/quota/호출 slot의 원자 사고 종결을 완성한다.
검증한 같은 장치에서 새 실제 GPU 비영 정상 정산/다중노드→동일P2→P3/RC로 진행한다.
이 설치·호스트 읽기를 native fence/장치 반환 또는 사고 회계 승인으로 승격하지 않으며,
완료한 공급·조사·routine 승인을 반복하지 않는다.
