# v0.323 — 원래 ShimInstance의 endpoint receipt 연결

2026-10-05 KST, 기준 `412b5b3`, DB schema062.
[검증](../evidence/runtime-daemon-endpoint-v0323-2026-10-05.json)을 함께 읽는다.
P1-O3의 원래 daemon 공급 경로를 잇는 로컬 구현이다. 운영 enrollment·전체 manager 복구·실제 GPU 수용은 아니다.

## 해결한 생성 순서의 공백

원래 TaskManager는 Begin 다음에 NewBundle을 실행한다. 원래 ShimManager.Start가 반환한 ShimInstance는
System activation·shim/features 뒤, Task.Create 전에만 존재한다. 설치 전 endpoint 파일을 요구하거나
첫 클라이언트의 PID/주소로 endpoint를 발견하면 이 순서와 독립 출처를 보존할 수 없다.

고정 upstream overlay는 실제 `shim`을 `Pending.PrepareOriginal`에 전달한다. native 포트가 원래
namespace·CID·bundle·Endpoint/version을 snapshot하고 publication I/O 뒤 다시 대조한다.
`ttrpc+unix://`를 원래 bootstrap의 `unix://`로 표현하며 version3만 받는다. 다른 protocol/경로 검색/
version downgrade·fresh capture는 없다. context의 immutable receipt는 기존 compiler와 Source.Publish를
통과하는 metadata일 뿐이고 원래 Source/Session 인터페이스·중앙 권위/회계는 바꾸지 않는다.
canonical JSON의 재귀 key 정렬을 유지하도록 receipt를 map으로 전달한다.

## 설치 전 정책과 원래 receipt의 결합

`OriginalDaemonEndpointReceipt`는 독립적으로 설치한 target/namespace/bundle·boot/ELF/namespace 정책을
고정한다. constructor는 filesystem을 읽거나 만들지 않으므로 bundle이 없어도 설치할 수 있다.
이것은 member enrollment 설치기 자체가 아니며 중앙 UID/CID·원래 handoff/current/creator/listeners를
독립 공급해야 한다. incoming CID/labels로 target·role·permission을 승인하지 않는다.

기존 `OriginalDaemonMember`의 metadata mutex→같은 creator lease 안에서 authenticated original daemon의
receipt를 한 번 받는다. 정확한 namespace/CID/bundle/version/address를 대조하고 원래 bootstrap.json의
bounded regular/no-follow/owner/nonshared/nonwritable 조건을 검사한다. 원래 containerd가 쓰는 0644는
허용하며 bytes/inode를 재작성하지 않는다. strict JSON·ttrpc/version/address 일치와 전후 file identity를
검사하고 기존 DirectoryPin/SocketPin/ManagedShimEndpoint를 사용한다.

원래 bootstrap raw SHA와 file identity·socket ctime을 보유하여 교체/재작성/rebind/정책 변경을 거절한다.
boot/ELF/namespaces는 receipt에서 유도하지 않는다. 이 metadata를 shim PID·물리 반환·fence 권한으로
올리지 않으며 실제 origin은 기존 held kernel handle/listener 검사와 동일 origin scope가 검증한다.
처음만 기존 endpoint.scope를 사용하고 다른 member는 같은 retained group origin.member_scope를 사용한다.

```text
독립 설치 정책 (미래 bundle 허용)
  → 원래 Begin/NewBundle/activation/ShimManager.Start/features
  → 실제 ShimInstance 전후 대조 + authenticated same-connection Publish(v2)
  → 같은 lease에서 원래 bootstrap/socket 대조
  → 기존 central capture/origin/control/launch/first factory
  → 원래 Task.Create mount 뒤 authenticated materialize/claim/journal/중앙 회계
```

daemon-supply protocol은 mandatory original_endpoint가 있는 v2로 변경한다. v1/missing/extra는 거절하며
old callback/fresh discovery fallback은 없다. checksummed 동일 offline daemon·Python 설치물을 함께 사용해야 한다.
운영 설치 전 artifact 동일성/기존 승인·node/runtime 영향·rollback을 확인해야 한다.

## 실패·경쟁·복구 경계

