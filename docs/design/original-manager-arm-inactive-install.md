# 수명 감시909/b0b5의 실제 Spark ARM 비활성 설치

기준 `0e2a214d` / v0.829 후속 / schema064. [실제 검증](../evidence/original-manager-arm-inactive-install-2026-10-29.json) · [공식 입력](original-manager-lifetime-offline.md). 이미 공급한 b0b5 ARM V6를 새 불변 prefix에 단회 설치하고 설치된 감시자의 CPU/pidfd 수명을 검증했다. 실제 GPU/source/S1·물리 반환/fence·중앙 정산 수용은 아니다.

## 현재 환경·승인·영향 범위

새 kubeconfig의 principal user-25cp2·system/product namespace UID·Spark UID/boot·기존 helper UID/image/container/restart·현재 권한을 전후 확인했다. 현재 완료 부모 plan26dd5ee0…/head6dfaeae9…와 기존 Secret 지문·중앙5 Deployment UID/spec/Ready가 일치했다. Secret은 메모리에서 검증하고 내용은 출력/전달/커밋하지 않았다. 중앙 DB fingerprint나 잔액/Unknown 전수 조회를 새로 수행한 것은 아니다.

기존 승인과 같은 격리 system namespace·Spark hostPID·AppArmor Unconfined·SYS_CHROOT/SYS_PTRACE/SYS_ADMIN·RO host root/RW exact platform parent를 사용했다. privileged/권한상승/hostNetwork/hostIPC/SA token/GPU request는 false/없음이다. 새 RBAC/PSA·서비스·노드 설정·hook 변경 없이 자기 deny-all 정책1/Pod1·emptyDir와 새 prefix만 만들었다. 기존 Cluster guard 파일은 직전 실제 설치와 SHA가 동일하고 새 신원/현재성 gate를 완화하지 않았다.

서버 dry-run·nonce/현재 권한 확인 후 자기 정책/Pod를 생성했다. Ready·정확한 이미지/restart0을 확인해 공개 capsule138639360byte/SHA `d36b273f0cf8045387661bb1d9bfaf5fd689a10b707b5ce8ff8920e7013bc5bc`와 installer56115byte/SHA `e6dfbe7c4e8e521b9959a2a8fed262afdd101a1ba4c33040f8d8440f8f89bc36`만 O_EXCL0600·SHA/fsync로 전달했다. 새 경로 부재·boot/driver580.178.04·host Python SHA·디스크 여유를 재검사하고 공식 installer를1회 실행했다. 부분 채택·재설치는 없다.

## 설치 결과와 수명 검증

| 수용 항목 | 실제 값 |
| --- | --- |
| prefix | `/var/lib/gpu-platform/runtime-pilot-b0b5caecaa752ec92ae9923dfdc2b2f9` |
| prefix pin | device66306 / inode15080971 / root / 040700 |
| manifest SHA | `9d33f71ff2f72b2c82d141a4d0e0b7b6a21b3abc981d90bb473a162f45752fce` |
| 전체909 payload SHA | `b0b5caecaa752ec92ae9923dfdc2b2f9366dee06f91e3b8a119d1e81a1f330e2` |
| 공식 설치 검사 | CLI27 / 전체909 bytes / artifact45+manifest |
| 독립 재개방2회 | 각각 import51 / 합성 계약 거절14 / 원래 FD집합 복귀 |

직전 실제26f4 대비 agent의 command/manager **2모듈**, runtime.toml/agent wheel **2artifact**만 다르고 나머지43artifact는 같다. 기존41 manifest SHA와 parent 자식 metadata를 보존했다. 과거 모든 prefix의 전체 파일/원문을 재해시한 것은 아니다.

설치된 Python의 별도 isolated CPU child에서 **수명17경우**가 통과했다. 실제 자기 프로세스 종료(좀비/회수 후), worker/생성 스레드만 종료, 빈 poll, 시작 오류/중단3종, 동시 close32회, 감시 오류, FD 교체, PID 재개방/신호 부재, 죽은 owner 재감시·자기 owner·메타데이터 거절을 확인했다. TEST 종료는 자기 disposable CPU pidfd에만 SIGKILL을 쓰며 GPU/외부 프로세스에 신호를 보내지 않는다. payload는 설치 manifest에서 읽고 TEST 파일은 자기 emptyDir에만 만들었다. 제품 감시자는 기존 stop Event만 사용한다.

기존 설치 TEST 복구 정리8경우·생성자 AST2·실제 자기 file flock/FD 해제도 통과했다. 설치된 전체909 SHA를 먼저 확인하며 개발 source import bridge는 없다. poll/Thread.start/복구 source 오류 주입과14개 합성 선언 거절은 TEST이며, 실제 native 권위나 signed S1/Raw 수용으로 올리지 않는다. daemon/state/keys/native custody/CNI를 시작하지 않았다.

## 정리·보존·증거 수준

자기 Pod UID `0d0ba6b3-3ec0-42df-a62a-7f5cab4f3b9e`를 현재 권한/nonce/UID precondition으로 정리하고 GET 부재 후 정책 UID `c5f1b1e2-e721-4242-8a9e-9af41b97d0e1`도 같은 방식으로 정리했다. 두 부재를 확인한 뒤 기존 RO helper의 별도 프로세스에서 같은 prefix inode/manifest/전체909를 다시 검증했다. 전달 emptyDir 사본은 Pod와 함께 제거됐으며 공개 원본으로 재생성 가능하다. 빈 host stage·새/옛 prefix·로컬 capsule은 보존했다. Pod 부재나 CPU 종료는 GPU 반환 증거가 아니다.

명시 명령 **333개/exit0 333개**·운영 driver11개 모두 exit0·4407파일 SHA 전후 일치·감사433참조다. 내부 discovery HTTP 수와 혼동하지 않는다. 이전 실제434/공급319/관련67참조·SQL001..064/uv.lock·원본11/동결45를 확인했다. 동일 제품/scripts/TEST bytes의 직전254수집/실행/통과는 **재사용**이며 이번 새 pytest 수집/실행/통과·새PG/전체 회귀·보존35DB 접근0이다.

실제 중앙 spec/image317ef965와 Ready·기존 Secret metadata는 유지됐다. 이번에 중앙의 설치 bytes/import 전체나 DB149 fingerprint·잔액을 다시 검증한 것은 아니다. source/키·GPU/hook·서비스·DB/Unknown/Credit/slot 변경0이며 과거 health 예외 원인이나 전체 물리 반환을 새로 증명하지 않는다. 감시 스레드가 있는 frontend 자식 자체/host 소실·이미 진행 중 native IO의 복구는 이 CPU 수용만으로 해결되지 않는다.

## 다음 티켓

완료 공급/같은 비활성 설치·진단·v620 준비를 반복하지 않는다. 다음 P1-O3/R2는 **원래 frontend 자식 자체 소실·막힌 in-flight에서 원래 S1/FD/Raw의 내구 보존과 복구 경로**, 실패/경쟁/재시작 시험 및 적격 실제 allocation/end/fence 생산 경로다. 같은 실행 P1-O2 source 신원/S1/Raw/archive/headACK 유실·재전송/재시작/current·기존 중앙 비영GPU/LWS/지원 다중노드 정산→동일 설치 P2 공식 사용자/복구→P3 운영·배포·고정RC·최종 전수는 남는다. Rancher 이동/선택 기능·Unknown 강제 해제 없이 첫 배포판 목표를 유지하며 아직 미완료다.
