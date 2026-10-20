# v0.802 — NVOS02 OS descriptor 요청 경로와 DMA-BUF import 의무 분리

기준 `fae15d9`/v0.801/schema062. P1-O3/R2-A의 실제 import 완전성 불일치를 보정한다. [봉인 검증](../evidence/nvos02-os-descriptor-routing-2026-10-20.json). 새 관측기/권한/회계기 없이 기존 Raw의 공개 ABI를 정확히 해석하는 변경이다.

## 공개 ABI 근거

검증한 NVIDIA 580.178.04 archive는 `f30d4c20feda9f570a69084573a72423067e1e2d46c50ca58c391664872a9e01`이다. `nvos.h`, `cl0071.h`, Unix wrapper/`escape.c`, `nv-dmabuf.c`, `os-mlock.c`, `os_desc_mem.c`의7개 파일을 archive 내부 byte와 대조했다. 실제 kernel module/boot/기존 profile도 효과 전에 재확인했다. 사적 검증 root의 `vendor-source-result.json`이 경로·해시와 분기 근거를 결속한다.

`NV_ESC_RM_ALLOC_MEMORY(0x27)`·56byte wrapper·`NV01_MEMORY_SYSTEM_OS_DESCRIPTOR(0x71)`의 Unix 분기는 `RmAllocOsDescriptor → RmCreateOsDescriptor`로 들어가 virtual-address descriptor를 등록한다. 사용자 페이지 잠금 또는 IO-memory fallback이 있으며 클래스만으로 어느 backing인지 결정할 수 없다. wrapper FD는 이 함수에 전달되지 않는다. FD를 mmap-context에 사용하는 것은 별도의 비0x71/system-memory 분기다. `nv_dma_import_dma_buf`는 실제 dma-buf 객체를 받는 별도의 경로다.

따라서 모든 성공0x71 호출에 DMA-BUF import callback을 요구하던 기존 완전성 조건은 이 정확한 요청 ABI에 맞지 않는다. FD 부재를 근거로 경로를 결정하지 않으며 포인터 내용을 읽거나 FD를 열어 사후 동일시하지 않는다.

## 닫힌 분류와 보존 경계

기존 명시 task-page lane에서만 같은 원래 native/descriptor를 해석한다. 성공한 kind4·command0x27·56byte·진입/반환 클래스0x71과 동일 descriptor의 metadata/flags를 요구한다. PCI location, NO_MAP, UNCACHED/CACHED/WRITE_BACK의 공개 성공 조건도 확인한다. 이 알려진 경로의 모순은 `rm-os-descriptor-route` Gap이며 다른 import로 자동 fallback하지 않는다. 다른 ABI/클래스의 기존 import 완전성 검사는 유지한다.

`RoutedInventory.os_descriptors`에는 **가상 주소 등록 요청**과 원래 invocation을 보존한다. 객체 참조 세대는 이미 확립된 경우만 재사용하고, 그렇지 않으면 `reference_generation=None`·`reference-not-established`를 남긴다. 요청 라우팅을 분류할 수 있다는 사실과 실제 소유권이 확립됐다는 사실을 혼동하지 않는다.

각 route는 pointer 존재/wrapper-FD 상태만 보이며 `pinned-pages-or-IO-fallback-unresolved`, backing 신원/반환/deferred 미해결 사유와 기존 descriptor 미해결 이력을 유지한다. 숫자 포인터·FD 신원, 새 참조 세대·할당·소유권·fence·정산 권위는 만들지 않는다. 모든 physical/accounting/whole-GPU flag는 false다. 기존 task/native 페이지와 backing의 CAS·원래 세대·현재성도 그대로다.

기본/옛 profile은 기존 import 검사를 그대로 적용한다. task-page의 Raw frame/mode/서명/전송 한도도 바꾸지 않는다. 보정된 순수 decoder로 과거 Raw를 재생할 수 있어도 **원래 S1의 닫힌 Gap·cleanup·서명 이력은 그대로**다. 새 구현이 과거 source 누락을 소급 증명하거나 같은 Gap을 새 genesis로 열지 못하도록 시험한다.

