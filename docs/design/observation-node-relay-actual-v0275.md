# 노드 원본 ACK와 동일 원본 재시작 실제 검증

2026-10-04 KST, 기준 `724b97e`의 v0.275 증분이다. 명시 승인된 system namespace 목적지로 기존 relay를 실행해
노드 원본 ACK/witness·동일 원본 재시작·UID 정리를 완료했다.
[검증 기록](../evidence/observation-node-relay-actual-v0275-2026-10-04.json)은 로컬 시험과 실제 pilot을 분리한다.
제품 package v0.263·actual image v0.259/schema062와 중앙 usage/release·원장·Credit 경로는 유지한다.

## 승인 범위와 현재 대상

임시 source Secret1·비특권 GPU0 순차 Pod2·egress1은 `gpu-platform-pilot-system-v0201`, API ingress1은
`gpu-platform-pilot-release-v0235`에 배치했다. 정확한 기존 outbox 하나만 mount하며 source bearer만 임시
Secret에 전달했다. 새 observer·서명키 조회·NRI socket·host exec·RBAC·namespace 정책·DB/worker 변경은 없다.
사용자가 승인한 같은 범위의 단계별 승인 질문을 반복하지 않았다.

02:32 UTC 사전 검사는 현재 주체·cluster·두 namespace UID/PSA, workstation1 UID/boot·Ready/uncordoned,
API Service/Deployment/Pod UID·실제 image ID·CA/Host/SNI8443을 확인했다. 제품 enforce=baseline과 system
enforce=privileged를 유지한다. 공식 source GET38은 receipt/archive16·현재 등록/epoch·같은 head/store·Gap을
검증했다. 공식 capture 검사는 기존 receipt/readonly journal과 관리된3 identity 부재·source Pod 목록2회 빈
결과를 수용했다. 관리 API 범위의 부재를 호스트 전체 writer 부재나 fence로 확대하지 않는다.

고정 v2 plan SHA는 `e67fa8f754122a690343483633a440988044a5ff04f91ddb4ee5674c6b5c137d`다. 이전 private
plan/journal을 재사용했고 v1은 덮어쓰지 않았다. 생성/관측은 두 namespace·node/boot·현재 권한, known UID
정리는 해당 객체 namespace·현재 권한·실제 UID를 검사한다.

## Native 기본값 보정

첫 공식 dry-run은 허용된 Pod 응답에서 `containers[0].volumeMounts[1].readOnly=false`가 생략돼
`ObjectChanged`로 중단했다. 영속 intent/객체/ACK는 없었다. 두 제한된 진단은 Secret/API 오류 원문이나 값 대신
고정 오류 코드와 필드 경로만 확인했다. 기존 host false 생략과 별개의 serializer 기본값이다.

[lifecycle operator](../../scripts/run_observation_node_relay.py)는 복사한 spec에서 **계획에 고정된 mount의
false 생략만** 정규화한다. input의 명시 true 생략/변경, outbox true 변경·null/정수/문자열, 추가 mount/volume/
container와 다른 보안 필드 drift는 거절한다. 계획/응답 bytes·SHA·embedded guard·journal schema는 유지한다.
admission 및 실제 응답/재조회에 같은 검사를 사용하며 보정 후 strict server dry-run5/5가 통과했다.

## 원본 ACK와 재시작

공식 CLI의 내구 intent→실제 UID→현재 같은 UID 재조회·CAS 이력으로5객체를 생성했다. 첫 report 수용 뒤에만
두 번째 Pod를 생성했다. 두 Pod 모두 init/relay의 고정 image ID·restart0·exit0을 공식 observe로 검증했다.
hostPath는 정확한 기존 outbox의 `Directory` 하나다. guard는 최초 SHA·owner/mode/link/schema/integrity·등록/
서명 원문/head를 쓰기 생성자/remote 전에 검사하며 기존 `ObservationOutbox.flush`와 중앙 readback을 재사용한다.
`ReadbackOnly`는 receipt 누락 시 POST 전에 거절한다. 사본으로 원본 ACK를 대체하거나 이력을 삭제하지 않았다.

