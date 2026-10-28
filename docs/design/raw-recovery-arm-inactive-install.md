# 복구 보정26f4의 실제 Spark ARM 비활성 설치

기준 `164e5456` / v0.829 후속 / schema064. [실제 검증](../evidence/raw-recovery-arm-inactive-install-2026-10-28.json) · [공식 입력](observation-control-offline-inputs.md). 이미 만든26f4 캡슐을 재빌드하지 않고 실제 Spark에 새로 설치했다. 이전711233/40개 manifest·원문을 보존하며 새 source/키/daemon/hook/GPU 실행·중앙 rollout·회계 변경은 없다.

## 현재 입력과 기존 승인 경계

공개 ARM V6는138639360byte/SHA `f1c4b9624d5a4d35f899b1ebf318c09cd444d7cb9bc22ac3f1fd4c417bb1ecc4`, 공식 installer는56115byte/SHA `e6dfbe7c4e8e521b9959a2a8fed262afdd101a1ba4c33040f8d8440f8f89bc36`다. 마지막 실제711233과 package 모듈9개가 다르다: 서버 관측1·journal1·RM 진단2·GPU driver1·allocation/release source/recovery4다. artifact 변경은 runtime.toml/agent wheel/server wheel3개이며 나머지42개(native3·uv/pause·고정 dependency31 포함)는 같다. 직전 로컬5f35 대비4개 변경이라는 기록과 실제711233 대비9개를 구분한다.

기존 승인된 격리 system namespace·hostPID·AppArmor Unconfined·SYS_CHROOT/SYS_PTRACE/SYS_ADMIN·RO host root/RW exact platform parent를 재사용했다. privileged/권한상승/hostNetwork/hostIPC/SA token/GPU request는 false/없음이며 새 RBAC/PSA·서비스·노드 설정 변경0이다. 새 불변 prefix1개와 자기 emptyDir/임시 deny-all 정책1/Pod1만 만들었다.

현재 완료 부모는 plan26dd5ee0…/head6dfaeae9…다. 옛 fdfa7ba3 부모나 이전 전송/설치 transcript를 재생하지 않았다. 새 kubeconfig의 같은 principal user-25cp2·namespace UID·Spark UID/boot·기존 helper UID/image/container/restart·현재 권한을 전후 검사했다. 기존 reader/shared Secret은 메모리에서 digest 대조만 했고 중앙5 Deployment의 UID/spec/Ready가 전후 같다. DB를 조회하지 않았으므로 DB149 지문·중앙 Unknown/Credit의 새 전수 검증이라고 주장하지 않는다.

## 실제 설치와 독립 재개방

서버 dry-run 뒤 nonce가 있는 자기 정책/Pod만 생성했다. Ready·정확한 이미지/restart0을 확인하고 공개2파일을 O_EXCL0600/SHA/fsync로 전달했다. 새 prefix 부재·현재 host Python hash/driver580.178.04/boot·디스크 여유를 확인한 뒤 공식 installer를 **1회** 실행했다. 실패 재설치나 부분 디렉터리 채택은 없다.

| 수용 항목 | 실제 값 |
| --- | --- |
| 설치 prefix | `/var/lib/gpu-platform/runtime-pilot-26f4c9639c5a518a36d207848ff6977a` |
| prefix pin | device66306 / inode15074305 / root / 040700 |
| manifest SHA | `26ddcd67af8a075ced07cdafb0f03340bb2c18e720961f4608679df2ca1408b0` |
| 전체909 payload SHA | `26f4c9639c5a518a36d207848ff6977a9167052b22c02e53c66a30f1f6322e46` |
| 실제 설치 검사 | CLI27, 전체909 bytes, artifact45+manifest1 |
| 별도 재개방2회 | 각각 import51·합성 계약 거절14·원래 FD집합 복귀 |

설치된 Python의 별도 CPU child에서 보정4모듈 SHA와 source 생성자 AST2를 검사했다. 기존 installed TEST를 그대로 사용하되 payload는 설치 manifest에서 읽고 임시 파일은 자기 emptyDir에만 만들었다. 실제 file flock/FD를 이용한 **중단/정리 실패8경우**가 통과했다. source/키/DB 접근·서명/원래 S1 생성·GPU 호출은 없다. 이 TEST를 실제 raw 복구·allocation/end/fence 권위로 올리지 않는다. child 종료 후 자기 FD/임시 파일이 정리됐다.

자기 Pod UID `f2be1ff1-c17e-43e6-8f1a-527828932be7`만 현재 권한/nonce/UID precondition으로 삭제했고 GET 부재 뒤 정책 UID `0c070b2d-7267-47d0-aeb7-776680576d17`을 같은 방식으로 정리했다. 두 부재를 확인한 후 기존 RO helper의 독립 프로세스로 같은 prefix inode와909/manifest를 다시 검사했다. 전달 emptyDir 사본은 Pod와 함께 제거됐고 빈 host stage·새/옛 prefix·로컬 capsule은 보존한다. Pod 부재는 GPU 반환 증거가 아니다.

## 회귀·미완료·다음 티켓

명시 명령 **333개/exit0 333개**, 운영 driver11개 모두 exit0다. 내부 discovery HTTP 수와 혼동하지 않는다. 입력4397파일 SHA·SQL001..064/uv.lock·원본11/동결45 유지·감사434참조, 이전 실제636/공급203/회귀51참조를 대조했다. 같은 제품/scripts/TEST bytes의 기존331은 **재사용**, 이번 새 pytest 수집/실행/통과0·새PG/보존35DB 접근0·전체 프로젝트 회귀0이다. 실제 ARM CPU/설치 검사와 GPU 수용을 분리한다. 실제 중앙은317ef965를 유지한다.

다음 티켓을 “발행 전 S1 준비 기록 신규 구현”으로 반복하지 않는다. [v620](first-bootstrap-durable-journal-v0620.md)의 exclusive 내구 metadata/checkpoint와 새 admission의 fresh poll은 이미 구현돼 있다. **남은 R2는 발행 후/관측 준비 중 원래 owner 전체 소실의 guardian·내구 복구와 실제 적격 allocation/end/fence 생산 경로**다. metadata checkpoint는 원래 물리 authority가 아니므로 누락 원문·Unknown을 소급 해결하지 않는다.

같은 실행 P1-O2 source/S1/Raw/archive/headACK·유실/재전송/재시작/current·기존 중앙 비영GPU/LWS·지원 다중노드 정산, 동일P2 공식 사용자/복구 여정, P3 배포/장애/복구·고정RC·최종 전수는 남는다. 이번 설치나 이전331을 이 전체 완료로 승격하지 않는다. 같은 공급/설치/자기 진단 반복·Rancher 이동·Unknown 강제 해제 없이 첫 배포판 목표를 유지한다.
