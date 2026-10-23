# 원래 VMA open/close 세대와 주소 재사용 관측

후속 현재: [같은 native seal·Raw COMMIT 통합](original-vma-custody-integration.md)·[검증](../evidence/original-vma-custody-integration-2026-10-23.json)에서 명시35frame/54link 프로파일·원래 사용자 뷰·기존 API/archive/ACK를 연결하고 고유408을 수용했다(주408+보강API2 원시410). 아래 로컬 callback 구현은 이력이며 다음은 실제 loader/verifier/최소 표본 적격성이다. 실제 물리/회계·첫 배포판 수용은 남는다.

2026-10-23 KST · 기준 `6fc5323` · v0.829 후속 · schema064. [검증](../evidence/original-vma-callback-generations-2026-10-23.json).

P1-O3/R2의 [초기 mmap](original-vma-mmap-attempts.md)에 공개 VMA open/close paired 바이트코드·원래 객체 판독과 닫힌 주소의 새 세대 게시를 로컬 구현했다. **실제 loader/attach·VMA 표본·전체 FD/VMA/backing·물리 반환/fence·실제 GPU 정산 수용은 아니다. 첫 배포판은 미완료다.** 직전 실제 ABI 코드 검증을 반복하지 않았고 이번 실제 cluster 작업은0이다.

## 원래 신원·세대·관측의 경계

[callback 프로그램](../../packages/agent/src/gpu_platform_agent/rm_vma_callback_program.py)은 고정 공개 함수 `nvidia_vma_open`·`nvidia_vma_release`의 진입/반환을 생성한다. 기존 `_BoundImportProgram`의 native scope/config/armed·active admission/seal·sticky Gap를 사용한다. 원래 관측한 live NVFP의 전체 file ordinal+phase와 held file pointer에 결속하며, VMA의 public file/mm/ops/private와 file.private_data만 읽는다. private driver 객체를 역참조하거나 numeric FD/PID로 소급 채택하지 않는다. 작업자는 paired thread frame의 키일 뿐 소유권 신원이 아니다. 외부 작업자의 알려진 file 사용도 관측하며 사용자 task로 전환하지 않는다.

open은 **새로 관측한 open 자체의 세대**이지 최초 mmap이나 부모/backing 증명이 아니다. 같은 private pointer·mm·file을 공유하더라도 부모를 추정하거나 다른 VMA를 합치지 않는다. 원래 mmap ordinal과 open ordinal은 private stamp의 별도 namespace, safe 행의 origin kind0/1로 분리한다. private NULL/ops NULL도 미확인 flag로 보존하며 peer_io/NUMA 분기의 allocation 소유권을 선언하지 않는다.

close는 진입 전에 알려진 mapping의 public 신원을 먼저 대조한다. file이 바뀌었거나 알려진 mapping의 NVFP가 사라졌으면 다른 file로 무시하지 않고 Gap이다. 바뀐 file pointer를 따라 읽기 전에 원래 VMA를 확인한다. 선택한 전체 mapping stamp를3→7로 CAS해 원래 세대를 고정하고, 반환은 저장한 그 stamp만7→27로 CAS한다. close 뒤 VMA/private 객체가 파괴될 수 있으므로 **반환 때 VMA를 다시 읽지 않는다.** 그 사이 원래 file의 final-free/주소 재사용이 있어도 새 NVFP/file 세대로 반환을 바꾸지 않는다.

관측하지 않았거나 이미 퇴역한 mapping의 close는 origin kind2/ordinal0의 독립 미결속 paired 관측이다. mapping을 만들거나 늦은 부모를 채택하지 않는다. 그 진입 뒤 같은 주소에 새 mapping이 생겨도 기존 미결속 close 반환으로 새 mapping을 닫지 않는다. 관측 누락·재시작 뒤 frame 없는 반환과 다른 작업자의 반환은 새 세대나 완료를 만들지 않으며 원래 pending을 보존한다.

