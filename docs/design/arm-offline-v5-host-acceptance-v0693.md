# v0.693 — ARM offline 설치·공식 V5 import 수용

기준 `a94b7d2` / schema062. 실제 제품은 source `75d4796` / image690이고 개발693은 실제 검증과 문서만 추가한다. [검증 증거](../evidence/arm-offline-v5-host-acceptance-v0693-2026-10-17.json). 첫 팀 배포판은 미완료다.

## 환경·기존 승인과 허용 영향

같은 cluster/user-25cp2/system namespace·Spark node UID/boot·원래 toolkit helper/DS·제품4 UID/Ready/restart0을 재검사했다. host Python3.12.3의 binary SHA·inode·glibc2.39·platform parent inode/owner/mode·가용 공간을 고정했다. 기존 ARM prefix20개와 source/material196파일의 SHA를 전후 보존한다. source196은 기존168과 v678의 새epoch28이며 새boot의 current 등록을 설치 성공으로 자동 변경하지 않는다.

이미 승인된 hostPID·AppArmor Unconfined·SYS_CHROOT/SYS_PTRACE/SYS_ADMIN·RO host root·RW exact platform parent 조합이다. installer는 privileged=false/hostNetwork=false/SA token 미탑재·고정 helper image Never·GPU request0·bounded emptyDir256Mi/deadline3600초·전용 deny-all 정책이다. 쓰기는 새 불변 prefix와 원래 임시 stage에 한정했다. 새 RBAC/OS/driver/firmware/CNI/원래 runtime/observer/source/key/epoch/GPU 실행 권한 변경0이다.

## 단일 공식 설치와 실제 ARM 검증

v691에서 준비한 capsule SHA `31797480cc25d625027087ab054d07a55bb4f9b469014fdc7a34ecebe4228b4d`·manifest SHA `1032e41016159726d1b9b1530fc9cd491f5de3662b447cc7fe29d4c6bd40eb5a`를 재검증했다. 공식 설치자 SHA `e5e33a476caaebe0cff7f2b9ab868cda0f94fd7c049a2e4909b4b204d8c182a4`와 현재 Python SHA를 묶어 한 번만 호출했다. 새 TLS/bearer를 만들지 않고 원래 installer Pod stdin으로 capsule·설치자를 전송했다. credentials/keys 포함0·네트워크 의존 없는 locked offline 설치이며 private 임시 driver가 아니다.

새 prefix는 `/var/lib/gpu-platform/runtime-pilot-ac11602c2c49d9248ec1edd114ab6047`다. product wheel7·dependency31·전체 payload754·CLI27·원래 pause archive의 config/tree를 실제 host 설치 위치에서 확인했다. layout29개를 원래 prefix inode/manifest pin에 묶어 독점 생성했다. 새 key/source/native 실행 권한 생성0이다.

설치된 핵심 import37개가 fresh prefix의 실제 regular file이고 같은754-payload/wheel의 SHA와 일치함을 확인했다. 명시적 `runtime-original-target-driver-lifecycle/v5`와 원래 lifecycle/pin 클래스도 패키지에서 확인했다. containerd/shim/uv 버전·고정 runtime config dump는 exit0이며 private FD 없는 frontend는 빈 출력/exit2로 거절했다. native daemon·kubelet·NRI/BPF 관측이나 GPU workload는 시작하지 않았다. 원래 노드 CNI를 복사/실행/수정하지 않았다.

## 원래 UID 정리·독립 재개방·현재 제품 보존

최초 Ready 관찰은 AssertionError/exit1이었다. 원래 생성은 반복하지 않고 같은 Pod UID의 후속 Ready 검사를 통과한 뒤 공급·단일 설치를 진행했다. 조기 관찰 거절 원문을 보존하며 세부 실패 조건은 확정하지 않는다.

installer Pod와 deny-all 정책은 현재 권한·원래 UID precondition으로 정리했다. Pod 부재를 먼저 관찰한 다음 정책을 정리하고 두 객체 부재를 다시 확인했다. 원래 RO helper에서 같은 설치를 다시 열어 file/manifest/payload754/import37/native/layout29를 대조했으며 정리 전후 readback이 같았다. 기존 prefix20/source196 SHA·parent inode와 원래 stage의 empty 상태도 확인했다. 새 prefix/원문은 보존하며 API 부재를 GPU 반환/fence로 해석하지 않는다.

같은 issuer의 기존 로컬 서명 경로로 사용자 token을 준비해 같은 제품 API TLS GET을 수행했다. OIDC issuer/key를 회전하거나 관리자 자격을 host에 전달하지 않았다. 제품690 Ready4/restart0·기존 DB/PVC UID/non-release Secret·node/helper를 보존했다. 원래 ExecutionUnknown/rev6·예약 active·Unknown180µC/Credit held180/차단·meter source0/report 없음/release false다. 정상 API의 DB 조회는 있으나 수동 SQL/migrate/35DB 접촉0이다.

## 관련 시험·수용 경계와 다음 티켓

예비 sandbox 실행은350 수집/실행 중317 통과·fixture 준비 오류33·exit1이었다. 같은 제품/시험 소스를 유지하고 별도 `/tmp` 결과 경로의 실제 개발 호스트 실행으로350 수집/실행/통과를 확인했다. 예비 결과를 최종 통과 수에 합산하지 않으며 원문과 terminal을 보존한다.

관련8파일 **350 수집/350 실행/350 통과·신규0**·경고2·실패/오류/skip0·collection/JUnit exact다. source1697는 전후 SHA가 같고 제품/설치자/시험 코드 변경0이다. partial 설치/layout 보존·재시작 채택 거절·32-way 단일 승자·inode/권한/symlink/손상·fresh import 누락/교체/duplicate wheel·V5 import closure 회귀를 실제 LOCAL로 다시 실행했다. 이전 source의 통과619/1925은 이번 결과에 합산하지 않았다. 전체 프로젝트 수집/실행0이며 RC 고정 소스 전수는 남아 있다.

SQL001..062/uv.lock/원본11/동결45·v691/v692 비공개 증거 SHA·역사 서명/native/dump·oldGap/Unknown을 보존한다. 설치·version/import 성공은 사용자 실행 lease나 관측 연속성·allocation/fence·물리 반환·중앙 비영 정산 권위가 아니다. 기존 RM USER-only release 거절도 유지한다.

다음 **P1-O3/R2:** 설치된 공식 V5의 원래 actual capture/115pin/owner 상실·DMA 입력 출처를 fresh build/target/current 권한·hook/map/pin/FD 영향 대조 후 검증하고 shared/exporter-peer/preexisting/pool/deferred/firmware 완전성을 원래 end/fence/전체 host FD-VMA와 적격화한다. 같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 V5 설치/OS·불필요한 source 등록 반복과 oldGap/Unknown 소급 해제0이다.
