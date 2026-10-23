# 원래 file 세대에 결속한 초기 mmap 관측

후속 현재: [VMA callback 세대](original-vma-callback-generations.md)·[검증](../evidence/original-vma-callback-generations-2026-10-23.json)에서 로컬 open/close paired 관측과 퇴역 슬롯의 새 mmap/open 세대 CAS를 구현하고 관련921을 통과했다. 아래 원래 초기 구현·승인/실제 ABI 기록은 이력으로 보존한다. 다음은 같은 native seal·Raw COMMIT·사용자 backing 통합이며 실제 loader/수집·물리/회계 수용은 남는다.

2026-10-23 KST · 기준 `d7fc4e3` · v0.829 후속 · schema064. [검증](../evidence/original-vma-mmap-attempts-2026-10-23.json).

P1-O3/R2의 공개 ABI 직접 검증을 승인된 실제 Spark에서 완료하고, 초기 mmap 진입/반환 바이트코드와 안전 행 판독기를 로컬 구현했다. **실제 수집기 설치·VMA 표본·전체 FD/VMA 수명·물리 반환/fence·실제 GPU 정산 수용은 아니다. 첫 배포판은 미완료다.** 기존 [ABI 사전조건](public-vma-abi-precondition.md), 원래 file/NVFP 세대·native admission/seal/Gap를 재사용하며 별도 회계기를 추가하지 않는다.

## 실제: 승인한 동일 코드의 ABI 검사 완료

사용자가 `call_ea243d3ff9354b78a8e1a415dab411b4`에 답한 정확한 코드·목적지·자기 메모리 검증 승인을 적용했다. 전송 전 **14,599byte/SHA `709c34cd959cc144209cd8b582488d7213456cd9570ce38e20e12b64c8e853f9`**와 저장소3모듈의 SHA를 대조했다. 기존 `gpu-operator/nvidia-container-toolkit-daemonset-jg55w` UID `5a209c69-1b17-49fe-bf2c-6e3d564e8750`의 자기 host Python 메모리에서 선택한 production6함수·상수만 실행했다. 자격·키·관측 원문·사용자 데이터는 payload에 없다.

원래 command29개 모두 exit0, remote/driver exit0·stdout455byte·stderr0이다. 기존 guard로 실행 전후 exec 권한·cluster/node/helper UID·spec/image/container/restart·boot를 확인했다. 세 production 소스 pin은 승인 요청과 같다. 이전2회 자동 검토 거절과 당시 pending 요청은 수정하지 않고 역사로 보존했다. 완료된 이 정확 코드 검증을 다시 승인 대기로 만들지 않는다. 민감 source365 반출이나 다른 코드/새 hook의 승인으로 확대하지 않는다.

- Spark boot `740756ad-e5bb-4547-8f43-85c3dba85604`, kernel `7.0.0-1019-nvidia`, driver `580.178.04`.
- module SHA `b6ec4003f5cebfde5d45c21d94c0929a98bca89a28dd4ca326de32447da47719`, loaded build ID `5a0ca94ed7552d0098a416f0e07bab6246e70155`, srcversion `B9F87D2C66AEAE721A6DFF6` 일치.
- production `public_layout` 결과 `(192,16,72,88,96,128,0,8,184,24)`. 공개 file/mm/ops pointer·const·void callback 인수 target 참조와 세 함수의 정확한 `[nvidia]` 항목을 검사했다. 선언 조회 스크립트만의 결과와 구별한다.
- NVIDIA module BTF는 여전히 없다. private allocation 구조체나 `vm_start/end`의 anonymous offset은 추정하지 않는다. 실제 BPF/perf 생성·새 hook·VMA 표본·GPU 호출·설치/노드/서비스/driver/제품/DB/Unknown 변경0이다. 과거 DB149/Unknown180 지문은 이번에 재조회하지 않았다.

## 로컬: 초기 mmap 진입과 성공/실패 반환

