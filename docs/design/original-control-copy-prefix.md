> v0.816 후속: [원래 MQI·CPU poll 연결](original-control-queue-receipt.md)이 새 명시 모드/실제 수집을 추가했다. 아래 v0.815의 원래 계약·Raw와 실패 기록은 그대로 유지한다.

# 원래 호출에 결속한 공개 control-prefix 복사 — v0.815

## 목적과 경계

P1-O3/R2-A의 원래 BinaryApi call34를 공개 GSP 복사 경계까지 연결한다.
기존 [RPC 구간 모드](firmware-control-interval.md)의 커널 등록 errno22를
우회하거나 더 높은 권한으로 재시도하지 않는다. 같은 승인 Spark의 공개
`os_mem_copy` entry/return 두 지점만 사용한다. 제품 기본 profile, source 등록,
중앙 usage/release·원장·Credit·Unknown 경로는 변경하지 않는다.

**복사 header 일치와 CUDA fixture 성공은 payload 동일성, firmware 소비·완료,
전체 GPU 반환, 독립 fence 또는 사용자 LWS 정산의 증거가 아니다.**

## 계약과 구현

- 명시 profile `runtime-original-rm-control-copies-1024/v1`, mode
  `rm-native-task-control-copies-1024`. 기존 native1024/task256/client-context
  active128을 그대로 재사용한다. native clock·원래 phase·읽기 허용 Core19도 유지한다.
- 정확한 module SHA·공개 symbol·send/receive callsite LR와 offset0 hook을
  설치 전에 확인한다. map ID/shape, 원래 owner/thread/cgroup/start/boot/epoch,
  43개 link ID/program/tag·miss·현재성을 재검사한다. 임의 offset probe는 없다.
- 원래 native slot·private arg-copy·worker와 initial-wake task 세대가 진입과
  반환까지 유지되어야 한다. private HASH64의 중첩 depth와 phase CAS로 unrelated
  반환·중복 선택·재사용·binding 손실·map 실패·한도 초과를 거절한다.
- 원래 callback admission/seal을 함께 사용하되 별도 copy clock을 쓴다.
  고정 384×304byte 표에 순번·native/task 세대·방향·구간·phase와 전후 prefix를
  보존한다. phase0→1→2, 완료 count·clock·tail·worker별 구간 비겹침을 확인한다.
- 첫 페이지의 queue48+RPC32까지만 우선 읽는다. 공개 v3/signature/function76/GFID0
  control envelope일 때만 control40을 추가해120byte를 읽는다. 다른 함수는
  opaque80, continuation/CC/길이·정렬 미지원은 명시 unsupported0이다. params 배열과
  user memory는 읽지 않는다. control reserved64는 private 비교 후 Raw에서0으로
  가리고 nonzero bit만 남긴다. CC authentication/AAD가 nonzero인 진입은 거절한다.
- 반환 주소·복사 전후·예약값 변화는 원래 sticky Gap이다. 첫 거절 instruction
  site와 거절 횟수도 별도 head에 보존한다. site는 정확한 source/program hash에만
  의미가 있으며 실패 복구·권한 부여 또는 안정적인 enum API가 아니다.

### 호출 구간 밖의 관측을 지우지 않기

실제 준비 수집에서 첫 거절 `native_active_missing`과 총302회 거절을 확인했다.
보정 뒤 별도 실제 수집에서 native 구간 **밖** entry302건을 관측했다. 두 결과는
서로 다른 원문이며 초기302건 각각의 사유까지 소급 인증하지 않는다. 준비 Raw와
오류를 보존하고, 이미 열린 복사의 binding 손실과 처음부터 native 밖인 entry를
구분하도록 보정했다.

후자는 별도 고정 ARRAY384×16byte에 원래 worker·task 세대·방향만 보존한다.
payload는 읽지 않고 native 호출·반환·완료를 연결하지 않는다. 반환만 나중에 보고
채택하거나 seq/handle/time으로 TX/RX를 짝짓지 않는다. 원래 task가 없거나 바뀐 경우,
기존 pending이 binding을 잃은 경우, 부분·오염·한도 초과 표는 계속 거절한다.
이 항목은 **미해결 관측**이지 완료된 호출이나 무효과라는 판정이 아니다.

