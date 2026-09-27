# v0.230 NRI live-session 내구 수명주기

2026-09-28 KST. [현재 상태](status.md),
[검증 기록](../evidence/nri-s1-live-session-lifecycle-v0230-2026-09-28.json),
[v0.229 plan](nri-s1-live-session-plan-v0229.md)을 함께 본다.

## 목적과 경계

v0.229의 exact 7객체 plan에 실제 API 전이를 붙이기 전에, 생성·관측·정리를 재시작 가능한 하나의 내구 수명주기로
고정했다. 새 `scripts/nri_s1_live_session_lifecycle.py`는 owner-private SQLite scope와 append-only hash-chain을 사용한다.
Secret object data·private key/token·전체 payload hash는 scope/event/receipt에 쓰지 않고 redacted object identity만
보존한다. Secret 생성 전부터 source 신원으로 쓰는 public registration digest는 유지한다.

생성 순서는 ServiceAccount→Secret→ClusterRole→ClusterRoleBinding→NetworkPolicy→source-stage Job→session Pod다.
Job이 exact child Pod, node, imageID와 단일 source-stage 원문을 terminal evidence로 남기고 `accepted=true`가 되기 전에는
session Pod를 만들지 않는다. 모든 API 단계는 source binding의 exact node UID/boot/runtime, namespace UID, 현재 subject와
SelfSubjectAccessReview를 다시 검사한다. 재시작 호출은 operator가 제시한 event head와 CAS한다.

POST 응답을 받기 전에 연결이 끊기면 결과는 Unknown이고 재전송·이름 기반 입양·cleanup을 금지한다. POST 응답 UID를
내구화한 뒤 GET만 유실되면 같은 UID/current object를 GET으로 조정하며 두 번째 POST는 하지 않는다. DELETE는 기록 UID를
precondition으로 사용한다. 응답 유실 뒤 API 부재는 같은 delete intent의 API cleanup으로만 기록하고, Job은 owner UID가
맞는 child Pod가 없어질 때까지 다음 객체로 진행하지 않는다. 교체 UID는 삭제하지 않는다.

## terminal evidence와 권한 비승격

source-stage는 Job Complete, child Succeeded, exit0/restart0, exact runtime imageID와 source ID/registration digest/journal
directory를 함께 요구한다. session은 Pod Succeeded, exit0/restart0와 canary의 exact 10-field JSON을 요구한다. Closed,
gap 없음, sequence≥2, head/ready receipt SHA, `runtime_synchronized=true` 및 세 authority flag false만 API terminal success로
수용한다.

Pod 로그가 ready를 보고해도 이는 Pod/API에서 읽은 원문이다. host의 final receipt와 same-inode permission restore를
독립 조회하지 않았으므로 `socket_restore_verified`와 `runtime_synchronized_verified`는 계속 false다. API404나 Pod 종료도
host source 제거, 물리 GPU 반환, allocation/fence, Credit·호출 slot 반환 또는 중앙 정산 증거가 아니다. timeout이나 별도
SQL 회계기를 추가하지 않았고 기존 P1-O3 usage/release·원장·Credit 경로만 후속에서 재사용한다.

## 로컬 검증과 실제 상태

새 합성 transport 시험 18/18은 정상 전체 흐름과 reverse cleanup, create/delete 응답 유실, 두 writer 경쟁, 잘못된 image,
Job child 잔존, replacement UID, plan/scope/journal 변조, nonterminal 무변경, malformed session 원문, subject/access와
node name/architecture/runtime drift를 검사했다. v0.229 renderer/source/lease/import/smoke를 포함한 직접 관련 묶음은 Unix
socket 허용 환경에서 100/100 통과했다. full Ruff check, 변경 파일 format, lifecycle mypy1, agent mypy85, compileall,
OpenAPI와 design check도 통과했다. 전체 repository format check는 이번 diff 밖의 기존 `nri_identity.py` 1개를,
통합 mypy 명령은 기존 device/checkpoint namespace import 4건을 보고했으므로 통과로 기록하지 않았다. 전체 5,138건은
수집만 했고 최신 전체 실행은 v0.224의 5,070/5,070이다.

이번 단계에서 actual Kubernetes API, host child, socket permission/connect, GPU, 보존35DB·managed DB·중앙 회계는
변경하지 않았다. 따라서 이 문서는 actual P1-O3/V1/V2 수용이 아니다. 다음 티켓은 another fresh LWS/source와 새 private
credential/plan/lifecycle로 current target을 다시 확인한 뒤 7객체 actual lifecycle을 실행하고, bounded same-inode lease와
ready 즉시 원복을 host final receipt로 독립 확인하는 것이다. 그 세션의 raw/head/ACK·Gap/replay/restart만 기존 중앙
settlement bridge에 투입한다. H200은 이 관측 gate의 필수 조건이 아니다.
