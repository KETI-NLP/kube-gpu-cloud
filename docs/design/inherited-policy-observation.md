# v0.804 — 동일 원래 호출의 kernel-owned 공유 정책 관측

기준 `22082dc`/v0.803/schema062. P1-O3/R2-A 공유 정책 payload 관측을 위한 독립 로컬 구현이다. 실제 적용 가능 여부와 제품 source/S1·중앙 정산 수용은 별도다. [검증 기록](../evidence/inherited-policy-observation-2026-10-20.json)의 최종 시험·실제 환경 결과를 따른다.

## 계약과 구현

공개 580.178.04 `NV0000_CTRL_CLIENT_SET_INHERITED_SHARE_POLICY_PARAMS`는 `RS_SHARE_POLICY` 하나다. 공개 구조는 target32/accessMask32/type16/action8이며 C 구조 크기는 12바이트다. 마지막 padding 1바이트는 읽지 않고, 고정 kernel read 두 번(8+3바이트)으로만 정규화한다. NVOS54 header의 사용자 params 포인터를 역참조하지 않는다.

새 `rm_share_policy_program`은 정확한 공개 handler `cliresCtrlCmdClientSetInheritedSharePolicy_IMPL`의 entry/return용 바이트코드를 생성한다. 동일 native scope/epoch/arm/cgroup·worker·1024 범위 ordinal·기존 원래 active arg-copy·아직 반환하지 않은 native row·정확한 0x2a/32바이트/0xd04/root object/flags0/payload12를 요구한다. 반환 시에도 같은 native active slot과 private payload 수명, wrapper 반환 상태를 검사한다. 별도 PID/handle 검색·늦은 세대 채택은 없다.

기존 호출별 64바이트 descriptor row의 비메모리 control 공간을 tag2로 명시 분리한다. CAS `0→1→3→7→15`와 wrapper phase `0→1→2`로 단일 entry/return·완전 출판을 요구하고, 원래 active의 private 여유 8바이트에만 payload 포인터를 보관했다가 반환 시 CAS로 제거한다. 포인터·padding은 Raw에 내보내지 않는다. 누락/재진입·원래 row/worker/slot 변경·읽기 실패·CAS 충돌·현재성 변경·상태 불일치는 원래 native Gap으로 남는다.

`_PolicyCapture`는 기존 task/page/native 수집기를 재사용하는 **등록되지 않은 명시적 진단 모드**다. 기존 22frame/255440바이트와 1024 전체 호출·1024 자원·256 task 한도는 바뀌지 않는다. 원래 loader/역순 정리를 재사용하되 계획 영향은 hook2·loader map1(값64바이트)·FD7 추가다. 기존 승인 개발 Spark/helper·임시 자원 범위와 대조했다. 실제 함수 적격 검사 전에는 해당 hook·map·BPF를 설치하지 않는다.

순수 decoder는 완전한 새 policy row를 먼저 검증하고, 그 뒤 control에 적용되지 않는 메모리 descriptor만 제거한 파생 view로 기존 typed decoder를 호출한다. 원래 Raw/Call·서명·닫힌 Gap은 수정/재서명/재개하지 않는다. 기존 소유권 재생의 `unclassified-control`/poisoning은 그대로다. target/type/action/성공 여부를 관측해도 실제 수신자·위임/참조 수명은 미해결이며 모든 물리/회계 권위는 false다. 기존 제품 profile이나 window로 자동 등록하지 않는다.

## 실제 환경에서 확인한 경계

동일 cluster/node/helper/boot·현재 모듈 SHA를 확인한 읽기 전용 조사에서 정확한 handler는 `/proc/kallsyms`에 있으나 ftrace 함수 목록에는 없다. 이 목록 부재만으로 kprobe 불가능을 단정하지 않고 **disabled** entry/return perf 등록을 대조했다. handler 두 건은 errno22로 거절됐고, 같은 속성의 기존 `os_lock_user_pages` 두 건은 등록·정리에 성공했다. BPF 프로그램/link·enabled event·GPU 실행·payload 수집은 0이다. 따라서 단순한 추가 승인이나 GPU 교체가 해결 조건이라는 결론은 근거가 없다.

현재 loader는 실제 이 handler에 설치되지 않았고, 새 바이트코드의 실제 커널 verifier/정책 payload 수용도 수행하지 못했다. 로컬 바이트코드·합성 Raw 시험을 실제 payload·제품 source/S1·위임 종료·물리 반환·사용자 정산으로 표시하지 않는다. 원래 제품 설치·Unknown/Credit/slot·DB35는 변경하지 않는다.

## 다음 필수 구현·시험

현재 지원 빌드에서 사용할 수 없는 직접 handler 진단을 동일 모듈의 공개 `os_memcpy_from_user` 경계로 교체한다. 선택 backend나 GPU 지원 범위를 늘리는 작업이 아니다. 사용자 주소는 원래 NVOS54의 입력과 **동일성 비교만** 하고 읽지 않는다. 원래 복사 entry의 목적지/길이/원본·동일 native slot을 private 상태로 결속한 뒤 **성공한 반환 후 kernel-owned 목적지**만 읽는 경로를 구현해야 한다. 12바이트라는 크기나 가까운 호출 시점만으로 정책 사본이라고 추정하지 않는다. 반환 실패/부분 복사·다른 입력·길이·재진입·현재성/세대/CAS·중복/재시작과 kernel-owned 목적지 수명을 시험한다. 실제 실행 가능 여부는 검증 기록의 disabled 지점 대조 결과를 참조한다.

이 대안으로 fresh actual payload를 확보한 뒤 등록된 원래 source/S1·내구 Raw·head/ACK/재시작 경로에 연결하고, 공개 정책 의미에 맞게 위임 이력을 확장한다. 독립 allocation/end/fence·각 자원/user cut·원래 pidfd 양성 종료·전체 live source를 검증한 해당 실행만 기존 중앙 usage/release·원장·Credit으로 정산한다. 지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전수 순서를 유지한다. 이 로컬 관측 증분은 첫 팀 사용 배포판 완료가 아니다.