[바이트코드](../../packages/agent/src/gpu_platform_agent/rm_vma_mmap_program.py)는 `nvidia_mmap(file*,vma*)`의 paired 프로그램을 생성한다. **아직 loader/capture/wire mode/source에 등록하지 않는다.** 실제 verifier나 attach 성공을 주장하지 않는다. 향후 loader는 실제 확인한 ABI 사전조건을 maps/attach 전에 검사해야 한다.

같은 native epoch/config stamp/armed 검사를 통과한 callback만 기존 active admission counter에 들어가며 실패는 같은 sticky Gap에 기록한다. 자기 전용 네 map은 thread frame48·private VMA identity64·counter32·append-only safe attempt32byte다. 각각 bounded64이며 overflow는 eviction/절삭이 아니라 Gap이다. 외부에서 map FD·임의 offset을 주입하는 경로는 추가하지 않았다.

진입은 원래 관측한 live file/NVFP map의 **전체 ordinal+phase stamp와 실제 held file pointer**에 결속한다. public `file.private_data24`, VMA의 `vm_file88`·`vm_mm16`만 읽는다. 숫자 FD/PID나 늦은 census로 객체를 채택하지 않는다. pid_tgid는 entry/return frame의 키일 뿐 소유권 신원이 아니다. 이미 관측한 file이 외부 작업자에게 전달됐을 때도 그 관측을 버리거나 외부 작업자를 사용자로 채택하지 않는다.

최초 mmap은 `.open` clone callback과 별도다. entry 행은 mapping이 아니며 성공 반환0에서만 private VMA map을 `BPF_NOEXIST`로 게시한다. 원래 file/NVFP·mm/file을 반환 시 재확인하고 전체 file stamp CAS, 원래 행 phase CAS를 적용한다. 동시 같은 VMA 게시·살아 있는 주소 재사용·generation 변경은 Gap이며 기존 행을 덮어쓰지 않는다. ops/private는 driver가 mmap 중 설치할 수 있으므로 entry 값과 같다고 요구하지 않는다.

실패 반환은 실제 signed int 상태를 별도 불변 attempt로 보존하고 VMA를 재역참조하거나 mapping을 만들지 않는다. 재시도는 새 ordinal이다. pending frame·잘못된 작업자 반환·frame 없는 재시작의 늦은 return을 종료나 새 mapping으로 채택하지 않는다. 해제/삭제/clock/map 오류와 관측 중 native epoch/config/armed 상실은 기존 seal이 무결한 완료를 선언하지 못하도록 남는다. disarm 뒤 callback은 새 관측을 만들지 않고 원래 pending을 보존한다.

private VMA map에만 VMA/mm/file/NVFP/ops/private의 opaque pointer가 남는다. **private driver 객체를 역참조하지 않는다.** 안전 행8개 u32는 original-file ordinal, attempt phase, entry/return clock, int status, unresolved/null flags, reserved0 두 개다. phase1=entry,3=성공 반환 관측,5=실패 반환 관측이며 close/free 단계가 아니다. 모든 성공 행에 unresolved bit1을 남긴다. private NULL bit2·ops NULL bit4는 peer_io 등의 미확인을 보존하며 빈 allocation이나 반환 증거가 아니다.

[판독기](../../packages/agent/src/gpu_platform_agent/rm_vma_mmap_decode.py)는 동일한 앞뒤 counter64byte와 safe rows2048byte를 검증한다. count/clock/pending/return 수·고유하고 연속인 clock·미사용 tail0·reserved0·닫힌 phase/status/flags·원래 epoch/file ordinal·현재성 전후를 확인한다. 원래 decoded `PrivateFile` 객체를 그대로 보유하고 실패/pending/성공을 구별한다. mapping이 없는 file도 미관측으로 남긴다. frozen 결과의 backing 신원·전체 FD/VMA·physical/accounting flags는 생성자에서 true로 바꿀 수 없다.

