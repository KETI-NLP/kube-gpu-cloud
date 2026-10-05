# v0.325 — 원래 container store와 현재 LWS member 신원 연결

2026-10-05 KST, 기준 `a91fde1`, DB schema062. P1-O3의 로컬 구현 증분이다.
최종 결과는 [검증](../evidence/runtime-member-identity-v0325-2026-10-05.json)을 우선한다.
운영 member 자동 enrollment·전체 manager 복구·실제 GPU 수용은 이 증분의 완료 범위가 아니다.

## 같은 생성 경로의 신원

원래 TaskManager가 자기 ShimManager의 container/sandbox store를 읽는다. incoming OCI labels나
CreateOpts로 독립 member를 등록하지 않는다. 전용 runtime의 실제 저장 CID·sandbox ID·CRI kind/container name,
원래 CRI metadata의 Pod namespace/name/UID 및 container/sandbox record fingerprint를 고정한다.
기존 upstream metadata v1/type URL을 검사하고 private spec/options/확장 bytes는 hash만 전달한다.
원래 `CreateOpts.SandboxID`와 store의 sandbox도 일치해야 한다. missing/다른 sandbox/metadata 변경이면
NewBundle 전에 거절한다. 원래 store Get 외에 쓰기·새 registry/key/journal은 없다.

source protocol v3의 authenticated Begin에는 `original_container`가 필수다. 같은 pinned connection과
scope/sequence/request digest를 사용한다. 기존 v2 요청을 새 승인으로 승격하지 않는다. 원래 store를
I/O 전후 다시 읽고 최초 receipt와 비교한다. Begin/Current/Publish의 변경·응답 유실은 같은 한 시도를
소진하며 재접속/새 member 채택을 하지 않는다. Task.Create 전 publication 동안 변경돼도 원래
bundle/activation/shim은 기존 불확실성 보존 경로에 남는다. Finish는 metadata drain일 뿐이다.
Go daemon과 Python wheel은 같은 v3 설치물로 짝지어 검증한다. 혼합 v2/v3는 fail-closed다.
이 연결은 생성 중 메모리 입력이며 기존 signed bootstrap/journal의 저장 schema를 바꾸지 않는다.

Python `OriginalDaemonMember`는 독립 설치된 typed `OriginalMemberGraph`를 필수로 받는다.
v0324의 기존 중앙 준비 자료·동일 target과 concrete pinned KubernetesHTTPS를 연결하며, receipt를
한 번 accept한 뒤 canonical bytes를 보존한다. incoming CID/Pod labels만으로 member를 만들지 않는다.
같은 원래 creator lease에서 cluster/ns/node UID·scope·architecture·RuntimeClass UID/handler,
원래 중앙 LWS UID와 rank template 및 실제 Pod UID/node/rank/owner chain을 검사한다.
Pod/StatefulSet owner chain은 같은 namespace에서 original LWS까지 제한된 깊이로 대조한다.
삭제·UID/spec/owner 교체·404·TLS origin 변경·receipt 변조를 현재성 실패로 취급한다.

중앙 template의 projection과 단일 engine·host namespace 제한을 검사한다. controller의 literal
LWS runtime env만 허용하고 rank/group size를 대조한다. 중앙 프로그램의 env 검증은 별도로 유지한다.
Ready/status/containerID/imageID는 생성 전 조건이 아니다. status/resourceVersion/managedFields 및
무관한 annotation 변화는 identity 교체로 취급하지 않지만 현재 GET·nonempty resourceVersion은 필요하다.
원래 Pod/LWS의 semantic identity/spec를 I/O 뒤 다시 읽는다. 이 read는 분산 atomic snapshot/fence가 아니다.

## 최초 생성과 Owned 복구의 분리

같은 membership을 기존 deferred 입력에 고정하고 생성 전 capture와 인증된 post-mount 준비에서 검사한다.
기존 최초 authorizer의 held caller scope를 통해 같은 hardening/factory/중앙 NewAdmission/claim의
I/O 전후에도 검사한다. 다른 current reader나 journal phase를 만들지 않는다. 실패한 첫 시도는 retry하지 않는다.
claim 후 실패/불확실성에서는 기존 initial custody/bootstrap/journal을 보존한다.

이 생성 전 검사기를 ongoing permission reader에 넣지 않는다. 원래 first factory가 반환한 뒤에는
기존 journal-bound authorizer/current permission의 NewAdmission/Owned 판정과 정리 계약을 사용한다.
Pod 삭제·404로 Owned 진단/정리를 다시 생성 조건 뒤에 가두거나 Unknown/예약/Credit/slot을 해제하지 않는다.
same member source owner 교체와 전체 manager crash 복구는 구분한다.

## 검증 수준과 다음 개발·시험

Python 최종 관련 시험·전체 수집 수·native/upstream race·offline artifact와 보호 hash의 정확한 결과는
연결된 검증에 기록한다. 최종 source17·관련19파일 수집/실행/통과554/554/554·실패/오류/건너뜀0이다.
비중복152/170/232 exit0·경고2/3/4이며 전체353파일8,479는 수집만이다. 신규 Python62(신원53/packet3/first factory6)는
관련 합계 안에 포함된다. native5package race 검증 top57/leaf293·보조 no-op1 별도와 원래 upstream 연결 race
top6/leaf14는 독립 수다. 두 architecture daemon/shim static ELF·amd64 version only·vet/mod verify/gofmt,
Ruff/format9·mypy5·fresh offline wheel7/dependency31/console27·wheel-only27module/562payload를 확인했다.
이번 pytest/새 /tmp PG 잔여0·무관한 pytest1 보존이고 보호63/원본11/동결45/raw/Go manifests를 대조했다.
중간 source14의548 통과·focused 실행·initial cache setup3오류와 offline 검증 driver setup 오류는 최종에 더하지 않는다.
실제 local kernel/Go↔Python IPC·original TaskManager 메서드·새 /tmp PG를 사용하지만,
central/Pod/HTTPS/creator/current/OS/BPF/GPU와 mount 도착은 명시한 fixture다. 실제 TLS cluster 수용,
mount syscall/daemon serve/node 설치/GPU 반환/같은 LWS 비영 정산으로 보고하지 않는다.
ACK/receipt/Pod 종료/관측 누락/timeout은 allocation/fence/물리 반환 권위가 아니다.

다음 P1-O3는 원래 store/event의 신원을 운영 설치자의 **생성 전 CID enrollment**에 연결하고 sandbox/pause와
GPU app의 별도 grouping/권한을 완결하는 것이다. 전체 manager/listener/held handles/custody 수명과
기존 signed bootstrap/journal 복구를 조립하고 손실/경쟁/재시작/Unknown·RC 부하/지연을 검증한다.
완료한 중앙 준비 read·store receipt/protocol/current graph·동일 승인은 반복하지 않는다.
이어 독립 allocation effect/result/Open·offline scoped 설치→실제 GPU 전체 반환/같은 LWS 비영 정산/
다중 노드/진척/ETA/중지/drain→동일 offline P2 공식 여정→P3 장애/upgrade/backup/restore/RPO/RTO·전체 실행 RC다.

이번 actual pilot 접촉/변경·node exec/권한/runtime restart·Secret/자격 목적지/GPU/managed DB 변경0이다.
보존35DB 기동/migrate0, local DB는 새 /tmp PG만 사용한다. SQL001..062/uv.lock/원본11/동결45/
historical capture/raw/native Go와 별도 build manifests를 보존한다. 이미 승인된 동일 범위는 재승인 없이
진행하며 새 실제 영향은 기존 승인과 대조한다. 첫 팀 배포판은 미완료다.
