# v0.677 — ARM offline 설치·공식 V3 import 수용

기준 `14bb2c6` / schema062. [검증 증거](../evidence/arm-offline-v3-host-acceptance-v0677-2026-10-16.json). 실제 제품은 source `8d66ad3` / image675다. 이번 개발677은 시험1파일만 변경하며 제품 코드·설치자·SQL·새 권위/회계기는 변경하지 않는다. v676에서 로컬 준비한 ARM capsule의 실제 호스트 공급을 수용하되, 이를 사용자 GPU 실행이나 P2 전체 수용으로 표시하지 않는다.

## 현재 환경·기존 승인과의 대조

동일 cluster/user-25cp2/system namespace·Spark node UID/새boot `740756ad-e5bb-4547-8f43-85c3dba85604`·원래 toolkit helper UID `5a209c69-1b17-49fe-bf2c-6e3d564e8750`/image/container/restart·제품675의4개 UID/Ready/restart0을 재검사했다. host Python3.12.3의 현재 binary SHA·inode·glibc2.39·platform parent inode/owner/mode·가용 공간을 읽어 고정했다. 재부팅 전 mount나 실행 신원을 새boot에 자동 승계하지 않았다. 기존 ARM prefix17개와 등록 source/key/token/material168파일의 원래 SHA를 전후 검증했다. 내용은 출력하지 않는다.

이미 승인된 hostPID·AppArmor Unconfined·SYS_CHROOT/SYS_PTRACE/SYS_ADMIN·RO host root·RW exact platform parent 조합이다. installer는 privileged=false/hostNetwork=false/SA token 미탑재/GPU request0·고정 이미지 Never·bounded emptyDir256Mi/deadline3600초이며 label 전용 deny-all 정책을 사용했다. 실제 쓰기는 새 불변 prefix와 임시 전송 stage에 한정했다. 새로운 RBAC/host 권한·OS/CNI/원래 runtime·observer·source/key/epoch를 바꾸지 않았다. 설치 준비에는 운영자 현재 권한을 검사하며 사용자 GPU 실행 lease는 발급하지 않는다. 사용자 실행의 current/Ready/grant 검사를 설치 성공으로 대체하지 않는다.

## 공식 offline 설치·결과 기록 상실 복구

원래 capsule SHA `429b352c05ed3d67e5d1a3a08b536c202afc60b52ba600091d2b1489a38b629a`와 manifest SHA `d4f708b71d7cb6c029e06b13068614af0f90bfef12f09be84092ec306edd48c6`를 검증했다. 원래 UID의 설치 Pod에 stdin으로 capsule과 봉인된 기존 installer를 전송했다. 임시 TLS/bearer/Secret을 새로 만들거나 v676의 전송 자격을 재사용하지 않았다. 공식 `scripts/install_runtime_pilot_inputs.py` SHA `e5e33a476caaebe0cff7f2b9ab868cda0f94fd7c049a2e4909b4b204d8c182a4`·현재 Python SHA·capsule SHA를 고정해 한 번만 호출했다.

새 경로는 `/var/lib/gpu-platform/runtime-pilot-7e532bf3855d5e0eafe75e3b12da465f`다. 설치 후 바깥 기록기와 내부 exec 기록기가 모두 `install.private.log`를 쓰려 해 로컬 FileExistsError가 발생했다. 원격 호출 후 결과 저장 지점의 충돌이므로 원래 설치 exit를 기록하지 못했다. 이를 설치자 실패/성공으로 추정하거나 설치 명령을 재실행하지 않았다. 원래 의도·실패 기록과 새 경로를 그대로 보존하고 후속 기록 이름 공간만 분리했다.

독립 readback은 새 prefix의 root 소유/mode·manifest/45개 공급 파일·product wheel7/payload745·dependency31·fresh 설치 위치를 대조했다. 설치자 전체 함수를 재호출하지 않고, 봉인된 설치자에 있는 정확한 post-install probe만 추출해 기존 packaged probe/CLI27/원래 pause image를 검증했다. image 검증 scratch는 새 prefix/tmp에 한정하고 빈 상태 복귀를 확인했다. 이 완전 검증이 통과한 뒤에만 다음 layout 준비로 진행했다. partial 디렉터리의 삭제·수정·채택이나 설치 효과 재시도는 없었다.

