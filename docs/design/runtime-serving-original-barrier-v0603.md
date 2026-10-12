# v0.603 — 같은 원본 실행 연결과 사용자별 게시 관측 barrier

기준 `6691c43` / DB schema062. [실제 이미지 공급](nri-paired-image-acceptance-v0602.md), [기존 실행 순서](runtime-first-serving-sequence-v0600.md), [검증](../evidence/runtime-serving-original-barrier-v0603-2026-10-12.json). P1-O1/O2/O3의 통합 실행 adapter 구현이다. 실제 GPU·독립 반환·비영 정산·첫 배포판 완료 기록은 아니다.

## 원본 실행 연결

`scripts/runtime_original_installer_port.py`의 `OriginalInstallerPort`는 신뢰된 설치자의 **같은 프로세스/스레드에 이미 살아 있는 직접 native installer Popen의 binary stdin/stdout**을 빌린다. 새 launcher·PID 발견·닫힌 FD/actor 재채택·회계/authority 제공자가 아니다. 로컬 객체·PID/TID·pipe 객체/inode와 fresh identity reader를 고정한다. 과거 v599 CLI의 redacted `result` wrapper를 직접 native 응답으로 해석하지 않는다. 실제 부모는 준비한 원래 remote frame의 직접 child를 그대로 보유해야 한다.

기존 original driver의 `poll → bind → activate → observe-activation → start → observe-frontend → stop → restore → restore-ready → close` protocol을 사용한다. fresh kubelet identity의 **형태**만 로컬에서 검사하며 실제 fresh pidfd 획득·현재 권한·원래 actor/manager/primary/credential FD·checked activation/whole/native/복원 검사는 원래 remote `OriginalFirstKubelet`에 남는다. 반환 metadata를 allocation/fence/GPU 권위로 승격하지 않는다.

효과는 원래 command의 write **전에** 시도 상태를 고정하고 재발행하지 않는다. 명령 32KiB/응답 2MiB 상한, bounded nonblocking write와 bounded read, 원래 descriptor blocking 정책 복원을 사용한다. timeout은 partial bytes와 pending request를 유지한다. 완전 전송 뒤 응답 timeout은 `receive_pending()`으로 같은 응답을 이어 읽고 **명령을 재전송하지 않는다**. partial write timeout은 전송 결과 미확정이며 성공/원복으로 해석하지 않는다.

엄격한 JSON·중복 key/nonfinite 거절과 event/operation/비권위/typed 응답 검사를 적용한다. malformed/다른 operation/EOF는 pending/원래 pipe를 보존하되 silent resynchronization·새 command를 거절한다. 정상 `failed + same_originals_retained`도 동일 효과를 다시 호출할 수 없다. late close 응답도 원래 `closed` 상태에 반영한다. 이어 오는 credential/FD/namespace 종료 기록은 같은 buffer에서 읽고, **같은 Popen의 실제 terminal exit는 별도로 관찰**한다. borrowed pipe 종료·terminate/restart·자격 철회·GPU 반환·Unknown/Credit/slot 해제를 자동 수행하지 않는다.

## 사용자 graph와 두 source 연결

`scripts/runtime_serving_observation_barrier.py`의 `serving_observation_ready()`를 기존 `OriginalServingSequence` observer의 `ready(group,pods,boots)`에 연결한다. `LiveObservationReads`에는 원래 prospective binding/등록 원문·현재 인증된 Kubernetes adapter·원래 lifecycle journal·원래 on-node ready/lease-plan reader·기존 outbox publisher-prefix reader만 전달한다. reader는 현재 읽기를 수행해야 하며 저장한 True나 Pod Ready 하나로 대체할 수 없다.

검사 범위는 다음과 같다.

- 실제 API의 같은 Submitted group/deployment/attempt/LWS UID·불변 binding/deadline과 실제 Pod2의 rank/name/UID/node/namespace/role. 별도 LWS GET의 UID·group/manifest annotation·삭제 여부와 실제 LWS Pod label을 대조한다.
- 같은 prospective source2의 authority-binding digest·등록 scope/Pod UID 집합·node UID/boot/runtime·명시 node-v2 principal과 원래 journal/target. 두 source는 같은 사용자 graph에 묶이며 서로 다른 node/source/principal을 가져야 한다.
- 기존 `observe_session_ready()`의 같은 observer UID/spec/image·현재 Running/restart0/정확한 coordinator 동기화·socket 복원·target/boot/head 검사를 재사용한다.
- 실제 원래 socket-lease plan/attempt/경로/권한/시간창과 runtime-ready receipt를 기존 validator로 검사하고 원래 coordinator의 receipt SHA와 대조한다. lease 종료 시각은 **lease를 이미 복원한 뒤 관측기 전체 수명 종료 시각으로 사용하지 않는다**.
- receipt의 정확한 session/sequence/head를 기존 `ObservationOutbox.synchronized_prefix_current()`에 전달한다. 내구 원문/envelope/ACK와 authenticated 중앙 current 등록·연속 head·같은 ACK를 읽는다. 정상적인 후속 callback의 미게시 tail은 전체 ACK 완료를 강제하지 않고, Gap/철회/ACK 누락은 Ready가 아니다. barrier에서 flush/POST/ACK 쓰기를 하지 않는다.

