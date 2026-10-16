# v0.690 — 원래 import→SGT→DMA와 명시적 V5 capture·복구

기준 `d32a566` / DB schema062. 실제 제품은 source `f42659a` / image684, 마지막 실제 수용은 v688이다. 이번 증분은 생산 구현과 로컬 CPU/TEST 검증이며 실제 kernel/BPF verifier·GPU·사용자 실행·중앙 정산 수용이 아니다. 첫 팀 사용 배포판은 미완료다.

## 해결하는 구현 공백

v688의 원래 V4 관측에 DMA 입력1이 미연결로 남았다. v689는 공개 `nv_register_sgt`의 원래 import 인자와 등록 output 세대를 연결했지만, 독립 SGT composite만 있었으며 DMA와 원래 signed capture/pin 복구에 연결되지 않았다. 이번은 그 전체 전향적 연결과 동일 원래 소유권의 복구를 한 프로파일로 묶는다. 과거 V4 원문에 새 SGT 이력이 있었던 것처럼 소급하지 않으며, 실제 미연결 DMA의 원인도 아직 확정하지 않는다.

## 원래 세대와 공개 경계

명시적 DMA compiler 옵션 `rm_sgt_backing`은 원래 SGT master map 하나만 추가한다. 진입 당시 system/contiguous page 또는 SGT 중 유일한 live 신원·세대만 고정하며, 성공 복귀에 같은 세대를 재검사한다. 둘 이상에 같은 신원이 나타나면 선택하지 않고 거절한다. 진입에 없던 신원은 unresolved로 남고, 그 뒤 같은 주소가 나타나도 연결하지 않는다. 진입 뒤 unregister/free/reuse/누락도 거절한다.

기존72-byte private history의 별도 kind3은 명시적 새 DMA decoder에서만 허용한다. 기존 V4 decoder/wire는 이 종류를 읽거나 채택하지 않는다. 양성 unmap과 같은 SGT 세대의 unregister, 같은 import 세대의 release를 각각 보존한다. 하나의 import/SGT가 여러 mapping을 뒷받침할 수 있으며 개수를 일대일로 제한하지 않는다. 원래 DMA 수량과 SGT page_count가 같다는 미입증 조건도 추가하지 않는다.

v689에 고정·검증한 NVIDIA580.178.04 공식 archive/file4를 재사용한다. 공개 함수 인자와 반환 output 외 private 드라이버 구조체·SGTable/page 내용은 읽지 않는다. 이 연결은 원래 공개 신원 metadata이지 exporter backing 동일성이나 firmware/pool/peer 완전성의 입증이 아니다.

## V5 grant 전 시작과 기존 경로 보존

새 프로파일은 `runtime-original-target-driver-lifecycle/v5`, resource graph는 `runtime-target-typed-resource-graph/v2`, pin은 `runtime-original-target-trace-pins/v4`다. 기본 프로파일이나 기존 V1~V4를 자동 전환하지 않는다. 기존 중앙 usage/release·원장·Credit와 journal을 그대로 사용하며 새 회계기·상태 권위·release 승인은 추가하지 않는다.

원래 composite는 SP→CP→IMPORT→SGT→DMA 순서로 시작하고 부분 실패는 실제 생성 역순으로 닫는다. public/custody 순서는 SP·CP·DMA·IMPORT·SGT로 고정한다. 같은 원래 thread/cgroup/current callback·CPU·owned map·zero-miss를 확인하고 두 전체 private snapshot을 대조한다. 관측 실패는 sticky이며 다른 actor/observer를 다시 시작하거나 재채택하지 않는다.

원래 actor의4개 port 구조를 유지하고, 기존 권한/creator lock과 journal 아래 Start→pin intent/known→Ready를 grant 전에 처리한다. V5 Ready는38개의 유일한 원래 hook을 요구한다. 동시 호출도 같은 actor를 사용하며 실패나 응답 유실은 새 grant/재시도로 바꾸지 않는다. 이전 원문의 profile을 바꾸거나 관측 종료를 연속성으로 해석하지 않는다.

기존 [physical fact producer](../../packages/agent/src/gpu_platform_agent/runtime_gpu_physical_fact.py)의 `_target_observation`은 이 관측을 추가 거절 조건으로만 사용한다. `_native`는 여전히 원래 `OriginalGPUDriverInventory.quiescent()`의 ALL-driver와 독립 end/current/fence 검사를 요구한다. RM USER-client나 새 typed metadata를 그 ALL 입력으로 바꾸는 코드·fallback은 추가하지 않았다. 따라서 실제 V5 사슬 관측 성공만으로 기존 physical fact 발행이나 중앙 정산이 가능해지는 것은 아니다. 이 권위 경로의 적격화는 다음 필수 작업으로 남는다.

## 원래115 pin과 읽기 전용 owner 상실 복구

V5 선언은115 object·39 map이며, 기존 V4의102 object·34 map 선언과 분리한다. DMA create 진입/복귀 프로그램에는 원래 SGT map, SGT create 진입/복귀에는 원래 IMPORT map 의존성이 모두 있어야 한다. 단순히 새 프로파일 이름을 붙인 기존 bytecode를 수용하지 않는다. 프로그램당 map 한계8은 새 DMA에만 허용하며 기존 V4 계약의 한계7은 유지한다.

