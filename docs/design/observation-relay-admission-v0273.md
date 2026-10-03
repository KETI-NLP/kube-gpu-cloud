# 노드 relay의 실제 Pod Security 거절과 실행 위치

2026-10-03 KST, 기준 `35659a0`의 개발 증분 v0.273이다. workstation1의 기존 outbox ACK/witness와 제품
namespace의 임시 Secret1·정책2·순차 Pod2/known UID 정리는 명시 승인됐다. 승인 대기는 해소됐으나 실제
node ACK는 아직 실행하지 못했다. [검증 기록](../evidence/observation-relay-admission-v0273-2026-10-03.json)을 따른다.

## 실제 확인과 거절 원인

현재 주체/cluster·namespace·workstation1 UID/boot/Ready·API Service/Deployment/Pod/v0.259 image는 원래 계획과
같았다. 공식 source 검사 exit0·GET38·receipt/archive 각16·같은 등록/epoch/head/store·원래 Gap을 수용했다.
관리 capture 검사도 exit0·원래 종료 이력·현재3 writer identity 부재/source Pod list2 빈 결과였다. 이는 관리된
API 범위이며 host 전체 writer/fence 증거가 아니다. private source collector의 옛 `base_commit=9ec8c59`는
재사용 helper의 고정 label이고 이번 실행 코드는 `35659a0`이다. 공개 증거는 이 provenance를 명시한다.

공식 server dry-run은 첫 Pod에서 거절됐다. 제품 `gpu-platform-pilot-release-v0235`의 `enforce=baseline`이
outbox의 `hostPath`를 금지한다. 노드 꺼짐/Rancher RBAC 부족으로 해석하지 않는다. 비특권 UID10001·GPU0·
SA token 없음이어도 baseline은 hostPath를 허용하지 않는다. 제품 audit/warn은 restricted다. 기존 격리 system
namespace `gpu-platform-pilot-system-v0201`은 `enforce=privileged`, version `v1.35`다. 이 label이 Pod를
privileged로 만들지는 않으며 새 실행 수용도 아니다. namespace label/control-plane exemption은 변경하지 않았다.

영속 객체 생성·node 원본 조회/ACK·source token 영속 전달·DB 직접 연결·GPU/회계 변경0이다. bearer를 포함한
Secret은 승인된 API server dry-run에서만 검사했다. Secret/key/body를 출력하지 않았고 원래 plan SHA·journal
head0/intent0·dry-run 미수용·capture receipt/journal bytes를 유지했다. 생성 객체가 없어 UID 정리 실행도0이다.

## 실패와 재시작 시험

[관련 시험](../../tests/test_observation_node_relay_lifecycle.py)에5개 객체 어느 단계든 admission 거절→CREATE/
DELETE/log0·내구 intent0·plan bytes 보존→journal 재시작 뒤 CREATE 차단을 추가했다. 허용된 재시도는 모든
server dry-run을 다시 통과해야 한다. 제품 source·권한/CAS/불변 이력·중앙 회계는 변경하지 않았다. 신규5·최종
4파일230/230·151.84초·exit0·실패/오류/건너뜀0·경고2다. 전체6,091은1.42초 수집만이다. 전체 수집을 전체
통과로 계산하지 않는다. v0.272의6,086건은 당시 수용 집합이며 이번 최신 단일 전체/고정 RC는 실행하지 않았다.

## 다음 필수 개발과 실행

제품 namespace 전체 PSA를 낮추지 않고 기존 격리 system namespace에 relay만 배치하는 것이 최소 변경안이다.
임시 source Secret1·비특권 순차 Pod2·egress 정책1의 목적지만 바꾸고 API ingress1은 제품 namespace에 남긴다.
node/outbox·등록/epoch/head·TLS/CA/image·GPU0·객체 수·UID 정리는 같다. DB PVC·제품 Secret/Deployment·worker3·
namespace label·RBAC·NRI socket/signing key·Unknown은 변경하지 않는다. 이 민감 자격 목적지 변경은 이번 제품
namespace 승인에 포함된 것으로 추정하지 않는다. 기존 승인 범위의 작업은 반복 승인하지 않는다.

범위 확정 뒤 relay/API namespace·UID를 분리하는 plan/현재 권한/정책/TLS origin 계약과 실패/경쟁/재시작 시험을
묶어 구현한다. 옛 plan/journal을 덮어쓰지 않는다. fresh 주체/UID/boot/PSA·capture/source→공식 dry-run→첫
ACK/witness→같은 원본 두 번째 실행→역순 known UID 정리가 다음 P1-O2다. 이후 사용자 LWS 전체 source/session/
rank/Pod 현재성·철회/epoch, O3 독립 allocation/fence/기한/반환·해당 실행의 비영 중앙 정산·지원 GPU·동일 설치
P2/P3·고정 RC를 수용한다. ACK/404/종료/fixture를 반환 권한으로 승격하지 않으며 첫 배포판은 미완료다.
