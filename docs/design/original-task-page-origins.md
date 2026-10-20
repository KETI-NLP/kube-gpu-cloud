# v0.801 — native 호출 미관측 pages의 원래 task 세대 보존

기준 `c298322`/v0.800/schema062. P1-O3/R2-A의 전향적인 관측 연결 증분이다. 이전 실제 pages10/13의 `native_active_missing`을 정상 dispatch 바깥 할당이라고 단정하지 않는다. 새 관측에서 실제 확인한 task 출처와 미관측 native 호출을 구분하며 과거 Raw/Gap은 그대로 보존한다.

## 닫힌 출처 계약

명시 `runtime-original-rm-task-page-origins-1024/v1` / `rm-native-task-page-origins-1024`에서만 두 출처를 구분한다. 진입에 native active가 있으면 기존 동일 worker/ordinal/row/세대 검사를 그대로 사용한다. 반환 때 native active가 사라지더라도 task 출처로 재분류하지 않는다.

진입에 native active가 없을 때는 기존 initial-wake가 실제 관측한 task만 허용한다. 공개 current task pointer와 정확한 start-boottime-ns를 키로 기존 hash/불변 row의 ordinal/start/worker를 진입·반환 양쪽에서 재검사한다. 반환에서도 native active 부재를 요구한다. 새 task 채택·숫자 PID 사후 매칭·start tick 반올림·나중 native 호출에 붙이기는 없다. scope/admission·task 누락/재사용·반환 중 native 등장·CAS 경쟁은 기존 sticky error/Gap과 원래 admission 정리를 유지한다.

system/contiguous pages만 기존 compact word의 출처 필드에 `1024 + task ordinal`(1025..1280)을 저장한다. native1..1024와 겹치지 않고 import에는 적용하지 않는다. 생성/publication/free는 기존 자원 세대 CAS를 재사용한다. 기존 DMA backing edge도 동일 task 세대와 미해결 사유를 전달하되 주소 재검색으로 늦게 연결하지 않는다.

새 decoder의 `TaskResource`는 native 출처면 원래 invocation, task 출처면 `invocation=None`·정확한 `task_generation`·`native-invocation-not-observed`를 제공한다. 모든 출처에 대해 `user_process_bound`, `complete_GPU_inventory`, `physical_authority`, `accounting_eligible`는 false다. task 출처만으로 사용자의 Start 이후 자원임을 증명할 수 없고 whole GPU/FD/VMA/위임/독립 allocation/end/fence도 아니다. 새 결과를 기존 UserView 선택기로 보내지 않는다.

기본·기존 명시 profile은 태그를 수용하지 않는다. 이전 오류/원문을 새 mode로 변경하거나 재서명하지 않는다. task 페이지 선택은 별도의 명시 mode이며 실패한 native 계약의 자동 fallback이 아니다.

## 원문·현재성·기존 중앙 경로

기존31 hook/56 map/152 observer FD·761728 map-value byte(커널 부가 메모리 제외)와 native1024/task256/resource1024 상한 그대로다. task map3개는 원래 native capture의 동일 FD를 빌리며 별도 map·hook·권한·host 설치는 없다. owner/thread/scope/map identity·단회 수명과 현재성 검사를 유지한다. 새 BPF 최대661명령으로 기존1024명령 상한 안이다.

동일22frame/255440byte를 원래 actor/S1의 Read intent→단회 seal/sample→서명 Raw COMMIT→해석 순서로 보존한다. 유효한 task/native 결합도 진단 결과일 뿐 물리 수용이 아니다. 누락 task나 불완전 원문은 같은 Raw·End=Gap을 보존하며 새 genesis로 재시작하지 않는다.

기존 chunks-v2/8192byte/64조각/69sequence와 signed Raw524288byte 한도를 유지한다. 고정형 최대518406byte/여유5882byte다. 현재 source/pod/key/scope/session·CAS·서명·offset/digest·head/ACK·outbox/archive·불변 receipt를 재사용한다. 새 회계기·예약/Unknown/Credit/호출 slot 해제는 없다.

## 실제와 LOCAL 검증의 구분

최종 검증 수와 실제 결과는 [봉인 기록](../evidence/original-task-page-origins-2026-10-20.json)을 따른다. LOCAL S1/SQLite 및 새 `/tmp` PostgreSQL/API/archive 시험의 native 원문은 synthetic fixture다. 실제 Spark의 private file/dir fsync ACK는 제품 source/S1·중앙 head/ACK 수용이 아니다. 원래 user pidfd 양성 종료 관측 역시 아직 제품 S1 종료 증명으로 결속되지 않았다.

실제 시험은 같은 승인 Spark/helper의 자기 cgroup2GiB/64PID, UID65532/cap5종0 자식, 기존 CUDA25/16KiB fixture 범위다. OS/드라이버/V6 재설치·신규 권한·제품 rollout·기존 업무 Unknown 재조회는 하지 않는다. 합성 성공으로 실제 미관측을 메우지 않는다.

고정 source의 실제 단일 CUDA 실행에서 native404/error0·task4/initiator `[0,1,1,1]`와 system44(원래 native34/task1 출처10)·contiguous45(native32/task1 출처13)·DMA109를 확인했다. 관측된 세대는 모두phase27·pages guard error0이다. 과거 v800 실행의 세대와 합치지 않는다. opaque63은 CUDA 실패63개가 아니며 인식된 native 비영1도 CUDA API 시험 결과와 별개다.

원래 pidfd를 GPU 이전부터 보유하고 양성 종료/exit0 뒤 seal/sample→private file/dir fsync ACK→해석했다. 자기 FD/cgroup/controller/sibling을 복원하고 빈 자기 group만 제거했다. 다만 **전체 typed chain은 `rm_native_graph_decode`의 import 완전성 조건에서 계속 거절**된다. 성공 native kind4/클래스0x71 후보18개와 import0개가 불일치한다. 같은 Raw의18개 descriptor는 진입·반환 모두 pointer-present/FD-absent였다. 공개 `cl0071.h`의 클래스 이름은 `NV01_MEMORY_SYSTEM_OS_DESCRIPTOR`이며 클래스만으로 DMA-BUF import 경로라고 결정하지 않는다. 이 증분은 해당 조건을 제거하거나 누락을 용서하지 않는다.

## 남은 필수 티켓

다음 P1-O3/R2-A는 실제0x71 descriptor18개와 import0개 사이의 **공개 backing 분류·완전성 계약**을 바로잡는 것이다. 지원 ABI의 pointer/FD backing와 실제 import 경로를 구분하고, 관측하지 못한 backing는 미해결로 남긴다. 같은 실패 실험을 되풀이하거나 import check를 통째로 제거하지 않는다. 이어 원래 user cut과 **각 task 출처 자원의 관측 구간**, 원래 보유 user pidfd 양성 종료와 종료 후 Raw의 동일 제품 S1 결속이다. 현재 철회/404/handle 교체/재시작/종료 경쟁을 시험하고 실행용 live Start 검사와 분리한다. task generation만으로 구간을 추정하거나 기존 Unknown을 새 source/project로 우회하지 않는다.

이어 opaque/deferred/GSP·전체 FD/VMA/위임·독립 allocation/end/fence·whole factory/live source/S1 → 같은 사용자 GPU/LWS 비영 중앙 정산/지원 다중노드 → 동일 설치 P2 offline/TLS/분리 DB 역할/API/CLI/worker/복구 → 고정 P3 운영/배포/복구/RC·안정 source 전체 회귀다. 선택 기능 확대 없이 첫 팀 배포판 종료 조건을 유지한다. **첫 배포판 미완료**다.
