# v0.615 — 실제 LWS 발행·Unknown 보존과 health 정책/status 분리

기준 `f3d3f1d` / schema062. [증거](../evidence/actual-lws-health-policy-v0615-2026-10-12.json). 목표 active·첫 배포판 미완료다. actual 실행 결과와 LOCAL 보정을 구분하며 실제 health 실패의 정확한 예외를 소급 확정하지 않는다.

## 실제 한 원래 수명

보정된 같은 Ready5 namespace·Draft1/policy3/placement2·route NP1·source8·공급 이미지2를 재사용했다. 새 CPU/Memory holder2/NP2와 same-parent native frame2·current native SSR2/SSAR44/GET10/template/route 준비를 수행했다. 기존 중앙 reserve→prepare→original NP UID/RV/spec CAS→route register→start를 실제 호출했다. 신규 source/회계기·SQL/키/epoch·RBAC·이미지 공급 변경0이다.

그룹 `ccb70706-7b36-4c0e-a22f-82bac690c263`/attempt `3ded59d6-b815-4f8e-b8eb-158777b7b280`/배포 `220a9ff9-5ffd-4b08-8e34-dab7c6e0fed2`다. Create Issued→LWS UID `f3ee97b5-942d-4a4f-9880-9f6b02c06379` receipt 뒤 약1.4초에 health가 `CurrentDependenciesOrRanksUnverified`로 stop을 요청했다. 첫 Delete Unknown은 보존되고 기존 worker의 동일 명령 DELETE 재관찰/재시도로 ApiAbsent receipt가 기록됐다. 수동 상태 변경·새 Create 재발행·timeout 회계 해제0이다.

실제 Kubernetes 이벤트는 LWS/StatefulSet·rank Pod2 생성과 Volcano 양 node 스케줄을 기록한다. 두 sandbox는 정상 primary runtime에서 `gpu-platform-scoped` handler 미설정 오류를 기록했다. 이는 관측 barrier 전 아직 새 native frontend를 활성화하지 않았던 단계다. 이 이벤트·API 부재·원래 native 활성화 미시도를 물리 NeverAllocated/반환/fence 증거로 승격하지 않는다.

직접 부모의 actual-member 검사는 Unknown을 거절했고 NRI factory는 비어 있다. actual NRI source/observer/publisher·원래 bind/activation/frontend Start·검증된 GPU·독립 반환/비영 정산은0이다. 현재 배포 ExecutionUnknown6/group ApiAbsent·reservation active·hold Unknown180μC·Credit exposure blocked·계량 sources/latest report 없음·release false다. 슬롯·예약·hold는 보존한다. 새 project/같은 DB 예산 우회·합성 authority·새 source로 과거 소급0이다.

원래 frame close는 자동 안전 검토가 **활성 Unknown의 복구 경로 소실 위험**으로 거절했고 실행하지 않았다. 같은 original Popen2/부모/tool handle을 재조회해 alive·activation/frontend 미시도·observer new를 확인했다. CPU holder/NP4·route NP1·native root/원문/키를 보존했다. 조회 timeout은 terminal로 취급하지 않는다. PID/파일 기록만으로 원본을 재채택하지 않으며 현재 같은 handle의 직접 관찰이 필요하다.

현재 보존 handle: tool session `74303`, 부모 PID `828603`/tunnel `828618`, local original children `828935`/`829080`; host actor PID `2808758`/`3099351`; private root `/tmp/gp615.5UsRTz8Z`. 이 기록은 custody 재구성 권위가 아니다. 다음 작업자는 먼저 같은 tool handle의 current 상태를 관찰해야 한다. 새로운 parent/FD로 대체·원본 종료·CPU 정리·Unknown 환불을 자동 수행하지 않는다. 원래 holder의 sleep3600 및 단기 executor token은 무한 수명이 아니며, 만료/소실은 물리 반환 증거가 아니다.

## 실제 진단과 LOCAL 결함 보정

기존 worker의 자기 gp-platform-route 자격과 동일 immutable manifest/route를 써 current 의존24 GET을 조회했다. 과거 route 발급 시각은 **진단에만** 사용했다. 첫 진단의 group compilation 시각이 route 발급보다 빨라 RouteExpired가 발생한 기록을 보존했고, 진단 시각만 바로잡은 두 번째 조회는24 GET200/의존 검사를 통과했다. 현재 admission·재실행 권위나 과거 health 원인의 확정이 아니다. 실패 당시 구체적인 exception code는 기존 health history에 없었다.

코드에서는 `check_current(launch=False)`가 ResourceQuota/LimitRange 전체 객체를 비교하여 normal controller RV/managedFields/status.used 변화도 `UserServingScopeBudgetChanged`로 거절하는 독립 결함을 확인했다. TEST before/fixed 실행으로 baseline 거절/fixed 허용을 재현했다. 실제이번 health 원인의 유력 후보지만, 당시 snapshot/code가 없어 확정하지 않는다.

health는 모든 기존 current UID/owner/spec/desired hash·baseline/권한/기한 검사를 그대로 수행하고, 두 resource 읽기 사이 **정책·신원 snapshot**만 비교한다. namespace/name/UID·labels/annotations/generation·전체 spec는 pin한다. controller RV/managedFields/status는 물리/정책 권위로 사용하지 않는다. 최초 launch는 기존 whole-object/사용량 경합·quota fits 검사를 그대로 유지한다. 실제 정책/UID/owner/deletion/generation 변경은 계속 거절한다. 기존 중앙 usage/release·원장/Credit·CAS·원자 audit와 Unknown 보존은 변경하지 않는다.

health stop history에는 closed internal Problem code만 optional `error_code`로 기록한다. 원격 error message/body/URL/trace/자격·임의 code는 기록하지 않고 `UnclassifiedHealthFailure`로 제한한다. 기존 건강/stop/원자 이력 계약·5초 current guard와 throttle은 유지한다. 새로운 endpoint/schema/권위/계량기는 없다. 이 LOCAL 보정은 아직 실제 제품 image586에 배포하지 않았다.

## 검증·남은 필수 작업

신규15는 normal quota churn의 GET-only 허용·UID/spec/owner/deletion/generation 거절·closed code/비밀 배제·실제 /tmp DB atomic stop audit와 Unknown/no-refund를 검증한다. 집중47은 예비 결과이며 최종 관련/전체 수집 수에 합산하지 않는다. 최종 관련 및 전수 수집/실행·보존은 증거와 최신 status를 따른다. 보존35DB 접촉0·SQL001..062/uv.lock·원본11/frozen45/native70·서명 원문 보존이다.

다음 P1-O1/O2/O3는 우선 **현재 이 Unknown 실행과 원래 수명**의 독립 allocation/fence/회수 가능한 실제 증거·기존 recovery 경로를 확인하는 것이다. 기존 source8의 empty history/오류 이벤트/404를 물리 권위로 만들거나 NRI source를 소급 생성하지 않는다. health 보정의 실제 공급·current 오류 code와 전체 original/관측 준비창 검증도 필요하다. 새로운 예약/프로젝트 우회보다 기존 적격 증거/중앙 심사·안전한 원본 보존이 우선이다. 현재 Unknown을 임의 해제하지 않고 supported recovery를 수용한 뒤 actual NRI/raw/headACK/current/paired Ready/whole/GPU/독립 반환/기존 비영 정산·다중 노드→same P2→P3/RC·고정소스 전수를 이어간다. 아직 첫 배포판 완료 조건을 충족하지 않았다.
