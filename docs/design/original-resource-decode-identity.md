# 원래 resource decode 객체 결속과 mapping 생성 경로

2026-10-24 · v0.829 / schema064 · 기준 `b8d5a3cc`.
[검증](../evidence/original-resource-decode-identity-2026-10-24.json).

## 내부 결속 보정

P1-O3/R2의 독립 backing 생산자 연결을 조사하다 기존 task/buffer/resource graph의
내부 계약 불일치를 재현했다. task와 typed graph는 같은 Raw의 allocation을 각각 decode했고,
사용자 resource 선별은 native batch의 값 동등성만 확인했다. 따라서 값이 같은 별도 객체를
그 원래 graph의 구성요소로 대체한 TEST도 거절되지 않았다. 보정 전4수집/4실행/4실패다.
이것이 실제 외부 권한 획득이나 NVML 실패 원인이었다는 증거는 없다. 물리/정산 flags는
이전에도 false였고, 이 보정만으로 독립 physical backend가 완성된 것도 아니다.

기존 `rm_native_graph_decode`는 같은 enclosing task의 allocation을 내부 `_allocations`
인자로 받는다. 원래 현재성 검사와 전체 native/descriptor prefix를 새로 해석·대조한 뒤
그 enclosing 객체를 공유한다. 이 비교는 순수 구문 일관성 검사이지 source/COMMIT 인증이
아니다. `rm_buffer_custody_decode`가 원래 task 타입과 공유 identity를 검사하고,
`runtime_rm_user_backings._resources`는 graph allocation이 그 원래 task 객체이며
copied-policy refined allocation과도 같은 native batch인지 `is`로 검사한다.
정밀 policy replay·외부 alias·task-only/미관측 resource·원래 unresolved 목록은 그대로다.

256/1024 기존 독립 decode·기존35/새37frame·hook/map·public wire·Raw/서명/journal·API/
SQL/usage/release·원장/Credit은 바꾸지 않았다. 권한 cache나 새 allocator/observer/회계기는
없다. 실제 current/holder 재검사와 COMMIT 후 해석·Gap·CAS/멱등성/불변 이력/원자 감사는
기존 경로가 담당한다. 객체 identity는 이 해석 안의 연결이지 durable kernel custody가 아니다.

## 실제 로컬 시험

신규20건은 native/전체 graph/깊은·얕은 allocation 복사 거절, 전체 prefix의 calls/
descriptor/reference/obligation 변조, current 상실, 256/1024 호환, 동시4독자,
실제 cold subprocess의 새 decode 내부 identity를 검증한다. 새 프로세스는 부모 객체나
물리 권위를 채택하지 않는다. 원래 API/archive/ACK·keyless 재시작·부분 철회/동시 중복·
비영 Credit hold 보호와 Root/VMA S1도 관련 회귀에 포함했다. kernel/GPU/source 양성은
TEST 합성이며 실제 사용자 source 수용이 아니다.

최종 원래 session40598/PID3990017은 **22전체파일454수집/454실행/454통과**·1362phase·
pytest/driver exit0·JUnit5712.061초·경고7개다.
source4157 SHA는 전후 동일하고 Ruff/format4파일·mypy3모듈·diff 검사도 통과했다.
새 `/tmp` PostgreSQL fixture의 teardown/디렉터리 정리와 별도 합성 S1 SQLite를 구분한다.
이번 전체 프로젝트 전수0이며 이전586/예비108/보완20은 합산하지 않는다.

최초 확장20건은14통과/6실패였다. TEST 도우미가 기존 Root/client-context 입력 변환을
건너뛴 문제다. 제품 검사를 완화하지 않고 실제 enclosing decoder 입력을 포착하도록
도우미만 고친 뒤20통과를 확인했다. 최초4실패·확장6실패와 각 source/terminal은 보존한다.
문서 변경 전 감사 `/tmp/gp-resource-identity.qdJs0hpH/audit-result.json` SHA
`c2df0a60181a350a8efa5e23ea2ab523098c0c64fb1da6d29cc14c2b32e610bd` / 74 참조가 원래 terminal/
phase/JUnit/source와 정적 검사를 결속한다. 문서/HEAD 변경 뒤 같은 현재성 guard를 재사용하지 않는다.

## 실제 읽기 전용 사전조건 — 구현/권위와 구분

원래 회귀는 재시작하지 않은 채 같은 승인 Spark helper에서 현재 권한·node/helper UID·
boot1c87abbf/restart3·kernel7.0.0-1019/driver580.178.04·module·parent/Secret·제품5개를
전후 확인했다. 서로 다른 함수 조회2개와 공개 module ELF 코드 조회1개는 각각36명령/
driver exit0, 합계108명령exit0이다. ELF4함수3184byte·local LLVM18의 명시 +lse로796개
명령을 해석했다. 기본 LLVM의 LSE 미해석 실패는 보존했다. live 주소/instance 메모리·
private nv_alloc_t offset을 추출한 것이 아니다. resolver 반환 시 fget 보유 중 원래 공개
file.private_data를 읽고, setter 반환은 put 뒤이므로 file을 다시 역참조하지 않는 계약이다.
새 BPF/map/hook·GPU/NVML/ioctl·파일/서비스/설치/중앙image·DB/PVC/RBAC·Unknown/
Credit/slot 변경0이다. 설치된 이전prefix040의 불변 module 검사만 재사용했으며 이번
새 decoder를 실제 설치·수용한 것은 아니다. source365키/원문 읽기/반출0이다.

