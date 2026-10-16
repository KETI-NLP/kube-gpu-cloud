# v0.674 — 원래 세대 capture·pin 소유권·읽기 전용 복구

기준 `0a54115` / 개발 v0.674 / schema062. 실제 제품은 source7b63306/image657 그대로다.
[최종 LOCAL·실제 증거](../evidence/original-generation-capture-recovery-v0674-2026-10-16.json). 첫 팀 배포판은 미완료다.

## 기존 경로에 연결하는 계약

[v673 보정](rm-positive-free-correction-v0673.md)의 단일 word CAS·write-once identity·단조 stage를
기존 OriginalTargetDriverLifecycle에 명시적 `runtime-original-target-driver-lifecycle/v3`로 연결했다.
기존 V1/V2 원문을 재라벨하지 않는다. 같은 root RM624 후보4hook과 V2 UVM release6hook을
유지하고 OS4/RW4hook의 pointer-free `RM_generations` snapshot을 보충한다. 기존 generator·
generation/retirement/error program source SHA 불변으로 기존56 bytecode를 보존한다.

원래 signed S1의 Start→PinIntent→완전 Pins→Ready(hash)→기존 attempt/claim/grant/Open 순서를
재사용한다. 새 event kind/key/source/API/SQL/회계기·회수 issuer는 없다. 설치 profile 선택을
V1으로 암묵 축소하지 않고 V3로 전달한다. actor는 같은 원래 thread 하나에서 세 trace를 보유하고
고정 state/coverage/close만 처리한다. 현재 권한·journal·creator lock은 caller에 남으며,
각 pin I/O의 현재 권한 rendezvous도 caller에서 수행한다. dead actor 재시작/새 빈 map 채택0이다.

세대 snapshot은 closed shape·exact 정수0..1024·OS/RW 생성과 파괴·일반/typed free 합계·
보존 주소/이전 세대·pending 관계를 검증한다. 과거 누계는 단조 증가, pending은 새 생성 또는
양성 완료에 따라 변할 수 있다. RM/UVM의 기존 close 조건은 유지하고 V3의 미종료 세대를
완료로 표기하지 않는다. 관측 metadata pending0은 물리 반환의 충분조건이 아니고, 지원 대상
전체성 검증이나 기존 independent end/fence/완전 host FD-VMA/중앙 현재 심사를 대체하지 않는다.
이는 opt-in 원래 target 관측 경로이며 전체 host heap0이라는 새 제품 반환 gate가 아니다.

## pin 소유권과 복구

새 declaration/receipt는 `runtime-original-target-trace-pins/v2`이며, 기존 pin-v1은 그대로다.

| 원래 소유자 | 보존 객체 | map 계약 |
| --- | --- | --- |
| RM624 | 11 | 기존 state/threads/objects + program/link8 |
| UVM release | 15 | 기존 state88/threads/objects + program/link12 |
| OS 세대 | 15 | state64, thread64×32, master1024×8, counter1×8, history1025×24, RW-thread64×32, errors64×24 + program/link8 |
| RW typed | 9 | 자기 state64 + program/link8; OS map은 빌려 쓰며 중복 소유/중복 pin하지 않음 |

총50객체(map14/program18/link18), 원래 perf FD18 포함 **68 trace FD/18hook**이다.
program info capacity7은 OS/RW에만 사용하고 기존 capacity3은 보존한다. 과도/부분 map 목록,
role/ID alias·외부 map·잘못된 layout·miss·다른 program/link는 거절한다.

live sampler와 복구 reader는 같은 history 검증 함수를 사용한다. 각 원래 token row의 type/stage,
주소 재사용 전 과거 양성 종료, 최신 master stamp, OS/RW 합계와 전후 안정성을 확인한다.
map lookup1/get-next-key4/info15만 사용하며 map은 기존 BPF_F_RDONLY로 연다. 각 I/O 전후
원래 inode/FD/object/boot/cgroup·현재 중앙 Owned 권한을 확인한다. private 주소는 내부 대조에만
쓰고 signed snapshot/CLI/공개 증거에 넣지 않는다. 원래 키·binary·bundle을 재구성하지 않는다.

원래 S1/bootstrap·독점 writer lock을 쓰는 공식 `RuntimeTargetCaptureRecovery`는 기존 sample에
새 pointer-free snapshot을 전달한다. 재시작 reader도 같은 receipt/원문만 읽고 DB bytes/pins를
수정하지 않는다. permission/current·history/identity/master 누락·불일치·경쟁은 거절한다.
복구 출력의 continuity/all-target/physical/fence/execution/accounting 권위는 계속 false다.
예정된 종료로 알려진 pin을 정리한 것과 불의의 owner 상실을 증명한 것은 구분한다.

## 실제 Spark 수용과 실패 원문

