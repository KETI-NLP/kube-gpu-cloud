# v0.322 — 원래 daemon→Python owner의 실제 공급 통신과 준비 수명

2026-10-05 KST, 기준 `57565aa`, DB schema062.
[검증](../evidence/runtime-daemon-bridge-v0322-2026-10-05.json)을 함께 읽는다.
고정 daemon의 원래 공급 hook에서 설치자가 등록한 Python member의 중앙 program 준비와 같은
launch/first owner까지 연결했다. **실제 pilot 설치·독립 GPU authority·GPU 반환/정산 수용은 아니다.**

## 원래 대상만 연결하는 통신

고정 containerd v2.2.3 task plugin 초기화에 `daemonport.LocalSource`를 한 번 등록한다.
설치자가 공급하는 `/var/lib/gpu-platform/runtime-custody/daemon-supply/<namespace>/<CID>.json`만
읽는다. 초기화 자체는 record/member/listener/원장/key/자격을 생성하거나 source 권위를 발견하지 않는다.
미등록/철회/잘못된 독립 settings는 여전히 NewBundle 전 거절하며 일반 runtime 동작은 유지한다.

별도 양성 provider 대신 기존 `installed`의 원래 record/pins·SO_PEERPIDFD·incarnation/ELF/boot/
namespace 검사를 `PinnedConnection`에서 재사용한다. private0700 목적지·immutable0600 record의
같은 publication/CAS도 기존 launch publisher에서 공용 helper로 분리해 사용한다. record의 기존
profile은 transport custody일 뿐이다. Source용 고정 root와 별도 protocol은 launch lookup과 구별한다.

원래 Python `OriginalDaemonOwner`는 설치자가 **미리 보유한 실제 daemon kernel handle**로 상대를
검증한다. 수락한 socket의 SO_PEERPIDFD와 동일 incarnation을 대조한다. source 정책용 boot/관측
fixture를 kernel transport 신원으로 채택하거나 UID/재사용 PID로 대체하지 않는다. 양쪽 통신 검사는
allocation/fence 권한이 아니며 기존 독립 allocator/current/native handler의 검사는 그대로 남는다.

begin/current/publish/finish는 같은 연결·엄격한 순서·canonical request digest·닫힌 schema로 교환한다.
원래 options와 전체 compiler wire는 bounded canonical base64/protobuf이며 unknown fields를 보존한다.
SCM_RIGHTS·중복/extra/foreign·잘못된 sequence/role/options는 거절한다. 기존 native options profile로
explicit BinaryName/root를 준비 전 검사한다. Publish는 record의 원래 CID/bundle과 같아야 한다.
응답 유실/peer loss/record 변경을 reconnect/replay하여 성공 ACK를 만들지 않는다.

## 중앙 준비→같은 최초 실행

`OriginalDaemonMember`는 설치자가 독립적으로 공급한 pending INTENT/zero-spec target, options,
handoff/factory·creation lease/current/clock, original endpoint receipt reader, archive/runtime environment,
held group origin/listeners/creator/pins를 고정한다. incoming CID는 routing만 한다. 사용자 요청으로
member·sandbox·CPU·프로젝트를 등록하거나 새 allocator/권위/회계/SQL/key/journal을 만들지 않는다.

```text
원래 daemon plugin: fixed-root LocalSource 설치
설치자: 원래 member/held daemon·creator/listeners + immutable source transport record
daemon Begin: 독립 원래 policy/current → 기존 NewBundle/Activate(System)/shim/features
daemon Prepare: 기존 compiler full wire → 같은 source 연결의 Publish
Python member: 원래 endpoint/pin·lease → 기존 central capture → retained origin
             → 같은 PreCreateControl/OriginalLaunch/OriginalLaunchOwner publication + serve
원래 Task.Create: mount → 같은 인증된 first worker → 기존 program/image/factory/claim/journal
daemon Finish: source-owned metadata만 마감; 같은 launch/control/원문/Unknown 이력은 보존
```

endpoint reader는 원래 manager가 lease 안에서 제공하는 pinned receipt만 반환해야 한다. 처음에는
원래 endpoint.scope를 보유하고, 다른 member는 설치자가 보유한 같은 group origin의 member_scope를
사용한다. native map mutex와 경합하는 Connect를 새 member/worker에서 반복하지 않는다. 실제 sandbox-id
grouping·pause/GPU-app 권한/endpoint의 설치 조립은 별도 수용해야 하며 runtime 이름 우회로로 채택하지 않는다.

기존 DeferredCRIInputs.capture가 중앙 program과 원래 archive를 먼저 고정하고 actual root 검증은
같은 held/authenticated BinaryName caller의 mount 후 materialize에 맡긴다. 두 준비/실행에 같은
factory/current/lease/owner/journal을 사용한다. 같은 준비 metadata mutex가 partial owner publication과
service 활성화 전 상태를 다른 current 검사 스레드가 보는 경쟁을 막는다. 이 mutex는 native-effect/
fence lease가 아니다. 최초 PID 검사를 잠금 전에 해서 fork의 inherited lock을 취득하지 않는다.
Source publication/CAS 재시도도 metadata mutex→원래 creator lease 순서를 지켜 준비 스레드와의
역순 잠금 교착을 막는다. 같은 두 경합을 deterministic barrier 시험으로 검증한다.

