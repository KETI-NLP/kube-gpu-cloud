# v0.689 — 원래 DMA-BUF import→SGT 등록 세대 연결

기준 `b25aa16` / schema062. 실제 제품은 source `f42659a` / image684이고 마지막 실제 관측·정리 수용은 v688이다. 이번은 생산 코드의 독립 로컬 구현이며 클러스터 배포/실제 GPU 시험이 아니다. 첫 팀 배포판은 미완료다.

## 실제 기록과 확인된 구현 공백

v688의 원래 V4 관측은 마지막 자기 참조 종료 뒤 page1/DMA2/import1의 양성 해제를 기록했지만 DMA 입력1은 미연결로 남았다. 그 기록에는 해당 private backing의 원래 등록 수명 연결이 없으므로 importer가 원인이라고 확정하거나 과거 값을 재해석할 수 없다.

고정 NVIDIA580.178.04 공식 아카이브의 SHA와 `nv.c`/`nv-dma.c`/`nv-dmabuf.c`/`osmemdesc.c` 네 파일의 원문 바이트 일치를 검증했다. 공개 소스는 다음 경계를 보여준다.

1. `nv_dma_import_from_fd`의 import 신원은 DMA-BUF 참조다.
2. `_createMemdescFromDmaBufSgtHelper`가 `nv_register_sgt`에 그 import 신원과 SGT를 전달하고 새 `nv_alloc_t`를 output으로 받는다.
3. `nv_dma_map_alloc`의 입력은 그 할당 신원일 수 있어, system/contiguous page 신원과 직접 같다고 가정할 수 없다.
4. `nv_unregister_sgt`가 등록 수명을 끝내고, 별도 `nv_dma_release_dma_buf`가 import 참조를 해제한다. 등록 해제와 exporter/물리 반환은 같은 사건이 아니다.

근거: [공개 등록·해제 구현](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/kernel-open/nvidia/nv.c), [DMA map 경계](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/kernel-open/nvidia/nv-dma.c), [등록 호출·import 해제 순서](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/src/nvidia/arch/nvalloc/unix/src/osmemdesc.c). 이는 소스 수준 근거이며 v688 실제 미연결 DMA의 원인 입증은 아니다.

## 구현 계약

기존 compiler·원래 map/CAS/history·현재 권한 callback·FD 정리를 재사용하는 명시적 `rm_imported_sgt` 모드를 추가했다. 공개 `nv_register_sgt`의 인자5 output slot, 인자7 import 신원, 인자1 nv_state 신원과 인자3 page_count만 사용한다. output slot 외 NVIDIA private 구조체나 SGT/page 배열을 역참조하지 않는다. ARM64 공개 인자 ABI를 전제로 하며 다른 GPU/build/architecture 지원을 새로 선언하지 않는다.

등록 진입 시 원래 import master의 live stamp를 고정하고, 성공 복귀 때 같은 stamp를 다시 검사한다. 진입 때 없거나 이미 종료 중/종료된 import는 unresolved로 남긴다. 늦게 나타난 같은 주소를 연결하지 않으며, 진입 뒤 free/reuse/누락은 오류로 거절한다. GEM 등 import 신원이 없는 등록도 양성 DMA-BUF 연결로 바꾸지 않는다.

여기서 연결하는 것은 공개 import 신원 인자와 등록 output의 원래 세대다. import가 반환한 SGT 내용·page 배열이나 exporter의 실제 backing 동일성을 증명하지 않는다. 공개 인자 연결과 전체 자원 완전성을 구분하며, 그러한 미입증 범위를 양성 반환/정산으로 올리지 않는다.

원래 등록 신원·세대는 기존72-byte private history에 write-once로 보존한다. 등록 해제는 인자4의 원래 신원과 인자1 nv_state를 대조하고 같은 세대의 CAS와 양성 함수 복귀를 모두 요구한다. live/free-inflight 재사용·CAS loser·늦은 해제는 기존 성공 세대를 덮어쓰거나 실패 행을 지우지 않는다. 다른 스레드에서의 원래 해제는 허용하지만 새 관측의 preexisting 채택은 허용하지 않는다.

새 `RMImportedSGTGraphTrace`는 import 관측→SGT 관측 순서의 독립 composite다. 원래 owner/current/cgroup/CPU·map 신원·8 hook의 zero-miss와 두 전체 history의 안정성을 검사하고 실패는 sticky다. 부분 부착은 원래 FD를 역순 정리하고, 성공 후 관측 실패는 명시적 close 전까지 소유권을 보존한다. 재기동·다른 owner 채택으로 복구하지 않는다.

새 wire는 raw 주소/stamp/FD를 내보내지 않고 두 자원의 보존 세대·양성 해제·전향적 연결·미확인 개수만 내보낸다. 하나의 import가 여러 등록을 가질 수 있다. whole-target/physical-release/settlement는 항상 false이며 새 중앙 회계·release 경로는 없다. 기존4자원 V4 wire와 기본/이전 bytecode는 그대로 유지한다.