open 진입은 phase1 예약, 정상 반환 관측은3이다. 이미 live/in-flight인 주소에 중복 open/close를 합치지 않고 Gap으로 남긴다. 앞선 close 반환 stamp27이 있는 주소만 새 세대로 재사용한다. 전체 old stamp CAS→새 ordinal+phase1 예약→신원 필드 설치→반환의 동일 stamp CAS 게시 순서다. timeout·file cleanup만으로 재사용을 허용하지 않는다. [초기 mmap 프로그램](../../packages/agent/src/gpu_platform_agent/rm_vma_mmap_program.py)도 같은 예약/CAS 방식으로 퇴역 슬롯을 새 mmap ordinal에 게시한다. mmap과 open이 경쟁하면 먼저 예약한 세대를 덮어쓰지 않는다. append-only mmap/callback 행은 재사용해도 원래 내용을 보존한다.

여기서27은 **해당 public close callback 반환 관측**일 뿐 전체 FD/VMA가 사라졌다는 뜻이 아니다. GPU 물리 반환·backing 부재·GSP completion·재진입 fence나 Credit 해제 조건으로 사용하지 않는다. open 부모와 독립 allocation/backing, 외부 alias/위임, kernel의 다른 VMA 수명과 지연 해제는 계속 미확인이다.

## 안전 행·원래 객체 판독

private mapping map64byte는 초기 mmap과 공유한다. 추가 thread frame88byte·counter32byte·safe row32byte는 bounded64이고, 한도/map/read/delete/CAS/current 실패는 같은 native Gap에 남는다. callback 세대/clock을 eviction·절삭하거나 실패를 정상 종료로 바꾸지 않는다. disarm 뒤 반환은 원래 pending을 완료시키지 않는다.

safe 행8개 u32는 original-file ordinal, paired phase1/3, entry/return clock, open/close kind1/2, origin kind0/1/2, origin ordinal, unresolved/null flags다. 포인터는 private map에만 남는다. 모든 행에 unresolved bit1, private NULL bit2, ops NULL bit4를 사용한다. 관측 entry와 return을 나누며 void 반환을 firmware/int 상태로 해석하지 않는다.

[판독기](../../packages/agent/src/gpu_platform_agent/rm_vma_callback_decode.py)는 앞뒤 counter 동등·count/clock/pending/returns·닫힌 phase/kind/origin/flags·tail0·고유 연속 clock·현재성 전후를 검증한다. 원래 mmap `Inventory`와 동일 `PrivateFile`/`Attempt` 객체를 유지한다. mmap close는 성공한 원래 mmap 객체만 선택하며, open close는 이미 반환한 앞선 원래 open 객체만 선택한다. close가 자신/미래/pending open을 선택하거나 동일 origin에 두 번 붙으면 거절한다. NULL flags와 원래 file 객체도 일치해야 한다. open 관측 자체에는 원래 mmap 부모를 붙이지 않는다.

미결속 close·미관측 close entry·미반환 callback·부모/backing 부재를 결과에 명시한다. frozen 결과의 clone-parent/backing/전체 FD-VMA/physical/accounting flags는 생성자로 true를 주입할 수 없다. 이 tables 함수 자체는 COMMIT 출처 인증기가 아니다. 향후 capture가 같은 native seal·현재 holder와 원래 decoded file/mmap 객체를 공급해야 한다.

loader/capture/새 wire mode/source/API/SQL·중앙 usage/release/원장/Credit에는 변경0이다. 기존 signed Raw/Gap을 덮어쓰거나 새 source로 과거 누락을 소급 증명하지 않는다.

## 실제 실행한 시험과 보정 기록

고정 source4068파일의 관련25개 전체 TEST 파일 **921수집/921실행/921통과**(신규111/기존810)·2763phase·JUnit148.823초·실패/오류/skip0·기존 Starlette 경고2·원래 pytest/driver exit0이다. source 전후 동일·DB 시험/새 PostgreSQL0·전체 프로젝트 수집/실행0·보존35DB 기동/접속/변경0이다. 직전499와 후보 결과를 최종921에 합산하지 않는다.

