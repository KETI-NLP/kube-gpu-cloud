# v0.291 원래 cgroup device 정책과 실행 현재성

2026-10-05 KST, 기준 `33b728f`. [원래 bootstrap](runtime-bootstrap-v0290.md)과 기존 runtime signed journal에
고정 cgroup-v2 device 정책을 연결했다. [검증 기록](../evidence/runtime-device-policy-v0291-2026-10-05.json)의
로컬 구현/fixture와 실제 두 node의 미부착 kernel verifier 결과를 구분한다. node handler 배포·actual allocation/fence/
GPU 실행·물리 반환·같은 LWS 비영 중앙 정산은 아직 수용하지 않았다.

## 정책과 kernel 호출

`cgroup_devices.DevicePolicy`는 정렬된 최대64개 exact character-device major/minor와 r/w/rw만 받는다. wildcard·block·
mknod·caller bytecode·maps/helper는 없다. 빈 정책은 deny-all이다. 정책 SHA는 고정 profile과 canonical rules에 묶는다.
Linux x86_64/aarch64의 고정 UAPI를 standard library로 호출하며 program load/query/info/get-FD와 MULTI attach만 제공한다.
detach/replace/override는 없고 기존 exclusive/override slot은 교체하지 않는다. FD는 cgroup2 filesystem의 원래 owner,
directory mode, device/inode를 확인한다. 실패를 빈 query나 positive 결과로 대체하지 않는다.

새 program의 원래 ID/tag/load_time/owner/translated_bytes를 pin하고 현재성 검사 때 같은 boot/target과 해당 cgroup의
직접 부착 목록·원래 ID의 fresh info·마지막 목록을 대조한다. 뒤늦게 이름이나 다른 program을 adopt하지 않는다.
MULTI는 기존 정책을 override하는 수단이 아니다. 실제 exclusive GPU 할당·장치 node와 GPU UUID의 검증·컨테이너 privilege/
mount/spec 검증·다른 실행과의 device 공유 및 동일 custody의 철회 직렬화는 후속 actual producer/CRI 연결에서 요구한다.