## 실제와 LOCAL 수용 수준

과거 v801 Raw의 순수 로컬 재생과 새 source의 실제 CUDA 실행은 분리했다. 새 실행의 기존31 hook/56 map/152FD·map-value761728byte(커널 부가 메모리 제외)·22frame255440byte 그대로다. 같은 승인 Spark/helper·자기 cgroup2GiB/64PID·UID65532/cap5종0 자식·CUDA25(0:22/예상600:3)/16KiB 범위다.

새 실제 실행은 native404/error0·원래 task4/initiator `[0,1,1,1]`·같은 원래 task1에 연결된404 native 호출과 system44/contiguous45/DMA109, 관측 세대 모두phase27·probe miss0을 확인했다. 전체 **typed 관측 구성요소 decoder**가 통과했고 virtual-request18개/import0개가 구분됐다. task 출처23개와 DMA의 preexisting/unobserved backing20개는 미해결 사실을 유지한다. opaque63은 CUDA 실패63건이 아니다.

원래 user pidfd를 GPU 이전부터 보유해 양성 종료/exit0 뒤 seal/sample→private file/dir fsync ACK→해석했으며 자기 FD/cgroup/controller/sibling과 빈 자기 group을 정리했다. **private ACK는 제품 source/S1·중앙 head/ACK가 아니고 phase27/종료는 물리 반환이 아니다.** 원래 user 종료 증거의 제품 S1 결속은 아직 미완료다. LOCAL S1/SQLite 및 새 `/tmp` PG/API/archive/head/ACK 시험의 native byte는 synthetic fixture다.

실제18개 route의 참조 세대는 모두None이며 native 소유권 재생은 client/reference0이다. 성공한 두 root 호출(sequence1,4·command0x2b/48byte/kind2)의 클래스0→0x41와 생성 handle 출력 변경을 기존 재생기가 입력 변경으로 처리했다. 공개 Unix `escape.c`는 root 클래스0/1/0x41의 userspace 요청을0x41로 정규화한다. 현재 결과는 changed-input2/uncertain-client339/opaque-or-failed63을 보존하며, 이번 증분은 이 거절을 제거하지 않는다. **typed 데이터 해석 통과는 client/전체 GPU 신원·독립 allocation/end/fence 수용이 아니다.**

최종 관련 시험의 수집·실행·통과 수, source 해시·shard별 경고/시간, 빌드·보존 결과는 봉인 검증 기록을 따른다. 준비37통과/2실패 두 회와39·51건은 최종 합계에 가산하지 않는다. 초기 TEST native ABI/용량 fixture와 새 route의 불필요한 참조-확립 조건을 보정했으며 기존 production guard를 완화해 시험을 통과시키지 않았다.

## 다음 필수 개발·시험

다음 P1-O3/R2-A는 **정확한 공개 root 클래스 정규화와 생성 handle INOUT 계약**을 원래 native 소유권 재생에 반영하는 것이다. 임의 클래스/부모/입력 변경·중첩/경쟁·재사용·실패/opaque를 용서하지 않고, root 생성·원래 참조/duplicate/free와 동일 Raw/S1·재시작/현재성을 시험한다. 다음은 원래 user cut/각 task 출처 자원 구간·원래 pidfd 양성 종료/종료 후 Raw의 동일 제품 S1 결속이다.

이어 독립 allocation/end/fence·전체 FD/VMA/위임·deferred/GSP·whole factory/live source/S1 → 같은 사용자 GPU/LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 offline/TLS/분리 DB 역할/API/CLI/worker/복구 → 고정P3 운영/배포/복구/RC·안정 source 전체 회귀다. DB35·기존 Unknown/Credit/slot·SQL001..062/lock/원본11/동결45·옛 서명 원문과 기존 설치/제품6을 보존한다. 선택 확대나 새 project/source 우회 없이 **첫 팀 사용 배포판은 미완료**다.
