# Runtime 신규 실행과 원래 OS 기한 연결

2026-10-04 KST, 기준 `64fa764`, 개발 이력 v0.287이다. 기존 SystemdDeadlineReader를 실제 실행 custody의
새 Create/Start 검사에 연결했다. [최신 상태](status.md)와 [검증 기록](../evidence/runtime-native-deadline-v0287-2026-10-04.json)을
함께 읽는다. 실제 두 pilot 노드의 도구와 system manager 읽기는 성공했지만 unit 설치·독립 집행·GPU 반환은 아직 미수용이다.

## 같은 원래 기한과 unit 신원

RuntimeDeadlineGate는 명시적으로 주어진 production SystemdDeadlineReader와 보존된 service/timer InvocationID를
고정한다. target SHA·plan SHA·node boot·원래 절대 deadline과 두 nonzero32hex invocation이 같아야 한다.
새 이름으로 같은 target을 재기준화하거나 현재 GetUnit 결과로 원래 invocation pin을 바꾸지 않는다.
user-manager diagnostic plan은 이 production gate에 들어갈 수 없다. 같은 입력으로 재시작하여 현재 unit이 바뀌면 거절한다.

기존 typed D-Bus readback은 service의 exact command·control-group SIGKILL·Restart=no·Delegate와 RuntimeMax,
timer의 원래 OnCalendar·WakeSystem·Persistent·정확한 stop service command·두 invocation을 대조한다.
gate는 readback 후 원래 start_before/expiry/deadline과 clock regression을 다시 검사하고 닫힌 projection을 요구한다.
Production metadata current도 allocation·fence·독립 집행·물리 반환·정산 권한이 아니며 네 authority flag는 false여야 한다.
아무 unit도 생성·재시작·정리하지 않고 journal/원문/source/회계도 쓰지 않는다. 실패는 고정 RuntimeNativeDeadlineRejected다.

## 기존 실행 custody 조립

RuntimeDispatchAuthority의 optional native_deadline_gate는 정확한 target과 같은 RLock/owner-process/flock 안에서
동작한다. 신규 Create/Start의 intent 전·후·native 준비 후 직전·효과 뒤 네 단계에 기존 guard를 그대로 사용한다.
읽기 순서는 OS readback→source/head/ACK→provider 현재 permission/ownership/allocation/deadline/fence다.
OS I/O가 느려도 source age를 검사하기 전 시간으로 남기지 않는다. 이어 guard clock을 읽어 원래 실행 기한을 검사한다.

native gate는 provider의 independent_deadline_current=False를 True로 만들지 않는다. head reader가 없으면
source_current도 그대로 둔다. production 실제 독립 producer는 별도로 필요하며 기본 live authority/installer는 없다.
OS/HTTP 조회를 manager 철회·중앙 철회·native 효과 사이의 분산 원자 lease로 주장하지 않는다. 실제 집행 writer가
같은 custody와 보존된 원래 신원을 공유하고, 직접 우회와 manager 장애를 막는 설치·복구 검증이 남아 있다.

효과 뒤 timer 손실은 성공 Receipt를 쓰지 않고 Dispatch-only Unresolved를 보존한다. Known/Unresolved 재조회·
owned Kill/Delete·State에는 신규 launch timer/source 조회를 요구하지 않는다. 현재 permission/ownership·같은 이력은
계속 검사한다. unit404·timer 손실·Pod 종료·clock 만료를 GPU 반환이나 Unknown/Credit/slot 해제로 바꾸지 않는다.
기존 journal engine/schema/profile과 중앙 usage/release·원장·Credit 경로를 변경하지 않았다.

## 실제 노드 읽기

