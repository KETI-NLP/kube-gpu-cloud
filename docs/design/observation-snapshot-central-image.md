# 관측 조회 보정 이미지 — 실제 노드 공급 완료 / 중앙 전환 전

2026-10-28 · 기준 `a5bde948` · 개발 v0.829 후속 · DB schema064.
[검증](../evidence/observation-snapshot-central-image-2026-10-28.json) ·
[보정 구현](user-serving-observation-links.md) · [공식 입력](observation-control-offline-inputs.md).

## 범위와 배포 계약

Rancher는 이동하지 않는다. 특정 관리 배치·GPU 모델을 플랫폼 전체의 설치 전제로 추가하지 않는다.
이번 대상 node/UID/boot 고정은 이미 승인된 개발 클러스터의 한 번의 공급에 대한 변경 보호다.
새 관측 조회 스냅샷 보정을 실제 중앙에 반영하기 위해 현재909/317ef965 wheel7을 이미지로 공급했다.
센서/hook·권위·새 회계기를 추가하지 않았다.

중앙 API와 worker3개는 같은 Secret의 `release.json`/`config.release`를 공유한다.
따라서 API 하나와 공유 manifest만 임의로 바꾸지 않는다. 기존 완료 부모와
`pilot_access_runtime_transition`의 공식 공동 전환을 사용한다. **이번에는 노드 공급까지만 완료했으며
공유 Secret/Deployment CAS는0이다.** 다음 전환은 기존 [배포 계약](storage41-central-runtime-rollout.md)을
재사용하되 옛 완료 계획을 다시 실행하지 않는다.

## 로컬 이미지와 전달본

이미지 참조는 `gpu-platform-pilot-runtime:local-v0829-snapshot-317ef96563dd`다.
Docker config ID는 registry digest가 아니며 node import가 검증한 manifest digest와 구분한다.

| 항목 | SHA256 또는 값 |
| --- | --- |
| package payload909 | `317ef96563ddf67eba8c4fdd3b9ab34905577667c1bb2b9fef423d75a3fdd155` |
| image config ID | `sha256:b63bcf7244dc02fc92e258f935a3dcf745c80ee159acec0f77bc66175a56d3da` |
| release.json | `d1d865b330b3898c8ac48c78fa7e229046538752b0f8d677da2814d61486ee4a` |
| gzip132421906 byte | `7bf49eef7acd0adc1236c6eb38002597b3da855c197580aaa14a030d8e264722` |
| tar315626496 byte | `215ad83dacb7c92e1b9b4a8b98373d0a00ed804476eac8b67b1922132cfaacf4` |

기존 고정 base와 같은 dependency31/pip25.0.1을 사용했다. pull=false/network=none 빌드와
공식 image verifier의 network-none·read-only·UID/GID10001·capdrop/no-new-privileges·host mount0
조건에서 Python3.12.14·전체909 bytes·CLI27/import51/복구help3·pip check를 확인했다.
기존 tagged image122개와 base ID/layer prefix를 보존했다. 고정 wheel을 재빌드하지 않았다.
tar config ID와 gzip 해제 전체 SHA 왕복이 일치한다.

[별도 전달본](../../.local/release-observation-snapshot-image-317ef96563dd/delivery.json)은 gzip·release.json·
metadata3개를 새0700/0600 경로에 O_EXCL/SHA/fsync로 보존한다. 키/자격/DB/관측 Raw는 포함하지 않는다.
delivery metadata의 node_imported=false는 내보내기 당시의 범위이며, 아래 실제 import 증거와 별개다.
기존 image·캡슐·native6·공식 ARM prefix·원래 Raw를 덮어쓰지 않았다.

## 실제 동일 클러스터 공급

현재 사용자 `user-25cp2`, namespace/Node UID·workstation1 boot·완료 부모 head를 재검사했다.
현재 제품4 Ready·분리된 자기 DSN4개의 기존 설치 verifier로 schema064/예상5역할·owner/ACL을
읽기 전용 확인했다. migration 자격 재인증·DDL/DML·잔액/원장 조회는 하지 않았다.
원래 중앙 이미지907과 설치된 DB verifier bytes는 그 자체의 고정 payload와 대조했다.
아직 설치되지 않은909 코드의 해시를 기존 Pod에 요구하지 않았다.

