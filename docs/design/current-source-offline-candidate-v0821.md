# v0.821 — 최신 소스 offline 준비와 실제 수용의 경계

[현재 상태](status.md) · [필수 잔여](../handoff/sol-development/04-remaining-work.md) · [검증](../evidence/current-source-offline-candidate-2026-10-21.json).

## 이번 완료 범위

제품 commit `9e6d4f96c99b75d89957a6cad1158ee316d87683`/schema062/source2065 SHA `f3e948b8a9c0053a4294beb51b15c8cfff348ed4f25c057c42eb56c0460cb42d`를 그대로 사용했다. v0.818–820의 복구·claim native guard·종료 전 witness/physical v2가 현재 wheel payload858에 포함된다. 원래 공식 빌드/설치 템플릿·offline 캐시를 재사용하며 생산/TEST 변경0, 신규 pytest 수집/실행/통과0이다.

| 산출물 | 실제 검증 | 수용하지 않은 범위 |
| --- | --- | --- |
| 새 제품 wheel7 | source payload858과 zip payload 일치·각 builder exit0 | 새 pytest/전체 회귀 통과 아님 |
| AMD64/ARM64 native 각3 | containerd/shim/frontend offline build·ELF machine/길이/SHA·원래 upstream1409/현재 입력38 | ARM 실행·runtime 기동·GPU 실행0 |
| 새 v6 capsule2 | 각45파일+manifest/46regular·tar와 private stage SHA/mode·현재 lock/의존31 | `/var/lib` host 설치·자격 포함·daemon 시작0 |
| AMD fresh offline 환경 | 제품7wheel/모듈7/import39/CLI27/의존31·개발 bridge0 | 실제 pilot/DB 수용0 |
| LOCAL CPU 이미지821 | source label·payload858/import39/CLI27/의존31/pip check·핵심5 installed import | node import/rollout·RC 승격0 |

CPU 이미지는 localhost Docker에서 기존 검토 base350을 재사용해 no-pull/network-none으로 빌드했다. smoke는 무네트워크·읽기 전용 rootfs·cap-drop ALL·no-new-privileges·UID10001·host mount0이다. config ID `sha256:fdc30472f2791013108e78d551ad608e3f364ca99472393e7fd130bde24865dc`는 registry manifest digest가 아니다. gzip131867019바이트/상한134217728/여유2350709이며 전송 자체를 수행하지 않았다. 기존 이미지32개는 그대로다. ARM minimum glibc2.27/AMD2.34는 dependency 호환 하한이지 host 실행 증거가 아니다.

private `/tmp/gp821-release.HIGvXP5C`에 최종 감사211개/audit `956219ec`/result `3d0a30ec`를 보존했다. 초기 이미지 준비의 잘못된 metadata 인자 TypeError는 Docker build 전에 발생했다. 최초 감사는 private umask077 때문에 stage 실행물이0700인 것을 tar manifest0755와 같아야 한다고 잘못 단언했다. 원래 script/오류를 남기고 tar mode와 private stage mode를 구분하도록 감사만 보정했다. 제품·capsule 수정/빌드 재시작은 없다. 봉인 후 문서·검토·커밋 검사는 별도 기록한다.

## R580 지원 확인과 제한된 후보 판정

NVIDIA OS 안내는 Spark에 Release580/open kernel modules를 명시한다. 일반 DGX 제품의 상위 driver 권고를 Spark 검증으로 해석하지 않았다. [공식 OS 안내](https://docs.nvidia.com/dgx/dgx-os-7-user-guide/additional_software.html). 별도 [Spark release notes](https://docs.nvidia.com/dgx/dgx-spark/release-notes.html)의 버전 표는 이번 실제 host 조회가 아니며, 과거 실제 설치580.178.04보다 낮은 표를 근거로 downgrade하지 않는다.

추가 후보 `NV0000_CTRL_CMD_CLIENT_GET_CHILD_HANDLE/0xd05`는 pinned580.178.04 archive의 공개 header/`cliresCtrlCmdClientGetChildHandle_IMPL`에서 대조했다. 원래 caller client의 parent ref 아래에서 지정 class의 자식 handle을 얻는 범위다. 이 의미로는 cross-client/내부·kernel allocation의 완전 inventory나 물리 완료 barrier를 증명하지 못한다. **이 후보는 적격 backend로 수용하지 않았으며 driver API 호출0**이다. 모든 R580 대안 불가능을 증명한 것은 아니다. archive·두 원본 source SHA와 공식 응답은 private support decision에 보존했다.

driver 교체·reset/kill/unload·재부팅·새 host observer/hook/RBAC/권한·GSP/queue 전역 선행 조건 추가0이다. 완료 OS/같은 ALL 거절·기존 debug/counter 진단을 새 시험으로 재포장하지 않았다.

## 남은 필수 수용과 다음 개발·시험

현재 source의 직전 관련14파일394통과와 전체882파일26878수집만 기록은 보존하며 이번 smoke 수와 합산하지 않는다. 공급·승격 전 같은 제품 source의 전수 회귀와 현재 환경·권한·영향 범위를 확인해야 한다. 과거 image718/Ready/Unknown180µC 관측을 이번 현재 cluster 조회로 보고하지 않는다. 이번 cluster 접촉·host 설치·GPU 실행·업무 source/Unknown/Credit/slot/정산 쓰기·보존35DB 시작/접속/migrate/신호0이다.

다음 **P1-O3/R2-A**는 exact580 적격 inventory/physical backend·원래 실제 source/S1/current/내구 Raw/archive/headACK·선행 witness·독립 allocation/end/fence/전체 FD-VMA다. 이어 같은 사용자 GPU/LWS 비영 중앙 정산·지원 실제 다중노드, 동일 설치P2의 완전 offline/TLS/분리DB/migrate→owner bootstrap→check/API·CLI·worker 여정, 고정P3/RC·최종 안정 source 전수를 수용한다. 기존 중앙 usage/release·원장·Credit/현재 권한/CAS/멱등/불변 감사 경로를 재사용한다. API404/Pod 종료/관측 누락·합성/ACK/서명만으로 반환/fence를 추정하거나 Unknown을 SQL/timeout/새 프로젝트/source로 우회하지 않는다.

**LOCAL packaging 완료는 실제 P1/P2/P3 수용이나 첫 팀 사용 배포판 완료가 아니다.** 선택 UI/부가 기능을 추가하지 않는다.