accept는 filesystem I/O 전에 같은 one-attempt를 소비한다. 잘못된 receipt/권한 철회/응답 유실 뒤 다시
accept하거나 port를 새로 구성해 Unknown을 우회하지 않는다. current는 같은 정책·original endpoint·raw/
identity를 재검사하며 inherited fork lock 전에 PID를 검사한다. member가 mutex/lease 직렬화를 소유한다.
후속 current가 실패해도 원래 Finish는 metadata connection만 종료하고 owner/history/Unknown을 보존한다.
원래 manager의 deferred Finish와 테스트 driver의 명시 Finish를 owner drain 전에 실행한다.
native effect timeout/cancel·listener unlink·원장/예약/Credit/호출 slot 해제는 추가하지 않는다.

fixture driver 실패 뒤 idle source connection을 남기지 않는 회귀를 추가했다. 이것은 v0322의 병렬
지연 정체 원인 확정이 아니다. 이번 두 병렬 중간 실행은 각각 installed-control prepared/finished-denied
단계에서 한 건 실패했다. 단독 진단도 통과1→두 사례의 통과1/실패1(supply-finish)→계측된 두 사례 통과2로
결과가 달랐으므로 원인 해결로 보고하지 않는다. 최종 묶음 재실행 결과와 중간 실패는
증거에서 구분하며 RC 부하/지연 재현·stage diagnostics를 계속 수용해야 한다. 안전 bound를 늘려 통과시키지 않는다.

## 검증과 다음 개발·시험

정확한 최종 수집/실행/통과·실패 기록·source/JUnit/race/ELF/install hash는 연결된 증거를 우선한다.
고정 source11의 관련17파일462/462/462·비중복66/164/232 terminal exit0·경고2/3/4다. 전체351파일8,387은 수집만이다.
native race 검증 top54/leaf279·보조 no-op1 별도·신규 receipt top3/leaf18 포함, upstream 실제 연결 race top4/leaf10은
별도다. daemon/shim 두 architecture static ELF·amd64 version·vet/별도 mod verify/gofmt·Ruff/format6·mypy3·fresh
offline wheel7/dependency31/console27·wheel-only24module/559payload를 검사했다. source copy1,409 bytes를 보존했다.
최종 actual host fixture pytest·새 /tmp PG 잔여0·무관한 pytest1 보존·무관한 프로세스 변경0이다.
실제 local filesystem/kernel Go↔Python 통신과 고정 upstream TaskManager/NewBundle/ShimManager/Task RPC를
실행한다. 원래 options/group/creator/current/중앙 program/OS/BPF/GPU는 명시적 fixture이며 root 도착은
TEST-owned tree rename이다. 실제 mount syscall/daemon serve/node 설치·GPU 반환/같은 LWS 정산은 아니다.

다음 P1-O3는 중앙 approved UID/CID에 연결된 운영 member enrollment를 생성 전 설치하고 sandbox/pause와
GPU app의 별도 grouping·권한을 조립하는 것이다. 그 뒤 원래 manager/listener/held kernel handles/custody의
전체 수명과 기존 signed bootstrap/journal 복구를 수용한다. 실패/응답 유실/경쟁/재시작/Unknown에서 같은
시도를 보존해야 한다. 완료한 endpoint receipt/protocol/capture 조립·동일 승인은 반복하지 않는다.
이어 독립 allocation effect/result/Open·checksummed offline scoped 설치→실제 GPU 전체 반환/동일 LWS 비영
중앙 정산/다중 노드/진척/ETA/중지/drain→동일 offline P2 공식 API/CLI/worker 여정→P3 장애/upgrade/
backup/restore/RPO/RTO·고정 전체 실행 RC다. 선택 기능으로 첫 배포판 종료를 미루지 않는다.

이번 actual pilot 접촉/변경·node exec/privilege/runtime restart·Secret/자격 목적지/GPU/managed DB 변경0,
보존35DB 기동/migrate0이다. local DB는 새 /tmp PG만 사용한다. SQL001..062·uv.lock·원본11·동결45·
historical capture/raw·원래 native 및 별도 daemon Go manifests를 보존한다. 첫 팀 배포판은 아직 미완료다.
