# v0.321 — 원래 daemon의 공급 hook·불확실한 생성 자료 보존

2026-10-05 KST, 기준 `91caf0f`, DB schema062.
[검증](../evidence/runtime-daemon-supply-v0321-2026-10-05.json)을 함께 읽는다.
실제 고정 containerd TaskManager에 실행되는 hook과 전체 daemon 실행 파일을 구현·빌드했다.
**운영 Source 등록·Python owner publication의 실제 설치 조립과 실제 GPU 수용은 아직 아니다.**

## 실제 생성 경로의 계약

고정 v2.2.3 `TaskManager.Create`에는 기존 compiler/launch owner로 최종 입력을 공급하는 호출이 없었다.
원래 bundle/activation/shim 생성은 유지하고, 설치자가 한 번만 제공하는 `daemonport.Source`를 연결한다.
원래 Source는 현재 중앙 권한·membership·creator lease/원문·원래 listener/held handle·owner/journal을 사용해야 한다.
이 증분은 Source/할당 권위의 구현을 대체하거나 boolean 양성 provider를 만들지 않는다.

```text
설치자가 original Source 한 번 등록 (사용자 요청/OCI label이 등록하지 않음)
원래 daemon: routing namespace/CID → 기존 Source의 독립 원래 session
원래 daemon: NewBundle → Activate(System) → ShimManager.Start → features 검사
같은 session: Current → 기존 CompileOriginalCreate → 같은 owner에 Publish → Current/bytes 재검사
원래 daemon: 같은 Task.Create 한 번 → Source-owned metadata drain
원래 shim/owner: mount → 기존 authenticated first program/image/factory/claim/권한/journal
```

`SetOriginalCreateSource`는 해당 TaskManager의 최초 전용 runtime 생성 전에 한 번만 설치할 수 있다.
동일 metadata mutex는 등록/한 시도만 동결한다. 분산 native-effect/fence lease나 원장이 아니다.
전용 runtime에서 source 누락·잘못된 namespace/CID·철회·원래 정책 누락이면 **NewBundle 전** 거절한다.
다른 runtime의 원래 동작은 바꾸지 않는다. GPU의 최초 요청을 승인 입력으로 채택하거나 sandbox/CPU를 자동 등록하지 않는다.

Source.Begin은 routing namespace/CID만 받는다. Session.Policy의 명시 GPUApplication/원래 Options를 복제·고정한다.
최종 원래 daemon CreateOpts의 System mounts/options/stdio에서 기존 compiler로 전체 bytes를 만든다.
원래 current는 정책·compilation·publication I/O 전후 재검사한다. publication 뒤 alias된 daemon mounts/options가
바뀌면 기존 compiler로 다시 대조해 거절하며, 원래 shim의 complete NewNative equality도 그대로다.
시작된 publication의 응답 유실/오류는 같은 Pending에서 재실행하지 않는다. 실패의 private 내용은 generic 오류로 가린다.

Publish는 원래 Python launch owner/record/first control에 준비 bytes를 공급하는 설치자 동작이어야 한다.
native RPC·BinaryName worker를 기다리는 동안 thread-owned preparation lease를 보유하면 안 된다.
Finish는 취소/철회 후에도 원래 source-owned 준비 자원만 drain한다. Task RPC 성공/PID/실패는 물리 반환이나
실행 grant가 아니며, Finish가 Unknown·예약·Credit·slot을 정산/해제하거나 새 원장을 만들 수 없다.
finish 불확실성은 RPC 성공으로 덮지 않고 실패로 반환하되 이미 발생한 native effect를 롤백·재실행하지 않는다.

## 불확실한 원래 생성의 보존

기본 upstream은 Create 오류 뒤 bundle.Delete·activation Deactivate·shim 삭제/Shutdown을 수행하고,
NotImplemented에는 버전 downgrade 뒤 Create를 다시 보낼 수 있다. 전용 source session이 있는 경로에서는
그 조기 삭제·해제·동일 Create downgrade 재전송을 하지 않는다. 원래 bundle/config/bootstrap·activation·shim과
기존 owner/bootstrap/journal의 불확실성을 보존해 현재 권한의 기존 복구 경로가 처리하게 한다.
Source.Begin 자체가 거절한 경우에는 새 bundle을 만들지 않는다. Source가 없는 일반 runtime의 기존 cleanup은 유지한다.