## 설치된 V3·native·정리 후 독립 검증

공식 prepare-layout으로 pin에 묶인 빈 디렉터리29개를 독점 생성했다. 새 key/source/native 권한 생성0이다. 설치된 핵심 import28개의 실제 fresh 경로·SHA를 같은745-payload와 대조했고, `runtime-original-target-driver-lifecycle/v3` 및 기존 lifecycle/trace-pin 클래스가 패키지 안에 있음을 확인했다. 이는 실제 capture·S1·전체 target 반환 증명이 아니다.

ARM에서 containerd/shim/uv의 version exit0·stdout SHA, private FD 없는 frontend exit2/빈 출력, 고정 runtime config dump exit0을 실제 확인했다. daemon·kubelet·NRI·GPU workload를 시작하지 않았다. CNI는 새 prefix에서도 빈 상태이며 원래 노드 CNI 설정을 복사/실행/변경하지 않았다.

설치 Pod와 deny-all 정책은 현재 권한·원래 알려진 UID 조건으로 정리했다. Pod absence를 먼저 관찰한 뒤 정책을 정리했다. 원래 RO helper에서 같은 새 prefix를 다시 열어 설치/import/native/pin29와 기존 prefix17/source168을 검증했으며 정리 전후 설치 readback이 일치했다. 두 임시 API 객체 부재·stage empty도 확인했다. 원래 이미지·설치 prefix·source·서명 원문은 보존했다. Pod/API 부재를 GPU 물리 반환으로 해석하지 않는다.

같은 issuer의 로컬 사용자 자격을 기존 서명 도구로 발급해 같은 제품 API TLS GET을 수행했다. OIDC 제공자/issuer/key는 회전하지 않았다. 제품4 Ready/restart0·원래 DB/PVC UID/non-release Secret·node/helper를 보존했다. 원래 ExecutionUnknown/rev6·예약 active·Unknown180µC/Credit held180/차단·source0/report 없음/release false다. agent의 수동 SQL·migrate/35DB 접촉0이며 정상 API의 DB 조회와 구분한다.

## 시험 결함 보정·최종 검증 수준

초기 관련285개는 **284 통과/1 실패**였다. 실패한 move-only AST 시험은 v657의 의도된 bounded runtime import·receipt 검사 보강보다 오래된 기준이었다. git 이력과 대조해 MODULES/ENTRY_POINTS/RUNTIME_PROBE는 원래 AST, 보강된 PROBE/validator는 검토된 v657 AST와 각각 동일해야 하도록 보정했다. 새 가산 시험은 runtime-import 추가분만 제거한 AST가 원래 패키지·CLI·dependency 검사 전체와 정확히 같음을 확인한다. 제품 검사를 과거 버전으로 되돌리거나 runtime import 검사를 생략하지 않았다.

최종 관련7파일은 **286 수집/286 실행/286 통과·신규1**·경고2·실패/오류/skip0·collection/JUnit exact다. 기존 설치자/layout의 손상·불일치·32-way 경쟁·응답 유실/부분 보존·새 interpreter 재시작·미검토 inode/권한/host 대상 거절과 V3 import 누락/교체/SHA/wheel 검증을 포함한다. 초기284/집중2 통과는 최종286에 합산하지 않는다. source1676 시험 전후 SHA 일치·변경 시험1/기존1675 불변·전체 프로젝트 수집/실행0이다. SQL001..062/uv.lock/원본11/동결45/역사 서명/native/dump·oldGap/Unknown을 보존했다.

다음 **P1-O3/R2**는 설치된 공식 V3 profile을 fresh node/source binding·원래 실행 권한과 연결하고, 같은 사용자 GPU/S1/current/end/fence/완전 host FD-VMA/raw/archive/headACK를 기존 중앙 비영 정산에 연결하는 것이다. 새 prefix 설치 성공으로 과거 source binding/boot/Gap을 소급 갱신하지 않는다. 완료한 capsule 재설치나 자기 컴포넌트 귀속 실험을 반복하지 않는다. 지원 다중노드 학습·추론/진척·ETA/중지·drain→같은 설치 공식P2 여정/복구→P3 장애·복구/runbook/RC·고정 source 전수는 아직 남아 있다. 첫 팀 배포판은 미완료다.
