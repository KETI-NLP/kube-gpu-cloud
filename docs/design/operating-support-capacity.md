# 실제 실행 보조 Pod의 최소 동시 수용 예산

기준 `cee1e9f5` / schema066. [검증](../evidence/operating-support-capacity-2026-10-31.json).
P1-O3/R2의 **실제 system quota 부족을 해소**했다. native/GPU·사용자 LWS/TLS·반환·정산이나 첫 배포판 수용은 아니다.

## 원인과 필요한 자원

기존 `gpu-platform-pilot-system-v0201/bounded`는 pods2/limits2CPU·2Gi였다.
원래 installer holder2 외에 NRI session2와 publisher2가 동시에 필요하므로 부족했다.
같은933 설치본과 원래 미래 holder manifest2·기존 실제 renderer의 resource 필드를 연결했다.
가짜 Group/member UID·source Secret을 만들어 계산하지 않는다.

| 역할(노드당) | requests CPU / 메모리 | limits CPU / 메모리 |
| --- | --- | --- |
| 원래 holder | 100m / 256Mi | 1 / 1Gi |
| NRI source-stage(완료 후 session 시작) | 50m / 64Mi | 500m / 256Mi |
| NRI session(상주 init 포함) | 100m / 128Mi | 1 / 512Mi |
| publisher(일반 init은 합계가 아닌 peak) | 100m / 128Mi | 500m / 256Mi |