| 검사 | 첫 relay | 같은 원본의 두 번째 relay |
| --- | --- | --- |
| 원문 보존 / ACK / archive witness | 16 / 16 / 16 | 16 / 16 / 16 |
| 새 ACK `delivered` / 새 제출 `submitted` | 16 / 0 | 0 / 0 |
| 원본 DB 전후 SHA | 초기 `41c695…` → `38f503…` | `38f503…` → 같은 `38f503…` |
| source/head / key read / 회계 권한 | 같은 head16 / false / false | 같은 head16 / false / false |

02:37:43 UTC 첫 수용, 02:38:20 UTC 두 번째 수용이다. 두 번째 before/after SHA는 첫 after와 정확히 같다.
전체 SHA와 actual UID·log digest는 검증 기록을 따른다. 원문16·Gap/LocalClose·key/outbox를 보존했다.

## UID 정리와 최종 확인

02:38:34~02:39:20 UTC Pod2→Pod1→API ingress→relay egress→임시 Secret을 각 known UID precondition·
불변 DeleteIntent/CAS로 정리했다. 최종 event head는
`ef00698be12223fc6f629b9ebe27478b6fb80bf9ef71b555519e4cc752fd1f0f`다. 이름으로 adoption/재POST하지 않았다.
정리 뒤 독립5이름 부재·두 PSA 불변, 공식 capture 재검사와 source GET38·receipt/archive16·같은 readback/store/
head/Gap·API/node pin을 02:40:11 UTC까지 확인했다. owned TLS tunnel2개는 종료했다.

삭제 대상은 임시5객체뿐이다. 원본/raw/key/outbox·archive PVC·private plan/journal·capture 이력은 보존했다.
Secret의 API 부재는 secure erasure 보장이나 GPU 반환이 아니다. `accounting_eligible`, `execution_enabled`,
`physical_release_verified`는 false다. 직접 DB 연결/SQL·정산·Unknown 해제는0이며 v0.266 원장 수치를 이번
fresh DB 수치로 재사용하지 않는다. 기존 PSA/RBAC·제품 Secret/API mount·DB/PVC·worker를 변경하지 않았다.

## 회귀와 다음 필수 작업

신규28개는 두 Pod/admission·실제 응답의 false 기본값 생략, input 명시 true/타입 엄격성·입력 bytes 보존을
검사한다. 기존 native-default lifecycle 시험도 실제 응답/재조회에서 생략을 재현한다. 최종7파일은 수집/실행/
통과395/395/395·229.15초·exit0·실패/오류/건너뜀0·경고2다. 전체6,177은1.62초 수집만이다. 선행2파일167/167·
76.92초와 실제 CLI 수용을 최종 pytest 수에 더하지 않는다. 선행 system Python import 오류도 시험 성공이 아니다.
Ruff/format2·mypy1·문서/보존 검증은 증거를 따른다. SQL/lock63·원본11·동결45·보존35DB는 유지한다.

다음 개발/시험은 사용자 LWS 전체 source/session/rank/Pod UID·철회/epoch/currentness와 P1-O3 독립 allocation/
fence/기한/반환 증거·같은 실행의 기존 중앙 비영 정산이다. 실제 producer/profile·node/host 영향은 현재 환경과
기존 승인에 대조한다. 종료된 Gap을 연속성으로 바꾸거나 과거 Unknown을 timeout/SQL/새 프로젝트로 우회하지
않는다. 이어 지원 GPU 다중 노드 학습/추론·진척/ETA·중지/drain·동일 설치 P2/P3·source 고정 RC 전체 회귀를
수용한다. 완료한 ACK/재시작·archive 설치/rollout이나 선택 기능을 반복하지 않는다. 첫 배포판은 미완료다.
