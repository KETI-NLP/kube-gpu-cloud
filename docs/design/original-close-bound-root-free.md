# v0.827 — 원래 close 구간의 typed Root-Free 관측기

후속 [v0.828 단일 S1·현재성·기존 전송 연결](original-root-free-s1.md)을 함께 참조한다. 아래 별도 관측 API/옛 Raw/Gap과 당시 추가 표의 Scope-label-only 한계는 그대로 보존한다. 새 profile의 구현을 이 옛 실제 관측의 제품 source 인증으로 소급하지 않는다.

기준 `4b1e93f`/schema062. [외부 close와 Root](original-outer-close-root.md) · [현재 상태](status.md) · [검증](../evidence/original-close-bound-root-free-2026-10-21.json).

P1-O3/R2-A에서 다음에 필요한 것은 close 반환0이 아니라, 원래 Root allocation 세대에 대응하는 firmware Free 요청·응답과 실제 기대 응답 consumer다. 기존 native 호출 밖의 cleanup RPC를 숫자 handle·시각으로 채택하지 않고, **이미 관측한 원래 file/private close의 live worker map**을 소비하는 관측기를 구현한다. 새 source·회계기·DB table·호스트 권한은 없다.

## 계약과 구현 경계

`rm_close_free_program.py`는 원래 outer/inner close HASH와 native stamp/admission·seal을 공유한다. 두 close가 중첩되면 같은 private ordinal인지 검사하고 outer를 유지한다. outer가 없고 원래 inner callback만 있으면 그 원래 세대를 사용한다. 숫자 PID·cgroup census로 새 worker를 채택하지 않는다. 반환 중 원래 close가 사라지거나 세대/종류가 바뀌면 sticky Gap이며 늦은 inner/outer로 교체하지 않는다.

기존 exact580 공개 callsite의 **같은** `os_mem_copy` entry/return과 `os_get_system_time`의 동기 expected-poll hook 안에서 함께 관측한다. continuation page는 제외하고 원래 live close 안의 function10에 한해 public non-CC Free96byte를 전후 보존한다. unknown authentication/AAD/reserved 영역은 내보내지 않는다. nested 비선택 복사는 depth로 구별하며 새 선택 복사의 중첩·중복 게시·다른 queue·map/읽기 실패·overflow·부분 반환은 원래 오류/미해결로 남긴다. 목적지 반환은 memcpy 반환 pointer일 뿐 RM 성공 코드가 아니다. pointer는 private map 안에서만 쓰고 public MQI 필드 외 private RM/queue 내용·사용자 memory·params 배열을 읽지 않는다.

관측기는 typed Free를 먼저 선택한 뒤 private MQI에 기존 bounded NOEXIST ordinal 알고리즘을 적용한다. 기존 native 관측기의 queue map을 수정하지 않으며 별도 private dictionary는 **관측 key의 label일 뿐 birth/incarnation 권위가 아니다**. receipt에서는 이미 선택한 이 dictionary만 조회한다. 비선택 RPC에 선행 queue 존재 조건을 강제하지 않는다. receipt는 검증된 compiler-frame의 직접 동기 poll parent·expected function10·sequence와 같은 원래 close 세대/queue를 보존한다. catch-up history·알 수 없는 parent·다른 thread의 poll을 대신 쓰지 않는다. 새 clock은 이 copy 표 안의 entry/return 순서이며 원래 native/close clock과 합치지 않는다.

`rm_close_free_trace.py`의 명시 `_CloseFreeCapture`와 `_CloseFreeQueueTrace`는 원래 close maps를 기존 copy 프로그램 로드 전에 한 번만 준비한다. exact type·모든 원래/추가 map ID·owner/CPU를 고정하고 원래 factory의 기본 선택은 바꾸지 않는다. 기존 bytecode의 정확한 before_exit tail만 fingerprint로 검사해 추가 관측과 결합한다. **원래 native admission은 두 부분 내내 유지하고 마지막에 한 번만 반환**한다. native invocation/clock을 만들거나 rearm하지 않는다. source/tail/context-register 변경은 추측 패치하지 않고 거절한다. 두 번째 kretprobe나 추가 hook은0이다.

원래 native가 sealed이고 admission0인 상태에서 한 번만 opaque bytes를 읽으며 전후 native가 달라지면 거절한다. 추가6private map/6FD·명목92232byte, 합계 **50hook/90map/243FD·명목1092144byte**다. 커널/hash overhead는 별도다. 자기2GiB/pids64 cgroup 범위 외에는 변경하지 않는다.

`rm_close_free_decode.py`는 호출자가 준 handle/Root 목록이 아닌 **같은 원래 outer Raw 전체**를 다시 해석해 successful native Root allocation·constructor의 source/client private 세대와 결속한다. before/after96byte·public checksum/ABI/Free target·원래 반환·고유 요청/응답·동일 generation/queue·expected consumer를 확인한다. sequence가 같은 요청이 여러 개면 과거/미래 중 가까운 것을 선택하지 않고 모호성을 남긴다. 같은 요청에 여러 응답이나 중복 receipt도 완료로 쓰지 않는다. consumer의 copy clock은 해당 RX 반환 직후와 같아야 하며 이후 poll로 소급 완료하지 않는다. nonzero RPC/parameter status는 성공으로 바꾸지 않는다.