각 노드의 absent/stage/session/publishing 조합16개를 계산한 최대치는
**pods6 / requests0.6CPU·1Gi / limits5CPU·3584Mi**다.
NRI `socket-coordinator`는 restartable init이므로 main observer와 함께 상주 비용에 포함한다.
뒤의 일반 init은 먼저 시작한 상주 init과 합산해 peak를 구한다.
현재 클러스터와 같은 [Kubernetes v1.35.5 자원 집계 구현](https://raw.githubusercontent.com/kubernetes/kubernetes/v1.35.5/staging/src/k8s.io/component-helpers/resource/helpers.go)을 대조했다.

`pods`와 `count/pods`는 같은 quota 항목이 아니다. 기존 Failed Pod는 삭제하지 않았으며,
API가 보고한 현재 used0만 사용했다. 이는 [Kubernetes Pod quota 평가](https://raw.githubusercontent.com/kubernetes/kubernetes/v1.35.5/pkg/quota/v1/evaluator/core/pods.go)의 운영 자원 집계일 뿐,
그 프로세스의 native 종료·GPU 반환·fence·Unknown 해제를 증명하지 않는다.

## 구현과 사용 경계

`scripts/runtime_support_capacity.py`는 기존 `serving_resource_budget.quantity`를 재사용하는
operator 전용 순수 계획/deny-only 검사다. tenant quota·usage/release·원장·Credit 경로는 변경하지 않는다.
자체 카운터·예약·환불·새 회계기·CREATE/PATCH 권한은 없다.

두 renderer는 실제 출력의 자원 projection이 같은 resource 함수의 선언과 일치하는지 검사한다.
현재 profile은 명시적 CPU/memory와 unscoped quota5항목·LimitRange 부재만 지원한다.
Pod-level resource·overhead·DRA·ephemeral container·GPU resource·누락/무제한 값·다른 quota scope를
0으로 추정하지 않는다. 이 제한된 operator profile을 모든 클러스터의 범용 자원 회계라고 하지 않는다.

`OriginalSupportCapacity`는 같은 부모/thread의 실제 `OriginalInstallerTransport`2개와
원래 Running UID/spec/image/current 응답만 읽는다. 현재 used에서 **그 두 holder 비용만 한 번** 빼고
앞으로 필요한 예산을 더한다. 임의 Pod/옛 UID·Failed·다른 namespace는 할인하지 않는다.
복사한 전후 snapshot·namespace/quota UID·RV·원래 transport를 재검사해 중간 변경을 거절한다.
새 프로세스나 메타데이터에서 원래 owner를 복구/채택하지 않는다.

`ScheduledObserverFactory(..., support_capacity=...)`의 preflight 전후에 연결했다.
기존 `OriginalServingSequence`의 관측 preflight는 중앙 예약보다 앞이므로 그 순서를 재사용한다.
이 검사는 **보조 stage/session/publisher를 생성하기 전, 예약 전**에 사용하는 계획이다.
이미 생성된 관측 Pod를 다시 할인하는 상주 회계기로 사용하지 않는다.
호환용 기본값 None은 자동 capacity 수용이 아니다. 후속 실제 controller는 원래 holder2의
실제 CREATE 응답으로 만든 transport와 같은 capacity 객체를 명시적으로 전달해야 한다.
이번 실제 holder 생성0이므로 이 live-owner 연결의 양성은 로컬 TEST뿐이다.
읽기 성공은 예약이 아니며 이후 Kubernetes의 원자 admission·현재 권한 검사와 실패 복구는 계속 필요하다.

## 실제 변경과 서버 검증

현재 subject·cluster/node/helper/boot·제품 pilot·namespace UID·quota UID·used0·LimitRange0·원래 Failed Pod를 확인했다.
동일 승인 개발 cluster/system namespace의 보조 역할2+2+2에 필요한 최소 증가만 적용했다.
새 역할·CAP/RBAC·host/GPU 영향 확대가 아니다.

- namespace UID: `1d01e9a3-f032-4b42-bdb7-26fa31961818`
- quota UID: `ca07f090-af09-42ad-9565-8893d1156b98`
- `pods` 2→6, `limits.cpu` 2→5, `limits.memory` 2Gi→3758096384 bytes(3584Mi)
- requests 한도1CPU·1Gi는 그대로 유지했다. quota status/tenant GPU quota·DB는 수정하지 않았다.

UID/RV/전체 spec test3개와 replace3개의 동일 JSON Patch를 server dry-run1회 후,
원래 scope/권한을 재확인하고 내구 intent를 기록해 **실제 PATCH1회** 수행했다.
응답·같은 UID의 현재 spec/status·used0·계획 fits를 대조했다. 자동 재시도는 없다.
Dry-run의 status.hard가 갱신되었다고 가정하거나 응답을 고쳐 쓰지 않는다.

두 원래 미래 holder의 별도 server dry-run도 모두 성공했다. 자원 projection뿐 아니라 전체 spec이
원래 계획과 동일했다. 기존 CAP13·hostPID/Unconfined·RO host root/RW parent·고정 kubelet drop-in을 유지하고
불필요한 `/stage` 별칭만 제거해 기존 Memory stage를 한 경로로 사용한다.
생성된 dry-run UID/RV는 실제 holder 신원으로 채택하지 않았다.
실제 Pod/Secret/NetworkPolicy 생성·exec·host 쓰기·GPU 호출·source/key·DB/Unknown 변경0이다.

## 시험·보존·복구

최종14전체파일은 같은4,654 SHA에서 소스와 별도 기존933 설치 환경 각각
**435수집/435실행/435통과**, JUnit 사례 일치·실패/오류/skip/잔여 TMP PG0·합산0이다.
새48은 실제 renderer projection·16phase·상주 init·잘못된 자원/범위·최소 CAS 경쟁·
원래 holder 할인·권한/current 경합·mutable 응답·fork/thread/재구성 거절과 기존 중앙 효과 전 거절을 포함한다.
Kubernetes/UID/native 양성 fixture는 실제 allocation/fence/반환 권위가 아니다.
전체 **33,564는 수집만/전수0**이며 기존33,516 ID를 모두 유지했다.
Ruff/format6·원래 package map의 scoped mypy4·diff 검사를 통과했다.

예비41통과, 다음65중64통과/1실패(TEST가 같은 private directory에 transport를 두 번 생성),
타입 표기 보완 전 각435통과와 초기 mypy의 누락 표기1개는 별도 보존·최종에 가산하지 않는다.
첫 실제 계획도 중복 stage mount 때문에 전송/생성 전 거절됐고 원래 실패 SHA를 보존했다.
최종 타입 보완 뒤 같은14파일과 전체 수집을 다시 수행했다.

제품933/ceaac·공급물·SQL001..066/uv.lock·원본11/동결45·서명 원문·보존35DB는 그대로다.
재빌드/재설치/Go 시험0, 로컬 DB는 새 /tmp만 사용했다. audit184와 직전288/이전781 SHA를 대조했다.

정상 수용한 최소 quota는 현재 보존한다. 응답 유실 시 같은 intent로 자동 PATCH하지 말고
원래 UID/spec/RV를 GET-only 대조해 변경 여부부터 판단한다. 원복도 현재 scope/권한/사용량·필요 예산을
확인한 새 명시적 CAS로만 수행하며, 사용 중인 자원을 무시해 한도를 줄이거나 used/Unknown을 지우지 않는다.
완료 설치/FIRST/cache/mount 복구를 이 quota 변경 때문에 반복하지 않는다.
workstation1 옛 전체 receipt의 PID1 SHA 거절도 직전 기록 그대로이며 이번 수용으로 해소된 것이 아니다.

## 다음 필수 개발·시험

P1-O3/R2: 현재 자격/source/pin/공간·원래 실행 예산을 확인하고,
실제 원래 holder/installer→Go child/live FD를 유지한 controller에 이 preflight를 명시 연결한다.
같은 실제 사용자 LWS/GPU/TLS·독립 allocation/반환 증거·raw/head/ACK/current·유실/재전송/재시작·
기존 중앙 비영 원자 정산·지원 다중노드까지 수행한다.
그 뒤 동일 설치 P2 공식 사용자 여정 → P3 배포/장애/복구/RC·고정 소스 전수다.
첫 배포판 미완료·physical_backing_verified=false다.