이 보정은 TaskManager.Create의 해당 경로다. 전체 daemon/manager crash·dead shim의 다른 upstream cleanup,
actual 원래 listener/held handle의 수명·재시작 복구를 모두 수용한 것으로 올리지 않는다.
Source.Current/lease·양성 Task fixture나 자료 보존이 실제 allocation/fence 권한을 만드는 것도 아니다.
API404/Pod 종료/관측 누락·timeout/보존 디렉터리로 GPU 반환/Unknown 해제를 추정하지 않는다.

## 재현 가능한 빌드와 보존

`scripts/build_runtime_daemon_overlay.py`는 원래 task_manager.go의 SHA256를 고정한 뒤 새 private 출력에
변환본·등록 bridge·Go overlay/manifest·별도 daemon build.mod/sum을 생성한다. 원래 module cache/파일,
실행 daemon·node 설정·자격과 기존 native Go/uv manifests를 수정하지 않는다. 기존 출력과 symlink 출력은 거절한다.

Go는 GOMODCACHE 내부 파일의 overlay를 거절하므로 **검증된 원래 module 복사본을 cache 밖 /tmp에 두고**
별도 build.mod의 replace를 그 복사본에 지정한다. 1,409 원래 파일 bytes를 cache 원본과 모두 대조한다.
새 Source 때문에 기존 dependency lock을 갱신하지 않는다. 원래 native build view는 그대로이며 daemon의 별도
build view는 기존 pinned API/RPC와 같은 commit의 genproto parent를 사용해 legacy/split 모듈 중복을 해결한다.
공개 dependency checksum 준비와 최종 offline 빌드/시험을 구분한다. source copy나 build 결과를 권위로 해석하지 않는다.

Linux amd64/arm64 전체 daemon·기존 native shim 정적 ELF를 빌드하고 amd64만 version을 실행한다.
daemon의 동작 모드 serve·실제 node 설치/restart·arm64 실행·actual GPU 시험은 하지 않는다.
빌드된 daemon에는 운영 Source가 등록돼 있지 않으므로 전용 GPU 생성은 fail-closed다.
실제 설치 전 고정 runtime 지원 범위·원래 Source 등록·host 영향/권한/자격 목적지/restart/rollback을 대조해야 한다.

## 검증과 다음 필수 작업

새 source/정책/입력 누락·I/O 철회/mount/options 변조·publication/finish 실패·32경쟁·metadata drain과 overlay의
원본 pin/정확한 순서/원본 보존/기존 출력 거절을 시험한다. pinned 실제 TaskManager/NewBundle/ShimManager/Unix
Task v3 RPC를 같은 process에서 실행해 activation→publication→RPC와 오류 보존·NotImplemented 한 호출을 확인한다.
Source/current/activation/sandbox/Task service는 명시적 fixture이며 실제 mount syscall이나 GPU 효과가 아니다.
기존 CRI owner/launch/recovery/first factory/post-mount 이미지·kernel 경로를 함께 회귀한다.
최종 Source/JUnit/race/build hash와 정확한 수집/실행/통과 수는 연결된 검증 JSON에 있다.

초기 GOMODCACHE overlay 거절, fixture TTRPC 등록 이름 오류와 별도 build view의 genproto 중복,
최종 전 focused Go/Python 시험은 최종 합계와 분리한다. guard/권한·원래 source/hash 검사는 완화하지 않았다.
이번 actual pilot 접촉/변경·node exec/host privilege/runtime restart/Secret·자격 목적지/GPU/managed DB 변경과
보존35DB 기동/migrate는 없다. SQL001..062·uv.lock·원본11·동결45·capture/raw·기존 Go manifests를 보존했다.

다음 P1-O3는 운영 설치자의 원래 Source/Session을 **같은 Python owner publication/중앙 program 준비**에 연결하고,
sandbox/GPU app의 구분된 준비·권한과 실제 manager/listener/held handle/custody 수명을 조립·수용하는 것이다.
기본 manager의 sandbox-id grouping은 socket 재사용에 영향을 주므로 runtime 이름만 바꾸는 우회로 대신
원래 승인 scope·endpoint/origin을 대조해야 한다. missing source/CPU를 임의 양성 provider로 대체하지 않는다.
완료한 TaskManager hook/compiler·same-attempt 보존/동일 승인·metadata를 반복하지 않는다.
이어 독립 allocation effect/result/Open·checksummed offline scoped 설치→실제 GPU 전체 반환/같은 LWS 비영 중앙
정산/다중 노드/진척/ETA/중지/drain→동일 offline P2 공식 여정→P3 장애/upgrade/배포/backup/restore/RPO/RTO·
고정 전체 실행 RC다. 첫 팀 배포판은 아직 미완료다.