모든 `firmware_completion_verified`·`original_source_authenticated`·`physical_authority`·`accounting_eligible`은 false다. typed pair/consumer의 대응 관측과 적격 firmware/GPU 완료 수용을 구분한다. 이 관측기는 아직 product S1 profile/공식 사용자 window·중앙 archive/headACK에 통합되지 않았으며 기본 profile이나 fallback으로 등록하지 않았다. 새 관측으로 옛 Raw/Gap/Unknown을 수정하지 않는다.

기존 signed Raw 상한524288byte를 올리거나 native1024/task256/copy384/receipt128 용량을 줄이지 않았다. 이번 명시 관측기는128+86016+3072byte의 추가 opaque record를 **기존 outer 원문과 별도 private file**에 보존하고 parent Raw SHA/전체 unqualified Scope에 연결한다. 두 file+directory fsync ACK 후에만 해석한다. 이 private ACK가 제품 S1/중앙 ACK라는 주장은 없다. 후속 통합은 기존 S1·내구 원문·전송 한도와 중앙 심사를 재사용해야 하며 임시 관측기를 또 다른 상태 권위/회계기로 만들지 않는다.

## 실제·로컬 검증과 다음 작업

같은 승인 개발 Spark/helper에서 UID/boot/module·권한·기존22prefix와 추가 영향을 전후 대조했다. 실제 실행은 GPU 전 원래 pidfd/native0 cut을 보유한 UID65532/capability0/NoNewPrivs1 자기 자식16KiB pending→의도적 exit86 범위다. 정상 CUDA cleanup이나 사용자 LWS 비영 정산으로 표시하지 않는다.

shared source99모듈 메모리 overlay에서 **94개 Free 복사 모두 전후 동일·반환, expected-poll47개**를 관측했다. 그 중 원래 **Root 생성호출4/private2의 TX/RX 한 쌍과 기대 consumer**, RPC/parameter status0이 연결됐다. 나머지 child Free는 Root-Free로 바꾸지 않았고, Root 호출1의 firmware Free는 이번에 관측하지 않았다. Root1까지 반드시 같은 GPU firmware Free가 있어야 한다는 새 전역 조건을 만들지 않으며 대상별 적격 자원 증거로 수용해야 한다. 새 표의 미해결231개와 기존 미해결621·reference4/퇴역0을 유지한다.

기존 native283/task4·bound copy148/unbound574·receipt74/control metadata27·outer34/inner12·미관측22는 유지됐고 native/sticky/decode/probe miss·자기 정리 오류0이다. 기존36frame383904byte와 추가3frame89216byte를 각각 file+directory fsync/ACK한 뒤 해석했다. **원래 outer 해석은 live current를 재검사했고, 추가 표의 decoder callback은 보존한 Scope label만 반환했다.** 따라서 추가 표의 별도 live/source 인증까지 완료했다고 쓰지 않는다. 원래 waitpid86·FD집합/cgroup/controls/siblings 원복이다. 설치/rollout·업무/Unknown/Credit/slot/정산·DB35 접근0이다. 최종 고정 source/시험 종료·봉인 hash는 연결된 검증 기록과 최신 status를 따른다.

준비 단계의 decoder 경로 오류와 중복 sequence 재사용 거절 공백을 시험으로 드러내 보정했다. 첫 실제 시도는 초기 상태 bytes/dict 계약 때문에 GPU 전 거절됐고 자기 자원은 원복됐다. 그 source의 관련492통과와 새 source의 별도495통과를 최종 회귀에 합산하지 않는다. 두 번째는 비선택 RPC에도 기존 MQI 존재를 요구해 own 오류143·기존 native Gap이었다. 원래 두 Raw를 보존하고 선택 순서·private ordinal 관측을 보정했다.

세 번째는 own94/47·오류0이어도 기존 native의 copy entry가0이고 expected-poll MQI lookup214오류로 거절됐다. 별도 os_mem_copy return probe가 기존 entry의 LR 관측에 간섭한 것으로 추정해 중복 probe를 제거했다. 이후 **같은 공개 hook을 쓰는 위 shared 구현에서 기존148copy/74receipt·native 오류0이 회복**되고 Root pair/consumer가 연결됐다. 각 원문/Gap·실패·정리는 별도 봉인하고 소급 성공 처리하지 않는다. parent guard가 미관측 queue를 거절하는 조건을 완화하거나 Gap을 해제한 것이 아니다.

다음 필수 항목은 이번 대상 Root-Free 관측을 기존 product S1/source/current/내구 Raw/archive/headACK·유실/재시작에 통합하는 것이다. 원래 필요한 provenance와 Raw를 보존하면서 기존 한도 안의 명시 계약을 만들고, 추가 표의 live/source 검사를 실제 수용해야 한다. 적격 queue/원래 source·독립 allocation/end/fence/전체 FD-VMA·선행 witness가 없는데 typed 응답만으로 physical 권위를 만들지 않는다. 진단 미해결231/621개 모두를 새 배포 필수 gate로 삼지 않으며 다른 child Free나 GPU-backed 여부가 미확인인 Root까지 일괄 완료를 요구하지 않는다. 이어 같은 사용자 GPU/LWS 비영 중앙 정산·지원 실제 다중노드 → 동일 설치P2 → 고정P3/RC·최종 안정 source 전수다. 완료 OS/ALL 거절·bare census 반복·새 전역 queue/heap 완전성 조건·선택 기능 확대는 없다. **첫 배포판 미완료**다.
