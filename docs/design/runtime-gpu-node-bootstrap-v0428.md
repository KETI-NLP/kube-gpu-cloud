# v0.428 원래 node 초기 기동과 observer/user 실행 조건 분리

기준 `85ec03c342ef8329249bcdedfeb05cfe064d22fe`/schema062.
검증 원문은 [증거](../evidence/runtime-gpu-node-bootstrap-v0428-2026-10-08.json)를 따른다.

## 확인한 실제 연결 문제와 수정 범위

기존 host 기동은 legacy S1 후보 10개 또는 pilot 8개의 실제 CREATE 응답 완료를 요구했다.
실제 역사적 사용자 LWS 관측 설치는 별도 live7/staging/session 경로이며 이미 종료된 이력이다.
그 이력을 legacy8 Known으로 채우거나, 현재 LWS를 만들기 위해 기존 Unknown/Credit을 우회하지 않는다.
현재 node 초기 설치와 현재 적격 user LWS 실행은 서로 다른 조건이다.

명시 `gpu-platform-original-gpu-node-bootstrap/v1`을 기존 `S1InstallJournal`에 추가한다.
동일 SQLite 스키마·불변 scope/events·hash chain·BEGIN IMMEDIATE·원래 HostIntent/Known/daemon/
stop/root/reference 이력을 재사용한다. DB migration·새 상태 권위·회계기는 없다.
이 프로파일의 scope는 실제 cluster/node UID·boot와 두 격리 namespace UID, 현재 운영자 신원,
정확한 PID1/libsystemd·daemon/config hash·prefix pin·원래 bpffs directory pin에 명시적으로 묶인다.
등록/source/key/observer CREATE receipt는 포함하지 않는다. 명시 프로파일 없이 빈 items는 여전히 거절한다.

이것은 새로 승인된 pre-CID host 설치 시도의 정직한 로컬 기록이다. 기존 legacy/live7·source 원문 또는
Unknown claim store를 대체·재분류하거나 새 source로 과거 누락을 증명하는 경로가 아니다.
같은 경로의 기존 scope를 다른 프로파일·시도·manifest로 열면 거절한다.
host journal 자체의 allocation/fence/물리 반환/정산 권위는 계속 false다.

## 운영 계약과 권한 경계

명시 startup v4와 `--serve-bootstrap PRIVATE_FILE`/`--inspect-bootstrap PRIVATE_FILE`을 추가한다.
닫힌 wire의 journal은 directory/attempt_id/host_bootstrap, manager/daemon/link_pin은 원래 선언과 같아야 한다.
bootstrap_credentials는 CA/token **파일 경로만** 허용한다. token은 durable scope에 저장하지 않는다.
execution은 명시 null 또는 기존 닫힌 v1 실행 선언이다. null은 metadata 감독만 수행한다.
실행을 연결하면 동일 node scope·원래 CNI/RPC 경로를 대조하고 기존 source/service/native와 세 RPC를 재사용한다.
v1/v2/v3와 기존 명령은 v4를 묵시 수용하지 않으며 기존 128KiB wire/동작을 유지한다.

새 concrete port는 기존 pinned CA/HTTPS/no-redirect/no-proxy 전송을 재사용한다.
현재 SelfSubjectReview·격리 system namespace Pod create SelfSubjectAccessReview와 cluster/두 namespace/
node UID·boot·Ready·cordon·deletion 상태를 두 번 대조한다. 새 credential/임의 opener/callback은 받지 않는다.
POST는 이 두 **비영속 자기 심사 endpoint**에만 제한한다. object CREATE/DELETE는 하지 않는다.
같은 검사의 subject와 권한 사이 자격 교체를 막기 위해 nofollow ancestor/원래 private token FD·file identity를
각 I/O 전후 유지한다. 다음 poll 사이 정상 credential 회전은 허용하지만 positive를 cache하지 않는다.

원래 root/PID1/namespace·systemd authenticated stream·현재 실행물·unit invocation/cgroup identity와
single new installer 검사는 유지하며 concrete bootstrap scope를 root 효과 전에 재검사한다.
새 설치 intent와 실제 unit/daemon 시작 직전에 현재 권한을 검사한다. 이미 수행한 효과의 원래 응답 기록·
Known 조회·metadata 현재성은 새로운 설치 허가가 아니므로 해당 bootstrap 권한을 반복 요구하지 않는다.
효과 후 권한 철회로 원래 응답을 잃지 않으며, 다른 새 효과는 현재 권한 재검사로 거절한다.
기존 user 실행의 중앙/native 현재성은 그대로이며 이 분리는 새로운 GPU 권한을 주지 않는다.
journal·host installer·manager·runtime link pin·daemon 요청을 같은 선언에 묶는다.
부분 효과는 기존 durable intent/원문과 원래 객체를 보존한다. Unknown을 현재 일치 metadata로 채택하거나 재호출하지 않는다.

node bootstrap이 사용자 실행 권한을 주지는 않는다. 기존 중앙 현재 권한·CAS·LWS/Pod graph·동일 source/head·
first/restore signed custody·CRI/mount/native GPU/BPF/독립 allocation 검사를 그대로 통과해야 한다.
Owned metadata 종료와 기록된 creator 정리는 새로운 bootstrap/현재 사용자 admission을 요구하지 않는다.
기존 GPU claims/root/reference 및 원래 process/pidfd/stop journal 검사는 유지한다. 종료/ACK는 GPU 반환이 아니다.
read-only inspect와 원래 cleanup 재열기는 token/HTTPS/source를 열지 않는다.

## 실제 검증 구분과 다음 개발/시험

현재 두 pilot node/boot/helper·API350·namespace/LWS metadata와 기존 capsule/PID1/libsystemd/원래 bpffs pin을
읽기 전용으로 재확인했다. 새 설치 제품에서 실제 TLS·subject·권한·UID/boot scope 검사도 수행했다.
이는 host unit/daemon/CNI/GPU 기동이나 공식 offline 사용자 여정 수용이 아니다.
기존 node capsule은 v416이다. 실제 runtime-custody/daemon-supply는 두 host에서 없었다.
LWS 부재·source 관측 디렉터리·socket 존재를 fence/물리 반환/정산으로 해석하지 않는다.
기존 Unknown/Credit·managed/preserved35 DB는 변경하지 않았다.

다음 P1-O3은 **이 명시 경로의 actual 최초 node 기동**이다. 승인된 같은 격리 scope에서 고정 소스 설치물과
운영자 자격 목적지를 대조하고 원래 host intent→SELF/PID1→daemon 시작·같은 시도 실패/응답 유실·Owned 종료를 검증한다.
그 다음 적격 user 실행의 원래 source/session·signed first/restore custody와 연결하여 실제 GPU·whole-owner 소실/
독립 fence/전체 반환·기존 중앙 적격 비영 정산·지원 멀티노드 → same actual P2 → P3/RC/최종 전체 회귀를 수용한다.
동일 hostPID/AppArmor Unconfined/SYS_CHROOT·SYS_PTRACE·SYS_ADMIN/RO host root/RW exact platform-parent 승인은
다시 요청하지 않는다. CNI NET_ADMIN/NET_RAW는 별도 명시 승인과 대조하며 이 조합에서 추정하지 않는다.
첫 팀 배포판과 v419 최초 pre-builder 거절 원인은 여전히 미완료/미확정이다.