다른 노드 읽기 중 변경을 두 차례 검사하고 실제 사용자 graph를 전후 다시 읽는다. 같은 Pod의 Pending→Running/status/resourceVersion heartbeat 변경은 허용하되 UID/노드/배치/attempt 변경·삭제·terminal은 거절한다. 이 검사는 분산 자원의 원자 snapshot이나 native authority가 아니다. 기존 native driver가 각 효과 때 자신의 현재 권한과 원본을 다시 검사한다. 100초 관측창·150초 Pod·600초 native token·사용자/승인 deadline을 늘리지 않으며, 실제 실행에서는 남은 시간을 측정해 준비가 끝난 뒤 한 번 착수해야 한다.

## 실패·경쟁·재시작 시험 수준

직접 연결의 분할/late 응답·늦은 close·blocked write·중복 효과/원래 객체/소유자 교체·잘못된 JSON/권위/필드·EOF·malformed final/원래 pipe 보존을 시험한다. 실제 local CPU Popen/pipe를 사용하지만 remote native 응답과 kubelet identity는 명시적 TEST다. 개발 sandbox의 `/proc`를 클러스터 native owner로 해석하지 않는다.

두 node-v2 lifecycle의 실제 validator와 TEST Kubernetes graph·observer/coordinator 보고에 사용자 binding·plan·receipt·prefix drift, 철회/Gap/ACK 누락, 다른 노드 읽기 중 변경, 정상 Running/RV churn을 적용한다. 기존 sequence와 두 original pipe adapter를 함께 연결하고 첫 Ready 실패 때 bind/activation/start0, activation 응답 유실 때 예약/activation 재발행0·같은 응답 관찰·명시 역순 원복/close를 시험한다. TEST terminal0는 GPU 반환이 아니다.

별도로 **새 `/tmp` PostgreSQL/실제 API/outbox2**에서 등록·원문 게시·commit 뒤 HTTP ACK 유실·재개 lookup·두 번 outbox reopen·내구 ACK를 통한 paired barrier를 시험한다. 각 원문 POST는 한 번이고 read barrier의 SQLite 쓰기0·중앙 ledger/hold/reservation/usage 변경0이다. 이때 사용자/Kubernetes/native graph는 여전히 TEST이며 실제 pilot authority·GPU 수용이 아니다. 관련/전수 수집·실행·통과와 예비 실패는 검증 JSON을 따른다.

## 실제 영향·다음 필수 단계

이번 묶음은 로컬 구현/시험이다. 실제 cluster/managed DB 연결·새 reserve/source/LWS/NRI/GPU·host 신호·RBAC·Secret·image 공급/rollout·권위/회계 변경0이다. v602의 Ready13/source8r2/같은 Draft/제품4·이미 공급한 이미지2·승인된 기존 권한은 **직전 실제 증거**이며 이번 시험으로 현재성을 재확인했다고 표시하지 않는다. SQL001..062/uv.lock·원본11/frozen45/native70·서명 이력·기존 증거를 보존하고 보존35DB를 접촉하지 않는다.

다음 P1-O1/O2/O3는 구현한 이 adapter를 실제 부모에 연결하고 현재 환경/승인/UID/boot/deadline·publisher transport·실패 원복 준비를 대조한 뒤, **한 fresh 원래 수명**에서 같은 Draft reserve→actual scheduled member→prospective source/기존 publisher/paired live Ready→checked whole/Create/Start/GPU→독립 반환/기존 비영 정산을 수행하는 것이다. NRI 창 안의 실측 지연을 확인하고, 실패 때 원래 live frame·raw/ACK·예약 이력을 보존한다. 마친 공급/RBAC/root/source나 standalone custody 준비 수용을 반복하지 않는다.

이어 실제 raw/ACK 유실·재전송·재시작/current·다중 노드 → 같은 설치 P2 API/CLI/worker·분리 DB 역할/자격/복구 → P3 장애/backup/restore/운영 runbook/RC·고정소스 전수 실행이다. 선택 기능/새 회계기/권위 우회 없이 첫 배포판 종료 조건을 따른다.