### 원문·전송·회계

기존 actor/S1 원문 COMMIT 뒤에만 해석한다. Raw27frame/379536byte를 기존
archive/headACK·멱등 재전송·철회/CAS·불변 Gap에 연결한다. 새 mode만 명시적
canonical base64를 쓴다. 다른 모든 mode는 기존 lowercase hex bytes가 그대로다.
encoding 추측·자동 복구·과거 Raw 재표기 없이 정확한 길이·padding bits·SHA를 검사한다.
signed Raw 한도524288은 늘리지 않는다. 최악 metadata에서516031byte, 여유8257이다.
전송은 해석 이전 원문을 보존하며 semantic 실패가 이미 닫힌 Gap을 재개하지 않는다.

모든 physical/accounting/payload/queue-incarnation/reply-consumer/firmware-completion
권위는 false다. 기존 unclassified-control·poisoned 이력·Free 의무·참조를 지우지 않는다.
특히 `0x20810108`/992byte를 조회로 허용하지 않는다. 별도 회계기와 timeout 해제는 없다.

## 실제 검증과 영향

같은 cluster/node/helper UID·boot·module580.178.04·기존 caps/mount 범위를 확인했다.
원래 승인된 자기 cgroup/2GiB/pids64·UID65532/caps0/NNP child의16KiB CUDA fixture다.
최종 자원은43hook/70map/FD202, map-value993504byte(커널 overhead 제외)다.
추가분은 공개2hook·4private map/FD10이며 새 host 설치·권한/RBAC·제품 rollout은 없다.

동일 preprocessed 공개 header의 ABI12를 같은 Spark ARM64에서도 syntax 검사했다.
이전 ARM64 timeout을 성공으로 바꾸지 않고, 압축·bounded stdin 전달의 별도 성공을 남겼다.

최종 새 실제 수집은 native404/task4, bound copy240(opaque80:176/control120:64),
unbound entry302다. 원래 outer control scalar 일치34건이며, call34의 TX/RX 양쪽은
120byte/992byte/flags0/status0/reserved-zero를 관측했다. 동일 seq나 handles만으로
firmware reply를 인증한 것이 아니다. CUDA25회(성공0:22/의도된 not-ready600:3),
원래 pidfd 양성 종료·exit0 뒤 private Raw file+directory fsync ACK를 받고 해석했다.
최종 native 오류·copy 거절·probe miss0, 자기 FD/cgroup·부모 controls/siblings 복원을 확인했다.

같은 보존 Raw의 로컬 재해석에서도 unbound entry는 task1 TX131/RX131,
task2 TX20/RX20으로 남았다. 방향별 수가 같아도 응답 짝·완료로 채택하지 않는다.
기존 Core16·참조 세대7/20/28/29를 유지하며 BinaryApi 조회/참조 퇴역을 추가하지 않았다.

실제 private fsync ACK는 제품 source/S1·중앙 ACK가 아니다. source78모듈의
메모리 overlay 시험이며 설치된 제품은6Pod/image718, payload770/regular46/기존22prefix를
그대로 보존했다. DB35·업무 source/Unknown/Credit/slot/정산 쓰기·Unknown 재조회는0이다.
준비26frame Raw를 최종27frame으로 바꾸거나 덧붙이지 않았다.

## 남은 필수 작업

P1-O3/R2-A에서 원래 queue incarnation·실제 reply consumer/전체 payload 및
unbound302의 수명/미해결 효과를 검증한다. 공개 header 관측만으로 BinaryApi 효과를
건너뛰지 않는다. FD alias/held reference·동시 등록/close·OS-event/map·Host HAL와
전체 cached-client/GSP 수명도 남는다. 이어 동일 공식 설치의 실제 source/S1/내구 Raw/
archive/headACK → 독립 allocation/end/fence → 같은 사용자 LWS 비영 중앙 정산/
지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전수 수용 순서를 유지한다.
선택 UI·새 회계기·권한 추가로 첫 배포판 종료 조건을 미루지 않는다.

시험 수집/실행/통과·준비 실패·봉인 해시는
[검증 기록](../evidence/original-control-copy-prefix-2026-10-20.json)을 따른다.