첫 조회에서 `nvidia_mmap_sysmem`, `nvidia_mmap_peer_io`, `nv_alloc_release`는 현재
available_filter_functions에 없었다. 이것만으로 다른 방식의 instrumentation 불가능이나
GPU 지원 불가를 주장하지 않는다. 기존 닫힌 loader의 해당 이름 hook 후보만 제외한다.
`nvidia_mmap_helper`와 기존 page-free3함수는 같은 nvidia 모듈 이름으로 확인됐다.
다음 조회에서 `nv_add_mapping_context_to_file`, `nv_get_file_private`,
`nv_put_file_private` 세 함수가 모두 같은 모듈의 추적 목록에 존재함을 확인했다.

[정확 공개 R580 setter](https://raw.githubusercontent.com/NVIDIA/open-gpu-kernel-modules/580.178.04/kernel-open/nvidia/nv-usermap.c)는
원래 file을 resolver로 보유한 동안 context를 설정하며 control-device 분기에서 opaque
`pAllocPriv`를 사용한다. 다른 mapping 분기를 이 경로로 합치지 않는다.
[VMA 경로](https://raw.githubusercontent.com/NVIDIA/open-gpu-kernel-modules/580.178.04/kernel-open/nvidia/nv-mmap.c)와
[release 구현](https://raw.githubusercontent.com/NVIDIA/open-gpu-kernel-modules/580.178.04/kernel-open/common/inc/nv-linux.h)은
VMA close 이후의 지연 해제와 실제 page free를 구분한다. 이 공개 코드와 함수 이름은
실제 ABI·mapping/backing 신원·전체 allocation/end/fence를 입증하지 않는다.
공개 소스3개의 정확 바이트/SHA는 metadata 감사에 보존했다.

첫 실제 감사 `66b30a0ef24b7875ee6790ab9335d5be060493fdc275dfd0b17ea0f756692a09`/49참조와
두 번째 `f630067ced60404fca23eb9e548d12fadcaad686cf4c4e418c877a1afd579de9`/87참조는
`/tmp/gp-mapping-symbols.0mJBgDHv`에 있다. 기존 private parent/Secret은 메모리에서만
비교했고 값을 출력·저장하지 않았다. SQL001..064/lock/원본11/동결45·보존35DB·역사 Raw/Gap를 보존한다.

## 별도 로컬 후보와 다음 개발·시험

main 원래454/4157SHA를 유지한 동안 생성 시점 setter/resolver bytecode·정확 resource
8byte map 재사용·owned capture와 full39 decoder를 별도 로컬 후보로 구현했다. 마지막
후보6전체파일146수집/실행/통과·438phase·exit0/JUnit65.869초/경고2·정적11/5다.
최초45/102/단위26/12를 합산하지 않는다. 후보는 원래 graph/task/file 객체·file final-free
이력/CAS·같은 native seal을 재사용하며 39frame358992byte를 명시한다. node-global 새
setter/resolver entry/return4지점은 실제 장착하지 않았다. 모든 physical/accounting flag는
false다. 감사 b2790516e847cc4b67363c9dbc687c1b14f9f5fb4a22797ca7f185f40af9254d/112참조,
보존 공개 코드·합성 시험 백업 `.local/development-candidates/context-capture-v0829-b2790516/`
tar SHA615550e97e000a576b60f5b92af6cdaa970df126568bb62b49d1dd8cc2651702/113파일이다.
백업은 ignored이며 설치물/커밋이 아니다.

같은 Git의 detached `/tmp/gp-context-integration.eESKkhrR/worktree`에는 기존 capture/mmap을
수정하는 방식으로 이 후보를 연결했고, 새 명시 profile/62link·기존 S1/COMMIT/user/중앙
전달을 구현·검증 중이다. 예비166통과는 별도 source의 시험이며 main454에 더하지 않는다.
추가87사례는85통과/새 TEST 가정2실패·261phase·원래exit1/JUnit722.035초/source4171동일·
새tmpPG 정리로 끝났다. 두 가정을 고친 coherent source의 최종 회귀는 진행 중이다.
실패와 원래 실행을 보존한다. Raw 완료 뒤에도 End/Cleanup
조각이 남을 수 있고 missed 증가는 숨기지 않고 기록한다. 이 이유로 제품 gate를 강화하지
않는다. **통합 후보의 최종 수용/병합/공식 공급은 아직 완료로 표시하지 않는다.**

완료 객체 결속/함수 조회/예비 후보 시험을 반복하지 않는다. 다음 **P1-O3/R2**는 후보
계약·실패/경쟁/재시작·기존35/37 bytecode 골든/형식·같은 S1/Raw/archive/headACK/중앙
Credit 보존의 coherent source 검증과 병합이다. 사후 숫자 FD/주소 일치나 추정한 private
offset을 쓰지 않고 기존 source/usage/release·원장/Credit만 재사용한다.

시험은 실패/중첩·부분 반환·task/FD/원래 generation 교체·주소 재사용·동시/철회·재시작과
같은 COMMIT/Raw/archive/headACK 경계까지 묶는다. 추가 hook·map·읽기 범위는 효과 전
현재 환경/승인과 대조한다. 생성 연결 자체도 전체 독립 backing/공유·위임/pool/deferred/
GSP/end/fence의 대체물이 아니며 physical/accounting gate를 완화하지 않는다.

정확한 중앙 모드 공급/current CAS·같은 실제 사용자/source/S1/Raw/archive/ACK/재전송/
재시작/current·적격 물리 증거/비영 GPU 중앙 정산/다중노드→동일 설치P2→P3 공동복구/
무결성/RPO-RTO·동시/in-flight·최종 전체 회귀/RC가 남는다. 모든 과거Unknown=0,
unrelated heap0, 추가 reset, 새 project 우회를 종료 조건이나 우회로로 추가하지 않는다.
**새 보정 코드는 미설치이며 첫 팀 사용 배포판은 미완료**다.
