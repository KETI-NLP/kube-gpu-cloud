# 사용자 추론 프로그램과 원래 GPU 실행 연결

2026-10-05 KST, v0.296, 기준 `fc3e78b`, DB schema062. 승인된 사용자 프로그램과 GPU OCI의 명령·환경·자원 의미를
같은 원래 실행에 연결한 로컬 구현이다. 장치 권한 제한만으로 승인된 프로그램을 실행했다고 판단하지 않는다.
실제 독점 할당 producer·worker/CRI 배포·GPU 전체 반환·같은 LWS 비영 정산은 여전히 미완료다.
[검증 기록](../evidence/runtime-user-program-v0296-2026-10-05.json)은 최종 시험 결과와 실제 pilot 미접촉을 구분한다.

## 기존 경로에 추가한 검사

| 경로 | 연결한 의미 | 유지하는 경계 |
| --- | --- | --- |
| contracts의 program intent digest | 원래 draft·정규화한 spec·serving options·binding·rank | 새 실행 승인이나 image unpack 증거가 아니다 |
| agent의 ServingProgram | rank별 사용자 argv·cwd·literal 환경·CPU/메모리 제한·storage mount mode | Secret 값·mount 내용·rootfs를 대신 승인하지 않는다 |
| 기존 GPUSpec과 signed bootstrap | 원래 program을 native custody와 함께 보존하고 launch 전후 검사 | 새 journal·key·allocation·회계기를 만들지 않는다 |
| 기존 중앙 permission 조회 | 두 digest를 원래 사용자 intent와 plan에 대조 | native allocation/source/deadline/fence False를 올리지 않는다 |

`ServingProgram.prepare`에는 원래 사용자 draft와 중앙 serving plan의 `options_sha256`, trusted provisioner가 고정한
runtime 환경을 명시적으로 공급한다. spec revision만으로 별도 worker argv를 승인하지 않는다. leader는 `spec.argv`,
worker는 원래 `options.worker_argv`가 있으면 그것을 사용한다. shell로 합치거나 `$()`·`$$`·빈 인수를 재해석하지 않는다.
현재 binding의 image architecture, GPU class, network profile, rank별 storage와 Secret 참조 집합을 대조한다.

runtime 환경은 PATH/HOME/LANG과 LWS leader/index/group-size로 제한한다. 사용자 literal/Secret 이름과 중복할 수 없고,
index와 size는 원래 rank/2에 일치해야 한다. OCI 환경에는 literal 값과 원래 Secret 이름 및 이 runtime 환경만 존재해야 한다.
중복 이름·추가 LD_PRELOAD·NUL·값 확장/변조를 거절한다. Secret 값은 trusted resolver가 원래 객체 UID/resourceVersion/key로
해결해야 하며, 이 검사는 임의 값을 인증하지 않는다. 실제 값은 원래 private OCI에만 있고 program record/중앙 digest 조회에는
담지 않는다. 사용자가 literal 환경에 직접 넣은 민감 값까지 자동 분류하는 기능은 아니므로 기존 Secret 참조를 사용한다.

OCI CPU는 period100000과 원래 millicore×100 quota, memory는 원래 byte limit를 정확히 요구한다. bool·미제한 quota·추가
unified 우회를 거절한다. mount는 원래 경로의 bind/nosuid/nodev와 정확한 ro/rw를 검사하되 내용/PVC/PV의 실제 현재성을
증명하지 않는다. `GPUSpec.prepare`는 원래 allocation raw SHA/identity와 GPU 수·CPU·memory도 원래 프로그램 자원과 대조한다.
그 raw가 합성 fixture이면 독립 할당 권위로 승격하지 않는다.

## 같은 이력에서의 보존과 복원

program을 포함한 GPU record는 `runtime-gpu-device-spec/v2`다. program이 없는 기존 v1 record bytes는 유지하고 자동
업그레이드하지 않는다. 새 필드를 v1에 붙이거나 v2에서 program을 빼는 것을 거절한다. 기존 signed bootstrap과 native
custody SHA가 이 record를 포함하므로 재시작 때 같은 program을 복원하며 원래 pin/key/journal을 재생성하지 않는다.
구형 reader의 v2 전방 호환성이나 v1 downgrade로 원래 custody를 회복할 수 있다고 주장하지 않는다.

