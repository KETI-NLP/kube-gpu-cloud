# v0.828 — 원래 Root-Free의 단일 S1·현재성·기존 전송 연결

기준 `da8220d`/schema062. [직전 별도 관측](original-close-bound-root-free.md) · [현재 상태](status.md) · [검증](../evidence/original-root-free-s1-2026-10-21.json).

## 한 원문과 선언된 수집 범위

새 명시 profile `runtime-original-rm-root-free-1024/v1` / mode `rm-native-task-root-free-1024`를 기존 actor·원래 사용자 Create/Start cut·S1·publisher·archive/headACK에 연결한다. 기본 profile/fallback·중앙 회계기는 바꾸지 않는다. 원래 native/task/page guard/policy/user-copy/Unix registration/file/client-Root provenance24frame을 전부 유지하고, inner2·outer2·Free3frame을 처음부터 같은 capture에 수집한다. 합계31frame347408byte다. native1024/task256/Free copy384/receipt128·signed Raw524288byte를 유지한다. 모든 frame을 0xff로 채운 malformed 원문도 압축 없이 같은 전송 상한 내에 보존한다. 해석 불가능한 원문을 버리거나 성공으로 정규화하지 않는다.

이 profile은 기존 control/queue 진단 profile의 사후 잘라내기가 아니다. 별도 control/queue 진단은 그대로 유지하며 옛36frame Raw와 추가3frame Raw·Gap을 새 profile로 relabel하거나 합쳐 제품 수용으로 쓰지 않는다. Root 연결에 필요한 원래 provenance는 모두 포함하지만, 새 profile이 별도 control/queue의 모든 진단 행을 수집한다고 주장하지 않는다.

`rm_root_free_capture.py`는 기존 client41hook에 원래 inner/outer close4·Free3을 결합한다. Free는 유일한 `os_mem_copy` entry/return과 동기 expected-poll hook을 사용한다. 기존 user-copy의 다른 public symbol과 구분하며 두 번째 같은 함수 kretprobe를 설치하지 않는다. 정확한 capture type/MODE·원래 native/task binding·close map ID·owner/CPU·public ABI/callsite를 고정한다. 별도 MQI dictionary는 private 관측 label일 뿐 queue birth/incarnation 권위가 아니다. 명시48hook/80map·관측 FD227이다. 실제 자기 cgroup은2GiB/pids64이고 커널/hash overhead는 명목 map 값 추정에 포함하지 않는다.

sealed native/admission0에서 각 원문을 한 번만 읽고 counter 전후·native 상태·map 신원을 검사한다. 원래 상태 변경·부분/중복·overflow·다른 owner/type은 거절한다. 읽은 뒤 decoder 실패를 이유로 다시 샘플하거나 원문을 교체하지 않는다. 원래 end/Gap은 불변이다.

## 기존 S1·source/current·전송

`OriginalRMHistoryCapture.retain`은 기존 journal에 한 Raw를 COMMIT한 뒤 `rm_root_free_decode.decode`를 호출하며 callback은 label lambda가 아닌 같은 인스턴스의 `_dispatch_scope`다. 원래 source revision/epoch·journal head·현재 owner/설치/권한 경계는 기존 recorder 경로를 따른다. 새 decoder는 같은 Raw의 native/task/file/client-Root와 두 close 표·typed Free/consumer를 순서대로 검사한다. 공유 table helper를 추출해 옛 decoder도 동일 검사를 사용하며 옛 Raw ABI/분기 byte를 바꾸지 않는다.

기존 v3 Ready/End metadata 분할 대상에 새 mode만 추가한다. 부분 조각은 transport 진척일 뿐 Ready/Raw/End의 native 완료가 아니다. 기존 서명·원문·CAS·headACK·outbox keyless 재시작·archive·불변 audit/원자 회계 경로를 재사용한다. 새 DB table·SQL·accountant·credit/Unknown 해제 규칙은 없다.

`Inventory`와 각 관측의 `original_source_authenticated`, `firmware_completion_verified`, `physical_authority`, `accounting_eligible`은 모두 false다. 제품 S1의 서명/현재 source 검사와 파생 진단이 직접 권한을 부여하지 않는 것을 구분한다. API404/exit/Raw ACK/typed pair/status0만으로 물리 반환·fence·재실행 허용을 만들지 않는다.

## 실제와 로컬의 구분

같은 승인 개발 Spark의 UID/boot/module·helper 권한·기존22prefix·영향을 전후 확인했다. source101모듈 메모리 overlay에서 GPU 전 원래 pidfd/native0 cut을 보유한 UID65532/capability0/NoNewPrivs1 자기 자식을16KiB pending event600 뒤 의도적으로 exit86시켰다. normal CUDA cleanup·사용자 LWS 실행이 아니다.48hook/FD227·단일31frame347408byte를 private file+directory fsync ACK한 뒤 원래 boot/cgroup/controls/native/pidfd를28회 live 재검사하면서 전체 decoder를 실행했다. 전송된 Scope는 아직 제품 source 자격이 없는 capture label이다. 이후 로컬 재생의 Scope callback은 구조 검증만 하며 새 live 확인이라고 쓰지 않는다.

실제 native283/task4·outer34/inner12·inner 미관측22·Free 복사94/반환94·expected-poll47, Root4/private2의 TX/RX·expected consumer·RPC/parameter status0을 확인했다. 다른 child Free46건을 Root 성공으로 승격하지 않고 Root1의 Free를 채우지 않는다. 이번 합계 미해결299는 close68+Free231이며 과거 control/queue 미해결621을 지웠다는 뜻이 아니다. 원래 native reference4/퇴역0·미해결과 모든 옛 원문을 보존한다. 이 개수들을 새 전역 배포 필수 gate로 만들지 않는다. 수집/decode/sticky/probe miss/자기 정리 오류0, 원래 waitpid86·FD/cgroup/controls/siblings 원복이다. 제품 설치/rollout·실제 source/S1/중앙 ACK·physical/fence·LWS 비영 정산 수용은 아직 아니다.

로컬 시험은 synthetic kernel/OCI를 사용하며 실제 새 /tmp PostgreSQL·기존 API/archive/outbox를 사용한 경우와 구분한다. 현재성/CAS/fork·원래 holder 상실·Create/Start 재검사·Raw COMMIT 선행·불확실 Read/응답 유실·같은 signed Raw·불변 Gap·키 없는 재시작·headACK와 비영 Credit/ledger/quota 보존을 확인한다. 전체 수집 수와 실제 통과·준비 실패/반복은 연결된 증거를 따른다. 보존35DB 시작/접속/migrate/신호0, SQL62/uv.lock/원본11/동결45를 유지한다.

## 다음 필수 개발·시험

P1-O3/R2-A: 이번 명시 profile을 **같은 공식 설치의 실제 원래 source/S1/current·내구 Raw/archive/headACK**로 수용하고 exact580 적격 backend·선행 witness·독립 allocation/end/fence·전체 FD-VMA에 연결한다. 새 source/project/임의 SQL/timeout으로 Unknown·Credit·slot을 우회하지 않는다. 이어 같은 사용자 GPU/LWS 비영 중앙 정산·지원 실제 다중노드 → 동일 설치P2 offline/TLS/분리 DB 역할·공식 사용자 여정 → 고정P3/RC·복구 및 최종 안정 source 전체 회귀다. 완료 OS/같은 ALL 거절·bare 진단·새 전역 queue/heap 완전성 조건·선택 기능을 반복·추가하지 않는다. **첫 배포판 미완료**다.
