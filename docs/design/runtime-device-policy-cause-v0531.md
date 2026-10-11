# 실제 operator leaf의 GPU device 거절 원인과 정식 SELF 기동 순서

## 범위와 실제 원문

기준 `b0c397e` / schema062다. 추가7을 포함한 기존 승인13을 workstation1 전용 system Pod에 그대로 적용했다. 동일 범위의 재승인은 요구하지 않는다.
privileged=false·hostPID=true·hostNetwork=false·automount=false·AppArmor Unconfined·RuntimeDefault seccomp·allowPrivilegeEscalation=false다.
host root는 RO·정확한 `/var/lib/gpu-platform`만 RW이며 이번 host 파일 쓰기0이다. 다른 node·DB·RBAC·GPU resource·device filter는 변경하지 않았다.

기존 installed host527 Python과 원래 manifest SHA를 확인한 뒤, invoking thread의 기존 capability13 mask와 OriginalCgroupView를 검증했다.
같은 실제 SELF의 root부터 container leaf까지 cgroup5를 원래 directory FD로 열고, identity와 직접/effective program ID를 전후 대조했다.
기존 BpfDeviceKernel의 GET_FD_BY_ID13 / GET_INFO15 / QUERY16만 호출했다. load5/attach8/detach/test-run·process cgroup 이동·S1·kubelet 신호0이다.
program info pin과 번역 instruction 원문을 보존하고 각 FD를 닫았다. invoking cgroup namespace는 원래 view로 복원·capability mask 보존이다.

실제 root와 kubepods/slice/Pod의 상위4 cgroup에는 직접/effective device program이 없었다. container leaf에는 program9581/9585 두 개가 직접/effective 모두 부착돼 있었다.
원문은 각각55/64 instructions다. 이 root/ancestor 부재는 그 시점 읽기 결과이며 미래의 허가·allocation/fence 권위가 아니다.
같은 thread의 O_RDONLY open은 `/dev/null`1:3 성공, `/dev/nvidiactl`195:255·`/dev/nvidia0`195:0·`/dev/nvidia-uvm`235:0 모두 EPERM이다.

## 해석과 경계

비공개 offline interpreter는 캡처된 opcode만 닫힌 분기로 해석·모르는 opcode는 거부했다. device4 × read/write/mknod3 = **12 contexts**, program2 = **24 evaluations**다.
read 해석은 실제 open4 결과와 일치한다. 두 프로그램 모두 NVIDIA read/write를 거부한다. write/mknod는 **합성 해석만** 했으며 해당 syscall을 실행하지 않았다.
따라서 이 leaf device policy는 GPU open 거절의 충분한 원인이다. 다른 LSM/driver 원인이 전혀 없다는 증명은 아니다.
첫 offline audit는 context12와 evaluation24를 혼동해 AssertionError였다. 실제 원문·실패 기록을 보존하고 집계만 보정·제품 변경/host 효과0이다.

추가 capability는 device 정책을 우회하지 않는다. 임의 device BPF 수정/분리·privileged 전환·GPU resource 추가로 이 실패를 덮지 않았다.
기존 제품의 정식 순서는 `parent Known → creator Known → 원래 SELF custody → 원래 creator handle → daemon/owner → execution 준비의 GPU driver`다.
unplaced operator Pod에서 GPUMap을 먼저 읽은 진단 실패를 이 정식 경로의 실행 실패와 동일시하지 않는다. 반대로 creator 배치 뒤 GPU 접근이 성공한다고 아직 주장하지 않는다.
기존 원문 대신 새 fixture/helper/self-declaration을 allocation/fence/current 권위로 채택하지 않는다. API404/Pod 종료/ACK·root filter 부재로 물리 반환을 추정하지 않는다.

## 회귀와 정리

기존 runtime 시험 파일에 원래 SELF custody 순서5를 추가했다. 정상·parent 응답 유실·creator 응답 유실·SELF custody 실패·creator handle 실패를 다룬다.
실제 local pidfd/S1/원래 child를 사용하지만 PID1/cgroup 이동은 TEST projection이다. 실제 node native 기동이나 장치 접근 수용으로 세지 않는다.
parent/creator/SELF/handle 실패는 daemon intent/spawn 전 정지·같은 session 재시도와 새 child를 거부·원래 S1 pending/이력을 보존한다.
정상은 원래 actor pidfd와 배치 뒤 handle을 유지한 뒤 daemon을 기동하며, metadata 종료를 GPU release/정산으로 해석하지 않는다.
관련5파일 **349 수집/실행/통과**·신규5·fail/error/skip0·경고2·64.88초·동일 source/고유 case/collection-JUnit exact다.
집중5 통과는 중복 합산하지 않는다. 잘못된 시험 경로의 exit4/실행0을 보존했다. 전체551파일 **15,238 수집만/전수 실행0**이다.

실제 Pod UID `0774dbd5-0e1d-4ea5-a1e9-0158c72c2f70`와 정책은 원래 UID 조건으로 정리했다. 부재는 반환/emptyDir 소거 증거가 아니다.
제품4 UID/spec/Ready1·API/DB Pod UID·Secret hash·양 node UID/boot·원래 helper를 전후 대조했다.
공식 TLS CLI의 현재 Draft1/placement1/Ready scope5/policy2/Credit 금액은 직전 v530 종료 snapshot과 같다. 이번 시험 전 사용자 snapshot이라고 잘못 표시하지 않는다.
scope 만료 `2026-10-11T15:08:20.940314Z` 연장0·같은 읽기 token 재사용·새 예약/GPU 작업/source CAS/수동 DB/보존35DB/old pilot DB 접촉0이다.
source1480 중 시험1만 변경·제품/native70·SQL001..062/uv.lock63·원본11·frozen45·signed history·직전 private71+77+94 보존이다.
installed image523/host527/source6 유지·개발529 미설치·이번 DB fixture 기동0/잔존0이다.

## 다음 필수 개발·시험

P1-O3의 다음 대상은 capability 추가가 아니라 완전한 original owner의 첫 기동이다.
이미 확인한 leaf 원인 진단이나 완료 image rollout을 반복하지 않는다. 개발529의 기동 사전 검사와 coherent installed 조합을 맞추고, 독립 opaque/native/source·실제 group/Pod selector·원래 manager FD를 연결한다.
일회성 SELF probe로 원래 parent/S1을 소비하지 않는다. 완전 입력과 조건부 복구를 준비한 retained owner에서 효과 직전 scope/권한/UID/boot/primary feature/공유 Pod 영향을 확인한다.
그 뒤 checked first whole·원래 조건부 원복·Owned 복구·실제 GPU 접근/실행을 검증한다. 이는 아직 수행되지 않았으며 첫 배포판은 미완료다.
이어 독립 allocation/fence/raw/headACK/current/물리 반환·기존 usage/release·원장·Credit의 비영 중앙 정산/멀티노드→같은 P2 공식 사용자/복구→P3 운영/RC/최종 전수 실행이다.
