# v0.446 — original live allocation의 launch-fence 사실·공유 release 원문 엔진

기준 `eacbd75a436ca857852d91154a57d208b08c2429`/개발446/schema062.
[status](status.md)/[검증](../evidence/runtime-gpu-fence-fact-v0446-2026-10-08.json).
실제 제품435/node436은 보존 이력이다. 이번 증분은 로컬 구현·시험과 actual 읽기 전용 scope/host 점검만 수행했다.
실제 배포/host·resource·credential·DB·Unknown 변경과 native authority/물리 반환/정산 수용은0이다.

## 증명 범위와 가정

P1-O3의 독립 launch-fence 원문 생산자를 원래 Closed allocation과 연결한다.
GPU 반환 생산자·새 root/member program 설치·claim 해제·회계기는 아니다.
대상은 **같은 original allocation ID/generation/target**의 live member 정상 Close 후, 절대 deadline 전이다.
다른 allocation 전체에 대한 영구 GPU 차단이나 악의적 host root 관리자를 제어하는 사실이 아니다.

device BPF는 device-file 접근·mknod를 제어한다. 따라서 이 사실을 이미 제출된 GPU context/DMA의 종료나 물리 반환으로 해석하지 않는다.
[Linux kernel Device controller](https://cdn.kernel.org/doc/html/latest/admin-guide/cgroup-v2.html#device-controller).
이 구현의 fence는 아래 원래 trusted runtime 집행 조건을 함께 사용하는 추론이며, 실제 수용은 pilot 설치/lifetime 검증을 요구한다.

- 원래 root/member deny의 현재 kernel 집행과 같은 live anchor/cgroup/invocation.
- 원래 typed GPU custody의 새 full-host protected-device FD/task census. FD 부재 하나가 아니라, 집행/신원 검사 전후의 새 census다.
- signed Open/Close·원래 retained claim·creator lease. Closed/current allocation false 이후 기존 allocator/control은 같은 allocation의 새 grant/launch를 허용하지 않는다.
- target 밖의 원래 root PID1 timer/kernel. member 수명과 절대 deadline을 기존 OS 설치가 관리한다.

원래 창조자·신원·권한·등록·kernel을 잃으면 새 사실을 만들지 않는다. owner/handle 재발견이나 새 source로 과거 사실을 소급하지 않는다.
실제 배포는 원래 program/anchor 수명, privileged lifecycle/regrant 경계, 원래 root pin/recovery 경로까지 대조해야 한다.
이번 양성 TEST fixture나 지금 시점의 kernel query만으로 그 미래 수명/actual 독립 출처가 수용됐다고 표시하지 않는다.

## 중복 없는 닫힌 생산자/전송 엔진

`agent.runtime_gpu_release_fact._OriginalGPUReleaseFactIssuer`는 기존 v445 transport를 추출한 private 공통 엔진이다.
정확히 기존 deadline class와 새 fence class만 내부 mode registry에 허용한다. caller capability/callback이나 임의 subclass는 거절한다.
source ID/principal/public key는 allocation과 달라야 하고 release key와 native journal key도 달라야 한다.
같은 scope/boot/devices/authority binding·original signed bootstrap/native installation descriptor hash를 고정한다.
descriptor 자체의 hash도 호출 중 재검사한다. source 생성/자동 FIRST/새 session discovery/회계 권위는 없다.

현재 권한/ownership/source 등록·원래 claim·native 상태를 같은 creator metadata/runtime state lease 아래 반복 재검사한다.
native 검사 뒤와 중앙 등록 조회 뒤에도 검사를 수행한다. 새 launch admission window와 owned release 검사는 기존 v445처럼 구분한다.
기존 deadline class/error/profile/원문은 유지한다. 별도 deadline 회계기나 다른 raw 전송 경로를 만들지 않는다.

새 `OriginalGPULaunchFenceFactIssuer`는 원래 armed deadline readback 뒤 exact `OriginalGPUKernelCustody.inspect_end`를 호출한다.
instance callback/다른 custody type/다른 creation lease를 허용하지 않는다. 정상 live Close만 지원하며 retired/실패한 live 읽기의 fallback은 없다.
원래 BPF/root/member/anchor/deny 검사와 protected FD/task census를 다시 수행하고, 원래 issuer의 current allocation false를 확인한다.

여러 검사 사이 census hash/task/FD 수가 모두 같아야 한다는 불필요한 whole-host freeze는 요구하지 않는다.
각 census는 같은 안전 조건을 독립 검증하고, boundary/deny/anchor/kernel/OS readback은 같아야 한다.
remote I/O 이후의 마지막 새 census를 내구 원문에 기록한다. foreign task의 안전한 변동은 허용하되 원래 kernel/등록/권한 drift는 거절한다.

## signed 원문·재전송·중앙 경계

새 closed native record `GPULaunchFenceFact`/profile `runtime-gpu-launch-fence-fact/v1`은 source policy,
기존 release raw, kernel hash/readback, 현재 fence proof를 기록한다. native signed journal commit이 outbox보다 먼저다.
`runtime_dispatch.replay`는 original Open/Close/kernel/deny/invocation·bounded census·sequence/hash·source/target/boot를 검증한다.
native SQLite table/trigger와 schema062/SQL001..062/uv.lock은 바뀌지 않는다. 새 state key는 사실이 있을 때만 추가한다.

`fence_id`는 original allocation/generation·boundary/deny/anchor/kernel의 안정적 digest다.
`fenced_at`은 현재 실제 관측 시각이며 과거 Close 시각으로 소급하지 않는다. `effective_until`은 연장하지 않은 original deadline이다.
safe host churn과 다음 fresh 관측은 같은 fence ID를 유지하고, raw chain의 sequence/observed_at/census는 새 native 검사 뒤 증가한다.

journal/outbox 전후 응답 유실·same-clock retry·same creator source 재열기는 committed raw만 복구한다.
recover는 새로운 census/time/긍정 fact를 만들지 않는다. 원래 source/current 파일·claim·exact session/prefix는 계속 요구한다.
flush는 기존 current 등록/lookup-before-retry/ACK/quarantine이다. 다른 target/session의 이력이 섞인 outbox는 거절한다.
whole-owner recovery/shared outbox 자동 라우팅은 이 증분에서 수용하지 않는다.

내부 기존 mTLS control에 `release-fence`/`release-fence-recover` 두 operation만 추가했다.
request는 operation/target_sha256/custody_sha256 세 필드이며 exact node/issuer·peer auth·같은 lease를 요구한다.
trusted 설치의 기존 source 주입이 필요하다. 새 공개 API/listener/자격·host observer/권한·node 변경은 없다.
status/ACK의 allocation/deadline/release/settlement authority flags는 false다.
중앙 release 심사는 기존 모든 allocation·독립 fence/deadline/physical-return source·freshness를 현재 UoW에서 다시 확인한다.
usage/release·원장/Credit·현재 권한/CAS/멱등/불변 이력/원자 감사·Unknown/예약/hold/quota/slot은 그대로다.

## 검증 수준과 다음 필수 작업

신규36은 실제 local signed journal/outbox·32경쟁/fork·commit 전후 유실·same creator source 재시작,
현재 신원/등록/권한/claim/native callback 거절·closed proof drift·safe census churn·실제 mTLS를 시험한다.
새 /tmp PostgreSQL/기존 실제 API는 fence raw ACK와 source 철회·usage/ledger 증가 없음을 검증한다.
원래 privileged manager/GPU/root/BPF/census 양성은 TEST다. 기존 concrete kernel/census 회귀를 함께 실행한다.
고정1,346·관련23파일 source/새 offline prefix 각각 **1,000 수집/실행/통과**·fail/error/skip0이다.
각4 original Popen terminal·551.208/516.378초·raw ID997/기존 import-time UUID3 정규화 후1,000 동일·원래 차이는 보존한다.
7제품31의존성 offline wheel·제품module385는 새 prefix다. TEST dependency/scripts bridge로 공식 P2 여정은 미수용이다.
Ruff/format1,182/mypy574·전체472파일 **12,462는 수집만**·최종 전체 회귀 실행0이다. 예비 deadline4/fence36은 최종 수에 합산하지 않는다.
SQL/lock63·원본11/동결45/native62/history·v445 private82·actual 원래44/root mount/partial 자료를 보존했다. 보존35DB 접촉0이다.

## 실제 읽기 전용 사전 점검과 다음 gate

현재 original cluster/system namespace/node/boot/helper UID와 기존 pods/exec 권한·두 노드 Ready를 점검했다.
같은 workstation1 toolkit helper·RO host 경로에서 읽기 전용 명령2개만 실행했다. 새로운 observer/RBAC/mount/Pod/source/Secret/DB는 만들거나 바꾸지 않았다.
root PID1 systemd/원래 boot·Python SHA·old root44/원래 mount4635/partial 보존과 runtime custody absent를 다시 확인했다.
GPU device majors195/235/238·task2,308·FD stat50,427을 읽었다. 보호 FD 참조195:286/238:100, 합386은 선언 parent 밖에 있었다.
**스레드별 shared FD 중복을 포함한 참조 수이며 unique FD/process/GPU context/job386개가 아니다.** race1·unreadable0이다.
FD 내용·process args/environ·Secret은 열지 않았고 driver context/VMA·holder provenance/서비스 수명은 분류하지 않았다.
현재 노드/exec 신원은 정상이며, 필요한 것은 권한 재승인이 아니라 이 actual holder의 긍정 출처·소유권과 명시 trusted 서비스 참여/lifetime 대조다.
모든 holder를 monitor라고 가정하거나 root/PID whitelist를 자동 추가하거나 외부 프로세스를 중지하지 않는다. actual aggregate는 fence/반환 권위가 아니다.

다음은 actual 보호 FD holder provenance/명시 trusted 서비스 수명을 먼저 읽기 전용 확인하고 original **GPU physical-release 생산자**를 연결하는 것이다.
driver의 모든 allocation/context/VMA/메모리 경로·부분 반환·현재 권한/철회/경쟁/재시작을 검증하고,
deadline 종료 후 독립 사실과 official trusted 설치 연결/현재 중앙 적격을 완결한다.
이어 공식 최신 제품/node rollout·현재 UID/권한/영향→same 적격 LWS/GPU/전체 반환/기존 비영 정산·멀티노드
→same P2 offline TLS/분리 DB/migrate-owner bootstrap-check/API·CLI·worker→P3 복구/운영/RC·최종 전체 회귀다.
동일 승인 host 범위는 재질문하지 않으며 NET 확대·SQL/timeout·새 tenant/project 우회는 하지 않는다. 첫 배포판 미완료다.