중앙/원문/endpoint I/O는 같은 원래 current/lease로 대조한다. native/worker 대기를 시작하기 전 thread-owned
preparation lease를 놓는다. 준비 후 같은 bounded owner 서비스를 활성화한 다음에만 Publish ACK를 반환한다.
native Task.Create가 수행되는 동안 metadata 침묵을 5초 timeout으로 종료하지 않는다. 개별 metadata
exchange/초기 handshake의 I/O bound와 실제 native effect lifetime/종료·물리 반환은 다른 것이다.

## 실패·복구 경계

Begin과 시작된 publication을 응답 전에 latch한다. loss/실패/finish ACK 유실·중복 호출은 동일 member를
다시 등록하지 않는다. Finish는 철회/취소 후에도 원래 source metadata만 drain하며 control/launch owner/
bundle/activation/shim/bootstrap/journal을 자동 폐기하거나 Unknown/예약/Credit/slot을 해제하지 않는다.
원래 TaskManager는 실패에도 기존 deferred Finish를 실행해 owned source connection을 닫는다.
source worker EOF는 승인 취소/부재나 native 실패의 증거가 아니다.

manager의 명시 close는 owner 서비스와 실제 accepted calls를 drain하고 owned duplicate/원래 보유 origin
scope만 닫는다. original listeners/key/기존 history/회계는 재작성/삭제하지 않는다. node/authority의 전체 수명과
기존 복구 bootstrap은 원래 manager가 보존해야 한다. 새 worker가 모든 이력을 잃고 fresh member를 구성해서
재실행하는 복구를 허용하지 않는다. 검증의 source owner 교체는 **같은 process의 같은 보유 member/handles**다.
전체 manager/daemon crash·dead shim의 다른 cleanup·새 process 이력 복원까지 수용한 것으로 표시하지 않는다.

## 검증·지원 범위와 다음 작업

로컬 시험은 실제 Go/Python/kernel-pinned IPC·원래 compiler wire·같은 first owner/factory·원문/CAS/32경쟁과
응답 유실/철회/변조/잠금 가시성 경쟁을 검증한다. central program/current/creator/OS/BPF/activation/GPU는
명시적 fixture다. root 도착은 TEST-owned tree rename이며 mount syscall/실제 GPU 실행이 아니다.
실제 upstream TaskManager/NewBundle/ShimManager/Unix Task RPC, plugin 초기화의 fixed-root source 등록,
offline 전체 daemon/shim의 두 architecture static ELF/amd64 version과 fresh Python offline 설치를 별도 검증한다.
최종 frozen source/JUnit/race/build/설치 hash·정확한 수집/실행/통과 수는 연결된 증거를 우선한다.
병렬 중간 실행의 두 번째 지연 fixture는 정체돼 정확히 식별한 합성 pytest PID만 SIGINT 진단했다.
같은 소스의 단독 지연 사례는 통과했지만 그 병렬 정체의 원인은 확정하지 못했다. 해당 중단 실행은
최종 합계에 넣지 않는다. 전체 실행 RC에서는 부하 재현과 실패한 시험 driver의 원래 source connection
정리→owner drain 순서를 추가 확인해야 한다. 이를 실제 native effect 취소/timeout 반환으로 우회하지 않는다.

이번은 개발 host의 독립 로컬 구현/fixture/빌드다. actual pilot 접촉·node exec/privilege/runtime restart·
Secret/자격 목적지/GPU/managed DB 변경은 없다. DB 시험은 새 /tmp PG만 사용하며 보존35DB는 기동/migrate하지 않는다.
SQL001..062·uv.lock·원본11·동결45·historical capture/raw·기존 native 및 별도 daemon Go manifests를 보존한다.

다음 P1-O3는 이 연결을 **운영 설치자의 원래 member enrollment/endpoint receipts·sandbox/GPU 앱별 grouping/
권한·manager 전체 held handle/listener/custody 수명과 bootstrap 복구**에 조립·수용하는 것이다. 완료한
LocalSource/protocol/중앙 capture/same owner 연결·같은 승인/metadata는 반복하지 않는다.
이어서 독립 allocation effect/result/Open·checksummed offline scoped 설치→실제 GPU 전체 반환/같은 LWS
비영 중앙 정산/다중 노드/진척/ETA/중지/drain→동일 offline P2 공식 운영자/API/CLI/worker 여정→P3 장애/
upgrade/backup/restore/RPO/RTO·고정 전체 실행 RC다. 첫 팀 배포판은 아직 미완료다.