현재 user-25cp2·cluster/namespace UID·Spark UID/boot·기존 toolkit helper UID/DS·Ready·exec
권한과 원래 v654 boot-scoped mount receipt를 대조했다. 같은 승인 system namespace의 임시
Pod1/root/hostPID·SYS_CHROOT/SYS_PTRACE/SYS_ADMIN·AppArmor Unconfined·seccomp RuntimeDefault,
RO host root·RW platform-parent만 사용했다. token 자동 mount/hostNetwork/privileged는 false다.
새 RBAC·host mount·드라이버·OS·제품 배포·GPU 예약·DB 변경0이다.

실제 V3 actor가 원래 50객체를 pin한 뒤 전체 FD/thread owner가 `os._exit(0)`으로 종료했고
원래 pidfd가 exit를 확인했다. **그 뒤** 기존 helper의 같은 원래 target cgroup에서 자기 RM3/
빈 UVM2를 생성·종료했다. 새 원래 receipt reader는 처음 OS0/RW0에서 OS63/63·RW3/3으로
증가한 양성 생성/free를 읽었다. 일반 free60/typed free3·주소37/이전 세대26·오류/미종료0,
RM3/3·UVM2/2/retired2·miss0이다. 종료/부재만으로 완료를 추정하지 않는다.

명시적 자기 planned stop으로 알려진 pin50을 정리하고 열린 복구 FD도 닫았다. 임시 Pod는
원래 UID `fffd7f98-2259-45e5-ba44-68287f1a618e` 조건으로 삭제했다. 원래 bpffs mount와 원문은
보존한다. 기존 RO helper에서 원래 mount/inode 보존과 정확한 자기 original/quarantine100 이름
부재도 재확인했다. 이 시험은 실제 kernel actor/pin/owner 수명 수용이지 실제 사용자 signed S1·GPU 계산·
지원 target 전체 graph·물리 반환/fence·중앙 비영 정산 수용은 아니다.

첫 actual wrapper는 제품657에 없는 overlay 의존 module을 빠뜨려 BPF 시작 전 import 단계에서
terminal1이었다. declaration/pin/claim이 생기지 않은 원문을 보존하고 의존성을 포함한 별도
trial2의 terminal0만 수용했다. timeout 재시작/부분 pin 채택은 없다. 사후 GET script의 개발674
대비 제품657 SHA 오비교와 로컬 결과명 충돌도 실패 원문을 보존했다. 기대 hash를 고정 제품
source7b63306·v658 수용 증거로 대조하고 새 이름으로 GET-only 재확인했다. 실제 제품을 최신
개발 소스라고 표시하지 않는다. 예비 로컬 시험/중간 오류/명시적 취소도 최종 통과 수에 합산하지 않는다.

## 최종 시험·사후 상태·다음

관련43파일 **2646 수집/2646 실행/2646 통과·신규51**·경고 총16회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1675 전후SHA 일치/기존1655 불변·전체0다.
실제 signed S1/lock/actor·멱등성/동시 호출/Ready 응답 유실/원래 close pending 유지·pin 단일
소유권/closed shape·keyless 복구/현재 권한 철회·master/history 손상/경쟁/주소 비출력·UAPI
map capacity와 기존 V1/V2/전체 관련 회귀를 포함한다. kernel/중앙 긍정은 LOCAL TEST이며,
위 actual trial과 섞지 않는다. RC source 고정 뒤 전체 프로젝트 회귀는 아직 남는다.

개발 호스트에서 공식 시험 명령은 `python -B -m pytest -q tests/test_runtime_target_driver_generation.py
tests/test_runtime_target_generation_pins.py tests/test_runtime_generation_snapshot.py`와 증거의 관련
전체 파일 목록이다. host-context/root/socket fixture는 동일 승인 환경에서 실행하고 sandbox
부족을 제품 guard 완화로 우회하지 않는다. 실제 명령을 개발 호스트/다른 노드에서 복사 실행하지 않는다.

사후 같은 설치 Ready4/restart0·제품 runtime15 SHA·공식 사용자 TLS GET·원래 Secret/PVC/DB UID/
node boot/helper·Unknown180µC/Credit 차단/예약active·meter source0/report없음/releasefalse를
확인했다. 보존35DB/운영 SQL 접촉0·SQL001..062/uv.lock/원본11/동결45/역사적 signed 원문/
민감 dump/oldGap 보존이다. 원문과 credentials는 private /tmp만, 공개/commit하지 않는다.

다음 **P1-O3/R2:** V3의 새 import closure를 포함한 후보 공급·실행 profile을 검증하고, 지원 target의 shared/import/export/preexisting/pool/deferred 전체 경계와 원래 S1/current/end/fence/완전 host FD-VMA를 연결해 실제 공식 사용자 GPU/raw/archive/headACK→기존 중앙 비영 정산을 수용한다. 제품657 재공급·단순 자기 귀속/owner 실험 반복·부분 ALL fallback·host-heap-zero 새 gate·oldGap/Unknown 소급 해제0이다. 이어 실제 다중노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 여정/복구→P3 장애/복구/runbook/RC·고정 source 전수다.
