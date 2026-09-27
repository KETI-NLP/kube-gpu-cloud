# v0.203 H200 비의존 실제 사용자 LWS CPU 수용

2026-09-27 KST. [현재 상태](status.md),
[검증 기록](../evidence/h200-independent-user-lws-v0203-2026-09-27.json),
[남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.

## 결론

P1의 source 신원, LWS/Volcano 수명주기, raw/head/ACK/replay와 중앙 정산 연결을 검증하는 데 H200은
필수 조건이 아니다. 현재 Rancher local 클러스터에는 H200이 없지만 `workstation1`의
NVIDIA TITAN RTX와 `spark-6bd6`의 NVIDIA GB10이 Ready이고, 이번 CPU 수용은 GPU를 전혀 요청하지 않았다.
H200은 마지막 배포판의 H200 driver/CUDA/NCCL, 대용량 메모리와 실제 성능 수용에만 별도 필요하다.

## 실제 실행

기존 `validate_user_lws_runtime_live.py`를 현재 Cluster Owner kubeconfig와 고정된 LWS/Volcano 설치 receipt로
실행했다. 실행기는 새 전용 namespace와 Queue, engine/executor ServiceAccount, quota, 격리 NetworkPolicy,
최소 RBAC를 만들고, product `compile_user_group`과 `UserLwsRuntime`을 통해 다음 두 rank를 실제 생성했다.

- rank0: `workstation1`, amd64, Pod UID `a86573e6-d01a-4ba7-b499-c127b7c2d4cd`
- rank1: `spark-6bd6`, arm64, Pod UID `9115b7d5-ffa5-45fc-b925-5dfd9212f0fe`
- LWS UID: `e651f3d6-7d88-40ac-93ec-98ae22efe89f`
- 사용자 프로그램: 두 rank가 네트워크로 값을 합산해 각각 `20`을 기록
- GPU request: 0

controller/webhook와 node UID·architecture·Ready·cached digest image를 시작 전에 다시 확인했다. LWS는
`GroupReady`가 되었고 실제 두 Pod가 서로 다른 고정 node에서 실행됐다. 이는 합성 fixture나 dry-run이 아니라
현재 클러스터의 실제 CPU 사용자 프로그램 실행이다.

## 정리와 권한 경계

실행기가 만든 객체10개는 기록한 UID 조건과 foreground 삭제로 모두 정리했다. 전용 namespace와 Queue,
LWS/Pod 잔존은0이고 executor의 짧은 token은 namespace 삭제 뒤 401이었다. 기존 pilot 두 namespace와 bootstrap,
node image cache, host NRI socket/journal은 변경하지 않았다.

이번 결과는 다음을 뜻하지 않는다.

- H200·TITAN RTX·GB10 GPU kernel 실행 또는 GPU 성능 수용
- 현재 allocation authority, 독립 launch fence/deadline/physical release
- NRI raw/head/ACK/replay 또는 중앙 usage/release·원장·Credit 정산
- public admission이나 운영 배포 수용

API404, Pod/LWS 삭제와 관측 누락은 물리 GPU 반환 근거로 사용하지 않았다. 따라서 P1-V1의 실제 CPU LWS
기능 경로는 현재 클러스터에서 다시 통과했지만 P1-O3와 P1-V1의 authority/정산 gate는 계속 열려 있다.

관련 compiler/runtime/user-serving 3파일은 첫 sandbox 실행에서 82통과 뒤 `/tmp` PostgreSQL Unix socket
제한으로 setup error22가 발생해 제품 판정에서 제외했다. 같은104건을 새 `/tmp` PostgreSQL만 허용한 환경에서
재실행해 **104/104 통과**(경고2)했다. 제품 코드와 schema061은 변경하지 않았다.

## 다음 티켓

같은 H200 비의존 경로에서 실제 user LWS Pod UID가 살아 있는 동안 workstation1의 fresh NRI registration과
owner-private journal을 준비하고, node-local observer의 한 번짜리 Sync/StateChange 원문을 기존 outbox에
보존한다. 그 뒤 중앙 receipt lookup-before-retry, head/ACK/restart를 검증하고 기존 settlement bridge에만
연결한다. 이 CPU authority/정산 수용 뒤 현재 TITAN RTX/GB10으로 P1-V2 기능 GPU 수용을 진행하고, H200
특화 driver/NCCL·메모리·성능은 별도 target이 생길 때 마지막 호환성 gate로 실행한다.