읽기 전용 reader는 같은 서명 영수증·원래 pin/FD/object 신원에서만 history를 읽는다. 각 kernel I/O 전후 현재 권한과 object를 검사하고 live와 같은 decoder/renderer로5개 전체 snapshot을 두 번 대조한다. 원래 owner 상실 후에도 새 hook/map을 만들거나 과거 누락을 복원하지 않는다. 변경된 신원·세대·권한/이력 경쟁은 거절한다. S1/raw·pin inode를 읽기 중 변경하지 않으며 continuity/whole-target/physical/settlement 권한은 false다.

## 설치·예정 영향과 실제 실행 경계

공식 fresh-install import closure는 기존33개를 보존하고 agent/evidence의 imported-SGT 및 imported-resource-graph4개만 추가해37개다. missing/dependency/shadowed/변경 후 restart/중복·symlink·wheel SHA를 검증한다. 이번에 wheel/image/capsule을 만들거나 pilot에 배포하지 않았다.

실제 V5 전체 예정 footprint는 hook38·map39·pin115·trace FD153이며, 기존 V4보다 hook4·map5·pin13·FD17 증가한다. 별도 SGT 설치·source 재등록을 반복하지 않고 통합 프로파일로만 후보를 준비한다. 실제 시험 전 지원 build/target/current 권한·이 증가분과 기존 승인 범위를 fresh 대조한다. 개발 호스트의 TEST fixture는 실행 클러스터 권위가 아니다.

이번 실행의 원격host/cluster/GPU/운영DB·보존35DB 접근·설치·재배포·source/key/epoch·mount/RBAC/driver 변경은0이다. SQL001..062/uv.lock/원본11/동결 자료·기존 signed raw/Gap·Unknown180/예약/Credit·민감 backup은 변경하지 않는다.

## 검증 기록

[검증 기록](../evidence/original-import-sgt-dma-capture-v0690-2026-10-17.json). 관련32파일 **1925 수집/1925 실행/1925 통과·신규175**다. core1799/V5 capture16/V4 pin9/legacy capture101의 겹치지 않는4 shard에서 실패/오류/skip0·경고 각2회(총8회)·collection/JUnit exact다. 새3시험 파일147개와 기존 import matrix 증가28개를 구분한다. 이번에 추가 선택한 기존 설치4파일199개는 신규 작성 시험 수가 아니다. 예비 실행·직전 소스 통과는 이 수치에 합산하지 않는다.

최초 core 통과 뒤 TEST 부정 시험6개가 앞선 page 조건에서 거절되는 점을 발견해 유효한 page·양성 constructor 대조를 넣었다. 이어 기존 V3 설치 시험의33개 상수 실패를 재현하고 현재37개 계약으로 보정했다. 생산 변경 없이 TEST2만 보정하고 설치4파일199개를 포함한 최종 core1799를 새로 수집/실행/통과시켰다. 이전 core1600 실행들과 예비 실패는 최종에 합산하지 않는다. 최초 global source guard는 이 의도적 TEST 변경을 감지해 거절했으며 그 묶음 전체를 byte-identical 최신 결과라고 쓰지 않는다. 최종 core의 source1697 전후SHA는 같고, 다른 integration126이 실행한 생산 및 시험 모듈을 포함한 나머지1695는 SHA 불변이다. 최초/중간/최종 manifest·개별 collection/JUnit·보정 기록을 함께 보존한다. 기준1692 중 변경16/불변1676·새5파일이다.

기존 V4 resource12와 v689 SGT4 bytecode를 기준 d32a566에서 독립 생성해 바이트 일치를 확인했고 회귀에 고정 SHA를 포함했다. 기존 증거38개·공식 vendor5개 SHA와 SQL/lock/보존 자료·비밀 패턴을 검토했다. 원본268요구/11문서 hash·OpenAPI·CRI proto·Ruff lint/format·diff 공백/보호 경로 검사도 통과했다. 전체 프로젝트 수집/실행0이며 RC 소스 고정 후 전수 실행한다.

## 다음 구현·시험 — P1-O3/R2

이 통합 V5의 관련 회귀와 검토를 완료한 고정 source로 공식 후보·전체 ARM offline capsule을 준비한다. 같은 승인 범위에서 새 불변 설치의 import37과 원래 actual capture/pin115/owner 상실·양성 세대 사슬을 검증하고, 현재 DMA 입력1의 출처를 원래 관측으로 판별한다. 완료한 OS/펌웨어 업그레이드나 독립 SGT 재배포를 반복하지 않는다.

그 다음 exporter-peer/preexisting/pool/deferred/firmware 완전성·원래 current/end/fence/전체 host FD-VMA를 적격화한다. 같은 실제 사용자 GPU/S1/raw/archive/headACK→기존 중앙 비영 usage/원장/Credit·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수를 수용한다. 부분 graph·균형 counter·Pod 종료·누락·합성 fixture를 반환 권위로 승격하거나 oldGap/Unknown을 소급 해제하지 않는다.