코드: [닫힌 native 모드](../../packages/agent/src/gpu_platform_agent/runtime_target_driver_trace.py), [세대 프로그램](../../packages/agent/src/gpu_platform_agent/runtime_rm_resource_program.py), [원래 history decoder](../../packages/agent/src/gpu_platform_agent/runtime_rm_resource_history.py), [공개 metadata 계약](../../packages/evidence/src/gpu_platform_evidence/runtime_rm_imported_sgt.py), [composite와 renderer](../../packages/agent/src/gpu_platform_agent/runtime_rm_imported_sgt.py). [시험](../../tests/test_runtime_rm_imported_sgt.py)은 CPU/TEST 포트이며 실제 BPF verifier·드라이버·GPU 증거가 아니다.

## 영향·수용 경계

이번 실행 클러스터/원격host/GPU/운영DB/보존35DB 접촉·설치·재배포·새 source/key/epoch·mount/RBAC/driver 변경0이다. 기존 pilot·Unknown180/예약/Credit·oldGap에 쓰기0이다. SQL001..062/uv.lock/원본11/동결 자료와 역사적 signed raw/native/dump를 보존한다. 실제 제품의 import 목록은 아직 기존33개이며 새 모듈을 실제 설치에서 수용했다고 주장하지 않는다.

이 독립 composite를 실제 시작할 경우의 예정 footprint는 공개 hook8개·map10개·소유 FD34개다. 기존 V4에 붙인 상태가 아니며 그34개 hook/102pin 영수증에 새 SGT 이력이 있다고 소급 해석할 수 없다. 실제 통합 전 새로운 명시적 capture/pin profile과 원래 grant 전 시작 순서, 현재 build/target/권한·추가 hook/FD 영향을 기존 승인 범위와 대조해야 한다. 완료한 OS/firmware/capsule 설치를 반복하지 않는다.

## 실제 로컬 검증과 소스 구분

[검증 기록](../evidence/original-import-sgt-registration-v0689-2026-10-17.json). 관련23파일 **1501 수집/1501 실행/1501 통과·신규137**이며 실패/오류/skip0·경고2·collection/JUnit node ID exact다. JUnit1776.013초, pytest1776.42초이며 전체 프로젝트 수집/실행0이다. 72-byte 원래 map·공개 인자 ABI·성공/실패 복귀·동일 주소 재사용/늦은 해제·진입/복귀 사이 import 세대 변경·CAS loser·기존 preexisting/restart 거절·30개 native partial 단계·zero-miss/FD/current scope·stable history/sticky 실패를 CPU/TEST 포트로 검증했다. 실제 BPF verifier/attach·GPU 검증은 아니다.

이 실행 당시 source1692는 전후 SHA가 일치했다. 그 뒤 새 TEST 파일의 서식만 정리했으며, 정리 전후 AST SHA 동일·나머지1691파일 SHA 불변을 확인하고 서식 고정된 새 TEST를 **137 수집/137 실행/137 통과**로 별도 재검증했다(경고2·실패/오류/skip0). 최신1692 SHA manifest와 최초1501 실행의 SHA manifest는 서로 다른 이름으로 보존한다. 두 실행을1638 통과로 합산하거나 최초 TEST 원문을 최신 원문과 byte-identical이라고 쓰지 않는다. 생산 구현은 두 실행 사이 바뀌지 않았다. 예비105/460 통과도 최종 수치에 합산하지 않는다.

기준점의 기존1689 중 변경은 생산5파일이며 기존1684파일은 SHA 그대로다. 생산2파일과 TEST1파일을 새로 추가했다. 기존 V4 resource12개 bytecode를 기준 `b25aa16`에서 독립 생성한 SHA와 대조했고, 기존 기본/세대·retirement·S1/원래 pin·복구 회귀도 실행했다. 새 모드를 실제 V4 영수증이나 중앙 반환 경로에 설치/수용한 결과는 아니다.

설계268행/원본11 hash·OpenAPI·CRI proto·Ruff lint/format·diff 공백·보호 경로 불변 검사7개도 통과했다. 직전 v688의 비공개 증거106개 SHA를 재검증했고 변경18파일의 비밀 패턴 검사는 clear다. 마지막 독립 readback에서도 최신1692 SHA·유일한 TEST 서식 차이·AST 동등·나머지1691 SHA를 다시 확인했다.

## 다음 구현·시험 — P1-O3/R2

원래 import→SGT→DMA의 전체 전향적 사슬을 구현한다. SGT master를 DMA 진입의 별도 backing 종류로 묶어 map 복귀 때 같은 세대를 재검사하고, 기존 page 연결과 모호한 신원·해제/재사용 경쟁을 거절한다. 새 명시적 capture/actor/pin/RO-owner-loss profile에 연결하고 실패/부분 pin/응답 유실/재시작을 검증한 뒤 같은 지원 build의 실제 원래 관측으로 DMA 입력1의 출처를 판별한다. 이 독립 구현만 먼저 재포장·재배포하지 않는다.

그 다음 exporter-peer/preexisting/pool/deferred/firmware 완전성과 원래 current/end/fence/전체 host FD-VMA를 적격화한다. 같은 실제 user GPU/raw/archive/headACK→기존 중앙 비영 usage/원장/Credit·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수를 수용한다. 부분 관측의 반환 권위 승격·oldGap/Unknown 소급 해제0이다.