기존 승인 endpoint `10.1.92.1:18766`→수신자 `10.1.92.11/32`, 같은 workstation1 UID/boot에서
공식 secure-import dry-run4→원래 journal CREATE4→단일 다운로드/내구 ACK→ref/content 검증을 수행했다.
ConfigMap·전송 Secret·NetworkPolicy·import Pod는 `gpu-platform-pilot-system-v0201`에 생성했다.
import Pod UID `f05dbb1c-1d5f-4619-98e2-d94931ce11af`는 같은 시도에서 Running→Succeeded/exit0였다.
서버 PID/birth/자기 LISTEN·원래 exit0를 확인했고 재시작/재생성하지 않았다.
ACK 내구성은 검증했지만 수신자가 ACK HTTP 응답까지 받았다는 별도 증명은 아니다.
노드의 새 manifest digest는 `sha256:d02dd67ae078f32ea83e051258812d43ae5283ed7b7c70a8f56ee4193fb5699a`다.

기존 승인 CPU smoke는 **trial namespace `gpu-platform-pilot-trial-v0201`**에서 실행했다.
UID `f04e2dd1-e70c-491e-89d3-e35a5e27c24b`의 exact config ID·단일 marker·Succeeded/exit0/restart0를
수용했다. 비루트/read-only/capdrop·hostPath/GPU 요청/SA token0이며, canary 자체의 네트워크 격리를
추가 증명한 것은 아니다. network=none 증거는 위 로컬 Docker 검증에 적용한다.

임시5개는 원래 UID와 내구 DELETE intent로 정리해 API 부재를 확인했다. 다른 UID 강제 삭제·
재생성·image prune0이며 원래 journal/원문은 보존했다. 정리의 API404는 GPU 반환 증거가 아니다.
전후 두 번의 현재 비교에서 제품4·공유 Secret·OIDC·DB Pod metadata·부모 이력이 같았다.
이 비교는 전체 DB 데이터/원장 불변의 증명이 아니다. 기록한 metadata/역할 명령289개는 전부 exit0지만
공식 HTTP transport의 전체 요청 수를 뜻하지 않는다. Rancher·node 설정·GPU/BPF/source·Unknown 해제0이다.

## 시험과 실패 이력

관련12전체파일 **459수집/459실행/459통과**·1377phase·pytest exit0·115.24초·경고2다.
실패/경쟁·응답 유실·동일 intent 재시작/철회와 실제 새/tmp PG의 worker-child 복구를 포함한다.
전체 프로젝트 수집/전수 실행·신규 시험은0이다. 옛 소스의 전수31,468이나 이전66/316은 가산하지 않는다.

초기 같은459 수집에서는 call447통과/11실패와 PG setup 오류1이었다. TLS11개는 socket 생성의
EPERM이고 초기 PG 시작/정리 오류도 보존했다. 원래 프로세스 종료 후 허용된 loopback/Unix socket의
새/tmp에서 같은12파일을 실행했으며 제품/시험/격리 계약을 바꾸거나 실패를 제외하지 않았다.
최종 새/tmp PG pidfile/정확한 프로세스 잔여0이다. 보조 image 감사기의 잘못된 예상 명령 수41은
실제40개의 정확한 명령 이름으로 보정했고 성공한 build/smoke/import를 다시 실행하지 않았다.

원래 소스4381개 전후 SHA·SQL64/uv.lock·원본11/동결45를 보존했다.
로컬 이미지 감사228참조와 실제 공급 감사447참조를 각각 고정했다. 보존35DB는 접근하지 않았다.

## 다음 필수 개발·시험

현재 완료 부모는 `/tmp/gp-storage-rollout.2UZi4Sng/live-plan/plan.private.json`, SHA
`fdfa7ba3a961cd563bda067b3c9558892a2830fb0011a4cc36ee7bacc681ed44`, 완료 head
`810f4fa852731273f78191b620a4bce314f25885fd04309e73aa8e73f5c8ddb4`다.
같은 공급을 반복하지 않고 fresh 권한/UID/boot/spec·실행 command queue와 기존 pilot DB149의
읽기 전용 fingerprint를 확인한 뒤 새 공동 릴리스 계획→서버 dry-run→공유 Secret1/Deployment4 CAS→
설치된909 전체 bytes·TLS/역할/Ready·원래 intent replay를 검증한다. schema064 migration/bootstrap은 불필요하다.

이후 실제 P1의 적격 source/S1/Raw/headACK·유실/재전송/재시작/current와 독립 allocation/end/fence·
기존 중앙 비영GPU/LWS/지원 다중노드 정산, 동일P2 공식 사용자/복구, P3 고정 지원 범위/후보 최종 회귀/RC가
남는다. 현재 Unknown/tenant Credit/quota·Gap을 임의 해제하거나 CPU smoke를 GPU 수용으로 올리지 않는다.
**첫 배포판 미완료**다.