이 tables 함수 자체는 COMMIT provenance를 인증하지 않는다. 향후 capture가 같은 native seal/current/holder와 원래 decoded file 객체를 공급하고 기존 Raw/Gap에 연결해야 한다. 현 단계에서는 기존 frame 크기/profile·signed Raw·중앙 usage/release/원장/Credit·API/CLI/SQL에 변경0이다.

## 실제 실행한 시험·검토

고정 source4062파일의 관련17개 전체 TEST 파일 **499수집/499실행/499통과**(신규74/기존425)·1497phase·JUnit100.775초·실패/오류/skip0·기존 Starlette 경고2·원래 pytest/driver exit0이다. 전후 source 동일·DB 시험/새 PostgreSQL0·보존35DB 기동/접속/변경0·전체 프로젝트 수집/실행0이다. 초기 후보41과 직전378은 최종499에 합산하지 않는다.

신규 bytecode VM49는 entry-only/최초 성공·실패·NULL·driver 설치 전후·다른 cgroup 작업자·미관측/키 없는 재시작 모델·잘못된 작업자/pending·서로 다른 VMA의 동시 진행·같은 VMA 경쟁·원래 file 재사용/전체 stamp CAS·행 CAS·map/read/delete/한도·epoch/config/armed·잘못된 FD/입력 등을 시험했다. 판독25는 원래 객체 신원·권위 false/불변·실패/pending/누락·counter/tail/clock/phase/status/flags/reserved 변조·다른 epoch/file/current 거절과4독자다. 새 collector의 재시작은 VM 모델이며 실제 kernel/프로세스 재기동 시험은 아니다. 기존 ABI64 등의 새 process 판독 회귀와 구별한다.

기존 close program14/decode17/capture16, ABI/BTF/layout227, buffer capture11, file27/task-file19, Unix-file program40/decode28, task generation26을 회귀했다. 커널 helper/read/CAS는 TEST VM/어댑터이며 실제 kernel verifier·VMA 표본·TLS/mTLS/API/DB/GPU 여정 시험으로 해석하지 않는다.

감사 `/tmp/gp-vma-mmap-final.X8fkGQBk/audit-result.json` SHA `ce43931ab5e3c4cb7f61731cb7fdea164b93308a47673af5f4ee3a9d1a6f9dbb`: local raw26·실제37·후보9참조·직전 감사/옛 pending2참조·도구161 보존이다. SQL001..064·uv.lock·원본11 hash/동결45·옛 signed Raw/Gap은 변경하지 않았다. 변경4코드/TEST의 lint/format·agent2모듈 type·문서/원본 hash 검사와 변경 검토 후 커밋한다.

## 다음 필수 구현·시험

다음 P1-O3/R2는 **원래 mapping에 대한 VMA open/close paired generation 및 clone/외부 이력**이다. 같은 opaque private pointer나 callback 합계만으로 clone의 원래 backing 신원을 추정하지 않는다. 원래 관측하지 않은 open/close는 소급 채택하지 않고 미결속/Gap로 남기며, fork·외부 위임·주소 재사용·NUMA/peer_io·지연 반환·실패/CAS/holder-current 상실·재시작을 시험한다. 이어 같은 native admission/seal/current와 Raw COMMIT·사용자 backing 의무에 연결하고 actual loader/verifier/최소 자기 관측의 영향·승인 범위를 대조한다. 이번 승인은 ABI 메모리 검사만이며 새6hook 설치 수용이 아니다.

그 뒤 독립 allocation/backing·GSP completion/end/fence와 승인된 물리/제어/예산 위험 분리→동일 실제 사용자 LWS/GPU 비영 중앙 정산·지원 다중노드/P2 offline/TLS/분리 DB 역할·API/CLI/worker 여정→P3 운영 공동 복구·동시/in-flight·최종 전수/runbook/RC다. 완료된 ABI 승인·driver 교체·서비스 중지·미지원 내부 hook 재시도·새 tenant/SQL Unknown 우회를 반복하거나 선택 기능을 더하지 않는다.