[Linux cgroup-v2 Device controller](https://www.kernel.org/doc/html/latest/admin-guide/cgroup-v2.html#device-controller)는
device 접근 hook에 BPF 정책을 적용한다. 여기서 deny-all은 새로운 open/mknod 접근을 막는 정책일 뿐이다. 이미 열린 GPU FD,
상속 FD·외부 전달 FD·context·DMA가 회수됐다는 뜻은 아니며 이를 독립 fence나 physical-return 권한으로 승격하지 않는다.
현재 host 커널의 실제 attach·device 접근 집행도 아래 미부착 verifier 시험으로 수용하지 않는다.

## 기존 journal과 신규 실행 연결

`RuntimeDeviceInstaller`는 같은 RuntimeDispatchAuthority lease와 production OS plan을 사용한다. 고정 경로는 원래
`/sys/fs/cgroup/system.slice/<anchor service>`다. 원래 anchor의 성공 Receipt/InvocationID와 cgroup pin을 검사하고
같은 signed journal에 `device-allow`/`device-deny` Dispatch를 효과 전에 보존한다. kernel attach 뒤 원래 `DeviceProgram`
관측을 Receipt 전에 보존한다. payload는 closed shape이고 cgroup owner/program owner·원래 plan/policy·원래 program을
검증한다. deny는 같은 원래 cgroup과 고정 빈 정책만 쓴다. 새 key/store/SQL/회계기를 만들지 않는다.

각 kernel 효과 직전 원래 unit·경로/FD inode·현재 permission/ownership·boot를 확인한다. allow는 원래 발급/시작/만료/기한과
clock을 검사하며 조회 후 권한도 다시 읽는다. owned deny는 만료나 source 단절로 막지 않지만 현재 permission/ownership과
원래 cgroup은 유지해야 한다. attach 이후 관측/Receipt 유실은 Unresolved이며 재부착·detach rollback·새 pin 합성이 없다.
관측을 잃은 allow의 원래 Dispatch를 보존한 채 같은 cgroup에 owned deny를 추가할 수 있으나 lost allow ID를 adopt하지 않는다.

device operation이 있는 journal의 새 Create/Start는 기존 OS→device→source/head→provider→clock 검사를 실행 전후
네 단계에서 수행한다. 원래 allow Known0과 fresh kernel pin을 요구하고 어떤 deny intent도 신규 launch를 막는다.
Known 무효과·Unresolved 무재실행·owned Kill/Delete·fresh State는 사라진 launch device gate를 불필요하게 요구하지 않는다.
현재 권한 검사는 여전히 유지한다. 설치 결과의 allocation/deadline/execution/accounting/release/settlement flag는 모두 false다.

기존 journal 저장 schema/domain·원자 append/서명/flock/lease는 유지했지만 replay operation/event 집합은 확장했다.
구형 reader의 전방 호환이나 구형 image rollback 안전성을 주장하지 않는다. bootstrap은 새 journal/key를 만들지 않으며
device gate를 자동 복원하거나 positive provider로 채우지 않는다. 재시작 뒤 trusted provisioner가 같은 원래 policy/plan으로
gate를 다시 조립해야 새 launch가 가능하다. 원래 성공 Receipt의 반환 자체는 새 kernel 효과를 일으키지 않는다.

## 검증 수준과 미완료 조건

신규 시험은 kernel bytecode/UAPI225개와 installer/journal/handler40개다. 200개 접근 조합·C UAPI layout·FD 회수·
non-override/원래 ID·32경쟁·응답 유실·재시작·권한 철회·네 단계 program 손실·원래 cgroup 교체·closed 관측/Receipt·
owned 복구를 검증한다. 로컬 BPF/OS/positive provider는 fixture이고 sealed ELF는 container/GPU가 아니다.
최종 관련31파일 수집/실행/통과1,476/1,476/1,476·345.73초·실패/오류/건너뜀0·경고2다. 전체7,199는1.71초 수집만이다.
중간225/297/320과 import 정렬 때문에 SIGINT로 종료한386통과·69.08초를 최종에 합산하지 않는다. 종료를 확인한 뒤
안정화된 파일로 최종 회귀를 실행했다. 네 단계 loss 시험과 잘못된 관측/Receipt 시험도 최종에 포함했다.
fresh 완전 offline 제품7/의존성31/module7/console26·source/wheel payload526과 별도 fresh wheel-only 신규2모듈 import를
확인했다. Ruff/format6·mypy4·SQL/lock63·원본11·동결45·capture/raw·기존 runtime12모듈을 대조했고 잔여 시험/새 /tmp PG/
native process0이다. API/usage/release·원장·Credit·Unknown·기존 source/key/outbox/Gap은 변경하지 않았다.

실제 pilot의 원래 cluster/node/helper UID·boot/Ready·pods/exec 권한과 readOnly host mount를 확인했다. 성공한 두 exec는
workstation1 x86_64와 spark-6bd6 aarch64에서 각각 빈/r/2rules/64rules 정책4종을 LOAD/info한 뒤 FD를 닫았다.
원래8개 ID를 ENOENT로 확인했고 root cgroup query 전후는 빈 목록 그대로다. cgroup attach/task 이동/GPU/host file/
global config/helper spec·privilege·mount/Secret/DB/중앙 회계 변경은0이다. 미부착 커널 program은 일시 생성했다.

앞선 `-c` 전송4시도는 모두 terminal 실패·native stdout 없음이었다. 해당 native 실행이나 program load 수를 수용하지 않는다.
고정 source를 stdin으로 바꾼 뒤 성공했지만 과거 오류의 특정 HTTP 원인을 증명하지 않는다. x86 결과는 원래 terminal 출력의
명시적 projection이고 arm 결과는 생성된 receipt이며 raw retention 여부를 JSON에 구분한다. 성공8개를 과거 실패에 소급하지 않는다.

다음 P1-O3는 exact GPU device mapping과 privilege/spec 제한·exclusive allocation/current provider를 같은 custody에
연결하고 API/worker/CRI의 scoped node handler를 배포하는 것이다. 실제 원래 cgroup attach와 허용/거절·FD 우회·기한·
manager/handler 재시작·clock/단절·전체 generation/thread/context 반환을 검증한다. host child/key/journal·artifact·system-manager/
native mount/주체·영향·rollback을 기존 pilot 승인에 대조하며 같은 metadata/승인 질문을 반복하지 않는다.
이어 같은 LWS 기존 비영 중앙 정산·지원 GPU 다중 노드·동일 offline 설치 P2/P3·고정 전체 RC다. 첫 배포판은 미완료다.
