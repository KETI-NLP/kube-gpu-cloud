# 진행·ETA·관측 계약

2026-09-16 / WP-09·13 / FR-29~32·37·45·47, EX-49~50·57~58.

## 현재 구현 범위

v0.17은 [구체 계약](group-recovery-reporting-contract.md)의 로컬 SDK spool→별도 relay→중앙 API, 순서/중복·scope 검증, API/CLI 조회와 phase ETA를 구현했다. 아래 내용은 목표 계약이다. Pod→agent 네트워크 전달, 새 boot 재등록/restore, reporting.required 정책·알림·ETA 오차 분석은 남아 있다. 기존 문구를 전체 구현 완료로 읽지 않는다.

## 보고의 의미와 신원

SDK는 attempt-scoped 단기 credential로 로컬 agent에 전송한다. 발급은 pod UID·project·attempt·audience·expiry를 결합한다. 작업이 보내는 문자열 workload_id만으로 신원을 인정하지 않는다. agent는 cluster identity로 중앙에 전달한다. token·학습 입력 원문은 로그/감사에 넣지 않는다. 보고는 유효한 학습이 실제 수행됐다는 증명이 아니다.

Report 필드: schema_version, workload/attempt ID, execution_epoch, producer_id, producer_boot_id, rank, seq, phase_id, phase, progress_unit, completed, total|null, checkpoint_ref|null, observed_at, received_at, command_ack|null. seq는 producer boot 안에서 증가한다. 새 boot는 재등록한 신원과 resume baseline을 확인하고 과거 seq와 합치지 않는다. 같은 key 같은 payload는 duplicate ack, 다른 payload는 충돌 감사; 역순 보고는 이력에 남겨도 최신 progress를 덮지 않는다. 다른 attempt/epoch/rank scope는 거절한다.

DDP 기본 집계는 **rank 0의 global step을 대표 진척**으로 사용하고 모든 rank의 heartbeat/readiness를 따로 표시한다. rank별 같은 global step을 더하지 않는다. disjoint shard 배치는 template이 선언한 경우만 합산한다. phase/unit/total 변경은 새 phase revision으로 분리하고 속도 window를 초기화한다. checkpoint 재개는 새 attempt에 checkpoint의 baseline step을 명시해 정상적인 rollback과 비정상 감소를 구분한다.

## ETA와 보고 강제

`remaining_ms = (total - completed) / positive_smoothed_rate`를 해당 phase 범위에서 계산한다. total 없음, rate 표본 부족/0, phase 전환, 단위 불일치, stale report, collector 장애이면 null+reason을 반환한다. 전체 완료 ETA는 남은 평가/저장 단계의 모델도 있을 때만 제공하고 없으면 phase ETA라고 표시한다. 예측 timestamp, method_version, input_window, scope, 불확실성 범위를 보존하며 미래 완료값으로 과거 예측을 덮어쓰지 않는다. ETA는 grant deadline·시간 상한을 바꾸지 않는다.

report_required template은 submit 시 hook 설정과 supported SDK schema를 검사하고 실제 첫 보고는 Preparing/Running의 단계별 초기 유예로 검증한다. 마지막 heartbeat와 마지막 progress를 분리하고 checkpoint/평가의 정상 정체를 별도 판단한다. 정책 후보 30초 주기/5분 초기 유예/2분 경고는 인계 문서의 예시일 뿐 운영값이 아니다. ENV-07/08과 실제 로딩시간으로 고정한다. 개별 누락만 경고→유한 유예→정책 회수 가능, collector-wide 오류는 health Unknown으로 바꾸고 최대시간 집행은 유지한다.

## 저장·부하·알림

제어/권한/할당/회계/필수 보고와 사용자 metrics/logs의 큐·용량·rate limit을 분리한다. agent의 bounded durable spool은 event ID/boot/seq로 재전송하며 중앙 durable ack 전 삭제하지 않는다. 재부팅 시 ack watermark를 복원한다. metrics는 집계/드롭 가능하지만 필수 원장·감사는 sampling하지 않는다. 필수 경로 저장 불가 시 신규 admission을 보류하고 경보한다.

프로젝트별 요청률·event bytes·metric/label/series 상한, rank별 공정 처리, 제한 원인을 제공한다. 로그는 rank/attempt ACL 검사 후 bounded range로 조회한다. 임의 metric label에 토큰·사용자 데이터가 들어가지 않도록 whitelist를 사용한다. 상세 수집은 owner/대상/용량/만료를 가진 session으로 관리하고 재시작 후에도 자동 만료·원복한다(EX-58 후속).

P0 알림은 완료·실패·회수 예정·정책 예외 결과의 개인 구독과 durable delivery를 제공한다. event/recipient/channel unique로 중복 억제하며 외부 채널 장애가 workload를 실패시키지 않는다. 외부 webhook 서명/대상 제한/재전달은 FR-77 후속이며 P0 알림 구현 자체는 연기하지 않는다.

검증: AT-07·17은 M2 기본 보고/중복/단절, AT-51은 M6의 원본 보고·ETA 오차 분석까지, AT-55는 M6의 시계열 폭주/상세 수집. 같은 ID의 확장 수용 기준과 P0 안전 동작을 혼동하지 않는다.

## v0.18 구현 연결

[실제 Pod 보고 계약](pod-reporting-contract.md)에 G-03b template v2·별도 수집기·원래 만료 내 backlog·수집 상태/credential 철회·API/CLI를 구현했다. version1 manifest와001~014 migration을 보존하며 기존 agent는 report_profile 미광고 시 v2 admission을 거절한다. 다음 migration은016이다. mandatory 보고·checkpoint·운영 log 보존/GC는 별도 gate다.