신규 program68은 최초 mmap close·fork 양상의 독립 open·외부 작업자/NULL·미결속 close·주소 재사용·file final-free/재사용 중 원래 close 반환·두 open의 동시/역순 반환·같은 주소의 open/mmap 경쟁·전체 stamp/row CAS·read/map/delete/한도·nested/다른 반환·epoch/config/armed 상실·키 없는 재시작 모델을 시험했다. decoder43은 원래 객체·불변/권위 false·각 pending/누락/미결속·초기 mmap/open 분리·잘못된/중복/미래 origin·타입/clock/tail/flags/current 변조·4독자와 **실제 새 process2개의 안전 행 수용/거절**이다. 프로세스 시험은 private map/이전 권한을 복원하지 않는 순수 판독이며 실제 센서 재시작이나 GPU 시험이 아니다.

기존499 파일 전부와 공용 VM50/native completion101/Unix registration16/policy copy58/allocation inventory31/task lineage55를 함께 회귀했다. 커널 helper·CAS·공개 포인터 읽기와 scope는 TEST VM/어댑터다. 실제 kernel verifier/attach·GPU/OCI·TLS/API/DB 여정 수용으로 표시하지 않는다.

후보1은61수집/14실행(13통과/1실패)/47미실행이다. 새88byte thread frame이 공용 TEST VM의 기존64byte hash 저장 간격과 겹쳐 후속 file 삽입이 frame을 손상시켰다. callback TEST에만128byte 간격을 명시하고 frame 보존 시험을 추가했다. 공용 VM의 기본64 동작은 유지하며 명시 간격에는 width/alignment 검사를 한다. 실제 제품/kernel map 크기 문제나 다른 시험 gate 완화가 아니다.

후보2는61수집/35실행(34통과/1실패)/26미실행이다. 변경된 file을 읽은 뒤 알려진 VMA를 판별하던 새 후보의 순서가 잘못돼 TEST에서 허용되지 않은 file 주소 읽기를 잡았다. 원래 VMA의 file/mm/ops/private 대조를 먼저 하고 알려진 VMA의 사라진 NVFP도 Gap으로 보정했다. 잘못된 file을 허용하거나 시험을 무시하지 않았다. 보정 후 후보61통과·확장160통과는 보존/합산0이다.

감사 `/tmp/gp-vma-callback-final.GMkPU7jh/audit-result.json` SHA `3890639553d04a1cbd4691f0dce49014cb9cb5d1951775c625230bd1fabf1ba8`: local raw26·후보4곳 각9참조·직전 감사/실제37/후보9·도구161 보존이다. SQL001..064·uv.lock·원본11 hash/동결45·옛 signed Raw/Gap은 유지한다. 변경6코드/TEST의 lint/format·agent3모듈 type·문서/요구/원본 hash와 변경 검토 후 커밋한다.

## 다음 필수 개발·시험

다음 P1-O3/R2는 **같은 원래 native capture의 arm/seal/read·current/holder와 Raw COMMIT에 mmap/callback 표를 통합**하고 기존 사용자 backing 뷰에 원래 객체 신원으로 연결하는 것이다. source/profile 계약이 필요하면 기존 Raw/head/ACK/재전송/중앙 경로를 확장하며 별도 회계기를 만들지 않는다. 부분 read·누락/경쟁·응답 유실·holder/current 상실·키 없는 재시작에서 원문/Gap 보존과 새 권위 부여0을 검증한다. open 부모/backing을 opaque pointer로 보정하지 않는다.

이어서 실제 loader/ABI/maps/verifier/최소 자기 관측의 영향·승인 범위를 대조한다. 직전의 정확 ABI 메모리 검증은 완료된 이력이며 반복 승인 대기가 아니다. 이번 로컬 프로그램을 새6hook 설치나 실제 수집 수용으로 해석하지 않는다. 이후 독립 allocation/backing·GSP completion/end/fence·승인된 물리/제어/예산 위험 분리→동일 실제 LWS/GPU 비영 중앙 정산·지원 다중노드/P2 같은 설치의 offline/TLS/분리 DB/API/CLI/worker 여정→P3 운영 공동 복구·동시/in-flight·최종 전수/runbook/RC다. 완료 ABI·driver/서비스·미지원 hook 재시도·SQL/새 tenant Unknown 우회나 선택 기능 추가로 대체하지 않는다.