중앙 조회에는 `program_intent_sha256`와 `program_options_sha256` 두 필드를 함께 넣는다. 하나만 넣거나 argv/경로/권한
bool을 추가할 수 없다. 기존 group/deployment 잠금 안에서 원래 불변 intent/plan과 대조하며, NewAdmission은 기존 현재 사용자
정책·철회·기한·generation·reservation/Credit 검사도 수행한다. Owned는 현재 운영자/프로젝트와 원래 intent를 검사하지만
철회된 사용자의 새 launch 권한을 요구하지 않는다. 조회가 grant·audit·hold·ledger를 쓰거나 commit하지 않는 경계는 동일하다.
기존 mTLS·fresh nonce·request hash 검증과 native reader의 HTTP 이후 재검사도 유지한다.

Known은 재실행하지 않는다. Dispatch 뒤 OCI 변조 검사가 실패하면 native 효과가 없더라도 Unresolved를 유지하며 파일을
되돌린다고 재시도하지 않는다. 실제 ELF 효과 뒤 Receipt 유실도 같은 원래 journal에서 재실행하지 않는다. 이력은 새 key/store
또는 다른 generation으로 덮어쓰지 않는다. Unknown 예약/Credit/slot의 timeout 해제는 추가하지 않는다.

## 검증 범위

신규 시험은 `test_runtime_program.py`, `test_runtime_program_api.py`, `test_runtime_program_transport.py`다.
exact leader/worker argv·literal 환경·resources·mount mode, rehash한 악성 OCI, options/image/rank 변조, wire 부분 필드,
실제 API auth/새 /tmp PostgreSQL의 무회계 조회·사용자 철회, loopback mTLS, 32 native 경쟁, 원래 program bootstrap 복원,
Known 무재실행·Unresolved 무재시도와 Secret 값 비보존을 검증한다. 신규53개를 포함한 최종 관련48파일의 수집/실행/통과는
1,974/1,974/1,974·1,058.64초·실패/오류/건너뜀0·경고2다. 전체321파일7,463은 수집만이며 실제 통과로 합산하지 않는다.
초기32통과/3실패/12setup 오류, 보정45통과/2setup 오류, native 보정1통과/1실패, expanded50통과/3실패와 trace-only2오류를
최종에 합산하지 않는다. sandbox/socket·mapping fixture·Unresolved 무재시도 기대·시험 assertion을 보정한 뒤 같은 최종 회귀의
terminal 결과를 읽었다. fresh 완전 offline 제품7/의존성31/module7/console26·source/wheel payload536·별도 fresh wheel-only
module6 import를 확인했다. Ruff/format9·mypy6와 SQL/lock63·원본11·동결45·capture/raw 및 기존 패키지의 네 국소 변경 외
tracked 파일 전체 보존을 대조했다. 최종 증분 pytest/새 /tmp PostgreSQL/native 잔여 process0이다.

OS/BPF/source/allocation provider는 fixture이고 sealed ELF는 호출 transport fixture다. 실제 OCI 사용자 프로그램·GPU 계산·
exclusive allocation/fence/기한/전체 context 반환의 수용이 아니다. 이번 실제 cluster/host child/unit/GPU/Secret/managed DB·
중앙 usage/release/ledger/Credit/Unknown·original source/key/outbox/Gap 변경은0이며 product v0.259/schema062는 재조회하지 않았다.

## 다음 필수 구현과 시험

P1-O3의 실제 producer/current native provider·worker/CRI factory가 이 program을 필수 공급하는 scoped 배포를 구현한다.
중앙 plan digest·verified image/rootfs 내용·Secret resolver·managed mount 내용/PVC/PV/namespace inode·원래 key/journal·
listener/peer/operator credential 목적지를 고정한다. image reference/annotation만으로 rootfs 검증을 대체하지 않는다.
기존 isolated pilot 승인과 정확한 대상·영향·rollback을 제가 직접 대조하며 동일 승인/metadata/diagnostic을 반복하지 않는다.
전역 RKE2/containerd와 기존 readOnly helper를 몰래 변경하지 않고 원래 source/Gap/Unknown을 우회하지 않는다.

이어 실제 GPU 계산·직접 우회·독립 deadline·재시작/단절/clock·전체 generation/thread/FD/context 반환과 같은 사용자 LWS의
기존 중앙 비영 정산, 지원 다중 노드, 동일 offline 설치 P2/P3·고정 전체 RC를 수용한다. v1/local fixture 통과를 이 종료 조건의
대체 증거로 사용하지 않는다. 선택 UI나 별도 회계 기능을 추가하지 않는다.