기존 두 toolkit helper에서 exact cluster/node/helper/controller UID·boot/Ready·image/container/restart와 readOnly
host-root mount, 현재 subject와 exec 권한을 읽기 전후 및 각 native exec 직전에 확인했다. kubeconfig는 private FD로
읽으며 original signing key/capture Secret은 읽지 않았다. 두 노드의 정해진 다섯 도구 파일은 bounded memory hash·
전후 inode/size/time 검사를 수행했다. manager Version/SystemState와 cgroup controllers만 추가로 읽었다.
설정 원문·임의 환경/프로세스 argv·비밀을 출력하지 않았고 새로운 helper·권한·mount·unit·GPU·DB 변경은 없다.

workstation1의 systemd는255.4-1ubuntu8.17/SystemState running, spark-6bd6은255.4-1ubuntu8.11/starting이다.
두 번의 읽기에서 같은 도구 hash와 상태를 확인했다. starting은 Node NotReady·꺼짐·runtime 부재라는 뜻으로 해석하지
않고 이번 gate의 새로운 전역 실행 제한으로도 만들지 않는다. 두 노드의 현재 Node Ready와 원래 boot는 같았다.
systemd-run/systemctl/busctl/sleep과 RKE2 runc가 모두 있으며 root-owned0755이고 cgroup v2 controllers를 읽었다.
도구/DBus 가용성은 WakeSystem 실제 동작·컨트롤러 단절 집행·manager 재시작 복구나 GPU authority 증거가 아니다.

## 로컬 시험과 보존

신규39개는 typed OS readback·원래 unit 신원/boot/anchor 변경·diagnostic 거절·closed flag/type·지연/clock·재시작,
같은 native ELF의 네 단계 timer 손실·효과 뒤 Dispatch 보존·owned 복구·provider 철회·OS 지연 후 source stale 거절을 검증했다.
fixture OS 응답과 native allocation/deadline/fence 긍정 조건은 시험 전용이다. 실제 노드에서 새 unit/CPU/GPU 실행을
수행한 결과로 표시하지 않는다. 최종 관련25파일 수집/실행/통과1,024/1,024/1,024·286.88초·실패/오류/건너뜀0·
경고2다. 전체6,804는1.66초 수집만이며 실행/통과0이다. Ruff/format3·mypy2를 통과했다. 중간37/39 시험은 합산하지 않는다.
로컬 DB 회귀는 새 /tmp PostgreSQL만 쓰며 보존35DB를 기동/migrate하지 않는다. SQL/lock63·원본11·동결45와
원래 capture/raw/key/outbox/Gap·Unknown을 보존한다. package v0.263·actual image v0.259·schema062는 그대로다.

## 다음 필수 개발과 실제 시험

다음 P1-O3는 관측·OS 현재성 reader 추가가 아니라 전용 사용자 실행의 실제 allocation custody producer와
node handler 설치·복구 경로다. 이번 actual 조회로 도구 부재를 설치 대기 이유로 삼지 않는다. 우선 workstation1의
고유 target에 한정한 system-manager anchor/stop/timer3개와 native CPU 실행으로 원래 기한·controller 단절·
Receipt 유실·manager 복구·known identity 정리를 검증할 설치 transaction을 기존 journal/신원 custody에 연결한다.
그 unit/readback만으로 independent allocation/fence를 등록하지 않는다. 실제 GPU source/custody와 같은 경로를 완성한다.

새 host journal/root/bundle의 정확한 경로·owner·mode·비밀 목적지·지속성·동작/rollback·다른 workload 영향과 필요한
mount/권한만 기존 격리 pilot 승인에 대조한다. 기존 readOnly helper를 몰래 writable로 바꾸거나 전역 RKE2/containerd
required-plugin·GPU advertiser·권한 정책을 자동 변경하지 않는다. 같은 기존 읽기 승인은 반복하지 않는다.
이어 우회/단절/restart/manager/clock·전체 generation/thread GPU 반환·같은 LWS의 기존 중앙 비영 정산·지원 GPU 다중
노드·동일 설치 P2/P3·고정 전체 RC를 수용한다. 첫 팀 사용 배포판과 전체 목표는 아직 미완료다.
